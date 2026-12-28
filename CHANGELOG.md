# Changelog

このプロジェクトの注目すべき変更は、このファイルに記録します。

形式は [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) を参考にし、
バージョン番号は [Semantic Versioning](https://semver.org/lang/ja/) に従います。

## [Unreleased]

### Added

- `bd_util.maya.ctrl_shp` に `line_condition_attributes()` と `line_is_effective()` を追加しました。
  通常版・変形版の全32形状について、Guide Line と Offset Line の編集条件を
  本体の `MObject` または設定値の辞書から判定できます。既存シーンの変更は不要です。

- `bd_util.maya.ctrl_shp` の属性操作に `role="joint"` を追加しました。
  親 joint の `drawStyle` を本体と独立して照会、変更、初期化できます。
  `ValueDragEdit` と `ValueScaleEdit` の `validate()` で確定前に外部変更を検知できます。
  既定の操作先とシーン形式は変わりません。更新前の `bdUtilCommands` を
  読み込んでいる場合は、Maya を再起動して新しいコマンドを読み込んでください。

- [固定見出しのグループ](bakedanuki/bakedanuki-util/docs/ui/README.md#固定見出しのグループ)
  `bd_util.ui.SectionGroup` を追加しました。`CollapsibleGroup` と見出しの描画を共有し、
  開閉操作が不要な区画に使えます。既存の開閉操作や個人設定の移行は不要です。

- [Maya の別プロセス実行](bakedanuki/bakedanuki-util/docs/maya/process.md)を
  `bd_util.maya.process` に追加しました。コード、スクリプト、ファイル内の関数、
  関数オブジェクトを同期・非同期で呼び出せます。既定は個人設定を分離したバッチ実行です。
  アイコン撮影では同じインストール先の GUI を利用します。既存のコマンドや撮影設定は
  引き続き使えます。起動ログは出力先の `process.log` にまとめました。

- `bd_util.ui` に[横線と縦線](bakedanuki/bakedanuki-util/docs/ui/README.md#仕切り線の共通化)を表示する
  `HorizontalSeparator` と `VerticalSeparator` を追加しました。`add_menu_section()` の
  見出しも同じ横線を使用します。既存の呼び出しや個人設定の変更は不要です。
- [アイコンの再撮影](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#開発環境の確認とファイル更新)用に
  `ctrl_shp.icon_capture.publish_command()` を追加しました。操作中のMayaと同じ年版で
  指定した1形状を更新するための引数を返します。既存の撮影設定やコマンドに変更はありません。
- [開発環境でのアイコン撮影設定の保存](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#開発環境の確認とファイル更新)に
  `ctrl_shp.icon_capture.development_root()`、`save_settings()` と
  `IconCaptureSettings.to_dict()` を追加しました。保存先は読み込み中の開発版の対象形状に限ります。
  既存のJSONはそのまま使用でき、PNGとシーンは変わりません。
- 取得済みの[アイコン撮影条件の適用](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#撮影条件を本体とカメラへ適用する)に
  `ctrl_shp.icon_capture.apply_settings()` を追加しました。指定した本体とカメラの変更を
  1回でUndoできます。Maya 2025〜2027の `bdUtilCommands.py` を同時に更新してください。
  更新前のコマンドがロード済みの場合は作業を保存し、Mayaを再起動してください。
  既存のシーンや撮影設定ファイルに移行作業はありません。
- [アイコンの撮影](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#撮影用パネルと完成見本)に
  `settings_from_camera()` と `capture_preview()` を追加しました。本体から見たカメラの向きを
  取得し、作業シーンの他の物体を含めずに64pxの透過画像を作れます。既存の設定はそのまま使えます。
- [`ctrl_shp.icon_capture`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#撮影対象の本体を指定する)
  に `resolve_source()` と `settings_from_source()` を追加しました。本体または親から
  変形前の形状属性を取得できます。通常のシェイプ照会や既存のJSONに変更はありません。
- `NodePicker` の任意引数 `node_resolver` で、確定前に指定を変換できます。
  変換を拒否したときは直前の指定を保ち、`rejected` で理由を通知します。
  既存の呼び出しに変更は不要です。
- [`bd_util.maya.ui.ToolMenuBar`](bakedanuki/bakedanuki-util/docs/ui/README.md#工程6-16-3-1-開発メニューの共通化)
  で開発用アクションを登録できます。登録があるバーでCtrl＋Alt＋Shift＋右クリックすると
  「開発メニューを表示」を切り替えられます。初期値はOFFで、Mayaの年版別の共通設定に保存します。
  既存ツールのメニューバーやホイール編集設定に移行作業はありません。
- [`bd_util.maya.ui.ModelEditorWidget`](bakedanuki/bakedanuki-util/docs/ui/README.md#工程6-16-2-modeleditorwidget)
  で、MayaのモデルビューをQtのレイアウトに埋め込み、表示対象とカメラを切り替えて画像を取得できます。
  `get_model_panels()`、アクティブビューの検索、ハイライトの一括変更からは、この専用ビューを
  除外します。専用ビューを個別に操作する場合は `view.panel` を指定します。既存設定やシーンの移行は不要です。
- `ctrl_shp.icon_capture` に[撮影用パネルと完成見本](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#撮影用パネルと完成見本)
  のAPIを追加しました。`session()` で正投影の透過画像を撮影し、`preview_image()` で
  16・32・64pxの見本を取得できます。配布用の生成スクリプトでも同じ撮影処理を使用します。
  既存の呼び出し方や配布画像の変更は不要です。
- `ctrl_shp.icon_capture_settings(ctrl_shp.names.CUBE)` で、指定した形状の
  [アイコン撮影条件](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#撮影条件と生成処理の共有)を取得できます。
  `IconCaptureSettings.to_json()` と `IconCaptureSettings.from_json()` で同じ形式を共有できます。
  各形状の `icon_capture_settings.json` は `__init__.py`、`icon.png` と一緒に配布してください。
  既存の撮影条件、配布画像、シーンや個人設定の移行は不要です。
- [`bd_util.ui.SegmentedButtonGroup`](bakedanuki/bakedanuki-util/docs/ui/README.md#工程6-15-4-segmentedbuttongroup) で、
  1行または複数行に等幅で並べたボタンから1項目を選択できます。コードから選択を同期しても
  `activated` は発生しません。既存の呼び出し・シーン・設定の移行は不要です。
- `ctrl_shp.shape_categories()` で、形状選択に使う[8カテゴリと各カテゴリ内の形状名](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#表示順とカテゴリの共通定義)を表示順に取得できます。
- `ShapeSummary.shape_for_role()` と `ShapeQuery.deformation_for()` で
  [置換前のシェイプと変形入力](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#一括置換の前後で照会を分ける)を取得できます。
  置換後は `DeformInputs.remember_restored_for_summaries()` で新しい実体から再接続候補を更新できます。
  既存の API、シーン、個人設定の移行は不要です。
- `ctrl_shp.focus_frame_states()` で、照会済みの親と枠から
  [調整枠の表示設定と編集可否](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#調整枠の表示設定と編集可否)
  をまとめて取得できます。既存の属性編集 API、シーン、個人設定の移行は不要です。
- `ctrl_shp.icons.CUBE` などの定数と `ShapeDefinition.icon_path` で、
  [全32形状のアイコン](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#形状名とアイコンの公開api)の
  絶対パスを取得できます。通常版・変形版で1枚の透過 PNG を共有します。
  配布時は各形状の `bd_util/maya/ctrl_shp/shapes/<形状>/icon.png` を含めてください。
- `ctrl_shp` で[全32形状の通常版・変形版](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-10-全32形状の操作)を
  作成・置換・削除し、一括編集できます。`attribute_group_names()` で区画の順序、
  `DeformInputState.scale_only` で軸カラーの入力制限を調べられます。
  `editable_shape_names()` は表示順の32形状を返します。候補を番号で参照する場合は
  `ctrl_shp.names` の定数で指定してください。シーンや個人設定の移行は不要です。
- `ctrl_shp.editable_shape_names()` と `ShapeQuery.preview_shapes()` で、
  [作成・置換に対応する形状と候補ごとの変更可否](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-7-形状候補の一括判定)を取得できます。
  表示更新内で追加属性・ロック・直接接続の照会を共有します。実行時には改めて検証します。
  既存の `preview_shape()` は引き続き使えます。シーンと個人設定の移行は不要です。

- `ctrl_shp.set_deformable()` と `ctrl_shp.set_shape()` に任意引数
  [`retained_inputs`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-17-シェイプ置換時の警告条件の整理)を追加しました。
  通常版への置換時に、呼び出し側が退避した変形入力の警告だけを省けます。
  省略時の動作は従来どおりです。既存の呼び出し・シーン・設定の移行は不要です。

- `ctrl_shp.ShapeQuery` で[直接接続の照会を共有](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-16-2-直接接続の共有)できるようになりました。
  `iter_deformations()` と `DeformInputs.states_for_query()` を追加しました。
  表示更新ごとに新しい照会を作り、シーン変更後には取り直してください。
  既存の単独照会、シーン、設定の移行は不要です。

- [変形前の範囲取得と変形設定のコピー](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-13-範囲取得と変形設定のコピー)に
  `ctrl_shp.base_bounds()`、`fit_focus()`、`DeformInputs.copy_from_main()` を追加しました。
  通常版と変形版の Cube の境界を取得し、同じ親のフォーカスに反映できます。
  Maya 2025／2026／2027 の `bdUtilNodes.mll` に照会専用の `bdCtrlShpBaseBounds` を追加しました。
  シーンを保存して Maya を終了し、使用する版のプラグインと Python を一緒に更新してください。
  既存の設定やシーンの移行は不要です。

- [フォーカスの属性編集](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-12-フォーカスの属性編集)に
  `role="focus"` を追加しました。本体と同名の軸・距離を別々に操作し、調整枠の表示も変更できます。
  属性の編集可否、初期化、演算、ドラッグにも同じ指定を使えます。省略時は従来どおり本体を対象とし、
  既存の設定やシーンの移行は不要です。

- [フォーカスの作成・削除・先頭移動](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-11-フォーカスの作成削除先頭移動)に
  `ctrl_shp.set_focus()` と `move_focus_first()` を追加しました。変更前に各操作を確認でき、
  `ShapeState.focus_is_first` で管理外のシェイプも含めた位置を判定できます。
  Maya 2025／2026／2027 の `bdUtilCommands.py` に `bdEditCtrlShpFocus` を追加しました。
  旧版をロード済みの場合はシーンを保存して Maya を再起動してください。設定やシーンの移行は不要です。

- 変形入力の `DeformInputs.states()` で選択中のシェイプの配線、方式、再接続候補をまとめて取得し、
  `set_sources()` で複数の成分を一度に変更できます。`DeformConnection.source_plug()` で
  単位変換の手前の接続元を取得できます。`NodePicker.set_missing()` は消失した接続元の名前を
  同名ノードに解決せず表示します。既存の設定やシーンの移行は不要です。
- [`bd_util.ui.StatusIndicator`](bakedanuki/bakedanuki-util/docs/ui/README.md#接続状態の表示)
  を追加しました。状態を示す円の色と直径を変更できます。設定やシーンの移行は不要です。
- [`bd_util.maya.ui.AttributePicker`](bakedanuki/bakedanuki-util/docs/ui/README.md#属性とインデックスの指定)
  を追加しました。指定した入力に合う属性を検索し、単一階層の配列では論理番号も指定できます。
  候補は UI を使わずに `bd_util.maya.attr.connection.source_candidates()` でも取得できます。
  変形入力の新規接続でも多段配列の末端要素を除外します。既存の配線や設定の移行は不要です。
- [`bd_util.ui.SearchableComboBox`](bakedanuki/bakedanuki-util/docs/ui/README.md#候補の検索と確定)
  を追加しました。部分一致検索と候補移動の間は確定値を保ち、クリックか Enter で
  選んだ項目の元の行番号を受け取れます。
- [`bd_util.maya.ui.NodePicker`](bakedanuki/bakedanuki-util/docs/ui/README.md#ノードの指定)
  を追加しました。名前入力、選択の取得、Outliner からのドロップを1つの欄で扱えます。
  改名と削除に追従し、次の選択を待つ操作は利用側で有効にできます。
- [`ShapeQuery.preview_deformable()`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-6-変形可能状態の照会と共通属性の編集)
  を追加しました。形状表示と同じ親子情報で本体・フォーカスの切り替えを事前確認できます。
  属性の一括編集、初期化、ドラッグは変形版 Cube も対象にします。通常版だけを編集したい場合は
  `shape_state(parent).deformable is False` の親に絞ってください。シーンや設定の移行は不要です。

- [`DeformInputs.remember_restored()`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-5-変形版に戻した後の候補)
  を追加しました。通常版から変形版に戻した直後に呼ぶと、復元できなかった配線の候補と
  接続方式を記憶できます。`DeformInputs.remap_sources()` と `DeformConnection.remap_source()`
  で、接続元のシェイプを置換した後も退避した接続を追跡できます。シーンや設定の移行は不要です。

- [`bd_util.maya.ctrl_shp.DeformInputs`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-4-変形入力の編集)
  を追加しました。変形版の Cube とフォーカスの入力、変形タイプ、一括・成分別の接続を
  複数の親でまとめて変更できます。同じインスタンス内で切断した候補や方式ごとの配線を保持します。
  シーンや設定の移行は不要です。新しいコマンドを登録するため、旧版の `bdUtilCommands.py` を
  ロード済みの場合は Maya を再起動してください。

- `bd_util.maya.ctrl_shp` に [`preview_deformable()` と `set_deformable()`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-3-通常版と変形版の切り替え)
  を追加しました。Cube と既存のフォーカスの通常版・変形版を切り替え、名前、子の順序、
  設定と互換性のある入出力を引き継ぎます。`set_shape()` にも `deformable` を追加しました。
  省略時は既存の変形版を維持し、新規作成時は退避した版を優先します。通常版を指定するには
  `deformable=False` を渡してください。旧版の `bdUtilCommands.py` をロード済みなら
  Maya を再起動してください。シーンや設定の移行は不要です。

- `bd_util.maya.ctrl_shp` に [`preview_delete_shapes()` と `delete_shapes()`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-2-追加属性の保護と安全な削除)
  を追加しました。通常版・変形版の Cube とフォーカス範囲を対象に、配線の切断と削除を
  1回で Undo できます。`set_shape(shape_type=None)` でも追加属性のある対象を親ごとに
  警告して残します。呼び出し側で除外分を確認する場合は `preview.skipped` を参照してください。
  旧版の `bdUtilCommands.py` をロード済みなら Maya を再起動してください。シーン移行は不要です。

- `bd_util.maya.ctrl_shp.capture_settings(*controllers)` で、通常版・変形版の Cube と
  フォーカス範囲の設定を親ごとに取得できます。[設定取得の例](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-1-本体とフォーカス範囲の設定取得)
  では、両者の同名属性と変形入力の直接接続を別々に参照できます。
  従来の通常版 Cube の作成・編集方法はそのまま使えます。シーンや設定の移行は不要です。

- [`bdCtrlShp_DeformableFocusBoundingBox`](bakedanuki/bakedanuki-util/README.md#フォーカス用バウンディングボックス)
  で、フォーカス範囲を行列、倍率、クォータニオン、オイラー回転で変形できます。
  `showShape` で変形した枠を確認できます。通常版は引き続き同じ型と属性で使えます。
  新しい型を含むシーンを開く環境では、対応する Maya 版の `bdUtilNodes.mll` を更新してください。
  `ctrl_shp.focus_bounding_box()` と `ShapeState` のフォーカス範囲には変形版も含まれます。
  変形入力を使う場合は `isinstance(box, bdu.node_types.BdCtrlShpDeformableFocusBoundingBox)`
  で判定できます。補助シェイプ付きの本体は両版とも削除を保留します。
- [`bd_util.ui.FieldTextSelection`](bakedanuki/bakedanuki-util/docs/ui/README.md#tab移動と入力欄からの範囲選択)
  で、入力元にフォーカスを保ちながら他の編集対象の文字を全選択できます。
  数値・Step・文字欄に対応し、一時入力欄にも監視を引き継げます。
  Enterで入力を確定すると、`committed` で次の対象を更新してから全選択し直します。
- [`AttributeRowSelection.set_rows()`](bakedanuki/bakedanuki-util/docs/ui/README.md#属性名の複数選択)
  に省略可能な `fields` を追加しました。登録した値欄やStep欄から縦にドラッグして、
  グループをまたぐ範囲を選択できます。縦方向に決まると、選択変更前に
  `field_drag_started` で開始行を通知します。登録した同じ列の文字も全選択し、
  `field_names` で強調する行を絞り込めます。`fields` を省略すると従来どおり名前欄だけを監視します。
- [`bd_util.ui.FieldSelectionDrag`](bakedanuki/bakedanuki-util/docs/ui/README.md#tab移動と入力欄からの範囲選択)
  を追加しました。数値・Step・文字入力欄の縦ドラッグを行選択として通知し、横ドラッグは
  文字選択に使えます。登録した欄だけが対象です。既存の呼び出しや設定の変更は不要です。
- `MayaAttributeRow.focus_adjacent()` で、後から生成・再利用した属性行も表示順に
  [TabとShift＋Tabで移動](bakedanuki/bakedanuki-util/docs/ui/README.md#tab移動と入力欄からの範囲選択)できます。
  一覧の `focusNextPrevChild()` から利用できます。既存の呼び出しや設定の変更は不要です。
- [`bd_util.maya.ui` の選択項目のハイライト](bakedanuki/bakedanuki-util/docs/ui/README.md#選択項目のハイライト)
  に、アクティブなビューや既存の全モデルビューを照会・変更する関数と、右クリックメニューに
  操作を追加する `add_selection_highlighting_menu()` を用意しました。
- [`bd_util.maya.ctrl_shp` の一括編集](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程4-12-カラー編集と一括反映)
  に省略可能な `linked_values` を追加しました。加算や倍率の適用時にも、別の属性を絶対値で
  同時に設定できます。ドラッグの取消とUndoでは両方を復元します。既存の呼び出しに変更は不要です。
- [`bd_util.ui.UnfocusedWheelMenu`](bakedanuki/bakedanuki-util/docs/ui/README.md#ホイール編集の設定メニュー)
  を追加しました。設定メニューに共通設定とツール別の3択を表示し、入力欄の動作が変わるときだけ
  `enabled_changed` で通知します。従来のホイール編集の個人設定は移行しません。
- [`bd_util.maya.ui.create_unfocused_wheel_settings()`](bakedanuki/bakedanuki-util/docs/ui/README.md#未フォーカス時のホイール編集)
  と `bd_util.ui.UnfocusedWheelSettings` を追加しました。共通設定とツール別の継承／OFF／ONを
  保存・復元し、利用中の画面に変更を通知します。初期状態は共通OFF・個別は継承です。
  以前のツール別の指定は「設定」メニューの「ツール個別設定」で再設定できます。
- [`bd_util.ui.STANDARD_ATTRIBUTE_EDITOR_WIDTH`](bakedanuki/bakedanuki-util/docs/ui/README.md#属性編集エリアの標準幅)
  を追加。属性編集エリアの標準幅340論理pxを、タブの固定幅やウィンドウの最小幅に使えます。
  utilの既存の設定やシーンの移行は不要です。
- [`bd_util.maya.ui.MayaPlugsDragEdit.preview_deltas()`](bakedanuki/bakedanuki-util/docs/ui/plugs_binding.md#工程4-11-ラダーからの入力)
  を追加。ドラッグ中に刻み幅を切り替えても、行ごとの累積増減量を各ノードの開始値へ適用し、
  最後の差分を1回のUndoにまとめられます。既存のAPI、個人設定、シーンの移行は不要です。
- [`bd_util.maya.ui.MayaAttributeRow.begin_multiplier_ladder()`](bakedanuki/bakedanuki-util/docs/ui/README.md#valuedragでラダーを使う)
  を追加。Step欄のある行から中ドラッグすると、×2・×10・×100の感度を切り替えられます。
  倍率編集で値欄が0に丸めた小さな値も、情報窓で符号と大きさを確認できます。設定の移行は不要です。
- [`bd_util.maya.ui.MayaAttributeRow.begin_step_ladder()`](bakedanuki/bakedanuki-util/docs/ui/README.md#valuedragでラダーを使う)
  を追加。操作元のStep欄に合わせて加算ラダーを開始し、各行の刻み幅を表示単位のまま扱えます。
  Step欄のない行から始めたときは従来の操作を維持します。既存の設定の移行は不要です。
- [`bd_util.maya.ctrl_shp.ValueDragEdit.preview_deltas()`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程4-11-ラダーによる仮反映)
  を追加。ドラッグの途中で刻み幅を変えても、属性ごとの累積増減量を通常版 Cube の各開始値に
  加算し、最後の差分だけを1回の Undo にまとめられます。既存の `preview_steps()` も引き続き使えます。
- [`bd_util.ui.ValueDrag` のラダー入力](bakedanuki/bakedanuki-util/docs/ui/README.md#valuedragでラダーを使う)
  を追加。開始通知中に `set_step_ladders()` または `enable_multiplier_ladder()` を呼ぶと、
  ドラッグ中に上下で刻み幅や感度を選べます。加算では各行の増減量を `deltas_changed`、
  乗算では共通倍率を `factor_changed` で通知します。未指定時の動作は従来どおりで、移行は不要です。
- [`bd_util.ui.ValueLadder`](bakedanuki/bakedanuki-util/docs/ui/README.md#ラダーの表示と操作感)
  と `bd_util.ui.ValueDragInfo` を追加。ラダーには候補と選択段、情報窓には操作元の
  現在値と増減量または倍率を表示します。情報窓は単独でも使えます。
  既存の `ValueLadder.result_text` は情報窓の変化量を返すため、移行は不要です。
- [`bd_util.py.value_ladder`](bakedanuki/bakedanuki-util/docs/ui/README.md#工程4-11-ドラッグ中のラダー)
  を追加。小数・整数・角度の候補を生成し、ドラッグ中に刻み幅や感度を変えたときの
  行ごとの累積増減量と共通倍率を計算できます。既存のドラッグ操作や設定の移行は不要です。
- [`bd_util.maya.ctrl_shp.shape_summary()` と `ShapeQuery.summaries`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#形状表示と複数候補の事前確認)
  を追加。表示と事前確認では親と子の実体、型を使い、`ShapeQuery.states` の操作オブジェクトは
  初めて参照したときに生成します。既存の取得方法や戻り値の型は維持しており、移行は不要です。
- [`bd_util.maya.node.inspection.inspect_node_selection()`](bakedanuki/bakedanuki-util/docs/maya/node_operator/inspection.md)
  を追加。選択順に名前、実体のハンドル、DAGパスをまとめて取得できます。
  名前だけが必要な場合は従来の `selected_node_names()` を引き続き使えます。移行は不要です。
- [`bd_util.maya.ctrl_shp.ShapeQuery`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#形状表示と複数候補の事前確認)
  を追加。1回の画面更新で親直下の調査を一度にまとめ、表示と各候補の変更可否に使えます。
  既存の `shape_states()`、`preview_shape()`、`set_shape()` はそのまま利用でき、移行は不要です。
- [属性行](bakedanuki/bakedanuki-util/docs/ui/README.md#行の再利用) に
  `MayaAttributeRow.try_set_binding()` を追加。行を再利用できるかの確認と入力元の切り替えを
  1回の呼び出しで行えます。既存の `set_binding()` は引き続き使用でき、移行は不要です。
- [属性行](bakedanuki/bakedanuki-util/docs/ui/README.md#行の再利用) の
  `MayaAttributeRow.discard_pending_input()` を追加。同じ Binding で表示を続けながら、
  選択変更前の未確定入力を取り消せます。数値欄、値とStepの複合欄、文字列欄でも使えます。
  既存の `set_binding()` と `set_source()` の使い方は変わらず、移行は不要です。
- [`bd_util.maya.ui.MayaPlugsDragEdit`](bakedanuki/bakedanuki-util/docs/ui/plugs_binding.md#属性名のドラッグ編集と正負反転) を追加。
  数値・真偽値・列挙を各属性の開始値から仮反映し、確定時の変更を1回の Undo にまとめます。
  `can_negate_plugs_values` と `negate_plugs_values` で、許容範囲に収まる数値だけを
  反転できます。設定・シーンの移行は不要です。
- [`bd_util.ui.parse_arithmetic`](bakedanuki/bakedanuki-util/docs/ui/README.md#四則演算入力と倍率編集) を追加。
  SpinBox と同じ規則で演算式を読み取り、独自の数値入力欄でも使えます。
- [`bd_util.maya.ui.MayaArithmeticEdit`](bakedanuki/bakedanuki-util/docs/ui/plugs_binding.md#異なる属性群を一操作で編集する) を追加。
  `apply_plugs_values` で各ノードの評価済みの値に四則演算を適用し、全対象の検証後に
  差分を1回の Undo にまとめます。既存の入力方法、設定、シーンの移行は不要です。
- [`bd_util.maya.ctrl_shp.ValueDragEdit`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#段数移動と真偽値のプレビュー) を追加。
  通常版 Cube の数値・列挙・真偽値を各対象の開始値から仮反映し、確定時に差分をまとめて
  1回の Undo で戻せます。既存の `ValueScaleEdit` や設定、シーンの移行は不要です。
- [`bd_util.ui.ValueDrag`](bakedanuki/bakedanuki-util/docs/ui/README.md#valuedragによる属性名のドラッグ編集) を追加。
  属性名の左ドラッグを範囲選択と値編集に振り分け、数値・Enum の移動段数、Bool の切替と復元、
  中ドラッグの倍率を通知します。既存の `MultiplierDrag` は引き続き利用でき、移行は不要です。
- [`bd_util.maya.ctrl_shp.ValueScaleEdit`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#倍率編集のプレビュー) を追加。
  通常版 Cube の複数の数値属性を共通の倍率で仮反映し、確定時だけ1件の Undo 履歴を作成します。
  既存の設定やシーンの移行は不要です。
- [`bd_util.ui.MultiplierDrag`](bakedanuki/bakedanuki-util/docs/ui/README.md#中ボタンドラッグによる倍率編集) を追加。
  登録した属性名と数値欄で中ボタンをドラッグすると、カーソル付近に倍率を表示し、開始・倍率変更・
  確定・取消を通知します。Shift で微調整できます。既存の UI や設定・シーンの移行は不要です。
- `bd_util.maya.ctrl_shp` に[除算と正負反転の事前確認](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程4-7-四則演算入力と倍率編集)を追加。
  `divide_values()` は各本体の実値を指定した除数で割り、整数属性の 3 を 6 で割ると 1 に丸めます。
  `can_negate_values()` は反転で値を変えられる項目があるときだけ `True` を返します。
  既存コード・設定・シーンの移行は不要です。
- `bd_util.ui.FloatSpinBox` と `IntSpinBox` に[四則演算入力](bakedanuki/bakedanuki-util/docs/ui/README.md#四則演算入力と倍率編集)を追加。
  `arithmetic_enabled=True` で計算結果を値に反映できます。独自の編集処理には
  `setArithmeticRequestHandler()` で演算子と入力値を渡せます。スクリプトからの計算用に
  `bd_util.py.arithmetic.calculate_arithmetic()` も追加しました。
  初期状態は OFF で、既存コード・設定・シーンの移行は不要です。
- `bd_util.maya.ctrl_shp` に通常版 Cube の属性ごとに倍率を指定する `multiply_values()` と、
  反転できる数値だけ正負を入れ替える `negate_values()` を追加。複数の本体と属性を
  1回の Undo／Redo で戻せる。整数の乗算には共通の計算関数を使い、色番号 25 の
  0.58 倍など、十進でちょうど中間になる結果も 0 から遠い方へ四捨五入する。
- `bd_util.maya.ui.ColorIndexPalette` と `color_index_rgb()` を追加。Maya の
  `overrideColor` の色番号を一覧から選択し、現在の色設定を照会できる。
  既存コード・設定・シーンの移行は不要。
- `IntSlider.set_delegate_input_enabled()` で、読み取り専用の代表値を維持しながら
  他の対象へ連続入力を渡せます。既定はOFFで、表示元を付け替えるとOFFに戻ります。
- `BoolComboBox` に入力元の付け替え、値の適用先の指定、未フォーカス時のホイール操作の
  設定を追加しました。既存の呼び出しや設定の移行は不要です。

- `bd_util.ui.FloatSlider.set_delegate_input_enabled()` を追加。読み取り専用の代表値を
  表示したまま他の対象への連続入力を委譲できる。既定は無効で、既存コード・設定・シーンの移行は不要。
- `bd_util.ui.AttributeRowSelection` を追加。属性名のクリックとドラッグで、異なる
  グループの行もまとめて選択できる。表示行の差し替え時は残った属性の選択を保つ。
  既存コード・設定・シーンの移行は不要。
- `bd_util.maya.ui.MayaAttributeRow` に `slider_range` と `bool_labels` を追加。
  浮動小数属性の値欄の範囲を保ちながらSliderの範囲を指定でき、bool属性を任意の表示名で
  プルダウンから選べる。既定の入力形式は変わらず、既存コード・設定・シーンの移行は不要。
- `bd_util.maya.ui.MayaAttributeRow` を追加。属性名、状態帯、値とStepまたはSliderなどの
  入力欄を並べ、`MayaAttributeEdit` で直接入力・増減・Slider操作をツールへ委譲できる。
  属性名欄と右クリックの伝達は `bd_util.ui.AttributeNameLabel` と `use_row_context_menu()`
  でも利用可能。既存コード・設定・シーンの移行は不要。
- `bd_util.ui.CollapsibleGroup` を追加。見出しから個別に開閉でき、右クリックで
  同じ親の直下にあるグループをまとめて展開・折りたたみできる。
  展開状態は既存の `UiStateManager` に登録可能。既存コード・設定・シーンの移行は不要。
- `bd_util.maya.ctrl_shp` に通常版 Cube の編集可否を照会する `attribute_editability()`、
  絶対値・相対値で一括編集する `set_attributes()`、属性やグループを既定値に戻す
  `reset_attributes()` を追加。変更分は1回の Undo／Redo に対応する。
  Maya 2025～2027 の `bdUtilCommands.py` にコマンドを追加したため、旧版をロード済みなら
  作業を保存して Maya を再起動する。既存コード・設定・シーンの移行は不要。
- `bd_util.maya.ctrl_shp` に通常版 Cube の属性グループと定義を調べる `attribute_groups()`、
  `attribute_definition()`、本体から現在値を取得する `attribute_values()` を追加。
  定義の参照にプラグインのロードは不要。`CubeSettings` の保持対象と順序は従来どおりで、
  既存コード・設定・シーンの移行は不要。
- `bd_util.maya.ctrl_shp.set_shape()` の `shape_type=None` で通常版 Cube を削除できる。
  `capture_cube_settings()` で取得した `CubeSettings` を再作成時に `cube_settings` へ渡すと、
  名前、色、形状、描画設定をまとめて復元する。Maya 2025～2027 の `bdUtilCommands.py` を
  更新したため、旧版をロード済みの場合は作業を保存して Maya を再起動する。
  以前から `shape_type=None` を指定している場合は、削除の意図を確認する。
  設定・シーンの移行は不要。
- `bd_util.maya.ctrl_shp` に `preview_shape()` と `set_shape()` を追加。通常版 Cube を
  既存の親に一括作成し、Maya の Undo／Redo でまとめて戻せる。Maya 2025～2027 の
  `bdUtilCommands.py` も更新し、旧版がロード済みの場合は作業を保存して Maya を再起動する。
  既存コード・設定・シーンの移行は不要。
- `bd_util.maya.ctrl_shp`を追加。個別形状32種類の通常版・変形版を照会し、
  `shape_state()`と`shape_states()`で既存のコントローラー直下の本体と
  FocusBoundingBoxを取得できる。既存コード・設定・シーンの移行は不要。
- `bd_util.ui.GroupBox`を追加。タイトルだけをメニューの見出しと同じ不透明度で描画する。
  既存の画面で使う場合は`qt.QGroupBox`を`GroupBox`に置き換える。設定・シーンの移行は不要。
- `MiddleDragReorderTreeWidget`の中ドラッグで、自動展開直前に移動先の枠を点滅できる。
  `setAutoExpandBlinkCount()`で回数、`setAutoExpandBlinkInterval()`で非表示と表示の
  間隔を指定する。既定は点滅なし。既存コード・設定の移行は不要。
- `exec_dialog_near()`と`place_dialog_near()`に`track_child_messages`を追加。
  子の確認画面を開かない場合は`False`でアプリケーション全体のイベント監視を省略できる。
  `confirm_items_near()`ではこの監視を省略する。既定値は`True`で既存コードの移行は不要。
- `MiddleDragReorderTreeWidget`の中ドラッグで上下端の自動スクロールと
  `setAutoExpandDelay()`による枝の自動展開に対応。取消時は開閉と縦スクロール位置を復元する。
  自動スクロールを使わない場合は`setAutoScroll(False)`を指定する。設定・シーンの移行は不要。
- `bd_util.ui.MiddleDragReorderTreeWidget`と`TreeReorderRequest`を追加。
  左ドラッグの複数選択とShiftによる一括開閉を維持し、中ドラッグで移動する枝と
  移動先の親・対象を取り除いた後の挿入位置を通知する。実際の移動は利用側が行う。
  既存の`TreeWidget`・設定・シーンの移行は不要。
- `bd_util.ui.confirm_items_near()`を追加。対象一覧と注意文を操作位置で確認し、
  既定の`No`で取り消せる。`add_menu_section()`で「パス」と同じ見出しと
  区切り線を任意のメニューに追加できる。既存の設定やシーンの移行は不要。
- `bd_util.ui.TreeWidget`を追加。展開矢印のShift＋左クリックで、その枝と子孫をまとめて
  開閉できる。項目名のShiftクリックにはQt標準の範囲選択を使う。既存の設定やシーンの移行は不要。
- 1行入力の標準高16論理pxを`bd_util.ui.STANDARD_CONTROL_HEIGHT`に追加。
  `standard_control_height()`はフォントに必要な高さを確保し、Maya内では
  `bd_util.maya.ui.maya_standard_control_height()`で表示倍率を反映できる。
  `apply_standard_control_style()`で高さと入力欄の上下余白・フォーカス表示を揃える。
- `bd_util.maya.ui.shared_plugs_events()`を追加。同じ生成範囲内で作る
  `monitor=True`のscalar属性群Bindingは、単位変更・Undo・Redoと接続編集用の
  Auto Key・Layerの固定7通知を共有できる。範囲を抜けても同期を維持し、各Bindingの
  `dispose()`とQt owner破棄で自分の購読を即解除する。最後の購読で共有監視も解放する。
  [`share_node_callbacks=True`](bakedanuki/bakedanuki-util/docs/ui/plugs_binding.md#同時に作るbindingの共通イベント監視)
  を指定すると、接続編集・書込み中の削除監視を使わない単一属性の行で
  ノードごとの属性変更・dirty・削除前通知も共有する。既定は`False`。
  動的な時刻・カーブ監視、Registry終了通知、状態編集Bindingは集約しない。
  既存利用は変更不要。共有する構築箇所を`with shared_plugs_events():`で囲み、
  reload前には古いWindowと全Bindingを終了する。scene・保存設定の移行は不要。
- BoolCheckBox・EnumComboBox・StringLineEditと、float／intのSpinBox・Slider・
  ValueStepSpinBox・SliderSpinBox・RangeSliderSpinBoxへ`set_source()`を追加。
  入力部品を残して生存中の同型ViewModel／Bindingへ接続し直し、旧通知と未確定入力を
  取り消して新しい値を無書込みで表示する。Viewの設定と外側の入力handlerは維持し、
  Bindingの破棄とhandlerが保持する対象の切替は利用側が行う。
  既存API・設定・sceneの移行は不要。UI再生成またはMaya再起動で反映する。
- `bd_util.site.SITE_BASE_URL`と`build_url()`を追加。同梱`site/site.json`を
  初回読込時に検証して公開定数へ保持し、サイトの共通パスを保ってURLを生成する。
  汎用の`bd_util.py.web.open_url()`はHTTP/HTTPS URLを既定ブラウザーへ渡し、
  起動依頼の成否を返す。`py/web/`の`__init__.py`で公開APIを取りまとめ、
  `browser.py`に起動処理、`_url.py`に共通URL検証を置く。
  配布時は新しいPythonファイルと`site.json`を同梱する。開発中の旧配置
  `py/web.py`・`py/_url.py`は削除し、Maya再起動でパッケージ配置の変更を反映する。
  tools使用中の開発更新は`bd_tools.reload_package(reload_util=True)`または
  Maya再起動で反映する。既存設定・sceneの移行は不要。
- `bd_util.ui.MiddleDragReorderListWidget`と`ListReorderRequest`を追加。
  左ドラッグの複数選択を保ち、中ドラッグの挿入先を行間線・端スクロール付きで通知する。
  項目の変更と保存は利用側が所有し、Esc・表示切替・項目変更では操作を取り消す。
  既存のAPI・scene・保存設定の移行は不要。

### Fixed

- `ctrl_shp.icon_capture.capture_preview()` で、作成直後の変形版が背景に残り、
  見本が欠けたり「描画されていません。」と表示されたりする問題を修正しました。
  呼び出し方と撮影設定の変更は不要です。
- `ModelEditorWidget` を最初のバー更新より先に閉じた場合にも、
  Maya 標準の終了処理を呼べるようにしました。埋め込み時は
  [親レイアウトにも名前を付けてください](bakedanuki/bakedanuki-util/docs/ui/README.md#工程6-16-2-modeleditorwidget)。
- `mayapy` で `maya.standalone.initialize()` より前に `bd_util.maya.ctrl_shp` を
  読み込めるようにしました。アイコン撮影に使う `setAttr` と `modelEditor` は撮影時に取得します。
  形状定義と撮影条件の参照に Maya の初期化は不要です。既存コードの移行は不要です。
- `ctrl_shp` で変形版の本体やフォーカスを連続置換したり、削除直後に Undo したりすると、
  シェイプが復帰してもビューに表示されない問題を修正しました。
  描画待ちの実体を再び削除する場合と、未反映の削除を取り消す場合にビューを同期します。
  Python 側の更新です。既存の API、シーン、設定の移行は不要です。
- `bdCtrlShp_Deformable*` の作成直後に別の形状へ置換したり、描画前に削除したりすると、
  削除済みの線や面が原点に残る問題を修正しました。本体32形状とフォーカスが対象です。
  Maya のバージョンに合った `bdUtilNodes.mll` を更新してください。シーンや設定の移行は不要です。
- 上下にずれたモニターへカーソルを水平に動かしたとき、`ValueLadder` の段が意図せず
  切り替わる問題を修正しました。加算の刻み幅や乗算の感度は、移動先で半段分上下に
  動かすまで維持します。API・シーン・個人設定の移行は不要です。
- `FloatSpinBox` と `IntSpinBox` の四則演算入力を有効にしたとき、通常入力・
  フォーカス移動・ホイールや倍率ドラッグによる表示更新で、破棄済みの
  `QValidator` を呼び出すことがある不具合を修正しました。
  API・シーン・保存設定の移行は不要です。
- 複数属性Bindingと`MayaChannelStateBinding`で、Undo / Redo中の途中状態の
  再読取りを、復元後のQt event loopで一度の同期へまとめた。
  通常の外部変更の即時同期、削除履歴の即時無効化、Undo / Redo履歴を維持する。
  API・scene・保存設定の移行は不要。UI再生成またはMaya再起動で反映する。
- 標準 Cube 2種の `Arrow3D` Part で、Cube の外面に沿う根元の立ち上がり線を表示する。
- `bdControllerShape` の不透明なTemplate塗りに、同一面上の輪郭線が隠れる不具合を修正。
  通常描画で輪郭の通常色・Template色を保ち、手前にある他のシーン形状による遮蔽は維持する。
- `bdControllerShape` のSelection HighlightingがOFFのとき、選択中も実際の非選択時と同じ色を使うよう修正。
  実効overrideが無効な場合の通常色と、有効なshape・親・祖先・Display Layerのoverride色を区別する。
- `bdControllerShape` の完全透明な線を描画・クリック選択から除外し、線の深度書込みで塗り面が欠ける不具合を修正。
- byteのhard limitで下限0／上限255を個別に未指定扱いにしていた判定を修正。
  型既定の全範囲0～255だけを除外し、`overrideColor`の0～31などは両端を保持する。
  bdChannelBoxの整数Slider選別を修正し、既存の入力制限・設定・sceneの移行は不要。
- 整数・floatの`ValueStepSpinBox`で値欄を自動幅にしたとき、Step欄が表示領域の
  右外へ配置される不具合を修正。Step欄の固定幅をレイアウトでも確保する。
  API・scene・保存設定の移行は不要。

### Changed

- `ctrl_shp.shape_categories()` が返す Gear の[カテゴリ表示名](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#表示順とカテゴリの共通定義)を
  「設定」から「その他」に変更しました。`label` で比較している場合は比較する文字列を更新してください。
  形状名、所属、表示順は同じです。シーンや個人設定の移行は不要です。
- `ctrl_shp.icon_capture.settings_from_camera()` に `panel=` を追加し、
  [Lineの線幅](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-16-5-9-線幅の指定保存撮影)を
  本体の投影寸法に合わせて保存・撮影できます。JSONでは撮影用の `lineWidthRatio` と
  本体復元用の `attributes.drawWidth` を使います。従来の呼び出しとJSONは移行不要です。
  新しい線幅設定を共有する場合は、読み込み先と生成環境の `bakedanuki-util` も更新してください。
- [アイコン撮影設定](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#撮影設定と描画の追加計画)の
  `attributes` に `drawStyle` を追加しました。Fill（1）のときだけ保存します。従来のJSONは移行不要です。
  `apply_settings()` は省略時にLineへ戻します。旧版ではFillを含むJSONを読み込めないため、
  共有先の `bakedanuki-util` も更新してください。配布済みの画像は変わりません。

- bdCtrlShp の[全32形状の定義](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-16-1-6-形状別の定義の統合)を
  `shapes/<形状>/__init__.py` に統合しました。配布先に旧 `shapes/<形状>/definition.py` を
  残さず更新してください。共通の `ctrl_shp/definition.py` は引き続き必要です。
  個別の定義を直接読み込む場合は、例えば `from bd_util.maya.ctrl_shp.shapes.cube.definition import DEFINITION`
  を `from bd_util.maya.ctrl_shp.shapes.cube import DEFINITION` に変更してください。
  `ctrl_shp.shape_definition()`、定数、アイコンパス、シーンや保存設定の移行は不要です。
- bdCtrlShp の[配布画像](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#アイコンの自動生成と配布)を
  `ctrl_shp/icons/<形状名>.png` から `ctrl_shp/shapes/<形状>/icon.png` に移動しました。
  32形状の画像を Python と一緒に更新してください。旧パスを直接指定していた場合は
  `ctrl_shp.icons.CUBE` や `ctrl_shp.shape_definition(name).icon_path` を使ってください。
  公開APIの呼び出し、シーンや設定の移行は不要です。
- ColorCornerCube の通常版・変形版で、`drawStyle` が `Line` のときに
  [角の色面を裏側からも確認できる](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#colorcornercube-の角の両面表示)ようにしました。
  `Fill` の角は従来どおり片面です。Maya を終了して使用する版の `bdUtilNodes.mll` を更新してください。
  既存のシーンにも反映され、ノードの作り直しや設定の移行は不要です。
- ColorCornerCube の通常版・変形版で、`cornerWidth` を Axis から
  [独立した Corner 区画](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#colorcornercube-の-corner-区画)に移しました。
  Maya を終了し、利用する版の `bdUtilNodes.mll` と Python パッケージを一緒に更新してください。
  既存のシーンや幅の値の移行は不要です。従来 `groups="Axis"` で幅も初期化していた場合は、
  `groups=("Axis", "Corner")` を指定してください。区画や属性の順番に依存する処理は名前で参照してください。
- `bd_util.maya.ctrl_shp` の全32形状の通常版・変形版で、[描画オーバーライド](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#本体の表示設定と角の描画)に
  `overrideDisplayType` を追加しました。属性照会と設定の退避で返す項目が本体ごとに1つ増えます。
  項目数や位置を固定していた処理は属性名で参照してください。既存のシーンや個人設定の移行は不要です。
- `ctrl_shp.editable_shape_names()` と `ShapeQuery.preview_shapes()` の本体の表示順を
  Line から Gear までのカテゴリ順に変更しました。先頭を Cube と仮定しているコードは
  `ctrl_shp.names.CUBE` で指定してください。型 ID 順の `shape_names()`、シーン、設定は変更ありません。
- `ctrl_shp.base_bounds()` と `fit_focus()` が[全32形状の通常版・変形版](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-6-全形状の変形前の範囲取得)に対応しました。
  これまで Cube だけに適用していた一括操作は、ほかの本体とフォーカスが揃った親も更新します。
  Cube に限る場合は `shape_state(parent).shape_type` で対象を絞ってください。
  Maya を終了し、util の Python と使用する Maya に対応した `bdUtilNodes.mll` を一緒に更新してください。
  ノードの型 ID、属性、シーン、個人設定の変更はありません。

- [Cube と Circle の属性照会・一括編集](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-5-異なる形状の属性照会一括編集)に対応し、
  `ctrl_shp.get_controller_values()` と `AttributeTarget.applies` を追加しました。
  既存の一括編集も Circle に適用されます。Cube だけを操作する場合は `shape_state(parent).shape_type` で
  対象を絞ってください。内部コマンドの引数に本体の型名が加わりました。工程6-5対応の tools と一緒に
  Python を更新し、旧コマンドをロード済みの場合は作業を保存して Maya を再起動してください。
  既存のシーンや個人設定の移行は不要です。

- `ctrl_shp.set_shape()` に [`value_memory` と `MainValueMemory`](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-4-異なる形状間の設定の引き継ぎと一時保持)を追加しました。
  `DeformInputs` の照会と接続編集は変形版 Circle にも適用されます。Cube に限る場合は
  `shape_state(parent).shape_type` で対象を絞ってください。工程6-4対応の tools と一緒に
  Python を更新してください。シーンや個人設定の移行は不要です。

- `ctrl_shp.set_shape()` で [Cube と Circle の通常版・変形版を作成・置換・削除](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-3-cube-と-circle-の形状間の置換)できます。
  `shape_type="Cube"` は既存の Circle も置換し、`shape_type=None` や `delete_shapes(..., scope="all")`
  は Circle も削除します。従来どおり Cube だけを変更する場合は `shape_state(parent).shape_type` で
  対象を絞ってください。旧版の `bdUtilCommands.py` をロード済みの場合は作業を保存して Maya を
  再起動してください。シーンや個人設定の移行は不要です。

- [全32形状の属性定義と設定の照会](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程6-2-全形状の定義と設定の照会)に対応し、
  `ctrl_shp.names` と `ctrl_shp.ShapeName` を追加しました。`CubeSettings(name, values)` は
  `MainSettings(name, values, shape_type=ctrl_shp.names.CUBE)` に、`capture_cube_settings()` は
  `capture_main_settings()` に、`set_shape()` の `cube_settings=` は `main_settings=` に変更してください。
  `ControllerSettings.main` も `MainSettings` になりました。
  工程6-2対応の tools と一緒に Python を更新してください。シーンや個人設定の移行は不要です。

- `bdCtrlShp_DeformableFocusBoundingBox` の[調整枠の描画](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-16-5-変形版フォーカスの調整枠)で、
  変形だけが変わるときは頂点と辺を再利用します。Maya を終了し、使用するバージョンの
  `bdUtilNodes.mll` を更新してください。ノード名・型 ID・属性は同じで、シーンの移行は不要です。
  `getClassification` で判定するスクリプトは、この型だけ接頭辞を `drawdb/geometry/` から
  `drawdb/subscene/` に変更してください。

- `ctrl_shp` の[シェイプの一括置換](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-16-4-一括置換の高速化)で、
  設定の取得・復元と、通常版にない変形入力の確認を高速化しました。
  追加属性の保護と未接続の確認も効率化しました。既存の API、シーン、設定の移行は不要です。

- **削除範囲の変更**　`bd_util.maya.ctrl_shp.preview_shape()` と `set_shape()` の
  `shape_type=None` は通常版・変形版の Cube と同じ親のフォーカスを対象にします。
  全入出力を切断し、変形入力以外は警告します。従来の制限に依存するコードでは
  [未接続でフォーカスのない通常版に対象を絞って](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#通常版-cube-の削除と再作成)ください。
  フォーカスだけの親はエラーになるため、`set_focus(..., enabled=False)` で削除します。
  [両役の再作成](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程5-14-本体とフォーカスの一時保持)には
  削除前に取得した設定を渡します。変形入力以外の接続を戻すには削除を Undo してください。
  削除範囲を省略した MEL の `bdDeleteCtrlShpCubes` は従来の制限を維持します。
  既存の設定・シーンの移行は不要です。

- 変形入力で同じ配列内の別の要素を指定したとき、論理番号まで照合して接続を変更します。
  番号の異なる入力が以前のままの場合は、目的の番号を指定し直してください。

- [ラダーの方向ロック](bakedanuki/bakedanuki-util/docs/ui/README.md#ラダーの方向ロック)を追加しました。
  `ValueDrag` のラダー使用時は横で値、縦で段を操作し、半径3論理px内で0.2秒静止すると方向を選び直せます。
  情報窓は横移動時に左右、縦移動時に上下の枠を強調します。自動操作で方向を変えるときは、
  ボタンを押したままQtのイベントを処理し、`popup.info.direction` が `None` に戻ってから動かしてください。
  段高と戻りの遊びの既定値を24・3論理pxに戻しました。以前の高さと遊びを使う場合は
  `row_height=72, hysteresis=6` を指定してください。Step設定やシーンの移行は不要です。
- [情報窓](bakedanuki/bakedanuki-util/docs/ui/README.md#ラダーと現在値の配置)を
  カーソルの下に移し、現在値と変化量の文字幅に合わせて拡縮するようにしました。
  ラダーと情報窓の背景は不透明度75%です。重なる場合は情報窓を手前に表示します。
  左右に振り分ける `ValueDragInfo.display_beside()` を廃止しました。直接呼んでいた場合は
  `info.display(point, result, current=current, area=area)` に変更してください。
  戻り値は `None` です。候補一覧の配置は `ValueLadder.begin()` に任せます。
- [加算・乗算のラダー](bakedanuki/bakedanuki-util/docs/ui/README.md#ラダーの表示と操作感)を
  名前欄の左に固定し、赤い横線でカーソルの高さを示します。`ValueLadder.begin()` に
  省略可能な `label_left` を追加しました。単独利用時に省略すると、押下位置の左に固定します。
  `AdditiveDrag`、`MultiplicativeDrag` と `ValueDrag` で段高と遊びの既定値を72・6論理pxに変更しました。
  以前の感度を使う場合は `row_height=24, hysteresis=3` を指定してください。
  高さを7～12に指定している場合も `hysteresis=3` のように半段未満の値を明示してください。
- [`MayaAttributeRow.step_changed`](bakedanuki/bakedanuki-util/docs/ui/README.md#表示と入力の扱い)
  は、現在のStepと同じ数値を明示的に再入力して確定したときも一度通知します。
  操作元と異なるStepの行にも同じ設定を適用できます。設定やシーンの移行は不要です。
- [複合数値入力のTab移動](bakedanuki/bakedanuki-util/docs/ui/README.md#tab移動と入力欄からの範囲選択)
  では、TabとShift＋Tabで現在値だけを辿ります。Step・Slider・Min・Maxはクリックで操作できます。
  単体のStep欄とSliderのキー操作は従来どおりです。呼び出しや設定の変更は不要です。
- [`CollapsibleGroup`](bakedanuki/bakedanuki-util/docs/ui/README.md#折りたたみ可能なグループ) の見出しは
  開閉時の背景を周囲より少し暗い同色に揃え、クリック後の枠線をなくしました。
  矢印の向きで開閉状態を示します。操作や個人設定の変更は不要です。
- `FloatValueStepSpinBox` と `IntValueStepSpinBox` は、入力元の終了を値欄で受信して
  Step欄にも反映します。小数の表示単位の変更も同じ経路で受信します。
  再接続には従来どおり複合Viewの `set_source()` を使えます。設定の移行は不要です。
- `bd_util.maya.ctrl_shp` の[一括入力とドラッグ](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#一括編集と復旧)で
  通常版 Cube の本体と属性の取得を絞り、確認済みのプラグを読み書きに再利用します。
  確定時の再検証と一括 Undo／Redo は維持し、公開 API、設定、シーンの移行は不要です。
- **破壊的変更**　`bd_util.maya.ctrl_shp` の[値操作 API](bakedanuki/bakedanuki-util/docs/maya/ctrl_shp.md#工程4-7-四則演算入力と倍率編集)を改名し、旧名を廃止。
  `attribute_values()` は `get_values()`、`reset_attributes()` は `reset_values()` に置き換える。
  `set_attributes()` は `relative` 引数を外し、省略時・`False` 時は `set_values()`、
  `True` 時は `add_values()` を使う。`bdCtrlShpEditor` を使う場合は tools も同時に更新する。
  設定・シーンの移行は不要。
- `add_menu_section()`の見出しに`GroupBox`のタイトルと共通の不透明度（70%）を適用し、
  操作項目を見分けやすくした。既存コード・設定・シーンの移行は不要。
- `MiddleDragReorderTreeWidget`の中ドラッグで、非表示の兄弟を挟む行間の挿入先を
  次の表示行の直前に統一。最後の表示行の下は全行の末尾とし、同じ親の中で表示順が
  変わらない移動は通知しない。非表示の枝は単独の移動対象から除き、子が全て非表示の
  枝は自動展開しない。既存コード・設定・シーンの移行は不要。
- `bd_util.ui.qt.QComboBox`を、画面内で可能な限り全候補を表示する共通サブクラスへ変更。
  `EnumComboBox`と`BoolComboBox`にも適用し、画面を超える候補はQt標準でスクロールする。
  利用側の`setMaxVisibleItems()`は優先する。`qt.QtWidgets.QComboBox`は元クラスを維持し、
  型の同一性を確認していた処理は元クラスへの`isinstance()`／`issubclass()`へ変更する。
  UI再生成で反映され、scene・保存設定の移行は不要。
  2026-11-01、利用者からbdChannelBox経由の動作確認とcommit／push済みの報告を受け、
  本拡張を完了とした。利用者の確認Maya versionは未申告（参照commit: `1c3f0b3c`）。
- `bdControllerShape` のGear外周のTemplate区間を、歯先中央から次の歯先中央までの輪郭の実長で決めるよう変更。
  谷をTemplate区間、歯先を通常区間の中央とし、既定のRate 0.7ではTemplate 70%・通常30%となる。
  閉輪郭の始終端とWideの追加輪郭でも位相を保ち、内円のCircle規約、Rate 0/1・Invert、面のTemplateFill指定は維持する。
- `bdControllerShape.shape` を24種類の基本本体へ整理し、既定は `Cube`（12）とした。
  `axisSwap`、`wide`、`templateLine`、`templateLineRate`、
  `templateFill` を共通属性として分離する。Wide・Swapped・SquareTemplate専用の公開enumは設けない。
  全本体でWideを選べ、線と平面は帯、立体は面・曲面上の厚み0のフレームを両面表示する。
  本体のFillは帯だけへ適用し、穴は塗りも選択面も持たない。多面体の元稜線とColorCornerCubeの小四角は維持する。
  Sphereは3大円由来の帯の和集合とし、中央線・交差の継ぎ目・色境界線を消す。
  ColorSphereの単独帯は軸色、XYの重なりは黄、XZはマゼンタ、YZはシアン、XYZはグレーとし、
  混色の有効RGB成分は0.75とする。全球面を覆う幅でFill OFFなら通常3円へ戻す。
  正の幅のWide Cylinderは元の4母線を描かず、端円と帯の輪郭を残す。幅0は通常Cylinderの表示へ戻す。
  AxisSwapは主軸と補助軸を交換し、第3軸を反転する。Color系はPart・Finだけを交換する。
  軸属性値・AxisOffset・Axis系TRSと独立したCustom Boundsの意味は維持する。
- `bdControllerShape` の本体線と本体面を独立してTemplate表示にできるようにした。
  線の割合は既定0.7、0で全線通常、1で全本体線Templateとする。
  `templateLineInvert` は区間の通常・Templateをそのまま反転し、Rate 0/1も交換する。
  多角形・立体稜線、Line・CrossLine、円・Arcの論理区間ごとの割当てに従い、
  CrossArcのAtEndでも両円の4端を通常表示にする。
  Cube・ColorCube・ColorCornerCubeの稜線は保持したRateに従い中央をTemplate、両端を通常表示にする。
  Wide CrossLine3Axis系へPartを付けた場合は切取り後の本体終端を通常区間の端として扱い、
  PartTemplateの指定を本体の端へ引き継がない。
  尖り形状とCylinder・Coneの母線は端を通常、中央をTemplateとし、Arrowは先端・両肩を端点とする3経路の弧長を使う。
  `partTemplate` と `finTemplate` で各部品の線・面も個別にTemplate化できる。
  本体・各部品・GuideLine・OffsetLineの指定を独立させ、ColorCornerCubeのマーカーを保護する。
  Channel Boxは先頭の区切り直後へ軸2属性・AxisSwap・基本本体をまとめ、
  Fillの後へLine・Rate・Invert・Fill・Part・Fin・Guide・OffsetのTemplate8属性をまとめる。
  先頭を含む16本の区切り・16区画とし、AxisOffset・Direction・LengthはOffsetLine後・TRS前に残す。
- `bdControllerShape.partHeightScale` を追加し、Length・Width・Heightを独立した局所軸の倍率にした。
  Heightは符号を保ち、Arrow3Dの追加面と立体Part、OctahedronArrow本体へ適用する。
  Arrow3DのHeight 0はArrow2Dと一致し、ArcRadialでは法線、ArcAxialでは半径方向の高さを調整する。
- `bdControllerShape` の非Arc系の `AtEnds` に、代表用の `partPrimarySize` と
  その他用の `partOtherSize` を追加した。共通の `partSize` へ掛け合わせ、
  全11種類のPartの寸法を個別に調整できる。既定値は1と0.5で、両方1なら等サイズ、Otherが0なら代表だけを残す。
  0の配置は省略し、両方0なら本体・Fin・GuideLine・BoundsをPart OFFと同じにする。
  負値も許容し、配置ピボットとOffsetは維持する。AtEnd・AtApex・Arc系4基本形状では設定を保持して無視する。
- `bdControllerShape` のColor系本体は向きと軸色を固定したまま、
  `axis1` / `axis2` と `axisSwap` にPart・Finの配置姿勢だけを追従させる。
  回転無視・負スケールの絶対値化など、Color系の他の変形規則とPart・Finの対応本体は維持する。
  Arc系を除くPart対応本体の `AtEnds` は全11種類のPartで、追加倍率の既定値なら代表1つを標準サイズ、
  残りを0.5倍にする。配置ピボットとOffsetの距離、Arc系のサイズ規約は維持する。
- `bdControllerShape` のArc系をArcRadial・ArcAxial・CrossArcRadial・CrossArcAxialの4基本形状とした。
  通常版の基準円を主軸と第3軸の平面、中央方向を+主軸へ揃え、Cross版は主軸と補助軸の平面を追加する。
  角度は中央方向を固定して両端を対称に動かし、薄線本体のFillはPartだけへ適用する。
  Wideの幅0は対応する薄線本体の線・Part・Boundsと一致させ、Fin・GuideLineは4基本形状とも対象外とする。
- `bdControllerShape` の中央ガイドを `guideLine` / `guideLineTemplate`
  に統合し、十字付きの専用本体を整理した。
  ガイドは本体表面までとし、Square系、WideLine、WideCrossLine・Circleと各Swappedの
  Arrow先端接続、WideCircle系の内周停止、
  Color系の正側RGB・負側通常色と、ガイドだけのtemplate表示・選択不可に対応する。
  GuideLineのON/OFFはFinとOffsetLineの間に置き、Template指定は共通のTemplate区画へまとめる。
  `arcAngle` の既定値を180°に変更し、ColorCubeの正側3面のFillをRGB、負側3面を通常色にした。
- `Nodes()` の IDE 補完対象を、配布外の `bd_util_typing_config.pyi` で選択可能にした。
  IDE の `stubPath` から参照し、パッケージ更新後も利用者設定を保持する。
  同梱の `config` は標準値とテンプレートの置き場にし、標準値は `Maya2025Plus` とする。
  単一版と `Plus` 範囲の全6プロファイル、プロジェクト用・個人共通の設定手順を用意する。
  明示した `typing_maya_version` を最優先し、実行時の Maya 判定と `bdu.node_types` は維持する。
- Maya標準のパス選択へ`bd_util.maya.ui.get_open_file_names_near()`と
  `get_save_file_name_near()`を追加。複数追加・保存先指定をフォルダー選択と同じ
  初期寸法・操作起点・監視解除で扱う。Maya上のbakedanuki系UIの標準とする。
  Qt専用の`bd_util.ui`のAPI、JSON・scene・保存設定の形式は維持する。
- Maya標準のフォルダー選択を操作起点へ配置する
  `bd_util.maya.ui.get_existing_directory_near()`を追加。
  `fileDialog2`の表示中だけ対象画面を捕捉し、指定寸法と画面端補正を適用する。
  外部APIが所有するQt画面向けに`bd_util.ui.place_dialog_near()`も公開する。
  既存のQt版フォルダー選択APIとJSON・設定の形式は維持する。
- 操作位置へ表示する既存フォルダー選択API`get_existing_directory_near()`を追加。
  Qt版のフォルダー選択と通常の移動操作を使用し、取消時は空文字を返す。
  ファイルやフォルダーの作成は行わない。既存API・scene・保存設定の移行は不要。
- 操作位置へ表示するQt画面APIへ`warning_near()`と`get_open_file_names_near()`を追加。
  警告の標準ボタンと、Qt版の既存ファイル複数選択を扱える。
  `exec_dialog_near()`の実行中に対象ダイアログ配下へ表示されるQt標準確認も、
  元の操作位置へ配置する。標準の上書き確認と選択結果は維持する。
  `DialogAnchorTracker`でマウス位置とキーボード操作元の中心を使い分けられる。
  既存API・scene・保存設定の移行は不要。
- 共有`bakedanuki`メニューと各categoryを`tearOff=True`で作成するよう変更。
  既存メニュー配下の配置でも、先頭の点線からMaya標準の独立Windowへ切り離せる。
  切り離し側の項目・設定は元メニューに同期し、元メニューの破棄で終了する。
  Maya再起動またはメニュー再生成で反映する。scene・保存設定の移行は不要。
- `bd_util.maya.ui.register_menu_item()`へスクリプト文字列と
  `source_type="mel" | "python"`を追加。文字列と言語をMayaへ直接登録し、
  Shelfやマーキングメニューに保存できる起動コマンドを扱える。
  既定はPythonで、引数なしのPython関数による既存の登録も維持する。
  関数にMELを指定した場合と空のスクリプトは拒否する。scene・設定の移行は不要。
- `bd_util.maya.node.inspection.inspect_scalar_attributes_by_type()`を追加。
  ノードを作成せず、抽象型を含む登録済み型の標準scalar属性・正式path・表示名・
  既定のkeyable／channelBoxフラグを取得する。配列配下・非対応型・個別ノードの追加属性は
  含まない。既存のノード調査APIとscene・保存設定の移行は不要。
- `RadioButtonSweep`と`CheckBoxSweep`の`add_button()`へ
  `apply_unchanged=False`と`group=None`を追加。基準の表示と同じ状態も明示要求でき、
  開始ボタンと同じgroupの登録だけになぞり入力を限定できる。
  ラジオ版には`on_change: Callable[[], None]`も追加し、入力先に表示同期を委ねられる。
  明示入力は一ドラッグ中に同じボタンへ一回だけ送り、通常クリック・キー入力と
  引数を省略した既存動作を維持する。scene・保存設定の移行は不要。
- `FloatSliderSpinBox`の`single_step`既定を`None`へ変更し、生成時に
  `unit_kind="angle"`なら1、通常数値・距離なら0.1を表示単位の刻み幅に使う。
  明示指定したstepは優先し、Slider分割数・小数精度・単位変更時のstep数値は維持する。
  従来の角度0.1刻みを使う場合は`single_step=0.1`を指定する。
  他のViewが明示して渡すstepは変更しない。scene・保存設定の移行は不要。
- 複数属性のscalar値Pasteで、候補Storeの構築中だけnode操作オブジェクトを共有。
  指定pathへの絞込み・一値の複数path展開後の属性数で判断し、単一属性は従来の経路を使う。
  共通の書込み計画へ渡す前に共有索引を解放し、初期除外・書込み順・定義変更の検出・
  削除監視・Undo・失敗復旧を維持する。公開API・scene・設定・clipboardの移行は不要。
- `bd_util.maya.ui.shared_scalar_plug_nodes()`を追加。明示した同期的な構築範囲内で、
  scalar resolverが同一実体の`NodeOperator`と`ModifierManager`を共有する。
  同じフルパスの連続指定では、直前の実体の現在の名前とDAG経路を照合し、
  一致した場合だけ名前の再検索を省く。経路変更時は以後のwrapperを作り直す。
  属性path・型は毎回照合し、値・監視・検証・Undoの境界は維持する。
  入れ子は独立し、例外時も索引を解放する。既存呼出し・scene・設定の移行は不要。
- scalar値Pasteの対象ごとに重複していたenum定義・値の検証を、直後の共通書込み処理へ
  集約。操作開始・書込み直前・同値対象も含む終了検証、削除監視、Undoと復旧は維持する。
  定義変更の文言は対象側になり、複合異常では接続・状態変化を先に報告する場合がある。
  `enum_validation`の既定と適用規則、clipboard形式は変更せず、移行は不要。
- 複数enum属性の書込みで、同じ事前検証・書込み直前の段階内にあった対象値・定義の
  二重確認を共通の書込み計画へ集約。操作開始・各書込み直前・終了時の検証範囲、
  定義変更の検出、Undoと失敗復旧は維持する。定義と接続が同時に変わった場合は
  接続変化やそれに伴う状態変化を先に報告することがある。公開API・scene・設定の移行は不要。
- `inspect_scalar_attribute_types()`と`ScalarAttributeTypeInfo`を追加。
  正式path・scalar型だけを取得し、表示名・表示フラグ・値を読まずに操作対象を照合できる。
  属性解決・型分類・入力順・重複排除は`inspect_scalar_attributes()`と共有する。
  `bd_util.maya.ui.shared_plugs_lifetime()`の範囲内で生成した
  `monitor_lifetime=True`の複数Bindingは、nodeごとの削除callbackを共有する。
  各対象の削除履歴・全件検証・Undo・失敗復旧と、書込み中の監視保持を維持する。
  購読の終了は各Bindingの`dispose()`に従い、他の購読者やUndo後の新しいBindingを無効化しない。
  `MayaCallbackRegistry.remove_many()`で複数IDの解除をまとめ、残る登録順を維持する。
  既存APIの指定・scene・設定の移行は不要。
- scalar入力の書込み可否検証で、未接続かつ入力状態の追跡が不要な対象は
  表示用の属性名・状態データを生成せず、実体・自身と祖先のlock・writable・
  Mayaの変更許可を毎回確認する。接続または入力状態の追跡がある対象は
  従来の詳細検証を使い、代表と対象が同一なら可否の二重確認を省く。
  全件事前検証、書込み直前の再確認、削除監視、Undoと失敗復旧は維持する。
  公開API・scene・保存設定の変更や移行は不要。
- scalar数値の範囲検証を表示情報の生成から分離し、多数対象の入力時に
  単位表記・表示倍率・Presentationを繰り返し組み立てる処理を削減。
  hard limitは検証のたびに取得し、型固有の範囲・公開単位・格納精度・単位変更の検出を維持する。
  公開API・表示・Undo・失敗復旧の仕様は変更せず、scene・保存設定の移行は不要。
- `FloatSlider`・`IntSlider`へ読取り専用の`is_wheel_editing`を追加。
  wheelの開始・値要求・終了通知中だけTrueとなり、終了・例外後はFalseへ戻る。
  利用側で対象の準備寿命を分けるための情報で、既存の入力・Undo・focus仕様は維持する。
  scene・保存設定の移行は不要。
- 複数scalar Bindingと単一整数Bindingへ`monitor_lifetime=False`を追加。
  `monitor=False, monitor_lifetime=True`では値通知を同期せず、node単位の軽い監視で
  削除履歴だけを保持する。監視は表示用Registryから独立し、外部からの監視解除中も保つ。
  書込み・復旧前と同値対象を含む終了時に消失を確認し、同名再作成へ追従しない。
  書込み中のdisposeは入力を即停止し、復旧が終わるまで削除監視だけを保持する。
  既定の監視仕様とPasteの公開APIは維持し、scene・設定の移行は不要。
- scalar値Pasteは対象ごとに独立した一時Storeを使い、表示用Binding・ViewModel・
  Signal・連続編集用Undo管理を生成せずに既存の値変換と書込み準備を利用する。
  `apply_plugs_values()`と検証・書込み・Undo・失敗復旧の処理を共有し、
  候補件数、除外理由、`enum_validation`を含む公開APIと適用規則を維持する。
  操作中の対象削除を記録し、同名で再作成された別実体へ追従しない。
  外部処理による削除・再作成自体は復旧対象外とする。
  UI・scene・保存設定・clipboard形式の変更や移行は不要。
- `MayaChannelStateBinding`の重複判定と通知対象の探索を実体索引へ変更し、
  多数属性のlock・表示状態編集に伴う全対象の繰り返し走査を削減。
  hashが同じ別nodeを混同せず、削除履歴、親lock判定、Undo、失敗復旧、callback本数を維持する。
  `MayaCallbackRegistry`も登録IDの所属判定を索引化し、登録順・逆順解除と再入時の扱いを維持する。
  公開API・UI・scene・保存設定の変更や移行は不要。
- `apply_plugs_values(..., enum_validation="operation")`を追加。
  `apply_scalar_value_transfer()`、`apply_scalar_value_transfer_to_paths()`、
  `apply_scalar_value_to_paths()`も同じ指定を受け付ける。
  enum定義を開始時の整数値・項目名の対応へ固定し、書込み直前の基準と当該対象、
  終了時の全対象を新しく読み直して比較する。別実体のカスタムenumも全件再取得の
  繰り返しを減らせる。既定の`"per_write"`は従来どおり維持する。
  後続・既適用・readonly・同値対象や別行の変更検出が終了時まで遅れる場合がある。
  不一致では同じUndo／復旧処理内で値の復旧を試みるが、外部callbackの副作用と
  定義そのものは戻さず、復旧不能時はエラーにする。scene・設定の移行は不要。
- `MayaEnumPlugsBinding`の定義検証で、`MPlug.attribute()`の`MObject`実体を
  共有する対象の定義取得をまとめる。検証のたびに定義を新しく取得し、標準属性や
  動的属性という区分だけで不変とは扱わない。同名・同内容でも別実体は個別に検証する。
  定義変更の検出、Undo、途中失敗の復旧は維持する。別実体のカスタムenumだけを
  集めた場合の取得数は減らない。公開API・UI・scene・設定形式の移行は不要。
- 複数scalar Bindingへ`monitor=False`を追加。同期的な一括操作で監視を登録せず、
  既存の型・範囲検証、Undo、失敗復旧を利用できる。既定は従来どおり監視する。
  `inspect_scalar_attributes(..., paths=...)`で指定属性だけを取得できる。
  選択・Binding・一括編集の重複判定を実体索引で行い、多数対象の二重走査を削減。
  値Pasteも必要な属性だけを取得し、一時Bindingの監視を作らない。
  APIは追加のみで、scene・保存設定・clipboard schemaの移行は不要。
- `EnumComboBox`で同じ項目を明示的に選び直した場合も入力handlerへ通知する。
  値が変わる一回の操作は一回だけ通知し、外部同期は入力として扱わない。

- `MayaIntPlugBinding`／`MayaIntPlugsBinding`と整数値Pasteに`edit_connected`と
  `key_animated`を追加。既定の読み取り専用は維持し、明示指定で時間カーブ・SDK・
  short／longのAnimation Layerを既存型と同じ規則で編集する。
  整数カーブの小数補間をKey Alteredと誤認せず、32-bit端でも1の差を識別する。
  `IntSpinBox`はEnterを欄内で受理し、`select_all_on_mouse_focus`で初回クリックの
  全選択を指定できる。scene・保存設定・clipboard schemaの移行は不要。
- `inspect_scalar_attributes()`とscalar値搬送でbyte・short・longを整数値のまま扱う。
  `MayaIntValueEdit`と`MayaIntOffsetEdit`を公開し、複数属性への整数入力と一回Undoに対応。
  Clipboard書込みschemaはversion 3へ変更し、旧version 1・2は読み込める。
  旧版アプリへ新しいコピー内容を貼り付ける場合は、利用側を更新する。
  sceneと保存設定の移行は不要。
- `BytePlugOperator.get()` はMayaのbyte値128～255を符号反転せず返す。
  従来の負値を前提にした呼び出しは、byte属性の実値を使うよう修正する。
- `bd_util.py.path.icon_path(module_file, file_name)`を
  `resolve_relative_path(base_file, relative_path)`へ改名し、画像用途に限らないAPIとした。
  旧名は削除したため、importと呼び出し名を変更し、キーワード指定は
  `module_file`から`base_file`、`file_name`から`relative_path`へ置き換える。
  パスの組み立て方と戻り値型は維持し、scene・保存設定の移行は不要。
- `Nodes` の操作入口を保持する推奨変数名を `nodes` から `bd_nodes` へ変更。
  README、docs、サンプル、内部コードとテストを統一した。
  `Nodes` のクラス名と既存の公開 API は維持するため、利用者のスクリプトの修正は不要。
  推奨名に揃える場合は、操作入口を保持する変数とその参照だけを変更する。
- `installer.py` は `MAYA_ENV_DIR` と共通 `Maya.env` の探索順を考慮する。
  既存ファイルの変更時は元の内容をバックアップし、BOM・改行を維持して
  一時ファイルから置き換える。複数の `MAYA_MODULE_PATH` 定義と保存競合は拒否する。

- `bdControllerShape` の既定形状を `Cube`、既定の `boundsMode` を
  `ShapeCentered` に変更した。
- `bdControllerShape` の `Arrow3D` Partは直交する薄い三角面で描き、
  `OctahedronArrow` のFinは本体と重ならない面だけを塗る。
- `bdControllerShape` の選択色をビューポートごとの Selection Highlighting 設定に従わせ、
  オフでは通常色と軸色を保つ。
- `bdControllerShape` の基準軸を主軸 `+X`・補助軸 `+Y` の右手系へ変更した。
  通常の `Square`・`Circle`・Arc系はXZ面、AxisSwap状態はYZ面を基準とし、
  `shape1stAxis` / `customBounds1stAxis` の既定値を `+X` に変更した。
  形状と Custom Bounds の Axis 系 X/Y/Z は主軸／補助軸／第３軸に対応し、
  `+3rdAxis` は「主軸 × 補助軸」の正方向とする。旧計算仕様は残さない。
- Maya上部の共有メニュー表示名を`bd`から`bakedanuki`へ変更した。
  内部UI名と所有権タグは維持し、既存セッションのメニューも再登録時に表示名を更新する。
  sceneと保存設定の移行は不要。
- `bakedanuki`メニューの起動時表示設定をMayaの`optionVar`から
  `prefs/bakedanuki/menu.json`の`show_menu_on_startup`へ移した。
  既存の`optionVar`は専用ファイルがない場合に読み取る。旧JSONキー`auto_install`も
  読み取り、次の切り替えまたはinstaller再D&Dで新しいキー名へ保存する。
  チェック操作とinstallerは`savePrefs`を呼ばず、Mayaの一般設定やShelfを
  明示的に保存しない。
- `MouseFocusSelectAllDoubleSpinBox`を使う数値欄は、通常Enter・テンキーEnterの
  確定操作を欄内で受理し、Mayaの親Windowのshortcutへ伝播させない。
- `Transform`／`Joint` の `round_translate()`、`round_rotate()`、
  `round_rotate_axis()`、`round_joint_orient()` は、Python の偶数丸めから
  十進の四捨五入へ変更する。従来の偶数丸めが必要な呼び出しは、
  `round()`で目標値を計算して対応する`set_*()`へ渡す方式へ移行する。
  既定の桁数の基準は従来どおり cm／度とし、
  `rounding_unit="display"` で現在の Maya 表示単位を指定できる。
  scene・設定の移行は不要。
- `StringLineEdit`はマウスでフォーカスを得た最初の左クリック後に文字列を全選択する。
  `select_all_on_mouse_focus=False`で無効化でき、設定の取得・変更も可能。
- `StringLineEdit`は通常EnterとテンキーEnterの確定キーをView内で処理し、
  フォーカス取得時と確定前に正本を再読込みする。UIの編集失敗は`edit_failed(str)`で
  通知し、確定値へ表示を戻す。プログラムからの変更要求は従来どおり例外を返す。
  親WindowのEnter処理に依存する利用側は、必要な処理を明示signalへ接続する。
  scene・設定の移行は不要。
- `StringLineEdit`へ`follow_source_during_edit`を追加。指定したViewでは、編集中に
  正本の確定値が変わると未確定入力を破棄して最新値を表示する。複数Maya属性では
  後続対象だけの値変更も対象とし、入力可能なままの状態通知では入力を維持する。
  既定の競合保持動作は維持し、scene・設定の移行は不要。

### Added

- `bd_util.py.path.open_path_in_explorer()`を追加。bakedanuki系の共通仕様として、
  ファイルは親フォルダーで選択し、ディレクトリは中身を表示する。
  「パス」メニューを追加する`bd_util.ui.add_path_actions()`と、
  標準コピー操作を保持する読み取り専用欄`PathLineEdit`を公開する。
- Qtモーダル画面を指定したグローバル座標付近へ配置する`exec_dialog_near()`を追加。
  操作したモニターの作業領域へ外枠まで収め、過大な画面だけ縮小する。
  所有タイマーによる表示直後の補正を行い、終了・例外時に監視と制約変更を解除する。
- Qt版の保存先選択を同じ配置で開く`get_save_file_name_near()`を追加。
  初期フォルダー・ファイル名・拡張子・上書き確認を扱い、ファイルへの書込みは呼出し元へ委譲する。
- `MayaIntPlugBinding`／`MayaIntPlugsBinding.hard_limits`を追加。
  代表属性へ明示された下限・上限を取得し、型固有範囲とsoft limitを区別する。
  byteの型既定の全範囲0～255だけは両側未指定扱いとし、両側hard limitを使う整数Sliderの
  選別に対応する。既存の値検証と設定形式は維持し、移行は不要。
- 整数用の`IntSliderSpinBox`と`IntRangeSliderSpinBox`を追加。
  前者はSliderと値欄の並び順を選べ、後者は`[Min][Slider][Max][値][Step]`で
  View固有の操作範囲と正の整数Stepを編集する。既存の整数連続Undo基盤を利用する。
  `UiStateManager.register_int_range_slider_spin_box()`でMin・Max・Stepだけを
  JSON整数として保存・復元できる。既存の設定形式・sceneの移行は不要。
  操作サンプルは`bd_util._sample.maya.ui.int_sample.range_slider.show_demo()`。
- `IntSlider`と`IntViewModel`の連続編集APIを追加。整数演算で32-bit範囲を写像し、
  Maya正本・Python正本とMaya同期のドラッグを一回Undoにまとめる。
  floatと共通のUndo管理で操作切替・時刻移動・監視解除にも対応する。
  `int_sample.slider.show_demo()`で操作確認できる。既存API・scene・設定の移行は不要。

- `IntStepSpinBox`・`IntValueStepSpinBox`に、加算と10倍・整数除算による整数Step入力を追加。
  任意の正整数を入力でき、下限1、上限を超える増加は無効とする。
  `IntStepProfile`／`IntStepSetting`と`UiStateManager.register_int_step_profile()`で
  整数設定を独立したversion 1形式で保存する。`int_sample.step.show()`で確認できる。
  既存API・scene・保存設定の移行は不要。

- Python整数を正本としてQtとMayaのbyte・short・longを同期する`MayaIntBinding`と
  `MayaIntPlugView`を追加。初期同期はPythonからMayaへ適用し、Maya入力はsetterを通す。
  型範囲・hard limit・lock・接続による同期失敗ではPython値を維持し、状態と例外を公開する。
  Undo／Redoの復元中は追加書込みを保留して履歴を維持する。
  `int_sample.maya_view.show_demo()`で操作確認できる。既存API・scene・設定の移行は不要。

- `bd_util.maya.ui` に、byte・short・long属性用の
  `resolve_int_plug()`、`MayaIntPlugBinding`、`MayaIntPlugsBinding`を追加。
  単一属性とcompound子属性の監視、型固有範囲とhard limitの検証、
  複数属性の一括入力とMaya Undoに対応する。入力接続中は読み取り専用とし、
  既存scene・設定の移行は不要。
- `bd_util.py.path.resolve_relative_path(base_file, relative_path)`を追加。
  基準ファイルと相対pathから同梱リソースの絶対pathを解決し、
  tools・rigなど複数packageで共用できる。対象の検証・UI登録・状態の保存は行わない。
- 共有メニューの`register_menu_item()`に、省略可能な`icon_path: str | Path | None`を追加。
  画像の絶対pathをMayaへ渡し、再登録で画像の更新・解除も反映する。
  画像の欠落・破損では警告して画像なしで登録し、実表示はMayaの標準設定に従う。
  既存呼出しとscene・保存設定の移行は不要。
- `bakedanuki`共有メニューの配置先を`prefs/bakedanuki/config.toml`の
  `[menu].parent_menu`で指定できるようにした。キーがなければ最上位メニューに表示し、
  既存メニューのUIパスを指定するとその直下に配置する。個人用ファイルはMayaの
  設定ディレクトリへ初回だけ自動作成し、`BAKEDANUKI_CONFIG_FILE`で指定した
  外部TOMLを優先する。
- 共通配布ルートに `uninstaller.py` を追加した。現在の Maya が読む `Maya.env` から
  実行元の `modules` パスだけを確認後に解除する。共通ルートの同梱packageは
  次回起動からまとめて無効になり、配布ファイル・scene・個人設定は維持する。

- `bdControllerShape.shape` に24基本本体を定義した。Gearを一覧の先頭、Cubeを
  初期値とし、Wide・AxisSwap・Template表示・塗り・11種類のPart・Fin・GuideLineを共通オプションで組み合わせる。
  角度固定のCircle系、角度を変更できるArc系、四角断面を接合した3軸Wide本体、
  部分template・軸色を1つのshapeで描画する。Gearの内円は穴として残し、
  付属Part・Finにも塗りを適用する。template指定の線と面は選択不可にする。
- 共有`bakedanuki`メニューへ起動時自動表示のチェック項目を追加。既定はONで、OFFは次回起動から
  各packageの自動登録を抑止する。設定はMayaバージョンごとのユーザー設定へ保存する。
  共通`installer.py`の再D&Dでは、Module pathが登録済みでも確認後にONへ戻せる。
  既存設定がない環境ではONとして扱い、移行操作は不要。
- `bd_util.maya.ui`へ複数packageで共有する`bakedanuki`メインメニュー登録APIを追加。
  owner単位の解除、同一項目の再登録、batch時のUI作成抑止に対応する。
  利用者の`userSetup.py`、設定、sceneの移行は不要。
- `bd_util.maya.node.node_display_name()`を追加。一意なDAGノードは短名、同名ノードや
  インスタンスは指定したフルパス、DGノードはノード名をUI表示用に返す。
  追加APIのためscene・設定の移行は不要。
- `UiStateManager.register_combo_box()`を追加。候補の一意な文字列`itemData`を
  保存し、表示名や候補順が変わっても選択を復元する。保存値が現行候補にない場合は
  初期選択を維持する。既存の設定形式はそのまま利用でき、移行は不要。
- `bdUtilCommands`に`bdSetTranslateCompensateChildren`、
  `bdSetRotateCompensateChildren`、`bdSetRotateAxisCompensateChildren`、
  `bdSetJointOrientCompensateChildren`と型付きfacadeを追加。直接の子を補償し、
  local属性値またはworld位置・固定XYZ順の最終姿勢を設定する。移動のcm・回転の度と
  Maya表示単位を選べ、回転では子のworld位置を維持するかと子Jointの補償属性を選べる。
  複数ノードを一回のMaya Undoで処理する。追加APIのためscene・設定の移行は不要。
- `Transform`／`Joint`にsceneを変更せずlocal属性値とworld位置・固定XYZ順の
  最終姿勢を換算する`convert_transform_space_values()`を追加。
  `Joint`の`jointOrient`にも対応する。追加APIのためscene・設定の移行は不要。
- Bindingを持たない数値入力にも初回クリック時の全選択を利用できるよう、
  `MouseFocusSelectAllDoubleSpinBox`を`bd_util.ui`へ公開。既存の
  `FloatSpinBox`と`FloatStepSpinBox`の値管理は変更しない。
- `bdUtilCommands` に `bdSetRotationPreservingPose` と型付き facade
  `set_rotation_preserving_pose()`を追加。Transform／Joint の回転属性群へ共通の
  XYZ 値を設定し、別の属性群で差分を吸収して現在の姿勢を維持する。
  Joint は `rotateAxis` と `jointOrient` 間の補償にも対応する。
  複数ノードを一回の Maya Undo で処理し、途中失敗時は全体を復旧する。
  追加 API のため既存 scene・設定の移行は不要。
- Python プラグイン `bdUtilCommands` に、複数の Transform／Joint を対象とする
  `bdRoundTranslate`、`bdRoundRotate`、`bdRoundRotateAxis`、
  `bdRoundJointOrient` を追加する。NodeOperator の子補償を利用し、
  一回の Maya Undo／Redo と途中失敗時の復旧に対応する。型付き facade は
  `bd_util.maya.mpx_cmd.round_transform` から利用できる。
- `bd_util.maya.rounding` に十進四捨五入と Maya の cm／度・表示単位での
  丸めを共通化し、既存の数値属性 Binding と NodeOperator で共有する。
- `Transform`／`Joint`に`consolidated_rotation_values()`を追加。既存の回転集約と
  同じ検証・合成で集約先の角度をscene変更なしに取得し、Maya標準Undoを使うUIでも
  回転値を集約できる。既存API、scene、設定の移行は不要。
- `MayaFloatRoundEdit`を追加。複数float属性の各実値を現在の表示単位で十進四捨五入し、
  `apply_plugs_values()`から一括適用できる。0桁と正負の中間値、1回Undo・同値時の
  無Undoに対応する。公開APIの追加で、scene・設定の移行は不要。
- `selected_node_names(limit=...)`を追加。選択中の重複しないobject nodeが指定数に
  達した時点で取得を終える。省略時の全件取得、選択順、component・plugの除外、
  DAG instanceの重複除去は従来どおり。scene・設定の移行は不要。
- bool・float・enumの複数Maya属性Bindingと三つのscalar値貼り付けAPIへ
  `edit_connected=False`を追加。指定時は通常時間カーブ・SDK・Animation Layerに
  Maya標準の値入力を行い、時間キーとLayerはAuto Keyへ連動する。SDKは一時値のみ
  変更し、constraintを含む駆動とその他の未対応接続は編集しない。途中失敗では
  値と自動キー変更を復旧する。`MayaPlugTargetState.edit_description`と
  接続構成の入力不可理由を返す`connected_plug_edit_reason()`も公開する。
  既定の接続属性は読取り専用のまま。従来の常時キー編集は`key_animated=True`を
  維持し、標準入力へ移行する利用側は`edit_connected=True`へ置き換える。
  両方の同時指定は`ValueError`。scene・設定・clipboard schemaの移行は不要。
- `MayaNodeNameStore`と`MayaNodeNameBinding`を追加。単一の既存ノード名を正本とし、
  既存`StringLineEdit`と`StringLabel`から編集・共有表示できる。namespaceを維持し、
  Mayaの採番後の確定名、外部リネーム、Undo／Redo、編集可否、削除による終了を扱う。
  Shape名の追従は`rename_shapes=False`で抑止できる。固定ノードの編集サンプルを追加。
  既存API・scene・設定の移行は不要。
- `MayaPlugInputState`へ`driven_key`、`expression`、`animation_layer`、
  `animation_clip`、`muted`、`key_altered`、`nonkeyable`を追加。
  特殊な直結元、muteの有効状態、現在値とカーブ評価値、keyableフラグを読み取る。
  既存scene・設定の移行は不要。入力状態を網羅的に分岐している利用側は
  新しい7種類を扱うよう更新する。
- `MayaPlugTargetState.is_locked`で属性自身とcompound祖先の実効ロック状態を公開。
  入力接続の分類には`pair_blend`と`constraint`を追加し、直結元のノード型で
  親compoundへの接続も判定する。既存の`connected`はその他の接続を示す。
  scene・設定の移行は不要。利用側で入力状態を網羅的に分岐している場合は
  新しい2種類を追加する。
- Mayaの複数属性Bindingに`track_input_state`を追加し、各対象の
  `MayaPlugTargetState.input_state`で現在キー・時間カーブ・その他接続・未接続を
  読み取れるようにした。`inspect_plug_input_state()`も公開し、時刻・キー編集・
  接続変更に追従する。既定は追跡しないため既存利用側の動作は維持する。
  scene・設定の移行は不要。
- `nodes.create` に namespace 付きの名前と `namespace=` 指定を追加。
  未作成の namespace はノード実行時に作成し、Undo / Redo へ含める。
  `Nodes(namespace=...)` と `nodes.set_namespace()` で以後の作成先を設定でき、
  個別の `namespace=` または namespace 付きの名前を優先する。
- `node.move_to_namespace(namespace)` と
  `nodes.move_to_namespace(targets, namespace=...)` を追加。
  複数ノード版は `NodeOperator`・ノード名・`MObject` を混在して指定でき、
  全対象を検証した後に同じ `ModifierManager` の DG バッチへ移動を予約する。
- `inspect_scalar_attributes()`と状態Binding、複数属性編集、scalar値搬送へ
  単一typed string属性を追加。`MayaStringValueEdit`と
  `StringLineEdit.setValueRequestHandler()`を公開する。Clipboardの書込みschemaは
  version 2とし、従来のversion 1は引き続き読み込む。既存sceneの移行は不要。
- `MayaStringPlugsBinding`を追加。複数の単一typed string属性を先頭の値を代表として
  読み、明示入力時だけ編集可能な対象へ一回のUndoで適用する。混在、同値統一、
  空文字、対象ごとの編集可否、途中失敗の復旧、外部変更中の入力保護に対応する。
  複数jointの`.otherType`を対象とするサンプルを追加。既存scene・設定の移行は不要。
- 単一string値のMVVM基盤を追加。Python属性またはMaya typed string属性を正本とし、
  一行入力、共有ラベル、外部変更、Undo / Redo、編集中の競合検出に対応する。
  `joint.otherType`のサンプルを含む。Maya未設定値は空文字として扱い、
  既存API・scene・設定の移行は不要。
- `FloatSpinBox`と`FloatStepSpinBox`へ`select_all_on_mouse_focus`、
  `select_all_on_mouse_focus()`、`set_select_all_on_mouse_focus()`を追加。
  有効時は入力文字をマウスで初回フォーカスした左クリックだけ全選択し、再クリック、
  ドラッグ選択、矢印操作はQt標準動作を維持する。既定値は`False`。
  `FloatValueStepSpinBox`は値欄とStep欄を個別指定でき、`FloatSliderSpinBox`も値欄へ指定できる。
- `bd_util.ui.FloatStepProfile`、`FloatStepSetting`と
  `UiStateManager.register_float_step_profile()`を追加。任意の文字列keyと
  `number`／`distance`／`angle`の組ごとに、丸め前の正の有限Stepを保持する。
  複数項目の置換は一度だけ通知し、version付きJSONとして一つのUI stateへ保存する。
  不正な個別項目だけを除外し、未知versionや壊れたprofileは同じmanagerの他状態へ
  影響させず削除する。正本値、scene、Undo履歴は扱わない。
- `bd_util.maya.node`へ`ScalarAttributeDisplayFilter`、
  `matches_scalar_attribute_display_filter()`、`filter_scalar_attribute_paths()`を追加。
  scalar属性を`all`、`visible`、`keyable`、`channel_box`、`hidden`の共通規則で分類し、
  入力順を維持した正式pathを取得できる。sceneとclipboard schemaの移行は不要。
- `bd_util.ui.JsonClipboard`を追加。version付きの利用側schemaをcustom MIMEと
  marker付き`text/plain`へ同時保存し、別processでも復元できる。読込時は容量、UTF-8、
  JSON構文、重複key、非有限値を検証する。
- `bd_util.maya.ui`へ`MayaScalarValueTransfer`、型付きsnapshot、
  `MayaScalarValueClipboard`、取得・JSON変換・同path一括適用APIを追加。
  bool・数値・距離・角度・enumを公開単位で搬送し、正式な相対属性pathと型で照合する。
  欠落・型違い・enum定義違い・readonly属性を対象外として返し、適用対象は全件事前検証、
  一回Undo、途中失敗復旧で確定する。sceneと保存設定の移行は不要。
- `bd_util.maya.ui.apply_scalar_value_to_paths()`を追加。一つの型付き搬送値を、
  複数nodeの明示した複数正式pathへ展開する。数値・距離・角度・boolは同じ型区分、
  enumは同じ整数値・項目名定義だけを対象とし、既存の対象外理由・全件事前検証・
  一回Undo・途中失敗復旧を共用する。clipboard schemaと既存APIの移行は不要。
- `bd_util.maya.ui.capture_all_scalar_node_values()`と
  `apply_scalar_value_transfer_to_paths()`を追加。前者はnodeの対応scalar属性を表示状態に
  依存せず一括取得し、後者は複数搬送値から指定した正式pathとの共通部分だけを複数nodeへ
  適用する。clipboardにない指定pathは対象外理由へ含め、行順による対応付けは行わない。
  clipboard schemaと既存sceneの移行は不要。
- `UiStateManager.register_checkable_action()`を追加。checkableな`QAction`のチェック状態を
  他のWidget内部状態と同じMaya用INIへ保存し、dockable UIのclose・復元・Maya終了処理へ
  統合できる。既存のsettings pathと登録APIの動作は維持する。
- `MayaFloatOffsetEdit`を追加し、複数の数値属性群へ各現在値を保った同じ公開単位の増減量を適用する。
  `apply_plugs_values(..., edit_session=...)`で複数行の連続入力を1回のUndoへまとめられる。
  `FloatSpinBox`、`FloatSlider`、`BoolCheckBox`、`EnumComboBox`には任意入力handlerを追加し、
  利用側が既存Viewの入力を選択属性などの一括操作へ委譲できる。Sliderは編集開始・終了も通知する。
  handlerを設定しない既存動作は維持し、scene・設定の移行は不要。
- `bd_util.maya.ui.apply_plugs_values()`と`MayaBoolValueEdit` /
  `MayaFloatValueEdit` / `MayaEnumValueEdit`、union型`MayaPlugsValueEdit`を追加。
  複数のBindingへ異なる公開単位の値を渡し、距離・角度・数値・bool・enumを
  全件事前検証、一回Undo、全行の途中失敗復旧でまとめて確定できる。
  既存の型・範囲・readonly規則を共用し、重複対象を変更前に拒否する。
  従来の単一Binding API・scene・設定の移行は不要。
- `bd_util.ui.CheckBoxSweep`を追加。チェックボックスの押下時がOFF・混在ならON、
  ONならOFFへなぞった対象を揃える。同じ対象は一操作一回だけ入力し、
  `add_button(..., on_change=...)`でBindingなどへ明示入力を委譲できる。
  マウス追跡と中断処理は`RadioButtonSweep`と共用し、既存の公開APIを維持する。
- `MayaChannelStateBinding.set_locked()`へ任意の`edit_session`引数を追加し、
  複数行のlock変更も共有Undoに対応。省略時の動作は維持し、既存呼出し・scene・設定の移行は不要。
- `bd_util.ui.RadioButtonSweep`を追加。標準ラジオボタンへ任意参加の左ドラッグ選択を
  追加し、表示範囲内の通過順判定、通常クリック・キー入力、中断と監視解除を扱う。
- `bd_util.maya.ui.MayaEditSession`を追加。複数の入力先へまたがる書込みを一回の
  Undoにまとめ、差分の初回書込みまでchunkを遅延し、再入した終了要求は書込み後に処理する。
  `MayaChannelStateBinding.set_display_state()`へ任意の`edit_session`引数を追加。
  引数省略時の一回Undoは維持し、既存呼出し・scene・保存設定の移行は不要。
- `MayaChannelStateBinding`を追加。複数scalar属性のKeyable / ChannelBox / Hideと
  lockを値入力から独立して編集できる。混在表示、操作別の編集可否、親lockの説明、
  差分だけの一回Undo、途中失敗の復旧、外部変更の同期、callback解放に対応する。
  enumの項目定義が異なる対象も扱える。HideはChannel Boxの公開状態だけを変更し、
  `MFnAttribute.hidden`や属性値、入力接続は変更しない。既存scene・設定の移行は不要。
- `bd_util.maya.ui.read_enum_definition(plug)`を追加。Bindingやcallbackを作らず、
  scalar enumの現在の実定義を`EnumDefinition`として取得する。scene・値・Undoは変更しない。
- `inspect_scalar_attributes()`の列挙対象と`ScalarAttributeKind`に`enum`を追加。
  配列配下ではないcompound子にも対応する。既存利用側は`kind == "enum"`を処理するか
  明示的に除外すること。Channel Editorはenum対応版toolsと組み合わせて更新する。
  既存scene・保存設定の変換は不要。

- `FloatValueStepSpinBox` を追加。値欄とstep欄を組み合わせ、加算・桁変更によるstep編集、
  表示単位への追従、設定変更通知に対応する。step変更は正本・Undo履歴を変更しない。
  `bd_util.ui` から利用でき、既存の単一・複数属性Bindingを受け取る。
  既存API・scene・設定の移行は不要。
- `MayaBoolPlugsBinding` / `MayaFloatPlugsBinding` を追加。先頭を代表として複数属性を
  既存MVVM Viewへ接続し、明示入力時だけ編集可能な対象へ一括適用する。
  混在値・対象ごとの編集可否と理由、代表値への明示統一、全対象の事前検証、
  一回のUndo、Slider連続編集、途中失敗時の復旧、callback解放に対応する。
- `bd_util.maya.node` に `selected_node_names()` / `inspect_scalar_attributes()` と
  immutableな `ScalarAttributeInfo` を追加。sceneを作成・変更せず、object選択と
  bool・float・距離・角度の既存scalar属性情報を取得する。
- bool / float plug resolverがcompoundの相対属性pathに対応する。
  bool Bindingはcompound子属性と、祖先のlock・接続・値変更の監視にも対応する。
  従来の最上位属性名・短名は維持する。非一意な子名は正式pathを指定する。
  既存scene・設定の移行は不要。
- `set_curve_data()` / `set_key_data()`で、登録済み属性のベース・指定layerにカーブを自動作成する。
  事前の`set_key()`が不要になり、内部の作成用キーも残さない。全置換／追加・上書き、
  weighted・時間単位の契約を維持し、layer作成・登録との一括予約、Undo / Redo・rollbackに対応。
  layer入力にあるconstraint・driven key・空入力のpairBlend等の接続は自動で組み替えない。
- `nodes.create.animLayer(name=..., override=False)`で、ベースと階層接続を含めたlayer作成を予約する。
  `AnimLayer.add_plugs()`は明示プラグ、`add_nodes()`はノード自身のkeyable・未lockの対応属性を登録する。
  compound・既存配列要素の展開、重複排除、選択状態の保持、実行時検査、Undo / Redo・rollbackに対応。
  作成待ちの`AnimLayer`も`KeyframeManager.anim_layer()`へ渡せ、作成・登録・キー設定を一括実行できる。
- `KeyframeManager.anim_layer(name)`で、指定した既存animation layer用の操作入口を取得する。
  元のmanagerを変えずに同じ`ModifierManager`を共有し、BaseAnimationと登録済み属性の
  キー設定・取得・編集・詳細データ復元に対応。layerの改名に追従してノード同一性を保持する。
  キー設定はMayaへlayerを明示して値を解決し、取得・詳細復元は選択カーブ自身の値を扱う。
  空カーブ、実行時の所属・lock / reference検査、Undo / Redo、失敗時rollbackに対応する。
- 調査用の`KeyframeManager.find_anim_curves()`で上流のanimCurve候補を列挙し、具体ノード型の
  tupleとして返す。型filter、名前順、重複排除、各経路の最初のカーブでの探索停止に対応。
  layer・blend weight・未対応のdriven keyも候補として扱い、選択したTA / TL / TUは
  共通の`ModifierManager`で明示編集できる。
- TA / TL / TUノードに`keyframe: CurveKeyframeManager`を追加。カーブを明示して
  生の値・接線・詳細データを取得・編集でき、未接続・共有出力・時間入力接続にも対応する。
  ノード同一性、予約時の独立コピー、Undo / Redo、失敗時rollbackを保持する。
  Maya 2027を含む補完stubにも、schemaとは独立した共通操作を生成する。
- 詳細データAPI用benchmarkを追加。全体・範囲取得、境界補完、復元の予約・実行・
  Undo / Redo、JSON変換を個別測定し、指定commitとの比較も可能にする。
- `get_curve_data()`に範囲指定を追加し、`get_key_data()`と共通の境界補完を実装。
  既定の`include_boundaries=True`では、元カーブを変更せずに境界キーと調整後の接線を取得する。
  連続接線をfixed化し、step / stepnext、weighted、単位を保持して区間を切り出す。
  constant / linearの範囲外補完に対応。cycle系の範囲外補完は明示的に拒否する。
- `KeyframeManager.get_weighted()` / `set_weighted()`を追加。チャンネルのカーブの
  weightedを照会・変更し、接線の変換はMaya標準処理に委譲する。変更は予約実行とUndo / Redoに対応。
- `KeyData` / `AnimCurveData`と、`KeyframeManager`の`get_key_data()` /
  `set_key_data()` / `get_curve_data()` / `set_curve_data()`を追加。
  TA/TL/TUカーブについて、接線・lock・breakdown・weighted・infinityを
  JSON経由でも保存・復元できる。degree / cmと保存時の時間単位を保持し、
  遅延実行・Undo / Redo・途中失敗時rollbackに対応する。
- scalar plugに`sample_values(*, frames)`を追加。constraint・layer・計算ノードを含む
  指定時刻の評価済み値を、`set_keys()`へ渡せる`(frame, value)`のlistで取得する。
  公開単位と入力順を維持し、現在時刻・Undo履歴・保留中modifierを変更しない。
- `KeyframeManager.get_keys(start_frame=None, end_frame=None)`を追加。チャンネルの
  time-inputカーブに実在するキーを、範囲の両端を含む`(frame, value)`のlistで返す。
  予約中の操作は実行せず、値の単位は取得したカーブ型から換算する。
- `KeyframeManager.set_keys(keys, ...)`を追加。`keys`は`(frame, value)`の列。
  単位・tangent・予約実行とUndo / Redoは`set_key()`と共通で、全入力を捕捉・検証してから入力順に
  設定する。単純なカーブではバッチ内の取得と変更キャッシュを共有し、新規作成や
  複雑な接続ではMaya標準のキー設定を使用する。
- `Quat`をimmutableなraw Quaternion値のまま拡張。identity / sequence /
  `MQuaternion` constructor、Euler / axis-angle / 2-vector / matrixからの作成、
  Quaternion積、変換、逆元、共役、正規化、shortest-path slerp、状態と等価性の
  照会に対応。Euler変換の`rotate_order`は回転順序名とMayaの0〜5のindexを受け取る。
- `Double2` / `Double3` / `Double4`、`Float2` / `Float3`に、同じ具体型同士の
  加減算、scalarによる乗除算、符号反転を追加。
- `Transform` / `Joint`に、指定したDAGノードへDAG原点のworld位置を合わせる
  `match_position()`を追加。合わせる軸と、world / local / objectの基準空間を
  指定できる。
- `Transform` / `Joint`に、world姿勢を`rotate` / `rotateAxis` / `jointOrient`の
  いずれか1属性だけで合わせる属性別マッチAPIを追加。非対象の回転属性と
  translate / pivotは変更せず、rotate pivotに対する位置補償は行わない。

### Changed

- `EnumComboBox`へ`wheel_requires_focus`とスネークケースの取得・変更APIを追加し、
  フォーカスのないホイール入力を親Widgetへ渡せるようにする。`True`では
  ホイールによる自動フォーカス取得を防ぎ、クリック・Tabでフォーカスを得た後の操作は維持する。
  `FloatSpinBox`と`FloatStepSpinBox`の独自APIも`wheel_requires_focus()`／
  `set_wheel_requires_focus()`へ統一する。従来の`wheelRequiresFocus()`／
  `setWheelRequiresFocus()`を使用する場合は新名称へ変更する必要がある。
- `FloatSpinBox`と`FloatStepSpinBox`へ`wheel_requires_focus`を追加し、
  非フォーカス時のホイール入力を受け付けるか選択可能にする。
  `FloatValueStepSpinBox`は値欄とstep欄を個別指定できる。
  値欄は従来どおり`False`、step欄は誤操作を避ける従来どおり`True`を既定値とし、
  既存利用側の挙動、scene、保存設定の移行は不要。
  `FloatSpinBox`は`True`時に`StrongFocus`へ切り替え、ネイティブホイール入力が
  判定前にフォーカスを取得して値を変更する不具合を修正する。クリック・Tabによる
  フォーカス取得後は編集でき、`False`では従来の`WheelFocus`を維持する。
  この値欄を使う`FloatValueStepSpinBox`と`FloatSliderSpinBox`にも適用される。
- 既存属性の解決で、名前が一意な属性はMaya APIから直接取得する。
  長名・短名と完全な親pathを確認し、非一意名は既存の全件検索で判定する。
  aliasの拒否、曖昧な名前のエラー、配列制限を維持し、キャッシュは追加しない。
- `FloatStepSpinBox`の初期化順を調整し、下限設定時に不要な極小値を一時表示する
  処理を省く。初期値、精度、最小値・最大値、加算・倍率操作は維持する。
  どちらも既存API・scene・保存設定の移行は不要。
- `MayaBoolPlugsBinding` / `MayaFloatPlugsBinding` / `MayaEnumPlugsBinding`の
  dirty通知を対象plug・compound祖先へ絞り込み、無関係な属性変更での再同期を抑える。
  各nodeのcallbackへ所属対象だけを渡し、複数選択時の全node走査も省く。
  接続先・時間変更・親属性の同期、単位変更、Undo／Redo、削除と終了時の解放は維持する。
  公開API・scene・保存設定の移行は不要。
- `FloatValueStepSpinBox`のstep欄を4桁表示できる68 pxへ縮小し、`value_width`と
  `step_width`で各欄の固定幅を指定できるようにする。固定した欄は左へ詰め、
  余白を右端へ配置する。`FloatSliderSpinBox`へ`layout_order`を追加し、
  従来の`"slider_value"`に加えて`"value_slider"`を選択可能にする。
  既定のSlider順序、値、scene、設定形式の移行は不要。
- `FloatSpinBox`の単位文字表示と`FloatValueStepSpinBox.step_show_unit`の既定値を
  非表示へ変更する。`FloatSliderSpinBox`、`Float3SpinBox`、
  `Float3SliderSpinBox`の値欄にも適用される。
  従来の表示が必要な場合は値欄へ`setUnitVisible(True)`、step欄の生成時に
  `step_show_unit=True`を明示する。数値の単位換算は維持し、scene・設定の移行は不要。
- animation layerへの所属確認を、全属性の列挙から対象plugのnative照会へ変更する。
  配列・compoundのlock検査もMPlug.isFreeToChangeを使い、通常の未lockカーブのPython巡回を削減する。
  所属・lockの実行時再検査、個別キーのlock拒否、Undo / Redoとrollbackは維持する。
  詳細データbenchmarkに直接接続・ベース・加算・Overrideと所属属性数の指定を追加する。
- layer未指定の`KeyframeManager`は、キー設定・取得・編集・詳細データ操作をsceneの
  ベース（root）layerへ統一する破壊的変更。Mayaの選択layer・preferred・keying modeに
  設定先を委ねず、rootの改名にも追従する。layerがないsceneは通常のチャンネルを扱う。
  別layerは`anim_layer(name)`で指定する。`sample_values()`の合成後のplug評価と
  `find_anim_curves()`の診断範囲、Undo / Redo・rollbackは維持する。
- KeyframeManagerのquery・挿入・接線変更・削除・詳細データ操作を、そのチャンネル自身の
  時間入力カーブへ統一。単位変換、pairBlendの同軸・currentDriver入力、blendWeightedの
  入力index順に対応し、DG全体で最初のカーブを選ぶ旧探索を置き換える破壊的変更。
  driven key・別軸・weight・constraintのdriverは除外し、空カーブも対象にする。
  layer付き属性は既定のベースまたは`anim_layer()`で指定したlayerを対象とし、
  未対応utility、共有出力は明示エラー。キー設定のMayaによる値解決と、Undo / Redo・rollbackは維持する。
  詳細データの自動新規復元は未接続plugと登録済みlayerの空き入力を対象とし、
  対象カーブのないその他の既存接続は上書きしない。
- 詳細データの補完なし範囲取得と、境界補完後の再取得を必要なキー範囲に限定し、
  範囲外の詳細データ生成・重複コピーを削減する。隣接時刻による接線換算と形状保持は維持する。
- `get_key_data(start_frame, end_frame)`は、既定で境界を補完する破壊的変更。
  既存キーと元の接線情報だけを取得する場合は`include_boundaries=False`を指定する。
  範囲無指定の取得と`get_keys()`の仕様は維持する。
- `KeyData`を直接編集可能に変更。設定予約時とJSON出力時に再検証し、独立コピーを保持する。
  `set_key_data()`の`weighted`引数を廃止し、既存カーブの設定を維持、新規はnonweightedとする。
  接線XYをweighted相当の共通表現へ統一し、保存schemaを2へ更新。
  `AnimCurveData.from_dict()`はschema 2のみを受け付け、旧形式の変換処理は提供しない。
- `KeyframeManager.set_keys()`の入力を、別々の`values` / `frames`から
  `(frame, value)`のpair列へ変更する破壊的変更。旧引数は提供しない。
  `set_keys(zip(frames, values, strict=True), ...)`で移行でき、単位・共通tangent・
  予約実行・Undo / Redoの仕様は維持する。
- `KeyframeManager.set()`を`set_key()`へ、`insert()`を`insert_key()`へ改名する
  破壊的変更。旧名のaliasは提供せず、`plug.keyframe.set_key()` /
  `plug.keyframe.insert_key()`へ移行する。引数、`None`戻り値、予約実行、
  Undo / Redoの仕様は維持する。
- `Quat`を`Double4`の派生型から、`Scalar4[float]`を直接共有する独立した具体型へ変更。
  double4 plugの物理表現は共有しつつ、numeric値型のcomponent-wise演算が
  Quaternionへ波及しない型階層へ整理。
- `PlugOperator` の接続照会を `MPlug.connectedTo()` ベースへ変更。
  接続先を具体的な `PlugOperator` として返し、`nodes.types` によるnode type filterと
  subclassの包含指定に対応。ノード名・plug名は専用メソッドで取得する。
- `MatrixPlugOperator.get()` と `DataMatrixPlugOperator.get()` の戻り値を
  `TransformMatrix` に統一。未設定のtyped matrix plugはidentity matrixや`None`へ
  補完せず、値を取得できない場合は`ValueError`を送出する。
- matrix plugの値設定が`TransformMatrix` / `MMatrix` /
  `MTransformationMatrix`を受け取れるように変更。
- `TransformMatrix`と`MMatrix`の左右両方向の乗算に対応し、結果を
  `TransformMatrix`として返すように変更。
- `TransformMatrix`の分解値をtupleからcompound専用値型へ変更。
  `translate`は`DoubleLinear3`、`rotate` / `get_rotate()`は`DoubleAngle3`、
  `scale` / `shear`は`Double3`、`quat`は`Quat`を返す。
- `TransformMatrix.get_rotate()`の引数名を`order`から`rotate_order`へ変更し、
  回転順序名に加えてMayaの`rotateOrder` indexを受け取るように変更。

### Removed

- 比較検証用の `bdCtrlShpL_SimpleCube` と `bdCtrlShpL_DeformableSimpleCube` を削除。
  開発中に割り当てた `0x00142726` と `0x00142727` を未使用 ID に戻す。
- `bdShpL_Cube` と `bdShpL_FocusBoundingBox` の
  `shapeTransformMatrix` を削除。ローカル形状は軸と寸法で設定し、アニメーションには親 transform を使う。
- `bdShpL_FocusBoundingSquare` を削除。フォーカス範囲の指定は `bdShpL_FocusBoundingBox` に統一。
  旧版で Square を保存した `.ma` / `.mb` シーンでは、その shape は `unknownDag` として読み込まれる。
- matrix plugの`transform_matrix`プロパティを削除。`get()`が返す
  `TransformMatrix`を使用する。

## [0.2.0] - 2026-08-14

v0.1.0 以降の NodeOperator 基盤の改善に加え、Windows版 Maya 2025 / 2026 /
2027 向けのネイティブ C++ plug-in `bdUtilNodes.mll` を初めて同梱するリリースです。

### Added

- Windows版 Maya 2025 / 2026 / 2027 向けのネイティブ C++ plug-in
  `bdUtilNodes.mll` を追加。
  `double`、`double3`、`doubleLinear`、`doubleLinear3`、`doubleAngle` の算術・
  補間・範囲・条件・平均系ノードを追加。
- Quaternion / Euler の値、積、基底変換、Bend / Twist の分解・合成・制限を扱う
  ネイティブノードを追加。
- position、orientation、Bend / Twist の RBF weight / falloff weight と、
  RBF weight から TRS pose を合成する pose blend ノードを追加。
- ネイティブ plug-in の線形代数実装に Eigen 5.0.1 を追加し、配布物へ第三者
  ライセンスと notice を同梱。
- `Double2` / `Double3` / `Double4`、`Float2` / `Float3`、`Long2` / `Long3`、
  `Short2` / `Short3`、unit compound、`Quat` の snapshot value 型を公開 API に追加。
- `PlugOperator` に、接続先から接続元を指定する `connect_from()` と
  `disconnect_from()` を追加。接続元には `PlugOperator`、`"node.attr"`、
  `["node", "attr"]`、`("node", "attr")` を指定可能。
- Pyright による `nodes.create` / `nodes.existing`、plug、value 型の型・補完
  contract を追加。
- Maya versionごとのAPI versionをplug-in metadataへ登録し、Python package versionとの
  整合性を各Maya実行環境で検証するテストを追加。
- Autodeskから取得した固有Node ID block `0x00142680` - `0x0014277F` を、
  配布する全ネイティブノードへ割り当て。

### Changed

- scalar / compound attribute の型階層と値変換を整理し、公開 API の型注釈と
  IDE 補完を改善。
- NodeOperator のノード作成、plug 解決、値取得の処理を高速化。
- node class generator と生成 stub を、現在の型階層およびネイティブノードへ対応。
- v1.0.0 未満の互換性方針を明文化。破壊的変更は原則として minor release で行い、
  patch release では意図的に行わず、一度公開した `MTypeId` は変更・再利用しない方針を追加。

### Fixed

- Windowsなどの遅延生成されるメニューへ`bakedanuki`を配置すると、標準項目が
  生成されなくなる問題を修正。配置先の初期化後に末尾へ追加し、既存項目と
  元の`postMenuCommand`・`postMenuCommandOnce`を維持する。
- 新規animation layerへの初回キー設定直後に`sample_values()`の先頭値が古い値になる問題を修正。
  対象plugの上流カーブから再評価を伝播してから読み取り、現在時刻・選択・modified flag・
  Undo / Redo履歴・保留中modifierを保持する。計算出力やdriven curve越しの依存関係にも対応。
- キー設定のMaya commandへ完全なplugパスを渡し、別のDAG階層にある同名nodeを
  巻き込んでキー設定する問題を修正。layerの所属確認・対象照会でもaliasと配列indexを区別する。
- `FltMatrix` と `longLongInt` attribute の値取得・設定が動作しない問題を修正。
- compound attribute の一部で不定な default value を生成する問題を修正。
- Maya command へ文字列ではなく `MPlug` を渡していた箇所を修正。

### Removed

- `PlugOperator` の接続・切断用演算子オーバーロード `__gt__()`、`__lt__()`、
  `__or__()`、`__ror__()` を削除。接続には `connect()` / `connect_from()`、
  切断には `disconnect()` / `disconnect_from()` を使用する。

## [0.1.0] - 2026-07-24

`bakedanuki-util` の最初の公開リリースです。
v1.0.0 未満の開発中 API のため、今後のリリースで破壊的変更が入る可能性があります。

### Added

- Windows / Maya 2025 以降を対象とした Maya Module 形式の配布構成を追加。
  `installer.py`、Maya 2025 / 2026 / 2027 用ランチャー、既存ランチャーへの組み込みに対応。
- ノードの作成と既存ノードのラップを統合する `Nodes` API を追加。
  `nodes.create` / `nodes.existing` から具体的な `NodeOperator` 型へアクセス可能。
- Maya の DG / DAG ノードを Python クラスとして扱う `NodeOperator` と、
  `AttributeField` / `AttrOperator` / `PlugOperator` による attribute・plug 操作を追加。
- plug の値取得・設定、接続・切断、multi attribute の空き index 取得、
  extra attribute の追加、キーフレームの作成・照会・削除・tangent 操作に対応。
- `MDGModifier` / `MDagModifier` の操作、実行履歴、undo / redo を管理する
  `ModifierManager` を追加。
- matrix の合成・乗算・逆行列・TRS 分解を扱う `TransformMatrix` と、
  matrix plug からの translate・rotate・scale・shear・quaternion 取得を追加。
- DAG の親子操作、循環する親子関係の防止、world transform を維持した親変更、
  DAG 間の relative matrix・local matrix 取得に対応。
- Maya node type から生成クラスと手書き可能な公開 wrapper を作成する
  NodeOperator generator と、`nodes.create` / `nodes.existing` の補完 stub 生成を追加。
- Maya 実行環境で公開 API、NodeOperator、attribute・plug、matrix、generator を検証する
  pytest スイートと開発ドキュメントを追加。

[Unreleased]: https://github.com/AkihiroMamiduka/bakedanuki-util/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/AkihiroMamiduka/bakedanuki-util/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/AkihiroMamiduka/bakedanuki-util/releases/tag/v0.1.0
