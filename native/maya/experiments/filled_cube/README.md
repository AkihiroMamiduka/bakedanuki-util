# 塗りつぶし Cube の描画比較

現行の配布版では `bdCtrlShp_Cube` と `bdCtrlShp_DeformableCube` の `drawStyle` に `Fill` を指定します。以下の旧 L・F・SimpleCube の型名と操作例は、公開登録を終了する前の計測を記録しています。旧型との比較を再現する場合は `8ab066b1` の配布 DLL を使います。[現行の公開型と作成例](../../../../bakedanuki/bakedanuki-util/README.md#コントローラー用-cube)

`bdCtrlShpF_Cube` と `bdCtrlShpF_DeformableCube` の最小形状は各軸 ±0.5 cm、8頂点・12三角形です。面は不透明で、Maya の表示色を使います。線版と同じ8頂点と面の対角線を使います。

当時の配布版では、通常型に Geometry、Deformable 型に SubScene を採用しました。Deformable 型は `deformMatrix`（`dm`）で8頂点をローカル空間から変形します。「配布 F SubScene」と記した過去の測定には、通常型も SubScene に登録していた開発時の DLL を使いました。[通常型の採用判断](#fixed-fill-decision)

## 速度比較用の SimpleCube

`bdCtrlShpF_SimpleCube` は固定型の Geometry 描画、`bdCtrlShpF_DeformableSimpleCube` は `deformMatrix` を持つ SubScene 描画の比較基準です。どちらも各軸 ±0.5 cm の不透明な6面です。変形型は行列の再利用と未接続時の境界計算の高速化を含みます。比較用の2種は独立した型として同じ `bdUtilNodes.mll` に登録し、既存の F 版2種に属性を追加するときは比較用の属性と描画経路を固定します。

同じ DLL で、固定型の2種は親を動かす再生を、変形型の2種は行列未接続と全個体を変形させる再生を比較します。各条件で Cached Playback の OFF と充填済み ON を計測し、代表フレームの画素と実描画数を照合します。2回目は `-Reverse` で型とキャッシュ条件の順序を反転させます。

```powershell
$product = "bakedanuki/bakedanuki-util/plug-ins/maya2025/bdUtilNodes.mll"
.\native\maya\experiments\filled_cube\study.ps1 -PluginPath $product -Phase SimpleGate -OutputDirectory build/f_simple_cube/gate
.\native\maya\experiments\filled_cube\study.ps1 -PluginPath $product -Phase SimpleComparison -Counts 1000 -OutputDirectory build/f_simple_cube/forward
.\native\maya\experiments\filled_cube\study.ps1 -PluginPath $product -Phase SimpleComparison -Counts 1000 -Reverse -OutputDirectory build/f_simple_cube/reverse
```

`SimpleGate` は4種の登録、描画、選択、境界と、DLL のアンロード・再ロードを確認します。標準 F 版では、静的編集から既定形状への復帰、Wide の開口・外周線・閉じた面、Part 11種、Wide と立体 Part の併用、Fin の両面と幅 0、補助線の選択、変形時の面と補助線の追従も検査します。別の Maya バージョンを確認する場合は、対応する DLL と `-MayaVersion` を指定します。

配布版の検証では、対応する Maya バージョンの通常の配布先にある DLL を `-PluginPath` に指定します。Maya は指定されたパスから DLL を読み込み、出力先のコピーは計測記録として保存します。専用プロファイルの信頼場所は既存の手順で確認します。[ユーザーによる信頼場所のレビュー](../fixed_cube/README.md#ユーザーによる信頼場所のレビュー)

初回の比較は Maya 2025.3.3、OpenGL、GeForce GTX 1660 SUPER で、Channel Box / Layer Editor を非表示にして行いました。同一 DLL から各型を1,000個ずつ別シーンに作成し、72フレームの再生を各条件5試行しました。各試行は71回描画し、対応する型の代表フレームの画素は一致しました。表の値は、比較用の型の中央値から対応する現行型の中央値を引いた差です。

| 再生条件 | 正順 OFF／充填済み（ms／実描画） | 逆順 OFF／充填済み（ms／実描画） |
| --- | ---: | ---: |
| 固定型の親を動かす | −0.49／−0.96 | +0.60／−0.60 |
| 変形型の行列が未接続 | −0.31／+0.04 | +0.20／+0.85 |
| 変形型1,000個の行列が変化 | +0.03／+0.40 | +0.06／+0.08 |

計測記録は `build/f_simple_cube/timing_forward_clean` と `build/f_simple_cube/timing_reverse` に保存しました。

固定型のキャッシュ充填済みだけを、48フレーム・各5試行で交互に再測定しました。画素が一致した組の中央値の差は、起動順と計測順を変えると −0.42～+0.58 ms／実描画で、比較用の型が短くなる傾向は再現しませんでした。逆順の4シーン目では現行の `bdCtrlShpF_Cube` の面1個分が背景色になりました。この組は速度判定から除きました。既知の Geometry の表示欠落と同様の症状で、発生の仕組みは今回の比較からは分かりません。計測記録は `build/f_simple_cube/fixed_repeat_abab` と `build/f_simple_cube/fixed_repeat_baba` に保存しました。

## 標準 F 版への静的形状属性の追加

標準 F 版2種は、静的属性を編集した世代の面、線、境界をキャッシュします。親 transform や `deformMatrix` の再生には同じ形状を再利用します。既定形状は SimpleCube 2種と同じ8頂点・12三角形を使います。通常型は Geometry の面項目、変形型は SubScene の面項目1個で描画します。補助線の描画項目は必要な形状で作ります。

Maya 2025.3.3 で最初の正順試行を行った際は、標準通常型1,000個の再生計測を終え、同じ Maya で次の `bdCtrlShpF_SimpleCube` 1,000個のシーンを初めて描画する `refresh` で異常終了しました。この試行のログは `build/f_shape_adjustment/timing_forward2025` にあります。

障害後、変形型だけを通常の配布 DLL から起動する再試行では、計測パネル内で対象ビューをアクティブにできました。Windows の前面判定は異常終了した Maya の PID を返し続け、計測スクリプトは再生を始める前に終了しました。次の起動もウィンドウのアクティブ化で止まり、起動スクリプトの制限時間で終了しました。中断時の記録は `build/f_shape_adjustment/isolated_timing/production2025` にあります。

### 通常の配布 DLL での再計測

すべての Maya を終了してから、通常配布先の `bdUtilNodes.mll` を使い、Maya 2025.3.3、OpenGL、GeForce GTX 1660 SUPER で再計測しました。既定形状を各型1,000個、Channel Box / Layer Editor を閉じた状態で比較しました。通常型はシーン切り替え時の異常終了を避けるため、型ごとに別の Maya を起動しました。変形型は一度の起動で両型を順に計測しました。正順と逆順で、型の順と Cached Playback の計測順を反転しました。

各条件は72フレームを5試行し、各試行で71回の実描画を確認しました。対応するフレーム2・36・72の画素とビューポート寸法は全組で一致し、6回の Maya 起動はすべて正常終了しました。表は標準 F 版の中央値から SimpleCube の中央値を引いた値です。正の値は標準型の処理時間が長いことを示します。

| 再生条件 | 正順 OFF／充填済み（ms／実描画） | 逆順 OFF／充填済み（ms／実描画） |
| --- | ---: | ---: |
| 通常型の親を動かす | +0.16／−0.27 | −0.02／−0.29 |
| 変形型の行列が未接続 | −0.27／+0.08 | +0.14／−0.61 |
| 変形型1,000個の行列が変化 | +0.01／+0.41 | +0.03／−0.07 |

全行列を動かした再生のキャッシュ OFF は、両順とも約15.8 ms／実描画で、型による差は +0.01～+0.03 ms でした。今回の条件では、静的形状属性の追加による一貫した再生速度の低下は観測されませんでした。各試行と集計の `comparison.json` は `build/f_shape_adjustment/isolated_timing/retest2025` と `build/f_shape_adjustment/isolated_timing/retest2025_reverse` にあります。

## F 版の前面表示と透明度

標準 F 版2種の `drawOnTop` と `transparency` は形状と独立した表示入力です。追加後も、未接続・既定値では不透明の面項目と従来の形状バッファを使います。半透明面は、Viewport 2.0 の前面・背面分割描画で同じ表面を二重に合成しないよう背面パスを抑制します。これにより、同じ背景で前面表示の切り替えと物理的な奥行きの変更を比べたときも、対応する面の画素が一致します。

Maya 2025・2026・2027 の OpenGL では、遮蔽物がある場合の面と補助線、透明度 `0`・`0.25`・`0.5`・`0.75`・`1`、最前面表示との併用、Fin の両側、完全透明時のクリック選択を各289項目で検証しました。Fin と本体の異なる位置を比べるときは RGB 各成分1階調の差を許容しました。キー・外部接続の再生では、Cached Playback の OFF と充填済みで各フレームの画素が基準と一致しました。

既定値の再生は、変更前の `33454811`、`drawOnTop` のみを追加した版、2属性を追加した版の順で計測し、逆順を別に実行しました。すべて通常配布先の DLL を使い、各型1,000個を別々に起動しました。表示入力は未接続、Channel Box / Layer Editor は非表示、各条件72フレームを5試行です。すべての比較で代表フレームの画像と71回の実描画が一致しました。

| 再生条件 | `drawOnTop` のみ 正順 OFF／充填済み | `drawOnTop` のみ 逆順 OFF／充填済み | 2属性 正順 OFF／充填済み | 2属性 逆順 OFF／充填済み |
| --- | ---: | ---: | ---: | ---: |
| 通常型の親を動かす | −0.09／−0.35 | −0.09／+0.38 | −0.41／−0.25 | −0.22／−0.25 |
| 変形型の行列が未接続 | +0.10／−0.49 | −0.22／−0.29 | +0.85／−0.61 | −0.03／+0.05 |
| 変形型1,000個の行列が変化 | −0.51／−0.72 | −0.22／−0.32 | +0.09／+0.06 | −0.17／−0.12 |

値は追加後から `33454811` を引いた差で、単位は ms／実描画です。全行列を動かした2属性の版は、追加前との差が −0.17～+0.09 ms でした。`drawOnTop` のみの版と比べると、同じ条件の2属性版は正順で +0.59／+0.78 ms、逆順で +0.05／+0.20 ms でした。初回の行列未接続・キャッシュ OFF の +0.85 ms は逆順では再現しませんでした。各試行、ログ、集計の `comparison.json` は `build/f_cube_draw_2025` にあります。

## 統合 Cube の試作

`bdCtrlShp_Cube` は Geometry、`bdCtrlShp_DeformableCube` は SubScene です。どちらも `drawStyle`（`dst`）を Channel Box から `Line`（既定値）と `Fill` の間で切り替えられます。`drawWidth` は `Line` に適用し、`Fill` は従来の面と補助線を使います。静的な形状と描画リソースは、そのとき表示するスタイルに応じて用意します。試作時は L・F 4種を同じプラグインから作成して照合しました。

描画検証では既定形状と静的属性を変更した形状を対象にします。対応する L・F のノードを同じ transform に置き、Shaded でスタイル切り替え直後の画素と境界、Undo／Redo、親の非表示・再表示を照合します。クリック選択は Shaded と Wireframe で確認します。半透明の追加形状を重ねたシーンで比較用の F 版を初めて表示したときは、再表示時と一部の RGB が異なりました。この形状の基準画像は従来 F 版を一度非表示にしてから再表示して取得しました。

再生比較では通常配布先に置いた `5482b816` の DLL と統合ノードを含む DLL を、それぞれ別の Maya から読み込みました。Maya 2025.3.3、OpenGL、GeForce GTX 1660 SUPER で、Channel Box / Layer Editor を閉じ、既定形状を1,000個表示します。全個体を `Line` または `Fill` にした構成と、半数ずつを混在させた構成を調べます。通常型は親 transform を動かし、変形型は `deformMatrix` 未接続で親を動かす条件と、1,000個すべての行列が変化する条件を比べます。Cached Playback は OFF と充填済みで各72フレームを5試行し、代表フレームの画素と71回の実描画を照合します。

`probe.py` に渡す実行メタデータで `cube_style` を `Line`、`Fill`、`Mixed` から選択します。ベンチマークでは `timing` と `simple_comparison` を有効にし、`types` に比較対象の型を1つ指定します。従来型の `Mixed` では `types` に対応する L 版を指定すると500個の F 版も生成します。描画検証では `gate` と `unified_gate` を有効にして、`types` に統合型2種を指定します。起動や通常配布先の指定は [Maya の検証プロファイル](../fixed_cube/README.md#ユーザーによる信頼場所のレビュー) に従います。

### 再生結果

以下は統合型から `5482b816` の同じ描画スタイルの中央値を引いた差です。負の値は統合型の処理時間が短いことを示します。通常型の Fill と混在は既定 Line 経路の見直し後の再計測、変形型は見直し前の計測です。変形型の描画コードはこの見直しで変更していません。

| 1,000個の再生条件 | Cache OFF（ms／実描画） | 充填済み（ms／実描画） |
| --- | ---: | ---: |
| 通常型・Fill | −3.03 | −2.70 |
| 通常型・Line／Fill 混在 | −1.17 | −1.33 |
| 変形型・Fill、行列未接続 | −3.67 | −3.70 |
| 変形型・Fill、全行列が変化 | −2.70 | −2.80 |
| 変形型・Line／Fill 混在、行列未接続 | −2.17 | −2.07 |
| 変形型・Line／Fill 混在、全行列が変化 | −1.83 | −1.29 |

通常型の `Line` は、最初の Cache OFF 比較で正順 +0.44 ms、逆順 +0.27 ms でした。既定の `Line` でスタイル状態を書き込む処理と Fill 描画項目の検索を省くと、再計測は正順 +0.14 ms、逆順 −0.05 ms でした。充填済みは正順 +0.00 ms、逆順 −0.45 ms でした。見直し後の同じ DLL から作成した従来 L 型と比較する追加1組では、Cache OFF が −0.15 ms、充填済みは −0.05 ms でした。

変形型の `Line` は、行列未接続・Cache OFF で正順 +0.43 ms、逆順 +0.02 ms でした。全行列が変化する条件の差は −0.25～+0.07 ms でした。`Line` の全条件を通じて一貫する遅延は見られず、`Fill` と混在では全比較で短くなりました。比較した全条件で、ビューポート寸法、代表フレームの画素と実描画数は一致しました。

試行と集計の `comparison.json` は `build/unified_cube_2025` にあります。見直し後の描画検証は Maya 2025・2026・2027 の通常配布先の DLL で各72項目が通過しました。結果は同じディレクトリの `prototype_gate-tuned`、`prototype_gate-tuned-2026`、`prototype_gate-tuned-2027` に保存しました。

### 一括再表示の追加確認

Maya 2025 の専用パネルで、通常型を Line 500個と Fill 500個に分け、共通親を隠して戻しました。最初の試行では再表示後に読み取った画像1枚から、Line の輪郭1個分の36画素が欠けました。この試行は Windows の提示画面を記録していません。後続の統合型の2回の再表示では、復帰直後と次の描画の計4枚で、提示画面・パネルの描画完了時・後からの読み取りが全表示の基準と一致しました。この起動は2回目の非表示直後に提示画面が全表示のままだったため、非表示の検証で終了コード1を返しました。

親を隠して0.5秒間イベント処理した別の試行では、統合型と同じ DLL 内の従来 L・F 混在型で、いずれも復帰後のパネル画像5枚が全表示の基準に一致しました。その5枚を取得した時点では、両型の Windows 提示画面が全体を隠した画像のままでした。両起動とも画像の照合で試験を停止し、Maya の異常終了はありませんでした。最初の輪郭1個の欠落が提示画面でも起きたかは未確認です。記録は `build/unified_cube_2025` の `tuned_visibility-Mixed-Cube`、`tuned_presented_live-Mixed-Cube`、`tuned_presented_idle_half-Mixed-Cube`、`legacy_presented_idle_half-Mixed-Cube` にあります。

## 旧型の公開登録を終了した後の比較

Cube 2種は各自の属性を登録し、線・面で使う描画処理を共用します。統合前の L・F・SimpleCube の6型は、配布版の登録を終了しました。速度比較では旧型を含む `8ab066b1` の DLL と変更後の DLL から、それぞれ同じ統合型を作成します。

旧型を含む配布 DLL で `unified_gate` を実行し、統合型と旧型の描画を照合した `results.json` を保存できます。変更後の DLL で同じ Gate を実行する場合は、実行メタデータの `unified_reference_results` にそのファイルのパスを指定します。既定形状と調整済み形状の切り替え直後の画像・境界を保存値に照合し、クリック選択、Undo／Redo、非表示中の切り替えも確認します。

再生比較は旧型を含む DLL と変更後の DLL を各起動前に Maya の通常の配布先へ配置し、対応する Maya を別々に起動します。メタデータの `types` は両 DLL で同じ統合型を指定し、`cube_style` を `Line`、`Fill`、`Mixed` の間で変えます。

Maya 2025.3.3 の OpenGL で各型1,000個を表示し、Channel Box を閉じて各条件を72フレームずつ5試行しました。通常型は親 transform を再生し、変形型は入力未接続と全個体の入力行列が変化する再生を比較しました。正順の18条件、順序を反転した10条件、通常型の Fill の追加2条件で、代表フレームの画像と各試行の71回の実描画が一致しました。

時間差は変更後から `8ab066b1` を引いた値です。正順で通常型の既定 Line は Cache OFF で −0.83 ms、充填済みで −0.61 ms／実描画でした。変形型の行列未接続 Line は、Cache OFF で正順 +0.33 ms、逆順 −0.30 ms、充填済みで正順 −1.08 ms、逆順 +0.20 ms でした。通常型 Fill の Cache OFF の差は正順 +0.13 ms、逆順 +0.31 ms、追加試行 −0.37 ms です。充填済みでは同じ順に +0.78 ms、+0.25 ms、+0.21 ms でした。行列未接続の変形型 Fill は Cache OFF で +0.24 ms と +0.17 ms、充填済みでは +0.65 ms と −0.79 ms でした。

各起動と集計の `comparison.json` は `build/cube_gallery_2025` にあります。
Maya 2025・2026・2027 の通常配布先の DLL では、保存した基準との描画・選択・境界の照合が各72項目通過しました。結果は同じディレクトリの `distribution_gate_2025`、`distribution_gate_2026`、`distribution_gate_2027` にあります。

## 比較する条件

同じ研究 DLL が起動時の設定に応じて Geometry、SubScene、Draw のいずれかを登録します。DLL は配布プラグインと同じ2個のノード名・IDを使うため、各方式は `bdUtilNodes` をロードしていない別の Maya で実行します。

| 段階 | 固定する条件 | 比較するもの |
| --- | --- | --- |
| 固定形状 | 両型とも独自属性ゼロ、Wireframe・Shaded ともに不透明な面 | 親全体と単体の移動、親を動かす再生 |
| 行列変形 | Deformable に `deformMatrix` を1個追加、同じ基準頂点と面を使用 | 行列が未接続・接続して静止・一部または全個体が変形する再生、再生停止後の操作 |
| Wireframe の辺 | Shaded では通常の面を維持 | 4キーで12辺に切り替えるときの見た目と選択、Shaded と Wireframe のそれぞれの操作時間 |

`study.ps1` は線版の [GUI 起動スクリプト](../fixed_cube/launch.ps1) と専用の Maya プロファイルを使用します。`-Phase Gate` は面中央と外側のクリック、6面・鏡映・選択色・遮蔽などを検査します。`-Phase Fixed`、`-Phase Matrix`、`-Phase Edges` は計測用です。`-WireEdges` を付けた起動では4キーで辺に切り替えます。`-Phase Product` に配布 DLL のパスを渡すと、描画方式の登録と変形後の表示・選択・境界も検査します。行列追加前の配布 DLL を確認する場合は `-Matrix:$false` を付けます。

同じ Maya 版・ビューポート寸法・独立した transform と shape の数で比較します。ドラッグは Move マニピュレータに与えた入力当たり、再生は実際に描画したフレーム当たりの時間を記録し、Cached Playback の OFF と充填済み ON を分けます。画像、描画件数、入力・移動量を確認し、起動順を反転した結果と照合します。[線版での計測条件](../fixed_cube/README.md#拡張前後を比較する条件)

F 版への属性追加では、対応する L 版の高速化を確認し、同じ条件で使える処理は初回実装から取り入れます。描画方式に依存する処理は、F 版の描画項目に合わせて検証します。追加前と追加後で、属性が未使用のときと、入力が接続されて変化する再生の両方を比較します。

## Maya 2025 での実行例

リポジトリ直下の Developer PowerShell for VS 2022 で研究 DLL をビルドし、Geometry の表示を確認してから固定形状を計測します。各起動の結果は別のディレクトリに保存します。

```powershell
cmake -S native/maya/experiments/filled_cube -B build/filled_cube/research2025 -G "Visual Studio 17 2022" -A x64 -DMAYA_VERSION=2025
cmake --build build/filled_cube/research2025 --config Release --target bdFilledCubeResearch
$fillPlugin = "build/fixed_cube/maya2025/Release/bdFilledCubeResearch.mll"
.\native\maya\experiments\filled_cube\study.ps1 -PluginPath $fillPlugin -Backend Geometry -Phase Gate -OutputDirectory build/filled_cube/runs/gate_geometry
.\native\maya\experiments\filled_cube\study.ps1 -PluginPath $fillPlugin -Backend Geometry -Phase Fixed -OutputDirectory build/filled_cube/runs/fixed_geometry
.\native\maya\experiments\filled_cube\study.ps1 -PluginPath $fillPlugin -Backend Geometry -Phase Visibility -Counts 1000 -Trials 6 -OutputDirectory build/filled_cube/runs/visibility_geometry
```

`Visibility` は同じ Maya 起動の中で新規シーンを作り、指定個数の shape をすべて隠してから一括再表示します。両型を交互に6回ずつ検証し、空の画像と再表示後の画像を比較します。異常終了時は `visibility_progress.json` で最後の型、周回、空画像の取得と再表示のどの段階にいたかを確認できます。

複数の候補を比較するときは `compare.ps1` に対象を指定します。各候補を独立した Maya プロセスで順に計測し、後半は候補順とキャッシュ順を反転します。既定は72フレーム・5試行です。固定形状は1個と1,000個、行列とWireframeは1,000個を使います。`-Counts` で個数を変更できます。

```powershell
.\native\maya\experiments\filled_cube\compare.ps1 -Phase Fixed -Backend Geometry,SubScene,Draw -PluginPath $fillPlugin -OutputDirectory build/filled_cube/runs/fixed
.\native\maya\experiments\filled_cube\compare.ps1 -Phase Matrix -Backend Geometry,SubScene -PluginPath $fillPlugin -OutputDirectory build/filled_cube/runs/matrix
.\native\maya\experiments\filled_cube\compare.ps1 -Phase Wire -WireFamily Deformable -Backend SubScene -WireVariant Faces,Retain -PluginPath $fillPlugin -OutputDirectory build/filled_cube/runs/wire_deform
```

`Wire` は候補ごとに、Shaded、新規シーンでのWireframe、Wireframeを一度描いてから戻したShadedを比較します。3条件を同じ起動内で別シーンにし、次の起動では順序を逆にします。固定型では親・単体のドラッグと共通親の再生、変形型では全個体の行列を変える再生を計測します。再生は各条件でキャッシュOFF・充填済みONを確認します。`Faces` は全モードで面、`Retain` は辺を使うときに描画項目を追加して保持します。SubScene の `Replace` は面と辺の項目を入れ替える候補です。

各比較の `plan.json` に入力ファイル、DLL・ランナーの SHA256、試行数、起動順、タイムアウトを保存します。各プロセスの結果は子ディレクトリにあり、`completed.json` で終了コードを確認できます。`-PlanOnly` は計画を出力して終了します。既に片方向の計測があるときは `-Pass Reverse` で逆順分を追加できます。

```powershell
.\.venv-format\Scripts\python.exe native/maya/experiments/filled_cube/summarize.py build/filled_cube/runs/fixed build/filled_cube/fixed_summary.json --table
```

集計表の `forward_ms` と `reverse_ms` は、それぞれの独立起動内で得た試行中央値です。`match` は複数候補の両順序が揃い、保存した入力条件と比較対象の画像が一致したときに真となります。`--runs` に結果ディレクトリ名を並べると、別々に実行した試行から必要な組だけを集計できます。

## 通常型の線・面と Maya 標準形状の比較

`normal_cases_2025.json` には配布版の線・面、研究用の面 Geometry、完成した線版を基にした3候補、Maya 標準の Cube 形状の NURBS カーブと locator を登録しています。現在の `shipped_fill` は開発版 `bdUtilNodes` の通常型 F を Geometry で計測します。過去に同名のケースで取得した測定値の方式と DLL は、各起動に保存した `run_metadata.json` と `config.json` で確認できます。すべて同じ正投影の Shaded パネルに独立した1,000個の transform と shape を配置します。研究 DLL を別の場所でビルドしたときは、マニフェストのコピーで `plugin` のパスを指定します。

新規チェックアウトでは、リポジトリ直下の Developer PowerShell for VS 2022 で次を実行します。1回のビルドで、マニフェストが参照する `bdFilledCubeSerialGeometryStudy.mll` と `bdFilledCubeLineReferenceStudy.mll` が `build/fixed_cube/maya2025/Release` に揃います。後者の `Line` と `Triangles` は既定の8頂点、選択色、シェーダーを共有し、12辺と12三角形を比較します。`Cull` は三角形に F の片面カリングを適用します。初めて GUI を起動するチェックアウトでは専用プロファイルも用意します。[専用プロファイルの準備](../fixed_cube/README.md#ユーザーによる信頼場所のレビュー)

```powershell
$src = "native/maya/experiments/filled_cube"
$out = "build/filled_cube/normal_2025"
cmake -S $src -B $out -G "Visual Studio 17 2022" -A x64 -DMAYA_VERSION=2025 -DBD_FILLED_CUBE_ITEM_STUDY=ON -DFILLED_CUBE_BINARY_NAME=bdFilledCubeSerialGeometryStudy
cmake --build $out --config Release --target bdFilledCubeResearch bdFilledCubeLineReferenceStudy
```

`normal_world_matrix_2025.json` は上記の F Geometry と、面の統合を無効にして描画コンテキストのワールド行列で鏡映を判定する候補を比較します。専用のビルドディレクトリで `bdFilledCubeWorldMatrixStudy.mll` を作り、`Gate` で面の選択・鏡映・遮蔽を検査できます。

```powershell
$world = "build/filled_cube/normal_world_2025"
cmake -S $src -B $world -G "Visual Studio 17 2022" -A x64 -DMAYA_VERSION=2025 -DBD_FILLED_CUBE_GEOMETRY_WORLD_MATRIX=ON
cmake --build $world --config Release --target bdFilledCubeResearch
.\native\maya\experiments\filled_cube\study.ps1 -Backend Geometry -Phase Gate -PluginPath build/fixed_cube/maya2025/Release/bdFilledCubeWorldMatrixStudy.mll -OutputDirectory build/filled_cube/runs/normal_world_gate
```

| フェーズ | 実行内容 |
| --- | --- |
| `Visibility` | 毎試行、シーンとパネルを新規作成し、共通親を隠して一括再表示。 |
| `SameScene` | シーンとパネルの初回表示を1回記録し、同じ1,000個の非表示・再表示を反復。各回で初回の空画像・復元画像と一致することを確認。 |
| `Refresh` | 共通親または単体の移動と、対象パネルの強制再描画を合わせた ms/ステップ。移動・復元画像と実描画数を照合。 |
| `Timing` | 前面の Maya で親と単体の Move ドラッグを ms/入力、共通親の再生を ms/描画で計測。 |

`Visibility`、`SameScene`、`Refresh` は指定パネルの表示・アクティブ状態、実描画、画像を確認し、OS の前面状態を記録します。線候補と面候補は、正面を向く個体の面内画素で判別します。標準 locator の形状は3軸です。出力ディレクトリは起動ごとに新しい名前を指定します。

線の Cube で再表示時に輪郭が欠けたかを調べる場合は、`SameScene` のケースで `appearance` を `line`、`cadence` を `idle` または `rapid` に設定し、`inspect_reveal_frames` と `inspect_presented_pixels` をともに `true` にします。対象パネル自身の描画完了時（`postRender`）、操作から戻った後、Windows の実画面の3か所で画像を取得します。非表示時にも、対象群だけが消えた基準画像と実画面を照合します。実画面を基準画像で校正できなかった試行は `unobserved` と記録します。再表示後に実画面と描画完了時の画像が基準に一致し、後から読んだ画像だけが違う場合は `readback_differs` です。各フレームの判定と画像名は `reveal_frames/frame_*.json` にあります。通常の速度計測では両設定を省略します。[線版の画面とバッファの実測](../fixed_cube/visibility_frames.md#共通親で256個を戻した後の画面とカラーバッファ)

`Visibility` で要因を切り分けるには、マニフェストのコピーで同じノード・DLL のケースを複製し、それぞれに異なる `name` を付けます。次の2キーは JSON の真偽値です。一方を固定してもう一方だけを変え、`-Only` に両ケース名を指定します。

| ケースのキー | 比較する条件 |
| --- | --- |
| `consolidate_world` | `true` は VP2 の Consolidate World を有効、`false` は無効にします。省略時は Maya の設定を引き継ぎます。指定時は各新規シーンで形状作成前に適用し、初期値と再表示直前の実値を `scene_controls.jsonl` に保存します。 |
| `keep_panel` | `false` または省略時は新規シーンごとに研究ウィンドウと modelPanel を作成します。`true` は初回のウィンドウとパネルを維持し、新シーンのカメラを設定します。各回でパネル名・ウィジェットの同一性とカメラを検査します。 |

```powershell
$cases = "native/maya/experiments/filled_cube/normal_cases_2025.json"
.\native\maya\experiments\filled_cube\study_normal.ps1 -Cases $cases -Phase Visibility -Pass Forward -Trials 4 -OutputDirectory build/filled_cube/runs/normal_cold
.\native\maya\experiments\filled_cube\study_normal.ps1 -Cases $cases -Phase SameScene -Pass Forward -Trials 12 -OutputDirectory build/filled_cube/runs/normal_repeat
.\native\maya\experiments\filled_cube\study_normal.ps1 -Cases $cases -Phase Timing -Only shipped_line,shipped_fill -Pass Both -Trials 3 -OutputDirectory build/filled_cube/runs/normal_drag
.\native\maya\experiments\filled_cube\study_normal.ps1 -Cases $cases -Phase Refresh -Only shipped_line,shipped_fill -Pass Both -Frames 24 -Trials 3 -OutputDirectory build/filled_cube/runs/normal_refresh
.\.venv-format\Scripts\python.exe native/maya/experiments/filled_cube/summarize_normal.py build/filled_cube/runs/normal_cold build/filled_cube/runs/normal_repeat
```

`plan.json` に全起動と入力の SHA256、`completed.json` に起動別の状態、各起動の `attempts.jsonl` に試行の開始と終了を保存します。集計の `cold`、`initial`、`repeat` の2数は「完了数、開始数」の順です。詳細を得るには集計に `--json` を付けます。

## 描画と選択で確認した点

- Maya 2025 で1,000個をまとめて非表示から表示へ戻した際、Geometry の並列更新あり・面の統合なしの各候補で Maya が異常終了しました。直列更新は36シーン連続で成功しましたが、その後の別起動でも初回再表示で停止しました。シェーダーと選択状態を設定してから項目を追加する候補でも、通常型の10回目の再表示でアクセス違反が発生しました（`prep_cold_a`）。Maya 内部の直接原因は未特定です。SubScene では独立した2起動、両型各12回ずつの計48シーンで、非表示時に空になり、再表示時に Cube が映ることを確認しました（`sub_stress_a`、`sub_stress_b`）。
- 両型を SubScene に登録していた開発版を Maya 2025・2026・2027 の GUI でロードし、4キー・5キー表示、クリック選択、遮蔽、鏡映、表示モードの異なる2パネル、および新規シーンでのアンロード・再ロードを確認しました（`shipping_gate_2025`、`shipping_gate_2026`、`shipping_gate_2027`）。
- Geometry では初回の描画項目に対する `setBoundingBox()` が失敗する場合があります。この時点でもシェーダーを割り当てると VP2 が位置ストリームを要求します。境界は再設定できます。先に更新処理を終了した版は、表示を復元しても面を描けませんでした。
- 負スケール時は外側の画像に加えて、透視カメラを Cube の内側に置いて裏面が消えることを確認します。閉じた単色の Cube を外から見るだけでは、手前の面と奥の面の色が一致し、カリングの反転を検出できません。
- 12辺を描く SubScene 候補では、片方のパネルを Wireframe、もう片方を Shaded にします。各パネルの画像が正しくても、Wireframe を描いた直後に Shaded の面中央を最初のクリックで選択できない場合がありました。`enableUpdateForSelection()` を有効にした候補は、選択時にも対象パネルの描画項目を更新します。

## 独自属性ゼロの2型の実測と採用方式

当初は1,000個の一斉再表示を通過した SubScene を両型に実装しました。以下は採用方式を比較するために研究用 DLL で取得した速度です。Maya 2025.3.3、OpenGL、GeForce GTX 1660 SUPER、956×676 のパネルを使用しました。独立した1,000個の transform と shape を表示し、72回の Move 入力、または71フレームの実描画を計時しました。数値は各5試行の中央値を取り、正順・逆順の2起動で平均したものです。

| ノードと方式 | 共通親ドラッグ（ms/入力） | 単体ドラッグ（ms/入力） | 親を再生・Cache OFF（ms/描画） | 親を再生・充填済み（ms/描画） |
| --- | ---: | ---: | ---: | ---: |
| Cube・Geometry | 10.03 | 4.19 | 5.32 | 6.02 |
| Cube・SubScene | 19.63 | 16.07 | 9.09 | 9.91 |
| Cube・Draw | 74.06 | 68.36 | 42.73 | 43.26 |
| DeformableCube・Geometry | 9.74 | 4.44 | 5.07 | 5.75 |
| DeformableCube・SubScene | 19.00 | 16.49 | 9.37 | 9.84 |
| DeformableCube・Draw | 76.07 | 71.28 | 41.87 | 42.65 |

1個だけの単体ドラッグは両型・3方式とも約3.45～3.78 ms/入力でした。集計は入力・移動量、実描画数、比較対象の画像の一致を確認しています。Geometry と SubScene は同一 DLL（SHA256 先頭 `eca478a7`）、Draw は先に計測した DLL（`ea6604f3`）です。起動ごとの設定と結果は `build/filled_cube/runs/serial_static`、`baseline_draw_a`、`baseline_draw_b` に保存しました。

通常型 F だけを見ると、シーンに1個だけ置いた単体ドラッグは、正順で Geometry 3.49、SubScene 3.91 ms/入力、逆順でそれぞれ3.75、3.36 ms/入力でした。1個では起動順により順位が入れ替わり、1,000個を表示してそのうち1個を動かしたときは両方の順序で Geometry が速くなりました。表の「単体ドラッグ」は後者です。

## 通常型 Geometry の再調査（2026-12-04）

Maya 2025.3.3、OpenGL 4.6、GTX 1660 SUPER で通常型を比較しました。正順・逆順は独立した Maya 起動です。各試行の空画像と再表示画像を保存し、同じ見た目の実装同士では全画素を照合しました。L を基にした3候補は配布 L の属性を既定値で使用し、同じ研究 DLL 内で描画だけを切り替えます。F 候補と配布 F は独自属性ゼロです。表の「同一シーン」は初回の再表示を済ませた後の反復です。

| 比較対象 | 毎回新規シーン・パネル（正順／逆順、各14回） | 同一シーン・パネル（28回） |
| --- | --- | --- |
| 配布 L Geometry | 6回成功、7回目にアクセス違反／14回成功 | 11回成功、12回目に再表示中の異常終了 |
| 配布 F SubScene | 14／14回成功 | 28回成功 |
| 従来の属性ゼロ F Geometry | 14／14回成功 | 24回成功、25回目に1個が欠落 |
| L を基にした線 Geometry | 14／14回成功 | 未計測 |
| 同じ L を12三角形に変更 | 14／14回成功 | 25回成功、26回目に再表示中のアクセス違反 |
| さらに F のカリングを追加 | 14／14回成功 | 28回成功 |
| Maya 標準 NURBS の Cube／locator | どちらも14／14回成功 | カーブは28回成功、locator は未計測 |

配布 L の新規シーン7回目は、非表示時の画像を正常に保存した後、再表示の最初の refresh で停止しました。Maya のスタックに `OGSRender.dll!RenderItemListIterator::item` が記録されています。面・カリングなしの配布 L でも発生し、パネルを維持したままでも表示が崩れます。従来の F Geometry の25回目では、最下段の左から2個目の9×9画素だけが背景色に戻り、残る999個と背景は初回と完全に一致しました。独立した追加の新規シーン試験では、同じ DLL が32回ずつ2起動とも通過しました。条件をそろえても発生回は一定しません。

### 描画中に DAG を参照しない候補

従来の研究版は統合された描画項目の `sourceDagPath().inclusiveMatrix()` で鏡映を判定します。Autodesk は描画コールバック内でこのパスを通じてノード情報を取得すると不安定になる可能性を記しています。新しい候補では Geometry の面の統合を外し、描画コンテキストのワールド行列で鏡映を判定しました。[MRenderItem::sourceDagPath](https://help.autodesk.com/cloudhelp/2025/ENU/MAYA-API-REF/cpp_ref/class_m_h_w_render_1_1_m_render_item.html)

`PanelGate` では両型とも各39項目と DLL のアンロード・再ロードに成功しました。6面、鏡映した Cube の内側、面中央の選択、遮蔽、4キーと5キーの別パネルを含みます。対象パネルの可視性・実描画とクリック先を検証し、OS 前面状態を記録しています。1,000個の新規シーンは正順32回成功、逆順は15回成功の後、16回目の再表示で Maya が異常終了しました。同一シーンは7回目に1個が欠落しました。欠落した9×9画素の位置は従来候補と異なります。この修正で単体の表示契約は満たせましたが、一斉再表示の問題は残りました。

### パネル・描画設定を変えた再表示

新規シーンで VP2 の `hardwareRenderingGlobals.consolidateWorld` を明示設定した試験でも、F Geometry は OFF・パネル再作成で5回目、ON・同一パネル保持で21回目の再表示中に異常終了しました。パネル保持はウィンドウとビューの同一性、新カメラへの切替を毎回照合しています。ON・パネル再作成の F Geometry、ON／OFF・パネル再作成の配布 L と、ON・パネル保持の配布 F SubScene は各24回成功しました（`scene25`）。シーン全体の統合を切ることも、パネルの作り直しを省くことも、今回の回避策にはできません。

DirectX 11 でも Maya 2025 の同一シーンで48回の再表示を試しました。配布 L は40回目、従来の F Geometry は37回目に異常終了し、配布 F SubScene は48回成功しました。`study_device.ps1 -Device DirectX11` で専用プロセスの描画 API を指定し、全3起動の Maya ログで DirectX 11 を確認しました（`dxrepeat25/vp2_device.json`）。

Maya 2026.3.3 の OpenGL では配布 L が同じシーンの27回目に異常終了し、配布 F SubScene は48回成功しました。F Geometry の追加比較は研究 DLL のロード中に95秒の起動タイムアウトに達し、描画試験に入っていません（`repeat26`）。

### 1,000個の移動と再描画

対象を0.75 cm動かして元の位置へ戻す操作を繰り返し、各位置変更と対象ビュー1回の強制再描画を合わせて計時しました。1試行36ステップ、各対象3試行です。正順・逆順それぞれの中央値の範囲を記します。マニピュレータの入力を含むドラッグとは別の計測です。

| 描画方式 | 共通親（ms/ステップ） | 単体（ms/ステップ） |
| --- | ---: | ---: |
| 配布 L Geometry | 6.17～8.66 | 1.97～1.98 |
| 配布 F SubScene | 10.09～11.53 | 6.66～6.77 |
| 従来の F Geometry | 5.93～7.06 | 1.09～1.97 |
| L を基にした12三角形 | 6.31～6.43 | 1.25～1.89 |
| 同じ12三角形に F のカリングを追加 | 6.09～6.35 | 1.04～1.55 |

DAG 参照を外した候補と従来の F Geometry も直接比較しました。新候補は親 **8.59～10.42**、単体 **5.15～6.44** ms/ステップ、同じ系列の従来候補は親 **5.79～6.24**、単体 **1.03～1.88** でした。面の統合を外した候補は両方の起動順で遅く、欠落と異常終了も発生しました。

異常終了後に Windows に残っていた計測専用 Maya を回収し、他の Maya が存在しない状態から F の2候補だけを正順・逆順で再計測しました（`refresh_clean25`）。従来の Geometry は親 **5.84～6.10**、単体 **1.06～1.88** ms/ステップ、配布 SubScene は親 **10.30～11.76**、単体 **6.53～6.81** ms/ステップでした。4起動とも画像復元、各36ステップの実描画数、正常終了を確認しています。

12月4日の `Timing` は4起動とも Windows の前面条件を満たさず、ドラッグと再生の試行には入りませんでした（`drag25`）。Move 入力当たりの比較には「独自属性ゼロの2型の実測と採用方式」の実測値を使います。

生ログは `build/filled_cube/normal_followup` 以下です。上の比較は `cold25a`・`cold25b`、`repeat25`・`repeat25rest`、`refresh25b`、DAG 参照を外した候補は `worldgate25`・`worldcold25`・`worldrepeat25`・`worldrefresh25` にあります。

<a id="fixed-fill-decision"></a>

## 通常型 F の腕リグ比較と採用判断（2026-12-05）

**独自属性ゼロの通常型 `bdCtrlShpF_Cube` には、直列更新の Geometry を正式採用します。** 腕の3個を操作した比較では、両方式とも再表示の最初の描画で面が復帰し、面中央のクリックで選択できました。研究用 DLL で1,000個を表示してそのうち1個をドラッグした時間は、Geometry 4.19、SubScene 16.07 ms/入力でした。共通親のドラッグと再生でも Geometry が速く、この方式を通常型に属性を追加する際の速度比較の基準にします。Deformable 型は SubScene を使います。

**既知の問題。** 12月4日の Maya 2025 の試験では、1,000個を同じシーンで繰り返し一括再表示した際、通常型の研究用 Geometry で OpenGL の25回目に保存画像上で1個の表示欠落、DirectX 11 の37回目に Maya の異常終了がありました。原因は未特定です。今回の腕の試験は3個の表示・選択を対象としており、大量一括再表示の問題は継続して記録します。

未リリースの `bdCtrlShpF_Cube` を肩・肘・手首に1個ずつ置き、3関節が全60頂点の腕メッシュを変形する FK リグを使いました。Maya 2025.3.3、OpenGL、GeForce GTX 1660 SUPER で、開発版 `bdUtilNodes` の SubScene と、上の速度比較で使った直列更新の Geometry（研究 DLL の SHA-256 先頭 `eca478a7`）を別々に起動しました。両シーンで異なるのは Maya ASCII の `requires` 行にあるプラグイン名と版だけです。

時刻を1に固定して正面から表示し、肩・肘・手首にそれぞれ Z 軸で +12°、−32°、+15° の回転を与えました。`armSettings.showArmControls` は3個の共通親の可視性を駆動します。スイッチを1回オフにして約5秒待ち、1回オンに戻した直後と、同じ時刻で次に描いた画像を比較しました。選択はもう1往復して調べました。復帰直後に肩の手前の面中央をクリックし、肘・手首も空選択から各面の中央を1回ずつクリックすると、両方式でそれぞれ対応する親 transform が選ばれました。

実画面の判定には Maya の標準メインパネル（`modelPanel4`、正投影、956×676、Shaded）を使いました。前面の Maya ウィンドウ内の操作ボタンに Windows のマウス入力を送り、各操作後は Maya のイベントループに制御を戻しました。画面領域を校正した後は Maya のカラーバッファを読み取らず、Qt で Windows デスクトップのパネル領域を取得しました。画像取得を含めたオフからオンまでの実時間は SubScene 6.13秒、Geometry 6.55秒でした。

| 標準メインパネルでの確認 | SubScene | Geometry |
| --- | ---: | ---: |
| ポーズ後から非表示にして変化した画素 | 27,416 | 27,416 |
| 3つの Cube の投影領域外で変化した画素 | 0 | 0 |
| 再表示の最初の描画と非表示前のポーズ画像の差 | 0画素 | 0画素 |
| 同じ時刻でもう一度描いた画像とポーズ画像の差 | 0画素 | 0画素 |

非表示中は3か所とも面の中央に腕のメッシュが見え、表示スイッチの前後で3関節の姿勢と全60頂点の座標が保たれました。両方式のポーズ前・ポーズ後・非表示・再表示直後・次の描画は、それぞれ646,256画素すべてが一致しました。

計測方法による違いも記録しました。最初に各方式を専用の浮動パネルで測った起動では、描画完了時に取得した Maya の画像から面が消えた後も、Qt のデスクトップ画像に直前の3面が残りました。マウス入力を送らない標準パネルの SubScene 対照では、腕を曲げる前の画面のままでした。採否には、ポーズ変更と表示切り替えの両方を画面で確認できた上表の起動を使っています。別途試した DXGI 取得では基準画像を校正できませんでした。今回の腕3個の試験は表示と選択の確認で、速度は先のドラッグ・再生計測によります。

Geometry への切り替え前に再ビルドした Maya 2025 用 `bdUtilNodes.mll`（SHA-256 先頭 `ca02c118`）でも、従来の SubScene の実画面と選択を独立した2起動で再確認しました。各段階の最初の画面と待機後の計10枚がすべて基準と一致し、3か所の面中央もそれぞれ初回クリックで選択できました。この比較は計9起動です。操作を実行した8起動はすべて終了コード0でした。残る Geometry の対照1起動は、ウィンドウを前面にする準備で時間切れとなり、ランチャーが計測前に終了させました。ローカルの操作記録は `build/f_arm_compare1205`、両方式の画素の照合結果は `build/f_arm_audit1205/desktop_main_input01.json` にあります。

### Geometry に切り替えた開発版の確認

通常型を Geometry に登録してビルドした Maya 2025 用 `bdUtilNodes.mll`（SHA-256 先頭 `94246bc3`）を使い、同じ腕の実画面と選択を改めて確認しました。標準メインパネルでスイッチをオフにし、6.375秒後に戻すと、最初の描画で3個とも元のポーズの面に戻りました。5段階の操作直後と各待機後に取得した計10枚は、研究用 Geometry の対応画像と全画素が一致しました。別起動では再表示直後に肩・肘・手首の面中央を各1回クリックし、3か所とも対応する親 transform を選択できました。対象パネルの再表示と最初のクリックの間に追加描画はありませんでした。両起動とも終了コードは0です。操作記録は `build/f_arm_product_geometry/main01` と `pick01` にあります。

![Maya 2025 の開発版 bdUtilNodes で Geometry 描画した肩・肘・手首の3個の Cube。左からポーズ後、非表示中、再表示の最初の描画](fixed_fill_fk_visibility.png)

Maya 2025・2026・2027 の各 `bdUtilNodes.mll` をそれぞれの GUI でロードし、通常型 Geometry と Deformable 型 SubScene の表示と選択を照合しました。4キー・5キーでの面中央と外側のクリック、6方向の面、鏡映時の裏面カリング、他のメッシュによる遮蔽、表示モードの異なる2パネルでの選択など、各型39項目、3バージョン合計234項目が通過しました。全バージョンでアンロード時に両型の登録が消え、再ロード時に復帰しました。腕の確認2起動と3バージョンの確認3起動はすべて終了コード0です。各 DLL の SHA-256 と確認項目は `build/f_arm_product_geometry/product_gates.json` に保存しています。

### 256個を表示したときの新旧開発版の速度

Maya 2025.3.3 の同じ構成で、切り替え後の `bdUtilNodes`（Geometry、`94246bc3`）と直前の `bdUtilNodes`（SubScene、`ca02c118`）を比較しました。通常型を256個表示し、対象の X 座標を 0.75 cm 動かす操作と元へ戻す操作を交互に行い、各操作で対象パネルを1回再描画しました。単位は移動と再描画を合わせた ms/ステップです。

| 対象 | Geometry 正順 | SubScene 正順 | Geometry 逆順 | SubScene 逆順 |
| --- | ---: | ---: | ---: | ---: |
| 256個のうち1個 | 1.09 | 2.66 | 2.01 | 2.50 |
| 256個の共通親 | 2.15 | 3.32 | 2.03 | 3.37 |

正順は Geometry → SubScene、逆順は SubScene → Geometry の独立起動で、起動ごとに36ステップ×3試行の中央値を取りました。対象パネルは4起動とも Maya 内でアクティブで、Windows の前面条件は満たしていません。ドラッグ入力やデスクトップへの提示時間はこの計時区間に含めていません。全試行で36回の実描画を確認し、対象別の移動・復元画像は4起動で一致しました。単体の時間には起動間のばらつきがありますが、単体・共通親とも両順序で Geometry が速い結果でした。計測記録は `build/f_arm_product_geometry/refresh256/comparison.json` にあります。

## Wireframe の表示仕様

2型とも4キーで面を描きます。以下は表示仕様を決める際に、SubScene 候補で1,000個を共通の親でドラッグした場合の5試行中央値です。範囲は正順と逆順の2起動で得た値です。

| 表示 | 常に面（ms/入力） | 4キーで12辺・項目を保持（ms/入力） | 4キーで12辺・項目を入替（ms/入力） |
| --- | ---: | ---: | ---: |
| 新規シーンの5キー | 19.12～19.84 | 18.80～18.91 | 18.55～18.57 |
| 4キー | 18.79～19.18 | 41.69～42.87 | 47.60～48.27 |
| 4キーを使って5キーに戻す | 18.82～20.80 | 18.44～19.09 | 18.69～19.43 |

5キーで12辺用の項目を保持することによる一貫した速度低下は見られませんでした。4キーでは辺を表示すると、親ドラッグも単体ドラッグも両方の起動順で大幅に遅くなりました。面のみなら両方の表示モードで面中央をクリックして親を選択できます。計測には各方式2起動、全360試行を使い、保存画像、入力回数・移動量、再生フレームを確認しました。入替方式は同じ DLL で残り2方式の測定後に計測しました（`sub_final_wire`、`sub_final_replace`）。

同じカメラの4キー・5キーを別々のパネルに開き、親を移動して両方を1回ずつ強制再描画する時間も測りました。面のみは16.74～18.17 ms／2パネル、辺を保持する方式は39.26～42.43 ms／2パネルでした。各3試行、1試行36ステップで描画順を入れ替え、両ビューの表示画像と実描画回数を確認しました。ドラッグとは計時区間が異なります（`build/filled_cube/mixed_backup/runs`）。

`-Phase Mixed` は既定で1,000個・36ステップ・3試行を使います。Maya の計測ウィンドウを前面にして実行します。ほかのアプリが前面のままなら計時を開始せずに終了します。以下は辺を保持する方式の再現例です。面のみを測るときは `-WireEdges` を外し、別の出力先を指定します。

```powershell
.\native\maya\experiments\filled_cube\study.ps1 -Phase Mixed -WireEdges -PluginPath $fillPlugin -OutputDirectory build/filled_cube/runs/mixed_retain
```

## 変形行列を追加した場合の実測

同じ Maya 2025 環境で、1,000個の独立した shape すべてに研究用の `deformMatrix` を接続しました。比較した Geometry は直列更新です。次の表は同じ操作を5試行した中央値で、範囲は起動順を反転した2回の結果です。再生では実際に描画したフレーム数で割り、両方式の代表フレームの画像も照合しています。計測記録は `build/filled_cube/runs/serial_matrix_final` に保存しました。

| Shaded の操作 | Geometry | SubScene |
| --- | ---: | ---: |
| 100個の行列を動かす、Cache OFF（ms/描画） | 10.71～11.48 | 11.32～11.67 |
| 100個の行列を動かす、Cache 充填済み（ms/描画） | 10.26～11.85 | 11.34～11.67 |
| 1,000個の行列を動かす、Cache OFF（ms/描画） | 47.06～62.49 | 14.23～14.50 |
| 1,000個の行列を動かす、Cache 充填済み（ms/描画） | 46.51～60.25 | 12.94～13.29 |
| 再生を止め、1個をドラッグする、Cache OFF（ms/入力） | 4.64～4.79 | 18.48～18.97 |

Geometry は変形した頂点を更新し、SubScene は共有する頂点を保持して描画項目の行列を更新します。100個の変形では方式差が小さく、1,000個の変形再生では両方の起動順で SubScene が速くなりました。配布版では多数が同時に変形する再生を優先し、SubScene を採用しました。線版と共通の処理で評価済みの入力行列を時刻・更新世代で照合し、対応する描画で再利用します。

現在の配布版は、次のように Maya 2025 の `bdUtilNodes.mll` を直接指定して計測できます。2回目は別の出力先を選び、`-Reverse` でキャッシュ条件の順序を反転します。

```powershell
$product = "bakedanuki/bakedanuki-util/plug-ins/maya2025/bdUtilNodes.mll"
.\native\maya\experiments\filled_cube\study.ps1 -PluginPath $product -Backend SubScene -Phase ProductMatrix -Counts 1000 -OutputDirectory build/filled_cube/runs/product_matrix
```

### 配布版の速度と表示

Maya 2025.3.3、OpenGL、GeForce GTX 1660 SUPER で、1,000個を表示して親を動かしながら再生しました。接続する条件では全個体に独立した行列入力を接続します。行列追加前の配布 DLL（`8b452d0ec261`）、研究用 SubScene、行列追加後の配布 DLL を別々の Maya で計測しました。1回につき5試行の中央値です。追加後の配布版はキャッシュ条件の順序を反転して2回計測した範囲です。

| 再生中に変形する数 | 追加前 OFF／ON | 研究用 SubScene OFF／ON | 追加後 OFF／ON |
| --- | ---: | ---: | ---: |
| 未接続 | 10.56／11.22 | 11.98／12.34 | 10.81～10.91／11.19～11.37 |
| 0個（全個体を接続して静止） | — | 12.04／12.83 | 13.23～13.94／13.39～13.46 |
| 100個 | — | 13.05／12.86 | 13.20～13.41／13.34～13.76 |
| 1,000個 | — | 15.77／14.46 | 14.14～15.76／12.95～14.67 |

単位は ms／実描画で、ON は Cached Playback の充填済み状態です。代表フレームの画像は、同じ行列入力条件で使った各 DLL とキャッシュ設定で一致しました。未接続の再生時間は、追加前と比べて最大 +0.36 ms／描画でした。全個体変形時の再生時間は、研究用 SubScene と同程度の範囲でした。

全個体の変形再生を停止した直後の単体ドラッグは、追加後で OFF 16.61～18.40 ms／入力、ON 16.65～22.74 ms／入力でした。研究用 SubScene は OFF 20.31 ms／入力、ON 20.01 ms／入力でした。キャッシュ充填済みで停止した後の操作には、起動間でばらつきがありました。計測記録は `build/f_matrix_product` に保存しました。

Maya 2025・2026・2027 の配布 DLL は、各87項目の実画面検証を通過しました。変形後の面の描画・クリック選択、元位置の描画・選択の消失、境界、負スケール時の面の向き、変形後の中心への選択フレームを確認しました。

### 未接続の単位行列の試作

未接続で単位行列が確認済みの間、描画には親のワールド行列を、境界には基準 Cube の境界を使う候補を試しました。最初の候補は未接続時の結果が起動順によって変わりました。描画時の判定を既存の行列キャッシュにまとめた候補で、未接続と全個体変形の再生を比較し直しました。

Maya 2025.3.3 で1,000個を表示し、72フレームの区間を各条件5試行で計測しました。表は配布版からの差（候補 − 配布版）の ms／実描画です。2組目は DLL の起動順とキャッシュ条件の順序を反転しています。各試行は71回描画し、代表フレームの画素は両 DLL で一致しました。

| 条件 | 1組目 OFF／充填済み | 2組目 OFF／充填済み |
| --- | ---: | ---: |
| 未接続 | +0.07／−0.04 | +0.15／+0.45 |
| 全1,000個が変形 | −1.09／+0.26 | +0.15／+0.28 |

未接続時の短縮は再現せず、全個体が変形するキャッシュ充填済み再生も、候補の方が両組でわずかに長くなりました。この試作は見送りました。計測記録は `build/f_matrix_identity` に保存しました。

### 境界計算だけの最適化

線版と同様に、未接続の行列を同じ更新世代の境界計算で再利用し、単位行列なら基準の境界を返す処理を F 版に採用しました。行列を直接設定した場合や、接続・切断、Undo 後は現在の値から境界を求めます。

Maya 2025 の `mayapy` で、未接続の1,000個に対して `MFnDagNode.boundingBox` を繰り返し呼びました。下表は1,000回の取得にかかった時間です。1試行につき80周の平均を求め、7試行の中央値を使いました。範囲は DLL の起動順を反転した2組で、測定前後の境界は両 DLL で一致しました。

| 未接続の入力 | 変更前（ms／1,000回） | 境界だけ変更（ms／1,000回） |
| --- | ---: | ---: |
| 単位行列 | 1.05～1.12 | 0.18～0.22 |
| 負スケールとシアーを直接設定 | 1.06～1.12 | 0.19～0.20 |

Maya 2025 の1,000個の再生も、DLL とキャッシュ条件の順序を反転して比較しました。下表は候補 − 変更前の差です。各条件は72フレームの区間を5試行とし、各試行で71回実描画しました。代表フレームの画素は一致しました。

| 再生条件 | 1組目 OFF／充填済み（ms／実描画） | 2組目 OFF／充填済み（ms／実描画） |
| --- | ---: | ---: |
| 未接続 | +0.43／+0.06 | −0.02／−0.30 |
| 全個体を変形 | −0.02／−0.32 | −0.25／−0.14 |

未接続時の再生の短縮は再現せず、全個体変形の再生に悪化は見られませんでした。境界取得の短縮が両組で再現したため、境界側だけを採用しました。計測記録は `build/f_matrix_bounds` に保存しました。
