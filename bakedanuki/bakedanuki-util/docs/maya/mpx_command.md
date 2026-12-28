# MPxCommand

`MPxCommandBase`は、再利用可能なPython処理をMayaのcommandとundo queueへ接続する
API 2.0専用基盤です。Maya 2025以降を対象とし、API 1.0の
`maya.OpenMayaMPx.MPxCommand`とは混在させません。

## 役割

推奨する呼び出し経路は次の通りです。

```text
型付きPython facade
    -> maya.cmdsの登録command
        -> MPxCommandBase.execute()
            -> 再利用可能なoperation関数
                -> Nodes / ModifierManager
```

各層の責務を分けます。

- operation
  - ノード作成、値設定、接続など、再利用するscene処理です。
  - 呼び出し側から`Nodes`を受け取り、同じ`ModifierManager`へ操作を積みます。
  - `queue_*()`は積むだけ、`apply_*()`は必要な実行境界を含むworkflow全体を表します。
  - command名、flag、`MArgDatabase`、plug-inのロードを知りません。
- MPxCommand adapter
  - Mayaの引数を型付きparameterへ変換し、`apply_*()`を呼びます。
  - richなoperation resultをMaya用のprimitiveへserializeします。
- 型付きPython facade
  - 必要なplug-inをロードし、動的な`maya.cmds` commandを呼びます。
  - 公開引数と戻り値に静的な型を与え、Mayaのraw結果を正規化します。
- plug-in entry
  - commandの登録と解除だけを担当します。

## 基本実装

parameterはimmutableな`dataclass`などで表し、Maya固有の引数表現をoperationへ
持ち込みません。

```python
from dataclasses import dataclass

import bd_util as bdu


@dataclass(frozen=True, slots=True)
class CreateTransformsParams:
    prefix: str = "sample"
    count: int = 2


@dataclass(frozen=True, slots=True)
class CreateTransformsResult:
    node_names: tuple[str, ...]


def queue_create_transforms(
    bd_nodes: bdu.Nodes,
    params: CreateTransformsParams,
):
    return tuple(
        bd_nodes.create.transform(name=f"{params.prefix}{index + 1}")
        for index in range(params.count)
    )


def apply_create_transforms(
    bd_nodes: bdu.Nodes,
    params: CreateTransformsParams,
) -> CreateTransformsResult:
    transforms = queue_create_transforms(bd_nodes, params)
    bd_nodes.modifier_manager.do_it_dag()
    return CreateTransformsResult(
        node_names=tuple(transform.name for transform in transforms)
    )
```

operation内では新しい`ModifierManager`を作成しません。`set_direct()`、sceneを変更する
`maya.cmds`、個別に作成したmodifierの直接実行も避けます。それらはcommandが所有する
履歴から見えないため、undoと失敗時rollbackの対象になりません。

読み取り専用の照会は必要に応じて使用できますが、scene編集は共有managerを通します。

### MPxCommand adapter

```python
from maya.api import OpenMaya as om

import bd_util as bdu


class CreateTransformsCommand(
    bdu.MPxCommandBase[CreateTransformsParams]
):
    COMMAND_NAME = "sampleCreateTransforms"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        syntax = om.MSyntax()
        syntax.addFlag("-p", "-prefix", om.MSyntax.kString)
        syntax.addFlag("-c", "-count", om.MSyntax.kLong)
        return syntax

    def parse_arguments(
        self,
        arg_database: om.MArgDatabase,
    ) -> CreateTransformsParams:
        prefix = "sample"
        if arg_database.isFlagSet("-prefix"):
            prefix = arg_database.flagArgumentString("-prefix", 0)

        count = 2
        if arg_database.isFlagSet("-count"):
            count = arg_database.flagArgumentInt("-count", 0)

        return CreateTransformsParams(prefix=prefix, count=count)

    def execute(
        self,
        params: CreateTransformsParams,
    ) -> bdu.CommandResult:
        result = apply_create_transforms(self.nodes, params)
        return list(result.node_names)
```

`execute()`はMaya commandのadapterです。型付きparameterを`apply_*()`へ渡し、戻された
rich resultをMayaが扱えるprimitiveへ変換します。通常のscene処理、中間評価、
DG / DAGの実行境界は`apply_*()`へまとめます。

