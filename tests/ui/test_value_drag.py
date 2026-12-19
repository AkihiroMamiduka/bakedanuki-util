# coding: utf-8
"""属性名の選択・値編集の振り分けと、型ごとのドラッグ通知を検証する。"""

from collections.abc import Iterator

import pytest

from bd_util.ui import (
    AttributeNameLabel,
    AttributeRowSelection,
    BoolComboBox,
    BoolViewModel,
    FloatValueStepSpinBox,
    FloatViewModel,
    ValueDrag,
    qt,
)

_PRESS = qt.QEvent.Type.MouseButtonPress
_MOVE = qt.QEvent.Type.MouseMove
_RELEASE = qt.QEvent.Type.MouseButtonRelease
_LEFT = qt.Qt.MouseButton.LeftButton
_MIDDLE = qt.Qt.MouseButton.MiddleButton
_NONE = qt.Qt.MouseButton.NoButton
_CTRL = qt.Qt.KeyboardModifier.ControlModifier
_SHIFT = qt.Qt.KeyboardModifier.ShiftModifier


class _Panel(qt.QWidget):
    """数値、真偽値、列挙値の名前欄で選択と編集を併用する一覧。"""

    def __init__(self) -> None:
        """行選択の後に値編集を登録し、開始から終了までの通知順を記録する。"""
        super().__init__()
        self.size = FloatValueStepSpinBox(FloatViewModel(3.0, self), self)
        self.count = qt.QSpinBox(self)
        self.style = qt.QComboBox(self)
        for name, value in (("Line", 0), ("Fill", 2), ("Both", 5)):
            self.style.addItem(name, value)
        self.style.setCurrentIndex(1)
        fields = {
            "size": self.size.spin_box,
            "count": self.count,
            "style": self.style,
            "show": qt.QCheckBox(self),
            "toggle": BoolComboBox(BoolViewModel(False, self), parent=self),
        }
        self.labels = {name: AttributeNameLabel(name, self) for name in fields}
        layout = qt.QtWidgets.QGridLayout(self)
        for index, (name, field) in enumerate(fields.items()):
            layout.addWidget(self.labels[name], index, 0)
            layout.addWidget(self.size if name == "size" else field, index, 1)

        self.selection = AttributeRowSelection(self)
        self.selection.set_rows(self.labels)
        self.drag = ValueDrag(self)
        self.drag.set_rows(
            {
                name: (self.labels[name], field)
                for name, field in fields.items()
            }
        )
        self.events: list[object] = []
        self.drag.started.connect(self._started)
        self.drag.steps_changed.connect(self.events.append)
        self.drag.bool_changed.connect(self.events.append)
        self.drag.factor_changed.connect(self.events.append)
        self.drag.finished.connect(lambda: self.events.append("finish"))
        self.drag.cancelled.connect(lambda: self.events.append("cancel"))

    def _started(self, key: object, mode: str) -> None:
        """操作元と編集の種類を一組で記録する。"""
        self.events.append((key, mode))


@pytest.fixture
def panel(qt_application: qt.QApplication) -> Iterator[_Panel]:
    """フォーカスを移せる状態で表示し、失敗時もドラッグの監視を解除する。"""
    widget = _Panel()
    widget.show()
    widget.activateWindow()
    qt_application.processEvents()
    try:
        yield widget
    finally:
        widget.drag.cancel()
        widget.close()
        widget.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _mouse(
    origin: qt.QWidget,
    kind: qt.QEvent.Type,
    dx: int = 0,
    dy: int = 0,
    *,
    button: qt.Qt.MouseButton = _LEFT,
    mod: qt.Qt.KeyboardModifier = qt.Qt.KeyboardModifier.NoModifier,
) -> None:
    """押下元の中央からの移動量を論理ピクセルで指定する。"""
    point = origin.rect().center() + qt.QPoint(dx, dy)
    event = qt.QtGui.QMouseEvent(
        kind,
        qt.QPointF(point),
        qt.QPointF(origin.mapToGlobal(point)),
        _NONE if kind == _MOVE else button,
        _NONE if kind == _RELEASE else button,
        mod,
    )
    qt.QApplication.sendEvent(origin, event)


