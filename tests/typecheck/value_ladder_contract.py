# coding: utf-8
"""ラダーの候補と加算結果がStepの型を維持することを確認する。"""

from typing import assert_type

from bd_util.py.value_ladder import (
    AdditiveDrag,
    MultiplicativeDrag,
    StepLadder,
    angle_steps,
    float_steps,
    int_steps,
)

decimals = float_steps(0.06)
assert_type(decimals, StepLadder[float])
assert_type(decimals.values, tuple[float, ...])
assert_type(decimals.at(-1), float)
assert_type(angle_steps(20), StepLadder[float])

add = AdditiveDrag(decimals, float_steps(1))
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
