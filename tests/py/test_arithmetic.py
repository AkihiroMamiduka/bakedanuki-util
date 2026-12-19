# coding: utf-8
"""表示桁数や入力欄の範囲に依存しない四則演算を検証する。"""

import math

import pytest

from bd_util.py.arithmetic import (
    ArithmeticOperator,
    calculate_arithmetic,
    parse_arithmetic,
)


@pytest.mark.parametrize(
    "text, integer, expected",
    [
        (" += -.5 ", False, ("+=", -0.5)),
        ("-=+2", True, ("-=", 2)),
        ("*=1.5", True, ("*=", 1.5)),
        ("/=-2", False, ("/=", -2.0)),
        ("-2", False, None),
        ("+=0.5", True, None),
        ("/=-0.0", False, None),
        ("*=", False, None),
        ("*=1+2", False, None),
        ("*=inf", False, None),
    ],
)
def test_parse_arithmetic(text, integer, expected):
    """単独欄と一括入力欄で同じ演算式とオペランドの型を受け付ける。"""
    result = parse_arithmetic(text, integer=integer)
    assert result == expected
    if result is not None:
        assert type(result[1]) is type(expected[1])


@pytest.mark.parametrize(
    "value, operator, operand, expected",
    [
        (2.25, "+=", -0.5, 1.75),
        (0.5, "-=", 2, -1.5),
        (2.0, "*=", 0, 0.0),
        (5.0, "/=", -2, -2.5),
        (2**31 - 1, "+=", 1, 2**31),
        (4, "-=", -2, 6),
        (13, "*=", 1.5, 20),
        (25, "*=", 0.58, 15),
        (5, "*=", -0.5, -3),
        (1, "*=", math.nextafter(0.5, 0.0), 0),
        (5, "/=", 2, 3),
        (-5, "/=", 2, -3),
        (2, "/=", 1.5, 1),
    ],
)
def test_calculation_preserves_value_type(
    value: int | float,
    operator: ArithmeticOperator,
    operand: int | float,
    expected: int | float,
) -> None:
    """整数の乗除算では中間値をゼロから遠ざけ、小数は丸めない。"""
    result = calculate_arithmetic(value, operator, operand)
    assert type(result) is type(value)
    assert result == expected


@pytest.mark.parametrize(
    "value, operator, operand, error",
    [
        (1, "/=", 0, ZeroDivisionError),
        (1.0, "/=", -0.0, ZeroDivisionError),
        (2, "**=", 3, ValueError),
        (math.nan, "+=", 1, ValueError),
        (1, "/=", math.inf, ValueError),
        (1e308, "*=", 2, ValueError),
        (True, "*=", 2, TypeError),
        (2.0, "+=", False, TypeError),
        (2, "*=", "3", TypeError),
        (2, "+=", 1.0, TypeError),
        (2, "-=", 0.5, TypeError),
    ],
)
def test_invalid_arithmetic(value, operator, operand, error) -> None:
    """不正な型や演算子、非有限の入力・結果、ゼロ除算を拒否する。"""
    with pytest.raises(error):
        calculate_arithmetic(value, operator, operand)