def _indicator() -> str:
    """カーソルに追従する表示中のラベルから現在の操作内容を読む。"""
    return next(
        widget.text()
        for widget in qt.QApplication.topLevelWidgets()
        if isinstance(widget, qt.QLabel)
        and widget.objectName() == "bdValueDragIndicator"
        and widget.isVisible()
    )


def test_pending_click_and_vertical_lock(panel: _Panel) -> None:
    """小さな手ブレは解放時にクリックとし、縦判定後は横に動いても範囲選択する。"""
    panel.selection.select_for_menu("show")
    label = panel.labels["size"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 5)
    assert not panel.drag.is_active
    assert panel.selection.selected_names() == ("show",)
    _mouse(label, _RELEASE, 5)
    assert panel.selection.selected_names() == ("size",)

    # 横移動が縦移動の1.5倍未満なら、横に大きく逸れても選択を続ける
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 6, 5)
    dy = panel.labels["style"].y() - label.y()
    _mouse(label, _MOVE, 200, dy)
    _mouse(label, _RELEASE, 200, dy)
    assert panel.selection.selected_names() == ("size", "count", "style")
    assert not panel.events


def test_first_vertical_move_reaches_selection(panel: _Panel) -> None:
    """縦判定を確定した移動そのものも選択処理へ渡し、次の移動を待たない。"""
    label = panel.labels["size"]
    dy = panel.labels["style"].y() - label.y()
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 0, dy)
    assert panel.selection.selected_names() == ("size", "count", "style")
    _mouse(label, _RELEASE, 0, dy)
    assert not panel.events


def test_invalid_drag_settings_and_fields(panel: _Panel) -> None:
    """不正な感度や非対応の値欄では開始せず、登録済みの対象を維持する。"""
    with pytest.raises(ValueError):
        ValueDrag(panel, threshold=0)
    with pytest.raises(ValueError):
        ValueDrag(panel, pixels_per_step=float("inf"))
    with pytest.raises(TypeError):
        ValueDrag(panel, horizontal_ratio=True)
    label = panel.labels["size"]
    with pytest.raises(TypeError):
        panel.drag.set_rows({"title": (label, qt.QLineEdit(panel))})
    _mouse(label, _PRESS)
    _mouse(label, _RELEASE, 10)
    assert panel.events == [("size", "step"), 1, "finish"]


@pytest.mark.parametrize(
    ("modifier", "expected"),
    [(_CTRL, ("size", "style")), (_SHIFT, ("size", "count", "style"))],
)
def test_modifier_at_press_forces_selection(
    panel: _Panel, modifier: qt.Qt.KeyboardModifier, expected: tuple[str, ...]
) -> None:
    """押下時のCtrl・Shiftで選択し、修飾キーを離しても値編集へ移らない。"""
    panel.selection.select_for_menu("size")
    label = panel.labels["style"]
    _mouse(label, _PRESS, mod=modifier)
    _mouse(label, _MOVE, 50)
    _mouse(label, _RELEASE, 50)
    assert panel.selection.selected_names() == expected
    assert not panel.events


@pytest.mark.parametrize("name", ["size", "count"])
def test_step_lock_and_preserve_selection(panel: _Panel, name: str) -> None:
    """選択内外どちらからも横判定までの距離を含め、選択を一度も変更しない。"""
    panel.selection.select_for_menu("size")
    other = panel.labels["style"]
    _mouse(other, _PRESS, mod=_CTRL)
    _mouse(other, _RELEASE, mod=_CTRL)
    changes: list[tuple[str, ...]] = []
    panel.selection.selection_changed.connect(
        lambda: changes.append(panel.selection.selected_names())
    )

    # しきい値と方向比の境界で横に確定し、その後の縦移動を無視する
    label = panel.labels[name]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 6, 4)
    assert panel.drag.is_active
    _mouse(label, _MOVE, 9, 90)
    assert panel.events == [(name, "step")]
    _mouse(label, _MOVE, 10, 90)
    _mouse(label, _MOVE, 39)
    assert _indicator() == "+3 Step"
    _mouse(label, _MOVE, 30)
    _mouse(label, _MOVE, -9)
    _mouse(label, _RELEASE, -19)
    assert panel.events == [(name, "step"), 1, 3, 0, -1, "finish"]
    assert not panel.drag.is_active
    assert not changes
    assert panel.selection.selected_names() == ("size", "style")


