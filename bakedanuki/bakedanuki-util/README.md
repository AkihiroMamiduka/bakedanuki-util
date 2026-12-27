# bakedanuki-util

`bakedanuki-util` は、Autodesk Maya での Python ツール開発を扱いやすくするためのユーティリティパッケージです。

今後制作予定のリグシステムパッケージ `bakedanuki-rig` で使用するために開発しています。その中でも、リグシステム専用ではなく他の Maya ツール開発でも使える汎用部分を `util` として切り出しています。

現在は **v0.2.0 / pre-1.0.0 の開発中パッケージ**です。API は今後変わる可能性がありますが、Maya のノード操作を Python から短く、読みやすく、できるだけ OpenMaya に近い形で扱えることを目指しています。

## Status

- Target: Maya 2025 / 2026 / 2027 / Python 3.11.4 以降
- Release verification: Windows / Maya 2025 / 2026 / 2027
- Bundled native plug-in: Windows / Maya 2025 / 2026 / 2027
- Runtime: Maya 専用
- Distribution: Maya Module
- Stage: pre-1.0.0 / active development
- License: MIT

現時点では開発中の Maya Python ユーティリティとして扱ってください。

## What This Package Provides

主な機能は次の通りです。

- `NodeOperator`
  - Maya ノードを Python クラスとして扱うためのラッパーです。
  - `node.input1D[0].set(10.0)` のように、プラグ操作をオブジェクト経由で書けます。
- `Nodes`
  - ノード作成と既存ノード変換を、同じ `ModifierManager` から扱う統合入口です。
  - `bd_nodes.create.transform()` / `bd_nodes.existing.transform()` のように用途を明示できます。
- `ModifierManager`
  - `MDGModifier` / `MDagModifier` をまとめて扱う管理クラスです。
  - `MPxCommandBase`のundo / redoと失敗時rollbackを構成します。
- `MPxCommandBase`
  - 再利用可能なscene処理をMayaのcommandとundo queueへ接続するAPI 2.0基盤です。
