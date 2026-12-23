# coding: utf-8
"""属性名の選択・値編集の振り分けと、型ごとのドラッグ通知を検証する。"""

from collections.abc import Callable, Iterator
from functools import partial
from time import sleep
from typing import TypeVar, cast

import pytest

from bd_util._sample.maya.ui import value_ladder
from bd_util.py.value_ladder import float_steps, int_steps
from bd_util.ui import (
    AttributeNameLabel,
    AttributeRowSelection,
    BoolComboBox,
    BoolViewModel,
    FloatValueStepSpinBox,
    FloatPresentation,
    FloatViewModel,
    IntValueStepSpinBox,
    ValueDrag,
    ValueDragField,
    ValueLadder,
    qt,
)
from bd_util.ui._drag import DragAxisLock, DragDirection

_PRESS = qt.QEvent.Type.MouseButtonPress
_MOVE = qt.QEvent.Type.MouseMove
_RELEASE = qt.QEvent.Type.MouseButtonRelease
_LEFT = qt.Qt.MouseButton.LeftButton
_MIDDLE = qt.Qt.MouseButton.MiddleButton
_NONE = qt.Qt.MouseButton.NoButton
_CTRL = qt.Qt.KeyboardModifier.ControlModifier
_SHIFT = qt.Qt.KeyboardModifier.ShiftModifier
_Widget = TypeVar("_Widget", bound=qt.QWidget)


class _Panel(qt.QWidget):
    """数値、真偽値、列挙値の名前欄で選択と編集を併用する一覧。"""

    def __init__(self) -> None:
        """行選択の後に値編集を登録し、開始から終了までの通知順を記録する。"""
        super().__init__()
        self.size_editor = FloatValueStepSpinBox(
            FloatViewModel(3.0, self), self
        )
        self.count = qt.QSpinBox(self)
        self.style_field = qt.QComboBox(self)
        for name, value in (("Line", 0), ("Fill", 2), ("Both", 5)):
            self.style_field.addItem(name, value)
        self.style_field.setCurrentIndex(1)
        fields = {
            "size": self.size_editor.spin_box,
            "count": self.count,
            "style": self.style_field,
            "show": qt.QCheckBox(self),
            "toggle": BoolComboBox(BoolViewModel(False, self), parent=self),
        }
        self.labels = {name: AttributeNameLabel(name, self) for name in fields}
        layout = qt.QtWidgets.QGridLayout(self)
        for index, (name, field) in enumerate(fields.items()):
            layout.addWidget(self.labels[name], index, 0)
            layout.addWidget(
                self.size_editor if name == "size" else field, index, 1
            )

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
    device: qt.QtGui.QPointingDevice | None = None,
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
        device or qt.QtGui.QPointingDevice.primaryPointingDevice(),
    )
    if device is not None:
        assert event.pointerType() == device.pointerType()
    qt.QApplication.sendEvent(origin, event)


def _pause() -> None:
    """カーソルを止めたまま方向ロックの解除までイベントを処理する。"""
    loop = qt.QtCore.QEventLoop()
    timer = qt.QTimer()
    timer.setSingleShot(True)
    timer.setTimerType(qt.Qt.TimerType.PreciseTimer)
    timer.timeout.connect(loop.quit)
    timer.start(225)
    loop.exec()


def _indicator() -> str:
    """カーソルに追従する表示中のラベルから現在の操作内容を読む。"""
    return next(
        widget.text()
        for widget in qt.QApplication.topLevelWidgets()
        if isinstance(widget, qt.QLabel)
        and widget.objectName() == "bdValueDragIndicator"
        and widget.isVisible()
    )


def _center_label(panel: qt.QWidget, label: qt.QWidget) -> None:
    """画面端の位置補正が働かないように押下元を中央に置く。"""
    origin = label.mapToGlobal(label.rect().center())
    center = panel.screen().availableGeometry().center()
    panel.move(panel.pos() + center - origin)