def test_commit_before_drag_and_shift_sensitivity(panel: _Panel) -> None:
    """入力中の演算を開始前に確定し、Shift変更後の移動分だけ感度を変える。"""
    spin = panel.size.spin_box
    spin.setArithmeticEnabled(True)
    spin.setFocus()
    qt.QApplication.processEvents()
    spin.selectAll()
    spin.lineEdit().insert("+=1")
    start: list[float] = []
    panel.drag.started.connect(lambda _key, _mode: start.append(spin.value()))
    label = panel.labels["count"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    assert start == [4.0]
    _mouse(label, _MOVE, 10, mod=_SHIFT)
    _mouse(label, _MOVE, 109, mod=_SHIFT)
    _mouse(label, _MOVE, 110, mod=_SHIFT)
    _mouse(label, _RELEASE, 100)
    assert panel.events == [("count", "step"), 1, 2, 1, "finish"]


@pytest.mark.parametrize("sign", [1, -1])
def test_fine_step_boundary(panel: _Panel, sign: int) -> None:
    """通常で1.4段動かし、微調整で0.4段戻した位置を正確に1段とする。"""
    label = panel.labels["size"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 14 * sign)
    _mouse(label, _MOVE, -26 * sign, mod=_SHIFT)
    assert panel.events == [("size", "step"), sign]
    _mouse(label, _RELEASE, -27 * sign, mod=_SHIFT)
    assert panel.events[-2:] == [0, "finish"]


def test_release_only_and_custom_thresholds(panel: _Panel) -> None:
    """移動通知が途中で届かなくても解放位置と指定した感度で判定する。"""
    panel.drag.set_rows({})
    drag = ValueDrag(panel, threshold=8, horizontal_ratio=2, pixels_per_step=4)
    label = panel.labels["count"]
    drag.set_rows({"count": (label, panel.count)})
    steps: list[int] = []
    drag.steps_changed.connect(steps.append)
    _mouse(label, _PRESS)
    _mouse(label, _RELEASE, 7)
    _mouse(label, _PRESS)
    _mouse(label, _RELEASE, 8, 5)
    _mouse(label, _PRESS)
    _mouse(label, _RELEASE, 8, 4)
    assert steps == [2]
    assert drag.mode is None


def test_cancel_pending_and_during_start(panel: _Panel) -> None:
    """判定前の取消は無通知とし、開始通知先が中断した操作に更新や確定を送らない。"""
    label = panel.labels["count"]
    panel.selection.select_for_menu("style")
    _mouse(label, _PRESS)
    panel.drag.cancel()
    _mouse(label, _RELEASE)
    assert panel.selection.selected_names() == ("style",)
    assert not panel.events

    panel.drag.started.connect(panel.drag.cancel)
    _mouse(label, _PRESS)
    _mouse(label, _RELEASE, 10)
    assert panel.events == [("count", "step"), "cancel"]
    assert panel.drag.mode is None


@pytest.mark.parametrize("name", ["show", "toggle"])
def test_bool_threshold_and_restore(panel: _Panel, name: str) -> None:
    """チェックと真偽値コンボはShiftに関係なく左右10pxで切り替え、中央で戻す。"""
    label = panel.labels[name]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, -9)
    _mouse(label, _MOVE, -10, mod=_SHIFT)
    assert _indicator() == "OFF"
    _mouse(label, _MOVE, -30)
    _mouse(label, _MOVE, -9)
    _mouse(label, _MOVE, 10, mod=_SHIFT)
    assert _indicator() == "ON"
    _mouse(label, _RELEASE, 9)
    assert panel.events == [(name, "bool"), False, None, True, None, "finish"]


