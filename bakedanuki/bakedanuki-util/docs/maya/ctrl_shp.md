# コントローラーシェイプの共通操作

`bd_util.maya.ctrl_shp` は既存の `transform` や `joint` の直下にある
個別の `bdCtrlShp_` 系シェイプを調べます。Editor への登録や Qt の初期化は不要です。
照会ではプラグインをロードせず、シーンの構成、選択、Undo 履歴を変更しません。
[全32形状](#工程6-10-全32形状の操作)の通常版・変形版を
[一括作成](#通常版-cube-の一括作成)・置換・[削除・再作成](#通常版-cube-の削除と再作成)できます。
[アイコンのパス](#形状名とアイコンの公開api)は両版で共通です。
[全32形状](#工程6-2-全形状の定義と設定の照会)とフォーカス範囲の両版で[属性定義](#属性とグループの定義)と
[親ごとの設定と変形入力](#工程5-1-本体とフォーカス範囲の設定取得)を取得できます。
通常版・変形版ともに [各本体の静的な属性](#工程6-5-異なる形状の属性照会一括編集)と
[フォーカスの属性](#工程5-12-フォーカスの属性編集)をそれぞれ一括編集・初期化できます。
[削除範囲を指定する場合](#工程5-2-追加属性の保護と安全な削除)は `delete_shapes()` を使います。
[通常版と変形版の切り替え](#工程5-3-通常版と変形版の切り替え)では、互換性のある入出力を復元します。
[変形入力の編集](#工程5-4-変形入力の編集)は `DeformInputs` で行います。
[変形版に戻した後の候補](#工程5-5-変形版に戻した後の候補)も同じインスタンスに保持できます。
[フォーカスの作成・削除・先頭移動](#工程5-11-フォーカスの作成削除先頭移動)は本体の設定や位置関係を保ちます。
[変形前の範囲取得](#工程6-6-全形状の変形前の範囲取得)は全32形状の両版で使えます。
[本体の変形設定のコピー](#工程5-13-範囲取得と変形設定のコピー)は軸カラーの Scale 専用入力にも対応します。
[`None` を経由する再作成](#工程5-14-本体とフォーカスの一時保持)では、両役の設定と変形入力をまとめて戻せます。

## 既存のコントローラーを調べる

`Rig:L_arm_ctrl` と `Rig:R_arm_ctrl` があるシーンで、左右の本体とフォーカス範囲を確認する例です。

```python
from bd_util.maya import ctrl_shp

ctrls = ("Rig:L_arm_ctrl", "Rig:R_arm_ctrl")
for state in ctrl_shp.shape_states(*ctrls):
    print(state.controller_path, state.has_focus_bounding_box)
    if len(state.main_shapes) > 1:
        print([shape.name for shape in state.main_shapes])
    else:
        print(state.shape_type, state.deformable)
```

`shape_state(controller)` は1件の `ShapeState` を返します。`shape_states(*controllers)` は
指定順に `ShapeState` を並べたタプルを返し、引数なしでは空のタプルを返します。
`controller_path` は照会時の Maya の名前表記に従った DAG フルパスです。
`controller_name` はネームスペース付きの短名で、相対名モードでも `Rig:arm` と `arm` を区別します。
シーンの構成が変わったら再度照会してください。

対象には一意なノード名、DAG パス文字列、`MObject`、`NodeOperator` を渡せます。
`NodeOperator` を指定すると、取得したシェイプも同じ `ModifierManager` を共有します。
曖昧な短名や存在しない名前は `ValueError`、transform 系以外は `TypeError` になります。

インスタンスの特定の経路を調べるには親のフルパスを指定し、`state.controller_path` を参照します。
`MObject` や `NodeOperator` を渡した場合は、Maya が返す1つの経路を使います。
取得したシェイプの `full_path` も共有するノードの経路を1つ返すため、指定した親と異なる
経路を指す場合があります。

### 本体とフォーカス範囲の取得

`ShapeState` は役割別に、直下の子の並び順で全候補を保持します。
どちらか一方だけが必要な場合は、`ctrl_shp.main_shape(controller)` または
`ctrl_shp.focus_bounding_box(controller)` で直接取得できます。

| 全候補のタプル | 単一取得 | 1つある場合の戻り値 |
| --- | --- | --- |
| `state.main_shapes` | `state.main_shape` | `Shape` を継承する個別の本体。通常版 Cube なら `BdCtrlShpCube` |
| `state.focus_bounding_boxes` | `state.focus_bounding_box` | `BdCtrlShpFocusBoundingBox` または `BdCtrlShpDeformableFocusBoundingBox` |

単一取得は該当する役割の候補がなければ `None` を返し、複数あれば親パスと候補名を含む
`ValueError` を送出します。本体が1つなら `state.definition` で形状定義、
`state.shape_type` で形状名、`state.deformable` で変形版かどうかを取得できます。
これら3項目は本体がない場合は `None`、本体が複数なら `ValueError` です。
`state.has_focus_bounding_box` は補助シェイプが1つ以上あれば `True` を返します。
`state.focus_deformable` は補助シェイプが変形版なら `True`、通常版なら `False`、
なければ `None` を返し、複数あれば `ValueError` を送出します。

本体と補助シェイプがそれぞれ最大1つの親で、通常版 Cube のスケールと補助シェイプの表示設定を読む例です。

```python
import bd_util as bdu
from bd_util.maya import ctrl_shp

state = ctrl_shp.shape_state("Rig:L_arm_ctrl")
main = state.main_shape
if isinstance(main, bdu.node_types.BdCtrlShpCube):
    print(main.geoScaleX.get())
focus = state.focus_bounding_box
if focus is not None:
    print(focus.showShape.get())
```

## 形状と役割の判定

`shape_names()` は本体32種類の形状名を定義順のタプルで返します。
`shape_definition("Cube")` は `ShapeDefinition` を返し、未定義の形状名は `ValueError` になります。
`definition_for_node_type(node_type)` は通常版と変形版を合わせた64型から同じ定義を逆引きし、
本体以外は `None` を返します。いずれも大文字・小文字を区別します。
`include_focus=True` を付けると、補助シェイプの両版からも `FOCUS_DEFINITION` を取得できます。
定義の `role` は本体が `"main"`、補助シェイプが `"focus"` です。
`node_type_for(deformable=True)` で変形版、`False` で通常版の型名を取得できます。

```python
from bd_util.maya import ctrl_shp

cube = ctrl_shp.shape_definition("Cube")
print(cube.name, cube.node_type, cube.deformable_node_type)
assert ctrl_shp.definition_for_node_type("bdCtrlShp_DeformableCube") == cube
```

既存のコントローラーの直下だけを調べ、ノード型で本体を識別します。
シェイプの名前や子の順番が変わっても同じ規則で判定します。

| 直下のノード型の例 | 認識する役割 |
| --- | --- |
| `bdCtrlShp_Cube` | 本体。形状は `Cube`、通常版（`deformable=False`） |
| `bdCtrlShp_DeformableCube` | 本体。形状は `Cube`、変形版（`deformable=True`） |
| `bdCtrlShp_FocusBoundingBox`、`bdCtrlShp_DeformableFocusBoundingBox` | フォーカス範囲を決める補助シェイプ。本体の数に含めない |
| `bdCtrlShp_Gallery`、`nurbsCurve`、`locator` など | 管理対象外。どちらの候補にも含めない |

## 通常版 Cube の一括作成

[開発工程](node_operator/roadmap.md#コントローラーシェイプの開発計画)は `bdCtrlShpEditor` と共有します。
同じ親の指定は最初の1件にまとめ、本体のない親に [通常版 Cube](../../README.md#コントローラー用-cube)
を追加します。次の例では既存の Cube は両版とも維持し、**既存の Circle は同じ版の Cube に置換します**。

```python
from bd_util.maya import ctrl_shp

ctrls = ("Rig:L_arm_ctrl", "Rig:R_arm_ctrl")
preview = ctrl_shp.preview_shape(*ctrls, shape_type="Cube")
for change in preview.changes:
    print(change.controller_path, change.action, change.reason)

if preview.would_change:
    ctrl_shp.set_shape(*ctrls, shape_type="Cube")
```

`preview_shape()` と `set_shape()` の対象は `shape_state()` と同じ形式で指定します。
引数なしでは選択から補わず、対象は空になります。キーワード引数 `shape_type` は必須です。
形状名は `shape_names()` に含まれるものを、削除には `None` を指定します。未定義の形状名や曖昧な親の名前は
`ValueError`、transform 系以外のノードは `TypeError` になります。

### 事前確認と実行

`preview_shape()` は読み取りだけを行い、`ShapePreview` を返します。

| 項目 | 内容 |
| --- | --- |
| `changes` | 指定順の `ShapeChange` のタプル。各項目には `controller_name`、`controller_path`、`action`、`reason`、`skipped` がある |
| `skipped` | 追加属性による除外。各項目の `skipped` が `True` で、`reason` に保護対象が入る |
| `errors` | 操作全体を中止する項目。`reason` に中止理由が入る。除外した親は含めない |
| `can_apply` | 中止理由がなく、変更対象の全件が除外されていなければ `True`。変更不要だけなら `True` |
| `would_change` | 全体を実行でき、変更が1件以上あれば `True` |

`action` は `create`（作成）、`replace`（置換）、`delete`（削除）、`unchanged`（変更不要）です。
複数の本体がある場合は変更を止め、操作とその理由を返します。ロック中、参照中、
または複数の DAG パスを持つ親には新規作成できません。

`set_shape()` は単独で呼べます。実行時に再確認し、`errors` があれば全件の変更を中止します。
`preview.raise_for_errors()` と同様に該当する親と理由をまとめて `ValueError` で示します。
変更不要ならプラグインをロードせず、Undo 履歴を増やしません。戻り値は `None` です。

作成時に `bdUtilNodes.mll`、作成・削除時に `bdUtilCommands.py` を必要に応じてロードします。
ロードに失敗すると変更前に `RuntimeError` になります。旧版の `bdUtilCommands.py` が
ロード済みなら、作業を保存して Maya を再起動してください。
[Maya コマンド](mpx_command.md#bdutilcommands-のコントローラーシェイプ編集)が
一括操作ごとに1回の Undo／Redo で戻せるようにし、途中で失敗した場合は変更を巻き戻します。

### 形状表示と複数候補の事前確認

現在の形状を表示し、同時に複数の候補の可否を調べる場合は `ShapeQuery` を使います。
生成時に親の実体ごとに直下の子を一度だけ調べます。`summaries`、`states` と各候補の `changes` は
同じ順序で並ぶので、表示名と変更できない理由を対応付けられます。

```python
from bd_util.maya import ctrl_shp

query = ctrl_shp.ShapeQuery("Rig:L_arm_ctrl", "Rig:R_arm_ctrl")
for summary in query.summaries:
    print(summary.controller_path, [s.node_type for s in summary.main_shapes])

for candidate in (ctrl_shp.names.CUBE, ctrl_shp.names.CIRCLE, None):
    preview = query.preview_shape(shape_type=candidate)
    print(candidate, preview.can_apply, preview.would_change)
    for error in preview.errors:
        print(error.controller_path, error.reason)
```

本体の種類や数を表示する場合は `query.summaries`、単独の親なら `shape_summary("arm")` を使えます。
`ShapeSummary.controller` は親の `MObject`、`main_shapes` は本体ごとの `ShapeNode` のタプルです。
各本体の `m_obj` に実体、`node_type` に Maya の型名が入ります。`focus_bounding_boxes` は
補助シェイプの `MObject` のタプルです。候補が複数ある場合も子の順に保持します。
[一括置換の前後](#一括置換の前後で照会を分ける)で役割を指定する場合は
`summary.shape_for_role("main")` または `summary.shape_for_role("focus")` を使えます。

属性を操作する場合は従来どおり `query.states` や `shape_state()` を使います。
`query.states` は初回の参照時に照会済みの実体から操作オブジェクトを生成し、
同じ照会内で再利用します。`summaries` と候補の判定だけなら、操作オブジェクトを作りません。
同じ親を名前、`MObject`、`NodeOperator` などで複数回渡した場合、最初の指定を採用します。
最初の指定が `NodeOperator` なら、その親の変更履歴を引き継ぎます。
重複を含む入力順で状態が必要な場合は `shape_states()` を使います。
`ShapeQuery()` は対象なしを表し、Mayaの選択を補いません。

`query.preview_shape()` と [`query.preview_deformable()`](#工程5-6-変形可能状態の照会と共通属性の編集)
は調査済みの親と子を使い、候補に必要なロックや接続を確認します。
変形設定も表示する場合は[工程5-16-2の接続照会](#工程5-16-2-直接接続の共有)を使えます。
`query` は同じ画面更新の中で使い切ってください。次の通知やシーン変更後には新しく作ります。
単独の `shape_states()` と `preview_shape()` は毎回最新の状態を取得します。
実際の作成・削除には親を指定して `set_shape()` を呼び、実行直前にも全件を再確認します。

### 工程6-7 形状候補の一括判定

`shape_names()` は照会できる全32形状を型の定義順で返します。選択欄には
`editable_shape_names()` が返す[8カテゴリ順の32形状](#表示順とカテゴリの共通定義)を使います。
通常版と変形版は1つの候補を共有します。

`ShapeQuery.preview_shapes()` は先頭に削除の `None` を加え、全候補の判定を
`dict[ShapeName | None, ShapePreview]` で返します。各値は同じ親に対して
`preview_shape(shape_type=候補)` を呼んだ結果と一致します。

```python
from bd_util.maya import ctrl_shp

query = ctrl_shp.ShapeQuery("arm", "hand")
choices = query.preview_shapes()
for name, preview in choices.items():
    print(name, preview.can_apply, preview.would_change)
```

- 親ごとの版を維持し、本体がなければ通常版を作成します。同じ形状を指定した親は
  `unchanged` です。版を明示する操作は従来どおり `preview_shape()` を使います。
- 親・本体のロックと追加属性は別形状への置換と削除で共有します。枠を削除するのは
  `None` だけなので、枠だけに追加属性がある場合も本体の置換は可能です。
- 同じ更新内で直接接続と接続先のロックを共有します。候補ごとに変更しない親、
  保護する親、切断する配線の両端を照合します。選択に含まれず、全く同じ変更になる
  候補は同じ `ShapePreview` を返します。次の更新では新しい `ShapeQuery` を作ります。

## 通常版 Cube の削除と再作成

`set_shape(..., shape_type=None)` は確認なしで通常版・変形版の本体と、
同じ親にあるフォーカスの両方を削除します。
全入出力を先に切断し、変形入力以外の接続は両端を Maya に警告します。
親とその属性、管理対象外の子、親の選択を維持します。削除されたシェイプ自体の選択は
Undo 後も戻りません。本体もフォーカスもなければ `unchanged` です。

フォーカスだけの親はエラーになります。単独で削除するときは
[`set_focus(..., enabled=False)`](#工程5-11-フォーカスの作成削除先頭移動) を使います。
追加属性があれば親ごとに両方を残し、ロックなどでは[削除前の保護](#工程5-2-追加属性の保護と安全な削除)に従って全件を中止します。
`preview_shape(*ctrls, shape_type=None)` で削除できない親と理由を事前に確認できます。

従来の削除範囲を維持する場合は、次の例のようにフォーカスや接続がない通常版 Cube に
対象を絞ってから実行します。[両役を一緒に再作成する例](#工程5-14-本体とフォーカスの一時保持)も参照してください。

```python
from maya.api import OpenMaya as om
from bd_util import node_types
from bd_util.maya import ctrl_shp

parent = "Rig:L_arm_ctrl"
state = ctrl_shp.shape_state(parent)
main = state.main_shape
if (
    isinstance(main, node_types.BdCtrlShpCube)
    and not state.deformable
    and not state.has_focus_bounding_box
    and not om.MFnDependencyNode(main.m_obj).getConnections()
    and ctrl_shp.preview_shape(parent, shape_type=None).would_change
):
    saved = ctrl_shp.capture_main_settings(main)
    ctrl_shp.set_shape(parent, shape_type=None)
    ctrl_shp.set_shape(
        parent, shape_type="Cube", main_settings={state.controller_path: saved}
    )
```

- `name` は名前空間を除いた本体の短名です。再作成時は親の現在の名前空間を使い、
  既存の子と名前が衝突した場合は Maya が連番を付けます。
- `values` は属性名と値の組のタプルです。Cube 固有の形状・描画設定70項目と
  `overrideEnabled`、`overrideRGBColors`、`overrideColor`、`overrideColorR/G/B/A`、
  `overrideDisplayType` の8項目を保持します。距離は cm、角度は度です。ユーザー追加属性などは復元しません。
- `main_settings` は作成時点の親の `controller_path` をキーにします。親の名前や階層が
  変わった場合はパスを取り直してください。新規作成時に指定がない場合は既定値を使い、
  [形状の置換時](#工程6-3-cube-と-circle-の形状間の置換)は互換性のある現在値を優先します。
  同型を再指定した本体には適用しません。作成と設定の復元は1回の Undo で取り消せます。

### 呼び出し側との分担

`bd_util` から `bd_tools` や `bd_rig` への依存は設けません。

| 担当 | 管理する内容 |
| --- | --- |
| `ctrl_shp` | 命名、変更の事前確認、作成・置換・削除、設定の取得と適用、属性の互換性 |
| 呼び出し側 | 対象の選択、取得した設定を保持する期間、再作成時に渡す情報 |
| `bdCtrlShpEditor` | リグごとの登録・グループと検索、UI、編集中の一時保持、シーン保存、JSON の継承 |

形状名の定数、アイコンとパスの取得機能は [util の共通 API](#形状名とアイコンの公開api) にまとめています。
アイコンを表示するウィジェットやユーザーの選択状態は利用側で扱います。

### 命名

`ctrl_shp` から新規作成する場合は親と同じネームスペースに置きます。
初回は親の名前に役割ごとの接尾辞を付けます。再作成時は退避した設定の短名を優先します。

| 役割 | 接尾辞 | 親が `Rig:L_arm_ctrl` の場合 |
| --- | --- | --- |
| 本体 | `BDMainShape` | `Rig:L_arm_ctrlBDMainShape` |
| FocusBoundingBox | `BDFocusBBShape` | `Rig:L_arm_ctrlBDFocusBBShape` |

同じ親の直下で既存の名前と衝突するときは、Maya が新しい名前に `BDMainShape1`、
`BDMainShape2` のように連番を付けます。既存の子の名前や並びは維持します。

## 第4段階 属性編集

通常版 `bdCtrlShp_Cube` の属性を、UI を開かず Python から照会できます。
[開発工程](node_operator/roadmap.md#第4段階-属性編集)は `bdCtrlShpEditor` と共通です。

### 属性とグループの定義

`attribute_groups("Cube")` は `AttributeGroup` のタプルを返します。グループの `name` と
区分の `category`、各グループに属する末端属性の `attributes` を順に参照できます。
本体がまだないシーンや `bdUtilNodes.mll` のロード前でも、`MainSettings` と共通の定義を
利用できます。グループと属性の定義は読み取り専用で、シーンの参照を持ちません。

```python
from bd_util.maya import ctrl_shp

for group in ctrl_shp.attribute_groups("Cube"):
    print(group.category, group.name, [a.name for a in group.attributes])

style = ctrl_shp.attribute_definition("Cube", "drawStyle")
print(style.group_name, style.enum_items)  # Draw ((0, 'Line'), (1, 'Fill'))
angle = ctrl_shp.attribute_definition("Cube", "geoRotateY")
print(angle.attr_path, angle.unit)  # geoRotate.geoRotateY deg
```

`attribute_definition("Cube", name)` はグループ内の同じ `AttributeDefinition` を返します。
`name` は末端属性のロングネームです。`attr_path` は親属性を含む相対パス、`attr_type` は
Maya の属性型名、`unit` は距離が `"cm"`、角度が `"deg"`、それ以外は `None` です。
`default_value` は初期値、`min_value` と `max_value` は数値の上下限で、制限のない側は
`None` です。bool と enum の上下限も `None` で、enum の整数値と項目名は `enum_items` で
調べます。enum 以外では `enum_items` は空のタプルです。

Cube 固有の形状59項目と描画11項目は、Channel Box の区切りと登録順を保ちます。
区切り専用の enum と複合属性の親は除外し、複合属性は子ごとに数えます。
`category` は形状が `"shape"`、描画が `"draw"`、色と表示タイプが `"color"` です。

| 区分 | グループ | 属性の並び | 項目数 |
| --- | --- | --- | ---: |
| 形状 | Axis | `axis1`、`axis2`、`axisSwap` | 3 |
| 形状 | Offset | 第1～3軸の面の位置。各軸で正側、負側の順 | 6 |
| 形状 | Scale | `scale1P` から `scale3N` まで各面の2成分 | 12 |
| 形状 | Fin | `fin`、`finType`、`finOffsetH`、`finScaleW` | 4 |
| 形状 | Part | `part`、`partShape`、`partType`、`partOffset`、サイズ3項目、倍率3項目 | 10 |
| 形状 | Wide | `wide`、`wideWidth` | 2 |
| 形状 | GuideLine | `guideLine` | 1 |
| 形状 | OffsetLine | `offsetLine` | 1 |
| 形状 | Transform | `rootSize`、`geo` 系、`axis` 系、`size`。各系は移動・回転・スケールの順 | 20 |
| 描画 | Template | `bodyTmp`、`rateTmp`、`invertTmp`、`partTmp`、`finTmp`、`guideTmp`、`offsetTmp` | 7 |
| 描画 | Draw | `drawOnTop`、`transparency`、`drawStyle`、`drawWidth` | 4 |
| 表示 | DrawOverride | `overrideEnabled`、`overrideRGBColors`、`overrideColor`、`overrideColorR`、`overrideColorG`、`overrideColorB`、`overrideColorA`、`overrideDisplayType` | 8 |

### 本体の現在値

`get_values(shape, *names)` は指定した項目を読み、ロングネームと現在値の辞書を返します。
`L_arm_ctrl` の直下にある通常版 Cube を調べる例です。

```python
import bd_util as bdu
from bd_util.maya import ctrl_shp

cube = ctrl_shp.main_shape("L_arm_ctrl")
if isinstance(cube, bdu.node_types.BdCtrlShpCube):
    values = ctrl_shp.get_values(cube, "geoRotateY", "overrideColorR")
    print(values["geoRotateY"], values["overrideColorR"])
    all_values = ctrl_shp.get_values(cube)
    print(len(all_values))  # 78
```

- 属性名を指定すると最初の指定順で重複を除き、該当する値だけを取得します。
  省略時は Cube では描画オーバーライド、形状、描画の順で78項目、フォーカス範囲では表示、軸、距離の順で
  9項目を取得します。変形版は軸カラー4形状を除いて末尾に `deformType` が加わります。
  表示順が必要なときは `attribute_groups()` を使います。
- 値は `bool`、`int`、`float` のいずれかです。距離と角度は Maya の表示単位にかかわらず
  cm と度で受け取ります。返された辞書を変更しても本体は変わりません。
- 照会はロックされた属性でも可能です。未対応の形状名、区切り、複合属性の親、追加属性などの
  対象外の名前や削除済みのシェイプは `ValueError`、本体とフォーカス範囲の両版以外を
  `shape` に渡すと `TypeError` になります。

### 一括編集と復旧

本体の通常版・変形版を持つ親を可変長引数で指定します。`shape_state()` と同じく、ノード名、
DAG パス、`MObject`、`NodeOperator` を使えます。同じ親は最初の指定だけを採用します。
引数に親がなければ現在の選択を利用せず、何もしません。

```python
from bd_util.maya import ctrl_shp

controllers = ("L_arm_ctrl", "R_arm_ctrl")
items = ctrl_shp.attribute_editability(*controllers, names=("size", "geoScaleX"))
for item in items:
    print(item.controller_path, item.name, item.editable, item.reason)

# 両方の本体の X スケールと描画方法をまとめて指定
result = ctrl_shp.set_values(
    *controllers, values={"geoScaleX": 1.5, "drawStyle": 1}
)
for item in result.skipped:
    print(item.controller_name, item.name, item.reason)

# 各本体の現在値を基準に加算
ctrl_shp.add_values(*controllers, values={"size": 0.1})

# 軸のグループと X スケールだけを既定値に戻す
ctrl_shp.reset_values(*controllers, groups="Axis", names="geoScaleX")
```

`attribute_editability()` は親ごとに `names` の順で `AttributeTarget` のタプルを返します。
各項目から親の短名 `controller_name`、フルパス `controller_path`、末端属性名 `name`、
編集可否 `editable`、除外理由 `reason` を参照できます。編集可能な項目の理由は `None` です。
`applies` は、対応している形状に指定した末端属性が定義されていないときだけ `False` です。
事前照会は任意です。編集と初期化でも毎回、対象の本体と属性を調べ直します。

| 操作 | 指定方法 | 結果 |
| --- | --- | --- |
| 絶対値 | `set_values(*controllers, values={"size": 3})` | 1 と 2 を両方とも 3 に設定 |
| 加算 | `add_values(*controllers, values={"size": -0.1})` | 1 と 2 を 0.9 と 1.9 に変更 |
| 乗算 | `multiply_values(*controllers, values={"size": 1.5})` | 1 と 2 を 1.5 と 3 に変更 |
| 除算 | `divide_values(*controllers, values={"size": 2})` | 1 と 2 を 0.5 と 1 に変更 |
| 正負反転の事前確認 | `can_negate_values(*controllers, names="geoOffsetX")` | 反転で値が変わる項目があれば `True` |
| 正負反転 | `negate_values(*controllers, names="geoOffsetX")` | 1 と −2 を −1 と 2 に変更 |
| 初期化 | `reset_values(*controllers, groups=("Axis", "Draw"))` | 2区画の属性だけを各既定値へ変更 |

- 距離は cm、角度は度です。小数を取る属性には整数も指定できます。`overrideColor` は
  設定値と加算量に整数を指定し、倍率と除数には小数も使えます。bool は `True`／`False`、enum は
  整数の番号を絶対値で指定します。
  親のカラーには触れず、インデックスと RGB は指定された項目だけを変更します。
- 相対編集で端点に向かう際は、格納精度に由来するごく小さな範囲超過を端点に戻します。
  例えば `transparency` を 0.7 に設定してから 0.7 を引くと 0 になります。
  0 からさらに引く操作や範囲外の絶対値はエラーになります。
- `names` と `groups` は文字列1つまたは名前の列です。初期化では個別の属性名に続いて、
  指定した属性グループを表示順に展開し、重複を除きます。両方を省略した場合は変更しません。
- 変更と初期化は `AttributeEditResult` を返します。`changed` は変更した項目、
  `unchanged` は同値の項目、`skipped` は編集できなかった項目です。いずれも
  `AttributeTarget` のタプルです。除外理由の表示は呼び出し側で行えます。

**編集対象と履歴**

1. 本体がない親、複数の本体、未対応の形状、リファレンス内の親や本体、ロックされた本体、
   インスタンス共有の本体は除外します。FocusBoundingBox 付きの本体は両版とも編集できます。
   補助シェイプと[本体の削除条件](#通常版-cube-の削除と再作成)はそのままです。
2. 実ノードで属性が欠落している場合や、型・単位・enum 定義が一致しない場合は該当項目を
   除外します。複合親を含めたロックや入力接続も調べ、接続の切断やキーの追加はしません。
   出力先だけがある属性は編集できます。
3. 名前の解決や指定値の検証に失敗した場合は書き込みません。未定義の属性・グループや、
   設定・加算・乗除算で編集可能な項目の結果が1件でも範囲外なら `ValueError`、値の型違いや
   bool・enum への加算・乗除算・正負反転は `TypeError` です。編集可能な属性に除数 0 を指定すると
   `ZeroDivisionError` で全体を中止します。[正負反転](#工程4-7-四則演算入力と倍率編集)では、
   結果が範囲外になる数値だけを除外します。全件が同値または除外なら履歴を増やしません。
4. 変更時に [`bdUtilCommands.py`](mpx_command.md#bdutilcommands-のコントローラーシェイプ編集)
   を必要に応じてロードします。旧版をロード済みの場合は作業を保存して Maya を再起動してください。
   複数属性・複数本体を1回の Undo／Redo で戻せます。コマンド準備や実行の失敗は `RuntimeError`
   になり、途中で反映された変更は取り消されます。

### 工程4-7 四則演算入力と倍率編集

工程4-7-1で `bd_util.maya.ctrl_shp` と `bdCtrlShpEditor` の `Editor` の操作名を揃えました。
旧名と `relative` 引数は廃止しました。両パッケージを同時に更新し、次のように移行してください。

| 旧 `ctrl_shp` | 現行の `ctrl_shp` | 処理 |
| --- | --- | --- |
| `attribute_values(shape, *names)` | `get_values(shape, *names)` | 通常版 Cube 本体の現在値を取得 |
| `set_attributes(*controllers, values=...)` | `set_values(*controllers, values=...)` | 絶対値を設定 |
| `set_attributes(*controllers, values=..., relative=True)` | `add_values(*controllers, values=...)` | 本体ごとに加算。減算は負の加算量を指定 |
| 新規 | `multiply_values(*controllers, values=...)` | 属性ごとの倍率を各本体の実値に掛ける |
| 工程4-7-3で追加 | `divide_values(*controllers, values=...)` | 各本体の実値を属性ごとの除数で割る |
| 工程4-7-3で追加 | `can_negate_values(*controllers, names=...)` | 正負反転で実際に値が変わるかを照会 |
| 新規 | `negate_values(*controllers, names=...)` | 指定した数値属性の正負を反転 |
| `reset_attributes(*controllers, names=..., groups=...)` | `reset_values(*controllers, names=..., groups=...)` | 属性名やグループで初期化 |

`attribute_editability()` は名称を維持します。`get_values` にはシェイプ本体を渡し、
編集には従来どおり親を可変長引数で渡します。

```python
from bd_util.maya import ctrl_shp

controllers = ("L_arm_ctrl", "R_arm_ctrl")
ctrl_shp.add_values(*controllers, values={"geoOffsetX": -2.0})
ctrl_shp.multiply_values(*controllers, values={"size": 1.5, "drawWidth": 2.0})
ctrl_shp.divide_values(*controllers, values={"overrideColor": 6})
names = ("geoOffsetX", "geoRotateY")
if ctrl_shp.can_negate_values(*controllers, names=names):
    result = ctrl_shp.negate_values(*controllers, names=names)
    for item in result.skipped:
        print(item.controller_path, item.name, item.reason)
```

**計算と検証**　`values` には末端属性名ごとに加算量、倍率、除数を指定します。
加算量は距離なら cm、角度なら度です。倍率と除数は単位を持たず、負の数も指定できます。
0倍は有効です。除算には 0 以外の除数をそのまま渡します。bool と enum は演算対象外です。
整数属性の乗除算は[共通の計算関数](../ui/README.md#四則演算入力と倍率編集)で結果を
最も近い整数に丸め、ちょうど中間なら 0 から遠い方を取ります（2.5 → 3、−2.5 → −3）。
例えば色番号 25 に 0.58 を掛けると 15、3 を 6 で割ると 1 になります。

`can_negate_values()` は編集可能な 0 以外の数値で、反転しても許容範囲に収まる項目が
1つでもあれば `True` を返します。bool・enum、ロック中、入力接続のある属性は除外し、
値・選択・Undo 履歴は変更しません。
`negate_values()` の実行時は bool や enum を指定すると `TypeError` になるため、
照会と実行に同じ `names` を使う場合は、先に数値属性だけを選んでください。

編集可否の判定、`AttributeEditResult`、一括 Undo／Redo は[既存の編集処理](#一括編集と復旧)と
共通です。通常の演算では、編集可能な対象の結果が1件でも許容範囲外なら全体を変更しません。
`negate_values` では実値の正負を反転した結果が範囲外になる項目だけを `skipped` に入れます。
例えば範囲が −5～10 なら 3 は −3 に変わり、8 はそのままです。回転も数値の符号だけを変えます。
全件が同値または除外なら Undo 履歴を増やしません。

工程4-7-2で[共通 SpinBox に四則演算入力](../ui/README.md#四則演算入力と倍率編集)を追加しました。
工程4-7-3で `bdCtrlShpEditor` の形状・描画・カラーの値欄に四則演算入力を組み込み、
属性行の右クリックに「正負を反転する」を追加しました。
工程4-7-4で追加した[倍率ドラッグの共通部品](../ui/README.md#中ボタンドラッグによる倍率編集)を
工程4-7-5で `bdCtrlShpEditor` の形状・描画・カラーに組み込みました。
スクリプトからの編集に Qt は不要です。

工程4-7-6で[`ValueDrag` による属性名のドラッグ編集](../ui/README.md#valuedragによる属性名のドラッグ編集)
を共通化し、工程4-7-7で `bdCtrlShpEditor` に導入しました。属性名の左ドラッグは縦で範囲選択、
横で `ValueDragEdit` による値編集、中ドラッグは `ValueScaleEdit` による数値の倍率編集です。
方向の判定やカーソル付近の表示は共通 UI 側で扱います。

### 段数移動と真偽値のプレビュー

`ValueDragEdit` は開始時の本体と属性を固定し、一度の操作で数値・列挙・真偽値のいずれかを
編集します。毎回、各本体の開始値から計算し直します。次の例では両方の本体の `geoOffsetX` に
0.3 cm、`geoOffsetY` に 1.5 cm を加えた結果を確定します。

```python
increments = {"geoOffsetX": 0.1, "geoOffsetY": 0.5}
edit = ctrl_shp.ValueDragEdit("arm", "hand", names=increments)
try:
    edit.preview_steps(1, increments=increments)
    edit.preview_steps(3, increments=increments)
    result = edit.commit()
finally:
    edit.cancel()
```

- 数値の `preview_steps(steps, increments=...)` では、属性のロングネームごとに正の刻み幅を
  指定します。距離は cm、角度は度、整数属性は整数です。属性の上下限には各本体で個別に止まります。
- 数値の `preview_deltas(deltas)` では、属性ごとに開始時からの累積増減量を同じ単位で
  指定します。正負を混在でき、0 でその属性を各本体の開始値に戻します。
  [途中で刻み幅を切り替える例](#工程4-11-ラダーによる仮反映)も参照してください。
- 列挙の `preview_steps(steps)` では、各属性の表示順で移動します。項目番号が飛び番でも
  隣の項目へ1段ずつ進み、先頭と末尾で止まります。数値・列挙とも `steps=0` で各開始値に戻ります。
- `preview_bool(True)`・`preview_bool(False)` は真偽値を統一します。`preview_bool(None)` は
  本体・属性ごとに元の値を復元し、開始時に ON と OFF が混在していた状態にも戻せます。
- [倍率編集](#倍率編集のプレビュー)と同じ `has_targets`、`skipped`、`commit()`、`cancel()` が
  使えます。仮反映でシーンを更新するため、必ず確定か取消で終了します。全項目が元の値に戻った
  場合や取消では履歴を増やさず、変更があれば差分を1件の Undo にまとめます。

### 倍率編集のプレビュー

`ValueScaleEdit` は複数の本体と数値属性の開始値を保持し、`preview()` のたびに
その開始値に倍率を掛けます。UI を開かずに同じ操作をスクリプトから実行できます。

```python
edit = ctrl_shp.ValueScaleEdit("arm", "hand", names=("geoOffsetX", "size"))
try:
    edit.preview(1.5)
    edit.preview(2.0)  # 開始値の2倍
    result = edit.commit()
finally:
    edit.cancel()
```

- `has_targets` で編集可能な対象の有無、`skipped` でロック・入力接続などの除外理由を確認できます。
- `minimum` と `maximum` は全対象に共通の正の倍率の下限と上限です。制限がない側は `None` です。
  `preview()` は指定した倍率をこの範囲に収め、実際に使った倍率を返します。
- 仮反映はシーンの値を変更します。必ず `commit()` か `cancel()` で終了します。
  `commit()` は最終値だけを既存の編集コマンドで確定し、`AttributeEditResult` を返します。
  `cancel()` は終了済みなら何もしません。開始値に戻った場合や取り消した場合は履歴を増やしません。
- 操作中に本体を作り直した場合や値を外部から変更した場合は確定を中止します。
  復元時も別の本体や、外部で値・ロック・入力接続が変わった属性には書き込みません。

### 共通 UI と利用側の分担

`ctrl_shp` は Qt に依存せず、スクリプトと UI で対象の判定、値の検証、書き込みを共有します。
属性グループの開閉には [`bd_util.ui.CollapsibleGroup`](../ui/README.md#折りたたみ可能なグループ)
を利用できます。タブごとに親を分け、一括操作の範囲を決めます。
[`MayaAttributeRow`](../ui/README.md#mayaの属性編集行) は既存の数値・Step・Slider・bool・enum
の部品と[複数属性の Binding](../ui/plugs_binding.md)を組み合わせます。`bdCtrlShpEditor` への
組み込みでは `edit_handler` に届く `MayaAttributeEdit.value` と `relative` を編集処理に渡し、
連続したドラッグを1回の Undo にまとめます。属性行の構築と再接続では書き込みません。

`bdCtrlShpEditor` は登録先の解決、タブと属性行の配置、表示条件、色見本、個人設定を担当します。
属性欄では最後に選択したコントローラーを代表とし、そこに本体がなければ空欄にします。
代表の値を監視し、ほかの対象は編集時に該当属性を解決します。
[工程4-8の総合確認](node_operator/testing.md#工程4-8の総合確認)では、再作成や Undo／Redo 後の
実値と表示、両ツールの Step と監視の独立性、共通化前後の応答性を検証します。

### 工程4-9 属性編集の高速化

通常版 Cube の選択切り替えと複数本体の編集について、
[工程一覧](node_operator/roadmap.md#工程4-9-属性編集の高速化)に沿って改善しました。
[総合比較](node_operator/testing.md#工程4-9-8の総合比較)では、代表が変わるときの行の接続と、
同じ代表のまま他の選択だけが変わるときの処理を分けて確認しました。

- **属性行と Binding**　代表の Cube が同じ場合は、[行の再利用](../ui/README.md#行の再利用)で
  `discard_pending_input()` を呼び、監視を維持したまま未確定入力を取り消します。
  代表が変わる場合は新しい Binding を作り、`try_set_binding()` で型・単位種別・範囲・精度が
  合う行だけ[入力元を付け替えます](../ui/README.md#viewの入力元の付け替え)。
  旧 Binding の破棄は引き続き呼び出し側で行い、前の代表の監視を終了します。
- **形状の照会**　工程4-9-5の [`ShapeQuery`](#形状表示と複数候補の事前確認) で
  同じ画面更新内の形状表示と各候補の判定に親直下の調査結果を使います。
  [照会回数と実行時の再検証](node_operator/testing.md#工程4-9-5の形状照会) を確認します。
- **一括編集**　親の重複除去と直下の本体の識別は形状照会と共通です。編集では対象の形状と
  指定された末端属性に絞り、ロック・入力接続の確認に使った `MPlug` を値の取得にも使います。
  コマンド実行時は本体と属性を取り直し、変更前の値も再確認してから、同じプラグへの書き込みを
  `ModifierManager` でまとめます。距離は cm、角度は度で扱います。
- **ドラッグ**　開始時に本体とプラグを保持し、移動中は本体の有効性、親のパス、共有状態、
  ロック・入力接続、直前の仮反映値を確認します。値が変わる箇所だけを仮反映し、
  確定時は開始値に戻してから一括編集と同じコマンドで差分を反映します。
  [工程4-9-6の検証](node_operator/testing.md#工程4-9-6の一括編集とドラッグ)では
  開始・移動・確定を分けて計測しました。

共通の処理は util に置きます。登録や検索、ツリーの更新範囲、非表示の行をいつ接続するかは
tools 側で判断します。照会結果を共有する範囲はまず1回の更新または操作内に限定し、
次の選択や編集に古いノード・値・検証結果を持ち越しません。

[工程4-9-7](node_operator/testing.md#工程4-9-7の非表示行と再表示)では、tools が隠れた行の
Binding を `dispose()` し、再表示時に新しい Binding を接続します。別のグループの表示判定に
必要な属性は監視を保ちます。グループの初期化は行の作成状況にかかわらず属性定義をもとに処理します。

#### 工程4-9-7の追加計画

工程4-9-8の総合確認に進む前に、tools 側で次の順に属性行の表示と監視を見直しました。
シーンの属性定義、一括編集・初期化の対象、UI を開かずに使う Python API は維持します。

- **4-9-7-1（実装済み）**　代表の `fin`・`part`・`wide` が OFF のとき、該当グループは先頭の
  Bool 行だけを表示します。各本体の値を保持し、ON に戻すと最新値を取得します。
- **4-9-7-2（実装済み）**　表示される行と、その表示判定に必要な属性だけを監視します。
  `partType` は Part を展開して `part` が ON の間、`overrideRGBColors` は Draw Override の
  展開中に必要です。`drawStyle` は Draw を閉じても Template が開いていれば監視し、
  両方を閉じた場合は解除します。開き直すときは現在の代表の方式で接続する行を決めます。
- **4-9-7-3（検証済み）**　[タブ往復の時間と非表示中の負荷](node_operator/testing.md#工程4-9-7の追加検証)を
  比較し、同じ選択で一度開いたタブの Binding を維持する方式を継続します。毎回解除すると
  非表示中の再読込は省けますが、3タブを1往復するたびに全展開で76行の再接続が必要です。
  非表示中に編集対象が変わったタブは従来どおり接続を外し、再訪時に現在の対象を接続します。

どの行を表示・監視するかは tools が決めます。util は既存の Binding の破棄と
[行の再利用](../ui/README.md#行の再利用)を提供し、今回の計画では共通部品への更新保留機能の追加は行いません。

### 工程4-10 属性編集の追加調査と高速化

[工程4-9-8の総合比較](node_operator/testing.md#工程4-9-8の総合比較)で残った課題を、
第5段階に入る前に[工程順](node_operator/roadmap.md#工程4-10-属性編集の追加調査と高速化)に調べます。
最初に Maya 2025 本体での `bdChannelBox` の1,000件選択を調べ、次に代表変更時の属性行の接続、
大量選択時のシェイプ照会、ドラッグ開始時の突発的な遅延を扱います。

tools が両ツールの計測、選択同期と表示の更新を担当します。util では共通の属性行や Binding、
シェイプ照会、ドラッグ編集に原因があるかを切り分け、汎用化できる改善を扱います。
例えば、同じ Cube の複数の属性行でノードの解決や監視登録が重複する場合は、
ノード単位で共有できる処理と、値・ロック・入力接続など属性ごとに必要な処理を分けます。

[工程4-10-5の計測](node_operator/testing.md#工程4-10-5の大量選択とシェイプ照会)では、
形状表示と候補判定で親直下の調査を共有し、次の選択操作で全対象を再照会することを確認しました。
代表を含む999件を維持して1件を入れ替えた場合、本体の操作オブジェクトの取得に
親直下の調査時間の約6割を使っていました。[工程4-10-6](node_operator/testing.md#工程4-10-6のシェイプ照会の高速化)
では [`ShapeQuery.summaries`](#形状表示と複数候補の事前確認) を使い、1回の更新内で
親の実体と直下の調査結果を共有します。次の選択操作では対象を取り直し、編集の実行時も再検証します。

[工程4-10-7](node_operator/testing.md#工程4-10-7のドラッグ開始時の遅延) では、
ドラッグ開始時の対象と値の取得、操作量の表示、直後のイベント処理を分けて調べました。
仮反映と確定に必要な検証は維持し、共通部品から Maya の遅延処理を強制実行する変更も行いません。

[工程4-10-8の総合確認](node_operator/testing.md#工程4-10-8の総合確認) では、
3版の standalone で1,000件の形状照会が約34～39 ms から約13～17 ms に短縮しました。
親直下の調査は選択先ごとに1回です。選択変更をまたぐキャッシュは、改名・削除や
同名での再作成に追従するための監視が増えるので導入しません。
照会時の削除候補は参考情報とし、編集時に改めて全対象の状態を確認します。

### 工程4-11 ラダーによる仮反映

`bdCtrlShpEditor` ではStep欄のある数値行から加算・乗算の
[共通ラダー](../ui/README.md#工程4-11-ドラッグ中のラダー)を使います。
段の表示と移動距離の解釈は `bd_util.ui`、編集対象の選別はツール、Cube の両版への
仮反映・確定・取消は `bd_util.maya.ctrl_shp` が担当します。

加算では、同じ型・単位の各行で区間ごとの増減量を合計します。
表示単位から公開単位（距離は cm、角度は度）に換算し、編集可能な全属性のロングネームと
累積増減量を `ValueDragEdit.preview_deltas()` に渡します。各本体の開始値に加算し、
上下限に達した本体だけを範囲内に収めます。次の仮反映も開始値が基準です。

次の例では `geoOffsetX` のStepを1から0.1に、`geoOffsetY` を0.5から0.05に切り替えます。
各行で最初に3回、次の段でさらに2回加算し、合計3.2 cmと1.6 cmの変更を一度に確定します。

```python
edit = ctrl_shp.ValueDragEdit("arm", "hand", names=("geoOffsetX", "geoOffsetY"))
try:
    edit.preview_deltas({"geoOffsetX": 3, "geoOffsetY": 1.5})
    edit.preview_deltas({"geoOffsetX": 3.2, "geoOffsetY": 1.6})
    result = edit.commit()
finally:
    edit.cancel()
```

段の変更だけではシーンに書き込まず、編集を確定しません。ドラッグ中は開始時に取得した
対象を使い、移動ごとの本体再取得を避けます。外部変更の検出と確定前の再検証は維持します。
複数の段を使っても、解放時に変更分を1回の Undo にまとめます。
取消時や全対象が開始値に戻った場合は履歴を作りません。UI を開かない編集も引き続き扱います。

[乗算](#倍率編集のプレビュー)では `ValueScaleEdit` の `minimum` と `maximum` を
`ValueDrag.set_factor_range()` に渡します。感度を切り替えても単位をまたいで共通の
正の倍率を使い、`factor_changed` で受けた制限後の倍率を `ValueScaleEdit.preview()` に
渡します。例えば×2の段で左へ150 px、×10の段で右へ150 px動かすと累積倍率は5です。
整数の開始値が3なら、途中で1.5を2に丸めても最後は3の5倍の15になります。

### 工程4-12 カラー編集と一括反映

bdCtrlShpEditorの表示タブでは、パレットとカラーピッカーに加え、
数値入力、ホイール、Sliderや属性名からのドラッグなどで本体の色を編集したときも、
編集した属性に応じて次の値を同じ操作で反映します。

| 操作元 | `overrideEnabled` | `overrideRGBColors` |
| --- | --- | --- |
| `overrideColor` | `True` | `False`（インデックス） |
| `overrideColorR`、`overrideColorG`、`overrideColorB`、`overrideColorA` | `True` | `True`（RGB） |
| [`overrideDisplayType`](#本体の表示設定と角の描画) | `True` | 各本体の設定を維持 |

`set_values`、`add_values`、`multiply_values`、`divide_values` では、`linked_values` に
別の属性と絶対値を指定すると、[一括編集と復旧](#一括編集と復旧)の対象に含めます。
次の例では、各本体のAだけを半分にし、上書きとRGBモードを有効にします。

```python
from bd_util.maya import ctrl_shp

ctrl_shp.multiply_values(
    "arm", "hand",
    values={"overrideColorA": 0.5},
    linked_values={"overrideEnabled": True, "overrideRGBColors": True},
)
```

- 連動させる操作と属性は呼び出し側で決めます。省略時は従来どおり指定した属性だけを変更します。
  同じ属性を編集対象と連動対象の両方に指定すると `ValueError` になります。
- 本体ごとに編集可能な対象が1つでもあれば、同じ値の再入力でも連動します。
  ロックや入力接続で必要な設定にできない本体は除外し、`skipped` に理由を返します。
  指定値に一致している設定は、ロックや接続をそのままにして利用できます。
- `ValueDragEdit` と `ValueScaleEdit` も同じ引数を受け取ります。編集値に変化がある間だけ
  連動し、全て開始値に戻した場合や取消時は、各本体の設定も復元します。
  複数の本体でも色・有効状態・モードを1回のUndoで各開始値へ戻せます。

親の設定、編集していない色成分、別のモードで保持している色は維持します。
表示同期や選択のみで値を変更しません。共通部品の変更は
[工程4-12のUI計画](../ui/README.md#工程4-12-属性編集uiの共通化)を参照してください。

## 第5段階 変形とフォーカス範囲

[開発順](node_operator/roadmap.md#第5段階-変形とフォーカス範囲)と
[Maya 2025／2026／2027 の総合確認](node_operator/testing.md#工程5-15-総合確認)を参照してください。
第5段階の操作対象は次の2役で、それぞれ親の直下に最大1つです。形状の拡充は第6段階です。

| 役割 | 通常版 | 変形版 |
| --- | --- | --- |
| 本体（Main） | `bdCtrlShp_Cube` | `bdCtrlShp_DeformableCube` |
| フォーカス範囲（Focus） | `bdCtrlShp_FocusBoundingBox` | `bdCtrlShp_DeformableFocusBoundingBox` |

**型の選び方**　本体とフォーカスは個別に選びます。親の変換に追従するだけなら描画負荷の低い
通常版を使います。変形版は変形入力に接続して使う前提とし、性能の評価でも接続中の再生を
重視します。接続を設定する途中や一時的に切断した状態でも変形版を保持できます。
[調整枠の再生時間の比較](node_operator/testing.md#5-16-5-調整枠を表示したときの再生負荷)には
未接続時の負荷も記録しています。

### 工程5-0 フォーカス範囲の変形版

`bdCtrlShp_DeformableFocusBoundingBox`（`0x00142761`）を追加しました。
変形が必要な親だけで新しい型を使います。通常版の型 ID は `0x00142720` のままです。
両版とも Axis・Offset の8属性と調整用の線を制御する `showShape` を持ち、
変形版には本体と同じ[変形入力](#変形入力と接続方式)を追加します。
本体と Focus の通常版・変形版は独立に選べます。

Axis と Offset が決めるローカルの箱に選択中の変形を一度適用し、変形した8頂点を含む
境界を返します。回転や負の倍率も考慮し、`showShape` が OFF でもフォーカス範囲は更新します。
ON 時は元の箱の8頂点を変形して12辺を表示するので、回転後の向きや傾きも確認できます。
OFF 時は調整用の線の描画データ生成を省きます。通常版は Geometry Override、
変形版は [SubScene Override](#工程5-16-5-変形版フォーカスの調整枠) を使います。

[Maya での作成例](../../README.md#変形するフォーカス範囲)のほか、
`bd_nodes.create.bdCtrlShp_DeformableFocusBoundingBox` と `bd_nodes.existing.bdCtrlShp_DeformableFocusBoundingBox`
から利用できます。`ctrl_shp.shape_state()` では両版を補助シェイプとして認識します。
`state.deformable` は本体の状態です。フォーカスの版は `capture_settings()` で個別に確認できます。

### 工程5-1 本体とフォーカス範囲の設定取得

`capture_settings(*controllers)` は親の指定順と重複を保った `ControllerSettings` のタプルを
返します。`shape_state()` と同じ親を指定できます。親の直下を一度調べ、同名の `axis1` や
`offset1P` も本体の `main` とフォーカス範囲の `focus` で独立して読み取ります。

```python
from bd_util.maya import ctrl_shp

for settings in ctrl_shp.capture_settings("Rig:L_arm_ctrl", "Rig:R_arm_ctrl"):
    for item in (settings.main, settings.focus):
        if item is None:
            continue
        print(settings.controller_path, item.node_type, item.name)
        print(dict(item.values)["offset1P"])
        if item.deformation is not None:
            print(item.deformation.deform_type)
            for link in item.deformation.connections:
                print(link.source_name, link.source_path, link.destination)
```

- `main` は `MainSettings`、`focus` は `FocusSettings` です。存在しない役割は `None`、
  同じ役割が複数ある場合は `ValueError` です。`main.shape_type` から本体の形状名を取得できます。
- 片方だけを調べる場合は `capture_main_settings(shape)` または `capture_focus_settings(shape)`
  を使います。`name` は名前空間を除いた短名、`values` は静的な設定値です。フォーカス範囲では
  `showShape`、`axis1`・`axis2`、各軸の正負のオフセット6項目を保持します。
- `attribute_groups()` と `attribute_definition()` には本体名または `"FocusBoundingBox"`
  を指定します。`deformable=True` で軸カラー以外は `Deform` グループと `deformType` を含めます。
  変形入力の接続先には値を入力しないため、属性行の定義から外しています。
- 通常版の `deformation` は `None`、変形版は未接続でも `DeformationSettings` を持ちます。
  `deform_type` は Matrix、Scale、Quat、Rotate の順に 0～3 です。`connections` には現在の
  タイプで使わない入力も含め、直接接続だけを保持します。未接続の手入力値や接続の評価値は
  取り込みません。既存の値・接続・選択・Undo 履歴は変更しません。
- `capture_deformation_settings(shape)` で変形設定だけを取得できます。
  `connection_mode("deformScale")` は一括、成分別、混在、未接続の順に `"compound"`、
  `"components"`、`"mixed"`、`None` を返します。`deformQuat` と `deformRotate` にも対応します。
- `DeformConnection` は変換ノードも含めた直接の接続元を `source_node`（`MObjectHandle`）、
  親属性と論理インデックスを含む属性パスを `source_path`、接続先の属性名を `destination` に
  保持します。`source_name` は取得時の表示用です。接続元の実体は参照前に `isValid()` を
  確認し、削除後に同名で作られた別ノードと区別します。シーン内で使う一時情報です。

`set_shape()` で本体のない親に `main_settings` を渡すと、変形の指定を省略したときに
保存した版で再作成します。通常版に限定する場合は `deformable=False` を指定します。

### 工程5-2 追加属性の保護と安全な削除

`preview_delete_shapes()` で削除範囲を確認し、`delete_shapes()` で削除します。
いずれも `scope` の指定が必須です。親の指定形式は `shape_state()` と同じです。
重複する親は最初の指定だけを使い、引数に親がなければ何もしません。

| `scope` | 削除する子 | 残すもの |
| --- | --- | --- |
| `"all"` | 本体（全32形状）とフォーカス範囲。各役割とも通常版・変形版に対応 | 親と管理外の子 |
| `"focus"` | フォーカス範囲のみ。通常版・変形版に対応 | 本体、親と管理外の子 |

```python
from bd_util.maya import ctrl_shp

controllers = ("Rig:L_arm_ctrl", "Rig:R_arm_ctrl")
preview = ctrl_shp.preview_delete_shapes(*controllers, scope="focus")
for item in preview.changes:
    print(item.controller_path, item.action, item.reason)

if preview.would_change:
    ctrl_shp.delete_shapes(*controllers, scope="focus")
```

- 事前確認は読み取り専用です。削除予定の子にユーザー追加属性があれば、
  未接続・非表示・ロック中でも親ごと `skipped` に入ります。`"all"` では片方にだけ
  追加属性があっても両方を残します。`"focus"` では残す本体の追加属性は対象外です。
- 実行すると除外した親、シェイプと属性名を Maya に警告し、残りをまとめて処理します。
  全件除外や変更不要で Undo 履歴は増えません。`set_shape(shape_type=None)`
  にも同じ保護が適用されます。呼び出し側が除外分を先に取り分けるときは
  `preview.warn_skipped()` で同じ形式の警告を出せます。
- ロック・参照・共有インスタンス・役割の重複、切断先のロックなどは `errors` に入ります。
  保護により除外した親のシェイプと削除予定のシェイプが直接つながる場合も、
  保護側の配線を残すため全体を中止します。
- コマンド内でも再確認し、全対象の直接の入出力を重複なく切断して反映します。
  接続が残っていないことを確認してから削除を予約します。片方の子だけが残るような
  途中失敗では、確定した削除と切断をまとめて巻き戻します。
- **明示的な削除では配線を自動保存しません。** 1回の Maya の
  Undo でシェイプ・配線・子の並びを復旧し、Redo で削除を再現できます。
  設定を退避して再作成する場合は、[工程5-14](#工程5-14-本体とフォーカスの一時保持)を参照してください。

### 工程5-3 通常版と変形版の切り替え

| 目的 | 事前確認 | 実行 |
| --- | --- | --- |
| 本体を変形版 Cube に揃える。なければ作成する | `preview_shape(*parents, shape_type="Cube", deformable=True)` | `set_shape(*parents, shape_type="Cube", deformable=True)` |
| 既存の本体だけを通常版にする | `preview_deformable(*parents, deformable=False)` | `set_deformable(*parents, deformable=False)` |
| 既存のフォーカスだけを変形版にする | `preview_deformable(*parents, role="focus", deformable=True)` | `set_deformable(*parents, role="focus", deformable=True)` |

`deformable=True` は変形版、`False` は通常版です。`set_shape()` で指定を省略すると、
既存の本体は形状変更時も通常版・変形版の区別を保ち、新規作成は退避した設定がなければ通常版になります。
`set_deformable()` では指定が必須です。`role` は本体の `"main"` が既定で、
対象の役割がない親と同型の親は `unchanged` です。フォーカスの新規作成には [`set_focus()`](#工程5-11-フォーカスの作成削除先頭移動) を使います。

次の例では、変形版 Cube を通常版に切り替え、後で元の変形タイプと入力接続を戻します。
通常版で調整した色や大きさは、変形版に戻した後も残ります。

```python
from bd_util.maya import ctrl_shp

parents = ("Rig:L_arm_ctrl", "Rig:R_arm_ctrl")
saved = {
    item.controller_path: item.main
    for item in ctrl_shp.capture_settings(*parents)
    if item.main is not None and item.main.deformable
}
ctrl_shp.set_deformable(*saved, deformable=False)
# ここで通常版の形状や色を編集できる
ctrl_shp.set_deformable(*saved, deformable=True, settings=saved)
```

- 一時保持は呼び出し側の責務です。上の例は通常版にない入力を警告します。
  [退避した入力だけ警告を省く](#工程5-17-シェイプ置換時の警告条件の整理)には、
  OFF 時に `retained_inputs` で退避内容を渡します。フォーカスの場合は `item.focus` を保持し、
  `role="focus"` を指定します。親を改名・移動した場合は現在のフルパスをキーにします。
- 同じ役割の現在の設定を優先し、不足する項目だけを退避情報、次に初期値から補います。
  退避中に改名された接続元は実体を追跡し、消失時は同名の別ノードへつながず警告して
  初期値を残します。未接続の変形入力の手入力値は復元しません。
- 置換中は元のシェイプの名前空間、名前、子の位置を維持します。全親の作成後に
  [互換性のある入出力](#削除前の保護と接続の復元)を復元し、対応しない配線は両端と理由を
  Maya に警告します。`visibility` などの一般属性の配線は、その場の置換でのみ復元します。
  `capture_settings()` に一般属性の配線は含まれません。
- 追加属性のある置換対象は親ごとに除外します。処理途中で予定した接続を戻せない場合は、
  新規作成も含めて全件を巻き戻します。成功した一括操作は1回で Undo／Redo できます。

### 工程5-4 変形入力の編集

`DeformInputs()` は本体、`DeformInputs(role="focus")` はフォーカスを編集します。
同じインスタンスを使う間、親の実体ごとに接続方式と未使用の配線、手動切断した候補を覚えます。
ツールの登録情報やシーン、外部ファイルには記録しません。

```python
from bd_util.maya import ctrl_shp

parents = ("L_arm_ctrl", "R_arm_ctrl")
ctrl_shp.set_shape(*parents, shape_type="Cube", deformable=True)
inputs = ctrl_shp.DeformInputs()
inputs.set_type(*parents, deform_type=1)
inputs.connect(*parents, destination="deformScale", source="driver.scale")
inputs.set_mode(*parents, group="deformScale", mode="components")
inputs.disconnect(*parents, destination="deformScaleY")

# 一括に戻して再び成分別を選んでも、Y は未接続で初期値 1 のまま
inputs.set_mode(*parents, group="deformScale", mode="compound")
inputs.set_mode(*parents, group="deformScale", mode="components")
print(inputs.mode(parents[0], group="deformScale"))
print(inputs.candidate(parents[0], destination="deformScaleY"))
inputs.reconnect(*parents, destination="deformScaleY")
```

| 操作 | 対象と動作 |
| --- | --- |
| `states(*parents)` | 指定順で対象の変形版ごとに1回ずつ、実際の配線と方式・再接続候補をまとめて取得 |
| `set_type(*parents, deform_type=...)` | Matrix は 0、Scale は 1、Quat は 2、Rotate は 3。他タイプの入力・配線は維持 |
| `connect(*parents, destination=..., source=...)` | 直接入力を新規接続・差し替え。指定に応じて一括または成分別に切り替え、同じ接続の再指定は変更なし |
| `set_sources(*parents, sources=...)` | 複数の入力を1回の操作で変更。`None` を指定した欄は配線と再接続候補を消去して初期化 |
| `disconnect(*parents, destination=...)` | 指定した直接接続を切断し、未接続になった入力だけ初期化。手入力だけの属性は維持 |
| `candidate(parent, destination=...)` | 手動切断・欠損時の候補を `DeformConnection` で取得。直接接続中や候補なしは `None` |
| `reconnect(*parents, destination=...)` | 候補があり未接続なら元の変換経路を復元。消失した接続元は警告し、初期値と候補を維持 |
| `reset(*parents, destination=...)` | 接続を外し、手入力値と候補も初期化。複合親は各子を含み、省略時は全入力を初期化。変形タイプは維持 |
| `mode(parent, group=...)` | 一括 `"compound"`、成分別 `"components"`、既存の混在 `"mixed"` を照会。対象なしは `None` |
| `set_mode(*parents, group=..., mode=...)` | Scale・Quat・Rotate の一括／成分別を親ごとに切り替え。初回だけ[自動変換](#変形入力と接続方式)を試みる |
| `restore(*parents, settings=...)` | 現在の親フルパスをキーに `DeformationSettings` を指定し、タイプと全入力を復元。未接続の入力は初期値、指定のない親は維持 |

接続先には下表のロングネームを使います。接続元は `driver.worldMatrix[0]` のような
ノード名付きの属性名か `MPlug` です。`deformRotateOrder` はノード名だけでも
`rotateOrder` を選びます。回転順序には項目名と番号が合う `rotateOrder` だけを許可します。
数値入力は整数・浮動小数・角度・距離を受け付け、Bool・Enum・Time を除外します。
配列は単独の要素を指定します。複合配列は既存配線の保持に限定します。

接続元の候補を調べるには、`bd_util.maya.attr.connection.source_candidates(node, destination)`
へ接続元ノードの `MObject` と接続先の `MPlug` を渡します。
[`AttributePicker`](../ui/README.md#属性とインデックスの指定) と同じ順の
`tuple[SourceCandidate, ...]` が返ります。候補の `name` はロングネームで、同名の属性が
複数ある場合は親を区別できる相対パスです。`is_array` が真なら接続時に番号も指定します。
`priority` は同型・同単位が 0、単位変換不要の互換型が 1、変換を伴う型が 2 です。
同じ優先度では属性の定義順を維持します。新規接続と同じ型判定を使いますが、ロックや
ノード固有の制約までは調べません。例えば `worldMatrix` は実在するインスタンスの番号を使います。

工程5-10の接続欄では `states()` の結果を複数の行で共有します。各 `DeformInputState` の
`shape` は変形版の実体、`settings` は照会時の変形設定です。方式を切り替えた後は再取得します。
`mode(group)` は直接接続がない場合もその親の方式を返します。`candidate(destination)`
は未接続の入力に残した候補を返します。配線と候補のどちらも `DeformConnection.source_plug()`
で単位変換前のプラグを参照できます。消失時は `None`、`skip_conversion=False` では
変換ノードを含む直接の接続元を返します。

```python
inputs.set_sources(
    *parents,
    sources={"deformScaleX": "driver.sx", "deformScaleY": None},
)
for state in inputs.states(*parents):
    print(state.mode("deformScale"))
    for link in state.settings.connections:
        print(link.destination, link.source_plug())
```

この例では X を接続し、Y を初期化して、成分別の Z は維持します。一括から切り替わる場合は
一括接続を退避し、既に保存済みの成分別の設定があれば引き継ぎます。指定を消去しても
反対の方式の記録は維持します。一括の属性とその子を同時に指定すると全件を変更前に拒否します。

```python
saved = {
    item.controller_path: item.main.deformation
    for item in ctrl_shp.capture_settings(*parents)
    if item.main is not None and item.main.deformation is not None
}
inputs.reset(*parents)
inputs.restore(*parents, settings=saved)
```

`capture_settings()` から復元できるのはシーン上の変形タイプと直接接続です。
`reset()` で破棄した非アクティブな方式や手動切断の候補は含みません。
既に混在する配線は照会してから `set_mode()` で選択してください。
`restore()` では新たに混在する配線を作れません。

対象の変形版がない親はスキップし、重複する指定は先頭だけを使います。
ロック・共有・参照などで編集できない対象や不正な接続先があれば、変更前に全体を中止します。
1操作で複数の親をまとめて Undo／Redo できます。シーンに変更がない方式の選択は
インスタンス内だけに反映され、Undo 履歴を増やしません。
旧版の `bdUtilCommands.py` がロード済みの場合は、Maya を再起動してください。

### 工程5-5 変形版に戻した後の候補

通常版を使っている間に接続元が消失すると、変形版へ戻すときに警告が出て、
該当入力は初期値のままになります。置換が成功した親に対し、直後に
`DeformInputs.remember_restored()` を呼ぶと、復元できなかった入力の接続元を
`candidate()` で確認できます。すべての成分が未接続になっても成分別の指定が残ります。

変形版の本体を通常版にしてから戻す例です。実際の編集では、変形入力の操作に使っていた
`DeformInputs` を引き続き使います。

```python
from bd_util.maya import ctrl_shp

inputs = ctrl_shp.DeformInputs()
parent = "L_arm_ctrl"
saved = ctrl_shp.capture_settings(parent)[0].main
if saved is not None and saved.deformation is not None:
    ctrl_shp.set_deformable(parent, deformable=False)
    # 通常版での作業後、現在の親のフルパスに対応させる
    path = ctrl_shp.shape_state(parent).controller_path
    ctrl_shp.set_deformable(parent, deformable=True, settings={path: saved})
    inputs.remember_restored(parent, settings={path: saved.deformation})
    print(inputs.candidate(parent, destination="deformScaleX"))
```

実際に接続された入力の古い候補は消し、それ以外の手動切断の候補と別方式の配線は保ちます。
この照合はシーンや Undo 履歴を変更せず、同じ警告を繰り返しません。
フォーカスでは `role="focus"` と `capture_settings()` の `focus` を使います。

接続元のシェイプも置換した場合は、成功したシェイプの新旧の `MObjectHandle` を
`inputs.remap_sources({old: new})` に渡します。別方式に退避した配線と手動切断の候補が
新しい実体を参照し、Undoで元の実体に戻っても追跡できます。
呼び出し側で個別に持っている `DeformConnection` は `link.remap_source({old: new})`
の戻り値を保存し、再使用時に `link.remap_source()` で現在有効な実体を確認できます。
同名の新規ノードは対応に含めません。

### 工程5-6 変形可能状態の照会と共通属性の編集

形状表示と同じ [`ShapeQuery`](#形状表示と複数候補の事前確認) で切り替え可否を調べられます。
`query.preview_deformable(deformable=True)` は本体の変形を有効にする場合、
`query.preview_deformable(role="focus", deformable=False)` はフォーカスの変形を
無効にする場合の事前確認です。親の直下を再走査せず、役割がない親や既に指定の版の親は
`unchanged` として返します。実行時は `set_deformable()` が対象を調べ直します。

通常版と変形版の Cube をまとめて、形状・描画・表示の共通78属性を編集できます。
[一括編集、初期化](#一括編集と復旧)、加算・乗算ドラッグでは、編集のたびに必要な属性の
型・単位・列挙項目をノード型ごとに一度照合します。変形版の `get_values()` に含まれる
`deformType` や接続専用の変形入力は対象外です。これらは [`DeformInputs`](#工程5-4-変形入力の編集)
で操作します。

### 工程5-11 フォーカスの作成・削除・先頭移動

フォーカスだけを変更します。OFF では本体のない親からも削除できます。既にあるフォーカスの位置を
直す場合は、明示的に `move_focus_first()` を実行します。対象を省略した場合、
全件が変更不要の場合、全件が保護対象の場合は履歴を増やしません。

親を選択して F キーで寄ると、先頭のフォーカスからはみ出した本体も範囲に含まれます。
本体を枠内に収め、位置や大きさを変えるときは必要に応じて枠にも変形を適用してください。
調整後に `showShape` を OFF に戻しても範囲は有効です。
[1,000件での再生比較](node_operator/testing.md#調整枠の表示と再生時間)では、
特に変形入力が接続された調整枠を全件表示すると負荷が増えました。

| 目的 | 事前確認 | 実行 |
| --- | --- | --- |
| 本体にフォーカスを追加 | `preview_focus(*parents, enabled=True)` | `set_focus(*parents, enabled=True)` |
| フォーカスだけを削除 | `preview_focus(*parents, enabled=False)` | `set_focus(*parents, enabled=False)` |
| 既存のフォーカスを最初のシェイプに移動 | `preview_move_focus_first(*parents)` | `move_focus_first(*parents)` |

- 新規作成時は通常版を作り、既存のシェイプの前に置きます。シェイプより前の transform は
  そのままです。管理外の子を含め、他の子の相対順を保ちます。既存の役割・版・名前・順序は
  再度 ON にしても変わりません。本体のない親には追加しません。
- `ShapeQuery` でも上の事前確認を使えます。`ShapeSummary.first_shape_index` は全ての子を
  基準にした最初のシェイプの位置（0始まり）です。`ShapeState.focus_is_first` は先頭なら
  `True`、後ろなら `False`、フォーカスなしなら `None`、複数なら `ValueError` です。
  移動が必要な場合の `ShapeChange.action` は `"reorder"` です。移動では削除を伴わないため、
  追加属性や接続を持つフォーカスも同じ実体のまま移動できます。
- OFF では[削除前の保護](#工程5-2-追加属性の保護と安全な削除)を適用し、
  追加属性のあるフォーカスを親単位で除外します。残す本体の追加属性は対象外です。
  変形入力以外の接続は設定に含まれないため、両端を Maya に警告します。
  削除を Undo すると、これらの配線も含めて元に戻ります。

共通 API では再作成に使う `FocusSettings` を呼び出し側で保持します。以下は
対象の両方に本体がある場合の例です。3つの操作はそれぞれ1回で Undo できます。

```python
from bd_util.maya import ctrl_shp

parents = ("L_arm_ctrl", "R_arm_ctrl")
ctrl_shp.set_focus(*parents, enabled=True)
saved = {
    record.controller_path: record.focus
    for record in ctrl_shp.capture_settings(*parents)
    if record.focus is not None
}
ctrl_shp.set_focus(*parents, enabled=False)
ctrl_shp.set_focus(*parents, enabled=True, settings=saved)
```

設定のキーには作成時点の親のフルパスを使います。短名、軸、6面の距離、調整枠の表示と、
変形版では変形タイプと全タイプの入力接続を戻します。作成対象同士に直接の変形接続がある場合は、
削除前に取得した各フォーカスの `MObjectHandle` も同じキーで `originals` に渡します。
Undo 履歴を消した後でも、[同時に復元する対象](#工程5-14-本体とフォーカスの一時保持)の中で照合します。
接続元が失われた場合は初期値を維持して警告し、同名の別ノードを使いません。

削除時の `on_deleted` では、一時記録を更新する関数に実行後と Redo 後は `True`、
Undo 後は `False` を渡します。ここではシーンを編集せず、破棄済みの呼び出し側を保持しないようにします。
これらの操作は `bdUtilCommands.py` の `bdEditCtrlShpFocus` で実行します。
旧版をロード済みのときは作業中のシーンを保存し、Maya を再起動してください。

### 工程5-12 フォーカスの属性編集

[本体の一括編集](#一括編集と復旧)に `role="focus"` を指定すると、親直下にある
通常版・変形版フォーカスだけを編集します。指定を省略した場合は `role="main"` で、
先頭にフォーカスがあっても本体を編集します。`get_values()` は引き続きシェイプそのものを受け取ります。

```python
from bd_util.maya import ctrl_shp

parents = ("L_arm_ctrl", "R_arm_ctrl")
ctrl_shp.set_values(*parents, role="focus", values={"showShape": True, "offset1P": 2.5})
focus = ctrl_shp.focus_bounding_box(parents[0])
if focus is not None:
    print(ctrl_shp.get_values(focus, "showShape", "offset1P"))
ctrl_shp.reset_values(*parents, role="focus", groups=("Axis", "Offset"))
```

- `attribute_groups("FocusBoundingBox")` の `Display`（`showShape`）、`Axis`（2軸）、
  `Offset`（6面、cm）の9項目が対象です。調整枠の表示を切り替えても `visibility` や
  変形設定は変わりません。`deformType` と変形入力は [DeformInputs](#工程5-4-変形入力の編集) を使います。
- `attribute_editability()`、`set_values()`、`reset_values()`、`add_values()`、`multiply_values()`、
  `divide_values()`、`can_negate_values()`、`negate_values()`、`ValueDragEdit`、`ValueScaleEdit` で
  同じ `role` を指定できます。フォーカスのない親やフォーカスが複数の親は編集から除外し、
  本体の同名属性には書き込みません。
- 複数の親・属性をまとめた操作は1回の Undo で戻せます。ロックや入力接続は維持し、
  全件が同値または除外なら履歴を増やしません。

### 工程5-13 範囲取得と変形設定のコピー

通常版または変形版の本体が1つある親を指定します。[全形状の範囲取得](#工程6-6-全形状の変形前の範囲取得)には
使用する Maya に対応した工程6-6以降の `bdUtilNodes.mll` が必要です。旧版は Maya を終了してから更新します。

```python
from bd_util.maya import ctrl_shp

parents = ("L_arm_ctrl", "R_arm_ctrl")
bounds = ctrl_shp.base_bounds(parents[0])
print(bounds.min, bounds.max)
result = ctrl_shp.fit_focus(*parents, mode="shape")
for item in result.skipped:
    print(item.controller_name, item.name, item.reason)
```

`base_bounds()` はフォーカスがなくても `maya.api.OpenMaya.MBoundingBox` を返します。
本体がない、または複数ある場合は `ValueError` です。ネイティブの
`bdCtrlShpBaseBounds` は本体シェイプのパスを1つ受け取り、描画に使用する Line／Fill の
静的形状から最小 XYZ、最大 XYZ の順に cm で返します。親や変形入力の行列を含めず、
接続の変更も逆行列も不要です。変形によって幅が0になっていても元の幅を取得できます。

`fit_focus()` は各本体から同じ親の既存フォーカスへ6面の距離を設定します。
各軸で次の3方式から選べます。

| `mode` | 変形前の範囲が −1～5 cm の例 | 計算方法 |
| --- | --- | --- |
| `"shape"`（既定） | −1～5 | 位置と幅を維持 |
| `"center"` | −3～3 | 幅を維持し、中心だけを原点へ移動 |
| `"contain"` | −5～5 | 原点から遠い端に合わせて両側に拡張 |

フォーカスの既存の軸の符号や並びを考慮し、軸・枠表示・変形設定を維持します。
本体やフォーカスを特定できない親と、ロックなどで1面でも編集できない親は6面とも保護し、
`AttributeEditResult.skipped` に理由を返します。全親の差分をまとめて1回で取り消せます。

```python
main = ctrl_shp.DeformInputs()
focus = ctrl_shp.DeformInputs(role="focus")
focus.copy_from_main(*parents, source=main)
```

本体とフォーカスが両方とも変形版の親だけを対象にします。編集時から同じインスタンスを
使うと、シーンにある変形タイプと全タイプの接続に加えて、一括／成分別の選択、
別方式の退避情報や手動切断後の候補も複製できます。未接続の入力は初期値に戻します。
本体と同じ接続元を使い、フォーカスの範囲には触れません。設定変更は自動同期しません。

一括と成分別の混在、変更先のロック、コピー先を経由する循環を検出したときは全件を中止します。
循環の判定ではコピー先ごとに依存関係をまとめるため、別属性間でも相互依存は許可しません。
シーンの変更は一時情報と合わせて1回の Undo で戻ります。一時情報だけの変更は履歴に残りません。

### 工程5-14 本体とフォーカスの一時保持

`set_shape(..., shape_type=None)` は本体とフォーカスをまとめて削除します。
再作成に必要な設定は呼び出し側で削除前に取得します。次の例は両役がある親の
短名、版、属性値、変形タイプと各タイプの入力接続を復元します。
**変形入力以外の配線も元に戻す必要がある場合は、削除を Undo してください。**

```python
from maya.api import OpenMaya as om
from bd_util.maya import ctrl_shp

parent = "Rig:L_arm_ctrl"
preview = ctrl_shp.preview_shape(parent, shape_type=None)
preview.raise_for_errors()
preview.warn_skipped()
if preview.would_change:
    state = ctrl_shp.shape_state(parent)
    saved = ctrl_shp.capture_settings(parent)[0]
    main, focus = state.main_shape, state.focus_bounding_box
    if (
        main is not None
        and focus is not None
        and saved.main is not None
        and saved.focus is not None
    ):
        old_main = om.MObjectHandle(main.m_obj)
        old_focus = om.MObjectHandle(focus.m_obj)
        ctrl_shp.set_shape(parent, shape_type=None)

        path = saved.controller_path
        ctrl_shp.set_shape(
            parent,
            shape_type=saved.main.shape_type,
            main_settings={path: saved.main},
            focus_settings={path: saved.focus},
            originals={path: old_main},
            focus_originals={path: old_focus},
        )
```

- 復元用の4つの引数は作成時だけに指定し、親の現在のフルパスをキーにします。
  `focus_settings` は本体を新規作成し、既存のフォーカスがない親だけに適用します。
  新しいフォーカスを先頭のシェイプとして配置します。本体の置換や同じ版の再指定では
  フォーカスを追加せず、既存のフォーカスも変更しません。
- 再作成するシェイプ同士に変形接続がある場合は、関係する親を1回の呼び出しにまとめ、
  接続元が本体なら `originals` に、フォーカスなら `focus_originals` に旧実体のハンドルを渡します。
  全件を作成してから、旧実体に対応する新しいシェイプに接続します。
  Undo 履歴の消去などで旧実体が解放されたときは、取得時の設定の `original_uuid` と
  変形入力の `source_uuid` を、今回再作成した対象内だけで照合します。
  ハンドルは解放後も渡してください。シーン全体から UUID を検索する処理はありません。
  接続元を特定できなければ初期値を維持して警告します。同名の別ノードには接続しません。
- 削除と再作成はそれぞれ1回で Undo／Redo できます。削除時に指定できる
  `on_deleted` は[フォーカスの OFF](#工程5-11-フォーカスの作成削除先頭移動)と共通です。
  成功・Redo 時は `True`、Undo 時は `False` を受け取り、呼び出し側の退避情報を
  更新できます。全件除外や変更不要なら呼び出されません。
- フォーカスを先に OFF にした場合、範囲と変形設定を次の ON まで別途保持します。
  本体の再作成時はその親を `focus_settings` から外し、ON 時に `set_focus()` へ渡します。
  一時情報はシーンや JSON に保存しません。

### 工程5-16 安定性の向上と高速化

[工程5-15の総合確認](node_operator/testing.md#工程5-15-総合確認)を受け、第6段階へ進む前に
[6つの小工程](node_operator/roadmap.md#工程5-16-安定性の向上と高速化)で追加調査しました。
[工程5-16-1の調査](node_operator/testing.md#5-16-1-一括表示直後の異常終了)では、
Maya 2027 の調整枠を一括表示した直後の時刻変更で元の異常終了は再現しませんでした。
枠を隠したシーンの準備中にも別の描画処理で異常終了しており、原因は未確定です。
工程5-16-1では描画処理と操作手順を維持し、工程5-16-5でも一括表示直後と定常再生を分けて確認しました。

util はフォーカスの描画と境界の評価、汎用のシェイプ照会・配線・置換を担当します。
tools は Editor の選択変更からタブの表示更新までを計測し、UI と Python API の結果を照合します。
削除前の保護判定と変形設定の表示では同じ更新内だけ直接接続を共有し、実行時に再確認します。
削除対象の追加属性と配線の保護、外部変更への追従、復元失敗時の巻き戻し、Undo／Redo は
[総合確認](node_operator/testing.md#5-16-6-総合確認と改善前後の比較)の対象です。

変形入力を接続しない場合は通常版を使います。変形版フォーカスは入力を接続した状態で
調整枠を表示する場合の再生負荷を重視しました。調整が済んだら `showShape` を OFF にすると、
フォーカス範囲を保ったまま枠の描画を省けます。

#### 工程5-16-2 直接接続の共有

同じ画面更新の中で削除・置換の可否と変形の接続先を確認するときは、同じ
`ShapeQuery` を渡します。以下は既存の変形版フォーカスを確認する例です。

```python
from bd_util.maya import ctrl_shp

inputs = ctrl_shp.DeformInputs(role="focus")
query = ctrl_shp.ShapeQuery("Rig:L_arm_ctrl", "Rig:R_arm_ctrl")
delete = query.preview_shape(shape_type=None)
disable = query.preview_focus(enabled=False)
switch = query.preview_deformable(role="focus", deformable=False)
for state in inputs.states_for_query(query):
    print(state.settings.deform_type, state.settings.connections)
```

- `DeformInputs.states_for_query(query)` は `inputs.states(*controllers)` と同じ順で
  指定した役割の変形版だけを返します。切断候補を表示するときは編集時と同じ
  `DeformInputs` を使います。シーン上の配線だけが必要なら
  `query.iter_deformations(role="focus")` で親、シェイプ、変形設定の順に取得できます。
- 初めて必要になったときだけシェイプの直接接続を列挙します。未接続も記録し、
  削除対象から除外されたシェイプでも、変形設定の表示に必要なら取得します。
  本体のない親を除くなど対象が変わった場合は、同じ更新内で
  `ShapeQuery(*subset, share_connections_with=query)` として直接接続を共有できます。
- [形状候補の一括判定](#工程6-7-形状候補の一括判定)では追加属性と接続先のロックを共有し、
  保護する親や対象間の配線への影響は操作候補ごとに判定します。
  本体とフォーカスをつなぐ配線では、両方を削除するときは入力側だけを数え、
  片方を置換するときは対象外の端点も検査します。
- シーンの変更や次の通知をまたいで照会やイテレーターを使い回さないでください。
  変更の実行時には接続と復元用の属性パスを改めて取得し、切断直前の再照合と
  切断後の未接続確認を維持します。表示用のプラグを切断や再接続には使いません。

[照会件数と回帰テスト](node_operator/testing.md#5-16-2-直接接続の照会回数)も参照してください。

[工程5-16-3の通常版 Cube の比較](node_operator/testing.md#5-16-3-通常版-cube-の削除可否判定)では、
フォーカスや接続がなくても、1,000件選択時に削除可否の判定が第4段階より約5ms長くなりました。
追加属性の保護と直接接続の確認を維持し、計測に使ったシーンの構成を前提にした省略は行いません。

#### 工程5-16-4 一括置換の高速化

- 本体とフォーカスの設定は、各役割で定義した末端属性を対象に、一括編集と同じ型別の処理で
  読み書きします。距離は cm、角度は度で保持します。復元先の親属性・型・単位・列挙項目と
  値を照合し、同じ DG modifier に予約します。先行する予約を上書きできるよう、
  現在の値と同じ値も予約します。
- 置換先に既知の変形入力の親属性がない場合は、全属性の探索を省きます。
  それ以外の配線は親からの属性パスと配列番号を辿り、外部の接続相手の実体も確認します。
- 同じ事前確認の中でのみ、ノード型ごとの標準属性数を共有します。実体ごとの属性数を照合し、
  追加属性を持つ親は引き続き保護します。接続がないときは配線情報の組み立てを省きます。
  実行直前の確認には事前確認の結果を流用せず、追加属性と接続を調べ直します。

[一括置換と通常版 Cube の削除可否判定の計測](node_operator/testing.md#5-16-4-一括置換)も参照してください。

#### 工程5-16-5 変形版フォーカスの調整枠

`bdCtrlShp_DeformableFocusBoundingBox` は変形前の箱の8頂点と12辺を保持し、各パスの
描画行列に変形と親の移動を反映します。回転中も元の箱の向きを確認できます。
F キーには従来どおり変形後の8頂点を含むローカル境界を使い、枠の表示状態に依存しません。

型 ID、属性、作成方法は同じです。描画分類を直接調べる場合だけ
`drawdb/subscene/bdCtrlShp_DeformableFocusBoundingBox` を使用してください。
[再生時間と画像の照合](node_operator/testing.md#5-16-5-調整枠を表示したときの再生負荷)も参照してください。

### 工程5-17 シェイプ置換時の警告条件の整理

`set_deformable()` と `set_shape()` で通常版へ置換するとき、呼び出し側が保持する
変形入力を `retained_inputs` で指定できます。省略すると、通常版にない入出力は
従来どおり警告します。変形版に戻すときの `settings` や `main_settings` とは別の指定です。

```python
from maya.api import OpenMaya as om
from bd_util.maya import ctrl_shp

parent = "L_arm_ctrl"
shape = ctrl_shp.main_shape(parent)
if shape is not None:
    saved = ctrl_shp.capture_main_settings(shape)
    if saved.deformation is not None:
        ctrl_shp.set_deformable(
            parent,
            deformable=False,
            retained_inputs={om.MObjectHandle(shape.m_obj): saved.deformation},
        )
        # 通常版での作業後、保持していた変形設定を戻す
        path = ctrl_shp.shape_state(parent).controller_path
        ctrl_shp.set_deformable(parent, deformable=True, settings={path: saved})
```

- キーは置換前のシェイプの `MObjectHandle`、値は `DeformationSettings` です。
  フォーカスでは `role="focus"` とフォーカスの実体・変形設定を使います。
  設定は自動保存されません。呼び出し側で保持し、同時置換した接続元は
  [新旧の実体で追跡](#工程5-5-変形版に戻した後の候補)してください。
- 切断直前の配線と退避内容を照合します。置換先に入力がなく、接続先の実体と成分、
  直接の接続元の実体と属性パス（親属性・配列番号を含む）が一致する場合だけ警告を省きます。
  接続元が同時置換で失われる場合や、同じ属性からの未保持の出力は警告します。
- 退避中に接続元が消えた場合は復元時に警告し、入力を初期値に戻します。
  外部の接続相手の検証、追加属性の保護、削除時の警告、Undo／Redo の単位は変わりません。

### 操作と一時保持の分担

- `bd_util.maya.ctrl_shp` は Qt や Editor への登録に依存せず、親を可変長引数で受け取ります。
  役割とノード型の判定、変更の事前確認、設定・接続の取得、作成・置換・削除・復元を担当します。
  Python と UI は同じ処理を使います。
- 形状指定だけなら親ごとの変形状態を保ち、同じ型は再利用します。初回は通常版を使い、
  変形の明示指定または保存した状態の復元時だけ変形版を作ります。本体の置換では Focus を維持します。
  既存の短名を尊重し、新規作成時は[役割別の命名](#命名)に従います。
- 本体と Focus の `axis1` や `offset1P` などは、同名でも役割ごとに分けます。
  変形設定の型は共通にし、保持する内容は親と役割ごとに独立させます。
  属性の引き継ぎはロングネーム、型・単位、enum 定義と子属性の対応を照合し、
  現在の設定、呼び出し側が退避した設定、既定値の順に採用します。
- 呼び出し側が親の実体に紐付けて設定と接続を一時保持します。通常版を経由しても、
  変形タイプ、全方式の接続、接続方式ごとの退避内容を復元できる情報を返します。
  Editor の `None` では本体と Focus をともに削除し、次の作成時に各役割の有効状態も復元します。
  選択や表示の更新だけではシーンを変更しません。

### 削除前の保護と接続の復元

1. **削除対象を確定する。** 事前確認と実行直前に、置換、通常版への切り替え、Focus の OFF、
   `None` などで実際に削除するシェイプを調べます。ユーザー追加属性が1つでもあれば、
   接続の有無を問わずその親の今回の変更を除外し、シェイプ名・属性名を Maya に警告します。
   `None` で片方が保護されるときは両方を残します。残す本体にだけ追加属性があっても
   Focus 単独の置換は可能です。追加属性の複製や再作成は行いません。
2. **残る親をまとめて検証する。** 追加属性による除外は変更前に確定し、その他の親は処理します。
   ロック、参照、共有インスタンス、同じ役割の重複など、既存の中止条件は維持します。
   削除対象の設定と全入出力接続を退避し、両端が対象の接続は1本として扱います。
3. **全件の切断を反映してから削除する。** 先にすべての入出力を切断し、接続が残っていないと
   確認してから別の modifier に削除を予約します。親、接続相手、無関係な子を残します。
   [切断と削除を分ける既存例](node_operator/modifier_manager.md)と同様に連動削除を防ぎます。
4. **全件を作成してから配線する。** 値を戻し、接続の両端に新旧ノードの対応を適用します。
   `None` や OFF を経由した再作成で戻せる配線は、保存した変形入力に限ります。
   通常版と変形版の置換では変形入力に加え、`visibility` など同名で互換性のある既存属性の
   入出力を復元します。配列の論理インデックス、複合属性の接続単位、単位変換経路を保持し、
   上流の共有ノードを削除したり、変換ノードを重複させたりしないようにします。
   置換先に対応する属性がない接続は、[退避済みの入力](#工程5-17-シェイプ置換時の警告条件の整理)を
   除いて元の両端と理由を警告し、確認ダイアログは出しません。
5. **操作単位で確定する。** 予定した復元に失敗するなど、処理途中の例外では実行分をまとめて
   巻き戻します。退避情報は成功分だけ更新します。複数の親、接続、子の順序の変更を含めて
   1回の Undo／Redo で戻せるようにします。全件が除外または変更不要なら履歴を増やしません。

### 変形入力と接続方式

`deformType` は Matrix を初期値とします。タイプを変更しても同じノード上の他タイプの
入力・接続を維持します。接続を切断した入力だけを次の初期値へ戻します。

| タイプ | 接続先 | 初期値 |
| --- | --- | --- |
| Matrix | `deformMatrix` | 単位行列 |
| Scale | `deformScale`、XYZ | (1, 1, 1) |
| Quat | `deformQuat`、XYZW | (0, 0, 0, 1) |
| Rotate | `deformRotate`、XYZ | (0°, 0°, 0°) |
| Rotate の回転順序 | `deformRotateOrder` | xyz |

Matrix は単独、回転順序は XYZ と独立です。Scale・Quat・Rotate は次の規則を共用します。

- 親の複合属性への「一括」と、子属性ごとの「成分別」は排他です。新規は一括を既定とし、
  既存の配線を優先します。両方に直接接続がある場合は「混在」として読み取り、
  明示的な方式選択時に反対側だけを退避・切断します。親接続から見える子と子への直接接続を区別します。
- 方式の切り替えでは現在の配線を退避・切断してから、切り替え先の記録を優先して復元します。
  初回の一括→成分別は**全成分が未設定の場合だけ**対応する子へ展開します。
  X を指定済みなら Y・Z を補完しません。意図的な未接続、手動切断後の候補、接続元の欠損も記録です。
- 成分別→一括も初回だけ、全成分が同じ接続元の複合属性に正しい順で揃い、
  単位変換を含む接続の意味を保てる場合にまとめます。異なるノード、欠けた成分、
  XY の入れ替えなどがあれば一括側は未接続にします。
- シーンに元からある手入力値は照会時に維持します。接続後の切断ではその値や評価値を戻さず、
  対象の初期値を使います。退避後の改名は実体に追従し、別の同名ノードには自動接続しません。
  接続元が消失していた場合は該当入力を初期化し、指定内容を残して警告します。

### フォーカス範囲の操作

本体がある親で Focus を ON にすると、最初のシェイプに配置し、他の子の相対順を保ちます。
標準の `visibility` は ON を維持し、調整用の線だけを `showShape` で切り替えます。
初回はノードの既定値（軸は +X／+Y、各面 0.5 cm、線は OFF）を使います。

範囲取得は要求時だけ本体の静的な形状調整を含む**変形前のローカル範囲**を求めます。
親の変換と変形入力を除き、同じ変形を二度適用しません。各軸の端を `lo`、`hi` として
そのまま使う方法、幅を保ち原点から両側へ `(hi - lo) / 2` を取る方法、
原点から両側へ `max(abs(lo), abs(hi))` を取り全体を含める方法を提供します。
調整の起点として実用的な近似を許容し、通常描画に常時の追加評価を持ち込みません。

接続のコピーでは各親の変形版本体と変形版 Focus が同じ接続元を参照します。
本体を介した配線や自動同期は行わず、通常版を暗黙に変形版へ置換しません。
接続の指定には[共通 UI 部品](../ui/README.md#第5段階-ノードと属性の選択)を利用できます。

## 第6段階 形状の拡充

**対応範囲**　[現在の形状定義](#形状と役割の判定)で識別できる本体32形状の
通常版・変形版、計64型で作成・置換・削除・属性編集・変形前の範囲取得に対応しました。
`bdCtrlShp_Gallery` は対象外です。フォーカスの2型は別の役割として維持します。
[工程6-1～6-13](node_operator/roadmap.md#第6段階-形状の拡充)の検証結果は
[全形状の総合確認と性能比較](node_operator/testing.md#工程6-13-全形状の総合確認と性能比較)にまとめました。
工程6-14の高速化に続き、[形状選択と表示の改善](#工程6-15-形状選択と表示操作性の改善)を進めています。
[撮影環境の整備](#工程6-16-アイコン撮影環境の整備)はその後に行います。

### 工程6-2 全形状の定義と設定の照会

全32形状の通常版・変形版の定義、現在値、変形入力を照会できます。
本体の作成・置換・削除と属性の一括編集は[工程6-10](#工程6-10-全32形状の操作)で同じ範囲に広げました。

`ctrl_shp.names` の定数は IDE のドット補完で選べます。`ShapeName` は32種類の名前を
列挙した `Literal` 型です。`shape_names()` は型 ID 順の `tuple[ShapeName, ...]` を返します。
変形版の名前は通常版と共通です。フォーカス、Gallery、`None`、UI の `Mixed` は含みません。
文字列での指定も維持し、未定義の名前を `shape_definition()` に渡すと `ValueError` になります。

```python
from bd_util.maya import ctrl_shp

name: ctrl_shp.ShapeName = ctrl_shp.names.COLOR_CORNER_CUBE
definition = ctrl_shp.shape_definition(name)
assert definition.scale_only and not definition.has_deform_type
assert ctrl_shp.attribute_definition(name, "cornerWidth").unit == "cm"
assert ctrl_shp.attribute_definition(name, "cornerWidth").group_name == "Corner"
for group in ctrl_shp.attribute_groups(name, deformable=True):
    print(group.name, [attr.name for attr in group.attributes])
```

[属性の共通定義](../../python/bd_util/maya/ctrl_shp/attributes.py)には全区画の候補を表示順に置き、
形状の初回照会時にその型の NodeOperator が持つ末端だけを取り出します。空の区画は作りません。
形状ごとの型、パス、単位、既定値、上下限、列挙項目を保持し、通常版と変形版は同じ静的な区画を共有します。
定義と末端名からの逆引きにシーンの実体を保持せず、Qt の起動やプラグインのロードも不要です。

```python
for record in ctrl_shp.capture_settings("Rig:L_arm_ctrl", "Rig:R_arm_ctrl"):
    main = record.main
    if main is None:
        continue
    print(main.shape_type, main.node_type, main.name)
    print(dict(main.values))
    if main.deformation is not None:
        print(main.deformation.deform_type, main.deformation.connections)
```

- `MainSettings.shape_type` は `"Circle"` などの形状名、`name` は名前空間を除いた短名です。
  `node_type` は通常版・変形版を区別した Maya の型名です。`values` には描画オーバーライド、形状、描画の順で
  静的な末端だけを保持します。手動で構築するときも、その形状の項目と範囲を検証します。
- 軸カラー4形状の変形版は `deformScale` とその成分だけを持ちます。
  `deformation.deform_type` は方式を表す 1（Scale）です。存在しない `deformType` を
  読み書きせず、`get_values()` と属性行にも追加しません。通常版では `deformation` は `None` です。
- `capture_main_settings()` は1つの本体、`capture_settings()` は親ごとの本体とフォーカス、
  `capture_deformation_settings()` は変形版の設定だけを取得します。照会で選択や Undo 履歴は変わりません。

**既存スクリプトの移行**　`CubeSettings(name, values)` は
`MainSettings(name, values, shape_type=ctrl_shp.names.CUBE)` に置き換えます。
`capture_cube_settings()` は `capture_main_settings()`、`set_shape()` の
`cube_settings=` は `main_settings=` に変更してください。
`FocusSettings`、`focus_settings=` とシーン・個人設定の形式は変わりません。

### 工程6-3 Cube と Circle の形状間の置換

`set_shape()` は指定された形状を作成し、既に本体がある親では形状か版が変わる場合だけ置換します。
`deformable` を省略すると親ごとの版を維持します。`set_deformable()` は各親の形状を保ったまま
版だけを変更し、本体のない親を除外します。

次の例では Cube の設定を控えてから Circle に変更し、後で Cube 固有の値も復元します。

```python
from bd_util.maya import ctrl_shp

parent = "Rig:L_arm_ctrl"
saved = ctrl_shp.capture_settings(parent)[0]
if saved.main is not None and saved.main.shape_type == ctrl_shp.names.CUBE:
    ctrl_shp.set_shape(parent, shape_type=ctrl_shp.names.CIRCLE)
    # Circle で調整した共通属性を優先し、Cube 固有の値だけ退避情報で補う
    ctrl_shp.set_shape(
        parent,
        shape_type=ctrl_shp.names.CUBE,
        main_settings={saved.controller_path: saved.main},
    )
```

- [共通する67項目](ctrl_shp_inventory.md#形状間で共有できる値)は置換直前の値を引き継ぎます。
  `scale1P3` などは Compound の子と独立した属性の間でも、末端のロングネーム、型、単位で照合します。
  Cube の `offset2P`・`offset2N` と Circle の `offset2` は相互変換しません。
- `main_settings` は**置換先の形状**の設定を指定します。異なる形状の設定は切断・削除前に拒否します。
  置換元にない項目は退避値、次に作成時の既定値で補います。util 単体では形状固有の値を
  自動保存しません。繰り返し往復する場合は [工程6-4の一時保持](#工程6-4-異なる形状間の設定の引き継ぎと一時保持)を利用できます。
- 本体の名前と子の位置、フォーカスの実体・設定・先頭配置を保ちます。変形版同士では変形タイプと
  現在の入力接続も引き継ぎます。手動で切断した入力が `main_settings` に残っていても接続し直しません。
  [追加属性の保護と接続の復元](#削除前の保護と接続の復元)は
  版の切り替えと共通で、1回の呼び出しによる変更をまとめて Undo／Redo できます。

### 工程6-4 異なる形状間の設定の引き継ぎと一時保持

`set_shape()` に `value_memory` を指定すると、切断前に取得した本体の設定から
今回の形状に移せない値を取り分けます。同じ辞書を使って往復すると、現在の互換値を優先し、
足りない属性を退避値で補います。例えば Cube の `scale1P2` は Circle では使わずに退避し、
Circle で変更した `geoScaleX` は Cube に戻すときもそのまま使います。

```python
from bd_util.maya import ctrl_shp

# 同じ親、同じ編集履歴で続けて置換する例
memory: dict[str, ctrl_shp.MainValueMemory] = {}
ctrl_shp.set_shape("arm", shape_type=ctrl_shp.names.CIRCLE, value_memory=memory)
ctrl_shp.set_shape("arm", shape_type=ctrl_shp.names.CUBE, value_memory=memory)
```

- 辞書のキーは実行時の親のフルパスです。新規作成・同型維持・保護対象を除き、
  異なる本体への置換が成功してから更新します。実行失敗時には元の辞書を保ちます。
  `value_memory` を省略した呼び出しの記録は残りません。
- `MainValueMemory` は不変で、親や本体を参照しません。単独の辞書は改名・同名の別実体・
  Undo／Redoに追従しません。編集ツールでは本体ごとに記録し、操作直前に対象の親だけを
  フルパスで渡してください。`bdCtrlShpEditor` の `Editor.set_shape()` はこの管理を行います。
- `shape_type=None` では `value_memory` を指定せず、削除前の `MainSettings` と記録を一緒に保持します。
  別形状で再作成する場合は `values, next_memory = memory_entry.transfer_values(saved, shape_type=target)`
  で作成先に使える静的な値と次の記録を取得できます。`saved` は削除前の本体設定、
  `memory_entry` はその本体の記録です。初回は `ctrl_shp.MainValueMemory()` を使います。
- `DeformInputs` は変形版の Cube と Circle の両方を照会・編集します。一括と成分別の選択、
  手動で切断した接続の候補も同じインスタンスで維持できます。

### 工程6-5 異なる形状の属性照会・一括編集

`get_controller_values()` は、親のフルパスごとに一括編集の対象になる属性の値を返します。
以下は `arm` が Cube、`hand` が Circle の例です。通常版と変形版を混在させられます。

```python
from bd_util.maya import ctrl_shp

parents = ("arm", "hand")
names = ("scale1P3", "scale1P2", "offset2")
values = ctrl_shp.get_controller_values(*parents, names=names)
assert tuple(values["|arm"]) == ("scale1P3", "scale1P2")
assert tuple(values["|hand"]) == ("scale1P3", "offset2")

result = ctrl_shp.set_values(
    *parents, values={"scale1P3": 0.75, "scale1P2": 0.5, "offset2": 3.0}
)
for item in result.skipped:
    if item.applies:
        print(item.controller_path, item.name, item.reason)

ctrl_shp.reset_values(*parents, groups="Offset")
```

| 指定 | Cube | Circle |
| --- | --- | --- |
| `names` を省略して照会 | 静的な78項目 | 静的な68項目 |
| `scale1P3` | 複合属性の子。親のロックも確認 | 独立した末端属性 |
| `scale1P2` | 照会・編集可能 | 照会では省略。編集は `skipped` |
| `offset2` | 照会では省略。編集は `skipped` | 照会・編集可能 |
| `groups="Offset"` で初期化 | `offset2P`・`offset2N` を含む6項目 | `offset2` を含む5項目 |

- **照会**　同じ親と同じ属性は最初の指定順を保ちます。ロック・入力接続があっても読めます。
  対象の役割がない親、複数ある親、未対応の形状や該当項目のない親は空の辞書になります。
  変形タイプは含みません。全32形状の単体照会には従来の `get_values(shape, *names)` を使います。
  単体照会ではその形状にない名前を指定すると `ValueError` になります。
- **編集**　明示した属性がその形状にだけない場合は、`AttributeTarget.applies=False` として
  除外します。同名のユーザー追加属性にも触れません。定義にある属性のロックや入力接続、
  実ノードとの定義不一致などは `applies=True` のまま `reason` で区別できます。
  指定した役割のどの対応形状にもない属性名やグループ名は、全件の書き込み前に拒否します。
- **初期化**　個別名を先に扱い、続いて各形状の区画をその形状の表示順で展開します。
  重複を除いて各末端の定義から既定値を取得します。別形状で退避中の値は変えません。
- **確定**　親ごとの現在値を使う四則演算・正負反転・ドラッグも同じ対象判定を使います。
  実行直前に本体の型・ロック・接続・変更前の値を再確認し、変更分を1回の Undo にまとめます。
  フォーカスの9項目は `role="focus"` で独立して照会・編集します。

### 工程6-6 全形状の変形前の範囲取得

`base_bounds(parent)` と `fit_focus(*parents, mode=...)` は、`shape_names()` に含まれる
32形状の通常版・変形版を扱います。Gallery とフォーカス自身は本体に含めません。
`fit_focus()` は既存のフォーカスだけを更新し、[3方式の範囲計算](#工程5-13-範囲取得と変形設定のコピー)を
親ごとに行います。取得後に本体の値を変えても枠は自動更新されません。

ネイティブコマンド `bdCtrlShpBaseBounds` は、本体の共通基底 `CtrlShpLocator` の
`baseBounds()` を呼びます。変形版でも通常版と同じ静的形状を参照します。

| 実装 | 対象 | 変形前の境界 |
| --- | --- | --- |
| `BdShpUnifiedCubeNode.cpp` | Cube | Fill の頂点があるときはその範囲、それ以外はオフセット線を含む Line の範囲 |
| `SquareShape.cpp` | Circle、円弧、立体、矢印、Gear など24形状 | 描画形式に応じた調整後の境界。未調整なら形状ごとの既定範囲 |
| `LineShape.cpp` | Line、CrossLine、CrossLine3Axis | 各線の調整後または既定の頂点範囲 |
| `ColorCubeShape.cpp` | 軸カラー4形状 | `deformScale` を掛ける前の境界 |

通常描画には範囲照会用の監視を追加しません。表示単位にかかわらず、各本体のローカル座標を
cm で返します。変形版の枠に同じ変形を接続したときも、変形が掛かるのは枠の評価時の1回です。
以前のプラグインにも同名の Cube 専用コマンドがあります。Maya を終了してから Python と
対応する `bdUtilNodes.mll` を一緒に更新してください。

### 形状名とアイコンの公開API

工程6-11から、形状が決まっている場合は定数、実行時に決まる場合は形状定義から、
同じ配布画像の絶対パスを取得できます。

```python
from pathlib import Path

from bd_util.maya import ctrl_shp

name: ctrl_shp.ShapeName = ctrl_shp.names.COLOR_CORNER_CUBE
path: Path = ctrl_shp.icons.COLOR_CORNER_CUBE
assert ctrl_shp.shape_definition(name).icon_path == path

# 変数から取得するときも、通常版と変形版で同じ画像を使う
for shape_name in ctrl_shp.shape_names():
    definition = ctrl_shp.shape_definition(shape_name)
    print(definition.name, definition.icon_path)

ctrl_shp.set_shape("L_arm_ctrl", shape_type=ctrl_shp.names.CIRCLE)
ctrl_shp.set_shape("R_arm_ctrl", shape_type="Circle")
```

- `ctrl_shp.names.CUBE` は `"Cube"` を表す文字列定数、`ctrl_shp.ShapeName` は
  本体名を列挙する `Literal` 型です。削除を表す `None` や UI の `Mixed` は形状名に含めません。
  外部から受け取った文字列は実行時にも定義と照合します。
- `ctrl_shp.icons.CUBE` は配布画像を指す `Final[Path]` とし、変数からは本体の
  `ShapeDefinition.icon_path` で同じパスを取得できます。画像の読み込みや表示は利用側で行います。
  画像は本体専用で、`FOCUS_DEFINITION` や未定義の形状の `icon_path` は `ValueError` になります。
- 定数をソースに明示し、公開名と型を IDE から補完、定義へ移動、参照検索、改名できるようにします。
  形状名、型、画像パスを調べるだけで Qt の起動やプラグインのロードは発生しません。

### 工程6-10 全32形状の操作

`editable_shape_names()` は Editor の表示順、`shape_names()` は型 ID 順です。
`ShapeQuery.preview_shapes()` の先頭は削除用の `None`、続く32件は表示順です。
各候補に共通する接続は一度だけ照会し、保護対象や接続先のロックがある場合に
置換対象の違いを照合します。実行時には最新のシーンを確認します。

`attribute_group_names("shape")` は全形状で使う区画名を表示順に返します。
特定の形状で使える区画と属性は `attribute_groups(shape_type)` で取得します。
名前を指定した照会や編集では対象に含まれる形状の分だけ属性を展開します。
例えば Cube と ArcRadial に `partType=2` を指定すると ArcRadial は `AtApex` になり、
Cube は `skipped` に `applies=False` で入ります。列挙項目がどの対象にも存在しない場合は
書き込み前に `ValueError` になります。属性自体がない場合は従来どおり非該当です。

**軸カラーの変形版**　ColorCube、ColorCornerCube、ColorCrossLine3Axis、ColorSphere は
`DeformInputState.scale_only` が真です。`DeformInputs` で他形状と一緒に編集すると、
タイプ指定と Scale 以外の接続操作は対応する本体にだけ適用します。
フォーカスへのコピーには本体が持つ Scale の設定・接続・候補を使います。

変形版を往復する呼び出し側は、置換前の入力を `capture_deformation_settings()` で控え、
保持する配線を `retained_inputs` で伝えます。`settings.for_scale()` は軸カラーに渡せる設定、
`settings.with_scale_from(current)` は元のタイプと他の入力に最新の Scale を合わせた設定を返します。
軸カラーから全入力の変形版に戻すときは、復帰先の `MainSettings` を `main_settings` に渡すと、
退避したタイプと Scale 以外の接続を補えます。現在の Scale は切断状態も含めて優先します。
退避情報がなければタイプは Scale のままです。util 単体で退避しない配線の消失は警告します。

### 工程6-10-4 変形版の描画と履歴

Maya 本体で `ctrl_shp` のコマンドが作成・復元した変形版は、次のビューの描画完了まで
`MObjectHandle` で追跡します。次のどちらかに該当するとき、履歴の変更前に
表示中のモデルビューを1つ同期更新します。

- 初回描画が済む前に同じ実体を再び置換または削除する。削除予定が確定した後、
  接続を切る前に判定します。同名でも別の実体や、追加属性などで除外された親には反応しません。
- 変形版の削除が描画に反映される前に、同じ履歴を逆向きに実行して復元する。
  削除済みの実体を参照せず、履歴に記録した印を描画完了でまとめて失効させます。

本体とフォーカスの両方、複数の親を含む操作でも更新は最大1回です。Undo と Redo では
消える側と復帰する側を入れ替えます。描画の監視は完了、ビュー破棄、シーン切替、
Maya 終了、パッケージ再読み込みで解除します。追跡情報はシーンに保存しません。

ビューのない実行、standalone、batch では同期しません。更新を停止したスクリプト内では
強制的に再開しないため、停止中の表示復元は保証できません。`cmds.createNode` や
`cmds.delete` だけで完結する操作や、描画コールバック内からのシーン編集は対象外です。
[検証と適用範囲](node_operator/testing.md#工程6-10-4-未描画の変形版と削除直後の復元)も参照してください。

### 属性構成と形状間の互換性

[工程6-1の調査結果](ctrl_shp_inventory.md)では、32形状の通常版を10通りの構成に整理しました。
変形版は28形状が4方式に対応し、軸カラー4形状は `deformType` を持たず Scale 専用です。
[形状間で共有できる値](ctrl_shp_inventory.md#形状間で共有できる値)と
[変形入力の違い](ctrl_shp_inventory.md#変形版の2種類)を分けて扱います。

[工程6-2の共通定義](#工程6-2-全形状の定義と設定の照会)を使い、
Cube と Circle の置換から順に次の規則を適用します。

| 確認する違い | 形状と属性の例 | 適用する規則 |
| --- | --- | --- |
| 末端の名前は同じで親が異なる | Cube の Compound の子と Circle の独立した `scale1P3` | 末端のロングネームと型・単位が一致すれば引き継ぐ |
| 名前が異なる | Cube の `offset2P`・`offset2N` と Circle の `offset2` | 値を合成・分解せず、別々に保持する |
| 置換先に属性がない | Cube の `scale1P2` は Circle にない | 呼び出し側が退避し、対応する型に戻ったときに使う |
| Enum の一部だけ共通 | `partType` の `AtEnd`・`AtEnds` は共通、`AtApex` は Arc 系固有 | 項目名で対応付け、相手にない項目を同じ数値の別項目に置き換えない |

- 互換性のある現在値、呼び出し側の退避値、作成先の既定値の順に適用します。
  Enum は置換時の値が自動補完した値と異なれば変更と判断します。ArcRadial → Cube → ArcRadial で
  Cube 側の自動補完だけなら元の `AtApex` を、手動で `AtEnds` に変えたら後者を優先します。
- util は互換判定と設定の取得・適用を担当します。Editor が親の実体ごとに一時情報を保持し、
  一部除外や失敗時には未変更の親の情報を保ちます。異なる型の一括編集では、
  編集できる互換属性だけを変更し、初期化には対象ごとの既定値を使います。
- 形状変更でも[保護と配線の復元](#削除前の保護と接続の復元)を適用し、親ごとの通常版・
  変形版、短名、色、描画、変形入力、フォーカスの先頭配置を維持します。
  [複数候補の事前確認](#形状表示と複数候補の事前確認)では、同じ更新内で対象と直接接続、
  共通の保護判定を共有し、候補による差だけを個別に判定します。変更直前には再確認します。
- [全形状の変形前の範囲取得](#工程6-6-全形状の変形前の範囲取得)では、接続を維持して
  静的な調整を含むローカル範囲を取得し、[通常取得と原点中心の2方式](#フォーカス範囲の操作)に使います。

### アイコンの自動生成と配布

通常版の実ノードを正投影の Viewport 2.0 で撮影し、全32形状の透過 PNG を同梱します。
各画像は64×64pxで、ツールの起動時に撮影は行いません。
[工程6-16-1-2](#工程6-16-1-既存アイコン生成処理の整理と撮影条件の共通化)から、
各形状の `__init__.py` と同じ場所に [Cube の例](../../python/bd_util/maya/ctrl_shp/shapes/cube/icon.png)
のように `icon.png` を置きます。配布時は `shapes/` 配下の Python、画像、撮影条件のJSONを一緒に更新してください。

開発時はリポジトリ直下から [生成スクリプト](../../../../scripts/generate_ctrl_shp_icons.py) を
実行します。Windows の Python から専用設定の Maya 本体を別プロセスで起動します。
コマンドで `--maya` を省略した場合の既定は Maya 2025 で、対象年の
`plug-ins/maya<年>/bdUtilNodes.mll` と VP2 が必要です。起動中の Maya のシーンや設定には触れません。
[bdCtrlShpIconEditor からの再撮影](#開発環境の確認とファイル更新)では操作中の年版を明示します。

```powershell
# 全形状を試しに撮影する
python .\scripts\generate_ctrl_shp_icons.py

# 指定した形状だけ撮影し、各形状の icon.png を更新する
python .\scripts\generate_ctrl_shp_icons.py --publish Cube ColorCornerCube

# カメラや共通の線幅を見直したときは全件を更新する
python .\scripts\generate_ctrl_shp_icons.py --maya 2025 --publish
```

実行ごとに `build/ctrl_shp_icons/` 以下に新しいフォルダーを作ります。
`preview.png` には上段に64px、下段に32pxの画像が形状タイプと同じ順で並びます。
作業用の個別画像は `Cube.png` などの形状名で保存します。`result.json` には形状名、Maya の版、
プラグイン、描画環境と、撮影時の `ShapeDefinition.icon_path` から求めた `shapes/` 基準の
相対パス（`icon_paths`）を記録します。例えば `Cube` の配布先は `cube/icon.png` です。
`--publish` を付けた場合だけ、全指定形状の撮影と一覧の保存が終わってから配布します。
一覧と全指定形状の画像・配布先を確認し、一時領域で新旧の画像を揃えてから
対象の `icon.png` を差し替えます。途中で差し替えに失敗した場合は、更新した画像を
逆順に戻します。撮影設定のJSONとPythonファイル、他の形状の画像は変更しません。
形状名は大文字・小文字を区別します。

撮影時の方位角・仰角・ロール、形状属性、Draw Styleと線幅は、各形状の
[icon_capture_settings.json](#撮影条件と生成処理の共有) で調整します。平面は正面、立体は
輪郭を見分けやすい向きから撮影します。円弧4形状は幅の方向を示すために
`wide` を有効化し、`ColorCornerCube` は隅の色を見やすくしています。軸カラーは
ノードの配色を使います。空のビューとの差から形状を切り出し、長辺に合わせて余白を揃えます。
Lineでは線幅を自動調整するか、保存した割合から換算します。削除後に背景に戻らなければ処理を中止します。
[生成・配布の検証](node_operator/testing.md#工程6-11-アイコンの生成と配布)も参照してください。

### 工程6-14 一括置換と大量選択の高速化

[工程6-13の追加調査](node_operator/testing.md#工程6-13の追加調査)を受けた
[開発工程](node_operator/roadmap.md#工程6-14-一括置換と大量選択の高速化)です。
[アウトライナの追加調査の結論](performance.md#工程6-13-3-汎用-api-の採否)に沿い、
表示設定とビュー寸法を揃えて[改善前後を比較](node_operator/testing.md#工程6-14-6-総合確認と改善前後の性能比較)しました。
3版の Maya 本体で一括置換とフォーカスタブでの大量選択が短縮したため、次の改善を採用しました。

- **設定の書き込み**　[Cube での検証](node_operator/testing.md#工程6-14-1-cube-の版切り替え)を
  経て、[全32形状の通常版・変形版](node_operator/testing.md#工程6-14-2-全32形状の設定復元)に
  初期値の書き込み削減を広げました。版の切り替え、異なる形状への置換、
  `None` からの再作成が対象です。フォーカスには同時に再作成する場合も全設定を予約します。
- **照会の共有**　Editor は表示中のタブと形状選択欄の間で、同じ更新内の照会結果を共有します。
  非表示でも混在表示と操作可否を保ち、実行時には対象のロックと入力接続を再確認します。
  置換前と置換後で同名の本体は別の実体です。削除前に得たノード参照を作成後に使い回しません。

#### 形状候補と版変更で共有する判定

同じ `ShapeQuery` で `preview_shapes()` を先に呼ぶと、削除候補 `None` の結果を
後続の事前確認に使えます。全親の操作が `delete` で、除外も中止理由もない場合に限ります。
このとき、すべての本体と枠で追加属性、親と子のロック、直接接続の切断可否を確認済みです。

- `preview_deformable()` は本体または枠の版を照合し、既存の版と異なる親だけを
  置換対象にします。指定した役割がない親は変更しません。
- `preview_focus(enabled=False)` は全親に枠がある場合だけ同じ削除判定を返します。
  枠の有無が混在する場合は枠のない親を `unchanged` として扱います。
- 例えば枠に追加属性がある場合でも、本体だけの置換は可能なことがあります。
  全削除に除外や中止理由があれば、各操作で保護する親と切断する接続を照合し直します。

対象を絞った別の照会に `share_connections_with` で渡せるのは直接接続だけです。
次の表示更新や操作の実行には判定を持ち越しません。
[照会回数と比較結果](node_operator/testing.md#工程6-14-3-形状候補と版変更の事前確認)も参照してください。

#### 調整枠の表示設定と編集可否

各親にフォーカスが1つずつある場合、`focus_frame_states()` で通常版と変形版を
まとめて照会できます。同じ表示更新ですでに取得した `ShapeSummary` を渡してください。

```python
from bd_util.maya import ctrl_shp

states = ctrl_shp.ShapeQuery("arm", "hand").summaries
if all(len(s.focus_bounding_boxes) == 1 for s in states):
    for frame in ctrl_shp.focus_frame_states(*states):
        print(frame.target.controller_path, frame.show_shape, frame.target.editable)
```

戻り値は指定順の `tuple[FocusFrameState, ...]` です。`show_shape` は調整枠の
`showShape` の現在値、`target` は `attribute_editability()` と同じ `AttributeTarget` です。
ロック中など編集できない場合も値を読み、`target.reason` に理由を返します。
枠がない親や複数の枠を持つ親を渡すと `ValueError` になります。
枠の有無も含めて親ごとの除外理由を調べる場合は従来の
`attribute_editability(*parents, names="showShape", role="focus")` を使います。

通常版と変形版の属性定義を呼び出し内で型ごとに確認します。参照状態、枠のロックや
インスタンス、プラグのロックと入力接続は個別に確認します。選択変更やシェイプの
置換後には `ShapeSummary` を取り直してください。実際の編集は従来どおり
`set_values()` で最新の状態を確認します。[検証結果](node_operator/testing.md#工程6-14-4-調整枠の表示と編集可否)
も参照してください。

#### 一括置換の前後で照会を分ける

置換前は、操作時の `ShapeQuery` で事前確認を行い、変更する親だけ設定を読みます。
同じ照会内の `preview_shape()` や `preview_deformable()` で調べた直接接続を
`deformation_for()` でも使用します。例は本体の版を切り替える直前の読み取りです。

```python
from bd_util.maya import ctrl_shp

query = ctrl_shp.ShapeQuery("arm", "hand")
preview = query.preview_deformable(deformable=False)
preview.raise_for_errors()
saved = {}
for summary, change in zip(query.summaries, preview.changes, strict=True):
    if change.skipped or change.action != "replace":
        continue
    body = summary.shape_for_role("main")
    if body is not None and body.deformable:
        saved[summary.controller_path] = query.deformation_for(body)
```

`shape_for_role()` は該当なしなら `None` を返し、同じ役割が複数ある場合や対象が削除済みなら
`ValueError` を送出します。`ShapeNode.shape_type` は本体の形状名で、枠では `None` です。
`ShapeNode.deformable` は両役で版を表します。通常版の `deformation_for()` は `None` です。
削除前に静的な設定も退避する場合、`summary.to_state()` でその親だけ操作用の
シェイプを作れます。元の `NodeOperator` と変更履歴を共有する場合は `query.states` を使います。

置換を実行するときは通常の公開 API とコマンドがそれぞれ対象と保護条件を確認します。
置換後は同じフルパスでも実体が変わります。変更した親を `shape_summary()` などで
改めて照会し、本体と枠の旧実体から新実体への対応付けに使います。
変形版への復元が成功した親について、同じ新しい照会結果を
`inputs.remember_restored_for_summaries(*summaries, settings=settings)` に渡せます。
`settings` は現在の親のフルパスと復元に使った `DeformationSettings` の対応です。
実際に接続された入力を優先し、戻せなかった入力は再接続の候補に残します。
親から照会する場合は従来の `inputs.remember_restored(*parents, settings=settings)` を使えます。
[照会回数と検証内容](node_operator/testing.md#工程6-14-5-一括置換の前後の照会)も参照してください。

#### 本体の設定を復元する順序

1. `_build.apply_build()` は新しいシェイプを作成し、全件の子順を復元します。
   先に予約された DG 操作の実行後に、`queue_dg_modifier()` で用意した一括復元専用の
   modifier に各実体の設定を一度だけ予約します。
2. 形状をまたぐ場合は同名属性の互換性を調べ、列挙項目を名前で対応付けます。
   適用できる現在値を優先し、足りない設定だけを退避値から補います。
   現在値が初期値でも指定済みとして扱い、型、列挙項目、範囲の検査を通します。
3. 復元値が作成先の `AttributeDefinition.default_value` と一致する場合だけ、新しいプラグの
   実値を確認します。距離は cm、角度は度に揃え、実値とも完全に一致した項目だけを省きます。
   作成時の処理や先行予約で実値が変わっていれば、初期値を書き戻します。
4. 復元対象がすべて初期値でも接続を戻します。Redo では初回に確定した履歴を使います。

公開 API の `queue_shape_settings()` は呼び出し元と modifier を共有します。
まだプラグから読めない先行予約を上書きできるよう、同じ値でも必ず予約します。

### 工程6-15 形状選択と表示・操作性の改善

工程6-15-10まで完了しました。Maya 2025／2026／2027での表示の復元、
ColorCornerCube の初回描画と連続更新の計測は[総合確認と性能比較](node_operator/testing.md#工程6-15-10-総合確認と性能比較)に記録しました。
次は[アイコン撮影環境の整備](#工程6-16-アイコン撮影環境の整備)を予定しています。

#### 表示順とカテゴリの共通定義

工程6-15-2で追加した `shape_categories()` は、次の8カテゴリを `tuple[ShapeCategory, ...]` で返します。
各行を左から右、上の行から下の行へ連結した順を `editable_shape_names()` で返します。
型 ID 順の `shape_names()` と `ShapeName` の列挙順は維持します。

| カテゴリ | 表示する順序 |
| --- | --- |
| 1D | Line |
| 2D | CrossLine、Triangle、Square、Diamond、Circle |
| 3D | CrossLine3Axis、Cube、Octahedron、Sphere、Cylinder、Capsule |
| 円弧 | ArcRadial、ArcAxial、CrossArcRadial、CrossArcAxial |
| 矢印2D | ArrowPlanar、SquareArrowPlanar、DiamondArrowPlanar、CircleArrowPlanar |
| 矢印3D | SquareArrowAxial、DiamondArrowAxial、CircleArrowAxial、ArrowSpatial、SquareArrowSpatial、DiamondArrowSpatial、CircleArrowSpatial |
| 軸カラー | ColorCube、ColorCornerCube、ColorCrossLine3Axis、ColorSphere |
| その他 | Gear |

```python
from bd_util.maya import ctrl_shp

for category in ctrl_shp.shape_categories():
    print(category.label, category.shape_names)

cube = ctrl_shp.names.CUBE
index = ctrl_shp.editable_shape_names().index(cube)
```

各カテゴリの `label` は表示名、`shape_names` は通常版と変形版で共有する形状名のタプルです。
形状タイプ、アイコン一覧、撮影用の一覧がこの順を共有します。`None` は Editor の削除項目、
`Mixed` は混在表示で、どちらも32形状に含めません。特定の形状を扱う場合は上の例のように
形状名定数を使います。`ShapeQuery.preview_shapes()` の結果も形状名で参照できます。

Editor のカテゴリ表示では、[共通ボタン群](../ui/README.md#工程6-15-4-segmentedbuttongroup)に
8カテゴリを4列×2行で並べます。`activated` を受け取ると、そのカテゴリの形状を
1行に表示します。カテゴリを開くだけでは形状を置換しません。ComboBox などで形状が
変わった場合は `set_current_index()` で通知せずに同期します。表示形式は Editor が保存します。
工程6-15-5では[選択項目のハイライト](../ui/README.md#選択項目のハイライト)を再利用し、
工程6-15-7では配布済みの64px画像から Editor がツリー用の16px表示を作ります。

#### 本体の表示設定と角の描画

**工程6-15-6 実装済み**　通常版・変形版の全本体で、Maya の `overrideDisplayType` を
`DrawOverride` の末尾に追加しました。既定は `Normal`（0）で、`Template`（1）、
`Reference`（2）を指定できます。描画タブで線の一部を調整する `Template` 区画とは独立です。
[各型の管理項目数](ctrl_shp_inventory.md)は描画オーバーライド8項目を含めて再集計しました。

表示タブと同じく、各本体の色とモードを維持して Template にするときは、
`linked_values` で上書きの有効化を指定します。省略した場合、`set_values` は指定した値だけを変更します。

```python
from bd_util.maya import ctrl_shp

ctrl_shp.set_values(
    "arm_ctrl", "hand_ctrl",
    values={"overrideDisplayType": 1},
    linked_values={"overrideEnabled": True},
)
```

上書きを無効にしても表示タイプと色の値は残ります。形状や版の置換時にも引き継ぎます。
[設定・復元の検証](node_operator/testing.md#工程6-15-6-表示タイプの管理)も参照してください。

#### ColorCornerCube の Corner 区画

**工程6-15-8 実装済み**　通常版と変形版の `cornerWidth` を `Axis` から独立させました。
Channel Box では Scale の後の区切りと Fin の前の区切りの間に Corner Width があり、
Editor と `attribute_groups("ColorCornerCube")` では `Scale` → `Corner` → `Fin` の順です。
`Corner` は幅だけを持ち、ほかの形状には現れません。

幅だけを初期化するには `ctrl_shp.reset_values("arm_ctrl", groups="Corner")` を使います。
`groups="Axis"` は `axis1`、`axis2`、`axisSwap` だけを戻し、幅を保ちます。
以前と同じ範囲を初期化する場合は `groups=("Axis", "Corner")` を指定してください。
区画を通し番号で参照していたコードでは、全形状の候補を返す `attribute_group_names("shape")` にも
`Corner` が加わるため、区画名や属性名を使ってください。

Maya を終了し、使用するバージョンの `bdUtilNodes.mll` と Python パッケージを一緒に更新します。
両版の `MTypeId` と属性名は変わらず、保存済みの幅はそのまま読み込めます。
`cornerWidth` は静的な `doubleLinear` で、既定値0.2 cm、下限0 cm、接続不可のままです。
[属性構成](ctrl_shp_inventory.md#区画と末端の順序)と[区切り・初期化の検証](node_operator/testing.md#工程6-15-8-corner-区画の独立)も参照してください。

#### ColorCornerCube の角の両面表示

**工程6-15-9 実装済み**　通常版と変形版で、`drawStyle` が `Line` のときに角の色面を
表裏の両方から見られます。`Fill` の角は従来どおり片面です。切り替えは `drawStyle` に連動し、
`cornerWidth` が0のときはどちらでも色面を描きません。`Part` で切り取った部分は裏側にも現れません。

両版とも [共通の形状生成処理](../../../../native/maya/plugins/bdUtilNodes/src/nodes/ColorCubeStaticGeometry.inc)
で角の表裏を決めます。[描画方式](../../../../native/maya/docs/viewport2-guidelines.md)は
通常版が Geometry Override、変形版が SubScene Override です。
ほかの形状と `bdCtrlShp_Gallery` の描画は変わりません。
[表裏と表示切り替えの検証](node_operator/testing.md#工程6-15-9-colorcornercube-の角の両面表示)も参照してください。

### 工程6-16 アイコン撮影環境の整備

[既存の生成スクリプト](#アイコンの自動生成と配布)を使い、撮影条件の調整から保存・再撮影までを
[bdCtrlShpIconEditor](node_operator/roadmap.md#工程6-16-アイコン撮影環境の整備) で行えます。
工程6-16-5-6で「撮影設定」に表記を統一し、比較欄と設定欄には[共通の横線](../ui/README.md#仕切り線の共通化)を使っています。
[Draw Styleと線幅](#撮影設定と描画の追加計画)を見本と配布用PNGの両方に反映します。
起動処理の共通化は[工程6-17](process.md)にまとめます。
tools 側がスクリプトと bdCtrlShpEditor の[共通開発メニュー](../ui/README.md#工程6-16-3-1-開発メニューの共通化)
に起動経路を用意します。bdCtrlShpEditor の通常起動時や形状変更時には撮影しません。

1. 形状別の既存設定を読み出し、プレビューと配布用生成で共通に使えるようにします。
   ColorCornerCube の方位角・仰角・`cornerWidth` も形状別の `icon_capture_settings.json` から取得します。
2. [ModelEditorWidget](../ui/README.md#工程6-16-2-modeleditorwidget)で調整用のビューを
   埋め込みます。標準の `persp` で構図を決め、撮影対象のローカル空間で見たカメラの向きを
   専用の正投影カメラに反映します。撮影用の表示・投影設定は通常のビューから分離します。
3. NodePicker で指定した本体から形状名と静的設定を読み取ります。親を指定した場合は
   直下の本体を優先し、以降は浅い階層から最初の対象を探します。Gallery と両版の
   フォーカスは除外します。この探索は撮影用に限定し、親直下を扱う通常の照会仕様を保ちます。
4. 通常版ノードで変形前の形状を再現します。既存の高解像度撮影、背景との差分による
   切り抜き、余白の調整、Lineでの線幅調整を共有します。現在の配布画像と調整中の見本を並べ、
   それぞれ64px、一覧用32px、ツリー用16pxで比較します。
5. 形状名、対象基準の撮影方向、形状・描画属性の差分と必要な場合だけ線幅の割合を JSON で交換します。
   角度は度、距離は cm で扱い、コピー・貼り付けと既存設定からの読み込みで同じ構図を再現します。
6. [開発環境を確認](#開発環境の確認とファイル更新)して、形状ごとの設定を保存・再撮影します。
   [検証](node_operator/testing.md#工程6-16の検証計画)では一時コピーを使い、実際の配布用PNGは
   利用者が必要な形状を選んで更新します。

#### 工程6-16-1 既存アイコン生成処理の整理と撮影条件の共通化

**移行結果**　全32形状の形状名、固有の定義、配布画像と撮影条件を形状ごとにまとめました。
Maya 2025／2026／2027で、それぞれ移行前後の生成画像と既存の配布画像が一致しました。
配布画像の撮り直し（工程6-16-6）は開発対象から外しました。
[開発順](node_operator/roadmap.md#工程6-16-アイコン撮影環境の整備)と
[工程6-16-1-5までの検証結果](node_operator/testing.md#工程6-16-1-形状別ディレクトリへの移行の検証)も参照してください。
続く[工程6-16-1-6](#工程6-16-1-6-形状別の定義の統合)で各形状の定義を `__init__.py` に統合しました。
配布時は `shapes/` 内の Python、PNG、JSON を一緒に更新してください。

##### 移行後の配置

`bd_util/maya/ctrl_shp/` からの相対位置です。通常版と変形版で1つのディレクトリを共有します。
本体32形状を対象とし、Gallery とフォーカスは含めません。

```text
ctrl_shp/
├── shapes/
│   ├── __init__.py
│   ├── _shape_definition.py
│   ├── cube/
│   │   ├── __init__.py
│   │   ├── icon.png
│   │   └── icon_capture_settings.json
│   ├── circle/
│   ├── color_corner_cube/
│   └── …
├── icon_capture/
├── definition.py
├── names.py
├── icons.py
└── attributes.py
```

`circle/` や `color_corner_cube/` など、全形状のディレクトリに `cube/` と同じ3ファイルを置きます。
ディレクトリ名は小文字のスネークケース、公開する形状名は従来どおり `Cube`、
`ColorCornerCube` などです。撮影条件のファイル名は `icon_capture_settings.json` に統一します。

##### 形状の定義と公開API

| 場所 | 管理する情報 |
| --- | --- |
| `shapes/_shape_definition.py` | 各形状が使う共通データクラス `ShapeDefinition`。通常版・変形版の型名の規則と、形状ディレクトリから画像・撮影設定のパスを得る処理 |
| `shapes/<形状>/__init__.py` | 形状名 `NAME` とそのリテラル型 `Name`、`DEFINITION`、形状固有の設定。例えば `color_corner_cube` で `scale_only=True` を指定する |
| `names.py` | 形状側の名前を `CUBE` などの定数として再公開し、`ShapeName` に集約する。`shape_names()` の型ID順を維持する |
| `definition.py` | 各形状の定義を明示的に集約し、形状名・ノード型名から検索できるようにする。8カテゴリと表示順はここで一元管理する |
| `icons.py` | 各定義の `icon_path` を `CUBE` などの `Path` 定数として公開する |
| `attributes.py` | 共通の区画とNodeOperatorの属性から各形状の属性構成を求める。共通規則で表せない情報が必要になったときだけ形状側に追加する |
| `icon_capture/` | [撮影設定とJSONの読み書き](../../python/bd_util/maya/ctrl_shp/icon_capture/settings.py)、[正投影での撮影](../../python/bd_util/maya/ctrl_shp/icon_capture/capture.py)と[画像加工](../../python/bd_util/maya/ctrl_shp/icon_capture/_image.py)を共通化する |

各形状は共通クラスのインスタンスを定義します。`shapes/__init__.py` での一括登録を避け、
形状側から集約先の `names.py` や `definition.py` を逆に読み込まない構成にします。
例えば `cube/__init__.py` が名前を定義し、`names.py` が
`from .shapes.cube import NAME as CUBE` で公開します。
定数と型は引き続き手書きで明示し、`__all__`、IDE補完と参照検索を保ちます。
通常の実行時にはディレクトリを探索せず、登録漏れはテストで検出します。

[Cube](../../python/bd_util/maya/ctrl_shp/shapes/cube/__init__.py) の定義例です。

```python
Name: TypeAlias = Literal["Cube"]
NAME: Final[Name] = "Cube"
DEFINITION: Final[ShapeDefinition] = main_definition(
    NAME, Path(__file__).parent
)
```

[共通の `main_definition()`](../../python/bd_util/maya/ctrl_shp/shapes/_shape_definition.py) が
形状名から通常版と変形版のノード型名を組み立てます。
[ColorCornerCube](../../python/bd_util/maya/ctrl_shp/shapes/color_corner_cube/__init__.py)
など軸カラー4形状は `scale_only=True` を渡します。同じ形状名で `ShapeDefinition` を
直接構築した場合も、その形状の変形制限と画像パスを参照できます。

`ctrl_shp.names.CUBE`、`ctrl_shp.icons.CUBE`、`ctrl_shp.shape_definition(name)`、
`ShapeDefinition.icon_path` の使い方を維持します。各形状の `__init__.py` は自身の
ディレクトリを渡し、`main_definition()` が `icon.png` の絶対パスを一度だけ組み立てます。
同じディレクトリから `icon_capture_settings_path` も取得できます。
パスの取得だけでは画像やJSONを読み込みません。旧 `icons/Cube.png` を直接指定していた場合は
`ctrl_shp.icons.CUBE`、形状名が変数の場合は `ctrl_shp.shape_definition(name).icon_path`
を使ってください。
Editorは従来の画像キャッシュを使い、起動時や通常の形状操作で撮影用JSONを読み込みません。

##### 工程6-16-1-6 形状別の定義の統合

全32形状の `definition.py` をそれぞれ同じディレクトリの `__init__.py` に統合しました（A案）。
共通の `ctrl_shp/definition.py` と `names.py` は各形状のパッケージから直接読み込みます。
`shapes` 自身を除く配下の読み込みモジュール数は、共通の `_shape_definition` を含めて
65個から33個に減りました。通常版と変形版は引き続き同じ定義を使います。

**移行方法**　旧パスから再公開するファイルはありません。既存の配布先を更新するときは
各形状の旧 `definition.py` が残らないよう、[移行後の配置](#移行後の配置)に揃えてください。
個別定義を直接読み込む場合は次のように変更します。

```python
# 旧 import: from bd_util.maya.ctrl_shp.shapes.cube.definition import DEFINITION
from bd_util.maya.ctrl_shp.shapes.cube import DEFINITION
```

`ctrl_shp.names.CUBE`、`ctrl_shp.ShapeName`、`ctrl_shp.icons.CUBE`、
`ctrl_shp.shape_definition("Cube")` を使うコードの変更は不要です。

**採用理由**　[試作の比較](node_operator/testing.md#形状定義の読み込み方法の比較)では、
全形状の定義を開発時に1ファイルへ自動集約するB案の方が、A案よりEditorの初回表示まで
約16〜20ms短くなりました。差が出るのは主に初回です。現時点では形状の追加時に
ファイルの再生成や生成漏れの検査を必要としないA案を採用します。形状が増えて起動時の負荷が
問題になった場合に再計測し、B案を再検討します。その場合も生成先を手書きの定義と分け、
生成時に手書き部分を上書きしない方針です。

[工程6-16-1-7の検証](node_operator/testing.md#工程6-16-1-7-全32形状の互換性と性能の再確認)では、
Maya 2025／2026／2027で全32形状の定義、型補完、再読み込み、アイコン生成結果を確認しました。
`ctrl_shp` の初回読み込みの中央値は各年で約11〜16ms短縮しました。

##### 撮影条件と生成処理の共有

工程6-16-1-3で生成スクリプトの `_setup()` にあった全32形状の条件を、
各形状の `icon_capture_settings.json` に移しました。例えば
[ColorCornerCube](../../python/bd_util/maya/ctrl_shp/shapes/color_corner_cube/icon_capture_settings.json)
は次の設定です。

```json
{
  "shapeType": "ColorCornerCube",
  "camera": { "azimuth": 32.0, "elevation": 24.0, "roll": 0.0 },
  "attributes": { "cornerWidth": 0.28 }
}
```

```python
from bd_util.maya import ctrl_shp

name = ctrl_shp.names.COLOR_CORNER_CUBE
path = ctrl_shp.shape_definition(name).icon_capture_settings_path
settings = ctrl_shp.icon_capture_settings(name)
text = settings.to_json()
assert ctrl_shp.IconCaptureSettings.from_json(text) == settings
```

`icon_capture_settings()` は呼び出すたびに指定形状のファイルだけを UTF-8 で読みます。
形状名は通常版・変形版で共通です。ファイルの読み書きと画面操作は独立しており、
`to_json()` と `from_json()` はシーンや配布ファイルを変更しません。
工程6-16-5-1のクリップボードと工程6-16-5-2の保存にも同じ形式と変換処理を使用します。

`mayapy` では `maya.standalone.initialize()` の前でも、形状定義や撮影順、
撮影条件を取得できます。`cmds.setAttr` と `cmds.modelEditor` は撮影時に取得します。
実際の画像の撮影には Maya 本体の描画可能な専用パネルが必要です。

- `shapeType` は `Cube` などの本体名です。ファイルから取得するときは指定した形状と照合します。
- `camera` は本体のローカル空間での方位角・仰角・ロールを度で指定します。
  専用の正投影カメラでは回転順を ZXY とし、視線を維持してローカル Z 軸回りにロールします。
  移行時は全形状のロールが0度です。
- `attributes` には通常版の `shape` 区画にある末端属性と `drawStyle` をロングネームで指定します。
  距離は cm、角度は度、列挙値は整数、真偽値は `true`／`false` です。初期値と同じ値は省き、
  差分がなければ `{}` にします。円弧4形状は `wide` を有効にし `wideWidth` を0.23cmにします。
- Lineの線幅を指定するときだけ、トップレベルに `lineWidthRatio` を、`attributes` に1px以外の
  `drawWidth` を記録します。[Draw Styleと線幅](#撮影設定と描画の追加計画)以外の描画属性、
  表示設定、変形入力、接続は対象外です。
- ファイルが存在しない場合は `FileNotFoundError`、形状名の不一致や不正なJSON、
  未知・重複・不足したキー、対象外の属性、不正な値は読み込み時に `ValueError` になります。

##### 撮影対象の本体を指定する

工程6-16-3-3で、アイコン用の本体を探す処理と、現在の形状設定を読み取る処理を分けました。
どちらにもノード名、一意な DAG パス、または `MObject` を渡せます。

```python
from bd_util.maya import ctrl_shp

source = ctrl_shp.icon_capture.resolve_source("arm_ctrl")
settings = ctrl_shp.icon_capture.settings_from_source(source)
```

- 本体を渡すとそのまま返します。親を渡すと、直下から浅い順に調べ、同じ深さでは
  DAG の子順で最初の本体を返します。Gallery と両版のフォーカスは対象外です。
  名前が曖昧な場合や本体が見つからない場合は `ValueError` になります。
  通常の `main_shape()` は引き続き直下だけを調べ、複数本体をエラーにします。
- `settings_from_source()` は呼び出した時点の形状タブの静的属性と `drawStyle` から、
  初期値との差分だけを取得します。単位はcmと度です。線幅・色・変形入力・接続は含めません。
  元のノード、選択、Undo 履歴は変更しません。
- `azimuth`、`elevation`、`roll` には対象から見た撮影方向を度で指定できます。
  省略時はそれぞれ0度です。この関数はカメラの向きを読み取りません。
- 工程6-16-4の `settings_from_camera(source, "|persp")` は、本体に対するカメラの相対回転を
  撮影用カメラと同じZXY順で分解し、方位角（Y）、仰角（−X）、ロール（Z）を度で返します。
  カメラの親またはカメラシェイプを渡せます。カメラの移動・画角や本体の移動を含めません。
  インスタンスは `MObject` だけでは経路が決まらないので、このAPIにはDAGパスを渡します。
  親に複数カメラがある場合やスケールが0に近く回転が決まらない場合は `ValueError` になります。
  真上や真下では同じ構図を表す方位角とロールの組が複数あるため、復元した向きで比較します。
- `settings_from_camera(source, "|persp", panel=panel)` はLineのとき、パネル上での線幅の割合も
  取得します。指定したカメラを表示中のモデルパネル名を渡します。省略時は従来どおり自動調整です。

##### 撮影条件を本体とカメラへ適用する

工程6-16-5-1の `apply_settings()` は、配布ファイルやクリップボードから復元した
`IconCaptureSettings` をシーンに反映します。通常版と変形版の間でも同じ形状名であれば使えます。

```python
from bd_util.maya import ctrl_shp

settings = ctrl_shp.icon_capture_settings(ctrl_shp.names.COLOR_CORNER_CUBE)
ctrl_shp.icon_capture.apply_settings("arm_ctrl", "|persp", settings)
```

- 本体またはその親と、ワールド直下のカメラの親またはシェイプを指定します。
  親からの探索は `resolve_source()` と同じです。別形状への置換は行いません。
- 形状タブの静的属性と `drawStyle` を初期値と `attributes` の差分から復元します。`drawStyle` の
  省略時はLineに戻ります。`line_width_ratio` がある場合だけ、元の `drawWidth` を復元します。
  色、変形入力、フォーカスの設定と既存の接続は維持します。
- 本体を基準にした撮影方向をカメラの回転順に変換し、現在の注視距離を保って本体の
  ローカル原点に向けます。カメラの投影方法や画角は維持します。同じカメラの他のビューにも反映されます。
- シーンに変更を加える前に、対象と書き込みが必要なプラグを確認します。別形状、ロックや
  入力接続のある変更先、再現できないカメラ設定などはエラーになります。
  差分がある場合は[専用コマンド](mpx_command.md#bdutilcommands-のコントローラーシェイプ編集)で
  一括反映し、通常のUndo／Redoで本体とカメラを一緒に戻せます。ファイルは更新しません。

##### 撮影用パネルと完成見本

工程6-16-4から、編集中のシーンでは `capture_preview()` を使えます。次の例は、
Maya 本体で表示中の調整用 `ModelEditorWidget` を `view`、カメラを `|persp` としています。

```python
from bd_util.maya import ctrl_shp

capture = ctrl_shp.icon_capture
settings = capture.settings_from_camera("arm_ctrl", "|persp")
image = capture.capture_preview(view.panel, settings)
tree_icon = capture.preview_image(image, 16)
```

- 1回の呼び出しで通常版を撮影し、64px四方の透過画像をメモリ上に返します。ファイル保存はしません。
- 調整用パネルの表示リストを撮影用の親に限定し、マニピュレータを隠します。
  シーンの選択を使わず、他のビューや標準カメラの投影方法を変えません。
- `set_objects()` による絞り込み中は専用リストを再利用し、撮影後にその内容を戻します。
  外部の表示リストに接続されている場合は、そのリストを変更せず `RuntimeError` を返します。
- 一時ノードと一時リストを破棄し、パネルのカメラ・表示対象・描画設定、Undoと
  保存済みシーンの変更状態を戻します。撮影できないときも同じ後始末を行います。
- 表示中のパネルが縦横256px以上必要です。撮影時の描画解像度はパネルの寸法に依存します。
  配布用と同じ条件で比較する場合は、パネル寸法と描画設定も合わせてください。

**配布用の一括撮影**　工程6-16-1-4からは `ctrl_shp.icon_capture` を使います。Maya 本体で `bdUtilNodes` を
読み込み、他の物体が映らない撮影専用のモデルパネルを用意してください。
例の `panel` はそのパネル名です。描画領域は縦横とも256px以上必要です。

工程6-16-2で追加した [ModelEditorWidget](../ui/README.md#工程6-16-2-modeleditorwidget) では、
表示後に `panel = view.panel` で取得できます。撮影時には一時的に作成する本体が映るように、
既存の物体だけに絞り込む表示制限を解除してください。空の検証シーンであれば
`view.set_objects()` で解除できます。`view.capture()` は背景を含む表示の確認に使います。

```python
from bd_util.maya import ctrl_shp

settings = ctrl_shp.icon_capture_settings(ctrl_shp.names.COLOR_CORNER_CUBE)
with ctrl_shp.icon_capture.session(panel) as capture:
    image = capture(settings)

list_icon = ctrl_shp.icon_capture.preview_image(image, 32)
tree_icon = ctrl_shp.icon_capture.preview_image(image, 16)
```

- `shape_order(*names)` は指定した本体を重複なく表示順に並べ、未対応の形状は型ID順で
  末尾に加えます。省略時は全形状を返します。複数の条件を同じ撮影ブロックに渡すと、
  カメラと本体の親を再利用できます。
- `capture(settings)` は原点に通常版の実ノードを作り、撮影条件の静的な差分を適用します。
  カメラの距離は10cm、正投影の短辺は2.6cmです。近接面は0.1cm、遠方面は10,000cmに
  固定します。距離の表示単位がmのとき、カメラの初期近接面0.1mでは原点に重なるためです。
- Lineの自動調整では空の背景との差から長辺を測定し、32px表示での線幅を揃えて再描画します。
  線幅の割合を指定した場合は、一時通常版の投影長辺から換算した幅で直接撮影します。
  Fillでは線幅の計測を省きます。どちらも背景を透過し、長辺の両端に約5pxずつ余白が付くように
  中央に配置して、64px四方の `QImage` を返します。
  形状が映らない、端で欠ける、削除後に描画が残るなどの場合は生成を中止します。
- `preview_image(image, size)` は同じ64pxの画像から16・32・64pxの見本を返します。
  見本の作成に再撮影やディスクへの保存は不要です。

撮影中はUndoの記録を一時停止するので、ブロック内では他の編集やユーザー入力待ちを行いません。
例外時も一時ノードを削除し、パネルのカメラと変更した表示設定、Undoの状態を復元します。
撮影用の画像処理モジュールは撮影または見本作成時に読み込みます。
専用Mayaの起動、全体の背景色や軸表示、保存と配布は[生成スクリプト](../../../../scripts/generate_ctrl_shp_icons.py)
の担当です。通常の試し撮りでは `build/ctrl_shp_icons/` 以下に出力します。

#### 開発環境の確認とファイル更新

工程6-16-5-2から撮影設定の保存に対応しました。生成スクリプトは自身の配置から撮影設定の読み込み元と
画像の更新先を決めます。例えば、配布版の JSON を編集して別の開発版のスクリプトを
実行すると、開発版の JSON で撮影され、画像も開発版にしか反映されません。
この取り違えを防ぐため、util 側で次の位置関係を確認します。

```text
bakedanuki-util/                         開発リポジトリ
├── scripts/generate_ctrl_shp_icons.py
└── bakedanuki/bakedanuki-util/python/bd_util/
    └── maya/ctrl_shp/shapes/cube/
        ├── __init__.py
        ├── icon_capture_settings.json
        └── icon.png
```

1. Maya が読み込んでいる `bd_util` の実際の配置から開発ルートの候補を求め、直下の
   `scripts/generate_ctrl_shp_icons.py` を確認します。他の開発コピーは探しません。
2. スクリプトの位置から求めた `bakedanuki/bakedanuki-util/python/bd_util` と
   読み込み中のパッケージの実パスを照合します。tools の配置や Git のブランチ名は問いません。
3. 対象の `ShapeDefinition.icon_capture_settings_path` と `icon_path` が、同じパッケージ内の
   対象形状ディレクトリに収まることを実パスで確認します。JSON の `shapeType` も対象と照合し、
   クリップボードから更新パスを受け取りません。

次の例は作業シーンのCubeと `persp` から調整結果を取得し、**開発版のJSONを上書きします**。
Pythonから実行する場合、画面内に収まるかは保存前に `capture_preview()` などで確認してください。

```python
from bd_util.maya import ctrl_shp

capture = ctrl_shp.icon_capture
name = ctrl_shp.names.CUBE
root = capture.development_root(name)
settings = capture.settings_from_camera("arm_ctrl", "|persp")
path = capture.save_settings(name, settings)
```

- `development_root()` は確認できた開発ルートを返します。`save_settings()` は独立して同じ確認を
  行い、既存のJSONと引数の形状名が一致する場合のみ対象のファイルを更新し、そのパスを返します。
  ファイルの欠落、リンク先の不一致、既存の設定が不正な場合は更新しません。
- `IconCaptureSettings.to_dict()` は `to_json()` と同じ項目を返します。各属性は初期値との差分です。
  カメラの向きは回転行列で照合し、再取得時の角度の丸め誤差だけでは書き換えません。
  形状・描画属性や線幅の割合だけを編集したときは、ファイルにある角度の表記を保ちます。
- 変更がある場合は `json_file.write()` で同じディレクトリに一時ファイルを作り、書き込み後に
  置き換えます。保存の失敗時は元のJSONを保ちます。MayaのUndoの対象にはなりません。

配布環境や照合できない環境でも、対象指定、比較、設定の取得・コピー・貼り付けは利用できます。
ファイルを更新する操作は無効にし、理由をツールチップで案内します。
開発メニューの表示だけで書き込みを許可せず、実行時にも更新先を確認します。

| bdCtrlShpIconEditor の操作 | util 側の処理 |
| --- | --- |
| 保存する | 調整内容を検証し、対象の `icon_capture_settings.json` だけを更新する |
| 保存済みの設定で撮影 | ディスク上の JSON を使って対象の `icon.png` だけを更新する。編集中の設定は保存しない |
| 設定を保存して撮影 | JSON の保存に成功した場合だけ、同じ形状を保存済みの設定で再撮影する |

工程6-16-5-3から、tools は次のように[生成コマンド](#アイコンの自動生成と配布)を取得します。

```python
from bd_util.maya import ctrl_shp

command = ctrl_shp.icon_capture.publish_command(ctrl_shp.names.CUBE)
program, *arguments = command
```

`publish_command()` は実行ファイルと引数を `tuple[str, ...]` で返します。呼び出し時に
開発ルート、設定、対象年版の `bdUtilNodes.mll` と、起動中の Maya と同じディレクトリの
`mayapy.exe` を確認します。この関数の呼び出しだけでは起動もファイル更新もしません。
tools はシェルを介さずに `mayapy.exe -I -S -X utf8` とスクリプトの絶対パス、年版、
公開対象を渡します。コマンドの終了コードが 0 のときだけ更新成功として扱います。

例えば Maya 2027 で Cube を更新する場合、確認した util の開発ルートで次の指定を使います。

```powershell
python .\scripts\generate_ctrl_shp_icons.py --maya 2027 --publish Cube
```

操作中と同じ年版の専用 Maya を別プロセスで起動します。年版と対象形状を必ず指定し、
年版の省略による2025の起動や、形状の省略による全件更新を防ぎます。
失敗時は元の PNG と保存済み JSON を保持し、原因を表示して再撮影できるようにします。
工程6-16-5-4から、撮影ツールが起動した生成コマンドが成功すると、同じ Maya 内の tools が
対象形状の PNG だけを一度読み直します。比較欄の上段、一覧・カテゴリとツリーの通常版・変形版に
反映します。調整中の見本や他形状の画像は保持します。外部コマンドによる変更の監視は行いません。

#### 撮影設定と描画の追加計画

**工程6-16-5-7で対応**　`capture_attribute_definitions()` が撮影対象の形状属性と `drawStyle` を
列挙し、通常版・変形版の本体からの取得、JSONの検証、シーンへの適用で共有します。
撮影方向と形状が同じでも `drawStyle` が異なれば別の撮影条件として扱います。

| Draw Style | `attributes` での指定 | 見本と配布用PNGに共通の処理 |
| --- | --- | --- |
| Line | 省略または整数の `0`。保存時は省略 | 既定は32px表示で約1.45pxに自動調整。割合の指定があれば投影した長辺から換算 |
| Fill | `"drawStyle": 1` | 一時ノードにFillを適用し、線幅測定用の撮影と `drawWidth` の上書きを省く |

例えばColorCubeの `attributes` に `{"wide": true, "wideWidth": 0.32, "drawStyle": 1}` を
指定すると、Wideの枠を面で撮影できます。既存32形状のJSONは引き続きLineで使用できます。
面を持たない形状の見え方はMaya上のノードに従います。透過、手前表示、Template関連、
カラー、変形入力、接続は撮影設定に含めません。

コピー、貼り付け、保存、既存設定の読み込みで同じ撮影条件を使います。読み込みは
従来と同じく、本体とカメラを事前確認してから1回のUndoで戻せるように適用します。
調整用の透視投影と撮影用の正投影は維持し、同じ設定からの見本と生成PNGの一致を優先します。

##### 工程6-16-5-8 Draw Widthの換算方法

[実測結果](node_operator/testing.md#工程6-16-5-8-draw-widthの検証)から、調整用ビューと撮影用ビューで
**変形前の本体のローカル境界8頂点を投影した長辺**を共通の基準にします。太い線を含む画像の
外寸を使うと、同じ形状でも線幅を増やすほど分母が増えます。

##### 工程6-16-5-9 線幅の指定・保存・撮影

`settings_from_camera()` に調整用のパネル名を渡すと、本体のLineの太さを撮影に使えます。
`panel` は指定したカメラを表示するモデルパネルの名前です。

```python
from bd_util.maya import ctrl_shp

capture = ctrl_shp.icon_capture
settings = capture.settings_from_camera("arm_ctrl", "|persp", panel="modelPanel4")
print(settings.line_width_ratio, settings.to_json())
```

パネルを省略した場合とFillでは `line_width_ratio` は `None` です。カメラやビューの
設定をファイルに追加する必要はありません。Lineでパネルを指定した場合は次の手順で換算します。

1. 調整用のカメラを撮影用に切り替える前に、指定した本体のフルパスを
   `bdCtrlShpBaseBounds` に渡してcm単位の境界を取得します。通常版と変形版で同じ静的形状を
   使います。フォーカスや他のシェイプを含む親全体の境界は使いません。
2. `M3dView.updateViewingParameters()` を呼んでから、各頂点を本体のワールド行列、
   ビュー行列、射影行列の順で変換します。クリップ座標を `w` で割り、
   `portWidth()` と `portHeight()` でピクセルに直します。投影した幅と高さの大きい方を
   `L調整` とし、整数に丸めずに `lineWidthRatio = drawWidth / L調整` を求めます。
   カメラの前方に収まらない境界、無効なビュー、非有限・ゼロに近い長辺は理由を示して中止します。
3. 撮影時は一時通常版の境界8頂点に撮影方向の逆回転を適用します。XYの長辺（cm）に
   `min(描画幅, 描画高さ) / 2.6` を掛けると、現行の正投影カメラでの `L撮影`（px）になります。
   `max(1.0, lineWidthRatio × L撮影)` を一時ノードだけに適用します。撮影時の換算に
   調整用のビューや線幅測定のための仮撮影は不要です。背景との差分による切り抜きと
   見切れ・削除後の残像の検査は維持します。

**JSONの例**　「ビューポートに合わせる」では、画像生成用の割合をトップレベル、
本体へ戻す元のピクセル値を `attributes` に置きます。次はColorCubeでの計測例です。

```json
{
  "shapeType": "ColorCube",
  "camera": { "azimuth": 32, "elevation": 24, "roll": 0 },
  "attributes": { "drawWidth": 57.0 },
  "lineWidthRatio": 0.3290669284519905
}
```

- Lineで `lineWidthRatio` があれば「ビューポートに合わせる」です。正の有限数だけを受け付けます。
  `drawWidth` は1以上でMayaの単精度浮動小数点数に収まる値とし、既定値の1なら省略します。
  割合があり幅が省略された場合は、本体に1を復元します。割合は画像生成だけに使います。
- 割合のない既存のLineは「自動調整」です。Fillと自動調整は両項目とも保存せず、本体の線幅を
  維持します。割合のない幅単独の指定やFillでの線幅指定など、解釈が矛盾する入力は拒否します。
- `save_settings()` では回転の表記を保つときも新しい割合を引き継ぎます。属性が同じでもドリーだけで
  割合が変わるため、保存を省略する前に撮影条件全体を比較します。

**変形版の初回描画**　`capture_preview()` は、表示中の調整用パネルが撮影可能な大きさであることを
確認し、元のカメラと表示リストでそのパネルだけを一度描画します。作成直後の変形版が背景に
残って見本が欠けるのを防ぐためです。撮影設定だけではシーン内に初回描画前の変形版があるかを
判定できないため、撮影する形状や描画スタイルにかかわらず行います。
[工程6-16-5-10-1の検証](node_operator/testing.md#工程6-16-5-10-1-変形版の初回描画と見本の生成)も参照してください。

この処理はUndoの記録停止や一時ノードの作成より先に行い、元の本体の可視性や選択を変更しません。
配布用の別プロセスで使う `session()` では、従来どおり撮影専用のパネルを使用します。

##### 工程6-17での起動処理

生成スクリプトは[別プロセス実行](process.md#アイコン撮影への導入)の共通APIで
操作中と同じインストール先のMayaを非表示のGUIモードで起動し、
個人設定を分離します。対象の照合、画像加工、配布先への反映はアイコン生成側が担当します。

### 工程6-18 UIの整理と属性グループの改善

工程6-18〜6-21は[第6段階の追加計画](node_operator/roadmap.md#第6段階の追加計画)です。
[共通UI部品](../ui/README.md#工程6-18から6-21の共通部品の計画)と[検証計画](node_operator/testing.md#工程6-18から6-21の検証計画)も参照してください。

**工程6-18-1 実装済み**　Gear の[カテゴリ](#表示順とカテゴリの共通定義)の表示名を
「設定」から「その他」に変更しました。形状の所属と表示順は同じです。
軸カラー4形状の変形版は引き続き Scale 専用です。Editor ではこれらだけを選択した場合も
変形タイプの候補を開いて Scale を確認できます。選び直しても値や接続は変わりません。

**工程6-18-2 実装済み**　[`bd_util.ui.SectionGroup`](../ui/README.md#固定見出しのグループ) を追加し、
折りたたみグループと見出しの描画を共有します。

**工程6-18-3 実装済み**　Editor の表示タブで Draw Override の中を Color と Display に分けました。
設定は従来どおり `DrawOverride` の8項目です。親の初期化はグループ名を指定し、
Color と Display の初期化はそれぞれの属性名を `reset_values()` に渡します。
このため、固定見出しからの初期化で `overrideEnabled` は変わりません。

**工程6-18-4 実装済み**　表示タブの Joint は親 joint の `drawStyle` を操作します。
`joint_attribute_group()` は列挙値 Bone、Multi-child as Box、None、Joint と
初期値 Bone を親のノード定義から取得します。Joint は形状に保存する設定には含めません。
`ShapeRole` は本体とフォーカスのまま、属性操作の `AttributeRole` に `"joint"` を加えました。

```python
from bd_util.maya import ctrl_shp

values = ctrl_shp.get_controller_values("arm", "hand", role="joint")
ctrl_shp.set_values("arm", "hand", values={"drawStyle": 2}, role="joint")
ctrl_shp.reset_values("arm", "hand", groups="Joint", role="joint")
```

- 既定の `role="main"` で指定する `drawStyle` は従来どおり本体の Line／Fill です。
  親の属性は `role="joint"` でのみ指定でき、`attribute_editability()` と
  `ValueDragEdit()` も同じ指定に対応します。
- 親の照会と編集には本体が不要です。通常の transform の値は空の辞書を返し、
  編集可否は `applies=False` として対象から除きます。入力接続やロックなどで
  書き込めない joint は変更せず、編集できる joint にだけ反映します。
- Editor は代表に編集可能な本体があり、その親が joint のときに Joint を表示します。
  本体と親をまとめて操作した場合も Undo は1回です。
  ドラッグの解放時は各操作の `validate()` で外部変更を確認してから確定します。
  途中で親の値が外部から変わった場合、その値を維持し、本体の仮反映は取り消します。

**工程6-18-5 実装済み**　補助線の有効条件を通常版・変形版で共用します。
`line_condition_attributes()` は再判定に必要な属性名を返します。
`line_is_effective()` は補助線を ON にしたときに意味があるかを判定します。
補助線自体のチェック状態は問いません。形状の再生成や値の書き込みは行いません。

```python
from bd_util.maya import ctrl_shp

shape = ctrl_shp.main_shape("arm")
if shape is not None:
    name = ctrl_shp.names.CUBE  # この例では本体が Cube の場合を扱う
    fields = ctrl_shp.line_condition_attributes(name, "OffsetLine")
    enabled = ctrl_shp.line_is_effective(name, "OffsetLine", shape.m_obj)
    values = ctrl_shp.get_values(shape, *fields)
    assert ctrl_shp.line_is_effective(name, "OffsetLine", values) == enabled
```

本体の `MObject` からは判定に使う値だけを読みます。辞書の距離は cm、角度は度です。
Guide Line に追加の条件がない形状では監視する属性名が空になり、判定は常に有効です。
4形状の有効幅はネイティブ描画の判定に合わせ、Line、CrossLine は幅、
CrossLine3Axis、ColorCrossLine3Axis は半幅が 1e-12 cm を超えることを確認します。

編集可否の判定では必要な属性だけを照会し、編集できない間も設定値を保持します。

| 対象 | 編集できる条件 |
| --- | --- |
| Guide Line | Line、CrossLine、CrossLine3Axis、ColorCrossLine3Axis では Wide が ON で有効幅が 0 より大きい。他の形状にはこの条件を適用しない |
| Offset Line | 描画に使う基準中心が親のローカル原点から離れている |
| Color | Display Type が `Normal` |

Offset Line の判定には `geoOffset` と `axisOffset` の計6成分に加え、各軸の Offset と
静的変換も反映します。例えばほかが既定値の Cube で `offset1P` を 3 cm、
`offset1N` を 1 cm にすると、6成分がすべて 0 でも両面の中点は原点から +X に 1 cm ずれます。
そこから `geoOffsetX` を −1 cm にすると移動量が相殺され、無効に戻ります。
面の倍率や Fin は中心を移動させません。変形版も静的な形状の段階で線の有無が決まり、
変形入力は線の両端に適用されるため、判定時に接続元を照会する必要はありません。

**工程6-18-6 実装済み**　Editor ではフォーカスの Offset で方式を選び、「取得」を押したときだけ
[変形前の範囲を取得](#工程5-13-範囲取得と変形設定のコピー)します。選択した方式は Editor の個人設定です。
`fit_focus()` の引数と計算は従来どおりで、`mode` を省略したときは常に `shape` を使います。
原点中心で幅を保つ場合は `center`、原点中心で形状全体を含める場合は `contain` を指定します。

**工程6-18-7 [総合確認](node_operator/testing.md#工程6-18-7-総合確認)**

`line_condition_attributes()` は監視する末端属性を返します。Maya で `geoOffset` を一括設定すると、
親の複合属性だけが変更通知に届くことがあります。Editor ではその子属性も監視対象と照合します。
また、本体を複数の親で共有すると、シェイプから得た最初の DAG パスが選択中の親を通るとは限りません。
`role="joint"` の読み取り・書き込みには対象の joint を直接指定します。

#### 工程6-18-8 属性編集時の初回読み込みの高速化

**実装予定**　[試作の結果](node_operator/testing.md#工程6-18-8-初回読み込みの比較)を受け、
`bd_util.maya.ctrl_shp` 内で、入力の検証に必要な情報と対象形状ごとに必要な情報を分けます。
起動時の全形状の先読みは行いません。既存の定義と `_layout()` のキャッシュを利用し、
公開 API、シーンのデータ、Editor の操作方法は維持します。

1. **連動属性の検証**　本体の Draw Override は基底クラス `Shape` から継承した
   `overrideEnabled`、`overrideRGBColors`、`overrideColor`、`overrideColorR`、
   `overrideColorG`、`overrideColorB`、`overrideColorA`、`overrideDisplayType` の8項目です。
   この範囲では共通定義で名前を確認し、`linked_values` の値を各項目につき一度検証します。
   `partType` のように列挙項目が異なる連動属性は、引き続きその属性を持つ全形状の定義で検証します。
2. **属性名の検証**　本体の有効な末端名を `attributes._MAIN_GROUPS` から取得します。
   例えば `cornerWidth` が既知の名前かどうかは、ColorCornerCube より前の形状を読み込まずに
   判定できます。その属性が各対象に存在するか、どの型・既定値を使うかは個別の定義で確認します。
   フォーカスと親 joint は従来どおり役割ごとの定義で判定します。
3. **グループの初期化**　先にグループ名を検証し、`reset_values(groups=...)` の対象に
   現れた形状ごとに末端属性を展開します。属性名とグループの指定順、重複を最初の位置に
   残す規則、形状ごとの既定値を保ちます。本体を特定できない親にスキップ理由を返す場合だけ、
   全形状を従来の順でたどり、対象となる末端名を初出順にまとめます。

対象が空でも未知の指定や不正な連動値は従来どおり拒否します。実ノードの属性定義との照合、
ロック・入力接続の確認、変更不要の判定、Undo／Redo の単位も維持します。
進捗は[開発工程](node_operator/roadmap.md#工程6-18-8-属性編集時の初回読み込みの高速化)で管理します。

### 工程6-19 Offsetのマッチ機能

**計画**　指定した `transform` または `joint` の原点をワールド座標で取得し、
Offset の基準平面がその点を通るように調整します。本体とフォーカス範囲の通常版・変形版が
対象です。親の変換、符号付きの軸、`rootSize` など形状ごとの静的変換、変形入力を考慮して
描画時の変換を逆にたどり、指定ノードの原点を Offset の座標系で求めます。
例えば Capsule の主軸では半球の中心が基準です。外形の最外端や原点間の直線距離は使いません。

該当軸の成分を P 側にはそのまま、N 側には符号を反転して設定します。P／N の区別がない
`offset2` も含め、各形状に存在する指定項目だけを更新します。逆変換できない対象と
ロック・入力接続がある項目は保護します。複数をまとめて調整しても1回の Undo で戻せます。

### 工程6-20 透明度の移行検証

**検証計画**　現行の `.transparency` を廃止するかは未決定です。移行先の第一候補は
`.overrideColorA` です。まず Maya 標準の `nurbsCurve` と `nurbsSurface` で
アルファが有効になる条件を調べ、同じ条件を採用できるか確認します。現行の透明度は 0 で不透明、
1 で完全透明です。アルファは逆の向きなので、比較時は同じ不透明度にそろえます。
次に Cube の通常版・変形版で表示条件ごとの
見え方と描画性能を現行方式と比較し、全32形状の両版へ移行するか、現行方式を維持するかを決めます。
移行する場合は関連処理、IDE 補完、テストをそろえて更新し、既存シーンの変換は行いません。

### 工程6-21 シェイプ設定のコピーとペースト

**計画**　[既存の設定取得](#工程5-1-本体とフォーカス範囲の設定取得)を使い、
本体とフォーカス範囲の設定全体を形式識別子とバージョン付きの JSON にします。
OS のクリップボード操作と範囲の選択は Editor が担当します。共通処理では UI を開かずに
設定を JSON に変換し、読み込み時の検証と指定範囲の適用ができるようにします。
API 名と JSON の詳細は着手前に決めます。

- 貼り付け時に対象範囲と役割を確認し、[互換性のある項目](#属性構成と形状間の互換性)を
  適用します。列挙値は項目名で照合し、存在しない項目は飛ばします。ロック、既存の入力接続、
  追加属性を保護し、貼り付け全体を1回の Undo で戻せるようにします。
- 変形入力の接続を含める指定は既定で OFF です。OFF では貼り付け先の配線を維持し、
  形状の置換で一時保持が必要な場合は既存の退避処理を使います。
- ON の場合はコピー元と同じネームスペースの接続元だけを貼り付け先のネームスペースに
  読み替えます。ルートと入れ子にも対応し、異なるネームスペースの接続元は維持します。
  例として `A` から `B` へ貼ると、`A:driver.worldMatrix[0]` は `B:driver.worldMatrix[0]`、
  `Shared:driver.matrix` は `Shared:driver.matrix` として解決します。
- 接続元の候補がない場合や複数ある場合は、警告してその接続を飛ばします。読み替え前の
  ノードへの代替接続は行いません。接続前に循環も検査します。

### 形状追加時のチェックリスト

[ネイティブノードの開発ガイド](../../../../native/maya/experiments/fixed_cube/README.md#cube-extension-guide)
から Editor に対応させるまでの更新箇所です。Python のファイル名は
`bd_util/maya/ctrl_shp/` を基準とします。

[移行後の配置](#移行後の配置)に沿って形状定義、配布画像、撮影条件の3ファイルを用意します。
共通側で定義を登録し、定数・型の公開、カテゴリと表示順を確認します。

| 更新箇所 | 追加時の作業 |
| --- | --- |
| `native/maya/plugins/bdUtilNodes` | 両版を実装・登録し、`CtrlShpLocator::baseBounds()` で通常版と同じ静的な境界を返す。描画方式は通常版に Geometry Override、変形版に SubScene Override を基本とする |
| [NodeOperator](node_operator/generator.md) | 両型の定義を生成し、必要な拡張は手書き側に加える |
| `shapes/<形状>/` | 小文字のスネークケースでディレクトリを作る。`__init__.py` に `Name`、`NAME`、`DEFINITION` を定義し、`main_definition(NAME, Path(__file__).parent)` に Scale 専用なら `scale_only=True` を加える |
| [names.py](../../python/bd_util/maya/ctrl_shp/names.py) | 形状側の `NAME` を大文字スネークケースの定数として再公開し、`__all__` に加える。個別の `Name` を `ShapeName` の型ID順に追加する。`shape_names()` はこの `Literal` から取得する |
| [definition.py](../../python/bd_util/maya/ctrl_shp/definition.py) | 形状側の `DEFINITION` を読み込み、`_DEFINITIONS` に `ShapeName` と同じ順で加える。両版からの逆引きを確認する。`_SHAPE_CATEGORIES` には該当カテゴリの表示順で1回だけ加える |
| [operation.py](../../python/bd_util/maya/ctrl_shp/operation.py) | `EDITABLE_MAINS` は上のカテゴリ定義から自動で決まる。`editable_shape_names()` と一括判定の順序を照合する |
| [attributes.py](../../python/bd_util/maya/ctrl_shp/attributes.py) と設定処理 | 新しい区画・属性があれば `_MAIN_GROUPS` に表示順で追記し、両版の属性パス、単位、列挙項目と往復時の復元を照合する |
| [置換テスト](../../../../tests/maya/ctrl_shp/test_all_shape_replacement.py) と Editor | 表示順、判定と実行の一致、両版の遷移、固有の区画・行の表示、変形入力の制限を確認する |
| [属性構成の一覧](ctrl_shp_inventory.md) と [全型の照合テスト](../../../../tests/maya/ctrl_shp/test_ctrl_shp_attributes.py) | 両版の区画、共有する末端名、列挙項目と変形入力の差を確認し、該当する構成と件数を更新する |
| `shapes/<形状>/icon_capture_settings.json` | [撮影条件](#撮影条件と生成処理の共有)に本体名・撮影方向・形状属性の差分を記入し、`icon_capture_settings()` で読み込めることを確認する |
| [icons.py](../../python/bd_util/maya/ctrl_shp/icons.py)、`shapes/<形状>/icon.png` | `names` と同名の定数と `__all__` を追加し、[撮影・確認・配布](#アイコンの自動生成と配布)を行う |
| `tests/typecheck`、`tests/maya/ctrl_shp`、Editor の関連テスト | 定義の過不足・重複、IDE 補完、画像の実在、往復置換、一括編集、復元、Undo／Redo を確認する |

**Python の定義は当面手書きで管理します。** 形状の追加頻度と定義量を踏まえ、更新漏れを
整合性テストで検出します。画像生成とは独立した方針です。将来、補完用 Python コードを
生成する場合は、NodeOperator と同様に `_generated/` などの生成専用領域と、
公開 API・手動拡張のファイルを分離します。出力先を明示的に限定し、生成物には自動生成の
印を付け、生成物を手編集しません。既存の手書きファイルを上書きする場合は処理を中止し、
再生成後も手動拡張と公開 API が維持されることをテストします。
