# coding: utf-8
"""属性の入力欄で、縦の行選択と横の文字選択を切り替える操作を検証する。"""

import pytest

from bd_util.ui import (
    FieldSelectionDrag,
    FieldTextSelection,
    FloatSliderSpinBox,
    FloatValueStepSpinBox,
    FloatViewModel,
    IntValueStepSpinBox,
    IntViewModel,
    StringLineEdit,
    StringViewModel,
    qt,
)

_PRESS = qt.QEvent.Type.MouseButtonPress
_MOVE = qt.QEvent.Type.MouseMove
_RELEASE = qt.QEvent.Type.MouseButtonRelease
_LEFT = qt.Qt.MouseButton.LeftButton
_NONE = qt.Qt.MouseButton.NoButton


@pytest.fixture
def panel(qt_application):
    """値とStepを行ごとに登録し、縦ドラッグの通知だけを記録する。"""
    owner = qt.QWidget()
    layout = qt.QVBoxLayout(owner)
    options = dict(
        value_select_all_on_mouse_focus=True,
        step_select_all_on_mouse_focus=True,
    )
    decimal = FloatValueStepSpinBox(
        FloatViewModel(1.5, owner), owner, single_step=0.25, **options
    )
    integer = IntValueStepSpinBox(
        IntViewModel(12345678, owner), owner, single_step=2, **options
    )
    slider = FloatSliderSpinBox(
        FloatViewModel(3.5, owner), owner, minimum=0, maximum=10
    )
    name = StringLineEdit(StringViewModel("shoulder", owner), owner)
    draft = qt.QLineEdit("*=2", owner)
    for row in (decimal, integer, slider, name, draft):
        layout.addWidget(row)
    fields = {
        ("decimal", "value"): decimal.spin_box,
        ("decimal", "step"): decimal.step_spin_box,
        ("integer", "value"): integer.spin_box,
        ("integer", "step"): integer.step_spin_box,
        ("slider", "value"): slider.spin_box,
        ("name", "value"): name,
        ("decimal", "draft"): draft,
    }
    drag = FieldSelectionDrag(owner)
    drag.set_fields(fields)
    events = []
    drag.started.connect(lambda key, point: events.append((key, point)))
    drag.moved.connect(events.append)
    drag.finished.connect(lambda: events.append("finished"))
    drag.cancelled.connect(lambda: events.append("cancelled"))
    owner.resize(380, 200)
    owner.show()
    owner.activateWindow()
    draft.setFocus()
    qt_application.processEvents()
    try:
        yield fields, drag, events
    finally:
        drag.cancel()
        owner.close()
        owner.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _mouse(
    widget,
    kind,
    point,
    *,
    button=_LEFT,
    modifiers=qt.Qt.KeyboardModifier.NoModifier,
):
    """押下元と解放先が異なる場合も、画面上の座標を保って左操作を送る。"""
    event = qt.QtGui.QMouseEvent(
        kind,
        qt.QPointF(widget.mapFromGlobal(point)),
        qt.QPointF(point),
        _NONE if kind == _MOVE else button,
        _NONE if kind == _RELEASE else button,
        modifiers,
    )
    qt.QApplication.sendEvent(widget, event)


def _line(field):
    """入力欄の内部で直接文字を表示する部品を返す。"""
    return field if isinstance(field, qt.QLineEdit) else field.lineEdit()


def _type(key, text):
    """追加のクリックなしで実際のフォーカス先へキーを送る。"""
    for kind in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
        event = qt.QtGui.QKeyEvent(
            kind, key, qt.Qt.KeyboardModifier.NoModifier, text
        )
        qt.QApplication.sendEvent(qt.QApplication.focusWidget(), event)
    qt.QApplication.processEvents()


def test_field_text_selection_updates_only_changed_fields(panel):
    """範囲が変化しても操作中の下書きや既存の文字選択をやり直さない。"""
    fields, _, _ = panel
    source = fields["decimal", "draft"]
    first = fields["decimal", "value"]
    second = fields["integer", "value"]
    selection = FieldTextSelection(source.window())
    source.setText("123")
    selection.begin(source)
    assert source.selectedText() == "123"
    changes = []
    first.lineEdit().selectionChanged.connect(
        lambda: changes.append(first.lineEdit().selectedText())
    )
    selection.set_targets([source, first])
    assert changes == [first.text()]
    source.insert("4")
    selection.set_targets([source, first, second])
    assert second.lineEdit().selectedText() == second.text() != ""
    selection.set_targets([first])
    assert not second.lineEdit().hasSelectedText()
    assert changes == [first.text()]
    assert source.text() == "4" and not source.hasSelectedText()
    selection.clear()
    assert changes == [first.text(), ""]
    assert selection.source is None


