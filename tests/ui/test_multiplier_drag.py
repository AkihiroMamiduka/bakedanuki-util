# coding: utf-8
"""属性名と数値欄での中ドラッグ、倍率表示、確定と中断を検証する。"""

from collections.abc import Iterator
from math import isfinite

import pytest

from bd_util.ui import (
    AttributeNameLabel,
    AttributeRowSelection,
    FloatValueStepSpinBox,
    FloatViewModel,
    IntSliderSpinBox,
    IntViewModel,
    MultiplierDrag,
    qt,
)

_PRESS = qt.QEvent.Type.MouseButtonPress
_MOVE = qt.QEvent.Type.MouseMove
_RELEASE = qt.QEvent.Type.MouseButtonRelease
_LEFT = qt.Qt.MouseButton.LeftButton
_MIDDLE = qt.Qt.MouseButton.MiddleButton
_NONE = qt.Qt.MouseButton.NoButton
_INDEX = ("node", "index")


class _Panel(qt.QWidget):
    """属性名の左ドラッグ選択と、値・Step・Sliderを持つ二行を表示する。"""

    def __init__(self) -> None:
        """小数と整数の値欄だけを倍率入力に登録し、通知順を記録する。"""
        super().__init__()
        self.size_label = AttributeNameLabel("Size", self)
        self.index_label = AttributeNameLabel("Index", self)
        self.size_field = FloatValueStepSpinBox(
            FloatViewModel(3.0, self), self
        )
        self.index_field = IntSliderSpinBox(
            IntViewModel(4, self), self, minimum=0, maximum=10
        )
        layout = qt.QtWidgets.QGridLayout(self)
        layout.addWidget(self.size_label, 0, 0)
        layout.addWidget(self.size_field, 0, 1)
        layout.addWidget(self.index_label, 1, 0)
        layout.addWidget(self.index_field, 1, 1)
        self.selection = AttributeRowSelection(self)
        self.selection.set_rows(
            {"size": self.size_label, "index": self.index_label}
        )
        self.drag = MultiplierDrag(self)
        self.drag.set_rows(
            {
                "size": (self.size_label, self.size_field.spin_box),
                _INDEX: (self.index_label, self.index_field.spin_box),
            }
        )
        self.events: list[object] = []
        self.drag.started.connect(self.events.append)
        self.drag.factor_changed.connect(self.events.append)
        self.drag.finished.connect(lambda: self.events.append("finish"))
        self.drag.cancelled.connect(lambda: self.events.append("cancel"))


@pytest.fixture
def panel(qt_application: qt.QApplication) -> Iterator[_Panel]:
    """操作対象を表示し、失敗時にもアプリケーションのイベント監視を外す。"""
    widget = _Panel()
    widget.show()
    widget.activateWindow()
    qt_application.processEvents()
    try:
        yield widget
    finally:
        if qt.isValid(widget.drag):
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
    shift: bool = False,
    button: qt.Qt.MouseButton = _MIDDLE,
) -> None:
    """押下元の中央から指定した論理ピクセルだけ離れた座標を送る。"""
    point = origin.rect().center() + qt.QPoint(dx, dy)
    mod = qt.Qt.KeyboardModifier
    event = qt.QtGui.QMouseEvent(
        kind,
        qt.QPointF(point),
        qt.QPointF(origin.mapToGlobal(point)),
        _NONE if kind == _MOVE else button,
        _NONE if kind == _RELEASE else button,
        mod.ShiftModifier if shift else mod.NoModifier,
    )
    qt.QApplication.sendEvent(origin, event)


@pytest.mark.parametrize("source", ["label", "spin", "line"])
def test_factor_from_start_and_release(panel: _Panel, source: str) -> None:
    """縦移動や同じ倍率の再通知を避け、開始位置への復帰と最終座標を伝える。"""
    origin: qt.QWidget = panel.size_label
    if source == "spin":
        origin = panel.size_field.spin_box
    elif source == "line":
        line = panel.index_field.spin_box.findChild(qt.QLineEdit)
        assert isinstance(line, qt.QLineEdit)
        origin = line
    _mouse(origin, _PRESS)
    assert panel.drag.is_active
    _mouse(origin, _MOVE, 0, 50)
    _mouse(origin, _MOVE, 150)
    _mouse(origin, _MOVE, 150, -50)
    _mouse(origin, _MOVE, -150)
    _mouse(origin, _MOVE, 0)
    _mouse(origin, _RELEASE, 300)
    name = _INDEX if source == "line" else "size"
    assert panel.events == [name, 2.0, 0.5, 1.0, 4.0, "finish"]
    assert not panel.drag.is_active
    assert panel.size_field.spin_box.value() == 3.0
    assert panel.index_field.spin_box.value() == 4


