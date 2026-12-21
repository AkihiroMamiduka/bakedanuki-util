# coding: utf-8
"""ドラッグ中のラダーに表示する数値を、計算値を変えずに整える。"""

from decimal import Decimal

_PLAIN_LENGTH = 10


def _expand_short_decimal(text: str) -> str:
    """0.00006など、短い小数はほかの段と小数点を揃えられるようにする。"""
    if "e" in text:
        plain = format(Decimal(text), "f")
        if len(plain) <= _PLAIN_LENGTH:
            return plain
    return text


def _number(value: int | float) -> str:
    """正の数は10文字までの通常表記を優先し、長い値は有効6桁にまとめる。"""
    text = str(value).removesuffix(".0")
    if len(text) > _PLAIN_LENGTH:
        text = f"{value:.6g}"
    return _expand_short_decimal(text)


def candidate_texts(
    values: tuple[int | float, ...], *, multiply: bool
) -> tuple[str, ...]:
    """上から順に各段の刻み幅または感度を返す。"""
    labels = tuple(_number(value) for value in values)
    if multiply:
        return tuple(f"×{label}" for label in labels)

    # 既定の角度と現在のStepが近い場合は、重なった段だけ元の精度に戻す
    if len(set(labels)) < len(labels):
        return tuple(
            str(value).removesuffix(".0") if labels.count(label) > 1 else label
            for value, label in zip(values, labels)
        )
    return labels


def current_text(value: float, *, precision: int = 15) -> str:
    """現在値の有効桁数を指定し、短い小数とゼロを読みやすく表示する。"""
    if not value:
        return "0"
    return _expand_short_decimal(f"{value:.{precision}g}")


def result_text(value: int | float, *, multiply: bool) -> str:
    """情報窓に表示する符号付き増減量または適用倍率を返す。"""
    if multiply:
        return f"×{value:.3f}" if 0.001 <= value < 1e6 else f"×{value:.3g}"
    if not value:
        return "0"
    sign = "+" if value > 0 else "-"
    return sign + _number(abs(value))
