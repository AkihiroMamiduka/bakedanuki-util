# UI utilities

UI utilityは、利用場所ではなく依存関係で分けます。

- `bd_util.ui`には、Mayaを直接importしない汎用Qt処理を置きます。
- `bd_util.maya.ui`には、Maya main windowやUI lifecycleとの連携処理を置きます。
- 依存は`bd_util.maya.ui`から`bd_util.ui`への一方向とし、逆方向には依存させません。

## 共通ウィジェットの方針

複数のツールで外観や操作を揃える必要が生じたら、`bd_util.ui.qt`の標準クラスを継承した
共通クラスを`bd_util.ui`で公開します。利用側では用途に合う共通クラスを優先します。
共通の設定や動作をクラスにまとめると、各ツールが生成のたびに個別の設定を適用する手間を省けます。

### 仕切り線の共通化

上下の項目には `HorizontalSeparator`、左右の項目には `VerticalSeparator` を使います。
どちらも `qt.QFrame` の標準の外観を使い、親を省略するとレイアウトへの追加時に親が決まります。
向きごとの共通の見た目は [separator.py](../../python/bd_util/ui/separator.py) で調整できます。

```python
from bd_util.ui import HorizontalSeparator, VerticalSeparator

column.addWidget(HorizontalSeparator(panel))
row.addWidget(VerticalSeparator(panel))
```

- utilでは `add_menu_section()` の見出し横に `HorizontalSeparator` を使います。
- toolsではbdChannelBox、bdChildCompensatedSet、bdRotationPreservingPoseと
  bdCtrlShpIconEditorの2本、合計5箇所に同じ横線を使います。親子関係、既存の参照名、
  オブジェクト名、折りたたみや表示切り替えを保ちます。
- 標準メニューの `QMenu.addSeparator()`、ラダーの段境界、ドラッグ時の挿入線、
  `QSplitter` はそれぞれの描画や操作を維持します。