def test_shift_only_changes_subsequent_motion(panel: _Panel) -> None:
    """途中で微調整を有効・無効にしても既に移動した分の倍率は保つ。"""
    label = panel.size_label
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 150)
    _mouse(label, _MOVE, 150, shift=True)
    _mouse(label, _MOVE, 1650, shift=True)
    _mouse(label, _RELEASE, 1500)
    assert panel.events == ["size", 2.0, 4.0, 2.0, "finish"]


def test_large_motion_keeps_positive_finite_factor(panel: _Panel) -> None:
    """大きな移動で指数の表現範囲を越えても、正の有限値だけを通知する。"""
    values: list[float] = []
    panel.drag.factor_changed.connect(values.append)
    _mouse(panel.size_label, _PRESS)
    _mouse(panel.size_label, _MOVE, 160000)
    _mouse(panel.size_label, _MOVE, -170000)
    _mouse(panel.size_label, _RELEASE)
    big, small, restored = values
    assert isfinite(big) and big > 1
    assert 0 < small < 1
    assert restored == 1


def test_indicator_uses_range_for_one_drag(panel: _Panel) -> None:
    """開始時に指定した範囲を表示にも適用し、次の操作には持ち越さない。"""

    def limit_size(name: object) -> None:
        """サイズだけに共通の上下限を設定する。"""
        if name == "size":
            panel.drag.set_factor_range(minimum=0.75, maximum=1.25)

    panel.drag.started.connect(limit_size)
    label = panel.size_label
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 150)
    _mouse(label, _MOVE, 300)
    qt.QApplication.processEvents()
    indicator = next(
        widget
        for widget in qt.QApplication.topLevelWidgets()
        if widget.objectName() == "bdMultiplierDragIndicator"
        and widget.isVisible()
    )
    assert isinstance(indicator, qt.QLabel)
    assert indicator.text() == "×1.250"
    _mouse(label, _RELEASE, -150)
    assert not qt.isValid(indicator) or not indicator.isVisible()
    _mouse(panel.index_label, _PRESS)
    _mouse(panel.index_label, _RELEASE, 150)
    assert panel.events == [
        "size",
        1.25,
        0.75,
        "finish",
        _INDEX,
        2.0,
        "finish",
    ]


