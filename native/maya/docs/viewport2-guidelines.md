# Viewport 2.0 描画ノードの開発指針

シェイプの描画方式を決めるとき、描画データを保持するとき、作成・削除・置換を
変更するときに読みます。**最初の描画要求が届く前に、シェイプが削除される場合があります。**
設計時に [ノードの生存と有効性](node-basics.md#ノードの生存と有効性)、
実装後に [描画ノードの回帰チェック](testing-debugging.md#描画ノードの回帰チェック) を確認します。

## 描画方式を選ぶ

個別の `bdCtrlShp_*` の本体とフォーカスは、初回実装から次の方式を使います。
閲覧用の [Gallery](controller-shape.md) は別に設計・検証しています。

| 用途 | 初回実装 | 性能を判断する主な操作 |
| --- | --- | --- |
| 通常版 | `MPxGeometryOverride` | 親の移動・回転に追従するドラッグと再生 |
| 変形版 | `MPxSubSceneOverride` | 変形入力に接続し、親と変形入力を動かす再生 |

親の変換だけで足りる場合は通常版を選びます。変形版は接続して使う前提で、
未接続の結果も別に残します。例えば [変形版フォーカスの比較](../../../bakedanuki/bakedanuki-util/docs/maya/node_operator/testing.md#5-16-5-調整枠を表示したときの再生負荷)
では、Maya 2025・2026・2027 で未接続時の負荷が増えたことも記録し、
調整枠を表示して入力を接続した場合の改善を重視しました。

方式を見直すのは、対象の形状で同じ描画結果を保ち、同条件で性能の優劣が逆転した場合です。
ノード数、表示状態、親の動き、入力接続、評価キャッシュ、ビューの大きさを揃え、
初回表示・再表示と定常再生を分けて比較します。
[Cube の拡張指針](../experiments/fixed_cube/README.md#cube-extension-guide) と
[速度比較の手順](testing-debugging.md#追加機能の速度比較) に実例があります。

## 初回描画前の削除

### Maya 2025.3.3 で確認したこと

工程6-10-1では、変形版 Cube を表示した後、次の描画までに Sphere、Octahedron の順に
置換すると、すでに削除した Sphere の線が原点に残りました。Sphere を一度描画してから
置換すると残りませんでした。高速なホイール操作のほか、Maya 標準の作成・削除だけでも
再現しました。再現試験では入力間隔とともに、間に描画が入ったかを記録します。

| 変形版 Sphere の診断結果 | 作成時 | 削除後に届いた初回の `requiresUpdate()` |
| --- | --- | --- |
| `MObjectHandle::isAlive()` | true | true |
| `MObjectHandle::isValid()` | true | false |
| `MFnDagNode::inModel()` | true | false |
| `MDagPath::getAPathTo()` | 成功 | 成功 |
| `MDagPath::isValid()` | true | true |
| `MDagPath::length()` | 2 | 0 |

このときはパスを取得できても、親から対象のシェイプへ至る階層が失われていました。
描画側は表示可能と判断して `update()` に進み、次の照会で描画項目が1個残っていました。
ノード数と画面上の形状を独立に照合すると、この食い違いを検出できます。

**確認範囲**　配布版で本体32型とフォーカスを調べたところ、通常版は0/33型、
変形版は33/33型で残像が発生しました。上表の内部状態と、無効なハンドルの初回要求を
除外した効果は、変形版 Sphere の診断用ビルドで確認したものです。
他の型や Maya バージョンで同じ内部状態になるかは、対象ごとに検証します。
[最小再現手順・検証条件・診断結果](../../../bakedanuki/bakedanuki-util/docs/maya/node_operator/testing.md#工程6-10-1-変形版の置換と描画の照合)

## SubScene Override の実装時の判断

描画対象が有効な間にハンドルを保持し、ノードへのポインターや保存したパスを使う前に
対象の有効性を確認します。同名のシェイプを作り直す場合も、新旧のオブジェクトを区別します。
パス取得の成否、`MDagPath::isValid()`、パスの長さだけで対象の有効性を判定すると、
削除済みノードや古いキャッシュを見落とすおそれがあります。

[Autodesk の MPxSubSceneOverride リファレンス](https://help.autodesk.com/cloudhelp/2026/ENU/MAYA-API-REF/cpp_ref/class_m_h_w_render_1_1_m_px_sub_scene_override.html)
に従い、`requiresUpdate()` では更新の要否を決めます。描画項目を変更する処理は
`update()` に置きます。`requiresUpdate()` が false を返すと `update()` は呼ばれません。

| 確認する状態 | 実装時の判断 |
| --- | --- |
| 対象が無効で、描画項目がまだない | 初回の描画項目を作らない。診断版ではこの場面で更新を見送ると残像が消えた。 |
| 対象が無効で、以前の描画項目がある | 残った項目を無効化・除去する必要があるか確認する。必要なら更新を要求し、無効なノードを参照せずに後始末する。 |
| Undo、親の付け替え、再表示などで対象や階層が変わった | パス・行列・表示状態を再取得し、現行の対象だけを表示する。Redo で再び削除した場合も確認する。 |

共通処理を変更するときは、対象ごとにパスの取得方法と、最初にノードを参照する位置を
確認します。非表示時の早期終了やキャッシュを再利用する経路も対象です。

| 変形版の実装 | パスを確認する箇所 |
| --- | --- |
| [Sphere など](../plugins/bdUtilNodes/src/nodes/SquareShape.cpp)・[Line 系](../plugins/bdUtilNodes/src/nodes/LineShape.cpp)・[カラー系](../plugins/bdUtilNodes/src/nodes/ColorCubeShape.cpp) | `MDagPath::getAPathTo()` で単一のパスを取得する処理 |
| [Cube](../plugins/bdUtilNodes/src/nodes/BdShpLDeformableCubeSubSceneOverride.cpp) | `getPath()` と取得済みのパスの再利用 |
| [フォーカス](../plugins/bdUtilNodes/src/nodes/BdCtrlShpFocusBoundingBoxGeometryOverride.cpp) | `readPaths()` で複数のパスを取得する処理と、その前のノード参照 |

### 工程6-10-2で採用した処理

変形版の5系統すべてで、構築時に `MObjectHandle` を保持します。`requiresUpdate()` の
先頭で毎回 `isValid()` を調べ、無効で初回の描画項目もない場合は更新を見送ります。
以前の描画を片付ける場合は更新を要求し、`update()` で有効性を再確認します。
無効な場合はコンテナを空にして、次の表示時にパス、表示状態、変形を取得し直します。
本体の `getSelectionPath()` で無効な対象を検出したときも、スタイルを読まずに空のパスを返します。
フォーカスの調整枠は常に選択対象外です。

描画済みの形状の削除と、初回描画前の削除では、Undo で復帰する際の結果が異なる場合があります。
[3条件を分けた検証手順](testing-debugging.md#描画ノードの回帰チェック)で確認してください。

**未検証の最適化案**　`graphRevision` による確認の省略を検討する場合は、
通知が利用できない場合、削除、Undo／Redo を含めて再検証します。
ホイールの速度制限、Undo の無効化、強制再描画、VP2 全体のリセットを通常の置換処理に
加えると、他の操作や検証条件まで変わるため、描画側の判定と分けて扱います。

## 新しい知見を追記するとき

再現手順・対象バージョン・比較結果は検証記録に残し、このガイドには実装の判断と
記録へのリンクを追加します。観測した事実、採用した方針、検証が必要な案を区別し、
同じ失敗を検出できる項目を回帰チェックへ加えます。