基盤はpending modifierを自動実行しません。未実行操作を読む必要があるworkflowでは、
`apply_*()`内の依存する処理の間に`do_it_dg()` / `do_it_dag()`を明示します。複数の
実行境界を機械的に別関数へ分ける必要はありません。意味のある再利用単位だけを
`queue_*()`などへ切り出します。

## lifecycleとrollback

`MPxCommandBase`が次を固定します。

- `doIt()`
  - `MArgDatabase`の生成、`parse_arguments()`、`execute()`、`setResult()`を順に実行します。
  - 成功後に実行済み履歴がある場合だけundoableになります。
- `undoIt()`
  - 共有`ModifierManager`の履歴を逆順にundoします。
- `redoIt()`
  - undo済み履歴を元の順序で再実行します。`execute()`は再実行しません。
- `isUndoable()`
  - 初回実行が成功し、managerに実行済み履歴がある場合だけ`True`を返します。

実行境界を作らない照会やno-op commandは履歴を作らないため、Mayaのundo queueへ
入りません。変更を予約して実行境界を作った場合は、結果的に対象がなく変更しなかった
操作でも履歴を持つ場合があります。

`execute()`または結果設定が例外を送出すると、基盤は`ModifierManager.rollback()`を
呼びます。rollbackは実行済み履歴を逆順にundoし、未実行操作、done stack、
redo stackをすべて破棄します。rollback自体でも失敗した場合は、元の例外へその情報を
noteとして追加します。

`apply_*()`内で`do_it_dg()` / `do_it_dag()`を複数回実行しても、すべて同じ
`ModifierManager`の履歴へ順番に記録されます。その後に例外が送出された場合は、完了済みの
実行境界をまとめて逆順にrollbackします。`apply_*()`側で例外を握りつぶしたり、独自に
rollbackしたりせず、必要なら情報を付加して再送出し、command境界へ処理を任せます。

`do_it_dg()` / `do_it_dag()`の内部で失敗した場合は、managerがまず失敗した操作の
部分変更と同じ実行境界内の成功済み操作を逆順に戻します。pending操作とredo履歴を
破棄したうえで元の例外を再送出し、command基盤のrollbackがそれ以前の実行境界で
成功した履歴を戻します。`MAnimCurveChange`を使用するkeyframe編集もこの履歴に含み、
DG操作と混在した実行順を保って復元します。
部分変更の復元に失敗した場合も元の例外を維持し、復元失敗の情報をnoteへ追加します。
この場合、失敗した実行境界による変更が残る可能性があります。

この保証は共有`ModifierManager`を通った変更だけに適用されます。operationが独自managerや
直接編集を使うとrollbackできません。

## operationを直接使う場合

operationはMPxCommandがなくても利用できます。

```python
import bd_util as bdu

mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)

result = apply_create_transforms(
    bd_nodes,
    CreateTransformsParams(prefix="direct", count=2),
)
print(result.node_names)
```

この場合、保持している`mod`から`undo_it()` / `redo_it()`はできますが、実行自体は
Mayaのグローバルundo queueへ一つのcommandとして登録されません。UI、Shelf、menuなど
利用者の操作としてCtrl+Zへ参加させる場合は、型付きfacadeからMPxCommandを呼びます。

また、直接呼び出した`apply_*()`の例外は`MPxCommandBase`を通らないため、自動rollback
されません。直接利用でも処理全体をatomicにしたい場合は、専用managerを用意し、最外側の
呼び出し境界でrollbackします。

```python
mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)

try:
    result = apply_complex_operation(bd_nodes, params)
except Exception:
    mod.rollback()
    raise
```

`apply_*()`自身ではなく最外側でrollbackすることで、同じoperationをMPxCommand内から
呼んだ場合の自動rollbackと責務が重複しません。

すべてのhelperをMPxCommand化する必要はありません。利用者にとって独立したundo単位だけを
commandにし、一つのcommandから複数operationを組み合わせます。command内部から別の
custom commandを`maya.cmds`経由で呼ぶとundo単位が入れ子になるため、共通operationを
直接共有します。

## commandの登録

plug-in entryはAPI 2.0の利用を宣言し、登録だけを行います。MayaがPythonファイルを
plug-inとして直接ロードするため、entry file内ではpackageの絶対importを使用します。

