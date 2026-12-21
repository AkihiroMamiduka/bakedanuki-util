# coding: utf-8
"""ラダーの候補・変化量と共通UIの受け渡しを確認する。"""

from typing import assert_type

from bd_util.py.value_ladder import (
    AdditiveDrag,
    MultiplicativeDrag,
    StepLadder,
    angle_steps,
    float_steps,
    int_steps,
)
from bd_util.ui import ValueLadder, qt

decimals = float_steps(0.06)
assert_type(decimals, StepLadder[float])
assert_type(decimals.values, tuple[float, ...])
assert_type(decimals.at(-1), float)
assert_type(angle_steps(20), StepLadder[float])

add = AdditiveDrag(decimals, float_steps(1))
assert_type(add.row_height, int)
assert_type(add.select(24), int)
assert_type(add.move(10), tuple[float, ...])
assert_type(add.deltas, tuple[float, ...])

integers = AdditiveDrag(int_steps(25), int_steps(1))
assert_type(integers.ladder, StepLadder[int])
assert_type(integers.move(100, fine=True), tuple[int, ...])
assert_type(integers.deltas, tuple[int, ...])

multiply = MultiplicativeDrag(minimum=0.5, maximum=10)
assert_type(multiply.index, int)
assert_type(multiply.select(-24), int)
assert_type(multiply.move(150), float)
assert_type(multiply.factor, float)


def check_popup(parent: qt.QWidget, point: qt.QPoint) -> None:
    """各種の計算結果を表示し、画面上の位置を縦移動量に戻せることを保証する。"""
    popup = ValueLadder(parent)
    assert_type(popup.begin(point, add), None)
    assert_type(popup.texts, tuple[str, ...])
    assert_type(popup.result_text, str)
    assert_type(popup.row_rect(add.index), qt.QRect)
    assert_type(popup.selection_delta(point), int)
    assert_type(popup.display(point), None)
    assert_type(popup.finish(), None)
    assert_type(popup.begin(point, integers), None)
    assert_type(popup.begin(point, multiply), None)
    assert_type(popup.display(point, result=1.5), None)
