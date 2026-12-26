# Maya C++ Plug-in Development

C++ source と build tree は配布用 `bakedanuki` フォルダから分離します。

```text
native/maya/                         C++ source / CMake
build/native/maya<version>/          local build tree (git ignored)
bakedanuki/bakedanuki-util/
  plug-ins/maya2025/bdUtilNodes.mll  Maya 2025 staged runtime binary
  plug-ins/maya2026/bdUtilNodes.mll  Maya 2026 staged runtime binary
  plug-ins/maya2027/bdUtilNodes.mll  Maya 2027 staged runtime binary
```

## Development Guide

C++ node の追加・変更では、[最初に読む資料](docs/README.md#最初に読む資料)の順に
ノードの基本、dirty 伝搬、検証方法を確認してください。

- [Dependency Node Basics](docs/node-basics.md)
- [Evaluation And Parallelism](docs/evaluation.md#dirty-propagation)
- [Testing And Debugging](docs/testing-debugging.md#dirty-propagation-tests)
- [Viewport 2.0 描画ノードの開発指針](docs/viewport2-guidelines.md)
- [DG, Parallel Evaluation, And Cached Playback](docs/dg-parallel-cache-playback.md)
- [コントローラー形状の Gallery](docs/controller-shape.md)
- [固定・変形 Cube の拡張指針と速度研究](experiments/fixed_cube/README.md#cube-extension-guide)
- [bdDeleteWithOwner](docs/delete-with-owner.md)
- [RBF Node Family And Roadmap](docs/rbf-roadmap.md)

## Requirements

- Autodesk Maya 2025 / 2026 / 2027
- Visual Studio 2022 17.8.3 以降（Desktop development with C++）
- CMake 3.27.3 以降

線形代数にはリポジトリ同梱の Eigen 5.0.1 を使用します。header-onlyのため、build
machineやMaya実行環境へEigenを別途インストールする必要はありません。出典、hash、
ライセンスは [native/third_party/README.md](../third_party/README.md) を参照してください。

各Mayaの同梱devkitを使用します。通常のbuild scriptはVisual Studio 2022を検出できない
場合に停止します。複数Maya versionの環境変数を恒久設定せず、buildごとに対象Mayaを
指定します。

## Build

Maya で `bdUtilNodes` がロード済みの場合は、先にアンロードするか Maya を終了します。
Windows はロード中の `.mll` を上書きできません。

```powershell
.\scripts\build-native-maya2025.cmd
.\scripts\build-native-maya2026.cmd
.\scripts\build-native-maya2027.cmd
```

成功すると各Maya versionの `Release` buildが、対応する
`bakedanuki/bakedanuki-util/plug-ins/maya<version>` へコピーされます。

Mayaで既存バイナリをロードしたままコンパイルだけ行う場合は、配布先へのコピーを
省略します。

```powershell
.\scripts\build-native-maya2025.cmd -SkipStage
```

デバッガを使用する場合は Debug build を生成します。

```powershell
.\scripts\build-native-maya2025.cmd -Configuration Debug
```

Debug build は配布用バイナリを上書きせず、
`build/native/maya2025/plugins/bdUtilNodes/Debug` にだけ出力されます。
Visual Studio から `maya.exe` へアタッチし、この `.mll` を絶対パスでロードします。
Maya 2026 / 2027を対象にする場合は、対応するbuild scriptへ読み替えてください。

### コントローラー用 Cube

`bdCtrlShp_Cube` は Viewport 2.0 の Geometry、`bdCtrlShp_DeformableCube` は SubScene で描画します。どちらも通常の `bdUtilNodes.mll` に含まれ、`drawStyle` で `Line`（既定）と `Fill` を切り替えます。

既定形状は各軸 `±0.5 cm` の8頂点を使います。`Line` は12辺、`Fill` は12三角形です。静的な形状属性が変わると形状を作り直し、親 transform と変形入力の再生では同じ形状を再利用します。補助線の描画項目は必要な形状で作ります。`drawOnTop` と `transparency` は形状キャッシュと独立して扱います。

変形型は `deformType` で選んだ変形をローカル形状に適用してから、親の DAG 階層を反映します。
既定の `Matrix` は `deformMatrix` の単位行列から始まり、必要に応じて `Scale`、`Quat`、`Rotate` を選べます。
`Rotate` は Maya 標準の `deformRotateOrder` を使います。評価済みの変形は時刻と更新世代が一致する場合に再利用し、
Cached Playback では選択中の方式の接続済み入力を各フレームで復元します。

```python
from maya import cmds

cmds.loadPlugin("bdUtilNodes", quiet=True)
control = cmds.createNode("transform", name="control")
shape = cmds.createNode("bdCtrlShp_DeformableCube", parent=control)
driver = cmds.createNode("transform", name="shapeDriver")
cmds.connectAttr(f"{driver}.matrix", f"{shape}.deformMatrix")
cmds.setAttr(f"{shape}.drawStyle", 1)
```

[公開 API と形状調整](../../bakedanuki/bakedanuki-util/README.md#コントローラー用-cube)・[描画方式と速度の比較](experiments/filled_cube/README.md#統合-cube-の試作)・[固定 Cube の開発経緯](experiments/fixed_cube/README.md)

### コントローラー形状の Gallery

`bdCtrlShp_Gallery` は本体形状、Part、Fin、表示設定の組み合わせをビューポートで閲覧するシェイプです。[Gallery の仕様と作成例](docs/controller-shape.md)

## Test

初回だけ、repository直下で固定versionのpytestを `.test` へ導入します。
`requirements-test.txt` と共通のsetup scriptを使います。

```powershell
.\scripts\setup-test.cmd
```

既存のテスト環境を明示的に再作成する場合は `-ForceRecreate` を指定します。
開発中のネイティブテストは、対象versionに対応する入口を使います。

```powershell
.\scripts\test-native-maya2025.cmd
.\scripts\test-native-maya2026.cmd
.\scripts\test-native-maya2027.cmd
```

作業完了前の統一検証は `.\scripts\verify.cmd -IncludeNative` を使います。
固定・変形対応 Cube の形状調整契約も通常の native test に含まれます。研究用の代替 DLL と
`.mod` 経由の本体ロードを併せて検証する場合は `-IncludeCubeResearch` を追加します。
Viewport 2.0の描画・選択は別のMaya GUIでも確認します。
手順は [Testing And Debugging](docs/testing-debugging.md#viewport-20描画テスト) を参照してください。

テストは各versionのstaged plug-inを対応する`mayapy`へロードし、plug-in / Maya API
versionの一致、double3 / double版、
doubleLinear / doubleLinear3版、scalar doubleAngle版、Euler / Quaternion Value、Quaternion可変長積・基準変換、Quaternion / EulerのBend / Twist分解・合成・Twist専用分解の乗算・安全除算・距離比率・
角度比率・Wrap・最短角度差・最短経路補間・直角三角形計算、および加算・減算・
最小値・最大値・Clamp・Map Range・Absolute・Negate・Condition・Average・Weighted Averageについて、固定入力ノード、
可変長入力ノード、single / multi-source Quaternion orientation RBF interpolative / falloff weight、single / multi-source Bend-Twist falloff weight、single / multi-source position RBF interpolative / falloff weight、RBF weightによるTRS pose blend、空入力、sparse 配列、logical index 順、除数epsilon、`NaN`、無限値、
符号付きゼロ、逆転した上下限、方向付き範囲、Source幅0、外挿、絶対値、符号反転、条件分岐、最初の一致、算術平均、加重平均、weight合計0、合計値のオーバーフロー、element 削除、compound child の直接要求、compound dirty、DG / Serial /
Parallel、ノード接続、scene の保存と再読込、NodeOperator API を確認します。

## Node Implementation Rules

- `plugin.cpp` だけが `MFnPlugin.h` を include します。
- node registration と deregistration は逆順で管理します。
- `compute()` は data block の入力だけを読み、出力だけを書き換えます。
- multi attribute は logical index の連続性を仮定せず、既存要素を走査します。
- 純粋かつ thread-safe な計算ノードは `kParallel` を明示し、共有 mutable state を
  持ちません。
- background evaluation では、normal context の global state や単一 member cache に
  依存しません。
- 新しい node type を追加するときは [NODE_IDS.md](NODE_IDS.md) へ
  `MTypeId` を先に登録します。
- v1.0.0 未満では、`typeName`、attribute 構成・名前・default 値、計算仕様の破壊的変更を
  原則として `0.x.0` の minor release で行う場合があります。`0.x.y` の patch release
  では意図的に行いません。詳細は [Node Basics](docs/node-basics.md#compatibility-policy-before-v100)
  を参照してください。
- 一度公開した `MTypeId` は変更せず、削除した node の ID も別の node に再利用しません。
  旧仕様と新仕様を共存させる場合は、新しい node type と未使用の `MTypeId` を追加します。