def test_text_selection_follows_temporary_input(panel):
    """一時欄への移動後もEnterで全選択し直し、取消で他の欄を解除する。"""
    fields, _, _ = panel
    source = fields["decimal", "value"]
    other = fields["integer", "value"]
    draft = fields["decimal", "draft"]
    selection = FieldTextSelection(source.window())
    source.setFocus()
    qt.QApplication.processEvents()
    selection.begin(source)
    selection.set_targets([other])
    assert other.lineEdit().hasSelectedText()
    selection.transfer(source, draft)
    draft.setFocus()
    draft.selectAll()
    _type(qt.Qt.Key.Key_2, "2")
    assert draft.text() == "2"
    assert selection.source is draft
    assert other.lineEdit().hasSelectedText()
    other.setValue(42)
    _type(qt.Qt.Key.Key_Return, "\r")
    assert selection.source is draft
    assert draft.selectedText() == "2"
    assert other.lineEdit().selectedText() == other.text() != ""
    _type(qt.Qt.Key.Key_Escape, "")
    assert selection.source is None
    assert not other.lineEdit().hasSelectedText()


def test_field_text_selection_repeated_enter_and_focus_out(panel):
    """Enterごとに通常入力の対象を選び直し、別の欄に移ったら監視を外す。"""
    fields, _, _ = panel
    source = fields["decimal", "value"]
    other = fields["integer", "value"]
    selection = FieldTextSelection(source.window())
    source.setFocus()
    qt.QApplication.processEvents()
    selection.begin(source)
    commits = []

    def refresh():
        """確定時の表示値を読み出し、次に入力できる欄を指定する。"""
        commits.append(source.value())
        selection.set_targets([other])

    selection.committed.connect(refresh)
    keys = qt.Qt.Key
    for key, digit, enter in (
        (keys.Key_2, "2", keys.Key_Return),
        (keys.Key_3, "3", keys.Key_Enter),
    ):
        _type(key, digit)
        selection.set_targets([])
        _type(enter, "\r")
        assert _line(source).selectedText() == source.text() != ""
        assert _line(other).selectedText() == other.text() != ""

    _type(keys.Key_4, "4")
    fields["decimal", "draft"].setFocus()
    qt.QApplication.processEvents()
    assert selection.source is None
    assert not _line(other).hasSelectedText()
    assert commits == [2, 3]


@pytest.mark.parametrize("reason", ["hide", "disable", "read_only", "delete"])
def test_field_text_selection_unavailable(panel, reason):
    """選択中の欄が編集不可になると対象から外し、操作元の消失時には全て解除する。"""
    fields, _, _ = panel
    source = fields["decimal", "draft"]
    first = fields["decimal", "step"]
    second = fields["integer", "step"]
    selection = FieldTextSelection(source.window())
    selection.begin(source)
    selection.set_targets([first, second])
    assert first.lineEdit().hasSelectedText()
    if reason == "hide":
        first.hide()
    elif reason == "disable":
        first.setEnabled(False)
    elif reason == "read_only":
        first.setReadOnly(True)
    else:
        first.deleteLater()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    if qt.isValid(first):
        assert not first.lineEdit().hasSelectedText()
    assert second.lineEdit().hasSelectedText()
    source.hide()
    assert not second.lineEdit().hasSelectedText()
    assert selection.source is None


@pytest.mark.parametrize(
    "key",
    [
        ("decimal", "value"),
        ("decimal", "step"),
        ("integer", "value"),
        ("integer", "step"),
        ("slider", "value"),
        ("name", "value"),
        ("decimal", "draft"),
    ],
)
def test_vertical_drag_keeps_input_in_start_field(panel, key):
    """縦確定後に別の列へ動いても、解放後の入力は開始欄だけを置換する。"""
    fields, drag, events = panel
    field = fields[key]
    line = _line(field)
    start = line.mapToGlobal(line.rect().center())
    other_row = "decimal" if key[0] == "integer" else "integer"
    target = fields[other_row, "value" if key[1] == "step" else "step"]
    end = target.mapToGlobal(target.rect().center())
    sign = 1 if end.y() > start.y() else -1
    first = start + qt.QPoint(0, 6 * sign)
    across = qt.QPoint(end.x(), first.y())
    before = {k: _line(f).text() for k, f in fields.items()}

    # 文字部分から小刻みに動かし、縦のしきい値に達した時点で一度だけ開始する
    field.setFocus(qt.Qt.FocusReason.MouseFocusReason)
    _mouse(line, _PRESS, start)
    _mouse(line, _MOVE, start + qt.QPoint(0, 5 * sign))
    assert events == [] and not drag.is_active
    _mouse(line, _MOVE, first)
    assert drag.is_active
    _mouse(line, _MOVE, across)
    _mouse(target, _RELEASE, end)
    qt.QApplication.processEvents()
    assert events == [(key, start), first, across, end, "finished"]
    assert not drag.is_active
    assert field.hasFocus()
    assert line.selectedText() == before[key] != ""
    assert {k: _line(f).text() for k, f in fields.items()} == before

    # 値とStepを同時に編集せず、数値入力中の一時欄も元の文字を残さない
    _type(qt.Qt.Key.Key_7, "7")
    _type(qt.Qt.Key.Key_Return, "\r")
    if isinstance(field, qt.QLineEdit):
        assert field.text() == "7"
    else:
        assert field.value() == 7
    for k, other in fields.items():
        if k != key:
            assert _line(other).text() == before[k]