def test_enum_indicator_clips_only_preview(panel: _Panel) -> None:
    """飛び番の列挙値を表示順で辿り、代表行の端を越えた段数も他行へ伝える。"""
    label = panel.labels["style"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    assert _indicator() == "Both"

    # 利用側が代表行へ即時反映しても基準は押下時の項目を使う
    panel.style.setCurrentIndex(2)
    _mouse(label, _MOVE, 210, mod=_SHIFT)
    assert _indicator() == "Both"
    _mouse(label, _MOVE, 180)
    assert _indicator() == "Fill"
    _mouse(label, _MOVE, 140)
    assert _indicator() == "Line"
    _mouse(label, _RELEASE, 140)
    assert panel.events == [("style", "enum"), 1, 3, 0, -4, "finish"]


def test_enum_without_start_index(panel: _Panel) -> None:
    """表示順の起点がない未定義値は編集せず、属性名の選択を維持する。"""
    panel.style.setCurrentIndex(-1)
    label = panel.labels["style"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    _mouse(label, _RELEASE, 10)
    assert panel.selection.selected_names() == ("style",)
    assert not panel.events


def test_multiply_numeric_label_only(panel: _Panel) -> None:
    """値欄や非数値行は中ドラッグを奪わず、数値名だけが倍率を通知する。"""
    for origin in (
        panel.size.spin_box,
        panel.size.spin_box.lineEdit(),
        panel.labels["style"],
        panel.labels["show"],
    ):
        _mouse(origin, _PRESS, button=_MIDDLE)
        _mouse(origin, _MOVE, 150, button=_MIDDLE)
        _mouse(origin, _RELEASE, 150, button=_MIDDLE)
    assert not panel.events

    label = panel.labels["size"]
    _mouse(label, _PRESS, button=_MIDDLE)
    _mouse(label, _MOVE, 150, button=_MIDDLE)
    assert _indicator() == "×2.000"
    _mouse(label, _RELEASE, -1350, button=_MIDDLE, mod=_SHIFT)
    assert panel.events == [("size", "multiply"), 2.0, 1.0, "finish"]


def test_read_only_fields_and_left_text_drag(panel: _Panel) -> None:
    """文字選択や読取専用・無効な値欄の名前から編集を開始しない。"""
    panel.count.setReadOnly(True)
    panel.style.setEnabled(False)
    for origin in (
        panel.size.spin_box.lineEdit(),
        panel.labels["count"],
        panel.labels["style"],
    ):
        _mouse(origin, _PRESS)
        _mouse(origin, _MOVE, 30)
        _mouse(origin, _RELEASE, 30)
    assert not panel.events


@pytest.mark.parametrize("reason", ["esc", "disable", "rebind"])
def test_cancel_and_rebind(panel: _Panel, reason: str) -> None:
    """中断後の解放を無視し、行の差し替え後は新しい操作元だけを通知する。"""
    label = panel.labels["size"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 20)
    if reason == "esc":
        event = qt.QtGui.QKeyEvent(
            qt.QEvent.Type.KeyPress,
            qt.Qt.Key.Key_Escape,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(panel.count, event)
    elif reason == "disable":
        panel.size.spin_box.setEnabled(False)
    else:
        panel.drag.set_rows({})
    assert not panel.drag.is_active
    panel.drag.cancel()
    _mouse(label, _RELEASE, 30)
    assert panel.events == [("size", "step"), 2, "cancel"]

    panel.size.spin_box.setEnabled(True)
    panel.drag.set_rows({"width": (label, panel.size.spin_box)})
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    _mouse(label, _RELEASE, 10)
    assert panel.events[3:] == [("width", "step"), 1, "finish"]