@pytest.fixture
def ladder_panel(panel: _Panel) -> _Panel:
    """画面中央のStep欄付きの行だけ、開始通知でラダーを有効にする。"""
    _center_label(panel, panel.labels["size"])
    panel.size_editor.setSingleStep(1.0)

    def start(key: str, mode: str) -> None:
        """加算は2行の刻み、乗算は全行に共通の制限を指定する。"""
        if key != "size":
            return
        if mode == "step":
            panel.drag.set_step_ladders(
                float_steps(panel.size_editor.singleStep()), float_steps(0.06)
            )
        elif mode == "multiply":
            panel.drag.enable_multiplier_ladder()
            panel.drag.set_factor_range(minimum=0.25, maximum=25.0)

    panel.drag.started.connect(start)
    panel.drag.deltas_changed.connect(panel.events.append)
    return panel


def _children(panel: qt.QWidget, kind: type[_Widget]) -> list[_Widget]:
    """Qtの子検索で指定した部品型を検証側でも保持する。"""
    find = cast(
        Callable[[type[_Widget]], list[_Widget]],
        getattr(panel, "findChildren"),
    )
    return find(kind)


def _ladder(panel: qt.QWidget) -> ValueLadder:
    """通常の操作量ラベルと重複せず、表示中の小窓が1つだけあることを確認する。"""
    assert not any(
        label.isVisible()
        for label in _children(panel, qt.QLabel)
        if label.objectName() == "bdValueDragIndicator"
    )
    (popup,) = _children(panel, ValueLadder)
    assert popup.isVisible()
    return popup