@pytest.mark.parametrize("row", ["integer", "name"])
def test_horizontal_drag_stays_in_text_after_vertical_move(panel, row):
    """文字選択中に別の行の高さへ移動しても行選択を開始しない。"""
    fields, drag, events = panel
    field = fields[row, "value"]
    line = _line(field)
    field.setFocus(qt.Qt.FocusReason.MouseFocusReason)
    y = line.rect().center().y()

    # フォントや右寄せに左右されないよう、実際の文字の位置から始める
    def position(index):
        """指定した文字境界に対応する画面上の座標を返す。"""
        x = next(
            x
            for x in range(line.width())
            if line.cursorPositionAt(qt.QPoint(x, y)) == index
        )
        return line.mapToGlobal(qt.QPoint(x, y))

    start, end = position(1), position(5)
    _mouse(line, _PRESS, start)
    _mouse(line, _MOVE, end)
    assert line.selectedText() == line.text()[1:5]
    lower = end + qt.QPoint(0, 80)
    _mouse(line, _MOVE, lower)
    _mouse(line, _RELEASE, lower)
    qt.QApplication.processEvents()
    assert line.hasSelectedText()
    assert events == [] and not drag.is_active


def test_short_text_drag_keeps_one_character_selection(panel):
    """文字の境界をわずかにまたぐ横移動でも1文字を選べる。"""
    fields, drag, events = panel
    line = fields["name", "value"]
    line.setFocus()
    y = line.rect().center().y()
    edge = next(
        x
        for x in range(line.width())
        if line.cursorPositionAt(qt.QPoint(x, y)) == 2
    )
    end = line.mapToGlobal(qt.QPoint(edge, y))
    _mouse(line, _PRESS, end - qt.QPoint(1, 0))
    _mouse(line, _MOVE, end)
    _mouse(line, _RELEASE, end)
    assert line.selectedText() == line.text()[1]
    assert not drag.is_active and not events


@pytest.mark.parametrize("key", [("decimal", "step"), ("name", "value")])
@pytest.mark.parametrize("vertical", [False, True])
def test_click_then_reclick_keeps_caret(panel, key, vertical):
    """初回クリックと縦選択の全選択予約を、次のクリックへ持ち越さない。"""
    fields, _, events = panel
    field = fields[key]
    line = _line(field)
    point = line.mapToGlobal(line.rect().center())
    field.setFocus(qt.Qt.FocusReason.MouseFocusReason)
    _mouse(line, _PRESS, point)
    if vertical:
        target = fields["integer", "value"]
        end = target.mapToGlobal(target.rect().center())
        _mouse(line, _MOVE, qt.QPoint(point.x(), end.y()))
        _mouse(target, _RELEASE, end)
        assert events[-1] == "finished"
        events.clear()
    else:
        _mouse(line, _RELEASE, point)
    qt.QApplication.processEvents()
    assert line.selectedText() == line.text() != ""

    # 同じ欄を再クリックした後は遅延処理でも全選択に戻さない
    _mouse(line, _PRESS, point)
    _mouse(line, _RELEASE, point)
    qt.QApplication.processEvents()
    assert line.selectedText() == ""
    assert not events


def test_parent_spin_and_release_position(panel):
    """親の数値欄へ届く押下と解放だけでも縦横比を判定し、重複通知しない。"""
    fields, drag, events = panel
    key = ("decimal", "value")
    field = fields[key]
    field.setFocus()
    start = field.mapToGlobal(field.lineEdit().geometry().center())
    _mouse(field, _PRESS, start)
    _mouse(field, _RELEASE, start + qt.QPoint(6, 4))
    assert not events
    end = start + qt.QPoint(-5, -4)
    _mouse(field, _PRESS, start)
    _mouse(field, _RELEASE, end)
    assert events == [(key, start), end, "finished"]
    assert not drag.is_active