```python
from maya.api import OpenMaya as om

from my_package.mpx_commands import CreateTransformsCommand
from bd_util.maya.mpx_cmd import (
    deregister_commands,
    register_commands,
)

COMMAND_TYPES = (CreateTransformsCommand,)


def maya_useNewAPI() -> None:
    return None


def initializePlugin(plugin: om.MObject) -> None:
    register_commands(plugin, COMMAND_TYPES)


def uninitializePlugin(plugin: om.MObject) -> None:
    deregister_commands(plugin, COMMAND_TYPES)
```

`register_commands()`は途中のcommand登録に失敗すると、それまでに登録したcommandを
逆順に解除します。`deregister_commands()`も逆順で全commandの解除を試み、一つの解除に
失敗しても残りを続行します。

旧`LoaderBase`とcommand class単位の登録methodは公開しません。plug-inの場所とロード時期は
配布packageごとに異なるため、型付きfacadeが自身のplug-inを遅延ロードします。plug-inの
importだけでMayaの状態を変更しないようにします。

## 型付きfacade

登録したcommandは`cmds.sampleCreateTransforms()`として実行できますが、Maya標準の
`maya.cmds` stubには存在せず、plug-inをロードするまでruntimeにも存在しません。
`maya.cmds`のglobal stubは変更せず、公開Python APIに型付きfacadeを用意します。

```python
from dataclasses import dataclass
from typing import Protocol, cast

from maya import cmds


@dataclass(frozen=True, slots=True)
class CreateTransformsResult:
    node_names: tuple[str, ...]


class _CreateTransformsCallable(Protocol):
    def __call__(
        self,
        *,
        prefix: str,
        count: int,
    ) -> object: ...


def create_transforms(
    *,
    prefix: str = "sample",
    count: int = 2,
) -> CreateTransformsResult:
    ensure_commands_plugin_loaded()

    command = cast(
        _CreateTransformsCallable,
        getattr(cmds, CreateTransformsCommand.COMMAND_NAME),
    )
    raw_result = command(prefix=prefix, count=count)
    return decode_create_transforms_result(raw_result)
```

`getattr()`と`cast()`は動的な`maya.cmds`との境界だけに閉じ込めます。利用者は型付き関数を
通じて引数補完と戻り値追跡を利用できます。facadeからoperationを直接呼ばず、登録commandを
必ず経由することでMayaのundo queueを維持します。

`MPxCommand.setResult()`で扱う公開`CommandResult`は、次のMaya command結果に限定します。

- `bool` / `int` / `float` / `str`
- `list[int]` / `list[float]` / `list[str]`

Mayaのcommand層ではrichなPython objectを直接返しません。node名などの安定したprimitiveへ
serializeし、facadeで`dataclass`などへ復元します。Maya versionや要素数によってscalarと
一要素listの表現差があり得るため、raw結果の検証と正規化もfacadeの責務です。

query / edit modeで戻り値型が異なる場合は、単純な差ならfacadeへ`overload`を定義できます。
用途と戻り値が大きく異なる場合は、別の型付き関数へ分ける方を優先します。

## sample

実装例は`python/bd_util/_sample/maya/mpx_cmd`にあります。

- `create_transforms/`
  - transformを作成するサンプルです。
- `set_transform_translation/`
  - 既存transformのlocal translationを変更するサンプルです。
- 各command packageの`operation.py`
  - parameter、result、`queue_*()`、実行境界を所有する`apply_*()`です。
- 各command packageの`mpx_command.py`
  - 引数解析、`apply_*()`呼び出し、結果のserializeを担当する薄いadapterです。
- 各command packageの`facade.py`
  - 動的command呼び出しと結果変換を行う型付きfacadeです。
- `_plugin.py`
  - 両方のfacadeで共有する`bdUtilSampleCommands.py`の遅延ロード処理です。
- `plug-ins/maya2025|maya2026|maya2027/bdUtilSampleCommands.py`
  - 対応Maya versionのplug-in pathに配置する薄いentryです。API 2.0宣言と
    2つのcommand登録だけを行います。

```python
from bd_util._sample.maya.mpx_cmd import create_transforms

result = create_transforms(prefix="sample", count=3)
print(result.node_names)
```

同じplug-inへ登録された2つ目のcommandも、型付きfacadeから呼び出せます。translationの
単位はcentimeterです。