[工程表](../maya/node_operator/roadmap.md#工程6-16-アイコン撮影環境の整備)と
[検証計画](../maya/node_operator/testing.md#工程6-16の検証計画)も参照してください。

### GroupBoxと見出しの不透明度

`bd_util.ui.GroupBox`は`qt.QGroupBox`を継承し、タイトルの文字だけを薄く表示します。
枠線、背景、内側のウィジェットの色は変えません。既存の`qt.QGroupBox`に適用するには、
生成時のクラスを`GroupBox`に変更します。

```python
from bd_util.ui import GroupBox, qt

group = GroupBox("フィルター", parent)
layout = qt.QVBoxLayout(group)
layout.addWidget(qt.QLineEdit(group))
```

`GroupBox`のタイトルと[メニューの見出し](#メニューの見出しと対象一覧の確認)は、
`bd_util/ui/_heading.py`の`_HEADING_TEXT_OPACITY = 0.70`を共有します。
値を小さくすると文字色が背景色に近づき、`1.0`で元の文字色になります。

### 折りたたみ可能なグループ

`bd_util.ui.CollapsibleGroup`は、見出しをクリックするか、見出しにフォーカスを
置いてSpaceを押すと開閉します。見出しの文字は`GroupBox`と同じ不透明度で、既定では
[1行入力の標準高](#1行入力ウィジェットの標準高)を使います。Mayaで高さを揃える場合は
`header_height=maya_standard_control_height(parent)`を指定できます。

見出しの背景は親から継承した`QPalette.Window`を少し暗くした色です。展開中は下向き、
折りたたみ中は右向きの矢印を表示します。クリック後も背景色を保ち、フォーカス枠を描きません。
明るさは固定見出しと共通の [_group.py](../../python/bd_util/ui/_group.py) の
`_HEADER_DARKER_FACTOR`で調整できます。`QColor.darker()`に渡す値は100で元の色、
110で元の明度の約91%になります。

`content_widget`に任意のレイアウトを設定します。開閉ではこの領域の表示だけを切り替え、
入力値や、個々の部品に指定した非表示・無効状態を保ちます。

```python
from bd_util.ui import CollapsibleGroup, qt

panel = qt.QWidget()
layout = qt.QVBoxLayout(panel)
axis = CollapsibleGroup("Axis", panel)
offset = CollapsibleGroup("Offset", panel, expanded=False)
for group in (axis, offset):
    layout.addWidget(group)
    rows = qt.QVBoxLayout(group.content_widget)
    rows.addWidget(qt.QLineEdit())
layout.addStretch()
panel.show()
```

- `is_expanded()`で親の表示状態にかかわらず展開状態を照会し、`set_expanded(bool)`で変更します。
- 見出しの右クリックから「全て展開」または「全て折りたたむ」を選ぶと、
  `expand_all()`または`collapse_all()`を呼びます。すでに全て同じ状態なら該当項目は無効です。
  一括操作は実行時点で同じ親ウィジェットの直下にある`CollapsibleGroup`が対象です。
  親がない場合は自身だけを操作します。別タブや入れ子のグループの展開状態は変えません。
- 見出しに操作を追加する場合は、派生クラスで`create_context_menu()`をオーバーライドし、
  `super().create_context_menu()`の戻り値に項目を加えて返します。内容領域のメニューは独立しています。

展開状態は`toggle_action`のチェック状態です。変更通知には`toggle_action.toggled`を使えます。
個人設定に保存する場合は、呼び出し側で`UiStateManager`の復元前に固定キーで登録します。
見出しの文言を変更しても同じキーで復元できます。

```python
manager.register_checkable_action("axis_expanded", axis.toggle_action)
manager.register_checkable_action("offset_expanded", offset.toggle_action)
```

### 固定見出しのグループ

`bd_util.ui.SectionGroup` は常に内容を表示する区画です。背景、文字色、標準高は
[`CollapsibleGroup`](#折りたたみ可能なグループ) と共通です。`header_height` でも高さを指定できます。
見出しには矢印がなく、クリックしても閉じません。Tab 移動は見出しを飛ばします。

例えば、親だけを折りたたみ可能にし、その中に固定見出しを2つ置けます。

```python
from bd_util.ui import CollapsibleGroup, SectionGroup, qt

panel = CollapsibleGroup("Draw Override")
layout = qt.QVBoxLayout(panel.content_widget)
for title, label in (("Color", "カラーモード"), ("Display", "Display Type")):
    section = SectionGroup(title, panel.content_widget)
    layout.addWidget(section)
    rows = qt.QVBoxLayout(section.content_widget)
    rows.addWidget(qt.QLabel(label))
panel.show()
```

- 親を閉じると子の区画も隠れ、再び開くと入力した内容を保ったまま表示されます。
  同じ階層の「全て折りたたむ」には参加しません。`toggle_action` や展開状態の保存はありません。
- 見出しに右クリック操作を追加するときは、派生クラスで `create_context_menu()` を上書きし、
  `super().create_context_menu()` が返す空の `QMenu` に項目を追加して返します。
  項目がないときはメニューを表示しません。入力欄自身のメニューは引き続き使えます。

## Mayaのインデックスカラー

`bd_util.maya.ui.ColorIndexPalette`は、Draw Overrideの`overrideColor`に対応する
色番号0～31を8列4行で表示します。0は色指定なしを表す斜線です。1～31はMayaの
`colorIndex`から表示時に取得し、色を取得できない環境では番号を表示します。
番号は各ボタンのツールチップでも確認できます。

```python
from bd_util.maya.ui import ColorIndexPalette, color_index_rgb

palette = ColorIndexPalette(parent)
palette.index_selected.connect(apply_index)
palette.set_current_index(6)
rgb = color_index_rgb(palette.current_index())
```

クリック、または矢印キーで移動してSpaceかEnterで決定すると、`index_selected(int)`を
送ります。同じ番号を再び選んだ場合も通知します。編集の対象とUndoは呼び出し側で管理し、
適用後の実値を`set_current_index(index)`へ渡してください。選択枠の同期では通知しません。
`button(index)`で各色の`QToolButton`も取得できます。

`color_index_rgb(index)`は3成分のタプルを返します。0と色を取得できない場合は`None`です。
Mayaの色設定をパレットの表示中に変更した場合は`refresh_colors()`で配色を再取得できます。

## 選択項目のハイライト

`bd_util.maya.ui.add_selection_highlighting_menu(menu)` は、既存の右クリックメニューの末尾に
「選択項目のハイライト」を追加します。新しくメニューを作るたびに呼び出してください。
表示と破棄は呼び出し側が担当します。

- **アクティブビュー（persp）**　開いた時点のカメラ名とチェック状態を表示し、そのビューだけを
  切り替えます。`modelEditor` の `activeView` から対象を特定できない場合は無効になります。
- **全てのビュー → ON／OFF**　1画面表示で隠れているものも含め、通常のモデルビューに
  同じ状態を指定します。対象がない場合は無効になります。

[ModelEditorWidget](#工程6-16-2-modeleditorwidget) の専用ビューは、どちらの操作からも除外します。
専用ビューだけがアクティブな場合、アクティブビューの項目は無効になります。
個別に操作する場合は `get_selection_highlighting(view.panel)` や
`view.set_display(selection_highlighting=True)` を使えます。

Pythonからも同じ設定を操作できます。

```python
from bd_util.maya import ui

panels = ui.get_model_panels()
active = ui.get_active_model_panel()
if active is not None:
    enabled = ui.get_selection_highlighting(active)
    ui.set_selection_highlighting(active, not enabled)

# 全ビューで選択色を表示する
ui.set_all_selection_highlighting(True)
```

状態は各ビューの `selectionHiliteDisplay` から読み取ります。選択やノードの属性は変更せず、
独自の設定保存や常時監視も行いません。一括操作で変更できないビューがあれば、残りを反映した後、
Pythonでは `RuntimeError`、メニューでは警告で知らせます。

## 属性編集エリアの標準幅

`bd_util.ui.STANDARD_ATTRIBUTE_EDITOR_WIDTH`は、属性名と入力欄を含むエリア全体の
標準幅です。値は**340論理px**で、Qtの幅指定にそのまま渡します。

| 用途 | 適用例 |
| --- | --- |
| bdCtrlShpEditorの右側のタブ領域を固定し、左のリストを伸縮させる | `tabs.setFixedWidth(STANDARD_ATTRIBUTE_EDITOR_WIDTH)` |
| bdChannelBoxのウィンドウとドックの最小幅を揃える | `window.setMinimumWidth(STANDARD_ATTRIBUTE_EDITOR_WIDTH)` と `DockOptions(minimum_width=STANDARD_ATTRIBUTE_EDITOR_WIDTH)` |

## 1行入力ウィジェットの標準高

`bd_util.ui.STANDARD_CONTROL_HEIGHT`は、100%表示におけるbakedanukiの1行入力の
基準高です。`standard_control_height(widget)`は、基準の16論理pxとフォントの高さに
1論理pxを加えた値のうち、大きい方を返します。Maya内では
`bd_util.maya.ui.maya_standard_control_height(widget)`が`MQtUtil.dpiScale()`で基準高を
変換します。150%表示での基準高は24論理pxです。

`apply_standard_control_style(widget)`で高さを標準高に固定します。数値入力欄、コンボボックス、
1行の文字入力欄には上下余白とフォーカス表示のスタイルを適用し、その他のWidgetには
高さだけを設定します。画面の表示倍率を反映したり、複数の部品を同じ高さに揃えたりする
場合は、算出済みの論理pxを`height`へ渡します。

```python
from bd_util.maya.ui import maya_standard_control_height
from bd_util.ui import apply_standard_control_style, qt

combo = qt.QComboBox(parent)
spin_box = qt.QDoubleSpinBox(parent)
controls = (combo, spin_box)
height = max(maya_standard_control_height(control) for control in controls)
for control in controls:
    apply_standard_control_style(control, height=height)
```

## Mayaの属性編集行

`bd_util.maya.ui.MayaAttributeRow`は[複数属性のBinding](plugs_binding.md)を受け取り、
右揃えの属性名、接続・ロック状態の色帯、入力欄を並べます。次の例は、選択した
transformのTranslate Xを表示します。`edit_handler=print`で入力内容だけを確認でき、
シーンには書き込みません。

```python
from maya import cmds
from bd_util.maya.ui import (
    MayaAttributeRow,
    MayaFloatPlugsBinding,
    resolve_float_plug,
)
from bd_util.ui import CollapsibleGroup, qt

node = cmds.ls(selection=True, long=True, transforms=True)[0]
panel = CollapsibleGroup("Translate")
panel.setAttribute(qt.Qt.WidgetAttribute.WA_DeleteOnClose)
layout = qt.QVBoxLayout(panel.content_widget)
binding = MayaFloatPlugsBinding(
    [resolve_float_plug(node, "translateX")],
    track_input_state=True,
    parent=panel,
)
row = MayaAttributeRow(
    "Translate X", binding, panel.content_widget,
    single_step=0.1, edit_handler=print,
)
layout.addWidget(row)
panel.show()
```

### 表示と入力の扱い

- `MayaAttributeBinding`は`MayaFloatPlugsBinding`、`MayaIntPlugsBinding`、
  `MayaBoolPlugsBinding`、`MayaEnumPlugsBinding`、`MayaStringPlugsBinding`のいずれかです。
  `track_input_state=True`で、最初の有効な対象の接続状態を表示します。ロック色が優先です。
- 数値は両側に異なる上下限があれば値とSlider、それ以外は値とStepを表示します。
  整数では属性に設定された範囲を使います。角度は15ずつの加算、それ以外は10倍方式が
  Step欄の既定です。`single_step`と`step_mode`で初期値と増減方式を指定できます。
  Step欄の変更は `step_changed` だけで通知します。Float・Intともに、現在と同じStepを
  明示的に再入力した場合も、Enterやフォーカス移動で確定すると一度通知します。
  未編集のままEnterを押した場合や、`discard_pending_input()` で破棄した場合は通知しません。
- 浮動小数属性には`slider_range=(0.0, 1.0)`のように公開単位でSliderの操作範囲を指定できます。
  例えば`overrideColorR`の値が1.5なら、値欄には1.5を表示してSliderのつまみだけを右端に置きます。
  値欄の上下限は属性の設定に従い、Sliderは指定範囲と属性の範囲が重なる部分で操作できます。
- boolはチェックボックス、enumはComboBox、stringはテキスト欄です。
  boolには`bool_labels=("インデックスカラー", "RGBカラー")`のように`False`と`True`の
  表示名を指定すると、`BoolComboBox`で選べます。入力時に`edit_handler`へ届く値はboolのままです。
  `set_wheel_editing_without_focus(True)`で、未フォーカスの数値・Step・プルダウン欄でも
  ホイール入力を許可します。既定は無効です。
- `bd_util.ui.AttributeNameLabel`は幅が足りないときに末尾を省略します。
  入力欄の右クリックを行で扱う場合は`bd_util.ui.use_row_context_menu(row.editor)`を呼び、
  ツール側で行のメニューを用意します。

### 属性名の複数選択

`bd_util.ui.AttributeRowSelection`に表示中の`AttributeNameLabel`を上から順に渡すと、
グループをまたいで選択できます。名前欄から選ぶと名前欄だけが選択色になります。

`rows`を属性の識別名と`MayaAttributeRow`の辞書、`page`を一覧の親とする例です。

```python
from bd_util.ui import AttributeRowSelection

selection = AttributeRowSelection(page)
selection.set_rows({name: row.name_label for name, row in rows.items()})
selection.selection_changed.connect(lambda: print(selection.selected_names()))
```

- 左クリックで単独選択、Ctrlクリックで追加・解除、Shiftクリックで範囲選択、
  Ctrl＋Shiftクリックで範囲を追加します。名前欄からの左ドラッグでも範囲を選べます。
- 行のメニューを開く前に`select_for_menu(name)`を呼ぶと、選択済みの行では選択を保ち、
  未選択の行ではその行だけを選びます。`selected_names()`は属性の識別名を表示順で返します。
- グループの開閉や再構築の後は表示行だけで`set_rows()`を呼び直します。残った識別名の
  選択を引き継ぎ、外れた名前欄の配色を戻します。選択対象や順番が変わると
  `selection_changed`を送ります。編集対象を切り替える場合は`clear()`で選択を解除できます。

**入力欄からの範囲選択**　`set_rows()` の `fields` に、属性の識別名と入力欄の組を渡します。
次の例では、値とStepを持つ行でどちらの欄からも範囲選択を開始できます。

```python
from bd_util.ui import FloatValueStepSpinBox, IntValueStepSpinBox

selection.field_drag_started.connect(
    lambda name: rows[name].discard_pending_input()
)
selection.set_rows(
    {name: row.name_label for name, row in rows.items()},
    fields={
        name: (row.editor.spin_box, row.editor.step_spin_box)
        for name, row in rows.items()
        if isinstance(row.editor, (FloatValueStepSpinBox, IntValueStepSpinBox))
    },
)
```

- Slider横の値欄は `(row.editor.spin_box,)`、Stringの文字欄は `(row.editor,)` で指定できます。
  `fields` に登録しない行も、名前欄を登録していれば選択範囲に含まれます。
- [縦ドラッグ](#tab移動と入力欄からの範囲選択)と判定したときに、選択を変更する前に
  `field_drag_started(name)` が開始行を通知します。上の例ではその行の下書きを破棄します。
  開始行が次のShift選択の起点になり、別の列で離しても開始欄で続けて入力できます。
- 表示行が変わったら `fields` も渡して再登録します。`set_rows(rows)` とすると
  入力欄の監視を解除し、名前欄だけで選択できます。
- 縦ドラッグ中から同じ列の文字を全選択し、Enterで確定した後も続けて入力できます。
  `fields` の各行の先頭が0列目です。上の例では0列目が値、1列目がStepです。
  列がない行や非表示・無効・読み取り専用の欄には文字選択を付けません。
- `set_rows(..., field_names=関数)` では、開始行の識別名と列番号を受け取り、
  文字を全選択する属性名を返す関数を指定できます。
  選択中の行と返された名前の両方に含まれる対象だけを強調します。数値とStringが同じ列にある場合や、
  単位に応じて入力先を分ける場合に使えます。省略時は選択中の全行が候補です。
  入力中の演算子で対象が変わる場合は `selection.refresh_field_selection()` で再判定します。
  Enterで確定したときは自動で再判定し、次の通常入力で編集する欄の文字を全選択します。

### 書き込み先の指定

既定では行のBindingに書き込みます。`edit_handler`を設定した場合は、ユーザーの入力を
`MayaAttributeEdit`として関数へ渡し、書き込みを委ねます。戻り値にかかわらず、
同じ入力をBindingへ重ねて送りません。`set_edit_handler(None)`で既定の動作に戻せます。
既定の入力可否は委譲中もBindingに従います。代表属性がロックされていても
他の対象にスライダーの入力を渡すには、`FloatSliderSpinBox`の行で
[`row.editor.slider.set_delegate_input_enabled(True)`](float_slider.md#読み取り専用の代表値を表示しながら他の対象を編集する)
を指定します。`row.set_binding()`の後は、新しい対象に応じて再設定してください。

| `kind` | 操作 | `relative` | `value` と `display_value` |
| --- | --- | --- | --- |
| `"value"` | 値欄の確定、チェック、項目選択 | `False` | 指定値。enumでは項目に対応する整数値 |
| `"step"` | 値欄の上下ボタン・キー・ホイール | `True` | 各対象の現在値に加える符号付きの差分 |
| `"slider"` | Sliderの操作 | `False` | 指定値。委譲先で連続操作を扱う場合は`row.editor.slider.editStarted`と`editFinished`を利用 |

`value`はBindingの公開単位（距離はcm、角度はdegree）、`display_value`は表示単位です。
例えばm表示でStepが0.1のとき、値欄を2段上げると`value=20.0`、`display_value=0.2`です。
表示の同期や未編集の確定は入力として通知しません。

### 行の再利用

`row.try_set_binding(next_binding)`は型・単位種別・範囲・精度を一度だけ確認し、
再利用できる行の入力元を付け替えます。形式が異なるときや新しいBindingが終了済みのときは、
旧接続を保って`False`を返します。別の行を作成するか、入力元を見直してください。
接続処理中の例外は呼び出し元に伝わります。

適合する場合は`True`を返します。未確定の入力を破棄し、確定したStepと委譲先は維持します。
Sliderの終了通知からさらに入力元を変更した場合は、最後の接続を優先します。
行を別の属性名に使うときは`row.name_label.setText()`で名前を更新してください。
旧Bindingは呼び出し側で`dispose()`します。

判定だけを行う場合は`row.can_reuse_binding(next_binding)`、再利用できない場合に
`ValueError`を受け取りたい場合は`row.set_binding(next_binding)`を使えます。

表示元が同じまま一括編集の対象だけが変わるときは、`row.discard_pending_input()`で
値・演算・Step・文字列の下書きを破棄します。確定済みのStep、入力の委譲先、表示と
Maya属性の監視を保ちます。候補のプルダウンは閉じ、Sliderの連続入力は最後に確定した
値を保って終了通知を送ります。選択によって編集可否を変更する場合は、フォーカスが
外れる前に下書きを破棄してから、新しい対象に合わせて可否を更新します。

`FloatSpinBox`、`IntSpinBox`、`FloatValueStepSpinBox`、`IntValueStepSpinBox`、
`StringLineEdit`でも`discard_pending_input()`を直接呼べます。入力元を替えるときは
従来どおり`set_source()`を使います。

### 四則演算入力と倍率編集

**値欄への入力（4-7-2）**　`FloatSpinBox`と`IntSpinBox`は`arithmetic_enabled=True`で
四則演算をまとめて有効にできます。標準の計算と値の反映に関数の登録は不要です。
次の例をMayaで実行し、`*=1.5`と入力してEnterを押すと、2が3になります。

```python
from bd_util.ui import FloatSpinBox, FloatViewModel

spin_box = FloatSpinBox(FloatViewModel(2.0), arithmetic_enabled=True)
spin_box.show()
```

既定はOFFです。生成後は`setArithmeticEnabled(True)`・`setArithmeticEnabled(False)`で
切り替え、`isArithmeticEnabled()`で確認できます。演算子ごとの切り替えはありません。
通常の数値入力、上下操作、ホイール、Step欄、Sliderの操作は変わりません。

演算子1つと数値を入力または貼り付けます。
例えば`-2`は絶対値、`-=2`は減算、`*=-2`は負の倍率、`*=0`は0倍です。
複数の演算子を組み合わせた数式や関数呼び出しは扱いません。
入力途中の`*`や`*=`は保持し、Enterまたはフォーカス移動で確定します。
Esc、不完全な入力、ゼロ除算では変更を送らず、元の表示へ戻します。
演算の入力中に上下キーやホイールで値を増減すると、下書きを破棄して確定済みの値から増減します。

| 入力 | `FloatSpinBox` | `IntSpinBox` |
| --- | --- | --- |
| `+=`・`-=` | 表示単位の数値。小数も可 | 整数のみ |
| `*=`・`/=` | 単位のない数値。小数も可 | 単位のない数値。小数も可 |

標準処理は表示桁数に丸める前の`view_model.value.value`を使います。`FloatSpinBox`では
加減算の入力値だけを表示単位から公開単位へ変換します。`IntSpinBox`では乗除算の結果を
最も近い整数に丸め、中間値は0から遠ざけます（2.5 → 3、−2.5 → −3）。
結果が範囲外や非有限値になるときは値を変更しません。計算結果は通常の値入力と同じ経路で
ViewModelやBindingに反映し、`setValueRequestHandler()`で指定した処理も利用します。

**スクリプトでの計算**　`bd_util.py.arithmetic`の`parse_arithmetic(text, integer=False)`は、
演算式を演算子と数値の組に分けます。絶対値、未完成の式、0除算などは`None`を返します。
小数点は`.`を使用し、`integer=True`では加減算の値だけ整数に限定します。
`calculate_arithmetic(value, operator, operand)`は`value`と同じ型で計算結果を返します。
どちらもQtやMayaのAPIに依存せず、演算子の型`ArithmeticOperator`とともに`bd_util.ui`からも読み込めます。

```python
from bd_util.py.arithmetic import calculate_arithmetic, parse_arithmetic

assert parse_arithmetic("*=-1.5", integer=True) == ("*=", -1.5)
assert parse_arithmetic("/=0") is None
assert calculate_arithmetic(13, "*=", 1.5) == 20
assert calculate_arithmetic(13.0, "*=", 1.5) == 19.5
assert calculate_arithmetic(-5, "/=", 2) == -3
```

関数単体では単位変換や値欄の範囲チェックは行いません。整数への加減算には整数を指定します。
ゼロ除算は`ZeroDivisionError`、演算子の誤りや非有限値は`ValueError`、
`bool`などの不正な型は`TypeError`になります。

**複数の対象を編集する場合**　`spin_box.setArithmeticRequestHandler(handler)`に関数を1つ登録すると、
その値欄で四則演算が有効になり、標準処理に優先して`handler(operator, operand)`を一度だけ呼び出します。
`operator`は`"+="`・`"-="`・`"*="`・`"/="`のいずれかで、`operand`は入力した数値です。
例えば2と4を選択中に`*=1.5`を確定すると、`"*="`と`1.5`が届きます。
利用側では[通常版Cubeの値操作API](../maya/ctrl_shp.md#工程4-7-四則演算入力と倍率編集)などで
各対象の実値に倍率を掛け、3と6を反映します。ハンドラーの戻り値は不要です。

- `setArithmeticRequestHandler(None)`で登録を解除します。標準処理を明示的に有効にしていれば
  標準処理に戻り、ハンドラーだけで有効にしていた場合はOFFになります。
- `setArithmeticEnabled(False)`は登録を保ったまま演算入力を停止します。`True`で再開できます。
- `set_source()`で入力元を付け替えると、未確定の演算を破棄し、設定と通知先は維持します。

四則演算を有効にしても、Qt が値欄に設定した検証器は差し替えません。
`FloatSpinBox` と `IntSpinBox` の `validate()` で演算の下書きだけを保留し、
通常入力と表示更新は各 SpinBox の標準処理に任せます。

**`bdCtrlShpEditor`への組み込み（4-7-3）**　形状・描画・カラーの値欄に`setArithmeticRequestHandler()`で
各本体を編集する処理を登録します。選択中の行から始めると選択行、未選択の行からはその行だけが対象です。
加減算は型・単位の一致する行に、乗除算は単位をまたいで数値行に適用します。
`*=-1`の入力で計算結果が範囲外になるときは一括変更を中止し、属性行の右クリックメニューの
「正負を反転する」では反転できない項目だけを除外します。

**`bdChannelBox`への組み込み（4-7-8）**　一括入力欄では`parse_arithmetic()`を使い、
単独の値欄と共通の演算を受け付けます。加減算は操作元と型・単位が一致する行に、
乗除算は選択中の数値行に適用します。各ノードの評価値をもとに
[`MayaArithmeticEdit`](plugs_binding.md#異なる属性群を一操作で編集する)で計算し、
全行をまとめて検証してから1回のUndoで確定します。

### 中ボタンドラッグによる倍率編集

工程4-7-4で追加した`MultiplierDrag`は、登録した行の属性名または値欄で中ボタンをドラッグすると、
カーソル付近に`×1.250`のように倍率を表示します。次の例をMayaで実行し、「Size」から右へ
150論理px動かすと、2が4になります。中ボタンを離すと確定し、ドラッグ中にEscを押すと2に戻ります。

```python
from bd_util.ui import MultiplierDrag, qt

panel = qt.QWidget()
layout = qt.QHBoxLayout(panel)
label = qt.QLabel("Size", panel)
spin = qt.QDoubleSpinBox(panel)
spin.setRange(0.01, 100.0)
spin.setValue(2.0)
layout.addWidget(label)
layout.addWidget(spin)

drag = MultiplierDrag(panel)
drag.set_rows({"size": (label, spin)})
initial = {}


def begin(name):
    """開始値を控え、値欄の範囲に合わせて倍率を制限する。"""
    value = spin.value()
    initial[name] = value
    drag.set_factor_range(
        minimum=spin.minimum() / value, maximum=spin.maximum() / value
    )


drag.started.connect(begin)
drag.factor_changed.connect(lambda f: spin.setValue(initial["size"] * f))
drag.cancelled.connect(lambda: spin.setValue(initial["size"]))
panel.show()
```

初期状態では対象がありません。`set_rows()`には行のキーを属性名と値欄の組に対応付けた辞書を渡します。
属性名は`QWidget`、値欄は`QSpinBox`または`QDoubleSpinBox`です。内部の`QLineEdit`も自動で対象になります。
属性名の左ドラッグや値欄の文字選択、別のStep欄やSliderの操作は維持します。`set_rows({})`で解除できます。

| 通知 | タイミング | 利用側の処理 |
| --- | --- | --- |
| `started(key)` | 中ボタンを押したとき | 登録時のキー（文字列やタプルなど）から対象を決め、各実値を保存 |
| `factor_changed(factor)` | 解放位置を含め、1.0から始まる倍率が変わったとき | 開始時の各実値に最新の倍率を掛けて反映 |
| `finished()` | 中ボタンを離したとき | 変更があれば1回のUndoにまとめて確定 |
| `cancelled()` | Escや`cancel()`、行の再登録などで中断したとき | 開始時の各実値に復元 |

操作中は`is_active`が`True`になります。値の書き込みとUndoは利用側で行います。
複数対象では、全対象の許容範囲に収まる倍率を求め、`started`で`set_factor_range(minimum=..., maximum=...)`
を呼び出すと、表示と通知の倍率をまとめて制限できます。範囲は1.0を含む正の値を指定し、
上下限はそれぞれ省略できます。制限はドラッグごとにリセットされます。

右向きを正とする移動量を`dx`、2倍になる距離を`d`とし、倍率を`2 ** (dx / d)`で計算します。
左へ`d`移動すれば0.5倍です。`MultiplierDrag`の引数`pixels_per_doubling`（通常150論理px）と
`fine_pixels_per_doubling`（Shift中1,500論理px）で感度を変更できます。
途中でShiftを押したり離したりしても、その後の移動にだけ新しい感度が適用されます。

`MultiplierDrag`は属性名と値欄の両方から倍率を編集できます。
`bdCtrlShpEditor`は工程4-7-7で、属性名から操作する`ValueDrag`に切り替えました。

### ValueDragによる属性名のドラッグ編集

工程4-7-6で追加した`bd_util.ui.ValueDrag`は、属性名での左ドラッグを選択と編集に振り分け、
中ドラッグで倍率を通知します。マウスやペンタブのホイールを使わずに調整できます。
値欄は型、編集可否、Enumの項目名を調べるために使い、入力の監視は名前欄にだけ取り付けます。

次の例をMayaで実行すると、シーンを変更せずに3種類の値欄で操作を試せます。
`Size`の文字から左ボタンで右へ10 px動かすと2が3に、中ボタンで右へ150 px動かすと3が6になります。
`Enabled`は中央で開始値に戻り、`Style`は項目順に切り替わります。編集中のEscで取り消せます。
この例では操作元の1行に値を反映します。

```python
from bd_util.ui import AttributeNameLabel, AttributeRowSelection, ValueDrag, qt

panel = qt.QWidget()
panel.setWindowTitle("ValueDrag")
layout = qt.QtWidgets.QGridLayout(panel)
size = qt.QDoubleSpinBox(panel)
size.setRange(0.01, 100.0)
size.setValue(2.0)
enabled = qt.QCheckBox(panel)
style = qt.QComboBox(panel)
style.addItems(["Line", "Fill", "Both"])
fields = {"Size": size, "Enabled": enabled, "Style": style}
labels = {}
for i, (name, field) in enumerate(fields.items()):
    labels[name] = AttributeNameLabel(name, panel)
    layout.addWidget(labels[name], i, 0)
    layout.addWidget(field, i, 1)

# 選択を先に登録し、左押下の方向判定を最後に取り付ける
selection = AttributeRowSelection(panel)
selection.set_rows(labels)
drag = ValueDrag(panel)
drag.set_rows({name: (labels[name], field) for name, field in fields.items()})
initial = {}


def begin(key, mode):
    """表示中の値を控え、倍率の範囲を数値欄に合わせる。"""
    initial["Size"] = size.value()
    initial["Enabled"] = enabled.isChecked()
    initial["Style"] = style.currentIndex()
    if mode == "multiply":
        drag.set_factor_range(
            minimum=size.minimum() / size.value(),
            maximum=size.maximum() / size.value(),
        )


def apply_steps(steps):
    """開始値を基準に、数値は刻み幅、列挙は表示順で動かす。"""
    if drag.mode == "enum":
        index = initial["Style"] + steps
        style.setCurrentIndex(max(0, min(index, style.count() - 1)))
    else:
        size.setValue(initial["Size"] + steps * size.singleStep())


def restore():
    """Escや操作中断時に開始値を復元する。"""
    size.setValue(initial["Size"])
    enabled.setChecked(initial["Enabled"])
    style.setCurrentIndex(initial["Style"])


drag.started.connect(begin)
drag.steps_changed.connect(apply_steps)
drag.bool_changed.connect(
    lambda v: enabled.setChecked(initial["Enabled"] if v is None else v)
)
drag.factor_changed.connect(lambda f: size.setValue(initial["Size"] * f))
drag.cancelled.connect(restore)
panel.show()
```

`set_rows()`に渡す値欄（`ValueDragField`）は数値の`QSpinBox`・`QDoubleSpinBox`、
真偽値の`QCheckBox`・`BoolComboBox`、列挙の`QComboBox`です。複合部品では値用の
`spin_box`を渡します。値欄が無効・読み取り専用の場合や、現在の項目がないEnumでは、
値編集を開始せず選択操作に渡します。`set_rows({})`で登録を解除できます。

| 通知 | 内容 |
| --- | --- |
| `started(key, mode)` | 操作元のキーと`ValueDragMode`（`step`、`enum`、`bool`、`multiply`）。この時点で対象と開始値を控えます。 |
| `steps_changed(steps)` | 通常の数値・Enumの開始位置からの符号付き段数。Enumは代表行の表示だけを両端で止めます。 |
| `deltas_changed(deltas)` | [加算ラダー](#valuedragでラダーを使う)だけが通知する、各行の開始値からの増減量のタプル。 |
| `bool_changed(value)` | 左は`False`、右は`True`、中央へ戻ったときは各開始値への復元を示す`None`。 |
| `factor_changed(factor)` | 数値の開始値に掛ける正の倍率。`started`で`set_factor_range()`を指定できます。 |
| `finished()`・`cancelled()` | 解放で確定、Escや行の再登録、`cancel()`などで取消。編集ごとに片方だけを通知します。 |

編集開始から終了まで`is_active`が`True`になり、`mode`で操作を参照できます。
方向の判定待ちや選択操作では`mode`が`None`で、編集通知も発生しません。

**左ボタンを押してから操作が決まるまで**

1. 押下時の選択を維持します。CtrlまたはShiftを押しながら左ボタンを押した場合は、
   移動方向を問わず既存の選択操作を優先します。
2. 移動距離が6論理pxに達する前に離した場合はクリックとして扱います。
   6論理pxに達した時点で、押下位置からの移動量が`abs(dx) >= 1.5 * abs(dy)`なら
   横方向の値編集、それ以外は縦方向の範囲選択に決めます。
3. 解放まで判定を固定し、選択と編集が途中で入れ替わらないようにします。
   横方向の移動量には判定までの距離も含めます。横へ6 pxで編集が決まり、通算10 pxで最初の1段が進みます。

**移動量と表示**　押下位置から右への移動を正とし、下表の距離は論理pxで扱います。
方向判定のしきい値と感度の初期値は共通部品で管理し、ツールごとの重複を避けます。

| 属性型・ボタン | 左へ移動 | 右へ移動 | 通常 | 編集中のShift | カーソル付近の表示例 |
| --- | --- | --- | --- | --- | --- |
| Float・Int / 左 | 減算 | 加算 | 10 pxで1段 | 100 pxで1段 | `+3 Step` |
| Bool / 左 | OFF | ON | 左右10 pxで切替 | 変更なし | `OFF`、`ON` |
| Enum / 左 | 前の項目 | 次の項目 | 10 pxで1項目 | 100 pxで1項目 | 代表属性の項目名（`Fill`など） |
| Float・Int / 中 | 0.5倍 | 2倍 | 150 px | 1,500 px | `×1.500` |

方向判定は`threshold`・`horizontal_ratio`、数値とEnumの感度は`pixels_per_step`・
`fine_pixels_per_step`、Boolの切替距離は`bool_threshold`で設定できます。
倍率には`MultiplierDrag`と同じ`pixels_per_doubling`・`fine_pixels_per_doubling`を使います。
Shiftの押下・解放で現在の結果を変えず、その後の移動にだけ新しい感度を使います。
Boolは常に同じ距離で切り替えます。Stringはドラッグで値を変更せず、中ボタンの倍率編集は
Float・Intだけを対象にします。

**利用側との分担**　共通部品は操作元と操作内容を伝えます。各ツールが選択と型から対象を決め、
開始時の実値、Step、項目定義、編集可否を使って各対象へ反映します。

- 選択済みの行からは選択中の対応行を、未選択の行からはその行だけを編集します。
  値のドラッグでは元の選択を保ちます。
- 数値は共通の段数に**各行のStep**を掛けて加減算します。Step欄のない数値行には
  その行のホイール操作の刻み幅を使います。中ドラッグは[正の倍率](#中ボタンドラッグによる倍率編集)を共有します。
- Boolは`dx <= -10`で`False`、`dx >= 10`で`True`、その間は各対象の開始値に戻します。
  開始時に値が混在していても、中央に戻せば元の組み合わせに戻ります。
- Enumは異なる項目定義の行にも同じ移動段数を渡します。各行の表示順で移動し、両端で止めます。
  選んだ項目の実際の整数値を使います。例えば`A=0、B=2、C=5`でBの次はC（5）です。
- ドラッグ中は各開始値から計算し直して即時反映します。ボタンを離すと変更分を1回のUndoにまとめ、
  Escで取り消します。取消時と最終値が開始値に一致する場合は履歴を増やしません。

`bdCtrlShpEditor`の形状・描画・カラーでは、左・中ボタンとも属性名からドラッグ編集を開始します。
値欄の文字選択、直接入力、ホイール、Step欄やSliderの操作は維持します。
通常版Cubeへの反映と復元には、左ドラッグで[`ValueDragEdit`](../maya/ctrl_shp.md#段数移動と真偽値のプレビュー)、
中ドラッグで[`ValueScaleEdit`](../maya/ctrl_shp.md#倍率編集のプレビュー)を使います。
`bdChannelBox`の値編集モードでは、工程4-7-8の四則演算入力に続いて工程4-7-9で
属性名のドラッグ編集と正負反転を導入しました。各行の操作先を[`MayaPlugsDragEdit`](plugs_binding.md#属性名のドラッグ編集と正負反転)に
渡して、異なるノードの開始値を保ちながら各入力を仮反映します。

### 工程4-11 ドラッグ中のラダー

ここでは現行の配置と感度を説明します。次の変更は[工程4-12の計画](#工程4-12-属性編集uiの共通化)を参照してください。

bdCtrlShpEditorと[bdChannelBoxの値編集モード](plugs_binding.md#工程4-11-ラダーからの入力)で
[`ValueDrag`](#valuedragによる属性名のドラッグ編集) を使い、
上下の段選択と左右の値編集を組み合わせられます。変化量の計算には `bd_util.py.value_ladder`、
候補と選択段には [`bd_util.ui.ValueLadder`](#ラダーの表示と操作感)、
現在値と変化量には `bd_util.ui.ValueDragInfo` を使います。

対象はStep欄のあるFloat・Intの属性名です。左ボタンは従来の方向判定で横編集に決まってから、
中ボタンは倍率編集の開始時からラダーを使います。左の縦ドラッグで始めた範囲選択と、
Ctrl・Shiftを押しながらの左押下による選択を維持し、解放まで操作を切り替えません。
Step欄のない数値行から始めた場合は従来のドラッグを続けます。Bool・Enumにもラダーを出しません。

#### ラダーの方向ロック

`ValueDrag` はラダーを有効にしたときだけ、値の変更と段の選択を交互に受け付けます。
左ボタンで横編集に入ると、最初は横方向にロックします。中ボタンは押した時点でラダーを出し、
最初の移動で方向を決めます。左ボタンで縦に始めた場合は従来どおり範囲選択です。

| 情報窓の枠 | 状態 | 動作 |
| --- | --- | --- |
| 左右を水色で強調 | 横方向 | 値だけを変更。カーソルの高さを示す赤線は動き、選択段の背景は固定 |
| 上下を水色で強調 | 縦方向 | カーソルの高さで段だけを選択。横ずれは捨て、再開後も値に加えない |
| 通常の枠 | 方向判定待ち | 現在値、累積増減量・倍率と選択段を保つ |

ボタンを押したまま**0.2秒静止**すると通常の枠に戻ります。静止判定の起点から半径3論理px以内の
揺れでは待ち時間を延ばしません。範囲を出たらそこから測り直します。静止中に選択段は変わりません。
次の移動は最後の位置から判定し、既定では6論理pxに達した時点で横の距離が縦の1.5倍以上なら横、
それ以外なら縦にロックします。横判定までの移動も計算に含めます。

共通の `DragAxisLock` は単発タイマーで解除します。処理が立て込んで解除通知が遅れた場合は
次の入力でも期限を確認します。確定・取消・行の差し替え時にはタイマーを停止します。
静止時間と許容半径は `bd_util/ui/_drag.py` の `IDLE_MS` と `STILL_RADIUS` で調整できます。

#### ValueDragでラダーを使う

MayaのPythonで次のサンプルを開くと、小数・整数・角度の各行で試せます。
属性名から左へ、または右へドラッグして加減算し、中ボタンで倍率を変更します。
方向を切り替えるときは枠の強調が消えるまで止めます。Shiftで微調整、Escで元の値に戻します。
シーンや個人設定には保存しません。

```python
from bd_util._sample.maya.ui import value_ladder

window = value_ladder.show()
```

終了時はウィンドウを閉じます。スクリプトから完全に破棄するときやパッケージの
リロード前には `value_ladder.dispose()` を呼びます。

例えば「小数」を右へ30 px、静止、下へ1段、静止、右へ10 pxと動かすと、現在値は `1.186`、
増減量は `+0.186`、選択段は `0.006` になります。Step欄は `0.06` のままです。

ツールから使うときは `started(key, mode)` を受信した時点で対象を確定し、Step欄がある
操作元に限って、その操作中に使う候補を一度だけ設定します。`set_rows()` への登録方法は
共通です。設定を省略した場合は従来の操作量ラベルと通知を使います。

`MayaAttributeRow` を使う場合は、`step` の開始通知中に操作元から
`source.begin_step_ladder(drag, *others)` を呼べます。`others` には同じ型・単位の
選択行を、操作元を除いて渡します。戻り値が `True` なら、`deltas_changed` で操作元、
続いて `others` の順に表示単位の増減量を受け取ります。各行のStepから候補を作り、
角度の既定値は度・ラジアンの表示に合わせます。選択に含まれるSlider行は
ホイールの刻みで固定します。操作元にStep欄がなければ `False` を返すので、
従来どおり `steps_changed` を処理します。Step欄自体と保存済み設定は変わりません。

`multiply` の開始通知中には `source.begin_multiplier_ladder(drag)` を呼びます。
操作元にStep欄があれば `True` を返し、×2から始まる3段の感度を有効にします。
Step欄のない行から始めると `False` を返し、従来の感度を保ちます。どちらの場合も
`factor_changed` が通知するのは、全対象に掛ける累積倍率です。選択した他の行の
単位やStep欄の有無は感度の切り替えに影響しません。

共通の入力部品に候補を直接指定する方法もあります。

| 開始時の指定 | 通知 | 受信した値の使い方 |
| --- | --- | --- |
| `step` で `drag.set_step_ladders(float_steps(1), float_steps(0.06))` | `deltas_changed((3.1, 0.186))` など | 操作元を先頭に、渡した候補と同じ順で各行の開始値に加える |
| `multiply` で `drag.enable_multiplier_ladder()` | `factor_changed(20.0)` など | 全対象の開始値に同じ倍率を掛ける |

加算の候補は操作元と同じ型・単位のものを渡します。`deltas_changed` は
`steps_changed` と重複せず、刻み幅を掛けた後の累積量を表示単位で返します。
範囲制限がある場合は `deltas_changed` の受信中に `drag.set_applied_delta(delta)` で
操作元の実際の増減量を渡せます。段だけを変えたときにもこの表示を保ち、他の行の
計算や次の横移動の基準には影響しません。省略時は操作元の累積増減量をそのまま表示します。
倍率の許容範囲は `enable_multiplier_ladder()` の前後どちらでも `set_factor_range()` で
設定できます。指定した範囲で表示と通知が一致します。

どちらも通知の受信中に操作元の値欄へ反映した値を、情報窓の上段に表示します。
複数選択では操作元の代表値だけを使い、整数の丸めや範囲制限を反映します。
`FloatSpinBox` では値欄と同じ表示単位を使い、最小の刻みが値欄の表示桁数より
細かい場合は `FloatViewModel` が保持する値から桁を補います。乗算で値欄が0に丸めた
小さな値も、情報窓では表示単位に換算した値を有効3桁で表示します。情報窓のために
Mayaの属性を再照会しません。`set_step_ladders()` と `enable_multiplier_ladder()` の
`show_current=False` で変化量だけを表示できます。

段の高さと戻りの遊びは両メソッドの `row_height` と `hysteresis` で指定できます。
横移動の感度は `ValueDrag` の既存の引数を使います。段の切り替えだけでは値を通知しません。
解放または取消で候補と累積量を破棄し、次の操作では開始時にあらためて指定します。

#### 候補と段の移動

加算の開始段は各行のStep欄の値です。操作元の候補を表示し、他の対象行もそれぞれの
開始段から同じ段数だけ動かします。端に達した行はそこで止め、反対端へは回しません。

| 加算の種類 | 候補の作り方 | 上から下への例（太字が開始段） |
| --- | --- | --- |
| 通常のFloat | 上に10倍ずつ、下に1/10ずつ各3段。元の係数を保つ | 60、6、0.6、**0.06**、0.006、0.0006、0.00006 |
| Int | 上下各3段まで。下は10で整数除算し、最小1で打ち切る | 25000、2500、250、**25**、2、1 |
| 角度 | 度で定めた9候補すべてに現在のStepを加え、重複を除いて降順に並べる | 360、180、90、60、45、30、**20**、15、5、1 |

角度の既定値は `360、180、90、60、45、30、15、5、1` 度です。現在のStepが15度なら9段、
0.1度なら最下段、720度なら最上段から始めます。ラジアン表示では既定値を表示単位へ換算します。
候補は開始時に生成し、Intで25から2へ下げた後も上へ戻れば元の25を選べるようにします。
[整数Stepの10倍方式](int_step.md)と同じく、10倍で符号付き32ビット整数の上限を
超える段は作りません。小数もStep欄が扱える範囲（`1e-323` 以上の有限値）に限ります。

中ドラッグの感度は上から `×100`、`×10`、`×2` の3段です。角度を含めて共通で、
最下段の `×2` から始めます。段の表示は通常時に右へ150論理px動かしたときの倍率です。
左へ同じ距離なら逆数になります。例えば `×10` で左へ150 px動くと、その区間の倍率は0.1です。
開始時点で適用している倍率はどの属性も1です。

#### 段を切り替えたときの計算

上下移動だけでは現在の結果を保ち、以後の横移動に新しい段を使います。Shiftの押下・解放も
同様です。計算部品はMaya・Qtに依存せず、各対象の開始値に対する変化量を返します。
斜めの移動ではロックした方向だけを使い、解放位置にも同じ規則を適用します。
加算の1 Step未満の端数は同じ段の間は保持し、実際に段を変更すると破棄します。

- **加算**　通常10 px、Shift中100 pxで1 Step。各区間で進んだ符号付きのStep数に
  その区間のStepを掛け、行ごとに増減量を合計します。最後のStepで過去の移動を計算し直すと
  値が跳ねるため、従来の `steps_changed` の通算段数だけでは切り替え前後を表せません。
- **乗算**　右を正とする区間の横移動を `dx`、選択中の感度を `b`（2、10、100）とすると、
  区間の倍率は `b ** (dx / d)` です。`d` は通常150 px、Shift中1,500 pxです。
  各区間の倍率を掛け合わせ、全対象で使える正の範囲に収めます。
  `×2` で右へ150 px動かし、`×10` に切り替えた時点で2倍、さらに右へ150 pxで20倍です。

#### Pythonでの計算例

`select(dy)` には開始位置からの縦の距離（下が正）、`move(dx)` には前回からの
横の移動量（右が正）を整数の論理pxで渡します。`select` は最上段を0とする選択位置を返します。
表示する候補は `ladder.values`、現在の位置は `index` で取得できます。

```python
from bd_util.py.value_ladder import (
    AdditiveDrag,
    MultiplicativeDrag,
    float_steps,
)

add = AdditiveDrag(float_steps(1), float_steps(0.06))
assert add.move(30) == (3.0, 0.18)
add.select(add.row_height)
assert add.deltas == (3.0, 0.18)
assert add.move(100, fine=True) == (3.1, 0.186)

scale = MultiplicativeDrag(minimum=0.1, maximum=100)
assert scale.move(150) == 2.0
scale.select(-scale.row_height)
assert scale.factor == 2.0
assert scale.move(150) == 20.0
```

`AdditiveDrag` には操作元を先頭に、同じ型・単位の行の候補を渡します。整数には
`int_steps(25)`、角度には `angle_steps(20)` などを使います。ラジアン表示なら
`angle_steps(step, radians=True)` にラジアンでのStepを渡します。
同じ段でShiftを切り替えると、1 Step未満の横移動も引き継ぎます。実際に別の段へ
移ったときは、その端数を破棄して新しい刻みでの横移動を0から数えます。
`MultiplicativeDrag` では全対象に共通する正の範囲を指定できます。上下限を超えた
距離も保持し、同じ経路を逆にたどると等倍に戻ります。

#### ラダーの表示と操作感

`ValueLadder(parent)` は候補一覧と情報窓（`popup.info`）を管理します。両方とも入力を透過し、
フォーカスを奪わず、親とともに破棄されます。入力の監視、属性やStepの変更は行いません。

- **情報窓**は上辺の中央をカーソルの14論理px下に合わせ、上下左右に追従します。
  上段には現在値を太字で、下段には増減量（`+0.186` など）または倍率（`×1.000` など）を
  通常の太さで表示します。両行の文字幅が広い方に左右各8論理pxの余白を加え、
  桁数が減ると同じドラッグ中でもすぐに縮みます。
- **候補一覧**は操作元の名前欄から左に6論理px空けて固定します。画面左端に余白が
  足りない場合は、一覧を作業領域の左端まで寄せて名前欄との重なりを許します。
  カーソルが別のモニターに移っても、一覧の位置や段の高さは変わりません。
- **赤い横線**はカーソルの高さを示します。一覧から上下にはみ出した場合は端で止まります。
  横移動だけでは線を描き直さず、縦移動で線が動いたときは新旧の位置を更新します。
- 加算・乗算の既定値は1段24論理px、境界を戻る際の遊びは3論理pxです。中心から上下12 pxで
  隣の段に切り替わり、10 pxまで戻ってもその段を維持し、9 pxで開始段に戻ります。
  `bd_util.py.value_ladder` の `DEFAULT_ROW_HEIGHT` と `DEFAULT_HYSTERESIS` を共用し、
  `row_height` と `hysteresis` で操作ごとに指定できます。
- 押下時の高さに開始段の中心を合わせ、上下の余白に合わせて段高を縮めます。
  標準設定で24論理pxまたは文字の高さと余白を確保できない場合は、一覧の位置を補正します。
  画面自体が低い場合は全段が収まるまでさらに縮めます。縦位置を補正しても最初の半段未満の
  揺れでは開始段を保ち、その後は実際の表示に合わせて段を選びます。
- 選択段にテーマの選択色を使い、1の位を小窓の中央に揃えます。`0.00006` などは
  小数のまま、長い数は有効6桁や指数表記で示します。丸めると同じになる候補は元の精度に戻します。
  同じ内容の再描画を避け、段を変更したときは新旧の段を更新します。

MayaのPythonから小窓だけを4秒間表示する例です。シーンの属性は変わりません。

```python
from bd_util.py.value_ladder import AdditiveDrag, float_steps
from bd_util.ui import ValueLadder, qt

owner = qt.QApplication.activeWindow()
popup = ValueLadder(owner)
drag = AdditiveDrag(float_steps(0.06))
origin = qt.QCursor.pos()
popup.begin(origin, drag, current="1")
drag.move(30)
point = origin + qt.QPoint(40, popup.row_rect(0).height())
drag.select(popup.selection_delta(point))
drag.move(10)
popup.display(point, current="1.186")
qt.QTimer.singleShot(4000, popup.deleteLater)
```

`ValueDrag` は小窓の開始・更新・終了までを管理します。小窓を単体で使う場合は
小窓だけを使う場合は呼び出し側で方向を決めます。`begin(origin, drag)` に続き、
横なら `drag.move(dx)`、縦なら `drag.select(popup.selection_delta(point))` を呼びます。
`popup.display(point, current="1.186", direction="horizontal")` の `direction` は
`"horizontal"`、`"vertical"`、`None`（既定）で、枠の表示を指定します。
`popup.info.direction` で表示を取得し、`popup.info.set_direction(None)` で強調を解除できます。
`origin` と `point` はグローバル座標です。`begin` には `label_left=label.mapToGlobal(qt.QPoint()).x()`
で名前欄の左端を渡せます。省略すると `origin.x()` を基準に固定します。
`current` は単位を含む表示文字列で、
省略時は変化量だけを表示します。`begin` の `suffix` は増減量にだけ付きます。
表示する結果に属性の範囲制限を反映する場合は `display(point, result=applied)` に
適用済みの増減量または倍率を渡します。解放・取消時には `finish()` で隠し、
計算元への参照を外します。次回は同じ小窓に新しい計算元を渡します。

情報窓だけを使う場合は `bd_util.ui.ValueDragInfo(parent)` を作り、移動のたびに
`info.display(point, "+30°", current="75°")`、終了時に `info.finish()` を呼びます。
作業領域を取得済みなら、`display()` に `area` としてグローバル座標の `QRect` を渡せます。

対象の選別とMayaへの反映は、[コントローラーシェイプの編集](../maya/ctrl_shp.md#工程4-11-ラダーによる仮反映)と
[複数属性の編集](plugs_binding.md#工程4-11-ラダーからの入力)の各経路で扱います。
[工程別の検証計画](../maya/node_operator/testing.md#工程4-11の検証計画)に沿って順に導入します。

### 工程4-12 属性編集UIの共通化

工程4-12-1で[属性編集エリアの標準幅](#属性編集エリアの標準幅)を共通化し、
工程4-12-2で[折りたたみ可能なグループ](#折りたたみ可能なグループ)の見出しを調整しました。
工程4-12-3と4-12-4では[未フォーカス時のホイール編集](#未フォーカス時のホイール編集)の設定管理と共通メニューを追加しました。
工程4-12-5-1で[選択項目のハイライト](#選択項目のハイライト)を操作する共通メニューを追加しました。
工程4-12-6～8でTab移動、入力欄からの範囲選択、ラダーの固定表示と方向ロックを導入しました。
各工程の[実装範囲](../maya/node_operator/roadmap.md#工程4-12-属性編集uiの調整)と
両ツールの[総合確認](../maya/node_operator/testing.md#工程4-12-9の総合確認)を参照してください。

#### 未フォーカス時のホイール編集

パッケージ共通の個人設定と、各ツールの個人設定を別々に保存します。
共通設定の初期値はOFF、個別設定の初期値は「共通設定を使用」です。

| ツール個別設定 | 保存する意味 | 共通がOFFの場合 | 共通がONの場合 |
| --- | --- | --- | --- |
| 共通設定を使用 | `None`（継承） | OFF | ON |
| OFF | `False` | OFF | OFF |
| ON | `True` | ON | ON |

`bd_util.maya.ui.create_unfocused_wheel_settings()` にツール内で共用する個人設定のパスと
親画面を渡すと、復元済みの `bd_util.ui.UnfocusedWheelSettings` を取得できます。

```python
from bd_util.maya.ui import create_unfocused_wheel_settings

wheel = create_unfocused_wheel_settings("my_tool/preferences/main", parent=window)
wheel.set_override(False)       # このツールはOFFに固定
wheel.set_common_enabled(True)  # 共通設定はON。このツールの実効値はOFF
wheel.set_override(None)        # 共通設定を使用。実効値はON
```

- `common_enabled` は共通設定のチェック、`override` は個別の3択、`enabled` は入力欄に適用する値です。
  逆の意味を持つ `wheel_requires_focus` には `not wheel.enabled` を渡します。
- 変更した値はその場で保存し、同じMayaプロセスで同じ保存先を利用中の画面に
  引数なしの `changed` を送ります。個別に固定した画面にも共通設定の変更を通知します。
  同じ指定を繰り返した場合は通知せず、保存に失敗した場合は直前の状態を保って `RuntimeError` を送出します。
- 表示時に `wheel.changed.connect(refresh)` と初回の `refresh()` を行い、後から作る行にも
  現在の実効値を渡します。親画面の破棄で接続が切れます。破棄前に購読を終える場合は
  `wheel.changed.disconnect(refresh)` を呼びます。

保存先はMayaの `userPrefDir/bakedanuki/tools` 配下です。共通設定は `_common/ui.ini` の
`preferences/unfocused_wheel_enabled`、上の例の個別指定は `my_tool/ui.ini` の
`preferences/main/unfocused_wheel_override` です。ONは `1`、OFFは `0` を保存し、
継承に戻すと個別キーを削除します。従来のツール別の真偽値は移行しません。
画面配置のリセットや属性ごとのStepの保存は独立しています。

#### ホイール編集の設定メニュー

`bd_util.ui.UnfocusedWheelMenu` は既存の「設定」メニューに、見出し「未フォーカス時の
ホイール編集」、チェック式の「共通設定」、3択の「ツール個別設定」を追加します。
bdCtrlShpEditorとbdChannelBoxはこの部品を共用します。

```python
from bd_util.maya.ui import create_unfocused_wheel_settings
from bd_util.ui import UnfocusedWheelMenu

wheel_menu = UnfocusedWheelMenu(
    settings_menu,
    create_unfocused_wheel_settings("my_tool/preferences/main", parent=window),
)
wheel_menu.enabled_changed.connect(row.set_wheel_editing_without_focus)
row.set_wheel_editing_without_focus(wheel_menu.settings.enabled)
```

入力欄の生成時には `wheel_menu.settings.enabled` を使います。以降は実効値が変わったときだけ
`enabled_changed` が新しい真偽値を通知します。個別に固定中も `common_action` のチェックは
共通設定に追従し、`override_actions` のチェックは固定した項目に残ります。
保存失敗時はチェックを保存前の状態に戻して警告します。画面を閉じる際は
`wheel_menu.dispose()` で、Qtによる破棄を待たずに操作と変更通知の接続を解除できます。

#### Tab移動と入力欄からの範囲選択

**Tab移動**　Float・Intの複合数値入力では、TabとShift＋Tabで現在値の欄だけを辿ります。
Step欄・Slider本体・範囲設定のMin／Max欄はクリックでフォーカスを受け取り、
ホイールの設定も引き続き有効です。単体で使うStep欄とSliderはTab移動の対象です。
Float3はX・Y・Zの現在値を順に経由して次の行へ進みます。

行の生成順と表示順が異なる場合は、一覧の `focusNextPrevChild()` から
`MayaAttributeRow.focus_adjacent(rows, forward=next)` に表示順の行を渡します。
非表示・無効な欄を飛ばし、Bool・Enum・Stringも含めて隣の主入力欄へ移動します。
戻り値はスクロール先に使える入力欄です。先頭から戻るとき、末尾から進むとき、
補助欄にフォーカスがあるときは `None` を返すため、親の標準動作に委ねます。

**左ドラッグ**　工程4-12-6-2で `bd_util.ui.FieldSelectionDrag` を追加しました。
親の配下にある `QSpinBox`・`QDoubleSpinBox`・`QLineEdit` を `set_fields()` で登録します。
数値欄の内部の文字部分も同じキーで扱います。キーに行名と列の組を使えば、
同じ行の値欄とStep欄を区別できます。例えば次のように登録します。

```python
from bd_util.ui import FieldSelectionDrag

drag = FieldSelectionDrag(panel)
drag.set_fields({
    ("size", "value"): size.spin_box,
    ("size", "step"): size.step_spin_box,
    ("name", "value"): name_edit,
})
drag.started.connect(begin_selection)
drag.moved.connect(extend_selection)
drag.finished.connect(finish_selection)
drag.cancelled.connect(cancel_selection)
```

`panel` は一覧、`size` はStep付き数値入力、`name_edit` は文字欄です。
4つの関数は利用側で用意し、行の範囲や選択表示を管理します。

| 通知 | 受け取る内容 |
| --- | --- |
| `started(key, origin)` | 縦方向に決まった時点で、開始欄のキーと左ボタンを押した画面座標を1回受け取る |
| `moved(position)` | 縦と判定した最初の位置から、画面座標が変わるたびに受け取る。解放位置も含む |
| `finished()` | 解放後、別の列で離した場合も開始欄にフォーカスがあり、文字を全選択した状態で受け取る |
| `cancelled()` | 開始済みの行選択がEscや欄の非表示、再登録などで中断されたときに受け取る |

位置は画面全体を基準とした `QPoint` です。一覧の `mapFromGlobal()` を使って行を特定できます。
通常の左押下から6論理px移動した時点で、横移動が縦移動の1.5倍以上なら文字選択、
それ以外なら行選択に決め、途中で切り替えません。`threshold` と `horizontal_ratio` の
既定値は属性名の `ValueDrag` と共通です。クリック、修飾キー付きの押下、矢印の操作、
横ドラッグは元の入力欄に任せ、行選択の通知は送りません。Slider横の値欄は登録できます。
Bool・Enumの値欄とSlider本体は対象外です。

`is_active` は縦の行選択中だけ真です。`cancel()` で判定待ちを含めて操作を中断し、
`set_fields({})` で全欄の登録を解除します。画面全体のイベント監視は方向判定中と
行選択中だけ有効です。共通部品は属性値やStepを書き込みません。
工程4-12-6-3でこの操作をbdCtrlShpEditorとbdChannelBoxに導入しました。
名前欄と範囲選択を共用する場合は [`AttributeRowSelection`](#属性名の複数選択)、
一時欄がある場合は[一括入力中の扱い](plugs_binding.md#工程4-12-入力欄からの選択)を参照してください。

**文字の全選択表示**　独自の表で行の選択を管理する場合、`bd_util.ui.FieldTextSelection`
を表ごとに用意します。`AttributeRowSelection` を使う場合は内部で同じ処理を行います。

| 呼び出し | 用途 |
| --- | --- |
| `selection = FieldTextSelection(panel)` | 一覧と同じ寿命で管理する |
| `selection.begin(field)` | 縦選択に決まり下書きを処理した時点で、開始欄の文字を全選択する |
| `selection.set_targets(fields)` | 編集対象の欄を渡す。開始欄の入力を維持し、前回から増減した欄だけを選択・解除する |
| `selection.transfer(field, editor)` | 開始欄から一時的な `QLineEdit` にフォーカスを移す前に、監視を引き継ぐ |
| `selection.committed` | 入力元にフォーカスを保って確定したときに通知する。次の編集対象が変わる場合はここで `set_targets()` を呼ぶ |
| `selection.clear()` | 範囲選択の中断、行の選び直し、項目の再登録時に他の欄の文字選択を解除する |

`selection.source` は操作元の部品です。入力中の文字やカーソルは通常の入力処理に任せます。
Enter（テンキーも含む）で確定すると、`committed` の通知後に入力元と対象欄の
新しい表示文字を全選択します。Tab、Shift＋Tab、Esc、フォーカス移動などでは
他の欄の文字選択を解除し、`selection.source` を `None` に戻します。
文字の選択自体は値の編集や保存を行いません。

#### ラダーと現在値の配置

工程4-12-7でラダーの固定表示と段の選択を、工程4-12-8で情報窓の位置・幅と両方の背景を変更しました。

| 部品 | 工程4-12の表示方針 |
| --- | --- |
| `ValueLadder` | 操作元の名前欄の左端を基準に固定。押した横位置やその後の横移動には追従せず、左端に余白がなければ画面内で名前欄との重なりを許す |
| `ValueDragInfo` | カーソルの下で上下左右に追従。上段の現在値と下段の増減量または倍率のうち長い方に合わせ、桁数が減ったときも幅を縮める |

ラダーは開始段の中央を押下時の高さに合わせ、カーソルの高さを赤い横線で示します。
選択段の強調と1の位の整列を保ちます。[方向ロック](#ラダーの方向ロック)の導入に伴い、
標準の段高を**24論理px**、境界を戻るときの遊びを**3論理px**に戻しました。
上下端や低い画面では全候補を選べるように表示位置・段高を補正し、段の判定も表示に合わせます。

選択段も含めて両方の背景を不透明度75%で描き、文字と赤線は100%で描きます。
重なれば情報窓を手前に出し、カーソルの下に保ちます。画面端では作業領域からはみ出す分だけ戻します。
別モニターへ移るのは情報窓だけです。ラダーは操作元の画面に残し、横移動だけで段を変えません。
候補の生成、Shift微調整、累積量の計算、Stepの保存、確定・取消の規則は維持します。

## 第5段階 ノードと属性の選択

工程5-7～5-10で [変形とフォーカス範囲](../maya/ctrl_shp.md#第5段階-変形とフォーカス範囲)に使う
ノード欄、検索可能なコンボボックス、属性欄、状態を示す円を実装しました。
共通部品は指定の確定や取消を通知し、接続の変更と一時保持は利用側で扱います。

### ノードの指定

`bd_util.maya.ui` の `NodePicker` は、左の「>」ボタンとノード名の入力欄を組み合わせます。
名前を直接入力し、Enterかフォーカス移動で確定します。編集中にEscを押すと確定前の入力を
取り消します。「>」の左クリックとOutlinerからのドロップはその場で確定します。

```python
from bd_util.maya.ui import NodePicker

picker = NodePicker(allow_pick_next=True)
picker.committed.connect(lambda: print(picker.node_name, picker.error))
picker.set_node("persp")
picker.show()
```

- 既定では全ノード型を受け付けます。`node_types=("transform", "joint")` のように
  Mayaの型名を指定すると、完全に一致する型だけが有効になります。
- 「>」はMayaの選択からコンポーネントとプラグを除いた最後のノードを取得します。
  選択が空なら現在の指定を保ちます。
- ドロップは単一のノード名を受け取ります。複数名の一覧やファイルのドロップは無視します。
  ドロップ時にMayaで別のノードが選択されていても、渡された名前を使います。
- 通常はネームスペース付きの短名を表示し、同名のDAGノードには一意に識別できるパスを使います。
  指定後はノードの実体を追跡して改名に追従します。削除後に同名の別ノードが作られても
  そちらには切り替えません。Undoで元の実体が戻ると再び使用できます。
- 空欄は未指定です。ノードの消失、曖昧な入力名、許可した型との不一致は、名前を赤文字で残し、
  理由をツールチップで示します。

| API | 用途 |
| --- | --- |
| `set_node(value)` | 名前か `MObject` で表示を同期。`None` か空文字列でクリア |
| `set_missing(name, reason)` | 消失した指定を理由付きで表示。同名の別ノードが存在しても再解決せず、実体は `None` |
| `node_name` / `node` / `error` | 確定した表示名、使用可能な実体（それ以外は `None`）、エラーの理由（正常時は空文字列） |
| `changed` | 確定名、実体、理由が変わると通知。プログラムからの同期や改名・削除も含む |
| `committed` | ユーザーが指定を確定したときに通知。空欄・無効な名前も含む。表示同期や改名・削除では通知しない |
| `button` / `line_edit` | 取得ボタンと名前の入力欄 |

入力した親から子を特定する場合などは、`node_resolver` に `MObject` を受け取って
追跡対象の `MObject` を返す関数を渡せます。例として、アイコン撮影では
[`ctrl_shp.icon_capture.resolve_source`](../maya/ctrl_shp.md#撮影対象の本体を指定する) を指定します。
直接入力、選択、ドロップのいずれも変換に成功した結果だけを表示・追跡します。

この関数を指定した場合、名前解決や変換が `ValueError` で失敗すると、入力を元に戻し
`rejected(str)` で理由を通知します。`changed` と `committed` は発生しません。
`set_node()` からの失敗は通知せず例外を呼び出し側に返します。空欄は変換を通さず解除します。
関数を省略した場合は従来どおり無効な名前も表示します。

`allow_pick_next=True` で「>」の右クリックに「次に選択したノードを取得」を追加します。
`start_pick()` でも開始でき、`is_picking` で待機状態を取得できます。待機は同時に1欄です。
利用側では `picking_changed(True)` から `picking_changed(False)` まで編集対象を固定できます。
取得時の `committed` はその間に通知します。Esc、「取消」、`cancel_pick()`、非表示、
シーンの新規作成・オープンでも待機を終了します。部品自体はMayaの選択を変更しません。

親ウィジェットの破棄時に監視を解除します。使用を終えたら `dispose()` でも解除できます。
`bd_util.reload_package()` は再読み込み前に旧部品の監視を解除します。以後は新しい部品を作成してください。

### 候補の検索と確定

`bd_util.ui.SearchableComboBox` は `qt.QComboBox` を継承しています。
通常のプルダウンと同じように一覧から選べます。クリックで一覧の上部にある検索欄に
フォーカスが移ります。閉じた状態で文字を打ち始めても、その文字から検索を始められます。

```python
from bd_util.ui import SearchableComboBox

combo = SearchableComboBox()
combo.addItems(["rotateX", "translateX", "translateY", "worldMatrix[0]"])
combo.activated.connect(lambda row: print(row, combo.itemText(row)))
combo.show()
```

| 操作 | 動作 |
| --- | --- |
| 文字入力 | 大文字・小文字を区別せず、部分一致した候補を元の順で表示。`[0]` などの記号もそのまま検索 |
| ↑ / ↓、PageUp / PageDown | 無効な行を飛ばして仮選択を移動。コンボ本体には確定済みの値を表示 |
| クリック / Enter | 選択した候補を確定。該当なしのときは入力した文字列を登録せず、検索を継続 |
| Esc / 枠外クリック | 確定せずに閉じ、次回は全候補を表示 |
| Tab / Shift+Tab | 確定せずに閉じ、次または前の入力欄へ移動 |

ユーザーの確定だけを受け取るには `activated` を使います。同じ候補を選び直した場合も
1回通知します。引数は絞り込み前の行番号です。表示名が同じ候補も `itemData(row)` で
区別できます。確定した表示文字列は `textActivated` でも受け取れます。
`setCurrentIndex()` による表示の同期ではどちらも通知しません。

空欄を選択肢にするには `addItem("")` を使います。検索語を消すと全候補に戻ります。
検索欄は `search_edit`、絞り込み後の一覧は `results_view` から参照できます。
開いた時点で画面に収まる候補を表示し、`setMaxVisibleItems()` で件数を制限できます。
検索中の入力位置は固定し、閉じた状態でホイールを回しても選択は変わりません。

### 属性とインデックスの指定

`bd_util.maya.ui.AttributePicker` は、接続元の属性を検索して選ぶ欄です。
接続先の入力と接続元ノードが揃うまで無効です。例えば Maya の標準カメラを使って
行列を選ぶ操作を試せます。選択を確定してもシーンの配線や Undo 履歴は変わりません。

```python
from bd_util.maya.ui import AttributePicker

picker = AttributePicker(destination="persp.offsetParentMatrix")
picker.set_node("top")
picker.set_attribute("worldMatrix")
picker.committed.connect(lambda: print(picker.attribute_path))
picker.show()
```

`set_destination()` には配列を含まない接続先の `MPlug` か `"node.attribute"`、
`set_node()` には接続元の名前か `MObject` を渡します。`NodePicker` と組み合わせる場合は
`node_picker.changed.connect(lambda: picker.set_node(node_picker.node))` で同期できます。
どちらも `None` で解除できます。既存の接続元を指定すると、単位変換をたどって元の属性と
番号を表示します。別ノードへの変更では、同名の互換属性があれば引き継ぎます。

候補は `candidates` から取得できます。接続先と型・単位が同じ候補、単位変換が不要な
互換候補、単位変換を伴う候補の順です。同じ優先度ではノード上の定義順を保ちます。

- 変形用の数値入力では整数・浮動小数・距離・角度の互換候補を扱い、Bool・Enum・Timeは除外します。
  回転順序は別に扱い、互換性のある `rotateOrder` をノード指定時に自動選択します。
- 通常属性、Compoundとその子、単一階層のMulti属性に対応します。`worldMatrix[0]` のような
  Multi属性では右に0以上の整数欄を表示し、初期値は0、既存接続では実際の論理インデックスを使います。
  CompoundのMultiや多段Multiは新規指定できません。対応外の既存接続は番号を含むパスを
  `unavailable_path` に保持し、読み取り専用で表示します。

`set_attribute("worldMatrix", index=0)` で候補を指定し、`set_attribute(None)` で空欄にします。
`attribute_name` は番号を除いた名前、`logical_index` は配列の番号（通常は `None`）、
`attribute_path` は番号を含む相対パスです。`source` は接続元の `MPlug` です。未指定、
消失、対応外の場合は `None` です。属性の追加・改名・削除、Undo／Redo には自動で追従します。

`changed` はプログラムからの指定や表示の同期でも通知します。`committed` はユーザーが
候補や空欄を選び直すか、番号の変更を確定したときに通知します。どちらも引数はありません。
検索中や上下移動中には確定しません。実際の接続や切断は利用側で行います。
親ウィジェットの破棄時に Maya の監視は解除されます。単独使用を終えるときは
`picker.dispose()` と `picker.deleteLater()` を呼びます。

### 接続状態の表示

`bd_util.ui.StatusIndicator` は状態を示す小さな円を描きます。入力フォーカスは取りません。
接続状態の判定とツールチップの設定は利用側で行います。

```python
from bd_util.ui import StatusIndicator

indicator = StatusIndicator(color="#00A496", diameter=8)
indicator.setToolTip("接続中")
indicator.show()

# 切断後は既存の表示部品を更新する
indicator.set_color("#D65C5C")
indicator.setToolTip("未接続")
```

入力行に組み込む場合は `StatusIndicator(parent)` で生成し、その行のレイアウトに追加します。
`color` は不透明な色を表す文字列で指定し、大文字の `#RRGGBB` 形式で取得できます。
`diameter` は論理ピクセル単位の直径で、`set_diameter()` に正の整数を渡して変更できます。
既定は青緑（`#00A496`）で直径 8 です。

変形の接続欄では属性欄の左に置き、実際の接続状態を色とツールチップで示します。
全件接続中は青緑、全件未接続は赤（`#D65C5C`）、両状態の混在はオレンジ（`#D99A47`）です。
接続元が異なっても、全件が接続中なら青緑を使います。
ノードと属性を組み合わせた `PlugPicker` は、両部品の利用状況を見て検討します。

## 第6段階 形状選択と撮影用の共通部品

### 工程6-15-4 SegmentedButtonGroup

`bd_util.ui.SegmentedButtonGroup` は、同じ幅のボタンから常に1項目だけを選ぶ部品です。
先頭を選んだ状態で表示し、別の項目を選んでも行や列の位置を保ちます。

```python
from bd_util.ui import SegmentedButtonGroup

group = SegmentedButtonGroup(("正面", "側面", "上面", "背面"), columns=2)
group.activated.connect(print)
group.set_current_index(2)  # 通知せずに上面を選ぶ
group.button(2).setToolTip("上から見る")
group.show()
```

項目は左上から右へ並び、`columns` 個ごとに次の行へ移ります。省略すると1行です。
`button_height` は1行の高さで、既定は16論理pxです。Mayaの表示倍率に合わせる場合は
`bd_util.maya.ui.maya_standard_control_height(parent)` の戻り値を渡します。

- `current_index()` は選択中の項目の番号を0始まりで返します。
- `activated` は、選択中の項目を再度押した場合も含め、押した項目の番号を通知します。
  `set_current_index(index)` で外部の選択に同期しても、この通知は発生しません。
- `button(index)` は各項目の `QToolButton` を返します。Tab移動ではボタン群を飛ばし、
  右クリックは親のメニューで扱えます。

[形状選択](../maya/ctrl_shp.md#工程6-15-形状選択と表示操作性の改善)では
8カテゴリを4列×2行に並べます。カテゴリの定義やアイコンの切り替えは利用側が担当します。

### 工程6-16-2 ModelEditorWidget

Maya 本体で `bd_util.maya.ui.ModelEditorWidget` をレイアウトに追加すると、
メニューとツールバーのない専用の Viewport 2.0 を表示できます。
スクリプトエディタからは次のように試せます。

```python
from bd_util.maya import ui
from bd_util.ui import qt

window = qt.QDialog(ui.get_main_window())
window.setAttribute(qt.Qt.WidgetAttribute.WA_DeleteOnClose)
window.setObjectName("bdPreviewWindow")
window.resize(480, 400)
layout = qt.QVBoxLayout(window)
layout.setObjectName("bdPreviewLayout")
view = ui.ModelEditorWidget(window, camera="persp")
layout.addWidget(view)
window.show()
```

**埋め込み前にウィンドウと親レイアウトに名前を付けます。** 名前のないレイアウトがあると、
Maya が生成する UI パスに `||` が入り、終了時の `cleanupModelPanelBar` で構文エラーに
なることがあります。ビューの名前だけでは解消しません。初回のバー更新より先に閉じる場合に備え、
共通部品は終了処理が未定義のときだけ標準の `updateModelPanelBar.mel` を読み込みます。

表示後に同じスクリプトエディタから実行します。

```python
view.set_camera("front")
view.set_display(grid=True)
image = view.capture()
print(view.panel, view.camera, image.size())
```

- `camera` にはシーンにあるカメラのシェイプ、または直下にカメラが1つある親を指定します。
  初期値は `persp` です。ビューごとにカメラを切り替えられます。同じカメラを使うビューには、
  そのカメラ自体の移動や回転が反映されます。
- `view.set_objects("pCube1", "pSphere1")` のように表示するDAGノードを指定できます。
  引数なしの `view.set_objects()` で制限を解除します。シーンの選択は変わりません。
  名前が重複する場合はDAGパスを渡してください。解決できない指定では `ValueError` が発生し、
  直前の表示対象を維持します。
- `grid`、`heads_up_display`、`selection_highlighting` は既定で全てOFFです。
  作成時に指定でき、`set_display()` では指定した項目だけを更新します。
  背景はMayaの設定を使います。通常ビューの[ハイライト操作](#選択項目のハイライト)から独立しています。
- `capture()` は再描画したビューを左上原点の不透明な `QImage` で返します。寸法は
  Mayaの実描画領域に従うため、ウィジェットのサイズと異なる場合があります。非表示中は
  `RuntimeError` になります。透過アイコンの生成には専用の `modelPanel` 名を
  [撮影用の session(view.panel)](../maya/ctrl_shp.md#撮影用パネルと完成見本) に渡します。
  埋め込みビューの確認には `capture()` を使ってください。Maya 2025で親の `QWidget.grab()`
  を使うと、実際の画面では正しい構図でも取得画像だけが歪む例がありました。
- 一時的に隠す場合は `hide()` と `show()` で同じパネルを使えます。`dispose()`、親を含む
  ウィジェットの破棄、utilのリロード時にはパネルと専用の表示対象リストを解放します。
  `dispose()` は複数回呼べます。`is_disposed` が真になったら新しい部品を作成してください。

### 工程6-16-3-1 開発メニューの共通化

各ツールのメニューバーには `bd_util.maya.ui.ToolMenuBar` を使えます。
通常の項目を `addMenu()` で追加した後に `add_development_action(項目名, 実行する関数)`
を呼びます。開発用の項目は登録順に並びます。bdCtrlShpEditor ではこの部品に
bdCtrlShpIconEditor の起動用関数を登録し、実行時にだけ撮影ツールを読み込みます。

Mayaのスクリプトエディタで試す例です。チェックの変更は実際の個人設定に保存されます。

```python
from bd_util.maya import ui
from bd_util.ui import qt

window = qt.QDialog(ui.get_main_window())
window.setAttribute(qt.Qt.WidgetAttribute.WA_DeleteOnClose)
window.resize(360, 120)
layout = qt.QVBoxLayout(window)
bar = ui.ToolMenuBar(window)
layout.setMenuBar(bar)
bar.addMenu(qt.QMenu("設定", bar))
bar.addMenu(qt.QMenu("ヘルプ", bar))
bar.add_development_action("動作確認", lambda: print("開発メニューから実行"))
window.show()
```

実行関数には引数を渡しません。戻ってきた `QAction` でツールチップや有効状態を設定できます。
通常の右クリック項目を加える場合は、`bar.context_menu_requested.connect(populate)`
で関数を登録し、`populate(menu)` に渡される `QMenu` にその都度項目を追加します。
表示と破棄はバーが担当します。項目がない場合は親ウィンドウの右クリック操作を維持します。

| 開発用アクション | 起動時の共通設定 | 「開発」メニュー | 特殊な右クリックで「開発メニューを表示」 |
| --- | --- | --- | --- |
| なし | ON／OFF | 非表示 | 非表示 |
| あり | OFF（初期値） | 非表示 | チェックなし |
| あり | ON | 表示 | チェックあり |

- **Ctrl＋Alt＋Shiftを押しながらメニューバーを右クリック** したときだけ、既存の
  右クリックメニューの末尾に「開発メニューを表示」を追加します。通常の右クリックは維持し、
  Dキーの押下追跡やMaya全体のショートカット登録は行いません。
- チェックを切り替えると、そのツールの「開発」メニューをすぐに表示・非表示にします。
  「ヘルプ」または「Help」がある場合はその左に置きます。開発用アクションが0件なら空のメニューも
  表示切り替え項目も作りません。
- 表示設定はMayaの年版ごとに `userPrefDir/bakedanuki/tools/_common/ui.ini` に保存し、
  同じ年版のツールで共有します。キーは `preferences/development_menu_visible` です。
  未保存や無効な値ではOFFとなります。書き込みに失敗した場合は警告を出し、元の表示を保ちます。
  保存値は最初の開発用アクションを登録するときに読み込みます。起動中の他のツールは表示を保ち、
  チェックも各画面の表示に従います。次に開くツールでは最後に保存した値が反映されます。
- 表示設定は起動項目を見せるために使います。[ファイルの更新可否](../maya/ctrl_shp.md#開発環境の確認とファイル更新)
  は撮影ツールが操作時に別途確認します。メニューバーは生成スクリプトや形状定義に依存しません。

## 工程6-18から6-21の共通部品の計画

bdCtrlShpEditor の各区画の内容やメニューの項目は利用側で決めます。

- **工程6-18-2 実装済み**　[固定見出しのグループ](#固定見出しのグループ)を追加しました。
  工程6-18-3で表示タブの Color と Display に使用し、各見出しに区画単位の初期化を追加しました。
- **工程6-21**　指定した範囲のチェック項目を続けて切り替えられる汎用メニューを用意します。
  その範囲のチェックを変更したときだけメニューを開いたままにし、範囲外の項目や
  通常のコマンドでは標準の動作を保ちます。クラス名は未定です。

次の箇所には既存の部品を再利用します。

- **工程6-18-1 実装済み**　本体とフォーカスの「変形可能にする」および
  「バウンディングボックスを指定する」の直下に [`HorizontalSeparator`](#仕切り線の共通化)
  を置きました。各チェックが ON・OFF のどちらでも仕切り線を表示します。
- **工程6-19**　本体とフォーカスの Offset を合わせる基準となる `transform` または
  `joint` の指定には、[`bd_util.maya.ui.NodePicker`](#ノードの指定) を使います。

## Viewの入力元の付け替え

`FloatSpinBox`、`FloatSlider`、`FloatValueStepSpinBox`、`FloatSliderSpinBox`、
`FloatRangeSliderSpinBox`と、対応する5種類の`Int` Viewは、
`set_source(source)`で新しい同型のViewModelまたはBindingへ接続できます。
`BoolCheckBox`、`EnumComboBox`、`StringLineEdit`も同じAPIを持ちます。
元のBinding・ViewModelは変更も破棄もせず、新しい確定値・範囲・候補・編集可否を
正本へ書き戻さずに表示します。新しい入力元が終了済みなら、切り替える前に拒否します。

付け替え時は、値・Step・範囲・文字列の未確定入力、enumのpopup、Sliderの連続操作を
取り消します。旧入力元の値変更や、切替前に予約済みだったQt破棄通知が新表示を
更新・無効化することはありません。入力handler内で接続先が変わった場合も、
残った旧入力を新旧どちらの正本にも適用しません。
Qt破棄通知は、Viewと同じ寿命の受信先へ一度だけ遅延配送します。
送信元の破棄で通知が失われるQt版でも、既存の次イベントでの無効化を維持します。

数値欄の値や表示情報など、通知の引数を必要としない処理は引数なしのQtスロットで受け、
表示中のViewModelから最新値を読み取ります。受信先は接続の世代ごとに分けます。
View自身の引数なしメソッドを呼ぶ場合、同じ接続群でViewの弱参照を共有します。
`FloatValueStepSpinBox` と `IntValueStepSpinBox` では値欄が入力元の終了を受け、
Step欄にも反映します。小数の単位・範囲変更時はStepの表示も更新します。
値だけの外部変更では、Step欄の下書きを残します。
範囲や単位表記が同じときは設定を省き、値が同じ場合も下書きは取り消します。
小数の上下限は表示桁で丸める前の値も比較し、後から表示桁を増やしても新しい範囲を保ちます。

確定済みStep、Sliderの操作範囲・分割数、表示精度、幅・配置・単位文字の表示、
View固有の入力設定と入力handlerは維持します。属性ごとに異なる設定やhandlerは
利用側で更新してください。範囲は`slider.setFloatRange()`／`setIntRange()`で変更できます。
複合Viewの`set_source()`は子Viewもまとめて付け替えます。
`BoolComboBox`も`set_source()`による入力元の変更に対応します。
Label・EnumRadioButtonGroup・Float3の複合Viewは今回の対象外です。

Mayaの選択変更では、古いBindingを`dispose()`してcallbackと対象を終了し、
現在の属性から新しくBindingを作って、保持したViewへ`set_source(new_binding)`を
呼び出します。Mayaの対象・値・属性定義や検証結果は選択間で使い回しません。
古いWidget自体へ`deleteLater()`を呼んだ後の再利用はできません。
`tests/ui/test_numeric_view_source.py`と
`tests/ui/test_scalar_view_source_reuse.py`で、切替・取消・旧通知と寿命を確認します。

## 新しいtoolへの導入

Mayaの複数属性Bindingは、監視を開始した直後の読取り結果を初回同期へ一度だけ渡し、
構築時の重複評価を省きます。初回取得中の変更・削除では全対象を再取得し、
通常refreshと入力前の検証は毎回正本を確認します。汎用Storeのgetterや
`monitor=False`の初期読取りは変更しません。詳しくは
[複数属性Bindingの初回同期](plugs_binding.md)を参照してください。

多数の属性を同期的に一括編集する場合、`MayaBoolPlugsBinding`、
`MayaFloatPlugsBinding`、`MayaIntPlugsBinding`、`MayaEnumPlugsBinding`、
`MayaStringPlugsBinding`へ`monitor=False`を指定できます。外部変更の自動同期と
Maya callbackの登録を省きますが、初期読取り、入力時の全対象検証、Undo、失敗復旧は
維持します。必要な同期は`refresh()`で行い、操作終了時は`finally`で`dispose()`を
呼んでください。通常の表示Bindingでは既定の`monitor=True`を使用します。
ドラッグ中など複数の入力をまたいで保持する場合は、`monitor_lifetime=True`も指定できます。
値通知を同期せず削除履歴だけを監視し、同名再作成へ接続し直しません。
書込み・復旧前と同値対象を含む終了時にも消失を確認します。
削除監視は表示用Registryから独立し、外部から表示監視を解除しても復旧まで保持します。
終了は`dispose()`で行い、書込み中は復旧が終わるまで削除監視だけを保持します。
属性追加・改名などによる候補の再選別は利用側で管理してください。
同じ操作用に作る複数Bindingは、`with shared_plugs_lifetime():`内で生成すると
`monitor_lifetime=True`の削除callbackをnodeごとに共有できます。
範囲を抜けても既存の監視は残り、各Bindingの`dispose()`と書込み・復旧の終了後に
自分の購読だけを解除します。入れ子の生成範囲は独立します。
削除済み対象はUndo・同名再作成で復活させず、Undo後の新Bindingは新しい監視世代で扱います。
表示監視・値・検証・Undoの単位は共有しません。

複数のscalar行を同時に構築する場合は、`with shared_scalar_plug_nodes():`内で
`resolve_bool_plug()`、`resolve_float_plug()`、`resolve_int_plug()`、
`resolve_enum_plug()`、`resolve_string_plug()`を呼び出せます。
node実体ごとに`NodeOperator`をその構築中だけ共有し、範囲内の`modifier_manager`も共通にします。
同じフルパスが連続した場合、直前の実体から取得した現在の経路とフルパスが
どちらも一致すれば名前の再検索を省きます。短名、ネームスペースの相対名モード、
実体や経路を確認できない場合は名前から検索し、経路が変われば以後のwrapperだけを作り直します。
属性の正式path・型も毎回照合し、属性や値・検証結果をcacheしません。
入れ子の範囲は独立し、例外時も索引を解放します。返却済みのplugはそのまま使用できます。
値の書込みやmodifierへの予約をまとめる用途ではなく、同期的な対象構築に限定してください。
`shared_plugs_lifetime()`とは独立し、値通知・削除監視・検証・Undoの境界は変更しません。

scalar値Pasteは、貼り付け対象が複数属性の場合に候補Storeの構築中だけこの共有を使います。
path絞込み・一値の複数path展開後の属性数で判断し、単一属性では共有範囲を作りません。
共有は共通の書込み計画を準備する前に終了し、初期除外・入力順・定義変更検出・削除監視・
Undo・失敗復旧は維持します。例外時も索引を解放し、次のPasteへ持ち越しません。

書込み直前の可否検証では、未接続かつ入力状態の追跡が不要な対象に対して
表示用の完全名・状態データを生成しません。実体、自身と祖先のlock、attributeの
writable、Mayaの変更許可は毎回確認します。接続または入力状態の追跡がある対象は
従来の詳細状態を取得し、全件事前検証・各書込み直前の再検証・Undo・復旧を維持します。
`inspect_scalar_attributes(node_name, paths=(...))`は指定した属性だけを入力順に調べ、
同じ実体の重複・存在しない属性・対応しない型を除きます。省略時は従来の全属性列挙です。
`inspect_scalar_attribute_types()`は同じ解決・分類規則で正式pathと型だけを返し、
表示名・表示フラグを取得しません。操作対象の照合に使い、値・enum定義・書込み可否は
Bindingなど各操作側で検証してください。

`EnumComboBox`は現在と同じ項目の明示選択も入力handlerへ渡します。
多数ノードへの「代表と同じ値に揃える」に利用でき、表示同期からは呼び出されません。

一行の文字列属性には[string binding](string_binding.md)を使用できます。
属性ではなく既存ノードの名前を正本にする場合は、
[node name binding](node_name_binding.md)を同じ`StringLineEdit`と`StringLabel`へ接続できます。
最初の題材は既存jointの`.otherType`です。Maya属性正本、Python属性正本、
Python正本とMaya属性の双方向同期、および編集中の外部変更を扱います。
`MayaStringPlugsBinding`では複数jointの`.otherType`を一回のUndoで揃え、
混在・編集不可対象・入力中の外部変更を確認できます。
string基盤とbdChannelBoxへの組込みは利用者によるMaya本体確認まで完了しています。
拡張時に維持する仕様と検証入口は[string bindingの開発引き継ぎ](string_binding.md#開発完了と拡張時の確認)を参照してください。

enum属性の編集には[enum binding](enum_binding.md)を使用できます。
`EnumBinding`はPython属性、`MayaEnumPlugBinding`はMaya属性を正本とし、
`MayaEnumBinding`はPython正本とMayaを双方向同期します。
`EnumComboBox`・`EnumRadioButtonGroup`・`EnumLabel`は同じBindingを共有し、
飛び番・負数・未定義値にも対応します。ラジオボタンは横並び・縦並びを選べます。
`EnumComboBox(..., wheel_requires_focus=True)`は、フォーカスのないホイール入力を
親Widgetへ渡します。生成後も`wheel_requires_focus()`と`set_wheel_requires_focus()`で
切り替えられ、クリック・Tabでフォーカスを得た後のホイール選択は維持します。
`MayaEnumPlugsBinding`は同じ定義の複数属性を一括編集し、混在状態とUndoに対応します。
定義検証では`MPlug.attribute()`の`MObject`実体を共有する対象をまとめ、検証のたびに
各共有定義を新しく取得して比較します。`drawStyle`などの標準属性を多数ノードで扱う際の
重複取得を削減し、標準／動的の区分だけで定義を不変とは扱いません。同名・同内容でも
別実体の定義は共有しないため、全対象が別実体のカスタムenumなら取得数は減りません。
定義を操作間で使い回したり、変更通知だけで鮮度を判断したりせず、定義変更の検出と
Undo・途中失敗の復旧を維持します。Viewとメニュー、公開APIの使い方は変わりません。

別実体のカスタムenumを多数まとめて同期入力する場合は、
`apply_plugs_values(..., enum_validation="operation")`を明示できます。
開始時の全定義を固定し、書込み直前の基準と当該対象、終了時の全対象を新しく確認します。
既定の`"per_write"`より変更の発見が遅れる場合があり、失敗時は値の復旧を試みます。
外部callbackの副作用や定義自体は戻しません。対象範囲と復旧の詳細は
[複数属性の一括入力](plugs_binding.md#異なる属性群を一操作で編集する)を参照してください。

enum基盤は今回の合意範囲まで実装・動作確認を完了しています。
設計判断と次回開発への引き継ぎは[enum MVVMの到達点と今後の拡張](enum_roadmap.md)を参照してください。

新しいMaya toolでは、次の順にUI基盤を組み込みます。

1. Mayaの通常Windowには`MayaWindowController`、workspaceControlを使うUIには
   `MayaDockableWindowController`を選ぶ。
2. controllerをmodule単位で1つ生成し、dockable Windowでは`control_id`と
   `DockRestoreSpec`のmodule・functionをrelease後も維持する。
3. 永続化する場合は`tool_name/windows/main`のような固定`settings_path`を決める。
4. Widget内部状態は全Widgetを`UiStateManager`へ登録した後、通常Windowでは
   `MayaUiStateTracker.for_window()`、dockable Windowでは`for_dockable()`へ接続する。
5. tool固有のMaya callbackはWindowをownerとする`MayaCallbackRegistry`へ登録する。
6. UIのreset操作には`reset_and_show_ui_layout()`を使い、破棄、保存状態削除、再表示の
   順序をtool側で組み直さない。
7. module reload前は`dispose()`で古いWindow、workspaceControl、Maya callbackを完全に
   破棄してからreloadする。

controllerの`retain`は既定で`False`です。タイトルバーのcloseと`controller.close()`は
Windowを完全破棄し、Windowが所有するMaya callbackも解除します。close後の再表示でも同じ
instanceとcallbackを維持する必要があるtoolだけ、`retain=True`を明示します。`dispose()`は
設定にかかわらず完全破棄するため、module reload前とUI配置resetに使用します。

## 共有Mayaメインメニュー

`bd_util.maya.ui.register_menu_item()`は既定でMaya上部に`bakedanuki`を作り、その下のcategoryへ
package所有の項目を登録します。tools、rigなどのpackageは各自の起動処理から呼び、
utilは利用側packageをimportしません。クリック時の処理は`command`に渡します。

### 起動設定とメニュー配置

`bd_tools`を導入したinteractive Mayaの初回起動時に、コメント例を含む`config.toml`を
`cmds.internalVar(userPrefDir=True)/bakedanuki/`へ自動作成します。
Mayaのバージョンや言語で`userPrefDir`が異なれば、それぞれの設定ファイルを使います。
`ensure_config_file()`を明示的に呼んだ場合も同じファイルを用意します。
既存ファイルは書き換えません。同じフォルダの`menu.json`はUI操作で変わる表示状態、
`config.toml`は利用者や管理者が編集する起動設定です。配布packageの更新や
`uninstaller.py`では削除・上書きしません。
現時点で対応するTOML項目は`[menu].parent_menu`です。

```toml
[menu]
# parent_menu を指定しない場合、bakedanuki は最上位メニューに表示されます。
# 配置先には、bakedanuki の登録前に作成される既存のメニューを指定してください。
# 表示名ではなく、Maya の UI 名を「|」でつないだパスを指定します。
# parent_menu = "MayaWindow|customToolsMenu|freeToolsMenu"
```

`[menu]`の`parent_menu`を有効にすると、既存の`freeToolsMenu`の直下へ
`bakedanuki`が作成されます。配置先より内側のcategoryと項目は変わりません。
既存項目の末尾へ追加します。配置先が空で遅延生成用の`postMenuCommand`を持つ場合は、
先にMaya本来の初期化を実行します。Windowsメニューのように初めて開くときに
項目を作るメニューでも、標準項目の生成を妨げません。
`parent_menu`には実際のMaya main windowから始まる完全なUIパスを指定します。
表示ラベルを使った探索、親メニューの自動作成、親メニューの削除は行いません。
指定されたメニューが未作成、不正なTOML、未知のキーの場合はエラーを報告し、
最上位へは切り替えません。別の起動処理で親メニューを後から作る場合は、
その作成後に`bd_tools.install_menu()`など利用側packageの登録処理を呼んでください。
設定変更中のセッションでは既存メニューを移動せず、異なる配置先への登録は
エラーにします。設定変更後はMayaを再起動して反映してください。

個人用設定ファイルの場所はScript Editorで確認できます。

```python
from bd_util.maya.ui import ensure_config_file

print(ensure_config_file())
```

配置先のUI名は、MayaのScript EditorをPythonに切り替えて確認できます。
次のコードは上部メニューの表示名と完全なUIパスを並べて出力します。
`parent_menu`には右側のUIパスを指定してください。

```python
import maya.cmds as cmds

for path in sorted(cmds.lsUI(menus=True, long=True) or []):
    if path.startswith("MayaWindow|") and path.count("|") == 1:
        print(f"{cmds.menu(path, query=True, label=True)} : {path}")
```

例えばWindowsメニューのUIパスが`MayaWindow|mainWindowMenu`なら、
`config.toml`を次のように編集します。Mayaを再起動すると、Windowsメニューの
既存項目の末尾に`bakedanuki`が表示されます。

```toml
[menu]
parent_menu = "MayaWindow|mainWindowMenu"
```

組織・プロジェクト用の設定では、起動環境の`BAKEDANUKI_CONFIG_FILE`に
外部TOMLの絶対パスを指定します。ファイル名と拡張子は任意ですが、内容は
TOML形式にしてください。このファイル全体を
個人用TOMLより優先して読み、内容を暗黙にマージしません。
設定や親メニューに不備があれば
エラーを報告します。例えばWindowsの起動バッチでは次のように設定します。

```bat
set "BAKEDANUKI_CONFIG_FILE=D:\studio\config\project-a.toml"
start "" "C:\Program Files\Autodesk\Maya2025\bin\maya.exe"
```

起動バッチはTOMLのパスを渡すだけで、既存の親メニューはMaya側で先に作成します。
配布フォルダ内には自動生成の元となる
`bd_util/maya/ui/config.template.toml`を同梱します。利用者が編集する
個人用ファイルは配布フォルダの外にあるため、packageを入れ替えても保持されます。

```python
from bd_util.maya.ui import register_menu_item, unregister_menu_owner


def install_menu() -> bool:
    """Maya UI初期化後にpackageの項目を登録する。"""
    return register_menu_item(
        owner="bd_tools",
        category="tools",
        item_id="bdChannelBox",
        label="bdChannelBox",
        command='python("import bd_tools.bd_channel_box; '
        'bd_tools.bd_channel_box.show()");',
        source_type="mel",
    )


def uninstall_menu() -> None:
    """packageのreload前・終了時に項目を解除する。"""
    unregister_menu_owner("bd_tools")
```

`owner`、`category`、`item_id`には英字で始まる英数字と`_`の固定識別子を指定します。
`owner`と`item_id`の組はpackage内で一意です。同じ組を再登録するとlabel・コマンド・言語を
更新し、categoryを変更した場合は古い項目を移動します。`unregister_menu_owner()`は
指定ownerの項目だけを削除し、空になったcategoryと`bakedanuki`を片付けます。UI名と`docTag`で
所有を確認するため、utilのmodule状態を再作成しても他packageの項目を削除しません。
`owner`はpackageごとに固定し、複数packageが同じ`category`を使用しても構いません。
`label`は表示文字列で、UI名は`owner`・`item_id`から作られます。表示名だけを変更する
場合は識別子を維持してください。Maya上部の表示名は`bakedanuki`ですが、rootの内部UI名
`bdUtilMainMenu`は既存メニューの再利用とreloadのため維持します。

共有rootと各categoryは`tearOff=True`で作成します。メニュー先頭の点線を押すと、
Maya標準の切り離しWindowを表示できます。既存メニュー配下へ配置したrootも同じ仕様です。
切り離し側は元の項目・コマンド・設定チェックと同期し、owner解除で項目を更新します。
最後の項目がなくなり元メニューを削除すると、切り離しWindowもMayaが閉じます。
別ownerの項目が同じcategoryやrootに残る場合は、そのメニューと切り離しWindowを維持します。
reloadで破棄したメニューの切り離し状態や位置は独自保存せず、必要な場合は再度切り離します。
作成時のフラグなので、更新後はMaya再起動または元メニューの再生成で反映します。

`command`にはスクリプト文字列か引数なしのPython関数を指定します。
`source_type`の既定は`"python"`で、MEL文字列には`"mel"`を明示します。
文字列は変更せず`cmds.menuItem(command=..., sourceType=...)`へ渡し、
空または空白だけのスクリプトは拒否します。Python関数は従来どおりMayaが渡す
UI引数を除いて呼び、`source_type="python"`だけを受け付けます。
再登録時は関数・MEL文字列・Python文字列の切替も反映します。

Shelfや標準マーキングメニューへ保存するツール起動項目には、上例のように
毎回importして公開APIを呼ぶMEL文字列を推奨します。Maya標準のメニューからShelfへの
転送ではコマンドと言語が引き継がれ、保存先から元のメニューや関数登録を参照しません。
toolsの配置がPythonから解決できれば、メニュー自動登録OFFでも実行できます。
Python関数そのものはprocess内の参照です。Shelf Editorなどに表示される
`<function ... at 0x...>`は実行可能なソースではないため、保存する起動項目には使いません。
任意のPython関数からスクリプト文字列を自動生成する機能は提供しません。

`icon_path`には画像fileの`str`または`Path`を指定できます。利用側packageが自分の
配置を基準に絶対pathを組み立て、画像と一緒に配布します。`icon/__init__.py`と同じ
フォルダの画像は、共通の`bd_util.py.path.resolve_relative_path()`で解決できます。

```python
from pathlib import Path
from typing import Final

from bd_util.py.path import resolve_relative_path

MENU: Final[Path] = resolve_relative_path(__file__, "my_tool.png")
```

`base_file`は`str`または`Path`、`relative_path`はそのファイルのフォルダを基準にした
相対パスです。`sub/file.png`のようなサブフォルダを含む指定も受け付け、画像以外の
JSONなどにも利用できます。呼び出し元を自動調査せず、明示された配置から`Path`を返します。
関数は`pathlib`だけで実装し、対象の存在確認・読み込みやUI登録は行いません。
ただし`bd_util`自体はMaya向けpackageであり、このimportでも親packageを読み込みます。

`register_menu_item()`へ相対pathを渡した場合は
登録時の作業directoryを基準に解決します。`Maya.env`や`XBMLANGPATH`への追加は不要です。
utilは画像を読み込めることを確認して`cmds.menuItem(image=...)`へ絶対pathを渡します。
画像の欠落・フォルダ指定・破損では`RuntimeWarning`を出し、画像なしで項目を登録します。
同じownerとitem IDの再登録でも画像を更新し、`icon_path=None`または省略で解除します。
同名PNGの差し替えも反映するため、対象項目のQActionには画像を直接読み直して設定します。
Mayaの画像path情報はシェルフ用にも保持し、全体の画像キャッシュは消去しません。
実表示はMayaのPreferences > Interface > Show icons in menus設定に従い、
このAPIは表示設定を変更しません。画像pathを調べるためにツール本体をimportする必要は
ありません。シェルフボタンの登録・保存やツール画像の所有は利用側packageの責務です。

`userSetup.py`などのMaya起動スクリプトからは、Maya UI初期化後に
`maya.utils.executeDeferred()`で登録処理を呼びます。batchやmain window生成前は
`register_menu_item()`が`False`を返し、UIを変更しません。menu項目の登録では利用者の
`userSetup.py`やsceneを編集せず、menuはMaya process内だけに作成します。

### 新しいpackageからメニューを追加する

利用側packageは、自分のMaya Module内に`scripts/userSetup.py`を置き、UI初期化後の
遅延処理を予約します。例えば将来の`bd_rig`では次の構成にします。

```python
# scripts/userSetup.py
try:
    __import__(
        "bd_rig._startup", fromlist=("schedule_menu_install",)
    ).schedule_menu_install()
except Exception:
    __import__("traceback").print_exc()
```

Mayaは複数の`userSetup.py`を同じ`__main__`辞書で実行するため、この入口では一時的な
グローバル名を残しません。自packageの`_startup.py`でbatch起動を除外し、遅延処理内で
共通設定を読みます。

```python
# bd_rig/_startup.py
from maya import cmds, utils


def _install_menu_deferred() -> None:
    """起動時表示が有効ならrigの項目を登録する。"""
    from bd_util.maya.ui import (
        ensure_config_file,
        is_menu_auto_install_enabled,
    )

    ensure_config_file()
    if not is_menu_auto_install_enabled():
        return
    from .menu import install_menu

    install_menu()


def schedule_menu_install() -> None:
    """interactive起動後にrigのメニュー登録を予約する。"""
    if cmds.about(batch=True):
        return
    utils.executeDeferred(_install_menu_deferred)


__all__ = ["schedule_menu_install"]
```

自packageの`menu.py`で固有の`owner`、目的の`category`、固定の`item_id`を指定して
`register_menu_item()`を呼びます。tool本体はクリック時に読み込み、reload前には
`unregister_menu_owner(owner)`で自packageの項目を解除します。reload機構がある場合は
この解除処理を破棄callbackへ登録してください。表示設定がOFFでも、明示的に呼ぶ
`register_menu_item()`は引き続き利用できます。

`bakedanuki`の末尾には「Maya 起動時に bakedanuki メニューを表示」のチェック項目を置きます。
初期値はONです。OFFにしても現在のセッションのメニューと明示的な
`register_menu_item()`は維持し、次回起動時から各packageの自動登録だけをスキップします。
設定は現在のMayaバージョンの`prefs/bakedanuki/menu.json`へ
`{"show_menu_on_startup": false}`または`{"show_menu_on_startup": true}`として保存します。
チェック操作はこのファイルだけを更新し、Mayaの`savePrefs`は呼びません。
ファイルがまだない場合は旧`bakedanukiMenuAutoInstall` optionVarを読み、旧設定も
なければONとして扱います。ファイル作成後は専用ファイルを優先します。
旧JSONキー`auto_install`も読み取れます。次にチェックを切り替えるかinstallerで
再有効化すると、新しいキー名だけで保存します。
`is_menu_auto_install_enabled()`で読み、`set_menu_auto_install_enabled()`で変更できます。
各packageは起動時のdeferred処理で設定を読み、自動登録の有無を判断してください。
実際の設定ファイルの場所はMayaのScript Editorから確認できます。

```python
from pathlib import Path
from maya import cmds

print(Path(cmds.internalVar(userPrefDir=True)) / "bakedanuki" / "menu.json")
```

ファイルは初回のチェック切り替え、またはinstallerによる再有効化時に作成されます。
値を直接編集した場合も、起動時の
自動登録への反映は次回のMaya起動からです。

OFFのまま再起動すると`bakedanuki`メニューは自動表示されません。共通`installer.py`を再び
viewportへドロップすると、Module pathが登録済みでも確認後にONへ戻します。
反映にはMayaの再起動が必要です。この操作は利用者の`userSetup.py`とsceneを変更しません。

## 開いていたtoolの再表示

`bd_util.maya.ui`の`register_open_tool()`と`unregister_open_tool()`は、表示中の
toolをpackage名・tool ID・再表示用module/function名で管理します。通常の`show()`と
Mayaの`uiScript`からの`restore()`が成功した後に登録し、タイトルバーのclose、
`closeEvent()`、`dispose()`では登録を解除します。inactiveなdock tabも開いているtool
として扱います。遅れて届いた旧Windowの終了通知が新しいWindowの登録を消さないよう、
Windowごとに異なる`token`を渡します。

Mayaが`uiScript`を後回しにしたdockは、Widgetの登録だけでは見つかりません。
利用側はtoolごとの`workspaceControl`名を`snapshot_open_tools(dock_tools=...)`へ渡し、
存在して表示状態にあるcontrolを再表示対象へ含めます。閉じたcontrolは含めません。

リロードを担当する側は、終了処理の前に`owner`を指定して`snapshot_open_tools()`を呼びます。
結果は4つの文字列からなるtupleだけなので、util自体をreloadする間も呼出元の局所変数に
保持できます。packageを依存順に再importした後、新しいutilの`reopen_tools()`へ渡します。
この関数は保存したmodule/function名を再importして呼び出し、失敗しても残りのtoolを
試してから例外を通知します。各toolの`show()`が通常の経路で再登録します。

このAPIはUIの再表示だけを扱います。packageのreload対象と順序は利用側の開発用入口が
決めます。Maya起動時のdock配置復元は従来の`uiScript`が担当し、開発reload時の正確な
タブ位置・前面状態は再現対象に含めません。

## 属性の公開状態とlock

`bd_util.maya.ui.MayaChannelStateBinding`は、複数scalar属性のChannel Box公開状態と
lockを属性値から独立して編集します。配列配下ではないnumeric・unit・enumの既存
`PlugOperator`を渡します。compoundは子を指定し、enumの項目定義一致は要求しません。

```python
from bd_util.maya.ui import MayaChannelStateBinding, resolve_float_plug

binding = MayaChannelStateBinding(
    [resolve_float_plug(name, "translateX") for name in ("ctrlA", "ctrlB")],
    parent=widget,
)
binding.set_display_state("channel_box")
binding.set_locked(True)
```

| `ChannelDisplayState` | `keyable` | `channelBox` |
| --- | --- | --- |
| `"keyable"` | `True` | `False` |
| `"channel_box"` | `False` | `True` |
| `"hidden"` | `False` | `False` |

HideはChannel Boxの公開状態であり、`MFnAttribute.hidden`は変更しません。
読み取りはsceneを書き換えず、入力時だけ上表の状態へ変更します。
表示フラグとlockは独立し、表示操作では値・lock・入力接続を変更しません。

`binding.state`はimmutableな`MayaChannelStateSnapshot`です。先頭の代表状態を
`display_state` / `locked`、利用可能な対象の混在を`display_mixed` / `lock_mixed`、
操作可否を`can_set_display` / `can_set_locked`で取得します。`target_count`、
`display_writable_count`、`lock_writable_count`と、対象ごとの`targets`も参照できます。
`MayaChannelTargetState`には`plug_name`、`is_available`、`parent_locked`、
`display_reason` / `lock_reason`と操作別の可否があります。

値がlock中または入力接続中でも表示操作は可能です。親compoundがlock中の対象は
lock操作から除外し、親を暗黙にunlockしません。node自体がlock中の場合もlock操作から
除外します。代表が操作不可なら該当操作全体を停止し、後続の操作不可属性は除外します。
node lockなどMayaが属性変更を通知しない状態は、`refresh()`または入力直前に再判定します。

属性定義の初期設定で`keyable`と`channelBox`が両方Trueの特殊状態も存在します。
この状態はKeyableとして表示しますが、Maya標準Undoで元へ復元できないため表示変更を
拒否し、`display_reason`へ理由を返します。後続対象だけが該当する場合は表示操作から
除外します。lock操作にはこの制約を適用しません。

初期構築と`refresh()`は書き込まず、各setterは実変更の有無をboolで返します。
全対象の差分だけを一回のMaya標準Undoにまとめ、無変更時は履歴を増やしません。
表示フラグは個別の`setAttr`として記録するため、Undoで対象ごとの元フラグへ戻ります。
途中失敗では適用済み対象の表示またはlockを同じchunk内で逆順に復旧します。
復旧も失敗した場合は`ExceptionGroup`で両方の原因を通知します。

`state_changed`で再描画し、`edit_failed(str)`で失敗理由を表示できます。channelBoxだけの
外部変更、親lock変更、改名、Undo / Redoに追従し、削除済み対象はUndoや同名再作成で
自動再接続しません。終了時は`dispose()`を呼び、callbackを即時解除します。
Qt owner破棄とMaya終了時にも解除され、終了状態は`is_disposed`で確認できます。
型付き入力契約`MayaChannelStatePlug`も同じ公開入口から利用できます。

Undo / Redo中の属性通知は途中状態を読まず、復元後のQt event loopで最終状態へ
一度だけ同期します。通常の外部変更は即時同期し、削除履歴はUndo中も直ちに記録します。
同期前の`dispose()`とQt owner破棄では、予約した再読取りを行いません。
`tests/maya/ui/test_binding_undo_refresh_batch.py`で連続chunk、Undo中のQt再入、
削除・破棄と最終同期の読取り回数を確認します。

多数対象では実体索引で重複と通知nodeを判定し、そのnodeに属するplugと祖先だけを
照合します。hashが同じ別nodeを混同せず、入力中も削除履歴を保持します。
操作前の検証、Undo、復旧とcallback本数を維持します。
`tests/maya/ui/test_channel_state_binding.py`でhash衝突、改名、同名削除再作成と
多数対象の通知時の照合回数を確認します。

## ボタンのなぞり操作と共有Undo

`bd_util.ui.RadioButtonSweep(scope)`へ`add_button(radio)`で標準の`QRadioButton`を
登録すると、左ドラッグで通過したボタンを選択できます。各行の排他グループは利用側で
構成します。Mayaへの依存はなく、登録ボタンの通常の`click()`を使います。
`scope`にはボタンを含むWidgetを指定し、スクロール領域では`QScrollArea`本体を渡します。
操作補助を存続する本体が所有し、hostが差し替えられるviewportは判定時に取得します。

- 押下直後は標準操作を維持し、Qtのドラッグ開始距離を超えると`started`を通知します。
- 経路上の有効・可視なボタンを通過順に選択し、選択済みのボタンは再入力しません。
  同じ行の別の選択肢へ移動したり、元の選択肢へ戻ったりする操作も可能です。
- 判定はscope（スクロール領域では現在のviewport）の表示範囲内に限ります。文字部分もクリック領域として扱い、
  未登録のボタンやチェックボックスは対象にしません。
- release、Escape、フォーカス・マウス取得喪失、非表示、無効化で終了し、`finished`を通知します。
  他のキー入力でも終了して通常処理へ渡します。自動スクロールはせず、なぞり中はホイールを消費します。
- 行の差し替え前に`clear()`、外部状態変更で`finish()`、Window終了・reload前に`dispose()`を呼びます。
  アプリケーションのイベント監視は押下中だけ有効です。

`bd_util.ui.CheckBoxSweep(scope)`は、同じマウス追跡・中断処理を使ってチェックボックスを
なぞれます。`add_button(check_box)`で登録し、押下時が`Checked`ならOFF、
`Unchecked`・`PartiallyChecked`ならONを適用値として固定します。
同値は書き込まず、混在表示が残っていても同じボタンへの入力は一操作一回です。
ラジオボタンとチェックボックスは、それぞれ登録された種類だけを操作します。

既定では`setCheckState()`で表示を変更します。`clicked`は発行しません。
Binding接続には`add_button(check_box, on_change=set_locked)`のように
`Callable[[bool], None]`を渡してください。なぞり中はこの入力先だけを呼び、
書込み・表示同期・操作拒否時の復元を入力先へ委ねます。
通常クリック・キーボード入力は元のWidgetへ渡すため、別途`clicked`へ同じ入力先を接続します。
開始／終了通知、`is_active`、`finish()`・`clear()`・`dispose()`もラジオ版と共通です。

両方の`add_button()`は、`apply_unchanged=False`と`group=None`を省略できます。
`apply_unchanged=True`では表示が要求状態と同じでも入力します。基準の一対象だけを
表示し、他の対象へも同じ状態を適用する用途で使います。チェックボックスには
`on_change`を渡し、ラジオボタンでは`on_change: Callable[[], None]`を渡すか、
未指定のまま既存の`clicked`経路へ委ねます。明示した入力先は表示同期も担当します。
ラジオボタンで`on_change`または`apply_unchanged`を指定した場合と、チェックボックスでは、
一ドラッグ中に同じボタンへ一回だけ要求し、表示が変わらなくても往復・releaseで再要求しません。
通常クリックとキーボード入力は、これらの指定によって変更しません。

`group`を指定したボタンから開始すると、開始時の`group`と`==`で等しい登録だけを
操作します。列ごとに`"keyable"`・`"channel_box"`・`"hidden"`などを渡せば、横移動で
別列へ触れても変更しません。`None`のボタンから開始した場合は、従来どおり全登録を
対象にします。再登録はそのボタンの設定を置き換え、`clear()`は入力先とgroupも解放します。
`tests/ui/test_radio_button_sweep.py`と`test_check_box_sweep.py`で、同値要求・往復・
列横断・通常クリックの独立性・登録解除を確認します。

`bd_util.maya.ui.MayaEditSession(owner, chunk_name="ContinuousEdit")`は、Viewや属性型に
依存しないUndoのまとまりです。`begin()`で開始し、差分を書き込む部分だけを`write()`で
囲んで、操作終了時に`finish()`します。`is_editing`で追加入力が可能か確認できます。
所有者破棄時も閉じますが、利用側は選択・scene変更やreloadの前に明示的に終了してください。
これはUndo chunkを開く仕組みなので、無関係なMaya commandを実行する前にも終了が必要です。

状態編集Bindingでは次のように複数行を共有できます。なぞり中も即時反映する用途では、
`begin()`と`finish()`を操作の開始・終了通知へ接続します。

```python
from bd_util.maya.ui import MayaEditSession

session = MayaEditSession(widget)
session.begin()
try:
    binding_a.set_display_state("hidden", edit_session=session)
    binding_b.set_display_state("channel_box", edit_session=session)
    binding_c.set_locked(True, edit_session=session)
finally:
    session.finish()
```

状態Bindingは実際に差分がある場合だけ`write()`を使い、無変更ならUndo履歴を増やしません。
Undo無効設定は変更せず、書込み中の終了要求は内側のchunkを閉じてから反映します。
例外時にもセッションは終了しますが、過去の成功した入力の自動rollbackはしません。
利用側では`finished`を操作補助の終了へも接続し、失敗後の追加入力を止めます。
Channel Editorはこの構成を使い、フィルターによる行の除外だけを操作終了まで保留します。

## ツリーの枝の一括開閉

`bd_util.ui.TreeWidget`は`qt.QTreeWidget`を継承しています。展開矢印をShift＋左クリックすると、
クリックした枝の開閉状態に配下のすべての枝を揃えます。折りたたまれている途中の枝も対象です。
ほかの枝や現在の行選択は維持されます。

```python
from bd_util.ui import TreeWidget, qt

tree = TreeWidget()
tree.setSelectionMode(qt.QAbstractItemView.SelectionMode.ExtendedSelection)
```

矢印の通常クリックはその枝だけを開閉します。項目名のShiftクリックにはQtの選択規則が適用され、
上の設定では範囲選択になります。開閉した項目には通常の`itemExpanded`・`itemCollapsed`が届きます。
項目データ、Mayaの選択との同期、展開状態の保存は利用側で管理します。
標準操作と一括開閉の確認には`tests/ui/test_tree.py`を使います。

## 中ドラッグによるツリーの移動要求

`bd_util.ui.MiddleDragReorderTreeWidget`は`TreeWidget`の一括開閉と左ドラッグの範囲選択を
保ち、中ドラッグで枝の移動を要求します。通常の`TreeWidget`ではこの操作は無効です。
中押下が選択行なら選択全体、未選択行ならその行だけを対象にします。選択中の親があれば
その子孫は親に含め、折りたたまれた枝の中の選択行も移動前のツリー順にまとめます。
`setHidden(True)`で隠した行とその子孫は、選択が残っていても単独の移動対象から除きます。
表示中の親を移すと、非表示の子孫も親と一緒に移動します。
無効な行からは開始できません。操作中は選択と現在行を維持します。

- 通常行の上半分・下半分では、その行の前・後に同じ深さの線を引きます。
- `can_drop_into(item)`が真の行では、上端・下端で前後に挿入し、中央では行を枠で囲んで
  直下の末尾に追加します。既定では子のある行が対象です。空のグループにも受け入れる場合は
  利用側でこのメソッドを上書きし、行の種類から判定してください。
- 下部の空白は最上位の末尾です。自分の子孫への移動や元と同じ位置への移動は無効です。
  `can_reorder(request)`で移動先をさらに制限できます。同じ位置での連続移動では判定結果を
  再利用し、解放時は再判定します。判定中はツリーを変更しないでください。
- `setAutoExpandDelay(600)`を指定すると、追加できる閉じた枝の中央で600ミリ秒待つと
  自動展開します。既定値は`-1`（無効）です。待たずに離すと閉じたまま追加できます。
  子が全て非表示の枝には追加できますが、点滅と自動展開は行いません。
- `setAutoExpandBlinkCount(2)`で、展開前に枠を2回点滅させます。既定値は`0`（無効）です。
  `setAutoExpandBlinkInterval(100)`は非表示と表示をそれぞれ100ミリ秒に設定します。
  回数は0以上、間隔は1ミリ秒以上を指定します。設定値は`autoExpandBlinkCount()`と
  `autoExpandBlinkInterval()`で取得できます。
- 点滅は展開時刻から逆算します。上の例では最初の200ミリ秒は枠を表示し、続く400ミリ秒で
  非表示と表示を2回繰り返します。展開までに収まる回数だけ点滅し、展開時刻は延ばしません。
  枠が消えている間も同じ場所へドロップできます。同じ枠内の移動では待ち時間を維持し、
  別の行へ動かすとその行で待機を始めます。挿入線、空の枝、展開済みの枝は点滅しません。
- 上下端に留まると50ミリ秒ごとに縦スクロールし、その都度、挿入先を更新します。
  スクロールで通過する枝は展開しません。余白は`setAutoScrollMargin()`で調整でき、
  `setAutoScroll(False)`で無効にできます。

有効な位置で中ボタンを離すと、`reorder_requested`が`TreeReorderRequest`を1回通知します。
`items`は移動する枝の先頭項目のタプル、`parent`は移動先の親項目（最上位では`None`）です。
`index`は**移動対象を取り除いた後**の移動先での挿入位置です。例えば同じ親の下に
`A, B, C, D`があり、`B`を`C`の直後へ移す場合は`2`になります。

挿入位置は非表示の兄弟も含めて数えます。表示行の間は、上下どちらの行から指しても
次の表示行の直前になります。最後の表示行の下は、非表示の兄弟も含めた末尾です。
例えば`A, B, C, D`の`B`を隠し、`D`を`A`と`C`の間に置くと、`index`は`2`で、
移動後は`A, B, D, C`になります。同じ親の中で表示順が変わらない移動は通知しません。

通知前に点滅・自動展開・スクロールを停止し、自動展開した枝は移動先の親と祖先だけを残して閉じます。
ドラッグ中の入力監視はツリー、表示領域、所属ウィンドウ、押下時のフォーカス先に限定します。
開始前から開いていた枝はそのままです。階層の変更は利用側で行います。要求に含まれる項目は
ツリーの再構築前に利用側の識別子へ変換してください。

Esc、領域外や無効な位置での解放、非表示、項目や選択の変更で操作を取り消し、
自動展開した枝と縦スクロール位置を元に戻します。利用側で確認画面を開いて取り消す場合は、
`reorder_requested`の同期処理中にツリーを再構築する前に`cancel_reorder()`を呼び出します。
移動要求と取消しの確認には`tests/ui/test_middle_drag_reorder_tree.py`を使います。

## 中ドラッグによる一覧の並び替え要求

`bd_util.ui.MiddleDragReorderListWidget`は、縦一列の`QListWidget`へ
中ボタンドラッグによる並び替え要求を追加します。左クリック・左ドラッグの
複数選択、Ctrl／Shift、キーボード選択はQt標準の処理を使います。
標準DnDを有効にすると左ドラッグが移動へ切り替わるため、この部品では
中ボタンの操作だけを追跡し、外部とのドラッグ転送は行いません。

- 選択行からの中押下は選択集合を保ち、選択外の行からはその一行だけを対象にする。
- Qtの開始距離を超えた後に行間の線と移動カーソルを表示し、上下端では自動スクロールする。
- 一覧内で解放すると、`reorder_requested`が`ListReorderRequest`を一回通知する。
  同じ順序になる挿入先、単発クリック、一覧外での解放では通知しない。
- Esc、非表示、Window／アプリの非アクティブ化、mouse grab解除、項目・選択の変更で
  取消し、タイマー・一時的なアプリ監視・カーソルを戻す。
- 利用側の表示モードやデータの切替前にも`cancel_reorder()`で明示的に取り消せる。

`ListReorderRequest.rows`は、移動前の行番号を表示順に並べた`tuple[int, ...]`です。
`before_row`は移動前の一覧にある行間を表し、0は先頭、元の行数は末尾です。
選択行を取り除く前の番号なので、利用側が削除後の挿入位置へ直すときは、
`before_row`より前にある選択行数を差し引きます。非連続選択も、元の相対順を保って
一つのまとまりとして挿入してください。

部品自身は項目を移動しません。利用側が要求を受けてデータを更新し、正式な識別子で
選択・現在行・スクロール位置を復元します。MayaのsceneやUndo、設定保存へは接続しません。
ドラッグ開始後に構造や項目データを変更した場合は、古い行番号の要求を破棄します。
`tests/ui/test_middle_drag_reorder_list.py`で通常選択、非連続移動要求、取消し、
同期的な一覧再構築と端スクロールを検証します。

## Qt binding facade

`bd_util.ui.qt`は、Maya同梱Qt bindingのimport先を集約します。toolやパッケージ内部では
`PySide`や`shiboken`を直接importせず、このmoduleを入口として使用します。

```python
from bd_util.ui import qt


class MyWidget(qt.QWidget):
    changed = qt.Signal()

    def __init__(self) -> None:
        super().__init__()

        label = qt.QLabel("My tool")
        layout = qt.QVBoxLayout(self)
        layout.addWidget(label)
```

頻出classは`qt.QLabel`のような短いaliasで公開します。公開aliasへ含まれないAPIも、元module
から利用できます。

`qt.QComboBox`は、画面内で可能な限り全候補を表示する共通サブクラスです。
`EnumComboBox`と`BoolComboBox`も同じ動作を継承します。
候補の追加・削除やmodelの差し替え後も表示件数を制限せず、画面に収まらない候補は
Qt標準のスクロールで選択します。表示位置と画面端の調整はQtへ任せます。
WindowsではQt標準に従い、タスクバーの領域もpopup表示に使う場合があります。
利用側が`setMaxVisibleItems(12)`などを指定した場合は、その件数を優先します。
`qt.QtWidgets.QComboBox`はQt本来のクラスのままで、共通サブクラスと同一ではありません。
元クラスを必要とする型検証には`qt.QtWidgets.QComboBox`を使うと、共通サブクラスも
受け付けられます。既存UIは作り直すと新しい既定値が反映されます。

2026-11-01、共通`qt.QComboBox`の全件表示について、利用者からbdChannelBox経由での
動作確認とcommit／push済みの報告を受け、本拡張を完了としました。
利用者が確認したMaya versionは未申告です。参照commitは`1c3f0b3c`です。
版別の自動テスト結果とMaya 2025 smokeのnative終了待機timeoutは、
この利用者確認とは別の検証記録として扱います。

```python
painter_path = qt.QtGui.QPainterPath()
```

`QtCore`、`QtGui`、`QtWidgets`に加えて、`wrapInstance()`、`getCppPointer()`、`isValid()`も
同じ入口から利用できます。診断用に現在のbinding情報も公開します。

```python
qt.QT_BINDING
qt.QT_BINDING_VERSION
qt.QT_BINDING_MAJOR_VERSION
```

実行時は新しいbinding候補から順に確認し、root packageが存在しない場合だけ次の候補へ
切り替えます。発見したbinding内部のimport errorやDLLの読み込み失敗はfallbackで隠さず、
そのまま送出します。PySideとshibokenは同じversionの組み合わせで読み込みます。

現在の対応MayaはすべてPySide6です。将来bindingのimport先が変わった場合は`qt.py`の候補へ
PySideとshibokenの組み合わせを追加します。module、頻出alias、利用側のimport方法は変更
しません。公開aliasはversion間の互換性を維持する小さな集合に限定し、利用頻度の低いclassを
網羅的に列挙しません。

## WindowController

`WindowController`は、factoryが生成した表示中のwidgetを1つ管理します。表示中に`show()`を
繰り返しても同じwidgetを返すため、意図しないtool windowの重複を防げます。

既定の`retain=False`では`WA_DeleteOnClose`を有効にし、タイトルバーのcloseと
`controller.close()`でwindowを完全破棄します。次の`show()`ではfactoryから新しいwindowを
生成します。`retain=True`ではclose後もinstanceを保持し、次の`show()`で同じwindowを
再表示します。`dispose()`は`retain`にかかわらずwindowを閉じ、Qt event loopへ削除を
予約します。

`MayaWindowController`は同じlifecycle管理にMaya main windowのparentingを加えます。
factoryはMaya main windowを引数として受け取ります。

```python
from bd_util.maya.ui import MayaWindowController
from bd_util.ui import qt


class MyWindow(qt.QDialog):
    def __init__(self, parent: qt.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("My Maya tool")


controller = MayaWindowController(MyWindow)


def show() -> MyWindow:
    return controller.show()
```

非表示中も同じWindowとcallbackを維持するtoolでは保持を明示します。

```python
controller = MayaWindowController(
    MyWindow,
    retain=True,
)
```

同梱sampleはMayaのScript Editorから開けます。

```python
from bd_util._sample.maya.ui import simple_window

simple_window.show()
```

`get_main_window()`はbatch MayaとMaya初期化前には`None`を返します。そのため、これらの
環境でmoduleをimportしてもMaya UIを取得しに行きません。

## StoreベースのMVVMによるbool値同期

通常の利用では、`BoolBinding.from_attribute()`でPythonのbool属性とViewModelを
まとめて作成し、Bindingを必要なViewへ渡します。

```python
from dataclasses import dataclass
from bd_util.ui import BoolBinding, BoolCheckBox, qt


@dataclass
class ToolData:
    visible: bool = True


class ToolWidget(qt.QWidget):
    def __init__(self, data: ToolData, parent=None):
        super().__init__(parent)
        self.binding = BoolBinding.from_attribute(data, "visible", parent=self)
        self.check_box = BoolCheckBox(self.binding, "Visible", self)
        layout = qt.QVBoxLayout(self)
        layout.addWidget(self.check_box)
```

5種類のQt Bool Viewは、第1引数に`BoolBinding`（`MayaBoolBinding`・`MayaBoolPlugBinding`を含む）と
`BoolViewModel`の両方を受け付けます。View内部の入力・表示はどちらでも同じViewModelへ
接続され、`view.view_model`から具体的な`BoolViewModel`を取得できます。
既存の`view_model=`キーワードも使用できます。

```python
check_box = BoolCheckBox(binding, "Visible")
another_view = BoolCheckBox(view_model=binding.view_model, text="Visible")
assert check_box.view_model is another_view.view_model
```

Bindingを渡したViewは、そのBindingも参照保持します。Viewを閉じる際にBindingの
`dispose()`を呼んだり、BindingやViewModelのQt parentを変更したりはしません。
共有Bindingの終了は引き続きownerが管理します。Bindingの明示終了やQt親の破棄は
Viewからの参照保持では防がず、残っているViewは従来の終了・破棄通知で無効になります。
終了済みのBindingを新しいViewへ渡すと`RuntimeError`になります。

`binding.set_value(False)`はUIと同じCommandを実行し、正本の実値が変わったか返します。
`binding.value`は最後に同期した確定値です。`data.visible`へ直接代入した場合は
`binding.refresh()`で読み直します。正本をその場で確認する場合は`binding.store.read()`を使います。
`binding.store.instance`には渡したdataの具体型が残り、IDEで属性を補完できます。
独自のPython Storeを使う場合は`BoolBinding(store, parent=owner)`で接続できます。

値の変更は`binding.changed.connect(callback)`で購読できます。callbackには確定後のbool値を
渡し、Qt操作・`set_value()`・`refresh()`のどの経路でも公開値が変わったときだけ通知します。
`MayaBoolBinding`・`MayaBoolPlugBinding`でも同じAPIを使用でき、Mayaから取り込んだ値変更も対象です。

```python
def on_changed(value: bool) -> None:
    print(f"Visible: {value}")


binding.changed.connect(on_changed)
# 購読を解除する場合。
binding.changed.disconnect(on_changed)
```

接続時に現在値を再通知する機能はありません。初期表示には`binding.value`を使います。
同値の設定・refreshや、要求が拒否されて実値が変わらなかった場合も通知しません。
Python属性への直接代入は`refresh()`まで通知されません。Maya同期の成功・失敗は
後述の`maya_view`で確認します。`changed`は既存の`view_model.value.changed`を返すpropertyで、
終了後の取得は`value`と同様に`RuntimeError`になります。

bindingは専用ViewModelをQtの子として所有します。単一Widgetでは`parent=self`を指定し、
複数Windowで共有する場合はWindowから独立したbindingをManagerなどで保持して、各Windowへ
同じBindingまたは`binding.view_model`を渡します。`dispose()`は直ちに入力と同期を停止し、bindingと
ViewModelのQObjectを遅延破棄します。親の破棄でも終了し、`is_disposed`で確認できます。
終了したbindingは再利用しません。Pythonデータや外部から渡されたStore自体は破棄・再parentしません。

Mayaにも同期する場合は`bd_util.maya.ui.MayaBoolBinding`を使います。

```python
from bd_util.maya.ui import MayaBoolBinding, resolve_bool_plug

self.binding = MayaBoolBinding.from_attribute(
    data, "visible",
    maya_plug=resolve_bool_plug("myTransform", "visibility"),
    parent=self,
)
# 型付きNodeOperatorがあればmaya_plug=node.visibilityと直接渡せます。
```

`MayaBoolBinding`もPython側を正本とし、作成時にはその値をMayaへ反映します。
`maya_plug=None`ならPythonのみで動作します。Maya plug自体を正本にする場合は、
次の`MayaBoolPlugBinding`を使用します。
`resolve_bool_plug(node_name, attribute_name)`は既存nodeのscalar boolを取得する入口です。
標準・追加attributeの長名・短名・compoundの相対属性pathを扱い、配列とその配下、
compound全体は拒否します。子attributeは祖先のlock・入力接続も尊重します。
nodeやattributeの作成は行いません。

Maya同期の状態は`binding.maya_view.is_synchronized`、直近の失敗は`last_sync_error`／
`sync_failed`、明示再試行は`sync_from_view_model()`から扱います（Maya指定がある場合）。
lockなどによるMaya側の同期失敗でPython側の編集は停止しません。`dispose()`ではMaya callbackを
即座に解除し、保留中のMaya入力も取り消します。初期同期の失敗時もcallbackを残しません。
Mayaのundo / redoはadapterのMaya書き込みに対して働き、Pythonだけの変更を登録する機能ではありません。

Maya plugを正本にする場合は、StoreとViewModelをまとめて作る`MayaBoolPlugBinding`を使います。

```python
from bd_util.maya.ui import MayaBoolPlugBinding, resolve_bool_plug
from bd_util.ui import BoolCheckBox

self.binding = MayaBoolPlugBinding(
    resolve_bool_plug("myTransform", "visibility"), parent=self
)
self.check_box = BoolCheckBox(self.binding, "Visible", self)
# 型付きNodeOperatorがあればMayaBoolPlugBinding(node.visibility, parent=self)。
```

作成時にはMayaの現在値を読み取り、初期値を書き戻しません。`value`・`changed`・
`set_value()`・`refresh()`・`dispose()`は通常のBindingと同じです。
`binding.store`は具体的な`MayaBoolPlugStore`で、`store.plug_operator`から対象plugを取得できます。
Qt操作とPython入力はMayaのundo対象になり、Maya側の変更・undo / redoもViewへ反映されます。
lockや入力接続があると入力用Viewは無効になり、読み取り専用Viewは現在値を表示します。

このBindingはStoreと専用ViewModelを所有します。単一Widgetでは`parent=self`を指定し、
複数Windowで共有する場合はWindowから独立したownerを使います。親なしで使う場合は
Managerなどが保持して`dispose()`を呼びます。Maya callbackもownerを参照するため、
Python参照の消滅や最後のViewを閉じる操作を、callbackの終了条件として使いません。
`dispose()`はcallbackを即座に解除し、QObjectの削除を予約します。Maya nodeや属性値は残します。
node削除などでStoreが終了した場合は入力を停止します。対象を再作成した場合はBindingも新しく作ります。

| 正本 | 組み立てAPI | 作成時の動作 |
| --- | --- | --- |
| Python属性 | `BoolBinding.from_attribute(data, "visible")` | Python属性を読み取る |
| Python属性＋Mayaへの同期 | `MayaBoolBinding.from_attribute(data, "visible", maya_plug=plug)` | Python属性をMayaへ反映する |
| Maya plug | `MayaBoolPlugBinding(plug)` | Mayaの現在値を読み取る |

最小sample → 複数属性とUI連動 → Maya同期付きの例 → 全View一覧 → 複数Window共有の順に確認できます。

```python
from bd_util._sample.maya.ui.bool_sample import minimal

window = minimal.show()
window.widget.binding.changed.connect(print)
window.widget.binding.set_value(False)
minimal.dispose()
```

複数属性の例は`from bd_util._sample.maya.ui.bool_sample import multi_attribute`、
`multi_attribute.show()`で開きます。詳しい使い方は後述の「複数のbool属性とUI連動のsample」を参照してください。

以下では、これらの組み立てAPIが利用している各部品と低レベルAPIを説明します。

このドキュメントでは、この構成を「StoreベースのMVVM」と呼びます。
Model・ViewModel・Viewを基本とし、値へのアクセスをStore、現在値と変更通知をValue、
変更要求をCommandに分けています。Bindingはこれらの組み立て・操作・終了をまとめます。

各名称の役割、入力と表示の流れ、Bindingを使うコードとの対応は
[このパッケージでのMVVMの役割](mvvm_roles.md)にまとめています。

設計判断の理由、破棄時の注意点、今後の拡張時に確認する項目は
[bool bindingの設計・保守メモ](bool_binding_design.md)にまとめています。

複数のMaya属性へ同じ値を明示入力する場合は、
[MayaBoolPlugsBinding / MayaFloatPlugsBinding / MayaEnumPlugsBinding](plugs_binding.md) を使います。
異なる行の属性群を一操作で変更する場合は、同じ資料の`apply_plugs_values()`を使います。
距離・角度・数値・bool・enumの型付き入力をまとめ、全件事前検証とUndo・失敗復旧を共有します。
先頭を代表として表示し、選択や表示更新では値を変更せず、入力時だけ一括反映します。
混在状態・個別の編集可否・一回のUndo・失敗時の復旧を提供します。
既存ノードの選択・属性列挙は [inspection](../maya/node_operator/inspection.md) を参照してください。
OSクリップボードを介して同じ属性pathへ値を搬送する場合は、
[Maya scalar値のクリップボード搬送](scalar_value_transfer.md)を参照してください。
用語と役割の理解には上記ページ、公開APIと実行例にはこのREADME、
実装を読み進める際の補足には設計・保守メモを使ってください。

- Model: dataclassやMaya nodeなど、tool固有のデータと規則を持つ本体
- Store: Model内の1つのbool値を、共通の読み書き契約としてViewModelへ公開するModel層の境界
- Value: 読み取り専用の現在値と変更通知を公開する
- Command: 値の変更要求を受け付け、実行可否を公開する
- ViewModel: Storeの実値を確定し、ValueとCommandをViewへ公開する
- View: bool値を表示・入力するQt Widgetや`MayaBoolPlugView`
- Binding: Storeと専用ViewModelの組み立て、利用者向けの操作、寿命管理をまとめる

```text
Model
  ↕
BoolValueStore
  ↕
BoolViewModel
  ├─ BoolCheckBox
  ├─ BoolComboBox
  ├─ BoolPushButton
  ├─ BoolRadioButtonGroup
  ├─ BoolStatusLabel
  └─ MayaBoolPlugView
```

Storeは広い意味ではModel側に属しますが、tool全体のModelそのものではありません。
たとえばdataclassを正本にする場合、dataclassがModel、`PythonBoolAttributeStore`が
その中の指定された1属性を公開する境界です。Maya plugを正本にする場合は
`MayaBoolPlugStore`を使い、Python Storeを正本にしてMaya plugを同期先とする場合は
`MayaBoolPlugView`を使います。

複数のViewは互いを直接参照しません。同じViewModelを参照することで、Viewが増えても
正本と同期経路を1つに保ちます。

ViewModelの`parent`には、Viewの生成順ではなくbinding全体の寿命を管理するownerを
指定します。1つのFeature Widgetだけで利用する場合は、そのWidgetを生成時からparentに
指定できます。ViewModelの破棄通知は次のevent loopでViewへ反映されるため、QObjectの
子登録順を利用側で調整する必要はありません。

複数Windowで共有する場合は、いずれかのWindowではなく、両方より長く存続するtoolの
ControllerなどをViewModelのownerにします。各WindowのViewは同じViewModelを参照するだけ
なので、一方のWindowを閉じても残ったViewとの同期を継続できます。

```text
Tool Controller
├─ BoolViewModel
├─ Window A ─ Bool View ─┐
└─ Window B ─ Bool View ─┴─→ 共通のBoolViewModel
```

低レベルAPIでは、共通ownerとViewModelをtoolのControllerなどが保持し、各Windowには
Viewだけを配置します。

```python
from bd_util.ui import (
    BoolCheckBox,
    BoolComboBox,
    BoolViewModel,
    PythonBoolAttributeStore,
    qt,
)

binding_owner = qt.QObject()  # 実際のtoolではControllerが保持する。
view_model = BoolViewModel(parent=binding_owner)
view_model.attach_store(PythonBoolAttributeStore(data, "visible"))

first_view = BoolCheckBox(view_model, parent=window_a)
second_view = BoolComboBox(view_model, parent=window_b)
```

Maya plugも共有する場合、`MayaBoolPlugView`はWindowごとに作らず、同じ共通ownerの下へ
1つだけ作成します。すべてのWindowを閉じても同期を維持するか、tool終了時に破棄するかは、
View数ではなくControllerのlifecycleで決めます。

`BoolViewModel`は、読み取り専用の`BoolValue`と、UI／Pythonから共有する
`SetBoolCommand`を管理します。各ViewはViewModelだけを参照し、入力可能なViewはユーザー入力を
Commandへ渡し、すべてのViewが`BoolValue.changed`から表示を更新します。

`BoolValueStore`は、ViewModelがbool値の正本を読み書きするための共通境界です。Storeを
接続しない場合はViewModel内の`BoolValue`が値を保持し、Storeを接続した場合は
Storeの確定値を`BoolValue`からViewへ公開します。

実装は役割ごとに分け、交換可能なViewだけを`view`以下へまとめています。

```text
bd_util/ui/binding/bool/
├─ binding.py
├─ value.py
├─ store.py
├─ command.py
├─ view_model.py
└─ view/
   ├─ _connection.py
   ├─ check_box.py
   ├─ combo_box.py
   ├─ push_button.py
   ├─ radio_button_group.py
   └─ status_label.py
```

利用側は内部配置へ依存せず、従来どおり`bd_util.ui`からimportできます。

```python
from bd_util.ui import (
    BoolCheckBox,
    BoolComboBox,
    BoolPushButton,
    BoolRadioButtonGroup,
    BoolStatusLabel,
    BoolViewModel,
)

view_model = BoolViewModel(False)
checkbox = BoolCheckBox(view_model, "Enabled")
combo_box = BoolComboBox(view_model, false_text="Off", true_text="On")
push_button = BoolPushButton(view_model, false_text="Off", true_text="On")
radio_group = BoolRadioButtonGroup(view_model, false_text="Off", true_text="On")
status_label = BoolStatusLabel(
    view_model,
    false_text="Status: Off",
    true_text="Status: On",
)

# Pythonからの入力も入力可能なViewと同じCommandを使用する。
view_model.set_value_command.execute(True)
```

`BoolValue.changed`は値が実際に変わった場合だけ通知します。ViewModelからQt Viewへ値を
適用するときはsignalをblockするため、表示更新からCommandが再実行されません。
`BoolComboBox`の表示文字列とbool値は分離され、各項目のitem dataに`False`／`True`を
保持します。そのため、表示を翻訳した場合や同じ文字列にした場合も値の意味は変わりません。

各Qt Viewの役割は次のとおりです。

| View | 入力 | 表現 |
| --- | --- | --- |
| `BoolCheckBox` | あり | checked状態 |
| `BoolComboBox` | あり | boolのitem dataを持つFalse／True項目 |
| `BoolPushButton` | あり | checkableな押下状態とFalse／True文字列 |
| `BoolRadioButtonGroup` | あり | `false_button`と`true_button`の排他選択 |
| `BoolStatusLabel` | なし | False／True文字列だけを表示 |

入力可能なViewは`SetBoolCommand.can_execute`に有効状態を合わせます。
`BoolStatusLabel`は読み取り専用なので、Storeが書き込み不可でも現在値を表示し続けます。

### Python objectのbool attributeを正本にする

`PythonBoolAttributeStore`は、dataclassを含む任意のPython objectとattribute名を受け取り、
そのbool attributeをViewModelの正本として接続します。リグ固有の型には依存しません。

```python
from dataclasses import dataclass

from bd_util.ui import BoolCheckBox, BoolViewModel, PythonBoolAttributeStore


@dataclass
class ToolData:
    visible_by_default: bool = True


data = ToolData()
store = PythonBoolAttributeStore(data, "visible_by_default")

view_model = BoolViewModel()
view_model.attach_store(store)
checkbox = BoolCheckBox(view_model, "Visible by default")

# UIと同じCommandからdataclass fieldを書き換える。
view_model.set_value_command.execute(False)
assert data.visible_by_default is False
```

構築時にattributeの存在と現在値のbool型を検証します。mutable dataclass、slots付き
dataclass、通常attribute、propertyを扱い、frozen dataclassとsetterを持たないpropertyは
読み取り専用です。任意objectの書き込み可否は完全には事前判定できないため、独自の
`__setattr__()`や状態依存setterが拒否した例外は書き込み時にそのまま通知します。
`__getattr__()`だけで動的に生成されるattributeは対象外です。

plain dataclassは変更通知を持ちません。外部から直接代入した場合は、接続したStoreを指定して
明示的に再読み込みします。常時同期したい変更はCommand経由に統一してください。

```python
data.visible_by_default = True
view_model.refresh_from_store(store)
```

1つの`BoolViewModel`へ接続できるStoreは1つです。Storeの動的な差し替えは
行いません。

### Maya bool plugを正本にする

`MayaBoolPlugStore`はMaya bool plug自体を正本とします。構築しただけではViewModelへ
接続せず、`attach_store()`で明示的に接続します。

```python
from bd_util.maya.ui import MayaBoolPlugStore
from bd_util.ui import BoolViewModel

maya_view_model = BoolViewModel()
maya_store = MayaBoolPlugStore(maya_view_model, node.visibility, owner)
maya_view_model.attach_store(maya_store)
```

UI／Pythonからの要求は`cmds.setAttr()`でMayaへ書き込まれるため、Maya標準のundo / redoへ
入ります。Maya外部からの直接変更、undo / redo、入力接続やアニメーションによる評価変更は、
Maya callbackから実値を読み直してViewModelへ反映します。callbackは既存の
`MayaCallbackRegistry`でownerと同じ寿命に管理されます。

同期対象がlock済み、入力接続済み、または削除済みの場合、Commandと入力可能なQt Viewは
無効になります。読み取り専用Viewは最後に確定した値を表示します。

### Python Storeの値をMaya bool plugへ同期する

`MayaBoolPlugView`は、ViewModelに接続済みのPython Storeを正本とし、Maya bool plugを
入力・表示装置として同期します。生成前にStoreをViewModelへ接続してください。

```python
from bd_util.maya.ui import MayaBoolPlugView

view_model.attach_store(store)
maya_view = MayaBoolPlugView(view_model, node.visibility, owner)
```

Storeの確定値はMaya plugへ反映されます。Attribute EditorやMaya Pythonからの外部入力は、
Maya callback完了後の次のQt event loopでCommandを経由してStoreへ反映されます。

Maya plugがlock済みまたは入力接続済みで、Storeとplugの値が一致しない場合は、
Storeの確定値を変更せず非同期状態にします。`is_synchronized`で同期状態、
`last_sync_error`または`sync_failed` signalで直近の同期失敗を確認できます。
再び書き込み可能になった時は最新のStore値を自動的に再適用します。明示的に再試行する
場合は`sync_from_view_model()`を使用できます。

1つの`BoolViewModel`へ接続できる`MayaBoolPlugView`は1つです。Viewを`dispose()`すると
接続枠が解放され、同じViewModelへ新しいMaya Viewを接続できます。

### Maya plugを正本にするsample

`maya_plug`は、シーン上の既存bool属性をCheckBoxとStatusLabelで表示・編集します。
MayaのScript Editorから次を実行してください。`pCube1`は対象node名へ置き換えます。

```python
from bd_util._sample.maya.ui.bool_sample import maya_plug

window = maya_plug.show("pCube1", "visibility")
window.widget.binding.changed.connect(print)
window.widget.binding.set_value(False)
```

中心の実装は[maya_plug.py](../../python/bd_util/_sample/maya/ui/bool_sample/maya_plug.py)です。
`show()`は対象を解決してから前のサンプルWindowを置き換えます。閉じた後の再表示では、
その時点のMayaの値を読み取ります。対象が見つからない場合は、表示中のWindowを維持して例外を返します。
`maya_plug.dispose()`でWindowとBindingを終了できます。サンプルはnodeを作成・削除しません。

Attribute Editorからの変更、lockの切り替え、undo / redo、Windowの閉じ直しで、
値と編集可否が追従することを確認できます。自作Windowには`MayaPlugBoolWidget(plug, parent=...)`を組み込めます。

### 複数のbool属性とUI連動のsample

`multi_attribute`は、1つのdataclassにある3属性を、それぞれの`BoolBinding`で編集する例です。
MayaのScript Editorから表示でき、Qtのプレビューで表示設定の効果を確認できます。

```python
from bd_util._sample.maya.ui.bool_sample import multi_attribute

window = multi_attribute.show()
widget = window.widget
```

| 操作 | データ属性 | 変更時の動作 |
| --- | --- | --- |
| Visible | `visible` | プレビュー全体を表示・非表示にする |
| Show labels | `show_labels` | プレビュー内のラベルを表示・非表示にする |
| Allow editing | `allow_editing` | Display options欄の編集を許可・禁止する |

`Visible`をオフにしても`show_labels`の値は保持されます。`Allow editing`をオフにしても
表示設定の値は保持され、Pythonからの変更は引き続き表示へ反映されます。
編集禁止はこの画面の操作可否であり、Storeへの書き込み禁止を設定するものではありません。

```python
widget.editing_binding.set_value(False)
widget.labels_binding.set_value(False)  # 編集禁止中でもPython入力は反映する。
widget.editing_binding.set_value(True)

# データへ直接代入した場合は、3つのBindingを明示的に読み直す。
widget.data.visible = False
widget.data.show_labels = True
widget.refresh_from_data()

multi_attribute.dispose()
```

中心の実装は[multi_attribute/widget.py](../../python/bd_util/_sample/maya/ui/bool_sample/multi_attribute/widget.py)です。
各Bool ViewへBindingを直接渡し、`changed`をプレビューや設定欄へ接続しています。

```python
self.editing_binding.changed.connect(self.options_group.setEnabled)
self.options_group.setEnabled(self.editing_binding.value)
```

`changed`は接続時に現在値を通知しないため、初期表示を別途適用します。
編集可否は親の設定欄へ適用し、Bool View自身が持つCommandの実行可否と両立させます。
表示と編集可否の連動規則はこのFeature Widgetへ置き、bool共通基盤へ追加していません。

自作Windowへ組み込む場合は、`DisplayOptionsWidget(data, parent=...)`へ
`DisplayOptionsData`を渡します。3つのBindingはWidgetをownerとし、Widgetと一緒に終了します。
サンプルのWindowを閉じた後に`show()`すると、新しいデータと初期設定で再表示します。

### bool Views sample

bool系sampleは`bd_util/_sample/maya/ui/bool_sample/`以下へまとめています。
最小版と共通data・任意引数の検証を直下へ置き、複数属性版・全View一覧・共有Window版をそれぞれのpackageで
管理します。plugの解決は基盤の`resolve_bool_plug()`へ委譲します。

```text
bd_util/_sample/maya/ui/bool_sample/
├─ __init__.py
├─ bool_plug.py              # sampleの任意Maya指定の検証
├─ data.py                   # 共通のVisibilityData
├─ minimal.py                # Python属性＋CheckBoxの最小版
├─ maya_plug.py              # 既存Maya bool plugを正本にする版
├─ multi_attribute/          # 複数bool属性とUI連動
│  ├─ __init__.py
│  ├─ data.py
│  ├─ widget.py
│  └─ window.py
├─ bool_views/               # 単一Window版
│  ├─ __init__.py
│  ├─ widget.py
│  └─ window.py
└─ shared_bool_views/        # 共有Window版
   ├─ __init__.py
   ├─ manager.py
   ├─ widget.py
   └─ window.py
```

MayaのScript Editorで次を実行すると、任意のPython object内のbool attributeを正本とし、
作成したcubeの`visibility`を任意のMaya Viewとして同期する全bool Viewを表示できます。

```python
from maya import cmds
from bd_util._sample.maya.ui.bool_sample import bool_views

data = bool_views.VisibilityData()
node = cmds.polyCube(name="bdVisibilityBindingSample")[0]
window = bool_views.show(
    data,
    "visible_by_default",
    maya_node_name=node,
    maya_attribute_name="visibility",
)
```

`data`にはdataclassに限らず、書き込み可能なbool attributeを持つPython objectを渡せます。
第2引数には、そのobject内で正本として扱うattribute名を指定します。
`maya_node_name`と`maya_attribute_name`は組で指定する任意引数です。両方を省略すると、
Maya nodeとは同期せず、PythonデータとQt Viewだけで動作します。

```python
window = bool_views.show(data, "visible_by_default")
```

内部では`MayaBoolBinding.from_attribute()`でPython属性と任意のMaya Viewを接続します。
Maya側にはtransformの`visibility`に限らず、配列配下ではないscalar bool attributeを指定できます。

`BoolViewsWidget`には`BoolCheckBox`、`BoolComboBox`、`BoolPushButton`、
`BoolRadioButtonGroup`、`BoolStatusLabel`を配置します。Maya Viewを指定した場合、入力可能な
4つのQt View、Attribute Editor、次のPython入力、Mayaのundo / redoのいずれから変更しても、
Python object、全Qt View、Maya plugが同じ値へ同期します。Mayaからの外部入力は、スクリプトの
実行がQtに制御を返した次のevent loopでPython Storeへ反映されます。

Windowの`Print Data Value`ボタンを押すと、その時点の内部データをMaya Script Editorへ
`VisibilityData.visible_by_default = True`の形式で出力します。

```python
bool_views.set_value(False)
cmds.setAttr(f"{node}.visibility", True)
cmds.undo()
cmds.redo()
```

Python objectを別処理から直接変更した場合は、明示的に正本から再読込できます。

```python
data.visible_by_default = False
bool_views.refresh_from_data()
```

`BoolViewsWindow`はWidgetと生成時のMaya指定を保持し、`BoolViewsWidget`はbindingとQt Viewを
所有します。bindingがViewModelと任意のMaya Viewを所有するため、Widgetの破棄時には
その一式も終了します。`BoolViewsWindowManager`はWindowの再利用判定、生成引数、lifecycleを管理し、module-levelの
`show()`、`set_value()`、`refresh_from_data()`、`dispose()`は既定Managerへ処理を委譲します。

この`BoolViewsWidget`は1つのWindow内でbinding一式を確認する自己完結sampleです。複数Windowで
共有する場合はtoolのControllerがWindowから独立した`MayaBoolBinding`を1つ保持します。
後述の`shared_bool_views`が、その実行可能なsampleです。
複数の値型でも同じ共有構成が必要になった段階で、これらを束ねる`BindingSession`の共通化を
検討します。

ManagerはWindow生成中だけ引数を保持し、生成後には破棄します。そのため、module-levelの
可変な引数や関数内の`global`宣言を必要とせず、最後に渡したdataへの不要な参照も残しません。

既存Windowやlayoutへ取り付ける例です。Window側はこのWidgetを生成して配置するだけで、
同じbinding一式を利用できます。

```python
widget = bool_views.BoolViewsWidget(
    data,
    "visible_by_default",
    maya_node_name=node,
    maya_attribute_name="visibility",
    parent=parent,
)
layout.addWidget(widget)
```

複数の独立したWindow管理が必要な場合は、Managerを個別に生成できます。

```python
manager = bool_views.BoolViewsWindowManager()
window = manager.show(data, "visible_by_default")
```

sampleを完全に破棄する場合です。

```python
bool_views.dispose()
```

### 1つのViewModelを複数Windowで共有するsample

`shared_bool_views`は、1つの`BoolViewModel`をWindow A / Bで共有するsampleです。
両方に全5種類のBool Viewと`Print Data Value`ボタンを配置し、片方を閉じた後の同期と
再表示まで確認できます。MayaのScript EditorのPythonタブで次を実行してください。

```python
from bd_util._sample.maya.ui.bool_sample import shared_bool_views

data = shared_bool_views.VisibilityData()
manager = shared_bool_views.SharedBoolViewsManager(
    data,
    "visible_by_default",
)
window_a, window_b = manager.show()
```

引数は既存sampleと同じく、任意のPython objectと正本にするbool attribute名です。
`VisibilityData`は`bool_sample/data.py`に置いた共通dataclassです。Managerを操作できるよう、
`manager`変数を保持してください。

責務は次のように分けています。

| class | 責務 |
| --- | --- |
| `SharedBoolViewsManager` | 1つの`MayaBoolBinding`と2つのWindow Controllerを保持する |
| `SharedBoolViewsWidget` | 外部ViewModelを受け取り、5種類のViewを接続する。正本の出力はsignalでManagerへ要求する |
| `SharedBoolViewsWindow` | Widgetと、そのWindowだけを閉じるボタンを配置する |

共通ownerとなるbindingはWindowの子にせず、ViewModelとMaya Viewの寿命を管理します。
Window自体のQt parentは、既存の`MayaWindowController`を通してMaya main windowになります。
各Widgetは渡されたViewModelのparentを変更しません。

node名からbool plugを解決する処理は、公開APIの`bd_util.maya.ui.resolve_bool_plug()`へ
委譲します。sampleの`bool_plug.py`は任意引数を組として検証する補助だけを担います。

Window A / BのいずれかのViewを操作すると、相手WindowとPython正本へ反映されます。
次の式でも、同じViewModel instanceであることを確認できます。

```python
print(
    window_a.bool_views_widget.view_model
    is window_b.bool_views_widget.view_model
    is manager.view_model
)  # True

manager.set_value(False)  # 両Windowと共通のCommandから入力する。
manager.print_data_value()  # 各WindowのPrint Data Valueボタンと同じ処理。
```

×ボタンまたは`Close Window A / B`で片方を閉じても、もう一方の操作は継続できます。
閉じたWindowは、その後のScript Editor操作で再表示できます。

```python
window_a = manager.show_a()  # Aだけ再表示する。
window_b = manager.show_b()  # Bだけ再表示する。
window_a, window_b = manager.show()  # 両方を表示する。
```

生存中のWindowは再利用し、破棄済みのWindowだけを再生成します。再生成したViewは同じ
ViewModelの現在値を初期表示します。両方のWindowを閉じた場合も、共有bindingは継続します。

Python objectのattributeをCommandを使わず直接変更した場合は、明示的に再読込します。

```python
data.visible_by_default = True
manager.refresh_from_data()
```

Maya nodeも同期する場合は、現在のManagerを終了してから任意のnode名・attribute名を
指定したManagerを作成します。次の例は確認用cubeを追加します。

```python
from maya import cmds

manager.dispose()
node = cmds.polyCube(name="bdSharedBoolViewsSample")[0]
manager = shared_bool_views.SharedBoolViewsManager(
    data,
    "visible_by_default",
    maya_node_name=node,
    maya_attribute_name="visibility",
)
window_a, window_b = manager.show()
```

生成時にはPython正本の現在値がMaya plugへ反映されます。`MayaBoolPlugView`はWindowごとに
作らず、共通ownerの下に1つだけ作成します。Attribute Editor、Maya Python、undo / redo
からの変更は、Qtへ制御が戻った後のevent loopで両Windowと正本へ反映されます。
両Windowを閉じた状態でも、Maya nodeとPython正本の同期は継続します。

```python
cmds.setAttr(f"{node}.visibility", False)
```

確認終了時は、Windowを閉じる操作とは別に、次を実行してください。

```python
manager.dispose()
```

`dispose()`はMaya callbackを即座に解除し、両Windowと共有QObjectの削除をQtへ予約します。
保留中のMaya入力も以後は反映しません。渡したPythonデータの値やMaya nodeは削除・復元しません。
終了したManagerは再利用せず、新しいManagerを生成してください。構成を変更する場合も、
古いManagerを`dispose()`してから作成します。

## 整数値のMVVMとQSpinBox

`IntBinding`、`IntSpinBox`、`IntLabel`は符号付き32-bit整数を型変換せずに共有します。
Python属性とMayaのbyte・short・long属性を正本にする導入例、入力範囲、
動作確認用サンプルは[整数binding](int_binding.md)を参照してください。
bdChannelBoxへの組込みは利用者確認とpushが完了しています。
時間カーブ・SDK・short／longのLayer編集と、整数欄のEnter・初回クリック操作にも対応します。
Python整数を正本としてQtとMaya属性へ同期する場合は`MayaIntBinding`と
`MayaIntPlugView`を使用します。初期値、範囲制約、同期保留、Undo／Redoとサンプルは
[Python正本とMaya Viewの整数同期](python_int_maya_binding.md)を参照してください。
`IntStepSpinBox`と`IntValueStepSpinBox`は加算・10倍方式の整数Stepを編集し、
`IntStepProfile`を`UiStateManager`へ接続して保存できます。
操作規則とサンプルは[整数Stepの入力と保存](int_step.md)を参照してください。
`IntSlider`は整数演算で値を位置へ対応付け、Mayaの連続編集を一回Undoにまとめます。
公開API・範囲・中断・サンプルは[整数Sliderと連続編集](int_slider.md)を参照してください。
`IntSliderSpinBox`・`IntRangeSliderSpinBox`は数値欄と範囲・Step編集を組み合わせます。
操作設定の保存とサンプルは[整数Slider複合Viewと設定保存](int_range_slider_spin_box.md)を参照してください。
整数SliderのbdChannelBox組込みとbyte範囲判定の修正まで、利用者確認・pushが完了しました
（2026-10-16）。今回の合意範囲に未完了の実装予定はありません。
完了範囲・対象外・維持する仕様と回帰テストは
[整数bindingの開発引き継ぎ](int_binding.md#開発完了と拡張時の確認)を参照してください。

## 浮動小数点値のMVVMとQDoubleSpinBox

`MayaFloatPlugBinding`は既存Maya属性を正本として読み取り、`FloatSpinBox`で編集します。
単位なしのfloat/double、距離、角度に対応し、表示・入力は現在のMaya表示単位へ追従します。
Pythonからの`binding.value`／`set_value()`は既存PlugOperatorと同じcm／degree固定です。

```python
from bd_util._sample.maya.ui.float_sample import maya_plug

# 既存transformの名前を指定する。nodeや属性は作成しない。
window = maya_plug.show("pCube1")
```

サンプルは`translateX`、`rotateX`、`scaleX`にそれぞれ独立したBindingを作ります。
`maya_plug.dispose()`またはWindowのcloseでUIとcallbackを終了します。
API、単位、丸め、対応範囲は[浮動小数点binding](float_binding.md)を参照してください。
サンプルの小数桁数はWindow生成時にChannel BoxのChange Precision設定から取得します。
桁数設定の変更は次回表示時に反映し、距離・角度の単位変更は表示中も追従します。

### 数値と単位の表示・コピー

`FloatLabel(binding, decimals=6)`は、SpinBoxと同じBindingを共有できる読み取り専用の数値ラベルです。
現在の表示単位と指定桁数で表示し、文字列の選択・コピーに対応します。表示の丸めは正本へ戻さず、
lock・接続・Pythonの読み取り専用属性でも表示を継続します。Binding終了時には最終表示を残して無効化します。
単一値サンプルの`maya_plug`・`minimal`・`maya_view`へ、SpinBoxと対になる共有ラベルを追加しています。
API、精度、寿命、確認手順は[FloatLabel](float_label.md)を参照してください。

### スライダーによる連続編集

`FloatSlider(binding, minimum=-100, maximum=100)`は、公開単位の有限範囲を操作するViewです。
ドラッグ中も正本・SpinBox・Labelへ即時反映し、Mayaへの一連の書き込みをUndo 1回にまとめます。
範囲外の正本値や表示精度は維持し、つまみの表示位置だけを範囲内へ制限します。
既存の`maya_plug`・`minimal`・`maya_view`サンプルで共有表示を確認できます。
操作範囲、入力単位、Undoと中断の仕様は[FloatSlider](float_slider.md)を参照してください。

### SliderとSpinBoxの複合View

`FloatSliderSpinBox(binding, minimum=-100, maximum=100, decimals=3)`で、横並びの編集Viewを
1つのWidgetとして配置できます。内部の`editor.slider`と`editor.spin_box`にも型補完つきでアクセスできます。
各Viewが同じ正本を共有し、スライダーの操作範囲外の数値もSpinBoxから入力できます。
値欄の`single_step`を省略または`None`にすると、生成時の単位種別が角度なら1、
通常数値・距離なら0.1を表示単位の刻み幅に使います。明示指定した値を優先します。
API、範囲と入力単位、寿命の詳細は[FloatSliderSpinBox](float_slider_spin_box.md)を参照してください。

### 値とstepの複合View

`FloatValueStepSpinBox(binding, single_step=1, step_mode="multiplicative")`で、
値入力とstep入力を横に配置できます。step変更はViewの刻み幅だけに作用し、正本を変更しません。
値欄とstep欄は、非フォーカス時のホイール入力を受け付けるか個別に指定できます。
値欄の`FloatSpinBox`は`wheel_requires_focus=True`または`set_wheel_requires_focus(True)`で
`StrongFocus`を使い、ホイール入力による自動フォーカス取得を防ぎます。クリック・Tabなどで
フォーカスを得た後はホイール編集できます。`False`では従来の`WheelFocus`を維持します。
`FloatSliderSpinBox`内の値欄も`editor.spin_box.set_wheel_requires_focus(True)`で同じ制御ができます。
`select_all_on_mouse_focus=True`では、数値欄をマウスで初回フォーカスしたクリックだけ
入力文字全体を選択できます。`FloatValueStepSpinBox`は値欄とstep欄を個別指定でき、
`FloatSliderSpinBox`は値欄へ指定できます。既定値は無効です。
属性別の初期値や設定保持は利用側で決定します。
APIと単位・寿命の契約は[FloatValueStepSpinBox](float_value_step_spin_box.md)を参照してください。

### 最小値・最大値を編集する複合View

`FloatRangeSliderSpinBox(binding, minimum=-100, maximum=100, decimals=3)`は、Sliderの両端に
最小値／最大値欄を備えた複合Viewです。現在の表示単位で操作範囲を変更でき、値やMayaのUndoには影響しません。
範囲はViewごとに保持し、hard limitによる実際の操作範囲や不正入力の理由も表示します。
`slider_width`・`minimum_width`・`maximum_width`・`value_width`は指定時に固定幅、未指定なら伸縮します。
`minimum_enabled`・`maximum_enabled`・`value_enabled`で各数値欄の操作可否を指定できます。
`minimum_show_buttons`・`maximum_show_buttons`・`value_show_buttons`は各欄の増減ボタンを設定します。
Min／Maxの桁数は`minimum_decimals`・`maximum_decimals`（既定0桁）、現在値は`decimals`で独立して指定します。
現在値欄を無効にしても、Sliderからの操作と正本からの表示更新は継続します。
`minimum_show_unit`・`maximum_show_unit`・`value_show_unit`は各欄の単位文字の表示を個別に指定します（全て既定`False`）。
単位文字を省略しても、Mayaの表示単位への追従と表示・入力の数値換算は継続します。
現在値の右側のstep欄で、そのViewの現在値の刻み幅を変更できます。
`step_mode="additive"`は`step_increment`（既定1）ずつ増減し、`"multiplicative"`は10倍／1/10倍にします。
`step_width`・`step_enabled`・`step_show_buttons`・`step_show_unit`でstep欄も個別に設定できます。
step変更はMin／Maxや他Viewの刻み幅、スライダー分割数、正本の値、MayaのUndoを変更しません。
Mayaの単位変更時は刻み幅の数値を維持し、新しい表示単位で解釈します。
`maya_plug`・`maya_view`・`minimal`サンプルは、このViewと共有ラベルを並べる構成です。
API、単位・精度、確認手順は[FloatRangeSliderSpinBox](float_range_slider_spin_box.md)を参照してください。

## Python属性を正本にする浮動小数点binding

`FloatBinding.from_attribute()`はPython objectやdataclassの数値属性を正本とし、
既存の`FloatSpinBox`で編集します。生成される`PythonFloatAttributeStore`は正本の具体型を
維持し、setterによる補正・拒否、有限値の検証、読み取り専用属性に対応します。
表示単位と範囲は`FloatPresentation`で明示でき、直接代入後は`binding.refresh()`で同期します。

```python
from bd_util._sample.maya.ui.float_sample import minimal

window = minimal.show()
```

サンプルは1つのPython属性を3桁と6桁のSpinBoxと数値ラベルで共有し、直接代入とrefreshも試せます。
API、単位、範囲、寿命は[Python属性の浮動小数点binding](python_float_binding.md)を参照してください。

## Python属性とMaya Viewの浮動小数点同期

`MayaFloatBinding.from_attribute()`はPython属性を正本とし、Qt WidgetとMaya属性を同期します。
初期値はPythonからMayaへ適用し、Maya側の編集はCommand経由でPythonへ渡します。
距離はcm、角度はdegreeでPythonに保持し、Qt表示はMayaの現在単位に追従します。
Maya側のlock・接続などによる同期失敗は、Python Storeの編集可否とは別に公開します。

```python
from bd_util._sample.maya.ui.float_sample import maya_view

window = maya_view.show("pCube1")
```

既存transformのtranslateX・rotateX・scaleXへサンプルのPython初期値を適用します。
API、精度、Undo/Redo、同期失敗の扱いは[Python正本とMaya View](python_float_maya_binding.md)を
参照してください。Pythonの3成分tupleとMaya compound全体は`MayaFloat3Binding`で同期できます。

## 3成分の浮動小数点値とXYZ編集

`MayaFloat3PlugBinding`と`Float3SpinBox`は、`translate`・`rotate`・`scale`を
それぞれXYZの行として編集します。各軸は既存のscalar基盤を使い、単位・桁数・精度保持の
規則を引き継ぎます。Yだけをlockした場合でもX・Zは編集できます。

```python
from bd_util._sample.maya.ui.float3_sample import maya_plug

window = maya_plug.show("pCube1")
window.widget.translate_binding.set_value((100.0, 200.0, 300.0))
```

各軸の入力はその軸だけを書き換え、他の成分の実値を保持します。
`set_value()`は全成分を事前検証し、1回のMaya Undoで戻せる一括設定を行います。
API、対応属性、Storeの構成は[3成分binding](float3_binding.md)を参照してください。

Python objectの3成分tupleは`Float3Binding.from_attribute(data, "offset", parent=...)`で
接続できます。各軸は他成分の最新値を保持してsetterへ渡し、setterによる全軸の補正も
再同期します。`FloatPresentation`は全軸共通またはXYZごとに指定できます。

```python
from bd_util._sample.maya.ui.float3_sample import minimal

window = minimal.show()
```

サンプルは3桁と6桁のXYZ Viewを共有し、一括編集、Python属性への直接代入、refreshを試せます。
対応する値の型と失敗時の扱いは[Python属性の3成分binding](python_float3_binding.md)を参照してください。

### XYZの数値表示ラベル

`Float3Label(binding, decimals=6)`はX・Y・Zの`FloatLabel`を横に並べる読み取り専用Viewです。
既存の`Float3SpinBox`とBindingを共有し、各軸の単位追従・表示精度・選択コピーを再利用します。
`x_label`・`y_label`・`z_label`で各値欄へアクセスし、`setDecimals()`で全軸の表示桁数を変更できます。
lock・接続・読み取り専用でも表示とコピーを継続し、正本の終了後は各値欄を無効化します。
3成分サンプルの`maya_plug`・`maya_view`・`minimal`に、既存の編集欄と共有するラベルを追加しています。
API、コピー範囲、同期と寿命は[Float3Label](float3_label.md)を参照してください。

### XYZのスライダーと数値入力

`Float3SliderSpinBox(binding, minimum=-100, maximum=100)`は、各軸の`FloatSliderSpinBox`を
縦3行に並べます。操作範囲は全軸共通の数値またはXYZの3成分Sequenceで指定します。
`x_editor`・`y_editor`・`z_editor`から各軸のスライダーと数値入力へアクセスできます。
各軸のドラッグ中も正本と共有Viewを更新し、Maya連携時はドラッグをUndo 1回にまとめます。
単位・精度保持・部分lock・寿命は既存基盤を使い、View自体はcallbackを追加しません。
設定、単位、Undoは[Float3SliderSpinBox](float3_slider_spin_box.md)を参照してください。
軸編集内の重複する全体再同期を編集完了時へ集約し、ドラッグの即時反映を保ちながら読込を削減しています。
通知のタイミングは[3成分binding](float3_binding.md#各軸の編集と一括変更)、計測結果は上記Viewのドキュメントに記載しています。

### XYZの範囲・step編集付きスライダー

`Float3RangeSliderSpinBox`は各軸の`FloatRangeSliderSpinBox`を縦3行に並べます。
Min・スライダー・Max・現在値・stepを備え、操作範囲とstepはそのView・その軸だけの設定として扱います。
範囲は全軸共通またはXYZ別に指定でき、幅・編集可否・ボタン・単位表示・stepモードは生成時に全軸へ適用します。
`x_editor`・`y_editor`・`z_editor`から各軸の範囲やstepを個別に調整できます。
3成分サンプルをこのViewへ更新し、共有ラベルを各グループの下段に配置しています。
API・単位・Undo・サンプルは[Float3RangeSliderSpinBox](float3_range_slider_spin_box.md)を参照してください。

単一値・3成分のMVVMとView拡張について、予定した機能実装はここまでで完了しています。
Min／Max・stepの保存・復元は[操作設定の保存](float_view_settings.md)を参照してください。
完了範囲、今後のリセットの候補、拡張時に維持する仕様は
[浮動小数点MVVMの到達点と今後の拡張](float_roadmap.md)にまとめています。

### Python正本とMayaの3成分同期

`MayaFloat3Binding.from_attribute()`はPython tupleを正本として、QtのXYZ ViewとMayaの
translate・rotate・scaleを同期します。初期値はPythonからMayaへ適用し、親属性の一括変更は
setter 1回、Mayaへの一括反映も1回のUndoで扱います。単位と表示精度は単一値版と共通です。
一部の軸がlock・入力接続で書けない場合もPython編集を続け、一括同期は部分反映せず保留します。

```python
from bd_util._sample.maya.ui.float3_sample import maya_view

window = maya_view.show("pCube1")
```

API、単位、Undo/Redo、寿命、手動確認手順は[Python正本とMaya Viewの3成分同期](python_float3_maya_binding.md)を
参照してください。

## Maya callbackのlifecycle管理

`MayaCallbackRegistry`は、`MEventMessage`、`MSceneMessage`、`MNodeMessage`などが返す
Maya callback IDを1つのQt ownerへ関連付けます。callback種別ごとの登録方法はMaya APIへ
委ね、解除とlifecycleだけを共通化します。

```python
from maya.api import OpenMaya as om

from bd_util.maya.ui import MayaCallbackRegistry
from bd_util.ui import qt


class MyWindow(qt.QDialog):
    def __init__(self, parent: qt.QWidget | None = None) -> None:
        super().__init__(parent)

        # Window instanceが所有するMaya callbackをまとめて管理する。
        self.maya_callbacks = MayaCallbackRegistry(self)
        callback_id = om.MEventMessage.addEventCallback(
            "SelectionChanged",
            self._on_selection_changed,
        )
        self.maya_callbacks.register(int(callback_id))

    def _on_selection_changed(self, *_args: object) -> None:
        print("selection changed")
```

登録済みIDは`callback_ids`で確認でき、`remove()`では1件、`dispose()`では全件を解除します。
全件解除は登録と逆順に行い、二重disposeとMaya側で解除済みのIDを許容します。破棄済みregistry
への追加と、同じIDの重複登録はerrorにします。

登録順を保持する一覧とは別にIDの所属を索引化し、大量登録時の重複確認を軽くします。
個別解除と全件破棄ではMaya APIを呼ぶ前に両方から対象を外し、解除中の再入でも
二重解除しません。`tests/maya/ui/test_callback.py`で解除失敗後の再登録も確認します。

Qt ownerの`destroyed`と`MSceneMessage.kMayaExiting`でも自動解除します。さらに
`MayaWindowController.dispose()`と`MayaDockableWindowController.dispose()`は、Qtの遅延破棄や
workspaceControl削除を待たず、owner直下のregistryを即座に解除します。既定の
`retain=False`では`close()`も完全破棄を通るためcallbackを解除します。`retain=True`の
closeだけはWindow instanceとcallbackを維持し、同じinstanceの再表示で再登録されません。

Maya終了前にtool固有処理が必要な場合は`on_maya_exiting`を指定できます。処理が例外を送出しても
registryのcallback解除は必ず実行されます。

```python
self.maya_callbacks = MayaCallbackRegistry(
    self,
    on_maya_exiting=self.save_cached_state,
)
```

`MayaUiStateTracker`のMaya終了callbackもこのregistryで管理します。tool側でtracker用callbackを
個別に解除する必要はありません。

## Window stateの保存

`settings_path`を指定すると、windowの位置、サイズ、最大化状態をMayaのuser
preferencesへ保存します。`QMainWindow`の場合は、dockとtoolbarのstateもgeometryと
分離して保存します。

```python
controller = MayaWindowController(
    MyWindow,
    settings_path="tool_name/widget_a/func_a/my_window",
)
```

先頭segmentはtool名、それ以降はtoolのINIファイル内のgroupとして扱います。

```text
<Maya userPrefDir>/
└─ bakedanuki/
   └─ tools/
      └─ tool_name/
         └─ ui.ini
```

`ui.ini`内では次のgroupとkeyに分かれます。

```text
widget_a/func_a/my_window/geometry
widget_a/func_a/my_window/window_state
widget_a/func_a/my_window/schema_version
```

window stateはclose eventで保存されます。タイトルバーのclose、`controller.close()`、
`controller.dispose()`のいずれも同じ保存処理を通ります。`settings_path`を省略した場合は
永続化を行いません。

保存済みgeometryの復元後は、Windowのタイトル領域が現在接続されているいずれかのscreenで
操作可能か確認します。モニター切断、解像度変更、配置変更によってタイトル領域が画面外へ
移動した場合は、現在のWindowと最も広く重なるscreen、Maya親Windowのscreen、Windowへ割り当て
済みのscreen、primary screenの順に補正先を選びます。元のサイズを可能な限り維持し、screenの
available geometryを超える場合は収まる大きさへ変更して中央へ配置します。

既に操作可能なWindowは変更しません。表示中のWindowを明示的に確認する場合は、汎用Qt APIの
`ensure_window_on_screen()`を使用できます。戻り値はgeometryを補正した場合だけ`True`です。

```python
from bd_util.ui import ensure_window_on_screen

ensure_window_on_screen(window)
```

`settings_path`はplatformにかかわらず`/`で区切ります。絶対path、`.`、`..`、空segment、
Windows予約名や使用できない文字は拒否されます。

## モーダル画面を操作位置へ配置する

`exec_dialog_near(dialog, anchor)`は通常のQtダイアログをモーダル実行します。
操作開始時のグローバル座標`anchor`を中心にし、その画面の`availableGeometry()`へ
タイトルバー・外枠まで収めます。サイズを維持できない場合だけ縮小します。
モニターが見つからなければWindowの画面・primary screenの順に補完します。
実行中にそのダイアログ配下へ表示される`QMessageBox`も同じ起点へ配置します。
保存先選択の標準上書き確認も対象とし、ボタンや確認内容、上書き可否の判断はQtの動作を維持します。
対象外のWindowに属する確認へは適用せず、実行終了・例外時に共有イベント監視を解除します。

子の確認画面を開かない場合は`exec_dialog_near(dialog, anchor, track_child_messages=False)`
でダイアログ自身の配置だけを行えます。`place_dialog_near()`も同じ引数を受け取ります。
既定値は`True`です。`confirm_items_near()`では子の画面を開かないため、この監視を省きます。
これにより、確認待ちの間に無関係なQt内部オブジェクトのイベントがPythonへ届くのを防ぎます。

```python
from bd_util.ui import (
    DialogAnchorTracker,
    exec_dialog_near,
    get_existing_directory_near,
    get_open_file_names_near,
    get_save_file_name_near,
    qt,
    warning_near,
)

anchor_tracker = DialogAnchorTracker(parent)
# 操作の入口で起点を記録し、途中の確認を含めて同じ値を引き継ぐ
anchor = anchor_tracker.position()
dialog = qt.QDialog(parent)
# 入力部品とレイアウトを構築する
result = exec_dialog_near(dialog, anchor)
dialog.deleteLater()

warning_near(parent, "確認", "未保存の変更があります", anchor)
directory = get_existing_directory_near(parent, "出力先", "C:/work", anchor)
paths, selected_filter = get_open_file_names_near(
    parent, "読込元", "C:/work", "JSON (*.json)", anchor
)
path, selected_filter = get_save_file_name_near(
    parent, "保存先", "C:/work", "JSON (*.json)", anchor, "json"
)
```

未保存確認などを挟む場合は、確認前に`anchor`を取得して引き継いでください。
`DialogAnchorTracker`はツールの入力を追跡し、マウス操作ではカーソル位置、
キーボード操作では関連するフォーカスWidgetの中心を返します。
`position(source)`でfocusと最後の入力元が無効なときの補完元Widgetを明示できます。
入力追跡が不要なら従来どおり
`qt.QCursor.pos()`でグローバル座標を取得しても構いません。
trackerはツールの所有Widgetを親とし、明示的に終了する場合は`dispose()`を呼びます。
表示直後に外枠寸法を再確認し、その後の利用者による移動は追跡しません。
実行終了・例外時にイベント監視と所有タイマーを解除し、最小寸法・layout制約を戻します。
`dialog`自体の破棄は呼出し元が行います。配置の永続化やMayaの状態変更は行いません。

`warning_near()`はQtの警告を表示し、選択された`QMessageBox.StandardButton`を返します。
既定は`Ok`ボタンで、複数ボタンの組合せと`default_button`も指定できます。
`get_open_file_names_near()`は既存ファイルの複数選択に対応し、取消時は`([], "")`を返します。
`get_existing_directory_near()`は既存フォルダーを1件選択し、取消時は空文字を返します。
ファイルを選択対象から除き、フォルダー間の移動・確定はQt標準の動作を維持します。
フォルダーやファイルの作成、選択位置の永続化は行いません。

ファイル選択APIは配置を制御できるQt版の`QFileDialog`を使用するため、
Windows標準の保存画面とは外観が変わります。フォルダーだけならファイル名は未入力、
ファイル名まで指定した場合はその名前を初期値にします。
`get_save_file_name_near()`の末尾引数で既定拡張子を指定できます。
標準の上書き確認を有効にし、取消時は`("", "")`を返します。実際の保存・上書き可否は呼出し元の責務です。
ネイティブのファイルダイアログへ`exec_dialog_near()`を適用する使い方は対象外です。

### メニューの見出しと対象一覧の確認

`bd_util.ui.add_menu_section(menu, text)`はメニューの末尾に操作不能な見出しと横線を追加し、
メニューが所有する`QWidgetAction`を返します。標準の`addSection()`で見出しの文字を
省略するスタイルでも見出しを表示できます。見出しの文字だけに
[`GroupBox`と共通の不透明度](#groupboxと見出しの不透明度)を適用します。
操作項目や横線の色は変わりません。

`confirm_items_near()`は`exec_dialog_near()`と同じ規則で確認画面を表示し、
`Yes`を選んだときだけ`True`を返します。既定の`No`、Esc、ウィンドウを閉じる操作で
取り消せます。一覧は指定順のまま選択・編集できず、長い項目や多数の項目はスクロールして
確認できます。`label`と`warning`は省略可能です。対象の決定と実際の処理は呼出し元が行います。

```python
from bd_util.ui import add_menu_section, confirm_items_near

add_menu_section(menu, "ファイル")
paths = ("A/left.json", "B/right.json")
confirmed = confirm_items_near(
    parent,
    "上書きの確認",
    "ファイルを上書きしてよろしいですか？",
    paths,
    anchor,
    label=f"対象（{len(paths)}件）",
    warning="この操作は元に戻せません。",
)
```

### パスの表示・コピーとExplorer操作

WindowsのExplorer操作は、bakedanuki系の共通仕様として次で統一します。

- ファイル: 親フォルダーを開き、対象ファイルを選択する。関連付けによる実行はしない。
- ディレクトリ: 対象ディレクトリを開き、中身を表示する。

`bd_util.py.path.open_path_in_explorer(path)`がこの規則を提供します。
対象が存在しない・アクセスできない・Shell操作に失敗した場合は`OSError`、
Windows以外では`NotImplementedError`です。ファイル選択はWindowsの
`SHOpenFolderAndSelectItems`を使用し、COM初期化と項目IDの解放を呼出し内で管理します。

`bd_util.ui.add_path_actions(menu, path, anchor)`は既存メニューの末尾へ、
「パス」の見出し・区切り線と「エクスプローラで開く」「パスをコピーする」を追加します。
見出しはMayaのstyleでも文字が表示される操作不能な`QWidgetAction`です。
対象はメニューを開いた時点のパスで、存在しなくても絶対パスの通常テキストコピーは有効です。
開く項目は存在しない対象で無効になり、実行直前の消失やShell失敗は`anchor`へ通知します。
呼出し元がメニューの実行・破棄を所有します。

`PathLineEdit(path, parent)`はフルパス表示用の読み取り専用`QLineEdit`です。
標準の文字選択・Ctrl+C・コピー・全選択を残し、右クリックの末尾へ同じパスメニューを加えます。
標準コピーは選択部分、「パスをコピーする」は常に全文を対象とします。

### Maya標準のパス選択

Maya上で表示するbakedanuki系パッケージのパス選択は、編集可能なアドレス欄を持つ
Maya adapterを標準とします。Mayaに依存しないQt UIには`bd_util.ui`のQt版を使用します。

```python
from bd_util.maya.ui import get_existing_directory_near
from bd_util.ui import qt

directory = get_existing_directory_near(
    parent, "出力先を選択", "C:/work", anchor,
    initial_size=qt.QSize(1200, 650),
)
```

`cmds.fileDialog2(dialogStyle=2, fileMode=3)`でMaya標準画面を開きます。
今回の呼出し中に表示される、指定タイトルの新しい`QFileDialog`だけを捕捉し、
Qtの論理ピクセルで指定した初期サイズと操作起点を適用します。
Maya内部のWidget名は使用せず、既存画面や別タイトルの画面は動かしません。
表示後の手動リサイズ・移動と、パス欄の操作はMaya標準の動作を使用します。
取消は空文字を返し、コマンド失敗や対象画面を取得できない場合は`RuntimeError`です。
このAPIの一時監視は成功・取消・例外のいずれでも解除します。

同じ`bd_util.maya.ui`の`get_open_file_names_near()`は`fileMode=4`で複数の既存ファイルを
選び、`tuple[list[str], str]`でパス一覧と選択フィルターを返します。取消は`([], "")`です。
`get_save_file_name_near()`は`fileMode=0`で保存先を選び、`tuple[str, str]`を返します。
取消は`("", "")`で、`default_suffix`は拡張子が未指定の場合だけ補います。
両APIとも`(parent, caption, directory, name_filter, anchor, *, initial_size=...)`で呼び、
保存APIだけ`anchor`の後に任意の`default_suffix`を指定できます。
`name_filter`は`JSON (*.json);;All (*.*)`形式、保存APIの`directory`には初期ファイル名も指定できます。
ファイルを書き込まず、上書き確認とアドレス操作はMaya標準画面の動作を使用します。
寸法・操作起点・画面端補正・監視解除はフォルダー選択と同じです。

外部APIが表示・実行を所有する通常Qt画面には、
`with place_dialog_near(dialog, anchor):`で共通の配置を適用できます。
未表示・表示済みの両方を扱い、context終了時に監視と制約を解除します。
ダイアログの実行・削除はこのcontextでは行いません。

## UI内部状態の保存

`UiStateManager`は、明示登録したWidgetやActionの内部状態を同じtool単位の`ui.ini`へ保存します。
次のUI objectに対応しています。

- `QSplitter`: 分割位置
- `QTabWidget`: 現在選択されているタブ
- `QComboBox`: 現在選択されている候補の文字列`itemData`
- checkableな`QAction`: チェック状態
- `FloatRangeSliderSpinBox`: Min／Max・step
- `Float3RangeSliderSpinBox`: XYZ各軸のMin／Max・step
- `FloatStepProfile`: 任意の識別子と単位種別ごとのstep集合

数値Viewは`register_float_range_slider_spin_box()`／`register_float3_range_slider_spin_box()`で登録します。
複数の動的な行でStepだけを共有・保存する場合は、安定した`FloatStepProfile`をWindowで保持し、
`register_float_step_profile()`で一つのstate keyへ登録します。
配置リセットで設定を保持するため、`tool/editor_settings/main`など配置とは別のsettings_pathを使用してください。
単位・形式・終了時の保存とサンプルは[Min／Max・stepの保存と復元](float_view_settings.md)にまとめています。

選択肢を保存する`QComboBox`は、各候補に空でない一意の文字列`itemData`を設定してから
`register_combo_box()`で登録します。表示名や候補順ではなく`itemData`を保存するため、
候補順を変更しても同じ選択を復元できます。保存済み候補がなくなった場合は現在の初期選択を
維持し、その候補の保存値を削除します。

`QHeaderView`の列幅・表示順は対応対象に含めません。MayaのworkspaceControlでは終了時の
layout変更とWidget破棄の順序により、利用中のheader stateを安定して取得・復元できなかった
ためです。必要なtoolでは`UiStateManager`へ含めず、tool側の要件に合わせて個別に管理します。
`bd_util.ui.qt.QHeaderView`は通常のUI構築用Qt facadeとして引き続き利用できます。

Mayaでは`create_ui_state_manager()`から生成し、`MayaUiStateTracker`でMaya終了前の保存を
管理します。

```python
from bd_util.maya.ui import MayaUiStateTracker, create_ui_state_manager


self.ui_state = create_ui_state_manager(
    "rig_editor/windows/main",
)
self.ui_state.register_splitter(
    "main_splitter",
    self.main_splitter,
)
self.ui_state.register_tab_widget(
    "main_tabs",
    self.main_tabs,
)
self.ui_state.register_combo_box(
    "input_space",
    self.input_space_combo,
)
self.ui_state.register_checkable_action(
    "wheel_input",
    self.wheel_input_action,
)

# 通常Windowでは全Widgetの登録後にlifecycle連携済みtrackerを生成する。
self.ui_state_tracker = MayaUiStateTracker.for_window(
    self.ui_state,
    self,
)
```

dockable Windowでは`for_dockable()`を使用します。

```python
self.ui_state_tracker = MayaUiStateTracker.for_dockable(
    self.ui_state,
    self,
)
```

Maya終了時はQtの`closeEvent()`や`destroyed`だけでは保存処理の実行順を保証できません。
`MayaUiStateTracker`は`MSceneMessage.kMayaExiting`を受け、Widgetから終了時に再取得せず、
変更signalで退避済みの状態を保存します。ownerの破棄時にはMaya callbackを解除します。

`MayaUiStateTracker.for_dockable()`は`MayaDockableWindow`のlifecycle signalへ次の処理を
接続します。

- `dock_attached`: workspaceControl接続後、次のQt event loopで一度だけ復元
- `dock_closed`: workspaceControlのclose時に退避済み状態を保存
- `dock_about_to_dispose`: 完全破棄前に保存してMaya callbackを解除
- `destroyed`: 外部から破棄された場合も退避済み状態を保存してcallbackを解除

controllerが接続完了と完全破棄前を通知するため、tool側の`show()`、`restore()`、`dispose()`で
trackerを個別に呼び出す必要はありません。

`MayaUiStateTracker.for_window()`は通常Windowへevent filterを設定し、次の処理を接続します。

- 初回`Show`: 次のQt event loopで一度だけ復元
- `Close`: 退避済み状態を保存
- `destroyed`: `Close`を通らない外部破棄では退避済み状態を保存し、callbackを解除
- Maya終了: 退避済み状態を保存し、callbackを解除

`MayaWindowController.dispose()`は`Close`後にQt event loopへ破棄を予約します。close時点で保存済みの
Windowは、遅れて`destroyed`が届いても二重保存しません。これによりUI配置リセットでINIを削除した
後に、古いWindowの状態が復活することを防ぎます。

```python
def show():
    return controller.show()


def restore():
    return controller.restore()
```

`MayaUiStateTracker.restore()`は次のQt event loopで一度だけ復元します。通常Windowの表示または
workspaceControl接続後のlayout計算を待って内部状態を適用し、同じWindowの再表示では保存済み状態を
再適用しません。`for_window()`と`for_dockable()`を使用する場合、tool側から`restore()`や`save()`を
個別に呼び出す必要はありません。

`clear()`はWidget内部状態だけを削除し、同じgroupに保存されたgeometryや他のtool設定は変更しません。

Splitter移動とTab選択変更はsignalでmemoryへ退避し、通常closeまたはMaya終了時にまとめて
永続化します。

`save()`は生存中のWidgetから現在状態を取得してQSettingsへ書き込みます。
`MayaUiStateTracker.save()`はMaya終了処理中のlayout状態で上書きせず、変更時に退避した状態を
`save_cached()`で永続化します。C++ objectが破棄済みの場合や、有効なまま初期状態へ戻った
場合でも、利用中の最新状態を維持できます。

state keyは`main_splitter`のような固定識別子を指定します。異なるWidgetへの重複登録や、
`/`を含むkeyは拒否されます。保存時のWidget種類と登録時の種類が異なる場合や、Qtが復元
できない値は適用せず、そのWidgetの状態だけを削除します。

`save()`はそのmanagerへ登録されているkeyだけを更新します。同じsettings pathを複数の
UI componentで共有しても、別managerが保存したWidget状態は維持されます。`clear()`は
settings path配下の`ui_state`全体を削除するため、toolの「UI配置をリセット」に利用できます。

上記の例はINI内で次のように分離されます。

```text
windows/main/geometry
windows/main/ui_state/schema_version
windows/main/ui_state/widgets/main_splitter/type
windows/main/ui_state/widgets/main_splitter/state
windows/main/ui_state/widgets/main_tabs/type
windows/main/ui_state/widgets/main_tabs/state
```

### 通常Windowでのlifecycle統合確認

同梱sampleをMayaのScript Editorから表示できます。

```python
from bd_util._sample.maya.ui import simple_window

simple_window.show()
```

次の操作で、通常Windowの自動保存・復元とリセットを確認します。

1. Splitter幅と選択タブを変更する。
2. `Close`後に`simple_window.show()`を実行し、新しいWindowへ状態が復元されることを確認する。
3. 表示中に`simple_window.show()`を再実行し、同じWindowが前面へ移動することを確認する。
4. `Reset layout`でWindowが再生成され、初期geometry、Splitter幅、選択タブへ戻ることを確認する。
5. Mayaを終了・再起動して`simple_window.show()`を実行し、Splitter幅と選択タブが復元されることを確認する。

## UI配置の統合リセット

`reset_ui_layout()`は、controllerの完全破棄と保存済みUI配置の削除を正しい順序でまとめて
実行します。通常Windowとdockable Windowの両方に利用でき、reset後はWindowを閉じた状態に
します。

```python
from bd_util.maya.ui import reset_and_show_ui_layout, reset_ui_layout


def reset_layout() -> bool:
    return reset_ui_layout(
        controller,
        "tool_name/windows/main",
    )


def reset_and_show_layout():
    return reset_and_show_ui_layout(
        controller,
        "tool_name/windows/main",
    )
```

通常Windowでは`dispose()`後にgeometry、QMainWindow state、Widget内部状態を削除します。
dockable Windowでは`reset_workspace_state()`によってworkspaceControl本体とMayaの保存配置も
削除してから、同じINI stateを削除します。dispose時のclose eventやlifecycle trackerによる
最終保存より後にINIをclearするため、resetした値が直後に復活しません。

既定ではWindow stateとWidget内部状態の両方を削除します。片方を維持する場合は
`clear_window_state=False`または`clear_widget_state=False`を指定します。同じsettings pathに
保存されたtool固有設定や、別のsettings pathは削除しません。通常WindowのWindow stateを
削除する場合、settings pathは`MayaWindowController`へ指定した保存先と一致させます。

ユーザー操作からresetする場合は`reset_and_show_ui_layout()`を使うと、保存配置の削除後に
同じcontrollerから初期状態のWindowを再生成して返します。通常Windowとdockable Windowの
どちらでも具体的なWindow型が戻り値へ維持されます。QSettingsのclearが失敗した場合は、
古い配置を復元しないよう再表示せず`RuntimeError`を送出します。

## Mayaへドッキング可能なWindow

`MayaDockableWindow`と`MayaDockableWindowController`は、Mayaの`workspaceControl`を
利用して1つのdockable Widgetを管理します。通常windowとはMaya側のlifecycleが異なるため、
`MayaWindowController`とは別のcontrollerとして提供します。

```python
from bd_util.maya.ui import (
    DockArea,
    DockOptions,
    DockRestoreSpec,
    MayaDockableWindow,
    MayaDockableWindowController,
)
from bd_util.ui import qt


class MyWindow(MayaDockableWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("My Maya tool")

        layout = qt.QVBoxLayout(self)
        layout.addWidget(qt.QLabel("Dockable content"))


controller = MayaDockableWindowController(
    MyWindow,
    control_id="myMayaTool",
    restore=DockRestoreSpec(
        module="my_tool.ui.main_window",
        function="restore",
    ),
    dock_options=DockOptions(
        area=DockArea.RIGHT,
        floating=False,
        initial_width=420,
        retain=False,
    ),
)


def show() -> MyWindow:
    return controller.show()


def restore() -> MyWindow:
    return controller.restore()
```

`control_id`はQtの`objectName`として使われ、上の例ではMaya側に
`myMayaToolWorkspaceControl`が作成されます。Mayaの保存状態と対応付けるため、release後は
同じIDを維持してください。1つのIDにつき1つのWidgetを管理します。

`DockRestoreSpec`には、Maya再起動時にもimportできるmoduleと復元関数を指定します。
controllerが生成した`uiScript`からその関数が呼ばれ、`restore()`がMayaの復元中のlayoutへ
Widgetを接続します。lambdaやlocal関数は復元先に指定できません。

`DockOptions.retain`の既定値は`False`です。タイトルバーのcloseと`controller.close()`で
workspaceControlとWidgetを削除し、Windowが所有するMaya callbackも解除します。次の
`show()`では保存済みworkspace配置へ新しいWidgetを接続します。`retain=True`ではMaya標準の
closeでworkspaceControlを非表示にし、同じWidgetとcallbackを維持します。

`controller.dispose()`は`retain`にかかわらずworkspaceControlとWidgetを完全に削除するため、
開発中のmodule reload前にも利用できます。`controller.reset_workspace_state()`は完全破棄に
加えてMayaが保存した配置も削除し、次回表示で`DockOptions`の初期値を適用します。

floating workspaceControlは`show()`と`restore()`のlayout接続後、次のQt event loopで外枠の
タイトル領域を確認します。現在接続中のscreenから外れている場合だけ、Mayaが位置管理に使う
floating最上位Widgetへ`ensure_window_on_screen()`を適用します。Maya 2025では内容Widgetの
直接の親が同名の`QWidget`になるため、その親階層から最上位Windowを取得します。docked状態、
Maya main window、内側のWidget geometryは変更しないため、Mayaのworkspace layout管理とは
競合しません。

表示後に明示的な確認が必要な場合はcontrollerから実行できます。

```python
controller.ensure_on_screen()
```

Qtが接続中と認識しているscreenは補正対象外です。モニターの電源OFF後もOS上で接続中の場合は
そのscreenの保存配置を維持します。

`DockOptions.allowed_area`は移動を許可する領域を制限し、既定値の`DockArea.ALL`では全領域を
許可します。`MayaDockableWindow.dock_closed`と`floating_changed`を使うと、Maya側で閉じた
ときとドッキング状態が変わったときをtool固有処理へ通知できます。

同梱sampleはMayaのScript Editorから開けます。

```python
from bd_util._sample.maya.ui import dockable_window

dockable_window.show()
```

sampleは`retain=False`を使用します。close後の`show()`で新しいWidgetが生成され、Splitter幅と
選択タブが復元されることを確認できます。

### 実Mayaでのlifecycle統合確認

開発用ハーネスをMayaのScript Editorから表示できます。

```python
from bd_util._dev.maya.ui import dock_lifecycle

dock_lifecycle.show()
```

このハーネスは既定の破棄policyを検証するため`retain=False`を指定しています。

次の操作で、workspaceControlとWidget内部状態を実Maya上で確認します。

1. Splitter幅と選択タブを変更する。
2. `Close`後の`dock_lifecycle.diagnose()`でWindowとcallbackが残っていないことを確認する。
3. `dock_lifecycle.show()`を実行し、新しいWidgetへ状態が復元されることを確認する。
4. floatingとdockを切り替え、event logへ変更が記録されることを確認する。
5. Mayaを終了・再起動し、workspaceControl、Splitter幅、選択タブが復元されることを確認する。
6. `Reset`でWindowが再生成され、初期配置と初期Widget状態へ戻ることを確認する。

同じハーネスには`SelectionChanged` callbackも登録されています。次の操作でcallbackの寿命を
確認できます。

1. Maya上で選択を変更し、event logへ`selection_changed`が1行追加されることを確認する。
2. `Close`後に`dock_lifecycle.diagnose()`を実行し、`callback_ids`が空であることを確認する。
3. `dock_lifecycle.show()`で新しいWindowを生成し、選択変更ごとに1行だけ追加されることを確認する。
4. `dock_lifecycle.dispose()`後にmoduleをreloadし、古いcallbackによる二重記録がないことを確認する。

管理中の利用側callback IDは診断結果から確認できます。

```python
from pprint import pprint

pprint(dock_lifecycle.diagnose()["callback_ids"])
```

floating workspaceControlの画面外救済は、Script Editorから次の順に確認できます。

```python
from maya import cmds
from bd_util._dev.maya.ui import dock_lifecycle

dock_lifecycle.show()
cmds.workspaceControl(
    "bdUtilDockLifecycleHarnessWorkspaceControl",
    edit=True,
    floating=True,
)
```

floating表示へ切り替わった後、test用の画面外座標へ移動します。

```python
dock_lifecycle.move_offscreen_for_test()
```

明示APIまたは通常の`show()`で現在のscreenへ戻ることを確認します。

```python
dock_lifecycle.ensure_on_screen()

# 再度画面外へ移動した場合は、show後の遅延処理でも自動補正される。
dock_lifecycle.move_offscreen_for_test()
dock_lifecycle.show()
```

同名の直下workspace widget、実際に補正するfloating外枠、Qtが認識しているscreenは次で
確認できます。

```python
from pprint import pprint

pprint(dock_lifecycle.diagnose())
```

module reloadは古いcontrollerとMaya callbackを残さないよう、完全破棄後に実行します。

```python
from importlib import reload
from bd_util._dev.maya.ui import dock_lifecycle

dock_lifecycle.dispose()
reload(dock_lifecycle)
dock_lifecycle.show()
```

### 状態保存の責務

ドッキング位置、タブ構成、ドック幅、フローティング状態はMayaのworkspaceControlへ委ねます。
内側のWidgetへ`WindowStateStore.restoreGeometry()`を適用するとMaya側の復元と競合するため、
dockable Widgetのgeometry保存には使用しません。

tool固有のSplitter幅や選択タブは`UiStateManager`でtool単位の`ui.ini`へ
保存します。Window geometryとは別の`ui_state` groupで管理するため、dockable Windowでも
同じ仕組みを利用できます。

## Maya 2025 / 2026 / 2027 UI互換性確認

Qt facade、Window lifecycle、Maya UI連携の自動テストは、対応する各Mayaの`mayapy`で
同じコマンドから実行できます。

```powershell
.\scripts\test-ui-maya2025.cmd
.\scripts\test-ui-maya2026.cmd
.\scripts\test-ui-maya2027.cmd

# 3 versionを順番に確認する。
.\scripts\test-ui-maya-all.cmd
```

開発中は`-Target qt`または`-Target maya`を指定すると、その対象だけを1つの
mayapy processで実行できます。`-TestPath`には対応する`tests/ui`または
`tests/maya/ui`内のファイル・ディレクトリ・pytest node IDを指定し、
`-Keyword`はpytestの`-k`式として使います。引数なしでは従来どおり全件実行します。

```powershell
.\scripts\test-ui-maya2025.cmd -Target qt -TestPath tests\ui\test_float3_label.py -Keyword copy
.\scripts\test-ui-maya2025.cmd -Target maya -TestPath tests\maya\ui\test_settings.py
```

各versionでは、Maya、Python、Qt bindingの実バージョンを表示した後、汎用Qt/UIテストと
Maya APIを使うUIテストを独立したmayapy processで実行します。pytestはrepository直下の
`.test`から読み込み、統一検証では`.\scripts\verify.cmd`が3 versionを実行します。
通常のUIテストはランナーが`QT_QPA_PLATFORM=offscreen`を指定し、呼び出し元の設定を
終了時に戻します。Qtのコピー操作は確認しますが、Windowsの実clipboardへの書き込みは
この実行では確認しません。
Qt/UI用processでは、root conftestのMaya初期化より先に`QApplication`を生成します。
Mayaが先に`QGuiApplication`を作り、Widgetのtestがskipされる状態を避けるためです。

Windowsの実clipboardとの連携は、対話デスクトップで専用テストを実行します。
`Float3Label`の各軸のCtrl+Cと`JsonClipboard`のJSON書き込みを、QtとWindows APIの
両方から確認します。失敗時は終了コード1になり、pytestのskipや除外にはしません。
このテストでは小さなWidgetを表示し、実clipboardの内容を一時変更して終了時に戻します。

```powershell
.\scripts\test-ui-maya2025.cmd -NativeClipboard
.\scripts\test-ui-maya2026.cmd -NativeClipboard
.\scripts\test-ui-maya2027.cmd -NativeClipboard

# 3 versionを順番に確認する。
.\scripts\test-ui-maya-all.cmd -NativeClipboard
```

2026-09-14にMin／Max・stepの保存・復元を追加し、単一値・3成分の6サンプルへ組み込んだ作業ツリーでの確認結果です。

| Maya | Python | Qt binding | `tests/ui` | `tests/maya/ui` |
| --- | --- | --- | --- | --- |
| 2025 | 3.11.4 | PySide6 6.5.3 | 726 passed | 244 passed |
| 2026 | 3.11.9 | PySide6 6.5.3 | 726 passed | 244 passed |
| 2027 | 3.13.9 | PySide6 6.8.3 | 726 passed | 244 passed |

本表は検証processに`QT_QPA_PLATFORM=offscreen`を指定し、`verify.cmd`を実行した当時の結果です。
範囲編集Viewを追加した際に、WindowsのシステムclipboardへQtから直接書き込む処理も失敗し、
通常環境の統一検証が既存のFloatLabelコピーtestで停止したため、同じoffscreen環境を使用しています。同じコピー操作を含めて
全件成功しています。Windowsのシステムclipboardとの実際の連携は、このoffscreen検証では確認していません。
現在は上記の`-NativeClipboard`で別途確認します。

`verify.cmd`はBlack、3 versionのPyright contract、Maya 2025 full pytest、
上表の3 version UI互換性テスト、`git diff --check`を実行します。
Maya 2025 full pytestは`2761 passed, 632 skipped`です。全体実行ではMaya初期化が先になるため
Widgetを必要とするtestがskipされますが、上表のUI専用processではskipなしで確認しています。
Maya 2027には`QtTest`が同梱されていないため、入力テストは標準のQt key eventを使います。
Maya本体での手動表示・操作確認は、この自動テスト結果に含めません。
別途、Min／Max・stepの保存・復元までユーザーから動作確認・push完了の報告を受けています。
今回の完了範囲と確認記録は[浮動小数点MVVMの到達点](float_roadmap.md)、
次回の変更で注意する既定値・キー・形式・リセットは[保存機能の開発時の引き継ぎ](float_view_settings.md#開発時の引き継ぎ)を参照してください。
enumと複数プラグ一括編集の完了時点（2026-09-17）の検証結果、およびユーザーの動作確認報告は
[enum MVVMの到達点](enum_roadmap.md#検証記録と再開時の確認)に記録しています。

Maya 2027のPySide6 6.8では、bound methodを指定するsignal切断が`RuntimeWarning`になるため、
ownerの`destroyed`接続は`QMetaObject.Connection`を保持し、その接続オブジェクトを使って
解除します。この方法はMaya 2025 / 2026同梱のPySide6 6.5でも利用できます。

mayapyでは実際のworkspaceControl表示やMaya再起動後の復元までは確認できません。各versionの
Maya Script Editorで次を実行し、同じハーネスを表示します。

```python
from pprint import pprint

from bd_util._dev.maya.ui import dock_lifecycle

window = dock_lifecycle.show()
pprint(dock_lifecycle.diagnose())
```

各versionで、次の共通項目を確認します。

1. dockとfloatingの切り替え、`Close`後の再表示、`Dispose`後の再生成ができる。
2. Splitter幅、選択タブ、workspaceControlがMaya再起動後に復元される。
3. `SelectionChanged`が1操作につき1行だけ記録され、module reload後に重複しない。
4. `Reset`で初期配置と初期Widget状態へ戻り、新しいWindowが表示される。
5. floating時に`move_offscreen_for_test()`後の`ensure_on_screen()`で画面内へ戻る。

詳しい操作手順は前節の「実Mayaでのlifecycle統合確認」を参照してください。

## 保守時に維持する設計境界

UI基盤を変更・拡張するときは、次のcontractを維持します。

- `bd_util.ui`はMayaをimportせず、Maya固有処理は`bd_util.maya.ui`へ置く。
- Qt Bool Viewは生成時にBindingからViewModelを解決し、入力・表示はViewModelへ接続する。
  受け取ったBindingは参照保持し、Qt parentや共有Bindingの終了責任は引き取らない。
- PySideとshibokenは利用側から直接importせず、`bd_util.ui.qt`をbinding境界とする。
- bool bindingのViewModelはViewを所有・破棄せず、破棄通知からのUI操作を遅延させる。
  View生成順の制約を利用側へ戻さず、共有時は個々のWindowから独立したownerを使う。
  詳細と回帰テストの入口は[設計・保守メモ](bool_binding_design.md)を参照する。
- dockable Windowの配置はworkspaceControlへ委ね、内側のWidgetへ通常Window用geometryを
  復元しない。
- Maya終了時にWidgetから状態を再取得せず、変更signalで退避済みの状態を保存する。
- ownerの`destroyed`接続は`QMetaObject.Connection`を保持して解除し、PySideのversion差を
  bound methodの再検索へ依存させない。
- closeの既定は`retain=False`とし、WindowとMaya callbackを完全破棄する。非表示中も処理を
  継続する明確な要件があるtoolだけ`retain=True`を指定する。
- QHeaderViewの列幅・表示順は共通保存へ追加せず、必要なtoolが個別に管理する。
- Qt facade、Window lifecycle、Maya UI連携の変更中は`test-ui-maya-all.cmd`で
  切り分け、最終確認は`verify.cmd`を実行する。
  workspaceControl、再起動復元、実画面配置に関わる変更は各versionのMaya本体でも確認する。
