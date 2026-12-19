# coding: utf-8
"""共通の正の倍率を全属性の範囲に収める。"""

from __future__ import annotations

from math import isfinite, nextafter


class FactorLimits:
    """複数の開始値を同じ倍率で動かせる共通区間を求める。"""

    def __init__(self) -> None:
        """倍率に上下限がない状態から始める。"""
        self.minimum: float | None = None
        self.maximum: float | None = None

    def include(
        self, value: float, low: float | None, high: float | None
    ) -> None:
        """負の値は上下限を入れ替え、0のままの属性は倍率を制限しない。"""
        if not value:
            return
        if value < 0:
            low, high = high, low
        # 除算の丸めで境界を越える場合は、共通倍率を内側へ1段だけ寄せる
        if low is not None:
            lower = low / value
            if lower > 0:
                if abs(value * lower) < abs(low):
                    lower = nextafter(lower, 1.0)
                self.minimum = max(self.minimum or 0.0, lower)
        if high is not None:
            upper = high / value
            if isfinite(upper):
                if abs(value * upper) > abs(high):
                    upper = nextafter(upper, 1.0)
                self.maximum = min(self.maximum or upper, upper)

    def clamp(self, factor: float) -> float:
        """有限の正数を共通区間に収め、適用できる倍率を返す。"""
        if type(factor) not in (int, float):
            raise TypeError("倍率は数値で指定してください")
        if not isfinite(factor) or factor <= 0:
            raise ValueError("有限の正の倍率を指定してください")
        if self.minimum is not None:
            factor = max(self.minimum, factor)
        if self.maximum is not None:
            factor = min(self.maximum, factor)
        return float(factor)