@pytest.mark.parametrize("button", [_LEFT, _MIDDLE])
def test_ladder_uses_label_left(
    ladder_panel: _Panel, button: qt.Qt.MouseButton
) -> None:
    """押した位置が違っても、名前欄の左から同じ間隔を空けて固定する。"""
    label = ladder_panel.labels["size"]
    left = label.mapToGlobal(qt.QPoint()).x()
    for offset in (-label.width() // 3, label.width() // 3):
        _mouse(label, _PRESS, offset, button=button)
        _mouse(label, _MOVE, offset + 6, button=button)
        popup = _ladder(ladder_panel)
        initial = popup.geometry()
        assert initial.x() + initial.width() == left - 6
        _mouse(label, _MOVE, offset + 100, -72, button=button)
        assert popup.geometry() == initial
        _mouse(label, _RELEASE, offset + 100, -72, button=button)


def test_axis_stop_radius(
    panel: _Panel, monkeypatch: pytest.MonkeyPatch
) -> None:
    """3px以内は待ち時間を延ばさず、少しずつ動く場合も起点から4pxで測り直す。"""
    lock = DragAxisLock(panel, DragDirection(6, 1.5))
    timer = lock.findChild(qt.QTimer)
    assert isinstance(timer, qt.QTimer)
    starts: list[int] = []
    monkeypatch.setattr(timer, "start", starts.append)
    lock.begin(qt.QPoint())
    assert lock.move(qt.QPoint(0, 6)) == 0
    assert lock.axis == "vertical"
    for x in (1, 2, 3):
        assert lock.move(qt.QPoint(x, 6)) == 0
    assert starts == [200]
    assert lock.move(qt.QPoint(4, 6)) == 0
    assert starts == [200, 200]
    lock.finish()
    assert lock.axis is None


@pytest.mark.parametrize("pen", [False, True], ids=["mouse", "pen"])
@pytest.mark.parametrize("button", [_LEFT, _MIDDLE])
def test_ladder_lock_and_resume(
    ladder_panel: _Panel, button: qt.Qt.MouseButton, pen: bool
) -> None:
    """マウスとペンの合成入力で、方向固定中の追従と静止後の再判定を確認する。"""
    panel = ladder_panel
    label = panel.labels["size"]
    devices = qt.QtGui.QInputDevice.DeviceType
    pointers = qt.QtGui.QPointingDevice.PointerType
    device = qt.QtGui.QPointingDevice(
        "test",
        1001 if pen else 1002,
        devices.Stylus if pen else devices.Mouse,
        pointers.Pen if pen else pointers.Generic,
        qt.QtGui.QInputDevice.Capability.Position,
        1,
        3,
    )
    send = partial(_mouse, label, button=button, device=device)
    send(_PRESS)
    send(_MOVE, 10)
    popup = _ladder(panel)
    initial = popup.geometry()
    info = popup.info
    origin = label.mapToGlobal(label.rect().center())
    assert info.direction == "horizontal"
    previous = panel.events.copy()
    send(_MOVE, 10, -24)
    assert info.direction == "horizontal"
    assert info.y() == origin.y() - 24 + 14
    assert popup.geometry() == initial
    _pause()
    assert info.direction is None
    assert panel.events == previous

    # 赤線の位置で段を変更せずに横へ再開し、元の刻みや感度を使う
    send(_MOVE, 20, -24)
    if button == _LEFT:
        assert panel.events[-1] == (2.0, 0.12)
    else:
        assert panel.events[-1] == pytest.approx(2 ** (20 / 150))
    _pause()
    previous = panel.events.copy()
    send(_MOVE, 22, -48)
    send(_MOVE, 55, -24)
    assert info.direction == "vertical"
    assert abs(info.geometry().center().x() - (origin.x() + 55)) <= 1
    assert popup.geometry() == initial
    _pause()
    assert info.direction is None
    assert panel.events == previous

    # 再開前の横ずれ35pxを除外し、方向判定までの5pxは残す
    send(_MOVE, 60, -24)
    assert info.direction is None
    assert panel.events == previous
    send(_MOVE, 65, -24)
    assert info.direction == "horizontal"
    if button == _LEFT:
        assert panel.events[-1] == (12.0, 0.72)
    else:
        assert panel.events[-1] == pytest.approx(
            2 ** (20 / 150) * 10 ** (10 / 150)
        )
    send(_RELEASE, 65, -24)
    assert panel.events[-1] == "finish"
    assert info.direction is None
    assert not popup.isVisible() and not info.isVisible()


def test_ladder_overdue_unlock(ladder_panel: _Panel) -> None:
    """解除タイマーの処理が遅れても、静止後に届いた縦移動で加算しない。"""
    label = ladder_panel.labels["size"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    # イベントループを進めず、期限を過ぎてから次の移動を直接渡す
    sleep(0.225)
    _mouse(label, _MOVE, 20, 24)
    assert _ladder(ladder_panel).info.direction == "vertical"
    _mouse(label, _RELEASE, 50, 24)
    assert ladder_panel.events == [("size", "step"), (1.0, 0.06), "finish"]


def test_step_ladder(ladder_panel: _Panel) -> None:
    """横判定までの移動を含め、段移動後だけ新しい刻みで加算する。"""
    panel = ladder_panel
    label = panel.labels["size"]
    panel.selection.select_for_menu("style")
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 5)
    assert not _children(panel, ValueLadder)
    _mouse(label, _MOVE, 6)
    popup = _ladder(panel)
    assert popup.result_text == "0"
    _mouse(label, _MOVE, 10)
    assert panel.events == [("size", "step"), (1.0, 0.06)]

    # 下の段に入った直後の手ブレとShiftの押下では値を変えない
    _pause()
    _mouse(label, _MOVE, 10, 12)
    _mouse(label, _MOVE, 10, 10)
    _pause()
    _mouse(label, _MOVE, 109, 10, mod=_SHIFT)
    assert panel.events == [("size", "step"), (1.0, 0.06)]
    _mouse(label, _MOVE, 110, 10, mod=_SHIFT)
    assert popup.result_text == "+1.1"
    assert panel.size_editor.singleStep() == 1.0

    # 上の段で減算し、境界から3px戻った位置で解放時の横移動を反映する
    _pause()
    _mouse(label, _MOVE, 110, -12)
    _pause()
    _mouse(label, _MOVE, 100, -12)
    _pause()
    _mouse(label, _MOVE, 100, -18)
    _mouse(label, _MOVE, 100, -9)
    _pause()
    _mouse(label, _RELEASE, 90, -9)
    assert panel.events[2:] == [
        (1.1, 0.066),
        (-8.9, -0.534),
        (-9.9, -0.594),
        "finish",
    ]
    assert panel.selection.selected_names() == ("style",)
    assert not popup.isVisible()


def test_multiplier_ladder(ladder_panel: _Panel) -> None:
    """押下時から感度を表示し、上下限を反映した倍率だけを通知する。"""
    panel = ladder_panel
    label = panel.labels["size"]
    _mouse(label, _PRESS, button=_MIDDLE)
    popup = _ladder(panel)
    assert popup.result_text == "×1.000"
    _mouse(label, _MOVE, 150, button=_MIDDLE)
    _pause()
    _mouse(label, _MOVE, 150, -24, button=_MIDDLE)
    assert popup.result_text == "×2.000"
    _pause()
    _mouse(label, _MOVE, 300, -24, button=_MIDDLE)
    _pause()
    _mouse(label, _MOVE, 300, -48, button=_MIDDLE)
    assert popup.result_text == "×20.000"
    _pause()
    _mouse(label, _MOVE, 150, -48, button=_MIDDLE)
    assert popup.result_text == "×0.250"
    _mouse(label, _MOVE, 450, -48, button=_MIDDLE)
    assert popup.result_text == "×25.000"
    _mouse(label, _RELEASE, 450, -48, button=_MIDDLE)
    assert panel.events == [
        ("size", "multiply"),
        2.0,
        20.0,
        0.25,
        25.0,
        "finish",
    ]
    assert not popup.isVisible()


def test_ladder_cancel_and_restart(ladder_panel: _Panel) -> None:
    """Escで小窓を隠し、再利用時は元の段と増減量0から始める。"""
    panel = ladder_panel
    label = panel.labels["size"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 6)
    popup = _ladder(panel)
    _pause()
    _mouse(label, _MOVE, 6, 24)
    _pause()
    _mouse(label, _MOVE, 16, 24)
    event = qt.QtGui.QKeyEvent(
        qt.QEvent.Type.KeyPress,
        qt.Qt.Key.Key_Escape,
        qt.Qt.KeyboardModifier.NoModifier,
    )
    qt.QApplication.sendEvent(label, event)
    _mouse(label, _RELEASE, 16, 24)
    assert not popup.isVisible()
    assert panel.events == [("size", "step"), (0.1, 0.006), "cancel"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 6)
    assert _ladder(panel) is popup
    assert popup.result_text == "0"
    _mouse(label, _RELEASE, 10)
    assert panel.events[3:] == [("size", "step"), (1.0, 0.06), "finish"]


def test_ladder_diagonal_and_fine_movement(ladder_panel: _Panel) -> None:
    """横ロック中は他の段まで斜めに移動しても、同じ刻みと端数で計算する。"""
    panel = ladder_panel
    label = panel.labels["size"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 6)
    _mouse(label, _MOVE, 10, -72)
    _mouse(label, _MOVE, 19, -72)
    _mouse(label, _RELEASE, 29, -72, mod=_SHIFT)
    assert panel.events == [
        ("size", "step"),
        (1.0, 0.06),
        (2.0, 0.12),
        "finish",
    ]


def test_ladder_custom_settings(panel: _Panel) -> None:
    """通常と微調整の感度、段の高さ、設定の順序を両ボタンで照合する。"""
    panel.drag.set_rows({})
    drag = ValueDrag(
        panel,
        pixels_per_step=8,
        fine_pixels_per_step=80,
        pixels_per_doubling=20,
        fine_pixels_per_doubling=200,
    )
    label = panel.labels["size"]
    _center_label(panel, label)
    drag.set_rows({"size": (label, panel.size_editor.spin_box)})

    def start(_key: str, mode: str) -> None:
        """倍率の制限を先に渡し、加算と乗算の高さを同じにする。"""
        if mode == "step":
            drag.set_step_ladders(float_steps(2), row_height=32)
        else:
            drag.set_factor_range(maximum=15.0)
            drag.enable_multiplier_ladder(row_height=32)

    drag.started.connect(start)
    drag.deltas_changed.connect(panel.events.append)
    drag.factor_changed.connect(panel.events.append)
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 8)
    _pause()
    _mouse(label, _MOVE, 8, -16)
    _pause()
    _mouse(label, _RELEASE, 88, -16, mod=_SHIFT)
    assert panel.events == [(2.0,), (22.0,)]
    _mouse(label, _PRESS, button=_MIDDLE)
    _mouse(label, _MOVE, 20, button=_MIDDLE)
    _pause()
    _mouse(label, _MOVE, 20, -16, button=_MIDDLE)
    _pause()
    _mouse(label, _MOVE, 220, -16, button=_MIDDLE, mod=_SHIFT)
    assert _ladder(panel).result_text == "×15.000"
    _mouse(label, _RELEASE, 200, -16, button=_MIDDLE)
    assert panel.events[2:] == [2.0, 15.0, 2.0]


