# coding: utf-8
"""整数・小数の実値に適用する四則演算。"""

from __future__ import annotations

import re
from fractions import Fraction
from math import isfinite
from typing import Literal, TypeAlias, TypeGuard, get_args, overload

__all__ = ["ArithmeticOperator", "calculate_arithmetic", "parse_arithmetic"]

ArithmeticOperator: TypeAlias = Literal["+=", "-=", "*=", "/="]
_OPERATORS = get_args(ArithmeticOperator)
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


def is_arithmetic_operator(text: str) -> TypeGuard[ArithmeticOperator]:
    """入力の解析と計算で同じ演算子を受け付ける。"""
    return text in _OPERATORS


def parse_arithmetic(
    text: str, *, integer: bool = False
) -> tuple[ArithmeticOperator, int | float] | None:
    """値欄に入力した演算子1つと有限の数値を読み取る。

    Args:
        text: 小数点を `.` に揃え、表示用の接頭辞や単位を除いた文字列。
        integer: 整数欄では加減算だけ整数に限定し、小数の倍率・除数を許す。

    Returns:
        演算子と数値の組。絶対値、未完成の式、非対応の表記、0除算は `None`。
    """
    text = text.strip()
    operator, number = text[:2], text[2:].strip()
    if not is_arithmetic_operator(operator) or not _NUMBER.fullmatch(number):
        return None
    try:
        if integer and operator in ("+=", "-="):
            return operator, int(number)
        operand = float(number)
    except ValueError:
        return None
    if not isfinite(operand) or (operator == "/=" and operand == 0):
        return None
    return operator, operand


def _scale_integer(value: int, operand: int | float, divide: bool) -> int:
    """十進の倍率で整数を乗除し、ちょうど中間なら 0 から遠い整数に丸める。"""
    if isinstance(operand, int) and not divide:
        return value * operand

    # 25 × 0.58 が浮動小数点の誤差で 14.5 を下回るのを防ぐ
    factor = (
        Fraction(str(operand))
        if isinstance(operand, float)
        else Fraction(operand)
    )
    result = value / factor if divide else value * factor
    whole, remainder = divmod(abs(result.numerator), result.denominator)
    rounded = whole + (2 * remainder >= result.denominator)
    return -rounded if result < 0 else rounded


@overload
def calculate_arithmetic(
    value: int, operator: ArithmeticOperator, operand: int | float
) -> int:
    """整数への演算結果を整数で返す。"""
    ...


@overload
def calculate_arithmetic(
    value: float, operator: ArithmeticOperator, operand: int | float
) -> float:
    """小数への演算結果を小数で返す。"""
    ...


def calculate_arithmetic(
    value: int | float, operator: ArithmeticOperator, operand: int | float
) -> int | float:
    """四則演算の結果を、元の値と同じ型で返す。

    Args:
        value: 演算前の実値。表示桁数や入力欄の範囲は考慮しない。
        operator: `+=`・`-=`・`*=`・`/=` のいずれか。
        operand: 加減算は `value` と同じ単位で、整数への加減算は整数で指定する。
            乗除算は単位を持たず、整数に対しても小数を指定できる。

    Returns:
        整数の乗除算は四捨五入し、中間値は 0 から遠い方へ丸めた結果。
        小数への演算は丸めない。

    Raises:
        TypeError: `bool` など、数値の型が適切でない場合。
        ValueError: 未対応の演算子、または入力や結果が有限でない場合。
        ZeroDivisionError: 0 で割った場合。
    """
    if not is_arithmetic_operator(operator):
        raise ValueError(f"未対応の演算子です: {operator}")
    for number in (value, operand):
        if type(number) not in (int, float):
            raise TypeError("値と演算量には整数または小数を指定してください")
        if isinstance(number, float) and not isfinite(number):
            raise ValueError("有限の数値を指定してください")

    if isinstance(value, int):
        if operator in ("*=", "/="):
            return _scale_integer(value, operand, operator == "/=")
        if not isinstance(operand, int):
            raise TypeError("整数の加減算には整数を指定してください")
        return value + operand if operator == "+=" else value - operand

    # 表示桁数へ丸める前の値で計算し、オーバーフローも非有限値として扱う
    try:
        if operator == "+=":
            result = value + operand
        elif operator == "-=":
            result = value - operand
        elif operator == "*=":
            result = value * operand
        else:
            result = value / operand
    except OverflowError as error:
        raise ValueError("演算結果が小数の範囲外です") from error
    if not isfinite(result):
        raise ValueError("演算結果が小数の範囲外です")
    return result
