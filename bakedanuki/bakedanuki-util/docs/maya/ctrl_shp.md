# コントローラーシェイプの共通操作

**工程3-1-1 実装済み**　`bd_util.maya.ctrl_shp` は既存の `transform` や `joint` の直下にある
個別の `bdCtrlShp_` 系シェイプを調べます。Editor への登録や Qt の初期化は不要です。
照会ではプラグインをロードせず、シーンの構成、選択、Undo 履歴を変更しません。
`ctrl_shp` による作成・置換・削除は[今後の計画](#今後の計画)です。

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

## 今後の計画

[開発工程](node_operator/roadmap.md#コントローラーシェイプの開発計画)は `bdCtrlShpEditor` と共有します。
以下は今後の編集機能の設計です。既存の [Cube のノードと作成例](../../README.md#コントローラー用-cube)は
パッケージの README にあります。

### 呼び出し側との分担

`bd_util` から `bd_tools` や `bd_rig` への依存は設けません。

| 担当 | 管理する内容 |
| --- | --- |
| `ctrl_shp` | 命名、変更の事前確認、作成・置換・削除、設定の取得と適用、属性の互換性 |
| 呼び出し側 | 対象の選択、取得した設定を保持する期間、再作成時に渡す情報 |
| `bdCtrlShpEditor` | リグごとの登録・グループと検索、UI、編集中の一時保持、シーン保存、JSON の継承 |

将来、形状ごとのアイコンとファイルパスの取得機能も util にまとめます。
アイコンを表示するウィジェットやユーザーの選択状態は利用側で扱います。

本体は親ごとに最大1つです。別の個別形状や変形版も識別し、本体のない親にだけ新規作成します。
複数の本体を検出したときは、どれを残すかを自動で決めず、変更を止めて理由を返します。

### 命名

`ctrl_shp` から新規作成する場合は親と同じネームスペースに置きます。
親の名前に役割ごとの接尾辞を付けます。スクリプトから任意の名前も指定できるようにします。

| 役割 | 接尾辞 | 親が `Rig:L_arm_ctrl` の場合 |
| --- | --- | --- |
| 本体 | `BDMainShape` | `Rig:L_arm_ctrlBDMainShape` |
| FocusBoundingBox | `BDFocusBBShape` | `Rig:L_arm_ctrlBDFocusBBShape` |

既存の名前は照会時に変更せず、置換ではその名前を引き継ぎます。`None` を経由した再作成では
呼び出し側から渡された保存名を復元します。衝突時は既存ノードを維持し、新しい名前に
`BDMainShape1`、`BDMainShape2` のように連番を付けます。FocusBoundingBox を最初の
shape に移動しても、本体と補助シェイプの名前を付け替える必要はありません。

### Python からの編集案

以下は実装前の呼び出し例です。関数名や戻り値の詳細は各工程で確定します。
複数の対象は可変長位置引数で受け取り、`shape_type` は必須のキーワード引数にします。

```python
from bd_util.maya import ctrl_shp

ctrls = ("Rig:L_arm_ctrl", "Rig:R_arm_ctrl")
preview = ctrl_shp.preview_shape(*ctrls, shape_type="Cube")
ctrl_shp.set_shape(*ctrls, shape_type="Cube")
```

### 変更の事前確認と実行

1. 事前確認では、対象ごとに作成・置換・削除・変更不要・エラーと理由を返します。
   シーン、選択、Undo 履歴を変更しません。
2. 実行時に全対象の現在の構成と編集可否を確認します。ロックやリファレンスなどで
   必要な変更ができない場合は名前と理由をまとめ、全体を中止します。
3. 作成が必要になった時点で `bdUtilNodes.mll` を自動ロードします。失敗した場合は
   シーンを変更せず、原因を呼び出し側へ返します。同じ型は再利用し、全件が変更不要なら
   Undo 履歴も増やしません。
4. [`Nodes` と `ModifierManager`](node_operator/modifier_manager.md) を共有し、
   [Maya 標準の Undo への接続](mpx_command.md)を通じて一括操作を1回で Undo／Redo
   できるようにします。途中失敗時は変更を巻き戻します。唯一の shape の削除でも、
   親とその属性、管理対象外の子、操作前のコントローラー選択を保ちます。

### 通常版 Cube から始める範囲

最初は通常版 Cube の作成と `shape_type=None` による削除を扱います。再作成に備えて
本体名、shape 側の `drawOverride` の色、形状・描画属性の値を取得し、同じ型へ適用できます。
別の本体型、変形版、FocusBoundingBox や未対応の外部接続を失う変更は、復元に対応するまで
事前検証で止めます。

後続工程では変形入力・接続、FocusBoundingBox の先頭配置と設定復元、異なる形状間での
同名かつ互換性のある属性の引き継ぎを追加します。FocusBoundingBox 対応後は
`None` で本体と補助シェイプの両方を削除します。