def test_ladder_start_scope(panel: _Panel) -> None:
    """有効化を開始通知内の一度に限り、次の操作は通常の段数通知に戻す。"""
    drag = panel.drag
    label = panel.labels["size"]
    with pytest.raises(RuntimeError):
        drag.set_step_ladders(float_steps(1))
    with pytest.raises(RuntimeError):
        drag.enable_multiplier_ladder()
    with pytest.raises(RuntimeError):
        drag.set_applied_delta(0)

    def start(_key: str, _mode: str) -> None:
        """異なるボタン・型の設定と二重設定を無視せず拒否する。"""
        with pytest.raises(RuntimeError):
            drag.enable_multiplier_ladder()
        with pytest.raises(TypeError):
            drag.set_step_ladders(int_steps(1))
        drag.set_step_ladders(float_steps(1))
        with pytest.raises(RuntimeError):
            drag.set_step_ladders(float_steps(2))

    drag.started.connect(start)
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 6)
    popup = _ladder(panel)
    with pytest.raises(RuntimeError):
        drag.set_step_ladders(float_steps(1))
    _mouse(label, _RELEASE, 6)
    drag.started.disconnect(start)
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    assert not popup.isVisible()
    assert _indicator() == "+1 Step"
    _mouse(label, _RELEASE, 10)
    assert panel.events[-3:] == [("size", "step"), 1, "finish"]