@pytest.mark.parametrize(
    "reason",
    [
        "escape",
        "hide",
        "disable",
        "read_only",
        "focus_out",
        "deactivate",
        "lost_button",
        "replace",
        "destroy",
        "cancel",
    ],
)
def test_interruption_detaches_tracking(panel, reason):
    """別の欄への解放が届いても中断済みの操作を再開せず、次の選択は受け付ける。"""
    fields, drag, events = panel
    field = fields["decimal", "draft"]
    other = fields["name", "value"]
    start = field.mapToGlobal(field.rect().center())
    end = start + qt.QPoint(0, -20)
    _mouse(field, _PRESS, start)
    _mouse(field, _MOVE, end)
    assert drag.is_active
    if reason == "escape":
        _type(qt.Qt.Key.Key_Escape, "")
    elif reason == "hide":
        field.hide()
    elif reason == "disable":
        field.setEnabled(False)
    elif reason == "read_only":
        field.setReadOnly(True)
    elif reason == "focus_out":
        other.setFocus()
    elif reason == "deactivate":
        qt.QApplication.sendEvent(
            field.window(), qt.QEvent(qt.QEvent.Type.WindowDeactivate)
        )
    elif reason == "lost_button":
        _mouse(field, _MOVE, end, button=_NONE)
    elif reason == "replace":
        drag.set_fields({"name": other})
    elif reason == "destroy":
        field.deleteLater()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    else:
        drag.cancel()
    assert not drag.is_active
    _mouse(other, _RELEASE, end)
    assert events == [(("decimal", "draft"), start), end, "cancelled"]

    # 位置が変わらない解放は移動を再通知しない
    events.clear()
    other.setFocus()
    point = other.mapToGlobal(other.rect().center())
    _mouse(other, _PRESS, point)
    _mouse(other, _MOVE, point + qt.QPoint(0, 12))
    _mouse(other, _RELEASE, point + qt.QPoint(0, 12))
    assert len(events) == 3 and events[-1] == "finished"


def test_cancel_in_start_and_unregister(panel):
    """開始通知内で監視を解除した場合、移動・確定・次の押下は通知しない。"""
    fields, drag, events = panel
    field = fields["decimal", "draft"]
    start = field.mapToGlobal(field.rect().center())
    drag.started.connect(lambda *_: drag.set_fields({}))
    for _ in range(2):
        _mouse(field, _PRESS, start)
        _mouse(field, _MOVE, start + qt.QPoint(0, 10))
        _mouse(field, _RELEASE, start + qt.QPoint(0, 20))
    assert events == [(("decimal", "draft"), start), "cancelled"]


def test_unsupported_gestures_keep_native_behavior(panel):
    """修飾キー付きや左以外の押下、読み取り専用欄を行選択に使わない。"""
    fields, _, events = panel
    field = fields["decimal", "draft"]
    start = field.mapToGlobal(field.rect().center())
    mods = qt.Qt.KeyboardModifier
    for options in (
        {"modifiers": mods.ControlModifier},
        {"modifiers": mods.ShiftModifier},
        {"button": qt.Qt.MouseButton.MiddleButton},
        {"button": qt.Qt.MouseButton.RightButton},
        {},
    ):
        if not options:
            field.setReadOnly(True)
        _mouse(field, _PRESS, start, **options)
        _mouse(field, _MOVE, start + qt.QPoint(0, -15), **options)
        _mouse(field, _RELEASE, start + qt.QPoint(0, -15), **options)
    assert not events


def test_invalid_registration_keeps_previous_fields(panel):
    """重複した文字部分や対象外の欄は登録せず、有効な登録を保持する。"""
    fields, drag, events = panel
    field = fields["integer", "step"]
    owner = field.window()
    with pytest.raises(ValueError):
        FieldSelectionDrag(owner, threshold=0)
    with pytest.raises(TypeError):
        FieldSelectionDrag(owner, horizontal_ratio=True)
    with pytest.raises(ValueError):
        drag.set_fields({"spin": field, "line": field.lineEdit()})
    with pytest.raises(TypeError):
        drag.set_fields({"bool": qt.QCheckBox(owner)})
    with pytest.raises(ValueError):
        drag.set_fields({"external": qt.QLineEdit()})
    line = field.lineEdit()
    point = line.mapToGlobal(line.rect().center())
    _mouse(line, _PRESS, point)
    _mouse(line, _RELEASE, point + qt.QPoint(0, 10))
    assert events[0] == (("integer", "step"), point)
