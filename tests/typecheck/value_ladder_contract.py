# coding: utf-8
"""ラダーの候補・変化量と共通UIの受け渡しを確認する。"""

from typing import Literal, assert_type

from bd_util.py.value_ladder import (
    DEFAULT_HYSTERESIS,
    DEFAULT_ROW_HEIGHT,
    AdditiveDrag,
    MultiplicativeDrag,
    StepLadder,
    angle_steps,
    float_steps,
    int_steps,
)
from bd_util.ui import ValueDrag, ValueDragInfo, ValueLadder, qt

assert_type(DEFAULT_ROW_HEIGHT, int)
assert_type(DEFAULT_HYSTERESIS, int)
decimals = float_steps(0.06)
assert_type(decimals, StepLadder[float])
assert_type(decimals.values, tuple[float, ...])
assert_type(decimals.at(-1), float)
assert_type(angle_steps(20), StepLadder[float])

add = AdditiveDrag(decimals, float_steps(1))
assert_type(add.row_height, int)
assert_type(add.select(add.row_height), int)
assert_type(add.move(10), tuple[float, ...])
assert_type(add.deltas, tuple[float, ...])

integers = AdditiveDrag(int_steps(25), int_steps(1))
assert_type(integers.ladder, StepLadder[int])
assert_type(integers.move(100, fine=True), tuple[int, ...])
assert_type(integers.deltas, tuple[int, ...])

multiply = MultiplicativeDrag(minimum=0.5, maximum=10)
assert_type(multiply.index, int)
assert_type(multiply.select(-multiply.row_height), int)
assert_type(multiply.move(150), float)
assert_type(multiply.factor, float)


def check_popup(parent: qt.QWidget, point: qt.QPoint) -> None:
    """各種の計算結果を表示し、画面上の位置を縦移動量に戻せることを保証する。"""
    popup = ValueLadder(parent)
    assert_type(popup.begin(point, add), None)
    assert_type(popup.begin(point, add, label_left=point.x() - 10), None)
    assert_type(popup.info, ValueDragInfo)
    assert_type(popup.info.current_text, str)
    assert_type(popup.info.result_text, str)
    assert_type(popup.info.direction, Literal["horizontal", "vertical"] | None)
    assert_type(popup.info.set_direction(None), None)
    assert_type(popup.display(point, direction="horizontal"), None)
    assert_type(popup.texts, tuple[str, ...])
    assert_type(popup.result_text, str)
    assert_type(popup.row_rect(add.index), qt.QRect)
    assert_type(popup.selection_delta(point), int)
    assert_type(popup.display(point), None)
    assert_type(popup.finish(), None)
    assert_type(popup.begin(point, integers), None)
    assert_type(popup.begin(point, multiply), None)
    assert_type(popup.display(point, result=1.5), None)
    assert_type(popup.begin(point, add, current="1°", suffix="°"), None)
    assert_type(popup.display(point, current="2°", result=1), None)
    info = ValueDragInfo(parent)
    assert_type(info.display(point, "+1", current="2"), None)
    assert_type(info.display(point, "+1", direction="vertical"), None)
    assert_type(info.display(point, "+1", area=parent.rect()), None)
    assert_type(info.finish(), None)


def check_value_drag(drag: ValueDrag) -> None:
    """開始通知から指定する整数、小数、角度の候補と倍率設定を検証する。"""
    assert_type(drag.set_step_ladders(int_steps(25)), None)
    assert_type(drag.set_step_ladders(decimals, float_steps(1)), None)
    assert_type(drag.set_step_ladders(angle_steps(20)), None)
    assert_type(drag.enable_multiplier_ladder(), None)
    assert_type(drag.set_step_ladders(decimals, show_current=False), None)
    assert_type(drag.enable_multiplier_ladder(show_current=False), None)
    assert_type(drag.set_applied_delta(0.25), None)
    assert_type(drag.deltas_changed, qt.QtCore.SignalInstance)