@pytest.mark.parametrize("stage", ["start", "preview", "dispose"])
def test_ladder_interruption(ladder_panel: _Panel, stage: str) -> None:
    """開始・更新通知先での取消や操作部品の破棄で表示と監視を残さない。"""
    panel = ladder_panel
    label = panel.labels["size"]
    if stage == "start":
        panel.drag.started.connect(panel.drag.cancel)
    elif stage == "preview":
        panel.drag.deltas_changed.connect(lambda: panel.drag.set_rows({}))
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    if stage == "dispose":
        panel.drag.deleteLater()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    _mouse(label, _RELEASE, 20)
    assert not any(
        popup.isVisible() for popup in _children(panel, ValueLadder)
    )
    assert panel.events.count("cancel") == 1
    assert "finish" not in panel.events


def test_ladder_selection_and_other_rows(ladder_panel: _Panel) -> None:
    """範囲選択や修飾キー付きの選択、他の行の値編集では小窓を開かない。"""
    panel = ladder_panel
    label = panel.labels["size"]
    dy = panel.labels["style"].y() - label.y()
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 0, dy)
    _mouse(label, _RELEASE, 100, dy)
    assert panel.selection.selected_names() == ("size", "count", "style")
    for mod in (_CTRL, _SHIFT):
        _mouse(label, _PRESS, mod=mod)
        _mouse(label, _MOVE, 20)
        _mouse(label, _RELEASE, 20)
    assert not panel.events

    targets = (("count", "+1 Step"), ("style", "Both"), ("show", "ON"))
    for key, text in targets:
        label = panel.labels[key]
        _mouse(label, _PRESS)
        _mouse(label, _MOVE, 10)
        assert _indicator() == text
        _mouse(label, _RELEASE, 10)
    assert not _children(panel, ValueLadder)