```python
from bd_util._sample.maya.mpx_cmd import set_transform_translation

result = set_transform_translation(
    node_name="sample1",
    translation=(1.0, 2.0, 3.0),
)
print(result.node_name)
print(result.translation)
```

facadeは`bdUtilSampleCommands.py`をファイル名でロードするため、Maya Moduleとして
導入済みであればsource checkoutの絶対pathを渡す必要はありません。読み込まれるentryは、
実行中のMaya versionに対応する`plug-ins/maya20xx`以下のファイルです。

sampleは設計確認用です。実際の公開commandは、そのcommandを所有するpackageの
command単位package、共有plug-in loader、version別`plug-ins`へ同じ責務で配置します。

## bdUtilCommands のコントローラーシェイプ編集

Maya 2025／2026／2027 の `bdUtilCommands.py` に6つのコマンドを登録します。
呼び出し側は [`ctrl_shp.set_shape()`](ctrl_shp.md#通常版-cube-の一括作成)、
[`ctrl_shp.set_deformable()`](ctrl_shp.md#工程5-3-通常版と変形版の切り替え)、
[`ctrl_shp.delete_shapes()`](ctrl_shp.md#工程5-2-追加属性の保護と安全な削除)、
[`ctrl_shp.DeformInputs`](ctrl_shp.md#工程5-4-変形入力の編集) と
[値操作 API](ctrl_shp.md#一括編集と復旧)（`set_values()`、`add_values()`、`multiply_values()`、
`divide_values()`、`negate_values()`、`reset_values()`）を使います。
明示された対象を全件再確認し、1つの `ModifierManager` に変更を記録します。
コマンドが失敗した場合は `MPxCommandBase` が自身の変更だけを取り消します。

- `bdCreateCtrlShpCubes` は `-st`／`-shapeType` で指定した [Cube または Circle](ctrl_shp.md#工程6-3-cube-と-circle-の形状間の置換)
  を作成・置換します。`-df`／`-deformable` で変形状態を指定できます。`-st` と排他の
  `-er`／`-existingRole` に `main` または `focus` を指定すると、その役割が既にある親の
  版だけを切り替えます。`-st` と `-er` の両方を省略すると Cube を指定した扱いになり、
  既存の Circle も Cube に置換します。`-cs`／`-cubeSettings` には親パスごとの形状名・短名・属性値と
  任意の変形タイプ・直接接続を JSON 文字列で渡します。接続元は現在のパスと UUID で照合します。
  元の全入出力はコマンド内で切断前に取得し、作成と同じ履歴で互換性のある接続を戻します。
  ファイルやシーンに一時情報を保存しません。
- MEL などで `bdDeleteCtrlShpCubes` を直接呼び、削除範囲を省略した場合は従来の制限を保ちます。
  フォーカスのない未接続の通常版 Cube だけを削除し、親は残します。
  `-ds`／`-deleteScope` に `all`（Cube・Circle とフォーカス）または `focus`（フォーカスのみ）を
  指定すると両版に対応し、全件の直接接続を先に `do_it_dg()` で切断します。
  どちらの経路でも追加属性を持つ削除対象は親単位で除外します。全件の切断を確認した後、
  `deleteNode` の予約時点で子が DAG から外れるため、1件ずつ `do_it_dag()` で確定します。
  途中の失敗時には切断も含めて操作全体を取り消します。
- `bdEditCtrlShpAttributes` は本体で実際に変更する属性だけを扱います。
  [異なる形状の一括編集](ctrl_shp.md#工程6-5-異なる形状の属性照会一括編集)では親のパスごとに
  確認したノード型名と属性ごとの変更前後の値を JSON 文字列で受け取ります。
  本体の型、ロック、入力接続、変更前の値を再確認し、別の型に変わっていれば全件を中止します。
  変更を予約してから `do_it_dg()` を1回だけ実行します。加算・乗除算・正負反転でも
  Redo 時には最初に確定した値を復元します。
- `bdApplyCtrlShpIconSettings` は [`icon_capture.apply_settings()`](ctrl_shp.md#撮影条件を本体とカメラへ適用する)
  で検証した本体の形状属性とカメラの移動・回転を1件の履歴で扱います。撮影用のJSONの読み取り、
  クリップボードへのコピー、アイコンの撮影は履歴に含めません。
- `bdEditCtrlShpFocus` はフォーカスの作成・削除・先頭への移動と
  [フォーカスの属性編集](ctrl_shp.md#工程5-12-フォーカスの属性編集)を扱います。
  属性の書き込み前にフォーカスを再確認し、本体と同じ検証と変更予約を行います。
  [`set_shape(..., shape_type=None)`](ctrl_shp.md#工程5-14-本体とフォーカスの一時保持)も
  このコマンドを使い、本体（Cube・Circle）と同じ親のフォーカスをまとめて削除します。
  削除時は Undo／Redo に合わせて呼び出し側の退避情報も更新します。
  本体とフォーカスの同時作成や削除前の実体を指定した再作成では、両役をまたいだ
  変形入力の復元までを1件の履歴にまとめます。
- `bdEditCtrlShpDeformation` は本体またはフォーカスの変形タイプ、切断、初期化、
  保存済みの直接接続、新規接続を一つの履歴にまとめます。`DeformInputs` から同期呼び出し中だけ
  `ContextVar` で検証済みの実体を渡し、コマンドは一致する要求を一度だけ受け取ります。
  Undo／Redo 時には弱参照で生存中の呼び出し元の一時情報を戻します。
  混在の解消を取り消した際は、復元した配線で優先される値が変わった場合だけ再評価します。

[本体からの範囲取得とコピー](ctrl_shp.md#工程5-13-範囲取得と変形設定のコピー)では、
距離の確定に `bdEditCtrlShpFocus`、配線の複製に `bdEditCtrlShpDeformation` を使います。
境界の照会だけを行う `bdCtrlShpBaseBounds` は[全32形状の両版](ctrl_shp.md#工程6-6-全形状の変形前の範囲取得)の
静的形状を直接参照するため、`bdUtilNodes.mll` で登録・解除します。引数は本体シェイプのパス1つで、
戻り値はローカルの最小 XYZ・最大 XYZ の6値（cm）です。照会自体は Undo 履歴を作りません。

## bdUtilCommands の回転・移動値の丸め

正式なPython plug-in `bdUtilCommands.py`は、Maya 2025／2026／2027の
`plug-ins/maya20xx`に配置します。`bdRoundTranslate`、`bdRoundRotate`、
`bdRoundRotateAxis`、`bdRoundJointOrient`を登録し、NodeOperatorの
`round_*()`と子補償をMaya標準Undoへ接続します。

利用側は型付きfacadeから呼び出します。facadeがplug-inを必要時にロードするため、
明示的な`loadPlugin()`や現在選択の変更は不要です。

```python
from bd_util.maya.mpx_cmd.round_transform import round_rotate

changed = round_rotate(
    ["|parent", "|parent|child"],
    2,
    rounding_unit="display",
    compensate_children=True,
    compensate_child_translate=True,
    joint_child_compensation_attr="jointOrient",
)
print(changed)  # 値を変更したノードのフルDAG path
```

4つのfacadeは対象ノード名の列と`ndigits`を受け取り、`rounding_unit`は
`"canonical"`（既定、cm／度）または`"display"`（現在のMaya表示単位）を
指定します。`compensate_children=True`は直接のTransform／Joint子を補償し、
回転系では`compensate_child_translate=True`で子のworld位置も維持します。
Joint子の姿勢補償先は`joint_child_compensation_attr`で`"rotate"`または
`"jointOrient"`を選べます。`bdRoundJointOrient`の対象はJointのみです。

一回の呼び出しで複数ノードを処理し、重複する指定は一度だけ扱います。
親子を同時指定した場合は親から順に確定し、子は補償後のlocal値を丸めます。
Undo／Redoは呼び出し全体で一回です。途中で処理に失敗した場合は、
それまでに行った変更を元に戻します。対象がすべて丸め済みならUndoを追加しません。

## bdUtilCommands の子を維持した移動・回転値設定

`bdSetTranslateCompensateChildren`、`bdSetRotateCompensateChildren`、
`bdSetRotateAxisCompensateChildren`、`bdSetJointOrientCompensateChildren`は、
指定した属性群のXYZを設定し、直接のTransform／Joint子を補償します。
通常の属性値だけを設定する場合はMaya標準の`cmds.setAttr()`を使用します。

```python
from bd_util.maya.mpx_cmd import (
    set_translate_compensate_children,
    set_rotate_compensate_children,
)

set_translate_compensate_children(["|root"], (1.0, 2.0, 3.0))
set_rotate_compensate_children(
    ["|root"],
    (10.0, 20.0, 30.0),
    space="world",
    compensate_child_translate=True,
    joint_child_compensation_attr="jointOrient",
)
```

4つの型付きfacadeは明示したノード名だけを処理し、変更したノードのフルDAG pathを
返します。複数ノードへ同じ目標XYZを適用でき、親子を同時に指定した場合は親から順に
確定します。一回の呼び出しを一回のMaya Undo／Redoで戻せます。途中失敗では
成功済みの変更も復旧し、変更なしならUndo履歴を増やしません。

`space="local"`は対象属性の値です。`space="world"`は移動ではDAG原点の
world位置、回転では最終world姿勢を**固定XYZ順のEuler角**で指定します。
world回転は対象ノードの`rotateOrder`に依存しない入力です。各ノードの実効親行列と
ほかの回転属性を使って対象属性のlocal値へ変換してから子を補償します。
`input_unit="canonical"`は移動をcm、回転をdegreeとして扱います。
`input_unit="display"`は現在のMaya表示単位で入力します。

移動では子のworld位置を維持します。回転では子のworld姿勢を維持し、既定の
`compensate_child_translate=True`でworld位置も維持します。姿勢のみを維持する場合は
`False`を指定します。子Jointの補償先は既定の`rotate`から`jointOrient`へ
切り替えられます。`bdSetJointOrientCompensateChildren`の対象はJointだけです。

raw commandではノード名を位置引数とし、`valueX`、`valueY`、`valueZ`を必須flag、
`space`、`inputUnit`を任意flagとします。回転の3コマンドにはさらに
`compensateChildTranslate`と`jointChildCompensationAttr`を指定できます。

## bdUtilCommands の姿勢を維持した回転値設定

`bdSetRotationPreservingPose` は、指定した Transform／Joint の回転属性群へ
共通の XYZ 値を設定し、別の属性群で差分を吸収して現在の local matrix を保ちます。
型付き facade がプラグインを必要時に読み込み、明示されたノードだけを操作します。

```python
from bd_util.maya.mpx_cmd import set_rotation_preserving_pose

changed = set_rotation_preserving_pose(
    ["|ctrlA", "|ctrlB"],
    (10.0, 20.0, 30.0),
    target="rotate",
    compensate_with="rotateAxis",
)
```

`values` は既定で degree 単位です。`angle_unit="display"` を指定すると、
現在の Maya 表示角度単位から degree へ変換します。Transform は
`rotate` と `rotateAxis` の2方向、Joint は `jointOrient` を含む6方向に対応します。
設定先と補償先は異なる属性群を指定してください。

対象名は一意の DAG path へ解決・重複排除し、親から順に確定します。
全ノードへ同じ XYZ を設定しますが、補償値は各ノードの現在値から個別に求めます。
設定先の XYZ が既に目標値なら、そのノードは変更しません。すべて変更なしなら
Undo 履歴は増えません。変更全体は一回の Maya Undo／Redo で扱い、途中で
lock・入力接続などにより失敗した場合は先行ノードの変更も戻します。
回転差分を吸収する2属性群の全子 plug が書き込み可能である必要があります。
変更しない第三の属性群は検証対象に含みません。

raw command は `bdSetRotationPreservingPose` で、ノード名を位置引数に取り、
`targetAttribute`、`compensateWith`、`valueX`、`valueY`、`valueZ` を必須 flag、
`angleUnit` を任意 flag とします。`jointOrient` を含む組は Joint 専用です。

## 開発中のplug-in再読み込み

`reload_package()`はPython moduleを再読み込みしますが、既に登録されたMaya commandは
更新しません。`bdUtilCommands`の実装を変更した開発時だけ、先にUndo履歴を消して
plug-inを解除し、その後でpackageを再読み込みします。

```python
from maya import cmds
import bd_util

if cmds.pluginInfo("bdUtilCommands", query=True, loaded=True):
    cmds.flushUndo()
    cmds.unloadPlugin("bdUtilCommands")
bd_util.reload_package()
```

次のfacade呼び出しで新しいplug-inが読み込まれます。toolsも変更した場合は、
最後の行を`bd_tools.reload_package(reload_util=True)`に置き換えます。
