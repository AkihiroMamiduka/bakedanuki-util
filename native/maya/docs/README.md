# Maya C++ Plug-in Development Guide

`bakedanuki-util` で Maya の C++ dependency node を追加・保守するための
開発ガイドです。Windows版 Maya 2025 / 2026 / 2027 を対象にしています。

## 最初に読む資料

ノードを新しく設計するときや、既存ノードを変更するときは、この順に確認します。

1. [Node Basics](node-basics.md)
   - ノードのライフサイクルを把握し、`initialize()` で宣言する属性と、`compute()` が計算する出力を決めます。
2. [Evaluation And Parallelism の dirty 伝搬](evaluation.md#dirty-propagation)
   - どの入力がどの出力に影響するかを `attributeAffects()` で宣言します。
     ノードや描画側が値を保持する場合は、何が変わるとそのキャッシュを失効させるかも決めます。
3. [Testing And Debugging の dirty テスト](testing-debugging.md#dirty-propagation-tests)
   - 直接編集や上流からの接続で入力を変え、出力が追従することを確認します。
     描画キャッシュを持つ場合は、実際の描画と境界も検証します。

Parallel 評価や Cached Playback でのキャッシュの設計には、評価コンテキストと通知の違いも関わります。
[DG, Parallel Evaluation, And Cached Playback](dg-parallel-cache-playback.md)

描画ノードの実装前には [Viewport 2.0 描画ノードの開発指針](viewport2-guidelines.md) を読みます。
個別の `bdCtrlShp_*` は通常版に `MPxGeometryOverride`、変形版に `MPxSubSceneOverride` を使います。
初回描画前に削除されたノードの扱いを決め、
[描画ノードの回帰チェック](testing-debugging.md#描画ノードの回帰チェック) を検証計画に含めます。
用途と比較条件は [Cube を基にしたシェイプ開発](../experiments/fixed_cube/README.md#cube-extension-guide) を参照してください。

線描画の公開属性、接合、頂点・インデックスの更新を変更するときは、実例に基づく確認項目も参照してください。[線描画コントローラーの開発と検証](testing-debugging.md#線描画コントローラーの開発と検証)

## Documents

所有元とともに DG ノードを削除する場合は
[bdDeleteWithOwner](delete-with-owner.md) を参照してください。

1. [Node Basics](node-basics.md)
   - node のライフサイクル、attribute 定義、`compute()`、multi attribute、
     演算node familyの設計方針、plug-in 登録
2. [Native Node Roadmap](node-roadmap.md)
   - `double` / `double3` 演算ノードの優先実装候補、family構成、実装前の検討事項
3. [Double Linear Node Expansion](double-linear-nodes.md)
   - 完了した`doubleLinear` / `doubleLinear3`関連51 nodeの命名、演算仕様、
     完了境界、検証条件、`doubleAngle`開発への引継ぎ事項
4. [Double Angle Nodes](double-angle-nodes.md)
   - 連続角度と明示的周期演算を扱う`doubleAngle`関連30 node、単位、3軸orientationとの境界
5. [Double Angle Node Roadmap](double-angle-roadmap.md)
   - 完了したAverage系、周期角度演算、Ratio、Conditionと、保留・対象外判断
6. [Quaternion Nodes](quaternion-nodes.md)
   - Maya標準Quaternion nodeとの役割分担、可変長積、Quaternion / EulerのBend / Twist分解・合成、Twist専用分解、特異点
7. [RBF Node Family And Roadmap](rbf-roadmap.md)
   - RBF node familyの完成範囲、使い分け、共通設計、性能方針、開発再開条件
8. [RBF Orientation Weight](rbf-orientation-weight.md)
   - Quaternion距離、5種類のkernel、補間solve、weight出力、translate / rotateの責務分離
9. [RBF Multi Orientation Weight](rbf-multi-orientation-weight.md)
   - 複数sourceのQuaternion距離をweighted RMSで統合する補間RBF weight
10. [RBF Orientation Falloff Weight](rbf-orientation-falloff-weight.md)
   - Quaternion距離、inner / outer半径、pose固有override、独立falloff weight
11. [RBF Multi Orientation Falloff Weight](rbf-multi-orientation-falloff-weight.md)
   - 複数sourceのQuaternion距離をweighted RMSで統合する独立falloff weight
12. [RBF Bend Twist Falloff Weight](rbf-bend-twist-falloff-weight.md)
   - Bend方向とTwist最短角度差、別半径、BendOnly、独立falloff weight
13. [RBF Multi Bend Twist Falloff Weight](rbf-multi-bend-twist-falloff-weight.md)
   - source別の軸・order、Bend/Twist別のweighted RMS、BendOnly、独立falloff weight
14. [RBF Pose Blend](rbf-pose-blend.md)
   - RBF weight配列の親接続、base-relative TRS、Quaternion log / exp回転blend
15. [RBF Position Weight](rbf-position-weight.md)
   - 3次元ユークリッド距離、座標空間の責務、距離単位、position weight
16. [RBF Multi Position Weight](rbf-multi-position-weight.md)
   - 複数sourceのEuclidean distanceをweighted RMSで統合する補間RBF weight
17. [RBF Position Falloff Weight](rbf-position-falloff-weight.md)
   - 内側・外側半径、pose固有override、独立したcompact falloff weight
18. [RBF Multi Position Falloff Weight](rbf-multi-position-falloff-weight.md)
   - 複数sourceのposition距離をweighted RMSで統合する独立falloff weight
19. [Condition Nodes](condition.md)
   - 単一条件、`case[]`、追加条件`extra[]`、論理結合、最初の一致の仕様
20. [Average Nodes](average.md)
   - 固定2入力 / 配列の算術平均、空入力、sparse配列、非有限値の仕様
21. [Weighted Average Nodes](weighted-average.md)
   - value / weight配列、weight合計0、負のweight、zero weightの仕様
22. [DG, Parallel Evaluation, And Cached Playback](dg-parallel-cache-playback.md)
   - DG の Pull 評価、Evaluation Graph / Scheduling Graph、Cached Playback、
     background evaluation context
23. [Evaluation And Parallelism](evaluation.md)
   - `attributeAffects()`、dirty 伝搬、Evaluation Manager、
     `schedulingType()`、Parallel 対応
24. [Testing And Debugging](testing-debugging.md)
   - 自動テスト、DG / Serial / Parallel / Cached Playback の比較、
     実GUIでのViewport描画検証、Visual Studio デバッグ、性能計測
25. [Node ID Registry](../NODE_IDS.md)
   - `MTypeId` の割り当てと運用
26. [Build Guide](../README.md)
   - Maya 2025 / 2026 / 2027 向け build、stage、test の実行方法
27. [bdDbl Multiplication Benchmark](bd-dbl-multiply-benchmark.md)
   - 固定2入力チェーンと配列入力の性能境界、dirty位置別の実測
28. [Controller Shape Gallery](controller-shape.md)
   - 閲覧用ノードの実装範囲、基準形状の座標規約、Partの円周変形・接合と実装経路、
     GuideLine・Arrow先端接続の保守規約、軸・長さ・アニメーション行列による変形、
     保留事項、数値・GUIの検証手順
29. [Viewport 2.0 描画ノードの開発指針](viewport2-guidelines.md)
   - 方式の選定、削除後の初回描画要求、描画項目の管理、性能の比較条件

## Reference Implementation

現在の最小リファレンスは `bdUtilNodes` plug-in です。

- [plugin.cpp](../plugins/bdUtilNodes/src/plugin.cpp)
  - node の登録、登録失敗時の rollback、逆順での登録解除
- [UnitAttribute.cpp](../plugins/bdUtilNodes/src/attributes/UnitAttribute.cpp)
  - scalar `doubleLinear` / `doubleAngle` attributeの作成とinput / output flag
- [Double Angle Nodes](double-angle-nodes.md)
  - scalar `doubleAngle`を連続角度と明示的周期演算として扱う30 nodeの仕様とorientation境界
- [Quaternion Nodes](quaternion-nodes.md)
  - Maya標準nodeを補う可変長Quaternion積、Bend / Twist分解・合成、Twist専用分解の仕様
- [RBF Node Family And Roadmap](rbf-roadmap.md)
  - RBF node familyの完成範囲、選択基準、共通方針、production導入までのロードマップ
- [RBF Orientation Weight](rbf-orientation-weight.md)
  - Quaternion距離、interpolative RBF solve、kernel、状態出力、初期版の責務境界
- [RBF Multi Orientation Weight](rbf-multi-orientation-weight.md)
  - 複数sourceのQuaternion距離をweighted RMSで統合するinterpolative RBF solve
- [RBF Multi Orientation Falloff Weight](rbf-multi-orientation-falloff-weight.md)
  - 複数sourceのQuaternion距離をweighted RMSで統合する直接falloff評価
- [RBF Orientation Falloff Weight](rbf-orientation-falloff-weight.md)
  - Quaternion最短角度距離、pose固有半径、独立weight、線形時間評価
- [RBF Bend Twist Falloff Weight](rbf-bend-twist-falloff-weight.md)
  - Bend方向、Twist最短角度差、BendOnly、Bend/Twist別半径
- [RBF Multi Bend Twist Falloff Weight](rbf-multi-bend-twist-falloff-weight.md)
  - 複数sourceのBend/Twist距離を別々のweighted RMSで統合する直接falloff評価
- [RBF Position Weight](rbf-position-weight.md)
  - Euclidean distance、座標空間の責務、距離単位、position weight
- [RBF Multi Position Weight](rbf-multi-position-weight.md)
  - 複数sourceのposition距離をweighted RMSで統合するinterpolative RBF solve
- [RBF Position Falloff Weight](rbf-position-falloff-weight.md)
  - 内側・外側半径、pose固有override、非正規化の独立weight、線形時間評価
- [RBF Multi Position Falloff Weight](rbf-multi-position-falloff-weight.md)
  - 複数sourceのposition距離をweighted RMSで統合する直接falloff評価
- [RBF Pose Blend](rbf-pose-blend.md)
  - RBF weightのmulti親接続、base-relative TRS、Quaternion log / exp blend、状態出力
- [RbfInterpolator.cpp](../plugins/bdUtilNodes/src/math/RbfInterpolator.cpp)
  - Eigenを内部へ隠蔽した単一・複数sourceのQuaternion / position RBF行列構築とQR solve
- [PositionFalloff.cpp](../plugins/bdUtilNodes/src/math/PositionFalloff.cpp)
  - 単一・複数sourceのEuclidean distanceと直接falloff評価、multi設定cache
- [OrientationFalloff.cpp](../plugins/bdUtilNodes/src/math/OrientationFalloff.cpp)
  - 単一・複数sourceのQuaternion最短角度距離、直接falloff評価、multi設定cache
- [BendTwistFalloff.cpp](../plugins/bdUtilNodes/src/math/BendTwistFalloff.cpp)
  - 単一・複数sourceのBend方向距離、Twist最短角度差、2つのfalloffの積、multi設定cache
- [PoseBlend.cpp](../plugins/bdUtilNodes/src/math/PoseBlend.cpp)
  - base-relative translate / scaleとQuaternion log / exp blend
- [BdRbfOrientationWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfOrientationWeightNode.cpp)
  - sparse pose配列とweight配列を対応させるDG node
- [BdRbfMultiOrientationWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfMultiOrientationWeightNode.cpp)
  - 複数sourceと各poseのQuaternion組をlogical indexで対応させるDG node
- [BdRbfMultiPositionWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfMultiPositionWeightNode.cpp)
  - 複数position sourceと各poseをlogical indexで対応させる補間RBF DG node
- [BdRbfMultiOrientationFalloffWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfMultiOrientationFalloffWeightNode.cpp)
  - 複数orientation sourceの統合距離へ直接falloffを適用するDG node
- [BdRbfMultiPositionFalloffWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfMultiPositionFalloffWeightNode.cpp)
  - 複数position sourceの統合距離へ直接falloffを適用するDG node
- [BdRbfOrientationFalloffWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfOrientationFalloffWeightNode.cpp)
  - Quaternion全体を比較する独立orientation falloff DG node
- [BdRbfBendTwistFalloffWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfBendTwistFalloffWeightNode.cpp)
  - Bend/Twist別半径とBendOnly modeを持つfalloff DG node
- [BdRbfMultiBendTwistFalloffWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfMultiBendTwistFalloffWeightNode.cpp)
  - source別の軸・orderとBend/Twist weighted RMSを持つ複数source版falloff DG node
- [BdRbfPositionWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfPositionWeightNode.cpp)
  - 同一座標空間の3次元位置をEuclidean distanceで比較するRBF DG node
- [BdRbfPositionFalloffWeightNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfPositionFalloffWeightNode.cpp)
  - 共通半径とpose固有overrideを使う独立position falloff DG node
- [BdRbfPoseBlendNode.cpp](../plugins/bdUtilNodes/src/nodes/BdRbfPoseBlendNode.cpp)
  - separate multi weight / pose配列をlogical indexで対応させるTRS blend node
- [test_bd_rbf_orientation_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_orientation_weight.py)
  - kernel式、補間一致、Quaternion符号、invalid status、評価mode、NodeOperatorのテスト
- [test_bd_rbf_multi_orientation_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_multi_orientation_weight.py)
  - weighted RMS距離、source対応、invalid status、評価mode、nested multi APIのテスト
- [test_bd_rbf_multi_position_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_multi_position_weight.py)
  - weighted RMS position距離、補間solve、source対応、nested multi APIのテスト
- [test_bd_rbf_multi_orientation_falloff_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_multi_orientation_falloff_weight.py)
  - weighted RMS角度距離、plateau、pose半径override、評価cacheのテスト
- [test_bd_rbf_multi_position_falloff_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_multi_position_falloff_weight.py)
  - weighted RMS position距離、plateau、pose半径override、評価cacheのテスト
- [test_bd_rbf_orientation_falloff_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_orientation_falloff_weight.py)
  - Quaternion距離、plateau、pose固有半径、非正規化、評価modeのテスト
- [test_bd_rbf_bend_twist_falloff_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_bend_twist_falloff_weight.py)
  - Bend量・方向、Twist無視、最短角度差、別半径、評価modeのテスト
- [test_bd_rbf_position_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_position_weight.py)
  - Euclidean distance、距離単位、kernel式、親weight接続、評価modeのテスト
- [test_bd_rbf_position_falloff_weight.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_position_falloff_weight.py)
  - plateau、3種類のfalloff、pose固有半径、非正規化、評価modeのテスト
- [test_bd_rbf_pose_blend.py](../../../tests/maya/node/operator/node/dg/test_bd_rbf_pose_blend.py)
  - 親weight接続、TRS blend、最短回転、invalid status、評価mode、scene round-tripのテスト
- [BdQuatMultiplyMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdQuatMultiplyMultiNode.cpp)
  - sparse `inputQuat[]`をlogical index順に左畳み込みするQuaternion積
- [BendTwist.cpp](../plugins/bdUtilNodes/src/math/BendTwist.cpp)
  - swing–twist分解、2次元bend回転ベクトル、`bendRatio`、軸基準変換、特異点fallback
- [BdQuatDecomposeBendTwistNode.cpp](../plugins/bdUtilNodes/src/nodes/BdQuatDecomposeBendTwistNode.cpp) / [BdQuatComposeBendTwistNode.cpp](../plugins/bdUtilNodes/src/nodes/BdQuatComposeBendTwistNode.cpp)
  - Bend / Twistの意味成分をQuaternionと相互変換するDG node
- [BdQuatDecomposeTwistNode.cpp](../plugins/bdUtilNodes/src/nodes/BdQuatDecomposeTwistNode.cpp)
  - Bend計算を省き、Twist角度だけを返すDG node
- [BdEulerDecomposeTwistNode.cpp](../plugins/bdUtilNodes/src/nodes/BdEulerDecomposeTwistNode.cpp)
  - transformのrotateとrotateOrderを直接受け、Twist角度だけを返すEuler入力版DG node
- [BdEulerDecomposeBendTwistNode.cpp](../plugins/bdUtilNodes/src/nodes/BdEulerDecomposeBendTwistNode.cpp) / [BdEulerComposeBendTwistNode.cpp](../plugins/bdUtilNodes/src/nodes/BdEulerComposeBendTwistNode.cpp)
  - transformのrotateとrotateOrderを直接接続できるBend / Twist分解・合成DG node
- [BdEulerValueNode.cpp](../plugins/bdUtilNodes/src/nodes/BdEulerValueNode.cpp) / [BdQuatValueNode.cpp](../plugins/bdUtilNodes/src/nodes/BdQuatValueNode.cpp)
  - 連続Euler角 + rotate order、およびQuaternion生値を保存・中継するValue node
- [BdQuatChangeBasisNode.cpp](../plugins/bdUtilNodes/src/nodes/BdQuatChangeBasisNode.cpp)
  - Quaternionの回転軸を`ApplyAxis` / `RemoveAxis`の両方向へ基準変換するDG node
- [test_bd_quat_change_basis.py](../../../tests/maya/node/operator/node/dg/test_bd_quat_change_basis.py)
  - 標準node chain一致、非単位値、符号、往復、評価mode、scene round-tripのテスト
- [test_bd_rotation_value.py](../../../tests/maya/node/operator/node/dg/test_bd_rotation_value.py)
  - 連続角度、非単位Quaternion、標準node直結、評価mode、scene round-tripのテスト
- [test_bd_euler_bend_twist.py](../../../tests/maya/node/operator/node/dg/test_bd_euler_bend_twist.py)
  - 全rotate order、Quaternion版との一致、transform直結、評価mode、scene round-tripのテスト
- [test_bd_quat_bend_twist.py](../../../tests/maya/node/operator/node/dg/test_bd_quat_bend_twist.py)
  - factor順、Quaternion符号同一性、軸基準、特異点、無効入力、評価mode、scene round-tripのテスト
- [test_bd_quat_multiply_multi.py](../../../tests/maya/node/operator/node/dg/test_bd_quat_multiply_multi.py)
  - `quatProd`互換の積、非可換順序、非正規化値、標準node接続、評価mode、scene round-tripのテスト
- [test_bd_double_angle.py](../../../tests/maya/node/operator/node/dg/test_bd_double_angle.py)
  - angle型、連続値、周期境界、表示単位、`rotateX`接続、評価mode、scene round-tripのテスト
- [Angle.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Angle.h)
  - 半開区間Wrapと`[-π, π)`の最短角度差を共有するangle固有math helper
- [BdDblAWrapNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblAWrapNode.cpp) / [BdDblAShortestDeltaNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblAShortestDeltaNode.cpp) / [BdDblALerpShortestNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblALerpShortestNode.cpp)
  - 明示的な周期正規化、最短角度差、連続出力の最短経路補間
- [BdDblRatioDblANode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblRatioDblANode.cpp)
  - 360度defaultのbaseでangle同士のdimensionless比率を出力
- [DoubleLinear3Attribute.cpp](../plugins/bdUtilNodes/src/attributes/DoubleLinear3Attribute.cpp)
  - `doubleLinear` childを3つ持つnumeric compoundの作成
- [BdDblLAddNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblLAddNode.cpp) / [BdDblL3AddNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblL3AddNode.cpp)
  - scalar / component-wise linear unit加算の基本実装
- [BdDblLMultiplyNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblLMultiplyNode.cpp) / [BdDblL3MultiplyNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblL3MultiplyNode.cpp)
  - linear `input`とdimensionless `factor`によるmixed-type乗算
- [BdDblLDivideMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblLDivideMultiNode.cpp) / [BdDblL3DivideMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblL3DivideMultiNode.cpp)
  - 単一のlinear `input`をsparse `factor[]`で畳み込む安全除算
- [BdDblRatioDblLNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblRatioDblLNode.cpp) / [BdDbl3RatioDblL3Node.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3RatioDblL3Node.cpp)
  - `input / base`で距離同士のdimensionless比率を出力するscalar / 3成分実装
- [BdDblLRightTriangleNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblLRightTriangleNode.cpp)
  - `solveFor`で計算対象を選び、直角三角形の残りの1辺と成立状態を返す実装
- [TypedAnyAttribute.cpp](../plugins/bdUtilNodes/src/attributes/TypedAnyAttribute.cpp)
  - Mayaの`choice` nodeと同じtyped-any payload / output attributeの作成
- [BdAnyConditionDblLNode.cpp](../plugins/bdUtilNodes/src/nodes/BdAnyConditionDblLNode.cpp) / [BdAnyConditionDblLMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdAnyConditionDblLMultiNode.cpp)
  - scalar `doubleLinear`比較とtyped-any値選択の実装
- [test_bd_double_linear.py](../../../tests/maya/node/operator/node/dg/test_bd_double_linear.py)
  - 36 node typeの登録、演算、単位切替、translate接続、scene round-tripのテスト
- [test_bd_double_linear_factor.py](../../../tests/maya/node/operator/node/dg/test_bd_double_linear_factor.py)
  - mixed-type Multiply / Divide 8種の型、空factor、epsilon、単位、接続、dirtyのテスト
- [test_bd_ratio.py](../../../tests/maya/node/operator/node/dg/test_bd_ratio.py)
  - Ratio 2種の型、安全除算、表示単位、translate-to-scale接続、dirtyのテスト
- [test_bd_right_triangle.py](../../../tests/maya/node/operator/node/dg/test_bd_right_triangle.py)
  - Right Triangleの3計算モード、無効入力、数値安定性、単位、dirtyのテスト
- [BdDbl3MultiplyNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3MultiplyNode.cpp)
  - 固定2入力の compound attribute と `compute()`
- [BdDbl3MultiplyMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3MultiplyMultiNode.cpp)
  - sparse な multi attribute の走査
- [BdDblMultiplyNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblMultiplyNode.cpp)
  - 固定2入力の scalar attribute と `compute()`
- [BdDblMultiplyMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblMultiplyMultiNode.cpp)
  - scalar の sparse multi attribute と単位元
- [BdDbl3AddNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3AddNode.cpp)
  - 固定2入力の double3 加算と compound dirty
- [BdDbl3AddMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3AddMultiNode.cpp)
  - double3 加算の sparse multi attribute と加法単位元
- [BdDblAddNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblAddNode.cpp)
  - 固定2入力の scalar 加算
- [BdDblAddMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblAddMultiNode.cpp)
  - scalar 加算の sparse multi attribute と加法単位元
- [BdDbl3SubtractNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3SubtractNode.cpp)
  - 固定2入力の double3 減算と compound dirty
- [BdDbl3SubtractMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3SubtractMultiNode.cpp)
  - logical index 順で畳み込む double3 配列減算
- [BdDblSubtractNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblSubtractNode.cpp)
  - 固定2入力の scalar 減算
- [BdDblSubtractMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblSubtractMultiNode.cpp)
  - logical index 順で畳み込む scalar 配列減算
- [SafeDivision.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/SafeDivision.h)
  - 全演算ノードで共有する除数epsilonと安全除算
- [BdDbl3DivideNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3DivideNode.cpp)
  - 固定2入力の component-wise double3 安全除算
- [BdDbl3DivideMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3DivideMultiNode.cpp)
  - logical index 順で畳み込む double3 配列安全除算
- [BdDblDivideNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblDivideNode.cpp)
  - 固定2入力の scalar 安全除算
- [BdDblDivideMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblDivideMultiNode.cpp)
  - logical index 順で畳み込む scalar 配列安全除算
- [SafePower.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/SafePower.h)
  - 負指数の場合だけ底へ安全除算のepsilonを適用する累乗
- [BdDbl3PowerNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3PowerNode.cpp)
  - 固定2入力の component-wise double3 累乗
- [BdDbl3PowerMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3PowerMultiNode.cpp)
  - logical index 順で左畳み込みする double3 配列累乗
- [BdDblPowerNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblPowerNode.cpp)
  - 固定2入力の scalar 累乗
- [BdDblPowerMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblPowerMultiNode.cpp)
  - logical index 順で左畳み込みする scalar 配列累乗
- [BdDblValueNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblValueNode.cpp)
  - 計算を持たず、保存・編集・双方向接続できる scalar value
- [BdDbl3ValueNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3ValueNode.cpp)
  - 計算を持たず、親子plugを保存・編集・双方向接続できる double3 value
- [Lerp.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Lerp.h)
  - `0`から`1`へclampした線形補間の共有実装
- [BdDbl3LerpNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3LerpNode.cpp)
  - scalar weightによるcomponent-wise double3線形補間
- [BdDblLerpNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblLerpNode.cpp)
  - scalarの線形補間
- [BdDbl3WeightedSumMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3WeightedSumMultiNode.cpp)
  - value/weight compound配列によるdouble3加重和
- [BdDblWeightedSumMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblWeightedSumMultiNode.cpp)
  - value/weight compound配列によるscalar加重和
- [MinMax.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/MinMax.h)
  - NaN伝播、無限値、符号付きゼロを含む最小値・最大値の共有比較規則
- [BdDbl3MinNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3MinNode.cpp) / [BdDbl3MinMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3MinMultiNode.cpp)
  - component-wiseなdouble3最小値と、空入力を明示したsparse配列版
- [BdDblMinNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblMinNode.cpp) / [BdDblMinMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblMinMultiNode.cpp)
  - scalar最小値の固定2入力版と配列版
- [BdDbl3MaxNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3MaxNode.cpp) / [BdDbl3MaxMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3MaxMultiNode.cpp)
  - component-wiseなdouble3最大値と、空入力を明示したsparse配列版
- [BdDblMaxNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblMaxNode.cpp) / [BdDblMaxMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblMaxMultiNode.cpp)
  - scalar最大値の固定2入力版と配列版
- [Clamp.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Clamp.h)
  - 逆転した上下限を正規化し、Minimum / Maximumの比較規則を再利用するclamp
- [BdDbl3ClampNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3ClampNode.cpp)
  - component-wiseなdouble3 clampとcompound dirty
- [BdDblClampNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblClampNode.cpp)
  - scalar clamp
- [MapRange.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/MapRange.h)
  - 方向付きSource / Target範囲、Clamp切替、Source幅0を扱う共有変換
- [BdDbl3MapRangeNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3MapRangeNode.cpp)
  - component-wiseなdouble3 Map Rangeとcompound dirty
- [BdDblMapRangeNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblMapRangeNode.cpp)
  - scalar Map Range
- [Absolute.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Absolute.h)
  - `std::fabs()`によるscalar / component-wise Absoluteの共有実装
- [BdDbl3AbsNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3AbsNode.cpp)
  - component-wiseなdouble3 Absoluteとcompound dirty
- [BdDblAbsNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblAbsNode.cpp)
  - scalar Absolute
- [Negate.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Negate.h)
  - 単項マイナスによるscalar / component-wise Negateの共有実装
- [BdDbl3NegateNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3NegateNode.cpp)
  - component-wiseなdouble3 Negateとcompound dirty
- [BdDblNegateNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblNegateNode.cpp)
  - scalar Negate
- [Condition Nodes](condition.md)
  - 型付きscalar比較、typed-any値選択、logical index順の`case[]` / `extra[]`の共通仕様
- [Comparison.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Comparison.h)
  - 6つのCondition nodeで共有する6種類の比較演算
- [Logic.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Logic.h) / [ConditionExtra.h](../plugins/bdUtilNodes/include/bdUtilNodes/nodes/ConditionExtra.h)
  - `And` / `Or`の論理結合とsparse `extra[]`のlogical index順評価
- [BdAnyConditionDblMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdAnyConditionDblMultiNode.cpp)
  - scalar `double`条件、nested `case[].extra[]`、typed-any値のsparse case配列
- [BdAnyConditionDblLMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdAnyConditionDblLMultiNode.cpp)
  - scalar `doubleLinear`条件、nested `case[].extra[]`、typed-any値のsparse case配列
- [BdConditionDblExtraComposeNode.cpp](../plugins/bdUtilNodes/src/nodes/BdConditionDblExtraComposeNode.cpp) / [BdConditionDblLExtraComposeNode.cpp](../plugins/bdUtilNodes/src/nodes/BdConditionDblLExtraComposeNode.cpp)
  - `extra[index]`へ親plug接続する1要素分のcompound出力
- [BdConditionDblCaseComposeNode.cpp](../plugins/bdUtilNodes/src/nodes/BdConditionDblCaseComposeNode.cpp) / [BdConditionDblLCaseComposeNode.cpp](../plugins/bdUtilNodes/src/nodes/BdConditionDblLCaseComposeNode.cpp)
  - nested `extra[]`とtyped-any valueを含む`case[index]`用compound出力
- [Average Nodes](average.md)
  - 固定2入力 / 配列、空入力、logical index順、単純合計方式の共通仕様
- [Average.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/Average.h)
  - 固定2入力版で共有する算術平均
- [BdDbl3AverageNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3AverageNode.cpp) / [BdDbl3AverageMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3AverageMultiNode.cpp)
  - component-wiseなdouble3平均の固定2入力版とsparse配列版
- [BdDblAverageNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblAverageNode.cpp) / [BdDblAverageMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblAverageMultiNode.cpp)
  - scalar平均の固定2入力版とsparse配列版
- [Weighted Average Nodes](weighted-average.md)
  - value / weight配列、exact zero判定、負のweight、zero weightの共通仕様
- [WeightedAverage.h](../plugins/bdUtilNodes/include/bdUtilNodes/math/WeightedAverage.h)
  - weighted sumをweight合計で正規化し、合計0をzeroへ変換する共有実装
- [BdDbl3WeightedAverageMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDbl3WeightedAverageMultiNode.cpp)
  - scalar weightを使うcomponent-wiseなdouble3加重平均
- [BdDblWeightedAverageMultiNode.cpp](../plugins/bdUtilNodes/src/nodes/BdDblWeightedAverageMultiNode.cpp)
  - scalarのsparse配列加重平均
- [test_bd_dbl3_multiply.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_multiply.py)
  - double3 ノードの計算、dirty、接続、scene round-trip のテスト
- [test_bd_dbl_multiply.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_multiply.py)
  - double ノードの計算、dirty、接続、scene round-trip のテスト
- [test_bd_dbl3_add.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_add.py)
  - double3 加算ノードの計算、dirty、接続、scene round-trip のテスト
- [test_bd_dbl_add.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_add.py)
  - double 加算ノードの計算、dirty、接続、scene round-trip のテスト
- [test_bd_dbl3_subtract.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_subtract.py)
  - double3 減算ノードの順序、dirty、接続、scene round-trip のテスト
- [test_bd_dbl_subtract.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_subtract.py)
  - double 減算ノードの順序、dirty、接続、scene round-trip のテスト
- [test_bd_dbl3_divide.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_divide.py)
  - double3 安全除算ノードのepsilon、順序、dirty、scene round-trip のテスト
- [test_bd_dbl_divide.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_divide.py)
  - double 安全除算ノードのepsilon、順序、dirty、scene round-trip のテスト
- [test_bd_dbl3_power.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_power.py)
  - double3 累乗ノードのepsilon、順序、dirty、scene round-trip のテスト
- [test_bd_dbl_power.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_power.py)
  - double 累乗ノードのepsilon、定義域、順序、dirty、scene round-trip のテスト
- [test_bd_dbl3_value.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_value.py)
  - double3 valueの親子plug、双方向接続、dirty、scene round-tripのテスト
- [test_bd_dbl_value.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_value.py)
  - double valueの保存、双方向接続、keyframe、dirty、scene round-tripのテスト
- [test_bd_dbl3_lerp.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_lerp.py)
  - double3線形補間、接続値clamp、dirtyのテスト
- [test_bd_dbl_lerp.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_lerp.py)
  - scalar線形補間、接続値clamp、dirtyのテスト
- [test_bd_dbl3_weighted_sum.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_weighted_sum.py)
  - double3加重和、compound配列、dirtyのテスト
- [test_bd_dbl_weighted_sum.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_weighted_sum.py)
  - scalar加重和、compound配列、dirtyのテスト
- [test_bd_dbl3_min_max.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_min_max.py)
  - double3最小値・最大値の境界値、compound dirty、接続、scene round-tripのテスト
- [test_bd_dbl_min_max.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_min_max.py)
  - scalar最小値・最大値の境界値、sparse配列、接続、scene round-tripのテスト
- [test_bd_dbl3_clamp.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_clamp.py)
  - double3 clampの逆転境界、非有限値、compound dirty、接続、scene round-tripのテスト
- [test_bd_dbl_clamp.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_clamp.py)
  - scalar clampの逆転境界、非有限値、評価モード、接続、scene round-tripのテスト
- [test_bd_dbl3_map_range.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_map_range.py)
  - double3 Map Rangeの方向、Source幅0、compound dirty、接続、scene round-tripのテスト
- [test_bd_dbl_map_range.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_map_range.py)
  - scalar Map RangeのClamp切替、外挿、非有限値、評価モード、scene round-tripのテスト
- [test_bd_dbl3_abs.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_abs.py)
  - double3 Absoluteの非有限値、符号付きzero、compound dirty、scene round-tripのテスト
- [test_bd_dbl_abs.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_abs.py)
  - scalar Absoluteの正負値、非有限値、評価モード、接続、scene round-tripのテスト
- [test_bd_dbl3_negate.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl3_negate.py)
  - double3 Negateの非有限値、符号付きzero、compound dirty、scene round-tripのテスト
- [test_bd_dbl_negate.py](../../../tests/maya/node/operator/node/dg/test_bd_dbl_negate.py)
  - scalar Negateの正負値、非有限値、評価モード、接続、scene round-tripのテスト
- [test_bd_condition.py](../../../tests/maya/node/operator/node/dg/test_bd_condition.py)
  - 6つのCondition nodeの比較、typed-any payload、case / extra順序、nested multi、dirty、接続、scene round-tripのテスト
- [test_bd_condition_compose.py](../../../tests/maya/node/operator/node/dg/test_bd_condition_compose.py)
  - 6つのCompose nodeの親compound接続、sparse extra、typed-any payload、dirty、型、scene round-tripのテスト
- [test_bd_average.py](../../../tests/maya/node/operator/node/dg/test_bd_average.py)
  - 4つのAverage nodeの固定入力、sparse配列、logical index順、非有限値、dirty、接続、scene round-tripのテスト
- [test_bd_weighted_average.py](../../../tests/maya/node/operator/node/dg/test_bd_weighted_average.py)
  - 2つのWeighted Average nodeの正規化、weight境界、sparse配列、logical index順、非有限値、dirty、接続、scene round-tripのテスト

## Core Principles

- 入力と出力の依存関係を明示し、Maya の dirty 伝搬に推測させない。
- `compute()` は data block の入力から data block の出力を決める純粋な処理にする。
- `kParallel` は速度指定ではなく、thread safety の保証として扱う。
- background evaluation では current context と normal context を同一視しない。
- node type、`MTypeId`、attribute、計算仕様は scene file の互換性に影響するため、
  [v1.0.0 未満の互換性方針](node-basics.md#compatibility-policy-before-v100)に従って変更する。
- 一度公開した `MTypeId` は変更・再利用しない。
- Maya の実行モードごとの差異は、実際の Maya でテストする。
- 性能は Release build と現実的な DG で計測してから最適化する。