@pytest.mark.parametrize(
    "reason",
    ["esc", "hide", "disable", "readonly", "clear", "lost", "deactivate"],
)
def test_cancel_once_even_after_release(panel: _Panel, reason: str) -> None:
    """別部品でのEscや操作対象の消失後には、遅れて届く解放を確定しない。"""
    label = panel.size_label
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 150)
    if reason == "esc":
        shortcut = qt.QtGui.QKeyEvent(
            qt.QEvent.Type.ShortcutOverride,
            qt.Qt.Key.Key_Escape,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(panel.index_field.spin_box, shortcut)
        assert shortcut.isAccepted() and panel.drag.is_active
        key = qt.QtGui.QKeyEvent(
            qt.QEvent.Type.KeyPress,
            qt.Qt.Key.Key_Escape,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(panel.index_field.spin_box, key)
        assert key.isAccepted()
    elif reason == "hide":
        label.hide()
    elif reason == "disable":
        label.setEnabled(False)
    elif reason == "readonly":
        panel.size_field.spin_box.setReadOnly(True)
    elif reason == "clear":
        panel.drag.set_rows({})
    elif reason == "lost":
        _mouse(label, _MOVE, 200, button=_NONE)
    else:
        qt.QApplication.sendEvent(
            panel, qt.QEvent(qt.QEvent.Type.WindowDeactivate)
        )
    assert not panel.drag.is_active
    panel.drag.cancel()
    _mouse(label, _RELEASE, 200)
    assert panel.events == ["size", 2.0, "cancel"]


def test_cancel_from_update_does_not_commit(panel: _Panel) -> None:
    """解放位置の通知中に利用側が中止した場合も終了通知は一度だけ送る。"""
    panel.drag.factor_changed.connect(lambda _factor: panel.drag.cancel())
    _mouse(panel.size_label, _PRESS)
    _mouse(panel.size_label, _RELEASE, 150)
    assert panel.events == ["size", 2.0, "cancel"]
    assert not panel.drag.is_active


def test_drag_commits_pending_input_before_snapshot(panel: _Panel) -> None:
    """入力中の演算を先に確定し、利用側で開始値からの再計算と復元ができる。"""
    spin = panel.size_field.spin_box
    spin.setArithmeticEnabled(True)
    spin.setFocus()
    qt.QApplication.processEvents()
    spin.selectAll()
    spin.lineEdit().insert("+=1")
    initial: list[float] = []
    panel.drag.started.connect(lambda _name: initial.append(spin.value()))
    panel.drag.factor_changed.connect(lambda f: spin.setValue(initial[0] * f))
    panel.drag.cancelled.connect(lambda: spin.setValue(initial[0]))
    _mouse(spin, _PRESS)
    assert initial == [4.0]
    _mouse(spin, _MOVE, 150)
    assert spin.value() == 8.0
    _mouse(spin, _MOVE, -150)
    assert spin.value() == 2.0
    panel.drag.cancel()
    assert spin.value() == 4.0


def test_registration_and_sensitivity(panel: _Panel) -> None:
    """通常の数値欄にも任意の感度で後付けでき、読取専用では開始しない。"""
    label = qt.QLabel("Width", panel)
    spin = qt.QDoubleSpinBox(panel)
    label.show()
    spin.show()
    drag = MultiplierDrag(
        panel, pixels_per_doubling=30, fine_pixels_per_doubling=90
    )
    factors: list[float] = []
    drag.factor_changed.connect(factors.append)
    _mouse(label, _PRESS)
    _mouse(label, _RELEASE, 30)
    assert not factors
    drag.set_rows({"width": (label, spin)})
    spin.setReadOnly(True)
    _mouse(label, _PRESS)
    assert not drag.is_active
    spin.setReadOnly(False)
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 30)
    _mouse(label, _RELEASE, -60, shift=True)
    assert factors == [2.0, 1.0]
    _mouse(spin, _PRESS)
    _mouse(spin, _RELEASE)
    assert factors == [2.0, 1.0]


def test_invalid_range_and_duplicate_rows(panel: _Panel) -> None:
    """不正な感度・登録・範囲を拒否し、現在の登録と有効な制限を保つ。"""
    with pytest.raises(ValueError):
        MultiplierDrag(panel, pixels_per_doubling=0)
    with pytest.raises(ValueError):
        MultiplierDrag(panel, fine_pixels_per_doubling=float("inf"))
    with pytest.raises(RuntimeError):
        panel.drag.set_factor_range(maximum=2.0)
    row = (panel.size_label, panel.size_field.spin_box)
    with pytest.raises(ValueError):
        panel.drag.set_rows({"a": row, "b": row})
    _mouse(panel.size_label, _PRESS)
    panel.drag.set_factor_range(maximum=1.5)
    with pytest.raises(ValueError):
        panel.drag.set_factor_range(minimum=0)
    with pytest.raises(ValueError):
        panel.drag.set_factor_range(maximum=0.5)
    _mouse(panel.size_label, _RELEASE, 150)
    assert panel.events == ["size", 1.5, "finish"]


def test_dispose_during_drag(panel: _Panel) -> None:
    """操作中の部品を破棄しても倍率表示とアプリケーション監視を残さない。"""
    _mouse(panel.size_label, _PRESS)
    panel.drag.deleteLater()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    _mouse(panel.size_label, _RELEASE, 150)
    assert panel.events == ["size", "cancel"]
    assert not any(
        item.objectName() == "bdMultiplierDragIndicator" and item.isVisible()
        for item in qt.QApplication.topLevelWidgets()
    )


def test_selection_step_slider_and_detach(panel: _Panel) -> None:
    """名前の左ドラッグ、Step欄とSliderの中ボタン、登録解除後の通常操作を保つ。"""
    label = panel.size_label
    dy = panel.index_label.y() - label.y()
    _mouse(label, _PRESS, button=_LEFT)
    _mouse(label, _MOVE, 0, dy, button=_LEFT)
    _mouse(label, _RELEASE, 0, dy, button=_LEFT)
    assert panel.selection.selected_names() == ("size", "index")

    slider = panel.index_field.slider
    edits: list[str] = []
    slider.editStarted.connect(lambda: edits.append("start"))
    slider.editFinished.connect(lambda: edits.append("end"))
    for field in (panel.size_field.step_spin_box, slider):
        _mouse(field, _PRESS)
        _mouse(field, _RELEASE)
    assert edits == ["start", "end"]
    panel.drag.set_rows({})
    _mouse(label, _PRESS)
    _mouse(label, _RELEASE, 150)
    assert not panel.events