@pytest.mark.parametrize(
    ("key", "step", "expected"),
    [("float", 0.06, 1.186), ("int", 25, 177), ("angle", 20, 120.0)],
)
def test_ladder_sample(
    qt_application: qt.QApplication,
    key: str,
    step: float,
    expected: float,
) -> None:
    """確認用の各行で加算を確定し、倍率の仮反映を取り消して元の値に戻す。"""
    window = value_ladder.show()
    try:
        assert value_ladder.show() is window
        qt_application.processEvents()
        label = window.labels[key]
        field = window.editors[key]
        _center_label(window, label)
        _mouse(label, _PRESS)
        _mouse(label, _MOVE, 30)
        height = _ladder(window).row_rect(0).height()
        _pause()
        _mouse(label, _MOVE, 30, height)
        _pause()
        _mouse(label, _MOVE, 40, height)
        info = _ladder(window).info
        suffix = "°" if key == "angle" else ""
        assert info.current_text == f"{expected:g}{suffix}"
        assert (
            info.result_text
            == {"float": "+0.186", "int": "+77", "angle": "+75°"}[key]
        )
        _mouse(label, _RELEASE, 40, height)
        assert not info.isVisible()
        assert field.spin_box.value() == pytest.approx(expected)
        assert field.singleStep() == step
        _mouse(label, _PRESS, button=_MIDDLE)
        _mouse(label, _MOVE, 0, -height, button=_MIDDLE)
        _pause()
        _mouse(label, _MOVE, 150, -height, button=_MIDDLE)
        assert field.spin_box.value() == pytest.approx(expected * 10)
        assert _ladder(window).result_text == "×10.000"
        assert info.current_text == f"{expected * 10:g}{suffix}"
        window.drag.cancel()
        assert not info.isVisible()
        assert field.spin_box.value() == pytest.approx(expected)
        assert field.singleStep() == step
    finally:
        value_ladder.dispose()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_ladder_applied_delta(qt_application: qt.QApplication) -> None:
    """上限で制限した増分を段変更後も保持し、次の移動で更新する。"""
    window = value_ladder.show()
    try:
        qt_application.processEvents()
        label = window.labels["int"]
        field = window.editors["int"]
        assert isinstance(field, IntValueStepSpinBox)
        _center_label(window, label)
        initial = field.spin_box.maximum() - 5
        field.view_model.set_value_command.execute(initial)
        _mouse(label, _PRESS)
        _mouse(label, _MOVE, 10)
        popup = _ladder(window)
        assert field.spin_box.value() == initial + 5
        assert popup.info.current_text == str(initial + 5)
        assert popup.result_text == "+5"
        _pause()
        _mouse(label, _MOVE, 10, 24)
        assert popup.result_text == "+5"
        assert popup.info.current_text == str(initial + 5)
        _pause()
        _mouse(label, _MOVE, -110, 24)
        assert popup.result_text == "+1"
        assert popup.info.current_text == str(initial + 1)
        assert field.spin_box.value() == initial + 1
        window.drag.cancel()
        assert field.spin_box.value() == initial
    finally:
        value_ladder.dispose()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_ladder_fine_unit(panel: _Panel) -> None:
    """値欄から省いた単位と表示桁未満の増分も、値の反映後に読み取る。"""
    label = panel.labels["size"]
    _center_label(panel, label)
    editor = panel.size_editor
    model = FloatViewModel(
        1.0, panel, presentation=FloatPresentation(scale=10, suffix=" mm")
    )
    editor.set_source(model)
    editor.spin_box.setDecimals(3)
    assert editor.spin_box.suffix() == ""

    def start(_key: str, _mode: str) -> None:
        """最下段の0.00006は値欄では表示できない。"""
        panel.drag.set_step_ladders(float_steps(0.06))

    def apply(deltas: tuple[float, ...]) -> None:
        """入力単位の増分を保存用の値へ換算する。"""
        model.set_value_command.execute(1.0 + deltas[0] / 10)

    panel.drag.started.connect(start)
    panel.drag.deltas_changed.connect(apply)
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 6)
    info = _ladder(panel).info
    assert info.current_text == "10 mm"
    _pause()
    _mouse(label, _MOVE, 6, 72)
    _pause()
    _mouse(label, _MOVE, 16, 72)
    assert editor.spin_box.value() == 10.0
    assert info.current_text == "10.00006 mm"
    assert info.result_text == "+0.00006 mm"
    _mouse(label, _RELEASE, 16, 72)


def test_multiplier_ladder_small_value(panel: _Panel) -> None:
    """100倍段で左へ動かし、値欄で0に丸まる現在値も表示単位で確認する。"""
    label = panel.labels["size"]
    _center_label(panel, label)
    model = FloatViewModel(
        -0.1, panel, presentation=FloatPresentation(scale=10, suffix=" mm")
    )
    panel.size_editor.set_source(model)
    field = panel.size_editor.spin_box
    field.setDecimals(3)

    def start(_key: str, _mode: str) -> None:
        """倍率を制限せず、全段を使えるようにする。"""
        panel.drag.enable_multiplier_ladder()

    def apply(factor: float) -> None:
        """開始値を基準に倍率を適用する。"""
        model.set_value_command.execute(-0.1 * factor)

    panel.drag.started.connect(start)
    panel.drag.factor_changed.connect(apply)
    _mouse(label, _PRESS, button=_MIDDLE)
    info = _ladder(panel).info
    assert info.current_text == "-1 mm"
    _mouse(label, _MOVE, 0, -48, button=_MIDDLE)
    _pause()
    _mouse(label, _MOVE, -300, -48, button=_MIDDLE)
    assert field.value() == 0
    assert info.current_text == "-0.0001 mm"
    assert info.result_text == "×0.0001"
    _mouse(label, _MOVE, -299, -48, button=_MIDDLE)
    assert info.current_text == "-0.000103 mm"
    _mouse(label, _RELEASE, 0, -48, button=_MIDDLE)
    assert field.value() == -1