- `bdUtilCommands`
  - [コントローラーシェイプの編集](docs/maya/mpx_command.md#bdutilcommands-のコントローラーシェイプ編集)では
    既存の親を残したまま、Cube とフォーカスの作成・置換・削除や属性・変形入力の編集を行います。
  - 移動・回転属性のXYZ値を子の位置・姿勢を補償しながら丸める4つのMaya commandと、
    子を維持したまま目標XYZへ設定する4つのMaya commandです。
  - 複数ノードを一回のUndoで処理する型付きfacadeは
    [MPxCommand](docs/maya/mpx_command.md)を参照してください。
- `TransformMatrix`
  - matrix plug や `MMatrix` を、合成・逆行列・TRS 分解が可能なスナップショット値として扱います。
- Numeric compound values
  - `Double2` / `Double3` / `Double4`、`Float2` / `Float3`をimmutableな値として扱い、
    同型同士の加減算とscalarによる乗除算を行えます。
- `Quat`
  - Quaternion plugのraw値をimmutableに保持し、積・変換・逆元・正規化・補間を扱います。
- Attribute / Plug helpers
  - `AttributeField`, `AttrOperator`, `PlugOperator` により、クラス定義とインスタンス操作を分けて扱います。
- Keyframe operations
  - `node.tx.keyframe.bake()`で1属性、`node.keyframes.bake()`で1nodeの属性群、
    `bd_nodes.keyframes.bake([...])`で複数nodeの評価済み入力を時間入力カーブへ置換できます。
    ベイク後は`node.keyframes.reduce_keys()` / `bd_nodes.keyframes.reduce_keys([...])`で
    既存カーブをまとめて削減できます。
    別layerは`.anim_layer()`で明示します。
  - `bdu.AnimationClip`は複数node・属性の保存、編集、JSON入出力、復元を扱います。
  - `bdu.AttrSnapshot`は複数nodeの現在値を保存し、JSON入出力と属性単位の復元を行います。
- JSON file utilities
  - `bdu.json_file.write(path, data)` / `read(path)`で設定やプリセットをUTF-8 JSONへ保存・読込できます。
  - 親フォルダは既定で作成します。`AnimationClip`と`AttrSnapshot`には専用の`save()` / `load()`もあります。
  - 詳細は[JSONファイル入出力](docs/py/json_file.md)を参照してください。
- Site information / Web browser
  - `bd_util.site.SITE_BASE_URL`と`build_url()`で共通サイトURLを扱います。
  - `bd_util.py.web.open_url()`でHTTP/HTTPSのURLを既定ブラウザーへ渡します。
  - JSONは初回読込後に保持し、変更は正規reloadまたはMaya再起動で反映します。
    詳細は[サイト情報とブラウザー起動](docs/site.md)を参照してください。
- Node class generator
  - Maya の DG ノード情報から `NodeOperator` 定義を生成する開発用ジェネレーターがあります。
  - Maya 2025を基準に、固定plugin profileからMaya 2026 / 2027のschema差分だけを
    sparse overlayとして生成します。
- Maya UI foundation
  - PySide6のbinding facade、通常Window、workspaceControlを使うdockable Window、状態保存、
    配置reset、Maya callback lifecycleを共通化します。
  - Maya 2025 / 2026 / 2027で同じUI互換性テストを実行できます。
  - 詳細は[UI utilities](docs/ui/README.md)を参照してください。

## Quick Example

### Transform Matrix

```python
from maya import cmds
import bd_util as bdu

src = cmds.createNode("transform", name="src")
dst = cmds.createNode("transform", name="dst")

bd_nodes = bdu.Nodes()
src_dag = bd_nodes.existing.transform(src)
dst_dag = bd_nodes.existing.transform(dst)

local_tm = src_dag.get_local_matrix(dst_dag)
translate = local_tm.translate
inverse_tm = local_tm.inverse()

world_tm = src_dag.worldMatrix[0].get()
world_translate = world_tm.translate
```

matrix plug の `get()` は `TransformMatrix` を返します。`translate` / `rotate` /
`scale` / `shear` / `quat` は、対応するimmutableなsnapshot値として取得できます。
`rotate` は XYZ order の degree です。

詳細は [TransformMatrix](docs/maya/transform_matrix.md) を参照してください。

### NodeOperator の型注釈

空の list にノードを追加する場合は、`bdu.node_types` で要素型を指定できます。

```python
bd_nodes = bdu.Nodes()
joints: list[bdu.node_types.Joint] = []
for i in range(10):
    joints.append(bd_nodes.create.joint(name=f"j_{i}"))
```

`joints` の要素には `Joint` の属性とメソッドが補完されます。

### Maya version 別の NodeOperator 補完

実行時の NodeOperator schema は Maya 2025 / 2026 / 2027 から自動判定されます。
IDE の補完対象だけを明示する場合は、`typing_maya_version` を指定できます。

```python
bd_nodes = bdu.Nodes(typing_maya_version="2027")
```

この指定は`bd_nodes.create` / `bd_nodes.existing`の静的な見え方だけを選び、
実行 Maya の選択、version 検証、利用可能 node の変更には使われません。省略または
`None` の場合は補完設定を使い、初期状態では3 versionに共通する補完面になります。
複数 version を対象にする場合は `"2026+"` のように下限を指定します。

```python
bd_nodes = bdu.Nodes(typing_maya_version="2026+")
bevels: list[bdu.node_types.maya2026_plus.PolySmartBevel] = []
bevels.append(bd_nodes.create.polySmartBevel())
```

現在の `"2026+"` は Maya 2026 / 2027 の共通面です。
`"2025+"` は初期設定と、`"2027+"` は `"2027"` と同じ範囲になります。
将来、正式対応 version が増えると `+` の対象も広がります。
型注釈を version ごとの補完面に合わせる場合は、
`bdu.node_types.maya2027.Joint` または
`bdu.node_types.maya2026_plus.PolySmartBevel` のように対応する module を指定します。

`Nodes()` の既定補完を変更する場合は、配布フォルダーの外に
`bd_util_typing_config.pyi` を用意し、IDE の `stubPath` から参照します。
例えば、`config/bakedanuki/typings/bd_util_typing_config.pyi` に指定する内容です。

```python
from bd_util.typing_profiles import Maya2026Plus as DefaultNodes

__all__ = ["DefaultNodes"]
```

外部設定を保持したまま配布を更新できます。既存の `stubPath` がある場合はその先へ
ファイルを追加します。明示した `typing_maya_version`、外部設定、パッケージ標準値の
順で優先し、外部設定がなければ `Maya2025Plus` を使います。
同梱の `config` は標準値とテンプレートの置き場です。
プロジェクト用・個人共通の配置例は [補完設定](python/bd_util/config/README.md) を参照してください。

### Numeric Compound Values

```python
import bd_util as bdu

left = bdu.Double3(1.0, 2.0, 3.0)
right = bdu.Double3(3.0, 2.0, 1.0)

center = (left + right) * 0.5
# Double3(2.0, 2.0, 2.0)
```

演算結果は元と同じ具体型の新しい値です。要素積、異なる型同士の演算、unit値型の
演算は暗黙に定義しません。詳細は
[Numeric Compound Values](docs/maya/numeric_compound_values.md)を参照してください。

### Quaternion

```python
import bd_util as bdu

aim = bdu.Quat.from_vectors(
    source=(1.0, 0.0, 0.0),
    target=(0.0, 1.0, 0.0),
)
offset = bdu.Quat.from_euler((0.0, 30.0, 0.0), rotate_order="xyz")
result = aim * offset
rotate = result.to_euler(rotate_order="xyz")
```

`Quat`は`(x, y, z, w)`順のraw値を保持し、作成時の自動正規化や`q` / `-q`の
符号統一を行いません。Euler変換の`rotate_order`には回転順序名またはMayaの
`rotateOrder` indexを渡せます。詳細は[Quat](docs/maya/quaternion.md)を参照してください。

### Unified Node Access

`Nodes` の操作入口には、ノードの集合と区別できる `bd_nodes` を推奨変数名として使います。

```python
from maya import cmds
import bd_util as bdu

cmds.createNode("transform", name="existing_node")

mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)

created = bd_nodes.create.transform(name="new_node")
existing = bd_nodes.existing.transform("existing_node")

mod.do_it_dag()
```

`bd_nodes.create` と `bd_nodes.existing` は同じ `ModifierManager` を共有します。
`bd_nodes.existing("nodeName")` と呼ぶと、既存ノードの nodeType を自動判定できます。

### Create Nodes

```python
import bd_util as bdu

mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)

pma = bd_nodes.create.plusMinusAverage(name="pma")
mult = bd_nodes.create.multiplyDivide(name="mult")

mod.do_it_dg()
```

`bd_nodes.create` は、同じ `ModifierManager` を使うノード作成アクセサです。
生成メソッド名は、基本的に Maya の nodeType 名に合わせています。

```python
compose = bd_nodes.create.composeMatrix(name="compose")
decompose = bd_nodes.create.decomposeMatrix(name="decompose")
```

Python キーワードと衝突する `and`, `or`, `not` などは、`and_()`, `or_()`, `not_()` のように末尾 `_` を付けます。

### Native Plug-in Node

v0.2.0 には、Windows版 Maya 2025 / 2026 / 2027 向けの
`bdUtilNodes.mll` をそれぞれ同梱します。Maya Moduleが実行中のMaya versionに対応する
`plug-ins/maya<version>` をplug-in pathへ追加します。

Maya の Plug-in Manager で `bdUtilNodes.mll` をロードすると、
固定2入力の `bdDbl3_Multiply` と、可変長入力の `bdDbl3_MultiplyMulti` を
`Nodes` から使用できます。

```python
import bd_util as bdu

mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)

mult = bd_nodes.create.bdDbl3_Multiply(name="mult")
mult.input1.set((2.0, 3.0, 4.0))
mult.input2.set((5.0, 6.0, 7.0))

mod.do_it_dg()

print(mult.output.get().as_tuple())  # (10.0, 18.0, 28.0)
```

`bdDbl3_Multiply` の `input1` と `input2` は `double3` です。2入力を成分ごとに
乗算します。

任意個の `double3` を乗算する場合は `bdDbl3_MultiplyMulti` の multi attribute
`input` を使用します。既存要素を成分ごとに乗算し、要素がない場合は
`(1.0, 1.0, 1.0)` を返します。

```python
multi = bd_nodes.create.bdDbl3_MultiplyMulti(name="multi")
multi.input[0].set((2.0, 3.0, 4.0))
multi.input[3].set((5.0, 6.0, 7.0))
```

### コントローラー用 Cube

Windows 版 Maya 2025 / 2026 / 2027 向けの `bdUtilNodes.mll` に、線と面を切り替えられる Cube 2種を収録しています。

既存のコントローラーの形状は [`bd_util.maya.ctrl_shp`](docs/maya/ctrl_shp.md) で調べられます。
通常版と変形版の両方を `Cube` と認識し、`deformable` で区別します。
本体とフォーカスの変形設定は個別に管理できます。両方を使う手順は
[変形とフォーカス範囲](docs/maya/ctrl_shp.md#第5段階-変形とフォーカス範囲)、
対応版ごとの確認内容は[総合確認](docs/maya/node_operator/testing.md#工程5-15-総合確認)にまとめています。
例えば `L_arm_ctrl` に本体が1つある場合は、次のように取得します。

```python
from bd_util.maya import ctrl_shp

state = ctrl_shp.shape_state("L_arm_ctrl")
print(state.shape_type, state.deformable, state.has_focus_bounding_box)
```

既存の親に通常版 Cube を追加する場合は、[事前確認と一括作成](docs/maya/ctrl_shp.md#通常版-cube-の一括作成)を
利用できます。既存の通常版 Cube は維持し、新規作成分だけを1回の Undo で取り消せます。

```python
ctrl_shp.set_shape("L_arm_ctrl", "R_arm_ctrl", shape_type="Cube")
```

通常版 Cube の[属性を一括編集](docs/maya/ctrl_shp.md#一括編集と復旧)するには、
対象の親と末端属性のロングネームを指定します。

```python
controllers = ("L_arm_ctrl", "R_arm_ctrl")
ctrl_shp.set_values(*controllers, values={"size": 1.5})
result = ctrl_shp.multiply_values(*controllers, values={"geoScaleX": 2.0})
for item in result.skipped:
    print(item.controller_path, item.name, item.reason)
```

`set_shape(..., shape_type=None)` は通常版・変形版の Cube と同じ親のフォーカスを
まとめて削除します。再作成時に両役の設定と変形入力を戻すには、
[削除前に設定を取得](docs/maya/ctrl_shp.md#工程5-14-本体とフォーカスの一時保持)してください。
変形入力以外の配線を含めて元に戻すには、削除を Undo します。

| ノード | 描画方式 | 変形入力 |
| --- | --- | --- |
| `bdCtrlShp_Cube` | Geometry | — |
| `bdCtrlShp_DeformableCube` | SubScene | `deformMatrix`／`deformScale`／`deformQuat`／`deformRotate` |

各ノードの `drawStyle` で `Line`（既定）または `Fill` を選べます。Channel Box で編集する静的属性です。軸、面位置、面スケール、静的変換、Wide、Part、Fin、GuideLine と OffsetLine は両モードに適用されます。輪郭全体を調整する `geoOffset`、`geoRotate`、`geoScale` とその XYZ 子属性は、親 transform の変換と独立しています。[統合型の描画・速度検証](../../native/maya/experiments/filled_cube/README.md#統合-cube-の試作)

Cube、Square、Gallery、FocusBoundingBox が追加する属性は、Maya と NodeOperator で同じロングネームを使います。

### Fill の描画

`Fill` は標準の locator の表示色と選択色を使い、既定形状では Shaded（5キー）と Wireframe（4キー）の両方で6面を単色で描きます。各面を2枚の三角形に分け、面の中央から親 transform を選択できます。

- `wide` は各面の外周から `wideWidth` の半分の幅を帯として塗り、中央に開口を残します。幅が広がって開口が閉じるとその面をすべて塗り、幅が 0 の場合は外周線を表示します。
- `part` は11種類の追加形状の面を生成します。閉じた立体には外向きの面を、平面には両面を使います。
- `fin` は指定した位置・幅・高さで両面を塗ります。高さが 0 のときは省略し、幅が 0 のときに残る高さ方向は線で描きます。
- `guideLine` と `offsetLine` は固定幅の線で結びます。通常の奥行き判定に従うため、閉じた不透明な本体の内部は面に隠れます。

本体と追加形状は同じ静的変換に従い、変形型では `deformType` で選んだ入力にも追従します。境界には追加形状の頂点と補助線の端点を含めます。`drawOnTop` と `transparency` は面と線に適用されます。

```python
from maya import cmds
import bd_util as bdu

cmds.loadPlugin("bdUtilNodes", quiet=True)
mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Cube(name="fill_ctrl")
mod.do_it_dag()
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dg()
```

### 固定 Cube

以下は `bdCtrlShp_Cube` の作成例と設定です。

```python
from maya import cmds

cmds.loadPlugin("bdUtilNodes", quiet=True)
ctrl = cmds.createNode("transform", name="cube_ctrl")
cmds.createNode("bdCtrlShp_Cube", parent=ctrl, name="cube_ctrlShape")
cmds.select(ctrl)
```

既定値では各軸のローカル座標 `±0.5 cm` に置いた8頂点・12辺を、標準の細線・不透明で描きます。
両方の Cube で、次の8属性により軸と各面の位置を調整できます。

| 属性 | 型 | 既定値 |
| --- | --- | --- |
| `axis1` | enum | `+X`（0） |
| `axis2` | enum | `+Y`（2） |
| `offset1P` | doubleLinear | 0.5 cm |
| `offset1N` | doubleLinear | 0.5 cm |
| `offset2P` | doubleLinear | 0.5 cm |
| `offset2N` | doubleLinear | 0.5 cm |
| `offset3P` | doubleLinear | 0.5 cm |
| `offset3N` | doubleLinear | 0.5 cm |

軸 enum は `+X / -X / +Y / -Y / +Z / -Z` の順に `0..5` です。
第3軸は第1軸と第2軸の外積で求めます。第1軸と第2軸が同じ軸を指す場合は、
第1軸が `±Y` なら第2軸を `+Z`、それ以外なら `+Y` として形状を計算します。
`offset` に続く数字は基準軸、`P` と `N` は正側面と負側面を表します。
基準原点からの端座標は、正側が設定値、負側が設定値の符号を反転した値です。
距離は負値・ゼロ・面の反転を許容し、自動的には補正しません。
形状調整属性は、Channel Box や NodeOperator で直接編集する静的な設定です。
親属性・子属性ともに `keyable=False`、`connectable=False` です。

固定版の Channel Box では、独自属性は `axis1` から始まります。
変形版では `deformType`、ロックされた区切り線、`axis1` の順に表示します。
両型とも、設定グループの間に区切り線を置きます。
付属線の設定は Fin、Part、Wide、GuideLine、OffsetLine の順です。
`size` の次に Template の設定があり、その後に `drawOnTop`、`transparency`、`drawStyle`、`drawWidth` が並びます。[Template の設定](#コントローラーの-template-表示)

表示設定の `drawOnTop`（bool、既定 `False`）を ON にすると、不透明なモデルの後ろにある
Cube の線もビューポートの前面に表示します。Wide・Part・Fin・GuideLine・OffsetLine にも適用します。
線の色は各パネルの Selection Highlighting とノードの drawOverride に従います。
クリック選択は Maya の奥行きと選択設定に従います。検証した通常のオブジェクト選択では、
手前のメッシュと重なる線をクリックするとメッシュが選ばれ、遮蔽物のない線では Cube が選ばれます。

`drawWidth` は `Line` の描画線の幅を画面上のピクセル数で指定します。Fill の補助線は固定幅です。
既定値と最小値は `1.0` で、`2.5` などの小数も指定できます。拡大表示や変形行列の適用後も
同じピクセル幅で描き、形状の頂点とバウンディングボックスは線幅に依存しません。

`transparency` は本体と全付属線の透明度です。既定の `0` は不透明、`0.25` は
25%透明で、選択色や drawOverride の色にも同じ透明度がかかります。`1` は完全透明で、線の描画と
ビューポートでのクリック選択が無効になります。Outliner から選んで値を戻せます。
透明度はフォーカス範囲に影響しません。3つの表示属性はいずれも Channel Box で直接編集でき、
外部からの接続と属性を明示したキー設定にも対応します。

標準版の `axisSwap`（bool、既定 `False`）は `axis2` の直後にあります。
ON は原型の基準座標を `(1st, 2nd, 3rd) → (2nd, 1st, -3rd)` に対応させます。
面位置と面スケール、および Axis 系 TRS は指定した軸に適用されるため、たとえば
`offset1P` は ON でも第1軸の正側面の位置を決めます。
外周12辺は同じ位置を通り、Part と Fin は交換後の面へ移ります。ねじれた面では、
交換後の角順で三角分割し、Wide の内枠と Part の接合に使います。

標準版の面スケールは、`scale1P` など各面に1個ずつある `double2` です。
子属性は面に続けてスケール方向の軸番号を付けます。`scale1P2` は第1軸の正側面を第2軸方向に拡縮します。
子の並びは、1st面が 2nd・3rd、2nd面が 1st・3rd、3rd面が 1st・2nd です。
各成分の既定値は `1` で、0と負値も使えます。隣接面から同じ頂点の同じ成分に作用する倍率は乗算します。
たとえば正の1st面の2nd倍率を2、正の3rd面の2nd倍率を3にすると、両面が接する頂点の2nd成分は本体中心から6倍の距離になります。
面位置は拡縮前の基準範囲を定めます。面位置が重なっている軸については、その軸の正側面と負側面の倍率を平均します。

| 全体変換の属性 | 型 | 既定値 | 適用先 |
| --- | --- | --- | --- |
| `rootSize` | double | 1 | 平行移動を含む全体の一律拡縮 |
| `geoOffset`／`geoRotate`／`geoScale` | doubleLinear3／doubleAngle3／double3 | (0, 0, 0)／(0, 0, 0)／(1, 1, 1) | 親 transform のローカル XYZ |
| `axisOffset`／`axisRotate`／`axisScale` | doubleLinear3／doubleAngle3／double3 | (0, 0, 0)／(0, 0, 0)／(1, 1, 1) | 指定した1st・2nd・3rd軸 |
| `size` | double | 1 | 移動や回転を適用する前の形状の一律拡縮 |

面位置と面スケールで組み立てた頂点へ、`size`、`axisScale`・`axisRotate`・`axisOffset`、軸指定、
`geoScale`・`geoRotate`・`geoOffset`、`rootSize` の順で適用します。`axisRotate` の回転順は第1軸、第2軸、第3軸、
`geoRotate` の回転順は XYZ です。
たとえば `geoOffsetX=1 cm` に `rootSize=2` を適用すると、平行移動も2 cmになります。
面スケールの各成分、`axisOffset`・`axisRotate`・`axisScale` の 1～3 の子属性、
`geoOffset`・`geoRotate`・`geoScale` の XYZ 子属性は個別に編集できます。
形状全体のアニメーションには親 transform または変形対応 Cube の変形入力を使用します。

`guideLine`（bool、既定 `False`）を ON にすると、対向面の中央を結ぶ3本のガイド線を追加します。
本体の色・選択可否に従い、各面の中央はその面の4頂点の平均です。
境界の大きさは変わりません。NodeOperator では `shape.guideLine.set(True)` を使い、
最後に `mod.do_it_dg()` で反映します。ガイドだけのテンプレート表示はありません。

#### Wide

標準版の2種は、`wide` で Cube の外側12辺を残し、各面に内枠を描けます。

| 属性 | 型・既定値 | 効果 |
| --- | --- | --- |
| `wide` | bool・`False` | 各面の内枠を表示する |
| `wideWidth` | doubleLinear・0.05 cm | 内枠を面の各辺からこの値の半分だけ内側に置く。最小値は0 |

既定の一辺1 cmの Cube では、内枠の一辺は0.95 cmです。幅0では外側の辺だけを描きます。
幅を広げて開口が閉じると、その面の内枠が消えます。長方形の面では、閉じる幅は面の短辺の長さです。
幅は面位置と面スケールを反映した形状上で測り、ねじれた面では三角形上の距離で近似します。
完成した内枠には本体と同じ全体変換と、変形対応版では `deformType` で選んだ変形がかかります。
Part を併用すると、Part に入る内枠の線を接合部で切り詰めます。Part の取り付け位置と向きは元の Cube 面で決まります。

#### Part

標準版の2種は、`part` で Cube の面中央に小形状を追加できます。
面位置と面スケールに応じて取り付け点と向きが変わり、Part の寸法は Part の倍率で決まります。
通常線の Part は本体と同じ色・選択可否に従い、表示された輪郭を境界にも含めます。

| 属性 | 型・既定値 | 効果 |
| --- | --- | --- |
| `part` | bool・`False` | Part を表示する |
| `partShape` | enum・`Arrow2D` | `bdCtrlShp_Gallery` と共通の11種類から選ぶ |
| `partType` | enum・`AtEnd` | `AtEnd` (0) は代表面、`AtEnds` (1) は6面に配置する。代表面は `axisSwap` が OFF なら +1st、ON なら +2nd |
| `partOffset` | doubleLinear・0 cm | 取り付け方向に沿って移動する |
| `partSize` | double・1 | Part の長さ・幅・高さへ共通の倍率を掛ける |
| `partMainSize` | double・1 | `AtEnds` で代表面の Part に使う追加倍率 |
| `partSubSize` | double・0.5 | `AtEnds` で残り5面の Part に使う追加倍率 |
| `partScaleL` | double・1 | Part の長手方向の倍率 |
| `partScaleW` | double・1 | Part の局所幅の倍率 |
| `partScaleH` | double・1 | Part の局所高さの倍率。`Arrow3D` では0で `Arrow2D` と同じ輪郭になる |

`AtEnds` では `partSize` に、代表面の `partMainSize` または残り5面の `partSubSize` を掛けます。
`partSize=0` や `AtEnds` の配置倍率が0の Part は省きます。
`Arrow3D` の付け根から高さ方向へ伸びる線は、`partOffset=0` で Cube 面に重なっても表示します。
Cube の内部に入る区間は接合部で切り詰めます。
Part の種類と寸法は [Gallery の小形状](../../native/maya/docs/controller-shape.md#小形状の種類と配置) を参照してください。

#### Fin

標準版の2種は、次の静的属性で Fin を1枚追加できます。Channel Box で直接編集でき、Fin の線からも本体を選択できます。

| 属性 | 型・既定値 | 効果 |
| --- | --- | --- |
| `fin` | bool・`False` | `axisSwap` が OFF なら +2nd 面、ON なら +1st 面に Fin を表示する |
| `finType` | enum・`Standard` (0) | `Standard` は両端が張り出し、`Tapered` (1) は既定の幅倍率で幅方向の Plus 側へ低くなる |
| `finOffsetH` | doubleLinear・0.5 cm | 面からの張り出し量。負値で伸び方向が反転し、0で Fin を省略する |
| `finScaleW` | double・1.0 | 本体の幅に対する倍率。幅方向は軸交換が OFF なら第1軸、ON なら第2軸。負値で傾きが反転し、0では高さ方向の線になる |

Fin は第3軸の中央に置き、付け根と幅が面位置・面スケールに追従します。
面スケールを使うと、Standard は取り付け面の軸方向、Tapered は取り付け位置での面法線方向へ伸びます。
法線を決められない縮退面では、両方とも基準の高さ方向を使います。
高さは組み立て時点の距離で、組み立てた Fin には本体と同じ全体変換を適用します。
Fin とガイドは同時に表示できます。ガイドは本体の面中央まで伸び、シェイプの境界は Fin の先端まで含みます。

`offsetLine`（bool、既定 `False`）を ON にすると、親 transform のローカル原点と
静的な形状変換を適用した基準中心を結ぶ線を表示します。基準中心は各軸の両端座標の中点です。
静的な形状を組み立てた時点で始点と終点が一致すると線を省きます。線の両端を境界に含め、本体と同じ色・選択可否に従います。

通常の移動・回転・拡縮は親 transform で操作し、pivot・shear などを含む
親 DAG 階層の最終行列を反映します。継承属性の `localPosition` / `localScale` は
形状へ適用しません。チャンネルボックスでは `localPositionX/Y/Z` と `localScaleX/Y/Z` を非表示にします。
DAG instance と component 編集は対象外です。

Cube 2種は、ビューポートごとの **Show > Selection Highlighting** に従って線の色を決めます。
OFF にしたパネルでは選択中も非選択時と同じ線色で描き、有効なシェイプ・親階層・Display Layer の
`drawOverride` で設定した RGB 色やインデックス色を反映します。線は引き続きクリックして選択できます。
形状調整後の表示と選択、既定形状の速度は Maya 2025 / OpenGL で確認しています。
[固定・変形 Cube の速度研究](../../native/maya/experiments/fixed_cube/README.md)

研究用 DLL を使った過去の描画比較は独立した Maya 起動で行います。現行の統合型の速度を比較する際は、
統合 Cube 追加時のリビジョン `8ab066b1` を基準にします。

### 変形対応 Cube

親の動きに追従するだけなら、描画負荷の低い通常版 `bdCtrlShp_Cube` を使います。
変形版は、変形入力に別のノードの出力を接続してシェイプ自体を動かす場合に選びます。

`bdCtrlShp_DeformableCube` は、固定版と同じ形状調整に対応し、Channel Box の `deformType` で入力を切り替えます。
`deformType` は手動で設定する静的属性です。キー設定と接続は無効です。

| `deformType` | 使用する入力 | 既定値 |
| --- | --- | --- |
| `Matrix`（既定） | アフィン変換用の `deformMatrix` | 単位行列 |
| `Scale` | ローカル X／Y／Z の倍率 `deformScale` | `(1, 1, 1)` |
| `Quat` | XYZW の Quaternion `deformQuat` | `(0, 0, 0, 1)` |
| `Rotate` | XYZ の Euler 角 `deformRotate` と回転順序 `deformRotateOrder` | `(0°, 0°, 0°)`、`xyz` |

入力は直接設定するか、変形を制御する属性に接続します。`deformScale`、`deformQuat`、`deformRotate` は
複合属性への一括接続と各成分への個別接続に対応します。切り替えた後も各入力の値と接続は保持されます。

- `Scale` の負の倍率はその軸で形状を反転し、ゼロはその軸の幅をゼロにします。
- `Quat` は Quaternion を正規化して回転に使います。`q` と `-q` は同じ回転になり、全成分がゼロの場合は単位回転になります。
- `Rotate` の `deformRotateOrder` は Maya 標準の6種類の回転順序に対応し、`rotateOrder` などから独立して接続できます。

静的に組み立てた本体と付属形状に選択した変形を適用し、その結果を親の DAG 階層で変換します。
SubScene で描画し、Cached Playback の各フレームでも変形を反映します。独立した DAG ノードのオブジェクト選択に対応しています。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_DeformableCube(name="cube_ctrl")
driver = bd_nodes.create.transform(name="shape_driver")
mod.do_it_dag()
shape.deformMatrix.connect_from(driver.matrix)
mod.do_it_dg()
```

スケール値だけを接続する場合は、`Scale` を選びます。

```python
shape.deformType.set(shape.deformType.SCALE)
shape.deformScale.connect_from(driver.scale)
mod.do_it_dg()
```

`Rotate` では角度と回転順序を接続します。既存の Quaternion 出力を使う場合は `Quat` を選び、`deformQuat` へ接続します。

```python
shape.deformType.set(shape.deformType.ROTATE)
shape.deformRotate.connect_from(driver.rotate)
shape.deformRotateOrder.connect_from(driver.rotateOrder)
mod.do_it_dg()
```

#### Cube の Scale 直結と行列への変換を比較

Maya 2026／OpenGL で、Fin・Wide・Part・GuideLine を追加した Fill の Cube を1,000個再生しました。
両方式で各 Cube の XYZ へ同じスケールアニメーションを入力し、Channel Box を閉じて71実描画を5回ずつ計測しました。

| 配線 | Cached Playback OFF（ms／実描画） | 充填済み（ms／実描画） |
| --- | ---: | ---: |
| Cube ごとに `composeMatrix` を経由して `deformMatrix` に接続 | 14.78 | 12.83 |
| `deformScale` に直結 | 14.20 | 12.72 |

値は中央値です。代表フレームの画像は一致しました。計測結果は
`build/cube_scale_study/matrix_reuse_release_*` にあります。

変形用の Matrix は、時刻と更新世代が一致する評価済みの値を、面と補助線を含む Fill でも再利用します。
計装版の同条件の再生では、描画時の Matrix プラグ読み出しが1実描画あたり1,000回から0回に減りました。
処理回数と時間の記録は `build/cube_matrix_reuse/instrumented_reuse.txt` にあります。

### コントローラー用 Square

Square は既定値でローカル XZ 平面上の X と Z が `±0.5 cm` の4頂点を標準の細線で結びます。
各型の位置・向き・大きさは親 transform で調整できます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Square` | Geometry |
| `bdCtrlShp_DeformableSquare` | SubScene |

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Square(name="square_ctrl")
mod.do_it_dag()
```

#### Square の形状調整

`axis1` と `axis2` で向きを指定します。第1軸・第3軸が面内、第2軸が法線です。
`offset1P`・`offset1N`・`offset3P`・`offset3N` は面内の各辺の位置を決め、既定値はそれぞれ 0.5 cm です。
`offset2` は第2軸上の平面位置を指定する符号付き距離で、既定値は 0 cm です。

`scale1P3`・`scale1N3`・`scale3P1`・`scale3N1` は各辺の長さ方向の倍率で、既定値は1です。
輪郭の位置と寸法は `offset` 系で、付属形状を含む拡縮は `axisScale1`・`axisScale3` で調整できます。

本体と付属形状を組み立てた後に、Cube と同じ順序で `size`、Axis 系 TRS、軸指定、Geo 系 TRS、`rootSize` を適用します。
形状調整は Channel Box または NodeOperator で直接編集する静的な設定です。

#### Square の付属形状

| 設定 | 効果 |
| --- | --- |
| `fin` | 第1軸の正負側の辺の中央を付け根に結び、第2軸方向に1枚伸ばします。形状は `finType`、高さは `finOffsetH`、幅倍率は `finScaleW` で調整します。 |
| `part` | 調整後の辺の中央から面内の外向きに、Cube と共通の11種類を配置します。`AtEnd` は第1軸の正側、`AtEnds` は4辺を使います。 |
| `wide` | 外周を残し、各辺から `wideWidth` の半分だけ内側に内枠を置きます。幅は既定で0.05 cmです。幅が0か開口が閉じたときは外周線を描きます。 |
| `guideLine` | それぞれ対向する辺の中央をつなぐ、面内の2本のガイド線を追加します。 |
| `offsetLine` | ローカル原点と静的変換後の基準中心を結びます。2点が一致するときは線を省きます。 |

各付属形状の表示は既定で OFF です。表示する線は本体と同様にクリック選択でき、境界に含まれます。
形状属性を編集したときにローカル形状を更新し、変形版では組み立て済みの本体と付属線に `deformMatrix` を適用します。

#### Square の描画設定

通常版と変形版では、Channel Box の Template の次に区切り線を挟み、以下の描画属性が並びます。

| 属性 | 既定値 | 動作 |
| --- | --- | --- |
| `drawOnTop` | `False` | 本体と付属形状を遮蔽物より手前に描きます。クリック選択は Maya の奥行き判定に従います。 |
| `transparency` | `0.0` | 本体と付属形状に `0.0` から `1.0` の透明度を適用します。`1.0` では描画とビューポートでのクリック選択を無効にします。 |
| `drawStyle` | `Line` | `Line` と `Fill` を切り替えます。 |
| `drawWidth` | `1.0` | `Line` の幅を画面上のピクセル数で指定します。最小値は `1.0` です。 |

`drawStyle` は静的設定です。`drawOnTop`、`transparency`、`drawWidth` は接続と属性を明示したキー設定に対応します。
`Fill` は Shaded（5キー）と Wireframe（4キー）の両方で面を描きます。Square の表裏から面をクリック選択できます。
`wide` は外周と内枠の間を塗ります。開口が閉じたときは面全体を塗り、幅がゼロのときは外周線を描きます。
Part と Fin にも面を使い、GuideLine と OffsetLine は固定幅の補助線で描きます。
変形版では面と補助線に同じ変形を適用します。

#### 変形対応 Square

`bdCtrlShp_DeformableSquare` は [変形対応 Cube](#変形対応-cube) と同じ4種類の入力を持ちます。
Channel Box の先頭にある静的な `deformType` で `Matrix`（既定）、`Scale`、`Quat`、`Rotate` を選びます。
本体と表示中の付属形状に選んだ変形を適用した後、親の DAG 階層で変換します。
描画とクリック選択は同じ SubScene の行列に従い、境界は変形後の頂点から求めます。
接続中は Cached Playback の各フレームでも変形を反映します。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_DeformableSquare(
    name="square_ctrl",
)
driver = bd_nodes.create.transform(name="shape_driver")
mod.do_it_dag()
shape.deformMatrix.connect_from(driver.matrix)
mod.do_it_dg()
```

#### Square の再生速度の基準

以下の Simple 版を含む表は開発時の計測記録です。Simple 版で比較する場合は `f7176c87` の配布プラグインを使います。

Maya 2026.3.3、OpenGL、GeForce GTX 1660 SUPER、Parallel Evaluation で計測しました。
956 × 676 の Shaded パネルで Channel Box を閉じ、各型1,000個の共通親を X 方向に 0 から 3 cm まで移動させました。
1〜72フレームの再生を暖機の後に5回行い、各試行の所要時間を71実描画で割った値の中央値を記録しました。

| ノード | キャッシュ OFF（ms／実描画） | Evaluation Cache 充填済み（ms／実描画） |
| --- | ---: | ---: |
| `bdCtrlShp_Square` | 2.965 | 3.609 |
| `bdCtrlShp_DeformableSquare`（行列属性の追加前） | 6.821 | 7.405 |

各条件で再生中のフレーム2・36・72の画像が静止参照と一致しました。計測条件と試行ごとの値は
`build/square_baseline/geometry_baseline/results.json` と `build/square_baseline/subscene_baseline/results.json` に記録しています。

#### 行列属性の追加後の再生

同じ Maya 2026.3.3 の計測条件で、`bdCtrlShp_DeformableSimpleSquare` と
`bdCtrlShp_DeformableSquare` の未接続・既定値を比較しました。1組目は変形版→Simple 版、
2組目は Simple 版→変形版の順に別々の Maya を起動し、キャッシュ条件の順序も反転しました。
接続時は、共通親の移動に加えて、1,000個それぞれの入力行列で異なる X スケールをアニメーションさせました。

| 再生条件 | キャッシュ OFF（ms／実描画） | Evaluation Cache 充填済み（ms／実描画） |
| --- | ---: | ---: |
| Simple 版 | 7.279／7.475 | 7.834／8.497 |
| 変形版・未接続 | 7.586／7.640 | 7.992／8.058 |
| 変形版・1,000行列が変化 | 12.541 | 11.679 |

表の各値は5試行の中央値で、各試行は71実描画です。未接続の変形版は Simple 版よりキャッシュ OFF で
0.165〜0.307 ms／実描画長く、充填済みでは起動順によって差の符号が変わりました。
未接続の両型で再生画像が一致し、行列接続時も代表フレーム2・36・72がそれぞれ静止参照と一致しました。
各試行と画像の照合結果は `build/square_deform_matrix` の `simple_v1`、`simple_v2`、`product_v1`、
`product_v2`、`connected_v1` にある `results.json` に記録しています。

#### 形状調整・付属形状の追加後の再生

Maya 2026.3.3／OpenGL で同じ条件を使い、各型1,000個を別々の起動で計測しました。
以下は5試行の中央値で、各試行の実描画数は71回です。

| 再生条件 | キャッシュ OFF（ms／実描画） | Evaluation Cache 充填済み（ms／実描画） |
| --- | ---: | ---: |
| 固定 Simple 版 | 2.845 | 3.851 |
| 固定版・既定値 | 2.940 | 3.758 |
| 変形 Simple 版 | 7.401 | 8.111 |
| 変形版・既定値／未接続 | 7.020 | 7.580 |
| 変形版・既定形状で1,000行列が変化 | 12.265 | 11.616 |

既定値では各版と対応する Simple 版で、再生中の代表3フレームの画像が一致しました。
行列接続時の画像は、形状調整の追加前の `connected_v1` の画像とも一致しました。
試行ごとの値と表示・選択の確認結果は `build/square_static` の `fixed_v1`、`fixed_simple_v1`、
`deformable_v1`、`deformable_simple_v3`、`connected_v1` にある `results.json` に記録しています。

#### 描画設定の追加前後の再生

描画設定追加前の `31eb32aa` と追加後の同じ型を、Maya 2026.3.3／OpenGL の同じ条件で比較しました。
各型1,000個、Shaded、Channel Box 非表示で、5試行の中央値を記録しました。
起動順とキャッシュ条件の順序を反転して2組測定しました。

| 既定 `Line` の条件 | 正順の差 OFF／充填済み | 逆順の差 OFF／充填済み |
| --- | ---: | ---: |
| 固定版・親の移動 | −0.27／−0.20 | −0.09／−0.13 |
| 変形版・未接続で親の移動 | −0.43／−0.12 | −0.29／+0.09 |
| 変形版・1,000行列が変化 | −0.37／−0.17 | −0.17／−0.32 |

差は追加後から追加前を引いた値で、単位は ms／実描画です。全条件で1試行につき71回を描画し、
代表フレーム2・36・72の画像は追加前後で一致しました。正順と逆順で再現する速度低下はありませんでした。
試行ごとの記録は `build/square_draw` の `before_a_*`、`after_a_*`、`after_b_*`、`before_b_*` にあります。

補助基準の Simple 版は、キャッシュ OFF／充填済みで固定版が 2.48／3.19 ms、変形版が 6.02／6.75 ms でした。
各実装の既定 `Line` と代表フレームの画像が一致しました。計測記録は `build/square_draw` の `simple_a_*` にあります。

同じ条件で、既定形状を `Fill` にしたときの再生時間も記録しました。

| `Fill` の条件 | キャッシュ OFF（ms／実描画） | 充填済み（ms／実描画） |
| --- | ---: | ---: |
| 固定版・親の移動 | 2.44 | 3.20 |
| 変形版・未接続で親の移動 | 7.22 | 7.25 |
| 変形版・1,000行列が変化 | 10.58 | 9.93 |

全3条件でフレーム2の1,000個すべての面を検出し、再生中の代表フレームが静止参照と一致しました。
計測記録は `build/square_draw` の `fill_a_*` にあります。

### コントローラーの Template 表示

Gear、Cube、Octahedron、Sphere、Cylinder、Capsule、Square、Triangle、Diamond、Circle、ArrowPlanar、SquareArrowPlanar、DiamondArrowPlanar、CircleArrowPlanar、SquareArrowAxial、DiamondArrowAxial、CircleArrowAxial、ArrowSpatial、SquareArrowSpatial、DiamondArrowSpatial、CircleArrowSpatial、Line、CrossLine、CrossLine3Axis、ColorCube、ColorCornerCube、ColorCrossLine3Axis、ColorSphere、ArcRadial、ArcAxial、CrossArcRadial、CrossArcAxial の通常版と変形版で使えます。
本体と付属形状を Maya の Template 色で表示し、その部分をビューポートのクリック選択から外せます。
通常表示の部分からは、同じ親 transform を選択できます。

| 属性 | 動作 |
| --- | --- |
| `bodyTmp` | 本体を Template 表示にします。Line は形状ごとの基準で区間を分け、Fill は本体全体を切り替えます。幅ゼロで線になる Fill にも全体切り替えを適用します。 |
| `rateTmp` | Line で Template 区間が占める割合です。範囲は `0〜1`、既定値は `0.7` です。 |
| `invertTmp` | Line の通常区間と Template 区間を入れ替えます。`rateTmp` が `0` で反転すると本体全体が Template、`1` で反転すると本体全体が通常表示になります。 |
| `partTmp`、`finTmp`、`guideTmp`、`offsetTmp` | それぞれ Part、Fin、GuideLine、OffsetLine だけを Template 表示にします。 |

テンプレート系は形状系と描画系の間にあり、静的な属性として編集できます。長名と短縮名は同じで、Template 表示のスイッチは既定で OFF です。
`rateTmp` と `invertTmp` は Fill の間も値を保持し、Line に切り替えたときに反映されます。バウンディングボックスとフォーカス範囲には Template 部分も含まれます。

Square、Cube、ColorCube、ColorCornerCube の Line は各辺の両端を Template 区間にします。ColorCube の通常区間には本来の軸色が残ります。
ColorCornerCube の角の色面は、本体の Template 表示を切り替えても軸色とクリック選択を保ちます。
Line と Arc は、Part を付けていないときは本体の中央を Template 区間にし、片側の端に Part を付けた場合は反対側から区間を取ります。
CrossLine、CrossLine3Axis、ColorCrossLine3Axis は各腕の交差点側を Template 区間にします。
Triangle、Diamond、Octahedron、DiamondArrowSpatial は各辺の中央を Template 区間にします。
Circle、Sphere、ColorSphere は各円を四分円に分け、その両端を Template 区間にします。
Gear は外周を歯先から次の歯先までに分けて中央を Template 区間にし、内周には Circle と同じ四分円の規則を適用します。
Cylinder は両端の円周に同じ四分円の規則を適用し、側面の4本の線は中央を Template 区間にします。
Capsule は接合円に同じ四分円の規則を適用し、長手の輪郭は各弧と直線の中央を Template 区間にします。
Arc の `AtApex` は円弧の両端を Template 区間にします。Arc の付属形状には `partTmp` と `offsetTmp` を使います。
CrossArcRadial と CrossArcAxial は2本の円弧に同じ区間の規則を適用します。
ArrowPlanar は先端から左右の肩までの2経路と、くぼみを経由して両肩を結ぶ1経路のそれぞれで、弧長の中央を Template 区間にします。
ArrowSpatial は直交する2平面それぞれに、同じ3経路の規則を適用します。
SquareArrowSpatial は箱の稜線と先端へ伸びる辺、それぞれの中央を Template 区間にします。
SquareArrowPlanar と DiamondArrowPlanar は、完成した外周の各辺の中央を Template 区間にします。
CircleArrowPlanar と CircleArrowSpatial の接線は各辺の中央を Template 区間にし、円と円弧は Circle と同じ四分円の位相を使います。
SquareArrowAxial と DiamondArrowAxial は底面と側面を構成する8本の辺それぞれの中央を Template 区間にします。
CircleArrowAxial の4本の母線はそれぞれ中央を Template 区間にし、底円には Circle と同じ四分円の規則を適用します。

#### Template が既定で OFF のときの再生速度

Maya 2026／OpenGL で各型1,000個を表示しました。6形状について、通常版の Line／Fill、変形版の入力未接続と
入力接続の Line／Fill を比較し、全36条件で代表フレームの画像が一致しました。各条件は Cached Playback の OFF と
充填済みで71実描画を5回ずつ計測しました。

接続時の一部の条件では、初回の中央値に `+0.57〜+0.69 ms／実描画` の差がありました。新しい DLL を先に起動して
追試すると、同じ条件の差は `−0.71〜−0.17 ms／実描画` となり、速度低下は再現しませんでした。

### コントローラー用 Gear

Gear は Gallery と同じ8歯と円形の穴を持つシェイプです。既定の本体はローカル XZ 平面にあり、X と Z の範囲はそれぞれ `−0.5〜+0.5 cm`、穴の半径は `0.1375 cm` です。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Gear` | Geometry |
| `bdCtrlShp_DeformableGear` | SubScene |

`drawStyle` が Line のときは32辺の外周と64辺の内周を描きます。Fill では外周と内周の間を両面から見えるように塗ります。`wide` を有効にすると、内周と外周それぞれに幅 `wideWidth` の帯を描きます。幅0ではどちらの描画スタイルでも元の輪郭を表示します。

`axis1` と `axis2` で平面の向きを指定し、他の平面シェイプと同じ軸・寸法・面倍率の属性で調整できます。付属形状は Fin と OffsetLine を使えます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Gear(name="gear_ctrl")
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Gear の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、形状調整と Template は既定値、変形入力は未接続で比較しました。比較対象は同じ形状と描画方式を使い、追加属性は `drawStyle` のみの最小構成です。起動順を入れ替え、各起動で暖機3回の後に71実描画の再生を5回計測しました。2・36・72フレーム目の代表画像は対応する条件間で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.351 ～ −0.133 | −0.086 ～ +0.278 |
| 通常版 Fill | +0.069 ～ +0.536 | +0.041 ～ +0.548 |
| 変形版 Line | −0.051 ～ +0.122 | −0.175 ～ +0.049 |
| 変形版 Fill | −0.376 ～ −0.148 | −0.085 ～ +0.422 |

値は、実装版の起動ごとの中央値から最小構成の中央値を引いた範囲で、単位は ms／実描画です。記録は `build/template_square/cross_line` の `gear_playback_0*` にあります。

Fill に絞った再計測では、各起動で試行数を9回に増やし、代表画像も一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Fill | −0.145 ～ +0.024 | −0.106 ～ +0.105 |
| 変形版 Fill | −0.083 ～ +0.400 | −0.196 ～ +0.563 |

通常版 Fill で最初に見られた約0.54 msの遅れは再現しませんでした。変形版 Fill は両キャッシュ条件で比較によって差の符号が変わりました。充填済みでの同一 DLL の2起動間の差は実装版0.293 ms、最小構成0.466 msでした。再計測の記録は同じフォルダの `gear_fill_0*` にあります。

### コントローラー用 Triangle

Triangle は、既定でローカル XZ 平面に置く Gallery と同じ三角形です。
先端は `(0.5, 0, 0) cm`、底辺の両端は `(-0.37, 0, ±0.5) cm` です。`axis1` と `axis2` で平面の向きを指定します。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Triangle` | Geometry |
| `bdCtrlShp_DeformableTriangle` | SubScene |

`drawStyle` が Line のときは3辺、Fill のときは両面から見える面を描きます。
`wide` を有効にすると、輪郭を中心に幅 `wideWidth` の帯を描きます。幅0では両方の描画スタイルで元の輪郭を表示します。

形状調整、Part、Fin、Guide、Template の属性は Square と共通です。`partType` の `AtEnd` は先端、`AtEnds` は3頂点に Part を配置します。
`guideLine` は原点から3頂点へ伸びます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Triangle(name="triangle_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Triangle の既定形状の再生速度

Maya 2026／OpenGL で正面から通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
比較用の最小構成の追加属性は `drawStyle` のみで、両構成は同じ3辺または両面の三角形を描きます。
起動順を入れ替え、各条件を71実描画、5試行ずつ計測しました。2・36・72フレーム目の代表画像は両比較の全条件で一致しました。

表は実装版と最小構成の中央値の差を2回分の範囲で示します。単位は ms／実描画で、正値は実装版の所要時間が長いことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.039 ～ −0.019 | −0.049 ～ −0.014 |
| 通常版 Fill | +0.048 ～ +0.180 | +0.002 ～ +0.008 |
| 変形版 Line | +0.070 ～ +0.104 | +0.126 ～ +0.129 |
| 変形版 Fill | +0.091 ～ +0.148 | −0.024 ～ +0.117 |

充填済みの変形版 Line では、いずれの比較も実装版の中央値が約 `0.13 ms／実描画` 長くなりました。
計測記録は `build/template_square/cross_line` の `triangle_playback_01_*` と `triangle_playback_02_*` にあります。

#### Triangle 変形版 Line の再起動比較

現行ソースから実装版と最小構成を揃え、Maya 2026／OpenGL で変形入力が未接続の1,000個を最初から表示しました。
前回と同じ正面の視点で親 transform を動かし、Line 単独で、起動順を入れ替えた4起動を1組として3組を比較しました。
各起動で3回暖機し、71実描画の再生を9回計測しました。2・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.019 ～ +0.463 | +0.147 ～ +0.520 |
| 実装版 − 最小構成（6比較）の中央値 | +0.176 | +0.270 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.222 | +0.308 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.154 ～ 0.176 | 0.014 ～ 0.164 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.044 ～ 0.306 | 0.039 ～ 0.387 |

単位は ms／実描画です。実装版は Cache OFF で6比較中5回、充填済みでは全6比較で遅くなりました。
充填済みでは比較順を入れ替えた差の平均も3組とも正でした。同一 DLL の起動差にも中央値差を上回る組がありました。
記録は `build/template_square/cross_line` の `triangle_line_restart_0*` にあります。

計数用 DLL では、両構成とも実描画あたり1,000個の SubScene 更新判定と描画項目の更新、行列設定がありました。
描画属性の読み取り、形状の再生成、境界ボックス取得、バッファの取得と再関連付け、シェーダーの設定はいずれも0回でした。
実装版の変形入力用 `postEvaluation()` は Cache OFF で0回、充填済みで実描画あたり1,000回でした。記録は同じフォルダの `triangle_line_counters_*_before` にあります。

同じ診断 DLL 内で、描画設定の確認とローカル変形処理を個別に省き、両方を省く条件も比較しました。
条件順を逆にした2起動で各条件を8組ずつ試行し、代表画像は各条件で一致しました。

| 省いた処理 | Cache OFF の短縮幅 | Cached Playback 充填済みの短縮幅 |
| --- | ---: | ---: |
| なし（両方とも通常処理の対照） | +0.024／+0.054 | −0.100／−0.070 |
| 描画設定の確認 | −0.082／+0.116 | +0.020／+0.024 |
| ローカル変形の適用 | +0.086／−0.021 | −0.152／+0.046 |
| 描画設定の確認とローカル変形の適用 | +0.025／−0.016 | −0.032／+0.070 |

値は通常処理から診断条件を引いた組ごとの差の中央値で、単位は ms／実描画です。
これらの処理を省いても、再起動比較の差を説明できる短縮は得られませんでした。記録は同じフォルダの `triangle_line_bypass_*_before` にあります。

変形入力用の `postEvaluation()` オーバーライドを外して基底クラスの実装を継承する診断 DLL でも比較しました。
実装版と同じ属性、キャッシュ設定、描画経路で、変形入力が未接続の Line だけを測りました。
各組で起動順を入れ替え、4起動を1組として2組を比較しました。代表画像は全8起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − オーバーライド省略版（4比較）の範囲 | −0.065 ～ +0.193 | −0.267 ～ +0.295 |
| 実装版 − オーバーライド省略版（4比較）の中央値 | +0.103 | +0.139 |
| 比較順を逆にした差の平均（組1／組2） | +0.060／+0.107 | −0.045／+0.198 |
| 同一 DLL の起動差（絶対値、4比較）の最大値 | 0.375 | 0.395 |

単位は ms／実描画です。充填済みでは起動組によって差の符号が変わり、Cache OFF でも同程度の中央値差が出ました。
この比較はプラグインのオーバーライドを省いた効果を確認する試験です。Maya から基底実装への呼び出し回数や準備時間は個別に計測していません。
安定した短縮につながる処理は特定できなかったため、現行実装を採用しました。記録は同じフォルダの `triangle_line_post_evaluation_*` にあります。

### コントローラー用 Diamond

Diamond は、既定でローカル XZ 平面に置くひし形です。X と Z の正負 `0.5 cm` に頂点を持ちます。
`axis1` と `axis2` で平面の向きを指定します。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Diamond` | Geometry |
| `bdCtrlShp_DeformableDiamond` | SubScene |

`drawStyle` が Line のときは4辺、Fill のときは両面から見える面を描きます。
`wide` を有効にすると、輪郭を中心に幅 `wideWidth` の帯を描きます。幅0では Line と Fill の両方で元の輪郭を表示します。

形状調整、Part、Fin、Guide、Template の属性は Square と共通です。
`partType` の `AtEnd` は第1軸の正側の頂点、`AtEnds` は4頂点に Part を配置します。
変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Diamond(name="diamond_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Diamond の既定形状の再生速度

Maya 2026／OpenGL で正面から通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
比較用の最小構成の追加属性は `drawStyle` のみで、両構成は同じ4辺または両面のひし形を描きます。
起動順を入れ替えて各条件を5試行ずつ計測しました。1試行あたり71回の描画を確認し、2・36・72フレーム目の代表画像は全条件で一致しました。

表は実装版と最小構成の中央値の差を2回分の範囲で示します。単位は ms／実描画で、負値は実装版の所要時間が短いことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.422 ～ −0.068 | −0.554 ～ −0.167 |
| 通常版 Fill | −0.109 ～ +0.079 | −0.015 ～ +0.650 |
| 変形版 Line | −0.048 ～ −0.039 | −0.037 ～ +0.054 |
| 変形版 Fill | −0.233 ～ −0.104 | −0.290 ～ +0.169 |

充填済みの通常版 Fill は、実装版を先に起動した比較で `+0.650 ms／実描画`、起動順を逆にした比較で `−0.015 ms／実描画` でした。
計測記録は `build/template_square/cross_line` の `diamond_playback_01_*` と `diamond_playback_02_*` にあります。

### コントローラー用 Circle

Circle は、既定でローカル XZ 平面に置く半径 `0.5 cm` の円です。円周は Gallery と同じ64分割で、
`axis1` と `axis2` で平面の向きを指定します。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Circle` | Geometry |
| `bdCtrlShp_DeformableCircle` | SubScene |

`drawStyle` が Line のときは円周、Fill のときは円板を描きます。`wide` を有効にすると、円周を中心に幅 `wideWidth` の環を描きます。
幅0では一重の円周に戻ります。内半径が0になる幅では穴が閉じ、Fill は円板になります。
`guideLine` は通常時は外周、Wide の環では内周まで伸びます。

形状調整、Part、Fin、Template の属性は Square と共通です。`partType` の `AtEnd` は第1軸の正側、`AtEnds` は平面内の4方向に Part を配置します。
変形版は Matrix、Scale、Quat、Rotate の4種類を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Circle(
    name="circle_ctrl",
)
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Circle の既定形状の再生速度

Maya 2026／OpenGL で、通常版・変形版を各1,000個表示して親 transform を再生しました。
最小構成の追加属性は `drawStyle` だけで、両構成が同じ64辺の円周または円板を描きます。
変形入力を未接続とし、各条件を71実描画、5試行ずつ測定しました。
起動順を入れ替えた比較と変形版 Fill の単独比較で、代表フレーム2・36・72の画像は全条件で一致しました。

表は実装版と最小構成の中央値の差です。単位は ms／実描画で、負値は実装版が短いことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | +0.002 ～ +0.153 | −0.168 ～ +0.014 |
| 通常版 Fill | −0.231 ～ −0.053 | +0.028 ～ +0.144 |
| 変形版 Line | −0.289 ～ +0.081 | +0.200 ～ +0.455 |
| 変形版 Fill | +0.103 ～ +0.489 | +0.412 ～ +0.433 |
| 変形版 Fill 単独 | +0.010 | −0.037 |

変形版 Fill の充填済み再生は、4条件を続けて測ったときに `+0.412〜+0.433 ms／実描画` でした。
Fill だけを測った比較では最小構成の中央値も変わり、差は `−0.037 ms／実描画` でした。
計測記録は `build/template_square/cross_line` の `circle_playback_01_*`、`circle_playback_02_*`、`circle_playback_fill_01_*` にあります。

#### Circle 変形版 Line の再起動比較

現行ソースで実装版と最小構成を揃え、Maya 2026／OpenGL で、変形入力が未接続の1,000個を表示して親 transform の再生を計測しました。
Line 単独で、実装版と最小構成の起動順を入れ替えた4起動を1組として3組を比較しました。
各起動は暖機3回の後に71実描画の再生を9回計測しました。2・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.077 ～ +0.527 | −0.272 ～ +0.388 |
| 実装版 − 最小構成（6比較）の中央値 | +0.204 | −0.038 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.315 | +0.093 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.178 ～ 0.324 | 0.011 ～ 0.354 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.076 ～ 0.286 | 0.216 ～ 0.479 |

単位は ms／実描画です。充填済みでは6比較のうち3比較で実装版が速く、以前の一貫した遅れは再現しませんでした。
Cache OFF では6比較のうち5比較で実装版が遅く、中央値の差は同一 DLL の起動差の範囲に入りました。
計測記録は `build/template_square/cross_line` の `circle_line_restart_0*` にあります。

同じ診断 DLL 内で、SubScene の描画設定確認とローカル変形確認を個別に省き、両方を省く条件も比較しました。
条件順を逆にした2起動で各条件を8組ずつ計測し、両側で通常処理を行う対照も設けました。代表画像はすべて一致しました。

| 条件 | 両側とも通常処理の対照 | 描画設定確認を省略 | 変形確認を省略 | 両方を省略 |
| --- | ---: | ---: | ---: | ---: |
| Cache OFF | +0.090／+0.012 | +0.083／−0.097 | −0.064／−0.027 | +0.139／−0.113 |
| Cached Playback 充填済み | −0.169／+0.009 | −0.152／+0.132 | −0.011／+0.036 | +0.003／+0.118 |

値は通常処理から診断条件を引いた組ごとの差の中央値で、単位は ms／実描画です。
Cache OFF でどちらの確認を省いても安定した短縮は得られず、再起動比較に残った差の原因は特定できませんでした。
描画処理は現行実装を採用しました。計測記録は同じフォルダの `circle_line_bypass_*_before` にあります。

### コントローラー用 Arc

`bdCtrlShp_ArcRadial` と `bdCtrlShp_ArcAxial` は Geometry、`bdCtrlShp_DeformableArcRadial` と
`bdCtrlShp_DeformableArcAxial` は SubScene で描画します。既定は半径 0.5 cm の半円です。
第1軸・第3軸が円弧の平面で、第2軸が法線です。`arcAngle` は静的な角度属性で、既定の `180°` から
`0〜360°` に設定できます。第1軸の正側を中央に両端が開閉し、`0°` では円弧と Part を省略します。

`wide` を有効にすると、Radial は円の平面内、Axial は円軸方向に `wideWidth` の帯を作ります。
`drawStyle = Fill` は帯と Part の面を描きます。幅のない円弧本体は `Line` と `Fill` の両方で線として表示します。
円弧端の Part は Radial では円の平面内、Axial では円筒側面に沿います。`AtEnd` は代表端、`AtEnds` は両端を使い、
`AtApex` は円弧中央から外向きに配置して `partOffset` を適用します。両端の Part には同じサイズと倍率を使います。
[Gallery の Arc と Wide の仕様](../../native/maya/docs/controller-shape.md#arcとwide)

`offset1P`・`offset1N`・`offset3P`・`offset3N` と `scale1P3`・`scale1N3`・`scale3P1`・`scale3N1` は
Square と同じ軸の意味を持ちます。`offset2` は帯幅を保ちながら円弧の平面位置を移動します。
円弧・帯・Part は形状属性を編集した時点で更新し、変形版は `deformType` で選んだ入力を組み立て済みの形状に適用します。
描画設定と完全透明時の動作は Square と共通です。

#### Arc の既定値の再生速度

Maya 2026 で同型の1,000ノードを共通の親で動かし、追加属性を持たない半円と実装版の既定値を比較しました。
各試行は71実描画です。代表フレームの画像は4型とも一致しました。値は中央値の Cache OFF／充填済み Cached Playback で、単位は ms／実描画です。

| ノード | 最小版 | 実装版 |
| --- | ---: | ---: |
| ArcRadial | 2.801／3.849 | 2.627／3.574 |
| DeformableArcRadial | 6.934／7.576 | 6.555／7.123 |
| ArcAxial | 2.796／3.378 | 2.693／3.424 |
| DeformableArcAxial | 6.823／7.337 | 6.495／7.146 |

通常版 ArcAxial は、Cache OFF と充填済みを計測する順序を入れ替えて追試し、合わせた各10試行の中央値を表に記載しました。

### コントローラー用 CrossArcRadial

CrossArcRadial は、既定でローカル XZ・XY 平面に置く半径 `0.5 cm` の半円2本です。
2本は第1軸の正側を頂点として共有し、`arcAngle` を `0〜360°` の範囲で変更できます。既定は `180°` です。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_CrossArcRadial` | Geometry |
| `bdCtrlShp_DeformableCrossArcRadial` | SubScene |

`wide` を有効にすると、それぞれの円弧の平面内に帯を描きます。Line は帯の外周線、Fill は面と外周線を描きます。
幅がないときは両スタイルで円弧を線として表示します。`arcAngle` が `0°` のときは円弧本体を表示しません。

属性は ArcRadial と共通です。`partType` の `AtEnd` は代表弧の片端、`AtEnds` は2本の円弧の端、`AtApex` は共有する頂点に Part を配置します。
変形版では Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_CrossArcRadial(name="cross_arc_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### CrossArcRadial の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
比較用の最小構成の追加属性は `drawStyle` のみで、両構成は同じ2本の円弧を描きます。
起動順を入れ替え、各条件を71実描画、5試行ずつ計測しました。20・36・72フレーム目の代表画像は採用した両比較の全条件で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.254 ～ −0.074 | −0.480 ～ −0.090 |
| 通常版 Fill | −0.323 ～ +0.046 | −0.045 ～ +0.058 |
| 変形版 Line | −0.474 ～ +0.354 | −0.188 ～ +0.431 |
| 変形版 Fill | −0.498 ～ +0.508 | −0.313 ～ +0.383 |

数値は実装版と最小構成の中央値の差で、単位は ms／実描画です。変形版の差の方向は計測間で入れ替わりました。
最小構成の通常版 Line は初回の参照画像に1個欠け、再試行で1,000個すべての表示を確認しました。
計測記録は `build/template_square/cross_line` の `cross_radial_playback_01_*` と `cross_radial_playback_02_*` にあります。

### コントローラー用 CrossArcAxial

CrossArcAxial の既定は、CrossArcRadial と同じくローカル XZ・XY 平面の半径 `0.5 cm` の半円2本です。
`arcAngle` は `0〜360°` で、既定は `180°` です。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_CrossArcAxial` | Geometry |
| `bdCtrlShp_DeformableCrossArcAxial` | SubScene |

`wide` を有効にすると、それぞれの円弧の平面の法線方向に帯を広げます。
帯が交差する先端は、幅と角度が接合できる範囲で面を接合します。`360°` では第1軸の両側が接合の対象です。
Line は帯の外周線、Fill は面と外周線を描きます。幅がないときは両スタイルで円弧を線として表示し、角度が `0°` のときは円弧本体を表示しません。

属性は ArcAxial と共通です。`partType` の `AtEnd` は代表弧の片端、`AtEnds` は2本の円弧の端、`AtApex` は共有する頂点に Part を配置します。
変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_CrossArcAxial(name="cross_arc_axial_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### CrossArcAxial の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
同じ既定形状を描く `drawStyle` のみの最小構成と、起動順を入れ替えて比較しました。
各条件は71実描画、5試行で、20・36・72フレーム目の代表画像は完走した比較の全条件で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | +0.052 ～ +0.102 | −0.183 ～ +0.703 |
| 通常版 Fill | +0.197 ～ +0.322 | −0.123 ～ +0.129 |
| 変形版 Line | +0.018 ～ +0.223 | −0.034 ～ +0.191 |
| 変形版 Fill | −0.018 ～ +0.024 | +0.066 ～ +0.154 |

数値は実装版と最小構成の中央値の差で、単位は ms／実描画です。通常版 Line のキャッシュ充填済みでは起動順を入れ替えると差の向きが変わりました。
最初の計測は実装版の通常版 Line のシーン準備中に描画更新で停止し、計測用の Maya を終了しました。表の比較は再試行で完走しました。
計測記録は `build/template_square/cross_line` の `cross_axial_playback_01_after`、`cross_axial_playback_03_*`、`cross_axial_playback_04_*`、`cross_axial_fill_01_*` にあります。

通常版 Fill の Cache OFF は、起動順を入れ替えて条件ごとに9試行で再計測し、実装版と最小構成の差は2回とも約 −0.03 ms／実描画でした。同じ DLL とノードを繰り返し計測したときの中央値の幅は約 0.18 ms でした。
71実描画の診断では、描画項目の更新要否を各ノードで確認し、形状・描画属性の読み取り、描画項目の更新、バッファの再生成は各0回でした。更新判定の状態参照をまとめた試作では短縮を確認できなかったため、既存の更新判定を採用しました。
再計測記録は同じディレクトリの `cross_axial_follow_vp201_*`、`cross_axial_follow_vp202_*`、`cross_axial_follow_aa03_after`、`cross_axial_follow_native02_before`、`cross_axial_follow_packed0*` にあります。

#### CrossArcAxial 通常版 Line の再起動比較

現行ソースから実装版と `drawStyle` のみの最小構成を揃え、Maya 2026／OpenGL で最初から表示した1,000個を斜めの視点から見て、親 transform を再生しました。
起動順を入れ替えた4起動を1組として3組を比較しました。各起動で3回暖機して71実描画の再生を9回計測し、20・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.110 ～ +0.354 | −0.224 ～ +0.088 |
| 実装版 − 最小構成（6比較）の中央値 | +0.018 | +0.035 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.018 | −0.045 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.022 ～ 0.186 | 0.028 ～ 0.235 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.065 ～ 0.275 | 0.006 ～ 0.146 |

単位は ms／実描画です。Cache OFF の6比較は実装版が速い場合と遅い場合が3回ずつでした。
両キャッシュ条件で中央値差は同一 DLL の起動差の範囲に収まり、現行実装を採用しました。
今回は定常再生を対象にし、一括再表示を挟まず全12起動を完走しました。記録は `build/template_square/cross_line` の `cross_arc_axial_fixed_line_restart_0*` にあります。

### コントローラー用 ArrowPlanar

ArrowPlanar は、Gallery の `ArrowPlanar` と同じ、後ろにくぼみのある平面の矢印です。既定はローカル XZ 平面で、先端は `X=+0.5 cm`、後端は `X=−0.75 cm`、左右の肩は `Z=±0.5 cm` にあります。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_ArrowPlanar` | Geometry |
| `bdCtrlShp_DeformableArrowPlanar` | SubScene |

`axis1` は矢印の主軸、`axis2` は平面の法線方向です。`offset1N` でくぼみと肩の中心、`offset1P` で先端を調整します。後部の深さは第3軸の半幅の半分で、肩から先端までの長さはその半幅の1.5倍以上です。これらの寸法は面ごとの倍率を適用する前の値です。

形状調整、Wide、Part、Fin、Guide、Template の属性は Square と共通です。`drawStyle` が Line のときは輪郭、Fill のときは両面から見える面を描きます。
`partType` の `AtEnd` は先端、`AtEnds` は先端と左右の肩に Part を配置します。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_ArrowPlanar(name="arrow_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### ArrowPlanar の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
最小構成の追加属性は `drawStyle` のみです。起動順を入れ替えて各条件を71実描画、5試行ずつ計測し、2・36・72フレーム目の代表画像は全条件で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.160 ～ +0.469 | +0.011 ～ +0.197 |
| 通常版 Fill | −0.056 ～ +0.193 | −0.018 ～ +0.299 |
| 変形版 Line | −0.019 ～ +0.159 | +0.120 ～ +0.435 |
| 変形版 Fill | +0.095 ～ +0.745 | +0.266 ～ +0.273 |
| 変形版 Fill 単独 | +0.273 ～ +0.300 | +0.097 ～ +0.426 |

数値は実装版と最小構成の中央値の差で、単位は ms／実描画です。通常版の Cache OFF では起動順を入れ替えると差の向きが変わりました。変形版 Fill の単独比較では、2回とも Cache OFF で約 `0.3 ms／実描画` の差が出ました。
同じ DLL・同じ変形版 Fill を4シーンで各9試行した対照では、Cache OFF の中央値に約 `0.35 ms／実描画` の幅がありました。起動順を入れ替えた追加の単独比較4組では、実装版と最小構成の差は `+0.00〜+0.24 ms／実描画` でした。
差は主に SubScene の更新区間で観測されました。暖機後の71実描画では、形状・描画・変形属性の再読込、変形行列の乗算、バッファやシェーダーの更新は各0回でした。描画設定と変形状態の確認を個別または同時に省いた比較でも安定した短縮が得られず、既存の更新経路を採用しました。
計測記録は `build/template_square/cross_line` の `arrow_planar_playback_0*`、`arrow_planar_fill_0*`、`arrow_planar_fill_aa01_after`、`arrow_planar_follow_*` にあります。

#### ArrowPlanar 変形版 Line の再起動比較

現行ソースから実装版と最小構成を揃え、Maya 2026／OpenGL で変形入力が未接続の1,000個を最初から正面に表示し、親 transform を再生しました。
Line 単独で、起動順を入れ替えた4起動を1組として3組を比較しました。各起動で3回暖機して71実描画の再生を9回計測し、2・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −1.021 ～ +0.229 | −0.086 ～ +0.213 |
| 実装版 − 最小構成（6比較）の中央値 | −0.037 | +0.102 |
| 比較順を逆にした差の平均（3組）の中央値 | −0.140 | +0.077 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.241 ～ 0.345 | 0.110 ～ 0.188 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.030 ～ 1.009 | 0.034 ～ 0.229 |

単位は ms／実描画です。充填済みでは6比較中5回で実装版が遅く、比較順を入れ替えた差の平均も3組とも正でした。
先行計測の +0.435 ms の差は再現せず、今回の中央値差は同一 DLL の起動差の範囲に収まりました。
記録は `build/template_square/cross_line` の `arrow_planar_deformable_line_restart_0*` にあります。

計数用 DLL では、両構成とも実描画あたり1,000個の SubScene 更新判定と描画項目の更新、行列設定がありました。
描画属性の読み取り、形状の再生成、境界ボックス取得、バッファの取得と再関連付け、シェーダーの設定はいずれも0回でした。
実装版の変形入力用 `postEvaluation()` は Cache OFF で0回、充填済みで実描画あたり1,000回でした。記録は同じフォルダの `arrow_planar_line_counters_*_before` にあります。

同じ診断 DLL 内で、描画設定の確認とローカル変形処理を個別に省き、両方を省く条件も比較しました。
条件順を逆にした2起動で各条件を8組ずつ試行し、代表画像は各条件で一致しました。

| 省いた処理 | Cache OFF の短縮幅 | Cached Playback 充填済みの短縮幅 |
| --- | ---: | ---: |
| なし（両方とも通常処理の対照） | −0.083／+0.108 | −0.302／−0.022 |
| 描画設定の確認 | −0.126／+0.017 | +0.031／−0.190 |
| ローカル変形の適用 | −0.044／−0.041 | +0.006／+0.030 |
| 描画設定の確認とローカル変形の適用 | +0.097／+0.127 | +0.046／+0.026 |

値は通常処理から診断条件を引いた組ごとの差の中央値で、単位は ms／実描画です。
充填済みでいずれの処理を省いても、再起動比較の差を説明できる短縮は確認できませんでした。現行実装を採用しました。
記録は同じフォルダの `arrow_planar_line_bypass_*_before` にあります。

### コントローラー用 SquareArrowPlanar

SquareArrowPlanar は、Gallery の `SquareArrowPlanar` と同じ、四角形の母体と三角形の先端を持つ平面の矢印です。既定はローカル XZ 平面にあり、母体の X 範囲は `−1.0〜0 cm`、先端は `X=+0.5 cm`、横幅は `1.0 cm` です。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_SquareArrowPlanar` | Geometry |
| `bdCtrlShp_DeformableSquareArrowPlanar` | SubScene |

`axis1` は矢印の主軸、`axis2` は平面の法線方向です。第1軸の `−offset1N` が母体の中心で、`offset1P` が先端の指定位置です。指定位置が母体の内側または前縁にあるときは四角形になります。Line は完成した外周を、Fill は両面から見える面を描きます。

形状調整、Wide、Part、Fin、Guide、Template の属性は Square と共通です。`partType` の `AtEnd` は前方、`AtEnds` は前後と左右の計4か所に Part を配置します。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_SquareArrowPlanar(name="square_arrow_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### SquareArrowPlanar の既定形状の再生速度

Maya 2026／OpenGL で、通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
最小構成の追加属性は `drawStyle` のみです。起動順を入れ替え、各条件を3回暖機してから71実描画、5試行ずつ計測しました。2・36・72フレーム目の代表画像は全条件で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | +0.160 ～ +0.252 | −0.260 ～ +0.248 |
| 通常版 Fill | −0.168 ～ −0.100 | −0.107 ～ +0.341 |
| 変形版 Line | −0.184 ～ −0.154 | +0.055 ～ +0.204 |
| 変形版 Fill | −0.227 ～ −0.026 | −0.219 ～ −0.208 |
| 通常版 Line 単独 | −0.064 | −0.044 |

数値は実装版と最小構成の中央値の差で、単位は ms／実描画です。通常版 Line の Cache OFF は4条件を続けて計測すると実装版の中央値が長く、単独比較では差の向きが変わりました。
同じ DLL と通常版 Line を使った3シーン・各9試行の対照でも、Cache OFF の中央値には `0.53 ms／実描画` の幅がありました。
計測記録は `build/template_square/cross_line` の `square_arrow_planar_playback_0*`、`square_arrow_planar_line_01_*`、`square_arrow_planar_line_aa01_after` にあります。

### コントローラー用 DiamondArrowPlanar

DiamondArrowPlanar は、Gallery の `DiamondArrowPlanar` と同じ、菱形の片側を伸ばした平面の矢印です。既定のローカル XZ 平面では、後端が `X=−1.0 cm`、先端が `X=+0.5 cm`、左右の肩が `X=−0.5 cm、Z=±0.5 cm` にあります。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_DiamondArrowPlanar` | Geometry |
| `bdCtrlShp_DeformableDiamondArrowPlanar` | SubScene |

`axis1` は矢印の主軸、`axis2` は平面の法線方向です。第1軸の `−offset1N` が左右の肩の位置で、`offset1P` が先端の指定位置です。肩からの指定距離が第3軸の半幅以下のときは対称な菱形になり、その半幅を超えると指定側の頂点だけが伸びます。Line は外周の4辺、Fill は両面から見える面を描きます。

形状調整、Wide、Part、Fin、Guide、Template の属性は Diamond と共通です。`partType` の `AtEnd` は先端、`AtEnds` は4頂点に Part を置き、Guide は肩の中心から各頂点へ伸びます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_DiamondArrowPlanar(name="diamond_arrow_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### DiamondArrowPlanar の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
最小構成の追加属性は `drawStyle` のみです。起動順を入れ替え、各条件を3回暖機してから71実描画、5試行ずつ計測しました。2・36・72フレーム目の代表画像は両構成で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | +0.056 ～ +0.297 | −0.073 ～ +0.156 |
| 通常版 Fill | +0.086 ～ +0.378 | −0.020 ～ +0.328 |
| 変形版 Line | +0.282 ～ +0.472 | +0.176 ～ +0.420 |
| 変形版 Fill | −0.116 ～ +0.108 | −0.025 ～ +0.022 |
| 通常版 Fill 単独 | +0.001 | −0.165 |
| 変形版 Line 単独 | +0.096 | +0.001 |

数値は実装版と最小構成の中央値の差で、単位は ms／実描画です。4条件を続けた比較で出た通常版 Fill と変形版 Line の差は、対象を単独で計測すると小さくなりました。
計測記録は `build/template_square/cross_line` の `diamond_arrow_planar_playback_0*`、`diamond_arrow_planar_fixedfill_01_*`、`diamond_arrow_planar_deformline_01_*` にあります。

### コントローラー用 CircleArrowPlanar

CircleArrowPlanar は、Gallery の `CircleArrowPlanar` と同じ、円の母体に接線で先端をつなぐ平面の矢印です。既定のローカル XZ 平面では、中心が `X=−0.5 cm`、半径が `0.5 cm`、先端が `X=+0.5 cm` です。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_CircleArrowPlanar` | Geometry |
| `bdCtrlShp_DeformableCircleArrowPlanar` | SubScene |

`axis1` は矢印の主軸、`axis2` は平面の法線方向です。第1軸の `−offset1N` が母体の中心で、`offset1P` が先端の指定位置です。指定位置までの距離が第3軸の半幅以下のときは円になり、半幅を超えると指定位置に向かう2本の接線で外周をつなぎます。Line は完成した外周、Fill は両面から見える面を描きます。

形状調整、Wide、Part、Fin、Guide、Template の属性は Circle と共通です。`partType` の `AtEnd` は前方、`AtEnds` は前後と左右の計4か所に Part を置きます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_CircleArrowPlanar(name="circle_arrow_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### CircleArrowPlanar の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
最小構成の追加属性は `drawStyle` のみです。実装版と最小構成の起動順を入れ替え、各条件を3回暖機してから71実描画、5試行ずつ計測しました。2・36・72フレーム目の代表画像は両構成で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.620 ～ +0.350 | −0.343 ～ +0.226 |
| 通常版 Fill | −0.048 ～ +0.217 | −0.229 ～ +0.071 |
| 変形版 Line | −0.298 ～ −0.225 | −0.033 ～ +0.174 |
| 変形版 Fill | −0.111 ～ +0.282 | −0.037 ～ +0.248 |

数値は実装版の中央値から最小構成の中央値を引いた値で、単位は ms／実描画です。正の差が出た条件は、起動順を入れ替えると負の差になりました。
計測記録は `build/template_square/cross_line` の `circle_arrow_planar_playback_01_*` と `circle_arrow_planar_playback_02_*` にあります。

### コントローラー用 SquareArrowAxial

SquareArrowAxial は Gallery と同じ、四角形の底面を持つ錐です。既定の底面はローカル `X=−0.5 cm` で、Y と Z の範囲はそれぞれ `−0.5〜+0.5 cm` です。先端は `(0.5, 0, 0) cm` です。Line は底面の4辺と先端へ伸びる4辺、Fill は底面と4つの側面を描きます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_SquareArrowAxial` | Geometry |
| `bdCtrlShp_DeformableSquareArrowAxial` | SubScene |

既定の主軸は `axis1` です。底面を `−offset1N`、先端を `offset1P` に置きます。`axisSwap` を有効にすると `axis2` が主軸になり、対応する `offset2N` と `offset2P` で底面と先端の位置を調整します。横2軸の端座標は底面の中心と幅を決めます。主軸の両端は逆転や一致も指定できます。

Cube と同じ形状調整、Wide、Part、Fin、Guide、Template の属性を使えます。Wide は各面の縁に帯を作ります。GuideLine は底面の中心から先端と底面の4方向へ伸びます。`partType` の `AtEnd` と `AtEnds` は、どちらも先端1か所に Part を配置します。`AtEnd` の大きさは `partSize` で調整し、`AtEnds` では `partMainSize` がその倍率になります。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_SquareArrowAxial(name="square_arrow_axial_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### SquareArrowAxial の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、斜めから見た状態で親 transform を再生しました。変形入力は未接続です。
最小構成の追加属性は `drawStyle` のみです。起動順を入れ替え、各条件を3回暖機してから71実描画、5試行ずつ計測しました。12・36・72フレーム目の代表画像は両構成で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.610 ～ −0.048 | −0.068 ～ +0.038 |
| 通常版 Fill | −0.433 ～ −0.208 | −0.348 ～ +0.061 |
| 変形版 Line | −0.165 ～ +0.178 | +0.001 ～ +0.406 |
| 変形版 Fill | −0.295 ～ −0.253 | −0.162 ～ +0.805 |
| 変形版 Line 単独 | +0.123 ～ +0.311 | +0.091 ～ +0.449 |
| 変形版 Fill 単独 | −0.289 | +0.099 |

実装版の中央値から最小構成の中央値を引いた値で、単位は ms／実描画です。
変形版 Fill の充填済みで出た差は単独計測で縮まりました。変形版 Line の単独計測では、起動順を入れ替えた両方で正の差が残りました。
計測記録は `build/template_square/cross_line` の `square_arrow_axial_playback_0*`、`square_arrow_axial_deformline_0*`、`square_arrow_axial_deformfill_01_*` にあります。

変形版 Line では、属性とバウンディングボックス処理をそろえたうえで、SubScene の処理を一つずつ省いた比較も行いました。
実装版から変形適用を省いた版を引いた差は Cache OFF／充填済みで +0.032／−0.064 ms でした。
通常表示時の描画設定確認を省いた版との差は +0.356／+0.060 ms、逆順では +0.009／−0.089 ms でした。
描画設定確認を省いたときの短縮幅は起動順を替えると再現せず、最小構成との差を生む処理は特定できていません。
計測記録は同じフォルダの `square_arrow_axial_study_skip_deformation_02_*` と `square_arrow_axial_study_skip_draw_0[23]_*` にあります。

変形版 Line の単独条件で、同じ実装版 DLL を再起動した場合の振れも3組で測りました。下表は各起動の中央値を比較した結果です。

| 比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 同一 DLL 同士の絶対差 | 0.004 ～ 0.351 | 0.118 ～ 0.220 |
| 実装版と最小構成の再比較 | +0.190 ～ +0.260 | +0.066 ～ +0.351 |

再比較でも起動順を入れ替え、単位は ms／実描画です。Cache OFF の差は同一 DLL で観測した振れの幅に収まり、充填済みでは2組中1組がその幅を超えました。
計数用 DLL を使った別計測では、両キャッシュ条件とも最小構成・実装版の全試行で、`requiresUpdate`、`update`、描画項目更新、`setMatrix` が実描画あたり各1,000回でした。
境界ボックスの取得、DAG パスの取り直し、ジオメトリの更新、バッファの取得は、暖機後の再生区間でいずれも0回でした。
この比較では呼び出し回数に差がなく、正式版の描画経路は検証済みの実装を採用しています。記録は同じフォルダの `square_arrow_axial_line_same_dll_*`、`square_arrow_axial_line_restart_ab_*`、`square_arrow_axial_line_callbacks_*` にあります。

### コントローラー用 DiamondArrowAxial

DiamondArrowAxial は Gallery と同じ、菱形の底面を持つ錐です。既定の底面はローカル `X=−0.5 cm` で、頂点は `(−0.5, ±0.5, 0) cm` と `(−0.5, 0, ±0.5) cm` です。先端は `(0.5, 0, 0) cm` です。Line は底面の4辺と先端へ伸びる4辺、Fill は底面と4つの側面を描きます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_DiamondArrowAxial` | Geometry |
| `bdCtrlShp_DeformableDiamondArrowAxial` | SubScene |

主軸と端の指定は SquareArrowAxial と共通です。`axisSwap` で `axis1` と `axis2` のどちらを主軸にするか切り替えます。横2軸の端座標は菱形の対角線の両端を決めます。主軸の端を逆転すると先端が向く方向も反転し、両端を同じ位置にすると本体は底面の平面に収まります。

形状調整、付属形状、Template の属性は SquareArrowAxial と共通です。Wide は各面の縁に帯を作ります。GuideLine は底面の中心から、本体の先端と底面の4頂点へ伸びます。`partType` の `AtEnd` と `AtEnds` は、どちらも先端1か所に Part を配置します。`AtEnd` の大きさは `partSize` で調整し、`AtEnds` では `partMainSize` がその倍率になります。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_DiamondArrowAxial(name="diamond_arrow_axial_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### DiamondArrowAxial の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、斜めから見た状態で親 transform を再生しました。変形入力は未接続です。
最小構成の追加属性は `drawStyle` のみです。起動順を入れ替え、各条件を3回暖機してから71実描画、5試行ずつ計測しました。12・36・72フレーム目の代表画像は、完走した比較で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.165 ～ +0.378 | −0.027 ～ +0.104 |
| 通常版 Fill | −0.273 ～ +0.088 | −0.254 ～ +0.256 |
| 変形版 Line | −0.003 ～ +0.083 | −0.074 ～ +0.146 |
| 変形版 Fill | +0.040 ～ +0.060 | −0.156 ～ +0.133 |
| 通常版 Line 単独 | −0.038 ～ +0.128 | +0.113 ～ +0.398 |

数値は実装版の中央値から最小構成の中央値を引いた値で、単位は ms／実描画です。
4条件を続けた比較では、通常版の初回の画像照合で1個を検出できない試行が実装版と最小構成の両方にありました。表には1,000個を確認できた再試行の結果を載せています。
計測記録は `build/template_square/cross_line` の `diamond_arrow_axial_playback_0*` と `diamond_arrow_axial_probe_line_0*` にあります。

通常版 Line では、非表示の親にまとめた1,000個を一度に再表示した直後の描画で、実装版を読み込んだ計測用 Maya が2回停止しました。2回目は VP2 の描画項目の統合判定でアクセス違反を記録しています。どちらも再生開始前です。
描画統合を無効にした2組と、通常設定での再試行は完走しました。統合を無効にした比較では再生が遅くなり、配布版は既定の統合設定で描画します。

| 通常版 Line 単独の追加比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 同じ DLL を再起動した差の絶対値、2組 | 0.066 ～ 0.180 | 0.148 ～ 0.173 |
| 一括再表示、9試行の中央値（完走した1組） | −0.139 | +0.263 |
| 一括再表示、通常設定での再試行 | −0.052 | +0.556 |
| 初めから表示状態で作成、起動順を入れ替えた2組 | −0.273 ～ +0.147 | −0.058 ～ +0.093 |

初めから表示状態で作成した比較は実装版・最小構成の全4起動が完走しました。
暖機後のコールバックを別途集計したところ、両構成とも実描画あたり `requiresUpdateRenderItems` は1,000回、`requiresGeometryUpdate` は Cache OFF で0回、充填済みで2,000回でした。描画属性の読み取り、描画項目の更新、頂点バッファの作成は全試行で0回でした。一括再表示時の停止の原因は未特定です。
追加計測の記録は同じフォルダの `diamond_arrow_axial_fixed_line_same_dll_*`、`diamond_arrow_axial_fixed_line_9trials_*`、`diamond_arrow_axial_consolidation_*`、`diamond_arrow_axial_initially_visible_*`、`diamond_arrow_axial_line_callbacks_full_03_before`、`diamond_arrow_axial_line_callbacks_minimal_03_before` にあります。

#### DiamondArrowAxial の一括再表示の追試

同じ Maya 2026／OpenGL のパネルで、通常版 Line 1,000個の親を再表示しました。対象パネルの最初の描画完了通知で、1,000個すべてが画像にあることを照合しました。
新規シーンの試験は、実装版 Geometry・最小構成 Geometry・通常版を SubScene に切り替えた比較版とも、独立した2起動で各6回、計36回完走しました。

同一シーンを描画した後、約0.75秒間隔で非表示と再表示を繰り返した試験では、実装版 Geometry が3回目の再表示直後の描画中にアクセス違反で停止しました。親の `visibility` を戻す操作は返り、パネルの描画完了通知には到達していません。
最小構成 Geometry と比較用 SubScene は、それぞれ12回の再表示を完走しました。

初めから表示状態で作成した別の再生比較では、SubScene が Geometry より Cache OFF で3.60〜4.07 ms、充填済みで3.32〜3.88 ms／実描画遅くなりました。両構成で代表画像は一致しました。

| 追加条件 | 結果 |
| --- | --- |
| 実装版 Geometry、同一シーン、約2秒間隔 | 12回完走 |
| 描画処理を記録した Geometry、新規シーン | 初回再表示の描画完了前にアクセス違反 |
| 描画処理を記録した Geometry、同一シーン、約0.75秒間隔 | 11回完走、12回目の最初の画像で1個の輪郭が欠落 |
| Line の描画統合だけを無効にした Geometry、新規シーン | 初回再表示の最初の画像で1個の輪郭が欠落 |
| Line の描画統合だけを無効にした Geometry、同一シーン、約0.75秒間隔 | 12回完走 |
| 配布版の変形版、変形入力未接続、新規シーン | 6回完走 |
| 配布版の変形版、変形入力未接続、同一シーン、約0.75秒間隔 | 2起動で各12回完走 |

描画処理を記録した試験では、停止と輪郭欠落のいずれも、1,000個の描画項目に頂点とインデックスを設定した後に発生しました。表示時にシェーダーが未設定の項目、または頂点を書かずに転送完了とした項目は観測されませんでした。本体の描画統合を無効にした版でも欠落したため、正式版の Geometry にこの変更は適用していません。
記録は `build/template_square/cross_line` の `diamond_arrow_axial_visibility_cold_*`、`diamond_arrow_axial_visibility_retained_*`、`diamond_arrow_axial_normal_override_*` にあります。

### コントローラー用 CircleArrowAxial

CircleArrowAxial は Gallery と同じ円錐です。既定の底面はローカル `X=−0.5 cm` の半径 `0.5 cm` の円で、先端は `(0.5, 0, 0) cm` です。Line は底円と先端へ伸びる4本の母線を描きます。Fill は閉じた円錐の側面と底面を描きます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_CircleArrowAxial` | Geometry |
| `bdCtrlShp_DeformableCircleArrowAxial` | SubScene |

主軸と端の指定は SquareArrowAxial と共通です。`axisSwap` で `axis1` と `axis2` のどちらを主軸にするか切り替えます。横2軸の端座標で底面の中心と半径を調整します。2つの半径が異なる場合は楕円が底面になります。主軸の端を逆転させると先端の向きが反転し、両端を同じ位置にすると本体は底面の平面に収まります。

形状調整、付属形状、Template の属性はほかの Axial 形状と共通です。Wide は側面では母線と底円、底面では外周に沿って帯を作ります。GuideLine は底面の中心から先端と底円の4方向へ向かいます。Part の配置は先端1か所です。`partType` が `AtEnds` の場合は `partMainSize` が `partSize` の倍率になります。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_CircleArrowAxial(name="circle_arrow_axial_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### CircleArrowAxial の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個、初めから表示した状態で作成し、斜めから見た状態で親 transform を再生しました。変形入力は未接続です。
追加属性が `drawStyle` のみの最小構成と、実装版の起動順を入れ替えて比較しました。各条件を3回暖機し、71実描画を5試行ずつ計測しました。20・36・72フレーム目の代表画像は両構成で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.455 ～ −0.033 | +0.039 ～ +0.288 |
| 通常版 Fill | −0.139 ～ −0.085 | −0.114 ～ −0.077 |
| 変形版 Line | +0.092 ～ +0.367 | +0.091 ～ +0.388 |
| 変形版 Fill | +0.076 ～ +0.280 | +0.340 ～ +0.550 |
| 変形版 Fill 単独 | +0.122 ～ +0.187 | −0.261 ～ +0.570 |
| 変形版 Fill 単独、同一 DLL の再起動差（絶対値） | 0.040 ～ 0.131 | 0.020 ～ 0.591 |

単位は ms／実描画です。同一 DLL の行を除き、実装版の中央値から最小構成の中央値を引いた値です。
充填済みの変形版 Fill では単独計測の起動順を替えると差の向きが変わり、同一 DLL の再起動でも最大0.591 ms の差が出ました。Cache OFF の単独計測では2組とも正の差でした。
計測記録は `build/template_square/cross_line` の `circle_arrow_axial_playback_0*`、`circle_arrow_axial_deform_fill_0*` と `circle_arrow_axial_fill_same_dll_0*` にあります。

### コントローラー用 ArrowSpatial

ArrowSpatial は Gallery と同じ、くぼみのある2枚の矢印を直交させた形状です。既定ではローカル XY と XZ の両平面で、先端は `X=+0.5 cm`、くぼみと肩の中心は `X=−0.5 cm`、最後端は `X=−0.75 cm` です。Line は2枚の外周を描き、Fill は両方の面を表裏から描きます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_ArrowSpatial` | Geometry |
| `bdCtrlShp_DeformableArrowSpatial` | SubScene |

`axisSwap` は主軸を `axis1` と `axis2` の間で切り替えます。主軸の Minus 側の端座標がくぼみ、Plus 側が先端の指定位置です。横2軸の半幅の平均を `R` として、後端はくぼみから `R/2`、先端はくぼみから最低 `1.5R` 離れます。主軸の端を逆転すると向きも反転します。横2軸の端座標では、2枚の矢印の幅を個別に調整できます。

Wide は各平面の外周に帯を作ります。`partType` の `AtEnd` は先端、`AtEnds` は先端と4つの肩へ Part を配置します。GuideLine はくぼみから先端と4つの肩へ向かい、Fin は同じ平面にある本体外周に沿って付きます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_ArrowSpatial(name="arrow_spatial_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### ArrowSpatial の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個、初めから表示した状態で作成し、斜めから見た状態で親 transform を再生しました。変形入力は未接続です。
追加属性が `drawStyle` のみの最小構成と、実装版の起動順を入れ替えて比較しました。各条件を3回暖機し、71実描画を5試行ずつ計測しました。12・36・72フレーム目の代表画像は両構成で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.175 ～ +0.061 | −0.007 ～ +0.032 |
| 通常版 Fill | −0.091 ～ −0.032 | −0.313 ～ −0.062 |
| 変形版 Line | +0.049 ～ +0.157 | −0.054 ～ +0.141 |
| 変形版 Fill | −0.063 ～ +0.224 | +0.076 ～ +0.123 |

数値は実装版の中央値から最小構成の中央値を引いた値で、単位は ms／実描画です。変形版 Line の Cache OFF と変形版 Fill の充填済みでは2組とも正の差がありました。
記録は `build/template_square/cross_line` の `arrow_spatial_playback_0*` にあります。

### コントローラー用 SquareArrowSpatial

SquareArrowSpatial は Gallery と同じ、箱の前面に四角錐の先端をつなぐ立体です。既定の箱は `X=−1〜0 cm`、Y と Z はそれぞれ `−0.5〜+0.5 cm` です。先端は `(0.5, 0, 0) cm` です。Line は箱の稜線と先端へ伸びる4辺を描き、Fill は箱と先端をつないだ閉じた外側の面を描きます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_SquareArrowSpatial` | Geometry |
| `bdCtrlShp_DeformableSquareArrowSpatial` | SubScene |

`axisSwap` は主軸を `axis1` と `axis2` の間で切り替えます。主軸の Minus 側の端座標が箱の中心です。横2軸の半幅の平均が箱の主軸方向の半幅になります。箱の中心から Plus 側の指定位置までの距離がその半幅を超えると、箱の前面から指定位置へ先端をつなぎます。指定位置が箱の中か表面にあるときは箱の形になります。主軸の端を逆転すると先端の向きも反転します。

Wide は各面の縁に帯を作ります。`partType` の `AtEnd` は前方1か所、`AtEnds` は前後と横4方向の計6か所に Part を置きます。前方の Part は先端が突出する間だけ先端に追従します。GuideLine は箱の中心から各方向へ伸びます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_SquareArrowSpatial(name="square_arrow_spatial_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### SquareArrowSpatial の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個、初めから表示した状態で作成し、斜めから見た状態で親 transform を再生しました。変形入力は未接続です。
追加属性が `drawStyle` のみの最小構成と、実装版の起動順を入れ替えて比較しました。各条件を3回暖機し、71実描画を5試行ずつ計測しました。
通常版 Fill は停止時と再生時の画像に12フレーム目で1画素、20フレーム目で2画素の差が出ました。36・72フレーム目を代表画像とした再計測では両構成で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.314 ～ +0.099 | −0.103 ～ +0.049 |
| 通常版 Fill | −0.088 ～ +0.139 | −0.258 ～ −0.167 |
| 変形版 Line | +0.081 ～ +0.213 | +0.153 ～ +0.161 |
| 変形版 Fill | −0.469 ～ +0.392 | +0.246 ～ +0.437 |
| 変形版 Fill 単独 | +0.168 ～ +0.538 | +0.214 ～ +0.376 |
| 変形版 Fill 単独、同一 DLL の再起動差（絶対値） | 0.369 | 0.014 |

単位は ms／実描画です。同一 DLL の行を除き、実装版の中央値から最小構成の中央値を引いた値です。同一 DLL の比較は1組です。
変形版 Fill の単独計測では、充填済みの差は起動順を替えても残りました。暖機後の別計測で数えた SubScene の更新判定、描画項目の更新、行列の設定は、両構成とも実描画あたり各1,000回でした。描画プラグの読み取り、形状の更新、バッファ取得、バウンディングボックス取得はいずれも0回でした。
計測記録は `build/template_square/cross_line` の `square_arrow_spatial_playback_0*`、`square_arrow_spatial_deform_fill_0*`、`square_arrow_spatial_fill_same_dll_01_*`、`square_arrow_spatial_fill_callbacks_*_02_before` にあります。

#### SquareArrowSpatial 変形版 Fill の再計測

同じ1,000個の未接続条件で、実装版と最小構成を4起動ずつの3組で比較しました。各組は同じ DLL の2起動を中央に挟み、前後の比較で起動順が逆になるよう配置しました。各起動は71実描画の9試行で、36・72フレーム目の代表画像は12起動すべてで一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.201 ～ +0.481 | −0.173 ～ +0.577 |
| 実装版 − 最小構成（6比較）の中央値 | −0.009 | +0.001 |
| 同一 DLL の再起動差（絶対値、3比較） | 0.017 ～ 0.618 | 0.052 ～ 0.169 |

単位は ms／実描画です。充填済みでも比較によって差の符号が変わり、6比較の中央値はほぼ同じでした。記録は同じフォルダの `square_arrow_spatial_repeat_*` にあります。

描画設定の更新確認とローカル変形の適用は、同じ診断 DLL・同じシーンで一つずつ、または両方を省く比較も行いました。各条件は再生の順序を入れ替えて1起動あたり8組、条件の順序を逆にした2起動で計測しました。代表画像は各条件で一致しました。

| 省いた処理 | Cache OFF の短縮幅 | Cached Playback 充填済みの短縮幅 |
| --- | ---: | ---: |
| なし（両方とも通常処理の対照） | −0.135／+0.083 | +0.151／+0.010 |
| 描画設定の更新確認 | −0.015／−0.112 | −0.063／−0.031 |
| ローカル変形の適用 | +0.118／+0.101 | −0.026／+0.113 |
| 描画設定の更新確認とローカル変形の適用 | +0.047／+0.135 | +0.070／−0.234 |

各値は通常処理から省略時を引いた組ごとの差の中央値で、単位は ms／実描画です。Cache OFF でローカル変形の適用を省くと約0.1 ms短縮しました。同じ実装で計った対照にも同程度の差があり、充填済みで両処理を省いた場合は起動によって差の符号が変わりました。先行計測の差を説明できる短縮は再現しませんでした。記録は同じフォルダの `square_arrow_spatial_bypass_*` にあります。

#### SquareArrowSpatial 変形版 Line の再起動比較

現行ソースから実装版と最小構成を揃え、Maya 2026／OpenGL で変形入力が未接続の1,000個を最初から表示しました。
前回と同じ斜めの視点で親 transform を動かし、Line 単独で、起動順を入れ替えた4起動を1組として3組を比較しました。
各起動で3回暖機し、71実描画の再生を9回計測しました。36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.755 ～ +0.272 | −0.027 ～ +0.303 |
| 実装版 − 最小構成（6比較）の中央値 | +0.097 | +0.133 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.056 | +0.100 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.012 ～ 0.341 | 0.009 ～ 0.273 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.027 ～ 1.215 | 0.156 ～ 0.175 |

単位は ms／実描画です。充填済みでは6比較中5回で実装版が遅く、比較順を入れ替えた差の平均も3組とも正でした。
同一 DLL の起動差にも、実装版と最小構成の中央値差を上回る組がありました。記録は `build/template_square/cross_line` の `square_arrow_spatial_line_restart_0*` にあります。

計数用 DLL では、両構成とも実描画あたり1,000個の SubScene 更新判定と描画項目の更新、行列設定がありました。
描画属性の読み取り、形状の再生成、境界ボックス取得、バッファの取得と再関連付け、シェーダーの設定はいずれも0回でした。
実装版の変形入力用 `postEvaluation()` は Cache OFF で0回、充填済みで実描画あたり1,000回でした。この比較は呼び出し回数を計数したものです。
記録は同じフォルダの `square_arrow_spatial_line_counters_*_before` にあります。

同じ診断 DLL 内で、暖機後の描画設定確認とローカル変形処理を一つずつ、または両方を省きました。条件順を逆にした2起動で各条件を8組ずつ測り、代表画像は各条件で一致しました。

| 省いた処理 | Cache OFF の短縮幅 | Cached Playback 充填済みの短縮幅 |
| --- | ---: | ---: |
| なし（両方とも通常処理の対照） | +0.101／+0.026 | +0.079／+0.018 |
| 描画設定の更新確認 | −0.040／−0.124 | −0.123／+0.073 |
| ローカル変形の適用 | +0.124／−0.141 | −0.070／−0.044 |
| 描画設定の更新確認とローカル変形の適用 | +0.044／−0.234 | +0.037／−0.112 |

値は通常処理から診断条件を引いた組ごとの差の中央値で、単位は ms／実描画です。
充填済みで再起動比較の差を説明できる短縮は再現せず、差の原因は特定できませんでした。描画処理は現行実装を採用しました。
記録は同じフォルダの `square_arrow_spatial_line_bypass_*_before` にあります。

### コントローラー用 DiamondArrowSpatial

DiamondArrowSpatial は Gallery と同じ、菱形の断面から前後の頂点へつながる立体です。既定の断面はローカル `X=−0.5 cm` で、横4頂点は `(−0.5, ±0.5, 0) cm` と `(−0.5, 0, ±0.5) cm` です。後端は `X=−1 cm`、先端は `X=+0.5 cm` です。Line は12本の辺を描き、Fill は外側の8つの三角面を描きます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_DiamondArrowSpatial` | Geometry |
| `bdCtrlShp_DeformableDiamondArrowSpatial` | SubScene |

`axisSwap` は主軸を `axis1` と `axis2` の間で切り替えます。主軸の Minus 側の端座標が断面の位置です。横2軸の半幅の平均が、断面から後端までの長さと先端までの最小の長さになります。断面から Plus 側の指定位置までの距離がこの最小値を超えると、先端が指定位置まで伸びます。端座標を逆転させると先端の向きも反転します。

形状調整と付属形状は Octahedron と共通の属性を使います。Wide は各面の縁に帯を作ります。`partType` の `AtEnd` は先端、`AtEnds` は先端・後端・横4方向の計6頂点に Part を置きます。GuideLine は断面の中心から各頂点へ伸びます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_DiamondArrowSpatial(name="diamond_arrow_spatial_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### DiamondArrowSpatial の再生速度

Maya 2026／OpenGL で各型を1,000個表示し、形状調整と Template は既定値、変形入力は未接続で計測しました。比較対象は同じ既定形状と描画方式を持ち、追加属性は `drawStyle` のみの最小構成です。実装版と最小構成の起動順を入れ替え、各起動で暖機3回の後に71実描画の再生を5回計測しました。36・72フレーム目の代表画像は対応する条件間で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.288 ～ +0.041 | +0.022 ～ +0.051 |
| 通常版 Fill | −0.052 ～ +0.089 | −0.061 ～ −0.005 |
| 変形版 Line | −0.458 ～ −0.273 | −0.222 ～ −0.167 |
| 変形版 Fill | −0.160 ～ −0.127 | −0.252 ～ −0.159 |

単位は ms／実描画です。各範囲は起動順を入れ替えた2比較の実装版の中央値から、最小構成の中央値を引いた値です。記録は `build/template_square/cross_line` の `diamond_arrow_spatial_playback_0*` にあります。

### コントローラー用 CircleArrowSpatial

CircleArrowSpatial は Gallery と同じ、球に接する円錐を先端まで伸ばした立体です。既定の球の中心はローカル `X=−0.5 cm`、半径は `0.5 cm` です。後端は `X=−1 cm`、先端は `X=+0.5 cm` です。Line は主軸を含む二つの輪郭と球の中央の円を描きます。Fill は球と円錐がつながった外面を描きます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_CircleArrowSpatial` | Geometry |
| `bdCtrlShp_DeformableCircleArrowSpatial` | SubScene |

`axisSwap` は主軸を `axis1` と `axis2` の間で切り替えます。主軸の Minus 側の端座標が球の中心です。横2軸の半幅の平均が球の主軸方向の半径になります。Plus 側の指定位置が球の外にあれば円錐が伸び、球の中か表面にあれば球の形を保ちます。端座標を逆転させると先端の向きも反転します。

形状調整と付属形状には他の立体シェイプと共通の属性を使います。Wide は Line の輪郭に沿って帯を作ります。`partType` の `AtEnd` は先端、`AtEnds` は先端・後端・横4方向の計6か所に Part を置きます。GuideLine は球の中心から同じ6方向へ伸びます。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。
Wide の境界ボックスには、Gallery と同じく帯の内側に隠れる本体の極も含まれます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_CircleArrowSpatial(name="circle_arrow_spatial_ctrl")
shape.offset1P.set(1.0)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### CircleArrowSpatial の再生速度

Maya 2026／OpenGL で各型を1,000個表示し、形状調整と Template は既定値、変形入力は未接続で計測しました。比較対象は同じ既定形状と描画方式を持ち、追加属性は `drawStyle` のみの最小構成です。実装版と最小構成の起動順を入れ替え、各起動で暖機3回の後に71実描画の再生を5回計測しました。対応する条件間で36・72フレーム目の代表画像は一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.187 ～ +0.333 | +0.010 ～ +0.087 |
| 通常版 Fill | +0.054 ～ +0.187 | +0.060 ～ +0.364 |
| 変形版 Line | +0.172 ～ +0.236 | +0.302 ～ +0.466 |
| 変形版 Fill | +0.089 ～ +0.266 | +0.315 ～ +0.334 |

単位は ms／実描画です。各範囲は起動順を入れ替えた2比較で、実装版の中央値から最小構成の中央値を引いた値です。充填済みの変形版については、同一 DLL の再起動差の絶対値は最大0.164 msでした。記録は `build/template_square/cross_line` の `circle_arrow_spatial_playback_0*` にあります。

変形版の2条件に絞った再計測も、起動順を入れ替えて行いました。各起動で71実描画の再生を9回計測し、代表画像は一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 変形版 Line | +0.039 ～ +0.139 | +0.109 ～ +0.224 |
| 変形版 Fill | +0.348 ～ +1.000 | −0.089 ～ +0.108 |

充填済みの差は初回より小さくなりました。Fill の Cache OFF では再計測でも差が残り、実装版の2起動の中央値自体も0.558 ms変動しました。記録は同じフォルダの `circle_arrow_spatial_deform_0*` にあります。

変形版 Line と Fill では、同じ診断 DLL・同じシーンで描画設定の確認とローカル変形の適用を個別または同時に省き、各条件を8組ずつ、条件順を逆にした2起動で計測しました。代表画像は一致しました。

| 条件 | 両側とも通常処理の対照 | 描画設定の確認 | ローカル変形の適用 | 両方 |
| --- | ---: | ---: | ---: | ---: |
| Line、充填済み | +0.033／−0.072 | +0.043／+0.034 | −0.043／−0.031 | +0.033／+0.113 |
| Fill、Cache OFF | +0.112／−0.019 | +0.164／+0.017 | +0.223／+0.058 | +0.076／+0.023 |

各値は通常処理から省略時を引いた組ごとの差の中央値で、単位は ms／実描画です。どちらの条件でも両処理を省いた短縮は、最小構成との比較で見られた差より小さく、原因の特定には至っていません。記録は同じフォルダの `circle_arrow_spatial_bypass_*_verified_before` と `circle_arrow_spatial_bypass_*_fill_before` にあります。

#### CircleArrowSpatial 変形版 Fill の再起動比較

変形版 Fill 1,000個、変形入力未接続のシーンに絞りました。実装版・最小構成を1組4起動で3組比較し、各組の中央に同じ DLL の2起動を並べました。その前後で実装版と最小構成の起動順が逆になります。1起動につき、暖機3回の後に71実描画の再生を9回計測しました。36・72フレーム目の代表画像は12起動すべてで一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.459 ～ +0.315 | −0.163 ～ +0.475 |
| 実装版 − 最小構成（6比較）の中央値 | +0.058 | +0.124 |
| 起動順を逆にした差の平均（3組）の中央値 | −0.072 | +0.126 |
| 同一 DLL の再起動差（絶対値、3比較） | 0.203 ～ 0.538 | 0.290 ～ 0.351 |

単位は ms／実描画です。Cache OFF では3組とも、起動順を逆にすると差の符号が変わりました。先行計測の +0.348 ～ +1.000 ms の遅れは、この条件では再現しませんでした。記録は `build/template_square/cross_line` の `circle_arrow_spatial_restart_0*` にあります。

同じシーンで、最小構成と実装版のコールバックに計数を追加した DLL を別途比較しました。Cache OFF では、SubScene の更新判定、描画項目の更新、行列の設定が両構成で実描画あたり各1,000回でした。境界ボックス取得、DAG パスの再取得、形状の更新、バッファ取得、描画属性の読み取り、変形入力用の `setDependentsDirty` と `postEvaluation` はいずれも0回でした。記録は同じフォルダの `circle_arrow_spatial_followup_counts_*_resumed_before` にあります。

SubScene の状態比較でワールド行列を先に照合する案も、同じ診断 DLL 内で計測しました。各条件を8組ずつ、条件順を逆にした2起動で測り、代表画像は一致しました。

| 条件 | 両側とも従来順の対照 | 行列を先に照合 |
| --- | ---: | ---: |
| Cache OFF | +0.112／−0.101 | −0.023／−0.105 |
| Cached Playback 充填済み | −0.010／−0.049 | +0.018／+0.042 |

値は従来順から比較対象を引いた組ごとの差の中央値で、単位は ms／実描画です。Cache OFF の短縮は確認できず、既存の比較順を採用しました。記録は同じフォルダの `circle_arrow_spatial_compare_order_*_before` にあります。

### コントローラー用 Line

Line はローカル X 軸上の `−0.5 cm` と `+0.5 cm` を結ぶ1本の直線です。
位置・向き・大きさは親 transform で調整できます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Line` | Geometry |
| `bdCtrlShp_DeformableLine` | SubScene |

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Line(name="line_ctrl")
mod.do_it_dag()
```

#### Line の形状調整と付属形状

`axis1` で線の向き、`axis2` で付属形状の基準方向を指定します。
`offset1P` は正側、`offset1N` は負側の端点をそれぞれ `+offset1P`、`−offset1N` に置きます。
どちらも符号付きの距離で、既定値は 0.5 cm です。
本体と付属形状を組み立てた後に、`size`、Axis 系の移動と回転、軸指定、Geo 系の移動と回転、`rootSize` を順に適用します。

| 設定 | 動作 |
| --- | --- |
| `fin` | 本体の端点を基準に第2軸方向へ1枚伸ばします。高さは `finOffsetH`、幅倍率は `finScaleW` で調整します。 |
| `part` | Cube と共通の11種類を配置します。`AtEnd` は第1軸の正側、`AtEnds` は両端を使います。 |
| `wide` | 第1軸と第3軸の平面で帯に広げます。`wideWidth` は既定で 0.05 cm です。幅が0のときは線になります。 |
| `guideLine` | Wide の帯に長手方向と幅方向のガイド線を追加します。 |
| `offsetLine` | ローカル原点と静的変換後の端点の中点を結びます。 |

付属形状は既定で OFF です。形状設定は Channel Box や NodeOperator から静的に編集できます。

#### Line の描画設定

| 属性 | 既定値 | 動作 |
| --- | --- | --- |
| `drawOnTop` | `False` | 遮蔽物より手前に描きます。クリック選択は Maya の奥行き判定に従います。 |
| `transparency` | `0.0` | 透明度を `0.0` から `1.0` で調整します。`1.0` で描画とクリック選択が無効になります。 |
| `drawStyle` | `Line` | `Line` と `Fill` を切り替えます。 |
| `drawWidth` | `1.0` | `Line` の線幅をピクセル単位で指定します。最小値は `1.0` です。 |

`Fill` は Shaded（5キー）と Wireframe（4キー）の両方で、Wide の帯、Part、Fin の面を表裏から描画します。
幅のない本体と補助線は幅1 px の線で表示します。`drawStyle` は静的属性です。
`drawOnTop`、`transparency`、`drawWidth` は接続と属性を明示したキー設定に対応します。

#### 変形対応 Line

`bdCtrlShp_DeformableLine` は [変形対応 Cube](#変形対応-cube) と同じ4種類の入力を持ちます。
Channel Box の先頭にある静的な `deformType` で `Matrix`（既定）、`Scale`、`Quat`、`Rotate` を選びます。
選んだ入力を親 transform より先にローカル形状へ適用し、変形後の本体と付属形状を境界に反映します。
接続中は Cached Playback の各フレームでも変形を反映します。

#### Line の専用変形入力の初期試作

Matrix、Scale、Quat、Rotate を切り替える `deformType` を試作しました。Maya 2026.3.3／OpenGL で
変形版1,000本を同じ動きで再生し、71実描画を5回ずつ計測しました。Channel Box は閉じています。
表の値は Cached Playback が OFF／充填済みの中央値です。単位は ms／実描画です。

| 動かす値 | `transform.matrix` 直結 | `composeMatrix.outputMatrix` を接続 | 専用入力へ直結 |
| --- | ---: | ---: | ---: |
| `transform.scale` | 10.98／10.11 | 10.91／10.31 | 12.21／11.45 |
| `transform.rotate` | 11.49／10.00 | 12.37／10.14 | 14.96／13.29 |
| 同じ変換ノードから出力した Quaternion |  | 12.46／10.53 | 13.45／11.43 |

同じ行の代表フレームの画像は一致しました。初期試作では、専用入力の直結は行列入力より
再生に時間がかかりました。計測結果は
`build/line_deform_modes/deform_modes_a_*` にあります。

#### Line の再生速度の基準

Maya 2026.3.3／OpenGL で、独自属性を追加する前の Line 2型を各1,000本計測しました。
Channel Box を閉じた Shaded パネルで共通の親を X 方向に 0 から 3 cm まで移動させ、72フレームの再生を暖機後に5回ずつ行いました。
次の値は71実描画で割った中央値です。逆順ではノード型の起動順と Cached Playback の設定順を反転しました。

| ノード | 正順 OFF／充填済み（ms／実描画） | 逆順 OFF／充填済み（ms／実描画） |
| --- | ---: | ---: |
| `bdCtrlShp_Line` | 2.429／3.053 | 2.553／3.134 |
| `bdCtrlShp_DeformableLine` | 6.128／6.696 | 6.172／7.137 |

代表フレーム2・36・72で1,000本すべてが描画され、正順・逆順の再生画像は一致しました。
計測結果は `build/line_nodes` の `step1_a_*` と `step1_b_*` にあります。
比較用 Simple 版を同じ描画処理で登録した後も、本番2型と対応する Simple 版で代表画像が一致しました。
同じ型の追加前後を正順・逆順で比較し、再現する速度低下は確認されませんでした。
登録後の各試行は同ディレクトリの `step2_a_*` と `step2_b_*` に記録しています。

#### Line の行列属性追加後の再生

同条件で変形版と Simple 版を比較しました。接続時は共通の親の移動に加え、1,000本それぞれの
`deformMatrix` へ異なる X スケールを入力しました。

| 再生条件 | 正順 OFF／充填済み（ms／実描画） | 逆順 OFF／充填済み（ms／実描画） |
| --- | ---: | ---: |
| 変形 Simple 版 | 6.252／7.171 | 6.074／6.815 |
| 変形版・未接続 | 6.269／6.905 | 6.239／6.918 |
| 変形版・1,000行列が変化 | 10.464／9.633 | 10.678／10.331 |

未接続の変形版は、行列属性追加前の同じ型に対して正順と逆順で時間差の符号が変わりました。
通常版も含め、属性追加の前後で再現する速度低下は確認されませんでした。
代表フレームは既定値の両型で Simple 版および追加前と一致し、接続時も各フレームの静止参照と一致しました。
各試行は `build/line_nodes` の `step3_a_*` と `step3_b_*` に記録しています。

#### Line の形状設定追加後の再生

| 再生条件 | 正順 OFF／充填済み（ms／実描画） | 逆順 OFF／充填済み（ms／実描画） |
| --- | ---: | ---: |
| 通常 Simple 版 | 2.447／3.089 | 2.576／3.158 |
| 通常版・既定値 | 2.380／3.060 | 2.541／3.178 |
| 変形 Simple 版 | 6.175／6.861 | 6.451／6.817 |
| 変形版・未接続 | 6.210／6.845 | 6.222／6.920 |
| 変形版・既定形状で1,000行列が変化 | 10.725／10.144 | 10.566／9.608 |

既定値・行列接続時とも、形状設定追加前と代表画像が一致し、再現する速度低下は確認されませんでした。
計測結果は `build/line_nodes` の `step4_a_*` と `step4_b_*` にあります。

#### Line の描画設定追加前後の再生

通常版の既定値を同じ配布先から読み込み、描画設定の追加前後を同条件で再計測しました。
2組目はプラグインの起動順とキャッシュ設定順を反転しました。

| 再計測 | キャッシュ OFF（ms／実描画） | 充填済み（ms／実描画） |
| --- | ---: | ---: |
| 1組目・追加前 → 追加後 | 2.472 → 2.768（+0.296） | 3.045 → 3.257（+0.212） |
| 2組目・追加前 → 追加後 | 2.399 → 2.539（+0.139） | 3.706 → 3.169（−0.537） |

両組で代表画像が一致し、通常版のキャッシュ OFF では中央値が約6〜12％増えました。
変形版の既定値・`deformMatrix` 未接続では、キャッシュ OFF と充填済みの双方で再現する低下は確認されませんでした。
通常版の速度差を確認した段階で、比較用2型を保持しています。
各試行は `build/line_nodes` の `step5_a_*`、`step5_b_*` と `step5_pair*` にあります。

#### 通常版 Line の描画処理と再生速度の追試

別の計装ビルドで、既定値の通常版1,000本を71実描画ずつ再生しました。キャッシュ OFF の再生中は、
計装した14項目がすべて0回でした。充填済みでは `requiresGeometryUpdate()` が142,000回呼ばれ、
属性読み取り、描画項目の更新、形状とバッファの再生成は0回でした。計装ビルドの時間は速度比較に使っていません。
処理回数は `build/line_nodes/diag_stage5_fixed/results.json` に記録しています。

計装を外した追加前後の DLL で、キャッシュ OFF を先に測る順序を固定し、追加前 → 追加後 → 追加後 → 追加前で起動しました。
隣接する2組の差は次のとおりです。両組で代表画像が一致しました。

| 追加前 → 追加後 | キャッシュ OFF（ms／実描画） | 充填済み（ms／実描画） |
| --- | ---: | ---: |
| 1組目 | 2.804 → 2.483（−0.321） | 3.229 → 3.087（−0.142） |
| 2組目 | 2.375 → 2.345（−0.029） | 3.072 → 3.025（−0.048） |

この2組では前回の速度低下は再現しませんでした。同じ追加前の DLL でもキャッシュ OFF の中央値に 0.429 ms／実描画の起動間差がありました。
充填済みを先に測る後半の初回起動では、追加後の DLL で、再生計測を始める前に通常版1,000本を初めて一括表示した直後の
`refresh` 中に Maya が終了コード3で異常終了しました。再生の試行は行われていません。
原因は未特定です。追試をここで中断し、通常配布先に描画属性追加後の DLL を復元しました。
記録は `build/line_nodes/draw_repeat_*` にあります。

#### 通常版 Line の初回一括表示の追試

Maya 2026.3.3／OpenGL で、通常版1,000本を共通親ごと初めて一括表示する操作だけを確認しました。
描画属性の追加前後を各8起動、4起動ごとに順序を交代して比較しました。
前回と同じパネル準備手順を使い、処理段階を記録してから、表示後の VP2 カラーバッファを保存しました。

| DLL | 初回画像の一致 | 保存画像の欠落 | Maya の異常終了 |
| --- | ---: | ---: | ---: |
| 描画属性追加前 | 8／8 | 0／8 | 0／8 |
| 描画属性追加後 | 7／8 | 1／8 | 0／8 |

追加後の最終試行で、同じ DLL の成功画像と比べて `transform686` の線に当たる連続9画素がすべて背景に戻りました。
他の画素は一致しています。試行は画像照合で終了し、Maya の異常終了は再現しませんでした。
今回の記録は保存画像1枚です。実画面での見え方、次の描画での持続、描画属性の追加との因果関係は未確認です。
通常配布先には追加後の DLL を復元し、比較用2型を保持しています。
起動ごとの記録は `build/line_nodes/reveal_ab_match/observations.jsonl`、
差分は `build/line_nodes/reveal_ab_1_reveal4_first_4_candidate/pixel_difference.json` にあります。

#### 通常版 Line の実画面と Maya バッファの照合

ディスプレイ点灯後、描画属性追加後の DLL を Maya 2026.3.3／OpenGL の通常配布先から読み込み、通常版1,000本の初回一括表示を確認しました。
対象パネルの描画完了通知中の Maya バッファ、再描画から戻った後の Maya バッファ、同じ描画番号を保持した間の Windows のパネル画像を保存しました。
Windows の画像は非表示と全表示の参照画像で切り出し位置を校正し、DWM を待った2回の取得で RGB が安定したことを確認しました。

校正起動では、以前欠落した試験上の `transform686` を意図して隠すと、3種類の画像すべてで当該 Line の9画素だけが背景に戻りました。
再表示後はすべての RGB が基準に戻りました。

| 条件 | Maya 起動 | 照合した自然描画 | 画像差分あり | Maya の異常終了 |
| --- | ---: | ---: | ---: | ---: |
| 校正起動の通常表示部分 | 1 | 4 | 0 | 0 |
| 初回から4描画を観測 | 16 | 64 | 0 | 0 |
| 2回目から4回目の描画を観測 | 8 | 24 | 0 | 0 |

2回目から観測した試行では、1回目の再描画後の画面採取を省き、1回目から2回目までの観測区間の中央値を約404 msから約193 msへ縮めました。
全92描画で3種類の画像が基準と一致し、自然な欠落は再現しませんでした。
以前の一件で実画面にも欠落があったか、何フレーム続いたかは未確定です。
集計は `build/line_nodes/sameframe_second_presented/audit_all.json`、正例は `build/line_nodes/sameframe_desktop_01/results.json` にあります。

#### 比較用 Line の登録削除後の最終確認

開発時の速度比較用2型の登録を削除し、配布版には `bdCtrlShp_Line` と `bdCtrlShp_DeformableLine` を登録しています。
Maya 2026.3.3／OpenGL で、各1,000本、Channel Box を閉じた同じ条件で再計測しました。
各欄は、71実描画で割った所要時間の5試行の中央値です。

| 再生条件 | 正順 OFF／充填済み（ms／実描画） | 逆順 OFF／充填済み（ms／実描画） |
| --- | ---: | ---: |
| 通常版・既定値 | 2.341／3.168 | 2.591／3.139 |
| 変形版・既定値／未接続 | 6.164／6.964 | 6.122／6.894 |
| 変形版・既定形状で1,000行列が変化 | 10.541／9.853 | 10.729／9.640 |

削除前後で全条件の代表画像が一致しました。変形版の未接続では、前後の DLL を交互に配置する16起動の追試でも、
キャッシュ OFF・充填済みともに比較によって差の向きが変わり、再現する速度低下は確認されませんでした。
計測は `build/line_nodes` の `final_a_*`、`final_b_*`、`final_deform_pair_*`、`final_deform_repeat_*` に記録しています。
両型の線・塗り・透過・クリック選択は `final_gate_*` で確認し、`verify.cmd -IncludeNative` も通過しました。

### コントローラー用 CrossLine

CrossLine は第1軸と第3軸に沿う十字です。既定ではローカル XZ 平面で
X と Z のそれぞれ `−0.5 cm` から `+0.5 cm` までを結びます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_CrossLine` | Geometry |
| `bdCtrlShp_DeformableCrossLine` | SubScene |

`axis1` と `axis2` が軸の向きを決めます。`offset1P`、`offset1N`、`offset3P`、`offset3N` は4つの端の位置、
`offset2` は第2軸方向の平面位置を調整します。本体は各軸の両端の中点で交差し、`offsetLine` もその交差点へつながります。
`geoScale` と `axisScale` でシェイプ全体の倍率を設定できます。
`wide` を ON にすると本体は交差部が一体の十字の帯になります。
幅がある場合は `drawStyle = Fill` で帯を塗り、幅がない本体は線で表示します。

`partType = AtEnd` は第1軸の正側、`AtEnds` は4つの端に Part を付けます。
Fin は第1軸に沿って伸びます。GuideLine は Wide のときに表示します。
描画、テンプレート表示と変形入力は、上記の CrossLine の形状に合わせて [Line](#コントローラー用-line) と同じ属性で設定できます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_CrossLine(
    name="cross_line_ctrl",
)
mod.do_it_dag()
```

#### CrossLine の既定形状の再生速度

Maya 2026.3.3／OpenGL で、通常版・変形版を各1,000個表示し、親 transform を再生しました。
変形入力は未接続で、Line／Fill と Cached Playback の OFF／充填済みを各71実描画、5回ずつ計測しました。
属性なし版と実装版の起動順を入れ替えた2回の比較で、すべての代表フレームが一致しました。
通常版 Fill の充填済みでは `+0.44` と `+0.17 ms／実描画` の差が出ました。
この条件だけを取り出し、キャッシュの計測順を揃えると、差は OFF で `−0.06 ms`、充填済みで `+0.07 ms` でした。
実画面では、通常版・変形版とも、半透明の Wide Fill の交差部に面の重複がなく、交差部から選択できることを確認しました。
計測と描画の記録は `build/template_square/cross_line` の `cross_line_r1_*`、`cross_line_r2_*`、
`cross_line_fill_match_*`、`cross_line_visual_r2` にあります。

#### CrossLine 変形版 Fill の再起動比較

先行計測では実装版が充填済みから、最小構成が Cache OFF から計測していたため、今回は両構成で Cache OFF、充填済みの順に揃えました。
現行ソースから作成した追加属性なしの最小構成を使い、Maya 2026／OpenGL で変形入力が未接続の1,000個を正面から表示して、親 transform を再生しました。
既定の `wide` が OFF のときは、実装版は Fill の線用描画項目、最小構成は Line の描画項目を使って、どちらも同じ十字の線を表示します。

起動順を入れ替えた4起動を1組として3組を比較しました。各起動で3回暖機した後、71実描画の再生を9回計測しました。
2・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.228 ～ +0.032 | −0.109 ～ +0.264 |
| 実装版 − 最小構成（6比較）の中央値 | −0.091 | +0.011 |
| 比較順を逆にした差の平均（3組）の中央値 | −0.126 | −0.030 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.007 ～ 0.115 | 0.037 ～ 0.152 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.072 ～ 0.259 | 0.006 ～ 0.226 |

単位は ms／実描画です。Cache OFF では6比較中5回で実装版が速く、先行計測の一貫した遅れは再現しませんでした。
充填済みでも差の符号は比較によって変わり、中央値差は同一 DLL の最大起動差より小さい値でした。現行実装を採用しました。
記録は `build/template_square/cross_line` の `cross_line_deformable_fill_restart_0*` にあります。

### コントローラー用 CrossLine3Axis

CrossLine3Axis は、第1軸、第2軸、第3軸を通る十字です。既定ではローカル X・Y・Z の各軸で
`−0.5 cm` から `+0.5 cm` までを結びます。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_CrossLine3Axis` | Geometry |
| `bdCtrlShp_DeformableCrossLine3Axis` | SubScene |

`axis1` と `axis2` が軸の向きを決めます。`offset1P`、`offset1N`、`offset2P`、`offset2N`、`offset3P`、`offset3N` で
6つの端の位置を調整します。本体は各軸の両端の中点で交差し、`offsetLine` はローカル原点から交差点へつながります。
`geoScale` と `axisScale` で本体と付属形状をまとめて拡縮できます。

`wide` を ON にすると、6本の腕が四角断面の外殻としてつながります。`drawStyle = Fill` で外殻の面を塗り、
幅がない本体は線で表示します。`partType = AtEnd` は第1軸の正側、`AtEnds` は6つの端に Part を付けます。
Fin は第1軸に沿って第2軸方向に1枚伸びます。GuideLine は幅のある本体に各軸のガイドを描きます。
変形入力は [変形対応 Cube](#変形対応-cube) と共通です。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_CrossLine3Axis(
    name="cross_line3_axis_ctrl",
)
mod.do_it_dag()
```

#### CrossLine3Axis の既定形状の再生速度

Maya 2026.3.3／OpenGL で、幅を付けていない通常版・変形版を各1,000個表示し、親 transform を再生しました。
変形入力は未接続で、実装版と属性なし版の両方で Line／Fill と Cached Playback の OFF／充填済みを各71実描画、5回ずつ計測しました。
通常版の中央値の差は `−0.01〜+0.10 ms／実描画` でした。変形版の充填済みでは初回に `+0.20〜+0.22 ms` の差が出ましたが、
起動順を逆にした追試では Line が `+0.08 ms`、Fill が `−0.40 ms` でした。代表フレームの画像は全条件で一致しました。
実画面では、両型の6方向の腕・Wide 外殻・Fin の選択、Template 部分と完全透明時の選択除外、幅ゼロ時の線表示を確認しました。
計測と描画の記録は `build/template_square/cross_line` の `cross_line_3axis_r1_*`、`cross_line_3axis_r2_*`、
`cross_line_3axis_visual_r2` にあります。

### コントローラー用 Octahedron

Octahedron は、既定で親 transform のローカル X・Y・Z 各軸の正負 `0.5 cm` に6頂点を置く正八面体です。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Octahedron` | Geometry |
| `bdCtrlShp_DeformableOctahedron` | SubScene |

`drawStyle` が Line のときは12辺、Fill のときは外向きの8面を描きます。
`wide` を有効にすると、各稜線から隣り合う三角面の内側に向かって帯を作ります。Line は稜線と帯の内周を、Fill は両面から見える帯の面を描きます。
幅0ではどちらの描画スタイルでも稜線を表示し、帯が各面を覆う幅では内周が消えます。

形状調整、Part、Fin、Guide、Template の属性は Cube と共通です。Gallery と同じく `partType` の `AtEnd` は既定で第1軸の正側、
`axisSwap` 時は第2軸の正側です。`AtEnds` では6頂点に Part を配置します。
変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Octahedron(name="octahedron_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Octahedron の既定形状の再生速度

Maya 2026／OpenGL で斜めから通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
比較用の最小構成の追加属性は `drawStyle` のみで、両構成は同じ12辺または外向き8面を描きます。
起動順を入れ替え、各条件を71実描画、5試行ずつ計測しました。8フレーム目は通常版 Fill の再生時と停止時で1画素の差が出たため、
両構成とも代表画像は12・36・72フレーム目を使いました。採用した両比較では全条件で代表画像が一致しました。
実装版の通常版 Fill は、片方の比較で初回の参照画像に1個欠け、再試行で1,000個すべての表示を確認しました。

表は実装版と最小構成の中央値の差を2回分の範囲で示します。単位は ms／実描画で、正値は実装版の所要時間が長いことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | +0.067 ～ +0.196 | +0.114 ～ +0.267 |
| 通常版 Fill | +0.011 ～ +0.113 | −0.333 ～ −0.032 |
| 変形版 Line | +0.252 ～ +0.262 | +0.279 ～ +0.286 |
| 変形版 Fill | +0.310 ～ +0.391 | +0.346 ～ +0.592 |

変形版は Line・Fill とも両比較で実装版の中央値が増加しました。
計測記録は `build/template_square/cross_line` の `octahedron_playback_02_*` と `octahedron_playback_03_*` にあります。

#### Octahedron 変形版 Line の再起動比較

現行ソースから実装版と最小構成を揃え、1,000個を最初から表示した変形版 Line のシーンで再計測しました。変形入力は未接続です。1組4起動を3組比較し、各組の中央には同じ DLL の2起動を並べ、前後で比較する DLL の順序を逆にしました。各起動は3回暖機し、71実描画の再生を9回計測しました。12・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.096 ～ +0.193 | −0.108 ～ +0.183 |
| 実装版 − 最小構成（6比較）の中央値 | 0.000 | +0.098 |
| 比較順を逆にした差の平均（3組）の中央値 | −0.012 | +0.064 |
| 同一 DLL の再起動差（絶対値、3比較） | 0.042 ～ 0.326 | 0.051 ～ 0.285 |

単位は ms／実描画です。どちらのキャッシュ条件でも、比較によって差の符号が変わりました。先行計測で見られた約0.25〜0.29 msの遅れは、この条件では再現しませんでした。記録は `build/template_square/cross_line` の `octahedron_line_restart_0*` にあります。

暖機後のコールバック数を別の DLL で比較しました。両キャッシュ条件で、実描画あたりの SubScene の更新判定、描画項目の更新、行列の設定は両構成とも各1,000回でした。属性値の読み取り、境界ボックス取得、DAG パスの再取得、形状の更新、シェーダーの設定、バッファ取得と描画項目への関連付けは、いずれも0回でした。変形入力用の `postEvaluation` は Cache OFF では0回、充填済みの実装版では実描画あたり1,000回でした。記録は同じフォルダの `octahedron_line_counters_*_before` にあります。

Line で描画設定と表示状態が同じときに、描画項目の行列だけを更新する分岐も試しました。同じ診断 DLL 内で通常経路と交互に計測し、各条件を8組、条件順を逆にした2起動で比較しました。代表画像は一致しました。

| 条件 | 両側とも通常経路の対照 | 行列だけを更新する分岐 |
| --- | ---: | ---: |
| Cache OFF | −0.170／+0.017 | −0.140／−0.007 |
| Cached Playback 充填済み | −0.004／+0.026 | −0.116／−0.050 |

値は通常経路の時間から比較対象の時間を引いた組ごとの差の中央値です。単位は ms／実描画です。分岐による短縮は確認できず、従来の更新経路を採用しました。記録は同じフォルダの `octahedron_line_matrix_*_before` にあります。

#### Octahedron 変形版 Fill の再起動比較

変形版 Fill の1,000個を最初から表示し、変形入力が未接続の親 transform 再生を、Line の再起動比較と同じ手順で測りました。各起動は暖機3回の後に71実描画の再生を9回計測しました。12・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.185 ～ +0.968 | −0.009 ～ +0.661 |
| 実装版 − 最小構成（6比較）の中央値 | +0.207 | +0.077 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.255 | +0.169 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.015 ～ 0.097 | 0.013 ～ 0.097 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.102 ～ 0.654 | 0.002 ～ 0.696 |

単位は ms／実描画です。Cache OFF で6比較のうち5比較は実装版が遅くなりました。最大差を記録した組では実装版自体の起動差が0.654 msありました。記録は `build/template_square/cross_line` の `octahedron_fill_restart_0*` にあります。

計数用 DLL では、両構成とも実描画あたり1,000個分の行列を更新しました。属性値の読み取り、描画属性の変更、ジオメトリの更新、シェーダーの設定は各0回でした。変形入力用の `postEvaluation` は Cache OFF では0回で、充填済みの実装版では実描画あたり1,000回でした。記録は同じフォルダの `octahedron_fill_counters_*_before` にあります。

Fill の面の向きについて、行列の線形部分が同じ間は前回の判定を再利用する案と、反転のない平行移動に限って判定を省く診断条件を測りました。同じ DLL で各条件を8組、順序を逆にした2起動で比較し、代表画像は一致しました。

| 条件 | 両側とも通常処理の対照 | 面の向きを再利用 | 面の向きの判定を省略 |
| --- | ---: | ---: | ---: |
| Cache OFF | +0.078／+0.021 | −0.143／+0.124 | +0.004／−0.049 |
| Cached Playback 充填済み | +0.129／+0.002 | +0.042／−0.156 | +0.120／−0.043 |

値は通常処理から比較対象の時間を引いた差の中央値で、単位は ms／実描画です。短縮は安定せず、通常の判定を採用しました。記録は同じフォルダの `octahedron_fill_winding_*_before` にあります。

描画設定の確認とローカル変形の適用を省く診断も、同じ DLL で各条件を8組、順序を逆にした2起動で比較しました。代表画像は一致しました。

| 条件 | 両側とも通常処理の対照 | 描画設定の確認を省略 | ローカル変形の適用を省略 | 両方を省略 |
| --- | ---: | ---: | ---: | ---: |
| Cache OFF | +0.083／−0.044 | −0.128／−0.036 | +0.109／−0.058 | +0.115／+0.133 |
| Cached Playback 充填済み | +0.027／+0.034 | +0.004／−0.044 | +0.214／−0.032 | +0.029／+0.027 |

Cache OFF で両方を省くと両起動で約0.12 ms短縮しました。個別の省略では短縮は安定せず、この結果からは最小構成との差の原因を処理単位で特定できませんでした。描画設定と変形の変更を反映するために既存の確認を維持しました。記録は同じフォルダの `octahedron_fill_attribution_*_before` にあります。

### コントローラー用 Sphere

Sphere の既定形状は、親 transform のローカル原点を中心とする半径 `0.5 cm` の球です。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Sphere` | Geometry |
| `bdCtrlShp_DeformableSphere` | SubScene |

`drawStyle` が Line のときは64分割の直交する3本の大円、Fill のときは経度32・緯度16分割の球面を描きます。
`wide` を有効にすると、3本の大円に沿う球面上の帯を合成します。Line は帯の外周、Fill は両面から見える帯の面を描きます。
幅0では大円に戻ります。帯が球面全体を覆う幅では、Line は大円、Fill は外向きの球面を描きます。

形状調整、Part、Fin、Guide、Template の属性は Cube と共通です。`partType` の `AtEnd` は基準軸の正側、
`AtEnds` は6方向に Part を配置します。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Sphere(name="sphere_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Sphere の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。
比較用の最小構成は追加属性を `drawStyle` だけに絞り、両構成で同じ大円と球面を使いました。
変形入力を未接続とし、起動順を入れ替えて各条件を5試行ずつ測りました。
両比較で1試行あたり71回の描画を確認し、8・36・72フレーム目の代表画像は全条件で一致しました。

表は実装版と最小構成の中央値の差を2回分の範囲で示します。単位は ms／実描画で、正値は実装版の所要時間が長いことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | +0.011 ～ +0.310 | +0.179 ～ +0.209 |
| 通常版 Fill | −0.012 ～ +0.548 | +0.160 ～ +0.484 |
| 変形版 Line | −0.317 ～ +0.219 | −0.385 ～ +0.705 |
| 変形版 Fill | +0.059 ～ +0.095 | −2.879 ～ +0.287 |

充填済みの通常版は、両比較で中央値が増加しました。充填済みの変形版 Fill は最小構成自体の中央値が
7.317 と 10.483 ms／実描画に変動し、実装版は両方とも 7.604 ms／実描画でした。
計測記録は `build/template_square/cross_line` の `sphere_playback_01_*` と `sphere_playback_02_*` にあります。

#### Sphere 通常版 Line・Fill の再起動比較

現行ソースから実装版と最小構成を揃え、Maya 2026／OpenGL で1,000個を最初から表示し、前回と同じ斜めの視点で親 transform の再生を計測しました。
通常版だけを対象にし、1組4起動で3組を比較しました。組の中で DLL の起動順を入れ替え、2組目は描画スタイルの計測順も逆にしました。
各起動・スタイルで3回暖機し、71実描画の再生を9回計測しました。8・36・72フレーム目の代表画像は同じスタイルの全12起動で一致しました。

| 起動ごとの中央値の比較 | Line・Cache OFF | Line・充填済み | Fill・Cache OFF | Fill・充填済み |
| --- | ---: | ---: | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.080 ～ +0.274 | −0.162 ～ +0.243 | −0.208 ～ +0.112 | −0.106 ～ +0.138 |
| 実装版 − 最小構成（6比較）の中央値 | +0.155 | −0.021 | −0.034 | −0.011 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.102 | −0.021 | −0.034 | +0.047 |
| 同一 DLL の起動差（絶対値、6比較）の最大値 | 0.256 | 0.147 | 0.218 | 0.151 |

単位は ms／実描画です。充填済みでは Line と Fill の両方で比較の符号が変わり、先行計測の一貫した遅れは再現しませんでした。
Cache OFF の Line は6比較中5回で実装版が遅く、中央値の差は同一 DLL の起動差の範囲に入りました。
記録は `build/template_square/cross_line` の `sphere_fixed_restart_0*` にあります。

計数用 DLL では、Line・Fill とも、実描画あたり `requiresUpdateRenderItems()` が両構成で1,000回呼ばれました。
`requiresGeometryUpdate()` は Cache OFF で0回、充填済みで2,000回でした。描画設定の取得、描画項目の作り直し、形状の再生成・転送、境界ボックス取得はいずれも0回でした。
記録は同じフォルダの `sphere_fixed_counters_*_02_before` にあります。

Line では同じ診断 DLL 内で、描画設定の変更判定と取得処理を個別に省き、両方を省く条件も比較しました。
条件順を逆にした2起動で各条件を8組ずつ試行し、代表画像は各条件で一致しました。

| 省いた処理 | Cache OFF の短縮幅 | Cached Playback 充填済みの短縮幅 |
| --- | ---: | ---: |
| なし（両方とも通常処理の対照） | −0.005／+0.086 | +0.006／−0.045 |
| 描画設定の変更判定 | +0.014／+0.067 | −0.013／−0.081 |
| 描画設定の取得処理 | −0.063／−0.010 | +0.045／+0.100 |
| 描画設定の変更判定と取得処理 | +0.046／−0.063 | +0.055／−0.148 |

値は通常処理から診断条件を引いた組ごとの差の中央値で、単位は ms／実描画です。
Cache OFF で変更判定を省いた差は、通常処理同士の対照のばらつきの範囲で、再起動比較の差を説明できる短縮は確認できませんでした。
現行実装を採用しました。記録は同じフォルダの `sphere_fixed_line_bypass_*_before` にあります。

#### Sphere 変形版 Fill の再起動比較

先行計測の Cache OFF で実装版が2回とも遅かったため、通常版の再調査と同じ現行ソース由来の最小構成を使い、変形版の Fill を単独で比較しました。
Maya 2026／OpenGL で変形入力が未接続の1,000個を最初から表示し、前回と同じ斜めの視点で親 transform を再生しました。
起動順を入れ替えた4起動を1組として3組を比較し、各起動で3回暖機して71実描画の再生を9回計測しました。8・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.045 ～ +0.337 | −0.138 ～ +0.357 |
| 実装版 − 最小構成（6比較）の中央値 | +0.067 | +0.173 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.016 | +0.154 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.001 ～ 0.090 | 0.057 ～ 0.162 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.017 ～ 0.104 | 0.013 ～ 0.357 |

単位は ms／実描画です。Cache OFF の中央値差は、同一 DLL の最大起動差 0.104 ms より小さい値でした。充填済みでは6比較中5回で実装版が遅く、比較順を入れ替えた差の平均も3組とも正でした。
記録は `build/template_square/cross_line` の `sphere_deformable_fill_restart_0*` にあります。

計数用 DLL では、両構成とも実描画あたり1,000個の SubScene 更新判定と描画項目の更新、行列設定がありました。
描画属性の読み取り、形状の再生成、境界ボックス取得、バッファの取得と再関連付け、シェーダーの設定はいずれも0回でした。
実装版の変形入力用 `postEvaluation()` は Cache OFF で0回、充填済みで実描画あたり1,000回でした。この比較では呼び出し回数を計数しました。
記録は同じフォルダの `sphere_deformable_fill_counters_*_before` にあります。

同じ診断 DLL 内で、描画設定の確認とローカル変形処理を個別に省き、両方を省く条件も比較しました。
条件順を逆にした2起動で各条件を8組ずつ試行し、代表画像は各条件で一致しました。

| 省いた処理 | Cache OFF の短縮幅 | Cached Playback 充填済みの短縮幅 |
| --- | ---: | ---: |
| なし（両方とも通常処理の対照） | −0.030／−0.108 | −0.062／+0.075 |
| 描画設定の確認 | −0.122／−0.073 | +0.020／+0.096 |
| ローカル変形の適用 | −0.006／+0.223 | −0.141／−0.026 |
| 描画設定の確認とローカル変形の適用 | +0.138／−0.109 | −0.039／+0.114 |

値は通常処理から診断条件を引いた組ごとの差の中央値で、単位は ms／実描画です。
充填済みで描画設定の確認を省いたときの短縮は +0.020／+0.096 ms で、再起動比較の差を説明できる短縮は確認できませんでした。
現行実装を採用しました。記録は同じフォルダの `sphere_deformable_fill_bypass_*_02_before` にあります。

### コントローラー用 Cylinder

Cylinder は、既定で親 transform のローカル X 軸に沿う長さ `1 cm`、半径 `0.5 cm` の円柱です。
`axis1` が円柱の方向を、`axis2` が側線と付属形状の向きを決めます。`axisSwap` を有効にすると第2軸に沿います。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Cylinder` | Geometry |
| `bdCtrlShp_DeformableCylinder` | SubScene |

Line は各端の64分割の円周と側面の4本の線、Fill は側面と両端の面を描きます。
`wide` を有効にすると、側面は両端と4本の側線に沿う帯に、両端は外周に沿う環になります。
Line は両端の円周と開口の境界を、Fill は両面から見える帯と環を描きます。
幅0では両方の描画スタイルで元の円周と側線を表示し、幅を広げると側面、両端の順に開口が閉じます。

形状調整、Part、Fin、Guide、Template の属性は Cube と共通です。
`partType` の `AtEnd` は円柱の正側の端面中央、`AtEnds` は両端の端面中央に Part を配置します。
変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Cylinder(name="cylinder_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Cylinder の既定形状の再生速度

Maya 2026／OpenGL で斜めから通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
比較用の最小構成の追加属性は `drawStyle` のみで、両構成は同じ両端の円周と側線、または側面と両端の面を描きます。
起動順を入れ替え、各条件を71実描画、5試行ずつ計測しました。12・36・72フレーム目の代表画像は両比較の全条件で一致しました。

表は実装版と最小構成の中央値の差を2回分の範囲で示します。単位は ms／実描画で、正値は実装版の所要時間が長いことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.039 ～ −0.001 | −0.136 ～ +0.003 |
| 通常版 Fill | +0.024 ～ +0.146 | −0.322 ～ −0.023 |
| 変形版 Line | −0.072 ～ −0.017 | −0.345 ～ +0.325 |
| 変形版 Fill | −0.139 ～ +0.242 | −0.194 ～ +0.108 |

充填済みの変形版 Line・Fill は計測間で差の方向が変わりました。通常版 Fill の Cache OFF は両比較で実装版の中央値が増加しました。
計測記録は `build/template_square/cross_line` の `cylinder_playback_01_*` と `cylinder_playback_02_*` にあります。

### コントローラー用 Capsule

Capsule は、既定で親 transform のローカル X 軸に沿う全長 `2 cm`、半径 `0.5 cm` の形状です。
中央の円筒の長さは `1 cm` で、その両端に半球を配置します。`axis1` が長手方向を決め、`axisSwap` を有効にすると第2軸に沿います。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_Capsule` | Geometry |
| `bdCtrlShp_DeformableCapsule` | SubScene |

Line は直交する2本の長手の輪郭と、円筒と半球の接合円を描きます。Fill は外向きの閉曲面を描きます。
`wide` を有効にすると、長手の輪郭と接合円に沿って帯を作ります。Line は開口の境界を、Fill は両面から見える帯を描きます。
幅0では各スタイルの通常表示に戻ります。帯が曲面全体を覆うと、Line の本体は開口境界の消失に伴って表示されなくなります。

形状調整、Part、Fin、Guide、Template の属性は Cube と共通です。
既定の軸設定では `offset1P`・`offset1N` が接合円の位置を決め、半球はその外側に伸びます。`axisSwap` 時は `offset2P`・`offset2N` を使います。
`partType` の `AtEnd` は正側、`AtEnds` は両側の先端に Part を配置します。変形版は Matrix、Scale、Quat、Rotate を `deformType` で切り替えます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_Capsule(name="capsule_ctrl")
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### Capsule の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。変形入力は未接続です。
比較用の最小構成の追加属性は `drawStyle` のみで、両構成で同じ輪郭と曲面を使用しました。
採用した2回の比較は起動順を入れ替え、各条件を71実描画、5試行ずつ計測しました。20・36・72フレーム目の代表画像は全条件で一致しました。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | +0.100 ～ +0.268 | +0.111 ～ +0.204 |
| 通常版 Fill | −0.001 ～ +0.207 | −0.328 ～ +0.263 |
| 変形版 Line | −0.053 ～ +0.517 | −0.004 ～ +0.601 |
| 変形版 Fill | +0.086 ～ +0.618 | +0.393 ～ +0.560 |

数値は実装版と最小構成の中央値の差を2回分の範囲で示し、単位は ms／実描画です。充填済みの変形版 Fill は両比較で実装版の中央値が増加しました。
初回は通常版 Fill の12フレーム目で再生時と停止時に1画素の差が出たため、代表画像を20フレーム目に変更しました。
起動順を逆にした最初の試行では、通常版 Fill のシーン準備中に最小構成を読み込んだ Maya が異常終了し、再試行で全条件を計測できました。
計測記録は `build/template_square/cross_line` の `capsule_playback_02_*` と `capsule_playback_04_*` にあります。

#### Capsule 通常版 Line の再起動比較

変形版 Fill の再調査用に現行ソースから作成した最小構成で、通常版の Line だけを比較しました。
Maya 2026／OpenGL で1,000個を最初から表示し、前回と同じ斜めの視点で親 transform を再生しました。
実装版と最小構成の起動順を入れ替えた4起動を1組として3組を比較し、各起動で3回暖機した後に71実描画の再生を9回計測しました。
20・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.674 ～ +0.468 | −0.614 ～ +1.235 |
| 実装版 − 最小構成（6比較）の中央値 | +0.101 | −0.031 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.205 | −0.129 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.057 ～ 0.199 | 0.199 ～ 0.547 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.155 ～ 0.399 | 0.375 ～ 1.035 |

単位は ms／実描画です。充填済みは6比較中4回で実装版が速く、先行計測の一貫した遅れは再現しませんでした。
最も大きな正の差が出た組では、同じ実装版 DLL の起動間にも1.031 msの差がありました。
Cache OFF の中央値差も同一 DLL の起動差の範囲に収まりました。現行実装を採用しました。
記録は `build/template_square/cross_line` の `capsule_fixed_line_restart_0*` にあります。

#### Capsule 変形版 Fill の再起動比較

現行ソースから実装版と最小構成を揃え、変形版 Fill の1,000個を最初から表示して親 transform の再生を計測しました。変形入力は未接続です。1組4起動で3組を比較し、各組の中央には同じ DLL の2起動を並べ、前後で比較する DLL の起動順を逆にしました。各起動で暖機3回の後に71実描画の再生を9回計測しました。20・36・72フレーム目の代表画像は全12起動で一致しました。

| 起動ごとの中央値の比較 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 実装版 − 最小構成（6比較）の範囲 | −0.119 ～ +0.325 | −0.008 ～ +0.807 |
| 実装版 − 最小構成（6比較）の中央値 | +0.184 | +0.220 |
| 比較順を逆にした差の平均（3組）の中央値 | +0.103 | +0.270 |
| 各組の中央に並べた同一 DLL の起動差（絶対値、3比較） | 0.058 ～ 0.201 | 0.088 ～ 0.196 |
| 各組の前後に置いた同一 DLL の起動差（絶対値、3比較） | 0.014 ～ 0.641 | 0.086 ～ 0.801 |

単位は ms／実描画です。充填済みでは6比較のうち5比較で実装版が遅くなりました。差が最も大きかった組では、実装版の中央値にも起動間で0.801 msの差がありました。記録は `build/template_square/cross_line` の `capsule_fill_restart_0*` にあります。

計数用 DLL では、両構成とも実描画あたり1,000個の描画項目と行列を更新しました。描画属性の読み取り、境界ボックス取得、形状の再生成、バッファの取得と再関連付け、シェーダーの設定はいずれも0回でした。実装版の変形入力用 `postEvaluation` は Cache OFF で0回、充填済みで実描画あたり1,000回でした。記録は同じフォルダの `capsule_fill_counters_*_before` にあります。

同じ診断 DLL 内で、`postEvaluation` の変形入力用の確認を省き、基底実装へ渡す条件を比較しました。未接続の Matrix だと確認した場合だけ通る試作と、この計測の間だけ確認全体を省く診断条件を用意しました。各条件を8組ずつ、条件順を逆にした2起動で測り、代表画像は一致しました。

| 条件 | 両側とも通常処理の対照 | 未接続 Matrix の確認後に直接委譲 | 事前確認を省いて直接委譲 |
| --- | ---: | ---: | ---: |
| Cache OFF | +0.084／+0.081 | −0.155／+0.041 | −0.030／+0.086 |
| Cached Playback 充填済み | −0.045／+0.063 | −0.051／+0.034 | −0.027／+0.071 |

値は通常処理から比較対象を引いた組ごとの差の中央値で、単位は ms／実描画です。充填済みで確認を省いた差は、両側とも通常処理の対照と同程度で、最小構成との差を説明できる短縮は確認できませんでした。従来の評価処理を採用しました。記録は同じフォルダの `capsule_fill_evaluation_*_before` にあります。

### コントローラー用 ColorCube

ColorCube は、親 transform のローカル座標 `±0.5 cm` の立方体です。
`+X` は赤、`+Y` は緑、`+Z` は青で、負側の面は Maya のオブジェクトの表示色を使います。
`drawStyle` の既定値は `Line` です。正側3面の枠を面内へ `0.005 cm` 寄せ、負側の角に集まる3辺を通常色で描きます。
`Fill` は Shaded（5キー）と Wireframe（4キー）の両方で6面を描きます。
選択ハイライトが有効なビューポートでは Maya の選択色に従います。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_ColorCube` | Geometry |
| `bdCtrlShp_DeformableColorCube` | SubScene |

#### 描画設定

両型とも、Channel Box の Template の次に区切り線を挟み、以下の描画属性が並びます。

| 属性 | 既定値 | 動作 |
| --- | --- | --- |
| `drawOnTop` | `False` | 本体と付属形状を遮蔽物より手前に描きます。クリック選択は Maya の奥行き判定に従います。 |
| `transparency` | `0.0` | RGB・通常色・選択色に同じ透明度を適用します。`1.0` では描画とビューポートでのクリック選択を無効にします。 |
| `drawStyle` | `Line` | `Line` と `Fill` を切り替えます。 |
| `drawWidth` | `1.0` | `Line` の幅を画面上のピクセル数で指定します。最小値は `1.0` です。Fill の補助線は固定幅です。 |

`drawStyle` は静的設定です。`drawOnTop`、`transparency`、`drawWidth` は接続と属性を明示したキー設定に対応します。
バウンディングボックスは形状から計算します。

#### 変形版の入力

変形版の `deformScale` は、形状のローカル X／Y／Z 方向の倍率です。既定値は `(1, 1, 1)` です。
`deformScale` への一括接続と、`deformScaleX`、`deformScaleY`、`deformScaleZ` への個別接続に対応します。
符号付きの倍率を静的に組み立てた形状に適用し、その結果に親 transform を適用します。
軸色は元の面・枠に付いたまま移動します。たとえば X の倍率が `-1` なら赤い面はローカル X の負側へ移り、倍率が `0` の軸は幅が `0` になります。

#### 形状調整と追加形状

両型とも、面の位置と倍率、Axis 系・Geo 系の移動と拡縮、`size`・`rootSize` を Cube と同じ名前・既定値の静的属性として持ちます。
面の位置と面内スケールは固定のローカル XYZ を基準にし、第1・第2・第3面は順に X・Y・Z に対応します。
Offset で両端の順序が入れ替わったときは、入力した中心を保ち、軸の正方向側の面に RGB を割り当てます。

- `axisOffset` と `axisScale` は `axis1`・`axis2` およびその外積で求める第3軸の方向へ適用します。
- `geoOffset` と `geoScale` は固定のローカル XYZ へ適用します。本体の向きもローカル XYZ に固定します。
- `size` の後に Axis 系、Geo 系の順で適用し、`rootSize` で移動量を含む全体を拡縮します。
- Face／Axis／Geo の各スケールと `size`・`rootSize` は、静的な形状の組み立てに絶対値を使います。属性に設定した符号は保持します。

Part と Fin は通常色で描き、`axis1`・`axis2`・`axisSwap` を取り付け方向に使います。Part の配置は `AtEnd` と `AtEnds` です。
Wide は元の面の配色を引き継ぎ、Fill では面の外周を帯として描きます。幅が 0 なら輪郭線を表示します。
GuideLine の正側は赤・緑・青、負側は通常色です。OffsetLine は通常色でローカル原点と調整後の基準中心を結びます。
変形版の `deformScale` は静的に組み立てた本体と付属形状全体に適用されます。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_ColorCube(
    name="color_cube_ctrl",
)
mod.do_it_dag()
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dg()
```

通常の不透明な Fill と、不透明で幅1の Line は、RGB を頂点色でまとめた描画項目と Maya の表示色を使う描画項目で描きます。
半透明や太線、選択状態や表示オーバーライドに応じて色ごとの描画項目を使います。
描画設定を変更した際は、確定済みの形状を使って描画項目やシェーダーを更新します。

Maya 2026.3.3／OpenGL で、Channel Box を閉じて1,000個ずつ再生し、色別の4描画項目と比較しました。
変形版では頂点色を使うと Line が 1.615／1.726 ms、Fill が 1.330／1.372 ms 短縮しました
（順に Cached Playback OFF／充填済み、1実描画あたり）。
通常版の差は計測順によって変わり、順序を入れ替えた試行では Line／Fill の両方が短縮しました。
再生から取得した代表画像は両方式で一致しました。

変形版は未接続で既定値のとき、プラグ参照と拡縮計算を省きます。接続時も頂点・色・インデックスのバッファを再利用します。
`deformScale` の追加前後を未接続の状態で比較し、Line は同じ配布先で DLL を順に入れ替えて2組の隣接した起動で確認しました。
各値は、71実描画で割った再生時間の5試行の中央値です。

| 条件 | Cached Playback OFF（ms／実描画） | 充填済み（ms／実描画） |
| --- | ---: | ---: |
| 未接続 Line、1組目の追加前 → 最終版 | 7.331 → 7.621 | 8.056 → 8.011 |
| 未接続 Line、2組目の追加前 → 最終版 | 7.370 → 7.312 | 7.772 → 7.694 |
| 未接続 Fill、追加前 → 最終版 | 7.509 → 7.571 | 8.148 → 7.866 |
| 1,000個の `deformScale` が変化する Line | 15.011 | 13.485 |
| 1,000個の `deformScale` が変化する Fill | 14.905 | 13.342 |

未接続時に追加前より遅くなる傾向は再現せず、各条件で追加前と最終版の再生画像が一致しました。
接続時も、Cached Playback の OFF と充填済みで代表画像が一致しました。
計測記録は `build/color_cube` の `scale_line_pair_*`、`compact_fill_checked_deformable_fill`、
`scale_fast_a_*` にあります。

#### 静的属性を追加した後の既定値の再生速度

通常版・変形版を各1,000個並べ、Maya 2026.3.3／OpenGL で Channel Box を閉じて測定しました。
各欄は71実描画で割った再生時間の5試行の中央値で、順に Cached Playback OFF／充填済みです（ms／実描画）。

| 条件 | 追加前 | 本体調整のみ | 本体調整と追加形状 |
| --- | ---: | ---: | ---: |
| 通常版 Line | 3.209／3.970 | 3.180／3.600 | 2.822／3.792 |
| 通常版 Fill | 2.807／3.987 | 3.123／3.607 | 2.781／3.680 |
| 変形版 Line | 7.857／8.305 | 7.747／8.192 | 8.049／8.365 |
| 変形版 Fill | 8.119／8.594 | 8.145／8.853 | 8.258／8.578 |

既定値には共有 GPU バッファを使い、調整済みの形状は静的属性を編集した際に組み立てます。
全条件で3段階の再生代表画像が一致しました。
記録は `build/color_cube` の `adjust_reference_*`、`adjust_body_*`、`adjust_final_*` にあります。

#### 描画属性を追加した後の既定値の再生速度

形状属性を実装済みの DLL を基準に、両型の Line／Fill を各1,000個、Maya 2026.3.3／OpenGL で比較しました。
Channel Box を閉じ、未接続の既定値で71実描画あたりの所要時間を測りました。
各欄は1実描画あたりに換算した5試行の中央値で、順に Cached Playback OFF／充填済みです（ms／実描画）。

| 条件 | 描画属性の追加前 | 追加後 |
| --- | ---: | ---: |
| 通常版 Line | 2.654／3.978 | 2.745／3.321 |
| 通常版 Fill | 2.768／3.469 | 2.725／3.473 |
| 変形版 Line | 7.674／8.260 | 7.340／7.802 |
| 変形版 Fill | 7.808／8.319 | 8.084／8.292 |

追加前後で、全条件の再生代表画像が一致しました。同じ追加前の DLL を別順序で測った際には、再生時間の中央値に最大0.450 ms／実描画の差がありました。
描画属性の接続をステップ状に変化させた確認では、両型の Line／Fill で、キャッシュ OFF と充填済みの再生直後の画像が一致しました。
計測と描画検証の記録は `build/color_cube` の `draw_reference_reverse_*`、`draw_final_reverse_*`、`draw_gate_b_*` にあります。

### コントローラー用 ColorCornerCube

ColorCornerCube は、親 transform のローカル座標で `±0.5 cm` の Cube です。正側の角に接する3枚の色面を、
`+X` は赤、`+Y` は緑、`+Z` は青で表示します。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_ColorCornerCube` | Geometry |
| `bdCtrlShp_DeformableColorCornerCube` | SubScene |

`cornerWidth` は角から各稜線に沿って測る静的な距離で、既定は `0.2 cm` です。
通常版・変形版ともに、Scale と Fin の間の [Corner 区画](docs/maya/ctrl_shp.md#colorcornercube-の-corner-区画)で幅を調整します。
色面は本体の面内に収まり、`cornerWidth = 0` にすると省略されます。
`drawStyle` が Line のときは輪郭を色面の境界で止め、[角の色面を両面表示](docs/maya/ctrl_shp.md#colorcornercube-の角の両面表示)します。
角が奥にあるときも、輪郭越しに赤・緑・青の面が見えます。
Fill では角の色面は片面のまま、色面の領域を除いた本体を通常色で塗ります。
`transparency` と `drawOnTop` は本体と角の色面に共通で適用します。

形状調整、Wide、Part、Fin、補助線と描画の属性は ColorCube と共通です。変形版の `deformScale` は、
静的に組み立てた本体、色面、付属形状へ入力された符号付き倍率を適用します。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_ColorCornerCube(
    name="color_corner_cube_ctrl",
)
shape.cornerWidth.set(0.2)
mod.do_it_dag()
```

#### ColorCornerCube の既定形状の再生速度

以下は工程6-15-9で Line の角を両面表示にする前の計測です。
Maya 2026.3.3／OpenGL で各型1,000個を表示し、親 transform を再生しました。最小構成には `drawStyle` だけを登録し、
両版で同じ角の色面と本体を描画しました。変形入力は未接続で、各モードを71実描画、5回ずつ計測しました。

通常版 Line のキャッシュ OFF では、初回 `+0.20 ms／実描画`、起動順を逆にした追試で `+0.68 ms／実描画` の差が出ました。
同じ Maya 内の比較で、更新確認を省いた場合より `0.46〜0.61 ms／実描画` 長くかかりました。
既定の描画値を初めて編集または接続するまで、Geometry の描画属性の更新番号比較を省くようにしました。
修正後の通常版 Line では、同じ Maya 内で最小構成に対して、キャッシュ OFF が約 `−0.13 ms／実描画`、充填済みが
`−0.12〜−0.21 ms／実描画` でした。代表フレームの画像はすべて一致しました。

比較記録は `build/template_square/cross_line` の `color_corner_r1_*`、`color_corner_fixed_line_repeat_*`、
`color_corner_watch_study`、`color_corner_watch_study_fast` にあります。

### コントローラー用 ColorCrossLine3Axis

ColorCrossLine3Axis は、既定で親 transform のローカル XYZ に沿って `±0.5 cm` まで伸びる十字です。
`+X` は赤、`+Y` は緑、`+Z` は青、負側はノードの通常色で表示します。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_ColorCrossLine3Axis` | Geometry |
| `bdCtrlShp_DeformableColorCrossLine3Axis` | SubScene |

`wide` を有効にすると各腕に `wideWidth` の断面幅が付き、`drawStyle` で外殻のエッジと塗り面を切り替えられます。
幅を持たない本体は、Line と Fill の両方で軸色付きの直線を描きます。`guideLine` は幅を持つ腕の中心線を表示します。
`axis1`、`axis2`、`axisSwap` で Part と Fin の基準方向を調整できます。本体の軸色はローカル XYZ に対応します。
本体の端点には `offset1P` ～ `offset3N`、全体の位置と倍率には `geoOffset`・`geoScale` と `axisOffset`・`axisScale` を使います。
変形版の `deformScale` は、本体と追加形状に入力された符号付き倍率を適用します。負の倍率の軸では、軸色も腕と一緒に反対側へ移ります。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_ColorCrossLine3Axis(
    name="color_cross_ctrl",
)
shape.wide.set(True)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### ColorCrossLine3Axis の既定形状の再生速度

Maya 2026／OpenGL で各型1,000個を表示し、親 transform を再生しました。最小構成には `drawStyle` だけを登録し、
両版で同じ軸色と直線を描画しました。`deformScale` は未接続で、各条件を71実描画、5回ずつ測定しました。
起動順を入れ替えた2回の比較で、代表フレームの画像は全条件で一致しました。

表は実装版と最小構成の中央値の差です。単位は ms／実描画で、負値は実装版が短かったことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.304 ～ +0.056 | −0.212 ～ −0.033 |
| 通常版 Fill | +0.017 ～ +0.018 | −0.360 ～ +0.000 |
| 変形版 Line | −1.257 ～ +0.597 | −1.536 ～ +0.543 |
| 変形版 Fill | −0.643 ～ −0.060 | +0.083 ～ +0.536 |

変形版 Line は起動順で差の符号が変わりました。変形版 Fill の充填済みは両比較で増加し、差は各5試行の変動幅に収まりました。
計測記録は `build/template_square/cross_line` の `color_cross_line_3axis_playback_01_*` と `color_cross_line_3axis_playback_02_*` にあります。

### コントローラー用 ColorSphere

ColorSphere は、既定で半径 `0.5 cm` の直交する3本の大円です。Gallery と同じく、親 transform のローカル YZ は赤、
XZ は緑、XY は青で表示します。

| ノード | 描画方式 |
| --- | --- |
| `bdCtrlShp_ColorSphere` | Geometry |
| `bdCtrlShp_DeformableColorSphere` | SubScene |

`drawStyle` が Line のときは大円、Fill のときは通常色の球面と識別用の軸色付き大円を描きます。
`wide` を有効にすると大円に沿った球面上の帯に切り替わり、Fill では帯の重なりを混色で表示します。
`wideWidth = 0` のときは、Line と Fill の両方で大円を描きます。
`guideLine` はローカル XYZ の正側を軸色、負側を通常色で表示する補助線です。
`axis1`、`axis2`、`axisSwap` は Part と Fin の基準方向を調整します。大円の軸色はローカル座標に対応します。
変形版の `deformScale` は、本体と追加形状に入力された符号付き倍率を適用します。

```python
ctrl, shape = bd_nodes.create.with_transform.bdCtrlShp_ColorSphere(
    name="color_sphere_ctrl",
)
shape.drawStyle.set(shape.drawStyle.FILL)
mod.do_it_dag()
```

#### ColorSphere の既定形状の再生速度

Maya 2026／OpenGL で通常版・変形版を各1,000個表示し、親 transform を再生しました。
比較用の最小構成は追加属性を `drawStyle` だけに絞り、両構成で同じ球面と大円を使用しました。
`deformScale` は未接続で、同じビューポート条件で各試行の71実描画を数えました。
再生直後の2フレーム目はスクラブ時と1画素の差が出たため、正式比較の代表画像は両構成とも8・36・72フレーム目を使用しました。
起動順を入れ替えて各条件を5試行ずつ測り、採用した計測の代表画像は全条件で一致しました。
最小構成の通常版 Line では、参照画像の初回撮影で1個が描画されず、再試行で1,000個すべてを確認しました。

以下は各比較で得られた実装版と最小構成の中央値の差です。単位は ms／実描画で、負値は実装版が短いことを示します。

| 条件 | Cache OFF | Cached Playback 充填済み |
| --- | ---: | ---: |
| 通常版 Line | −0.064 ～ +0.073 | −0.016 ～ +0.276 |
| 通常版 Fill | −0.450 ～ +0.007 | −0.207 ～ +0.055 |
| 変形版 Line | +0.005 ～ +0.268 | +0.065 ～ +0.288 |
| 変形版 Fill | −0.027 ～ +0.217 | −0.021 ～ +0.170 |

変形版 Line の中央値は両比較で増加しました。最大差の `+0.288 ms／実描画` は各条件内の試行間の変動幅に収まりました。
比較の記録は `build/template_square/cross_line` の `color_sphere_playback_03_*` と `color_sphere_playback_04_*` にあります。

### 完全透明時の描画更新

リグ用の Cube・Square・Line・ColorCube は、`transparency` が `1` の間、ビューポートの描画とクリック選択を無効にします。
Outliner から選択でき、バウンディングボックスとフォーカス範囲も引き続き利用できます。

変形版は、完全透明が続く間、描画用の親行列と変形入力の更新を省きます。通常版は、未転送のバッファを保持し、転送待ちだけを理由とする描画更新の再要求を省きます。
`transparency` が `1` 未満に戻った最初の描画には、最新の形状と親 transform、変形版では最新の変形入力も反映されます。

Maya 2026 で既定の Line 描画の各1,000個を完全透明にして比較しました。通常 Cube の充填済み Cached Playback は 24.71 から 5.50 ms／実描画に短縮しました。変形 Line・Square・ColorCube の親ドラッグは約48〜54%、単体ドラッグは約48〜57%短縮しました。通常 Cube と ColorCube の既定の不透明状態を各5試行で再比較し、再生とドラッグの代表画像が一致することも確認しました。

### コントローラー形状の Gallery

`bdCtrlShp_Gallery` は、複数の本体形状や Part、Fin、表示設定の組み合わせをビューポートで閲覧するシェイプです。
`shape` で閲覧対象を切り替えます。[Gallery の形状一覧と仕様](../../native/maya/docs/controller-shape.md)

```python
gallery, shape = bd_nodes.create.with_transform.bdCtrlShp_Gallery(
    name="shape_gallery",
)
mod.do_it_dag()
shape.shape.set(shape.shape.CIRCLE)
mod.do_it_dg()
```

### フォーカス用バウンディングボックス

`bdCtrlShp_FocusBoundingBox` と `bdCtrlShp_DeformableFocusBoundingBox` は、
選択したコントローラーを `F` キーでフレームする範囲を指定する shape です。
固定の範囲には通常版を、外部入力で範囲を動かす場合には変形版を使います。
コントローラーの transform 直下に最初の shape として配置し、標準の `visibility` は ON のまま使用します。
本体には `bdCtrlShp_Cube` や `nurbsCurve` などを配置できます。

```python
from maya import cmds

cmds.loadPlugin("bdUtilNodes", quiet=True)
ctrl = cmds.createNode("transform", name="cube_ctrl")
focus = cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=ctrl, name="cube_focusShape")
cmds.createNode("bdCtrlShp_Cube", parent=ctrl, name="cube_ctrlShape")
cmds.select(ctrl)
```

既存のコントローラーへ追加する場合は、`cmds.reorder(focus, front=True)` で先頭に移動します。
本体自身の範囲でフレームしたいコントローラーは、本体の shape を先頭に置きます。

| 属性 | 型 | 既定値 |
| --- | --- | --- |
| `showShape` | bool | OFF |
| `axis1` / `axis2` | enum | `+X` / `+Y` |
| `offset1P` / `offset1N` | doubleLinear | 0.5 cm |
| `offset2P` / `offset2N` | doubleLinear | 0.5 cm |
| `offset3P` / `offset3N` | doubleLinear | 0.5 cm |

軸の正負、第3軸を求める外積、同じ軸を指定したときの処理は、上記の Cube と共通です。
Cube と同じ方法で端座標を求め、ローカル XYZ へ割り当てた端点の最小値・最大値をフォーカス範囲とします。
負値で箱を片側に寄せることもできます。軸、各面の距離、`showShape` は Channel Box で直接編集します。
`showShape` を ON にすると調整用の線が表示され、クリック選択は本体で行えます。

平面の範囲をフレームするには、その平面に垂直な基準軸の両側面の距離を 0 に設定します。第1軸に垂直な平面なら `offset1P` と `offset1N` を使います。
`F` キーは、設定したローカル範囲に親 transform の変換を反映してフレームします。
軸、寸法、`showShape` は直接編集する設定で、キー設定と接続を禁止します。
通常は `showShape` を OFF にしてプレビューの描画データを省きます。

ノード作成時に `overrideEnabled` を OFF でロックし、チャンネルボックスでは
`localPositionX/Y/Z` と `localScaleX/Y/Z` を非表示にします。

#### 変形するフォーカス範囲

本体が変形版でも、親のローカル空間で範囲を固定するなら通常版 `bdCtrlShp_FocusBoundingBox` を使います。
フォーカス範囲も変形入力に接続して動かす場合に、変形版を選びます。

`bdCtrlShp_DeformableFocusBoundingBox` は `deformType` で `Matrix`（既定）、`Scale`、
`Quat`、`Rotate` を選びます。入力は変形版 Cube と共通です。次は、独立した transform の
ローカル行列で枠を回転する例です。コントローラー自身の変換は親から適用されます。

```python
from maya import cmds

cmds.loadPlugin("bdUtilNodes", quiet=True)
ctrl = cmds.createNode("transform", name="box_ctrl")
focus = cmds.createNode("bdCtrlShp_DeformableFocusBoundingBox",
                        parent=ctrl, name=ctrl + "BDFocusBBShape")
cmds.createNode("bdCtrlShp_Cube", parent=ctrl, name=ctrl + "BDMainShape")
driver = cmds.createNode("transform", name="focus_driver")
cmds.connectAttr(driver + ".matrix", focus + ".deformMatrix")
cmds.setAttr(focus + ".offset1P", 2.0)
cmds.setAttr(driver + ".rotateZ", 30)
cmds.setAttr(focus + ".showShape", True)
cmds.select(ctrl)
```

`showShape` を ON にすると元の箱の12辺が変形に追従します。`F` キーには変形後の8頂点を
囲むローカル軸に平行な境界を使います。枠だけを隠すときは `showShape` を OFF に戻します。
`visibility` を ON に保つことで、枠を隠した後も入力に合わせて範囲が変わります。
NodeOperator から作成する場合は、親の名前を `bd_nodes.existing.transform(ctrl)` で
`Transform` に変換してから `bd_nodes.create.bdCtrlShp_DeformableFocusBoundingBox` の
`parent` に渡します。親も新しく作る場合は
`bd_nodes.create.with_transform.bdCtrlShp_DeformableFocusBoundingBox()` を使えます。

### Wrap Existing Nodes

```python
from maya import cmds
import bd_util as bdu

cmds.createNode("plusMinusAverage", name="test_plus_minus_ave")

bd_nodes = bdu.Nodes()
pma = bd_nodes.existing("test_plus_minus_ave")
pma.input1D[0].set(10.0)
pma.modifier_manager.do_it_dg()
```

nodeType を自動判定させる代わりに、対応するメソッドを明示することもできます。
通常の nodeType では、各メソッドの戻り値が具体的な `NodeOperator` 型として補完されます。

```python
mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)

cmds.createNode("decomposeMatrix", name="dcmp_m")
dcmp_m = bd_nodes.existing.decomposeMatrix("dcmp_m")
```

指定したメソッドと Maya 上の実際の nodeType が異なる場合は `TypeError` を送出します。
例えば `bd_nodes.existing.decomposeMatrix()` に `composeMatrix` ノードを渡すことはできません。

`bd_nodes.existing` は既存ノードを包むだけなので、初期状態では extra attribute を自動追加しません。必要な場合は `auto_add_attr=True` を渡してください。

```python
bd_nodes = bdu.Nodes()
node = bd_nodes.existing("my_node", auto_add_attr=True)
```

### Connect Plugs

```python
import bd_util as bdu

mod = bdu.ModifierManager()
bd_nodes = bdu.Nodes(modifier_manager=mod)

a = bd_nodes.create.plusMinusAverage(name="a")
b = bd_nodes.create.plusMinusAverage(name="b")

a.output1D.connect(b.input1D[0])
mod.do_it_dg()
```

接続先から既存plugのpathを指定する場合は、`connect_from()` を使います。

```python
b.input1D[0].connect_from("a.output1D")
mod.do_it_dg()

b.input1D[0].disconnect_from(["a", "output1D"])
mod.do_it_dg()
```

マルチアトリビュートへ次の空き index で接続したい場合は、`[next]` を使えます。

```python
cmp_m = bd_nodes.create.composeMatrix(name="cmp_m")
mult_m = bd_nodes.create.multMatrix(name="mult_m")

cmp_m.outputMatrix.connect(mult_m.matrixIn[next])
mod.do_it_dg()
```

## Install / Setup

`bakedanuki-util` は Maya Module として配布する想定です。

配布フォルダの基本構成は次の通りです。

```text
bakedanuki/
  installer.py
  uninstaller.py
  launchers/
    maya2025.bat
    maya2026.bat
    maya2027.bat
  modules/
    bd_util.mod
  bakedanuki-util/
    README.md
    LICENSE
    THIRD_PARTY_NOTICES.md
    docs/
    licenses/
    plug-ins/
      maya2025/
        bdUtilNodes.mll
      maya2026/
        bdUtilNodes.mll
      maya2027/
        bdUtilNodes.mll
    python/
      bd_util/
    templates/
      node_editor/
        NEbdCtrlShp_CubeTemplate.xml
        NEbdCtrlShp_DeformableCubeTemplate.xml
        NEbdCtrlShp_SquareTemplate.xml
        NEbdCtrlShp_DeformableSquareTemplate.xml
        NEbdCtrlShp_TriangleTemplate.xml
        NEbdCtrlShp_DeformableTriangleTemplate.xml
        NEbdCtrlShp_DiamondTemplate.xml
        NEbdCtrlShp_DeformableDiamondTemplate.xml
        NEbdCtrlShp_CircleTemplate.xml
        NEbdCtrlShp_DeformableCircleTemplate.xml
        NEbdCtrlShp_OctahedronTemplate.xml
        NEbdCtrlShp_DeformableOctahedronTemplate.xml
        NEbdCtrlShp_SphereTemplate.xml
        NEbdCtrlShp_DeformableSphereTemplate.xml
        NEbdCtrlShp_CylinderTemplate.xml
        NEbdCtrlShp_DeformableCylinderTemplate.xml
        NEbdCtrlShp_CapsuleTemplate.xml
        NEbdCtrlShp_DeformableCapsuleTemplate.xml
        NEbdCtrlShp_DeformableLineTemplate.xml
        NEbdCtrlShp_CrossArcRadialTemplate.xml
        NEbdCtrlShp_DeformableCrossArcRadialTemplate.xml
        NEbdCtrlShp_CrossArcAxialTemplate.xml
        NEbdCtrlShp_DeformableCrossArcAxialTemplate.xml
        NEbdCtrlShp_ArrowPlanarTemplate.xml
        NEbdCtrlShp_DeformableArrowPlanarTemplate.xml
        NEbdCtrlShp_SquareArrowPlanarTemplate.xml
        NEbdCtrlShp_DeformableSquareArrowPlanarTemplate.xml
        NEbdCtrlShp_DiamondArrowPlanarTemplate.xml
        NEbdCtrlShp_DeformableDiamondArrowPlanarTemplate.xml
        NEbdCtrlShp_CircleArrowPlanarTemplate.xml
        NEbdCtrlShp_DeformableCircleArrowPlanarTemplate.xml
        NEbdCtrlShp_SquareArrowAxialTemplate.xml
        NEbdCtrlShp_DeformableSquareArrowAxialTemplate.xml
        NEbdCtrlShp_DiamondArrowAxialTemplate.xml
        NEbdCtrlShp_DeformableDiamondArrowAxialTemplate.xml
        NEbdCtrlShp_CircleArrowAxialTemplate.xml
        NEbdCtrlShp_DeformableCircleArrowAxialTemplate.xml
        NEbdCtrlShp_ArrowSpatialTemplate.xml
        NEbdCtrlShp_DeformableArrowSpatialTemplate.xml
        NEbdCtrlShp_SquareArrowSpatialTemplate.xml
        NEbdCtrlShp_DeformableSquareArrowSpatialTemplate.xml
        NEbdCtrlShp_DiamondArrowSpatialTemplate.xml
        NEbdCtrlShp_DeformableDiamondArrowSpatialTemplate.xml
        NEbdCtrlShp_CircleArrowSpatialTemplate.xml
        NEbdCtrlShp_DeformableCircleArrowSpatialTemplate.xml
        NEbdCtrlShp_GearTemplate.xml
        NEbdCtrlShp_DeformableGearTemplate.xml
        NEbdCtrlShp_DeformableFocusBoundingBoxTemplate.xml
        NEbdCtrlShp_CrossLineTemplate.xml
        NEbdCtrlShp_CrossLine3AxisTemplate.xml
        NEbdCtrlShp_DeformableCrossLineTemplate.xml
        NEbdCtrlShp_DeformableCrossLine3AxisTemplate.xml
        NEbdCtrlShp_DeformableColorCubeTemplate.xml
        NEbdCtrlShp_ColorCornerCubeTemplate.xml
        NEbdCtrlShp_DeformableColorCornerCubeTemplate.xml
        NEbdCtrlShp_ColorCrossLine3AxisTemplate.xml
        NEbdCtrlShp_DeformableColorCrossLine3AxisTemplate.xml
        NEbdCtrlShp_ColorSphereTemplate.xml
        NEbdCtrlShp_DeformableColorSphereTemplate.xml
        NEbdCtrlShp_GalleryTemplate.xml
        NEbdCtrlShp_FocusBoundingBoxTemplate.xml
```

`bakedanuki/modules/bd_util.mod` には、Python path、Maya version別のplug-in path、
共通のNode Editorテンプレート検索パスを追加する設定が入っています。
Maya 2025のブロックは次のとおりです。2026 / 2027も対応するplug-in pathと同じテンプレート検索パスを使います。

```text
+ MAYAVERSION:2025 PLATFORM:win64 bd_util 0.2.0 ../bakedanuki-util
PYTHONPATH+:=python
MAYA_CUSTOM_TEMPLATE_PATH+:=templates/node_editor
plug-ins: plug-ins/maya2025
```

Node Editor の Custom Mode（`4` キー）では、`bdCtrlShp_Gallery` に `transformMatrix` を表示します。
Gear・Cube・Octahedron・Sphere・Cylinder・Capsule・Square・Triangle・Diamond・Circle・ArrowPlanar・SquareArrowPlanar・DiamondArrowPlanar・CircleArrowPlanar・SquareArrowAxial・DiamondArrowAxial・CircleArrowAxial・ArrowSpatial・SquareArrowSpatial・DiamondArrowSpatial・CircleArrowSpatial・CrossArcRadial・CrossArcAxial・CrossLine・CrossLine3Axis・ColorCornerCube・ColorCrossLine3Axis・ColorSphere の両型と、変形版の Line・ColorCube には、`drawOnTop`、`transparency`、
`drawWidth` の順に描画ポートを表示します。変形版の Gear・Cube・Octahedron・Sphere・Cylinder・Capsule・Square・Triangle・Diamond・Circle・ArrowPlanar・SquareArrowPlanar・DiamondArrowPlanar・CircleArrowPlanar・SquareArrowAxial・DiamondArrowAxial・CircleArrowAxial・ArrowSpatial・SquareArrowSpatial・DiamondArrowSpatial・CircleArrowSpatial・Line・CrossArcRadial・CrossArcAxial・CrossLine・CrossLine3Axis では、その後に `deformMatrix`、
`deformScale`、`deformQuat`、`deformRotate`、`deformRotateOrder` を表示します。変形版の ColorCube・ColorCornerCube・ColorCrossLine3Axis・ColorSphere では
描画ポートの後に `deformScale` を表示します。
`bdCtrlShp_FocusBoundingBox` はノード名だけを表示します。
`bdCtrlShp_DeformableFocusBoundingBox` は `deformMatrix`、`deformScale`、`deformQuat`、
`deformRotate`、`deformRotateOrder` の5入力を表示します。
ユーザーの `prefs` に同名のテンプレートがある場合はそちらを優先し、
テンプレート保存先と既定表示モードのpreferenceは変更しません。

そのため、Maya から使う場合は `bakedanuki/modules` を `MAYA_MODULE_PATH` に追加してください。

### installer.py

最も簡単な導入方法は、`bakedanuki/installer.py` を Maya のビューポートへドラッグ&ドロップする方法です。

`installer.py` は、自分自身と同じ階層にある `modules` フォルダを検出し、現在の Maya が読む `Maya.env` に `MAYA_MODULE_PATH` を追加します。`MAYA_ENV_DIR` が指定されていればそのフォルダを優先し、それ以外ではバージョン別、共通の順に既存ファイルを探します。

追加前には確認ダイアログが表示され、`OK` を選んだ場合だけ `Maya.env` を更新します。`Cancel` を選んだ場合は何も変更しません。`Maya.env` が存在しない場合は新しく作成します。

同じ modules パスが既に登録されている場合は重複して追加しません。パスの大文字・小文字、区切り文字の `\` / `/`、末尾の区切り文字の違いも同じパスとして扱います。

別の bakedanuki フォルダを指すパスが登録されている場合は、置き換え確認のダイアログが表示されます。置き換え時も、bakedanuki 以外の module パスはそのまま維持されます。

新規追加または置き換えられるパスは `/` 区切りで記述され、後から別のパスを追加しやすいように末尾へ `;` が付きます。

実行時に生成された `installer.py` 自身の bytecode cache は処理終了時に削除されます。`__pycache__` 内に他の cache がある場合は、それらを残してフォルダも維持します。

変更を反映するには、Maya を再起動してください。

### uninstaller.py

解除するときは、`bakedanuki/uninstaller.py` を対象バージョンの Maya のビューポートへドラッグ&ドロップします。確認後、実行元と同じ `modules` パスだけを `Maya.env` から解除します。同じ `modules` に含まれるパッケージはまとめて次回起動から無効になります。配布ファイルや個人設定は削除しません。

導入・解除の対象範囲や注意事項は、[配布フォルダの説明](../README.md)を参照してください。

### Maya.env

`installer.py` を使用しない場合は、ユーザー自身の利用する Maya バージョン用 `Maya.env` に次の行を追加します。

```env
MAYA_MODULE_PATH=D:/path/to/bakedanuki/modules;
```

Windows の標準的な配置先は次の通りです。Maya 2026 / 2027 を使う場合は、パス中の `2025` を利用するバージョンに読み替えてください。

```text
%USERPROFILE%\Documents\maya\2025\Maya.env
```

すでに `MAYA_MODULE_PATH` がある場合は、別行を作らず同じ行へ `;` 区切りで追加してください。

```env
MAYA_MODULE_PATH=D:/path/to/bakedanuki/modules;D:/another/maya/modules;
```

### bat

試用向けに、Maya を起動する bat も同梱しています。

- [../launchers/maya2025.bat](../launchers/maya2025.bat)
- [../launchers/maya2026.bat](../launchers/maya2026.bat)
- [../launchers/maya2027.bat](../launchers/maya2027.bat)

これらの bat は、`bakedanuki/modules` を `MAYA_MODULE_PATH` に追加してから、対応する Maya を起動します。

```bat
set "BAKEDANUKI_MODULES=%BAKEDANUKI_ROOT%\modules"
```

Maya のインストール先が標準と異なる場合は、各 bat 内の `MAYA_EXE` を環境に合わせて変更してください。

### Import Check

Maya 起動後、Script Editor などで次を実行し、`bd_util` の import 先が `bakedanuki-util/python` 配下になっていれば導入できています。

```python
import bd_util as bdu

print(bdu.__file__)
```

## Testing

テストは `pytest` を使用しています。Maya API を使うため、通常の Python ではなく
`mayapy` で実行します。依存関係は `requirements-test.txt` に固定し、リポジトリ直下の
`.test` へ配置します。初回だけ次を実行してください。

```powershell
.\scripts\setup-test.cmd
```

各 Maya version の full pytest は次の入口から実行します。

```powershell
.\scripts\test-pytest-maya2025.cmd
.\scripts\test-pytest-maya2026.cmd
.\scripts\test-pytest-maya2027.cmd
```

通常の最終検証は `.\scripts\verify.cmd`、native plug-in を含める場合は
`.\scripts\verify.cmd -IncludeNative`、リリース前は `.\scripts\verify.cmd -Release` を
使用します。

## Documentation

詳細な設計メモは `docs/` 以下にあります。

- [TransformMatrix](docs/maya/transform_matrix.md)
- [Numeric Compound Values](docs/maya/numeric_compound_values.md)
- [Quat](docs/maya/quaternion.md)
- [NodeOperator Overview](docs/maya/node_operator/README.md)
- [Attributes](docs/maya/node_operator/attributes.md)
- [Core](docs/maya/node_operator/core.md)
- [ModifierManager](docs/maya/node_operator/modifier_manager.md)
- [MPxCommand](docs/maya/mpx_command.md)
- [Maya Version Support](docs/maya/node_operator/maya_versions.md)
- [Generator](docs/maya/node_operator/generator.md)
- [Testing](docs/maya/node_operator/testing.md)
- [Maya の性能計測とアウトライナ](docs/maya/performance.md)
- [サイト情報とブラウザー起動](docs/site.md)
- [Roadmap](docs/maya/node_operator/roadmap.md)

## Current Notes

- v1.0.0 未満では将来の設計と使いやすさを優先し、互換性維持よりも改善を選びます。
  破壊的変更は原則として `0.x.0` の minor release で行い、`0.x.y` の patch release
  では意図的に行いません。安定した API 互換性の提供は v1.0.0 以降を対象とします。
- 変更対象には公開 Python API のほか、ネイティブノードの `typeName`、attribute 構成・
  名前・default 値、計算仕様も含まれます。既存 scene の移行やノードの再作成が必要に
  なる場合があり、破壊的変更と移行手順はルートの `CHANGELOG.md` に記録します。
- 一度公開した `MTypeId` は v1.0.0 未満でも変更・再利用しません。旧仕様と新仕様を
  共存させる場合は、新しい node type と未使用の `MTypeId` を追加します。
- 現在は Maya 2025 / 2026 / 2027を対象にしています。NodeOperatorのversion別生成と
  検証範囲は[Generator](docs/maya/node_operator/generator.md)と
  [Testing](docs/maya/node_operator/testing.md)を参照してください。
- `NodeOperator` / `AttributeField` / `PlugOperator` 周辺は、利便性と速度の両立を重視して継続的に調整しています。
- 生成済み DG ノード定義は増えていますが、すべてのノード操作が十分に検証済みとは限りません。

## License

MIT License

`bdUtilNodes.mll` が使用する第三者ライブラリについては
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) を参照してください。
