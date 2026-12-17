# コントローラーシェイプの共通操作

**工程3-3 実装済み**　`bd_util.maya.ctrl_shp` は既存の `transform` や `joint` の直下にある
個別の `bdCtrlShp_` 系シェイプを調べます。Editor への登録や Qt の初期化は不要です。
照会ではプラグインをロードせず、シーンの構成、選択、Undo 履歴を変更しません。
[通常版 Cube の一括作成](#通常版-cube-の一括作成)と[削除・再作成](#通常版-cube-の削除と再作成)に対応しています。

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
| `state.focus_bounding_boxes` | `state.focus_bounding_box` | `BdCtrlShpFocusBoundingBox` |

単一取得は該当する役割の候補がなければ `None` を返し、複数あれば親パスと候補名を含む
`ValueError` を送出します。本体が1つなら `state.definition` で形状定義、
`state.shape_type` で形状名、`state.deformable` で変形版かどうかを取得できます。
これら3項目は本体がない場合は `None`、本体が複数なら `ValueError` です。
`state.has_focus_bounding_box` は補助シェイプが1つ以上あれば `True` を返します。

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
| `bdCtrlShp_FocusBoundingBox` | フォーカス範囲を決める補助シェイプ。本体の数に含めない |
| `bdCtrlShp_Gallery`、`nurbsCurve`、`locator` など | 管理対象外。どちらの候補にも含めない |

## 通常版 Cube の一括作成

[開発工程](node_operator/roadmap.md#コントローラーシェイプの開発計画)は `bdCtrlShpEditor` と共有します。
同じ親の指定は最初の1件にまとめ、本体のない親だけに [通常版 Cube](../../README.md#コントローラー用-cube)
を追加します。通常版 Cube がすでにある親の名前や設定、ほかの子は変更しません。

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
| `changes` | 指定順の `ShapeChange` のタプル。各項目には `controller_name`、`controller_path`、`action`、`reason` がある |
| `errors` | `reason` に実行できない理由がある項目。実行できる項目の `reason` は `None` |
| `can_apply` | 実行できない項目がなければ `True` |
| `would_change` | 全体を実行でき、変更が1件以上あれば `True` |

`action` は `create`（作成）、`replace`（置換）、`delete`（削除）、`unchanged`（変更不要）です。
別の形状の作成や既存の本体の置換が必要な場合は、操作と
未対応の理由を返します。複数の本体がある場合も変更を止めます。ロック中、参照中、
または複数の DAG パスを持つ親には新規作成できません。

`set_shape()` は単独で呼べます。実行時に再確認し、問題があれば全件の変更を中止します。
`preview.raise_for_errors()` と同様に該当する親と理由をまとめて `ValueError` で示します。
変更不要ならプラグインをロードせず、Undo 履歴を増やしません。戻り値は `None` です。

作成時に `bdUtilNodes.mll`、作成・削除時に `bdUtilCommands.py` を必要に応じてロードします。
ロードに失敗すると変更前に `RuntimeError` になります。旧版の `bdUtilCommands.py` が
ロード済みなら、作業を保存して Maya を再起動してください。
[Maya コマンド](mpx_command.md#bdutilcommands-のコントローラーシェイプ編集)が
一括操作ごとに1回の Undo／Redo で戻せるようにし、途中で失敗した場合は変更を巻き戻します。

## 通常版 Cube の削除と再作成

`shape_type=None` は確認なしで通常版 Cube を削除します。唯一の子でも親とその属性は残り、
管理対象外の子や親の選択を維持します。削除されたシェイプ自体の選択は Undo 後も戻りません。
本体も補助シェイプもない場合は `unchanged` です。

本体が複数、通常版 Cube 以外、FocusBoundingBox がある、本体に入出力接続がある場合は
削除を中止します。親または本体がロック中、参照中、複数の DAG パスを持つ場合も同様です。
`preview_shape(*ctrls, shape_type=None)` で削除できない親と理由を事前に確認できます。

削除後に設定を再利用するには、呼び出し側で `CubeSettings` を保持します。
次の例は、既存の通常版 Cube の設定を取得し、削除と再作成を順に行います。

```python
from bd_util import node_types
from bd_util.maya import ctrl_shp

parent = "Rig:L_arm_ctrl"
state = ctrl_shp.shape_state(parent)
main = state.main_shape
if isinstance(main, node_types.BdCtrlShpCube):
    saved = ctrl_shp.capture_cube_settings(main)
    ctrl_shp.set_shape(parent, shape_type=None)
    ctrl_shp.set_shape(
        parent, shape_type="Cube", cube_settings={state.controller_path: saved}
    )
```

- `name` は名前空間を除いた本体の短名です。再作成時は親の現在の名前空間を使い、
  既存の子と名前が衝突した場合は Maya が連番を付けます。
- `values` は属性名と値の組のタプルです。Cube 固有の形状・描画設定70項目と
  `overrideEnabled`、`overrideRGBColors`、`overrideColor`、`overrideColorR/G/B/A` の
  7項目を保持します。距離は cm、角度は度です。ユーザー追加属性などは復元しません。
- `cube_settings` は作成時点の親の `controller_path` をキーにします。親の名前や階層が
  変わった場合はパスを取り直してください。指定のない親には既定値で作成し、
  既存の本体には適用しません。作成と設定の復元は1回の Undo で取り消せます。

### 呼び出し側との分担

`bd_util` から `bd_tools` や `bd_rig` への依存は設けません。

| 担当 | 管理する内容 |
| --- | --- |
| `ctrl_shp` | 命名、変更の事前確認、作成・置換・削除、設定の取得と適用、属性の互換性 |
| 呼び出し側 | 対象の選択、取得した設定を保持する期間、再作成時に渡す情報 |
| `bdCtrlShpEditor` | リグごとの登録・グループと検索、UI、編集中の一時保持、シーン保存、JSON の継承 |

将来、形状ごとのアイコンとファイルパスの取得機能も util にまとめます。
アイコンを表示するウィジェットやユーザーの選択状態は利用側で扱います。

### 命名

`ctrl_shp` から新規作成する場合は親と同じネームスペースに置きます。
親の名前に役割ごとの接尾辞を付けます。補助シェイプの作成と任意名の指定は今後の予定です。

| 役割 | 接尾辞 | 親が `Rig:L_arm_ctrl` の場合 |
| --- | --- | --- |
| 本体 | `BDMainShape` | `Rig:L_arm_ctrlBDMainShape` |
| FocusBoundingBox | `BDFocusBBShape` | `Rig:L_arm_ctrlBDFocusBBShape` |

同じ親の直下で既存の名前と衝突するときは、Maya が新しい名前に `BDMainShape1`、
`BDMainShape2` のように連番を付けます。既存の子の名前や並びは維持します。

## 今後の計画

後続工程では変形入力・接続、FocusBoundingBox の先頭配置と設定復元、異なる形状間での
同名かつ互換性のある属性の引き継ぎを追加します。FocusBoundingBox 対応後は
`None` で本体と補助シェイプの両方を削除します。