def test_ladder_info_optional(panel: _Panel) -> None:
    """現在値を省略した加算・乗算の後、次の操作には設定を持ち越さない。"""
    label = panel.labels["size"]
    _center_label(panel, label)
    show = False

    def start(_key: str, mode: str) -> None:
        """各操作で現在値を表示するか指定する。"""
        if mode == "step":
            panel.drag.set_step_ladders(float_steps(1), show_current=show)
        else:
            panel.drag.enable_multiplier_ladder(show_current=show)

    panel.drag.started.connect(start)
    for button, result in ((_LEFT, "+1"), (_MIDDLE, "×1.047")):
        _mouse(label, _PRESS, button=button)
        _mouse(label, _MOVE, 10, button=button)
        info = _ladder(panel).info
        assert info.current_text == ""
        assert info.result_text == result
        _mouse(label, _RELEASE, 10, button=button)
    show = True
    _mouse(label, _PRESS, button=_MIDDLE)
    assert _ladder(panel).info.current_text == "3"
    panel.drag.cancel()


def test_ladder_integer_rounding(qt_application: qt.QApplication) -> None:
    """整数では適用後の丸めた値と、編集中の倍率を区別する。"""
    window = value_ladder.show()
    try:
        qt_application.processEvents()
        label = window.labels["int"]
        _center_label(window, label)
        field = window.editors["int"]
        field.view_model.set_value_command.execute(3)
        _mouse(label, _PRESS, button=_MIDDLE)
        _mouse(label, _MOVE, 88, button=_MIDDLE)
        info = _ladder(window).info
        assert info.current_text == "5"
        assert field.spin_box.value() == 5
        assert info.result_text == "×1.502"
        window.drag.cancel()
        assert field.spin_box.value() == 3
    finally:
        value_ladder.dispose()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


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
    # 型検査のない呼び出しで誤った入力欄を渡しても登録を拒否する
    invalid = cast(ValueDragField, qt.QLineEdit(panel))
    with pytest.raises(TypeError):
        panel.drag.set_rows({"title": (label, invalid)})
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
    spin = panel.size_editor.spin_box
    spin.setArithmeticEnabled(True)
    spin.setFocus()
    qt.QApplication.processEvents()
    spin.selectAll()
    spin.lineEdit().insert("+=1")
    start: list[float] = []
    panel.drag.started.connect(lambda: start.append(spin.value()))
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
    panel.style_field.setCurrentIndex(2)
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
    panel.style_field.setCurrentIndex(-1)
    label = panel.labels["style"]
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    _mouse(label, _RELEASE, 10)
    assert panel.selection.selected_names() == ("style",)
    assert not panel.events


def test_multiply_numeric_label_only(panel: _Panel) -> None:
    """値欄や非数値行は中ドラッグを奪わず、数値名だけが倍率を通知する。"""
    for origin in (
        panel.size_editor.spin_box,
        panel.size_editor.spin_box.lineEdit(),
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
    panel.style_field.setEnabled(False)
    for origin in (
        panel.size_editor.spin_box.lineEdit(),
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
        panel.size_editor.spin_box.setEnabled(False)
    else:
        panel.drag.set_rows({})
    assert not panel.drag.is_active
    panel.drag.cancel()
    _mouse(label, _RELEASE, 30)
    assert panel.events == [("size", "step"), 2, "cancel"]

    panel.size_editor.spin_box.setEnabled(True)
    panel.drag.set_rows({"width": (label, panel.size_editor.spin_box)})
    _mouse(label, _PRESS)
    _mouse(label, _MOVE, 10)
    _mouse(label, _RELEASE, 10)
    assert panel.events[3:] == [("width", "step"), 1, "finish"]
