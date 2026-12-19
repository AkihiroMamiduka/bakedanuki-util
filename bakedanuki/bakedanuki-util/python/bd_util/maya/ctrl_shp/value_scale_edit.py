# coding: utf-8
"""通常版 Cube の数値属性を開始値からプレビューし、差分だけを確定する。"""

from __future__ import annotations

from collections.abc import Iterable
from math import isfinite, nextafter

from ...py.arithmetic import calculate_arithmetic
from ._value_edit import ValueEdit
from .attributes import AttributeDefinition
from .inspection import ControllerInput

__all__ = ["ValueScaleEdit"]


class ValueScaleEdit(ValueEdit):
    """通常版 Cube の数値を同じ正の倍率で仮反映し、最後に1回で確定する。

    開始時の本体と属性を固定する。`preview()` は Maya の Undo 履歴を
    使わずにシーンを更新するため、必ず `commit()` または `cancel()` で
    操作を終了する。Qt や Maya の選択には依存しない。
    """

    def __init__(
        self, *controllers: ControllerInput, names: Iterable[str]
    ) -> None:
        """編集できる各実値を取得し、全対象に共通する倍率の範囲を求める。

        Args:
            *controllers: `shape_state` と同じ親の指定。重複は除く。
            names: 数値属性のロングネーム、またはその列。

        Raises:
            ValueError: 親や属性名が不正、または開始値が範囲外の場合。
            TypeError: 親の型が不正、または bool や enum を指定した場合。
        """
        super().__init__(*controllers, names=names)
        self._minimum: float | None = None
        self._maximum: float | None = None
        for item in self._values:
            attr = item.attr
            if attr.enum_items or attr.attr_type == "bool":
                raise TypeError(f"演算できない属性です: {attr.name}")
            self._limit(attr, item.original)

    def _limit(self, attr: AttributeDefinition, value: int | float) -> None:
        """負の値は上下限を入れ替え、0のままの属性は倍率を制限しない。"""
        if not value:
            return
        low, high = attr.min_value, attr.max_value
        if value < 0:
            low, high = high, low
        # 除算の丸めで境界を越える場合は、共通倍率を内側へ1段だけ寄せる
        if low is not None:
            lower = low / value
            if lower > 0:
                if abs(value * lower) < abs(low):
                    lower = nextafter(lower, 1.0)
                self._minimum = max(self._minimum or 0.0, lower)
        if high is not None:
            upper = high / value
            if isfinite(upper):
                if abs(value * upper) > abs(high):
                    upper = nextafter(upper, 1.0)
                self._maximum = min(self._maximum or upper, upper)

    @property
    def minimum(self) -> float | None:
        """共通倍率の下限を返す。任意の正の倍率まで縮小できれば `None`。"""
        return self._minimum

    @property
    def maximum(self) -> float | None:
        """共通倍率の上限を返す。上限が無ければ `None`。"""
        return self._maximum

    def preview(self, factor: float) -> float:
        """各開始値に対する倍率を仮反映し、制限後の共通倍率を返す。

        Args:
            factor: 単位を持たない有限の正数。1で元の値に戻る。

        Raises:
            TypeError: 数値以外を指定した場合。
            ValueError: 倍率が有限の正数でないか、結果を格納できない場合。
            RuntimeError: 操作が終了済み、または対象の状態が変わった場合。
        """
        self._require_open()
        if type(factor) not in (int, float):
            raise TypeError("倍率は数値で指定してください")
        if not isfinite(factor) or factor <= 0:
            raise ValueError("有限の正の倍率を指定してください")
        if self.minimum is not None:
            factor = max(self.minimum, factor)
        if self.maximum is not None:
            factor = min(self.maximum, factor)

        self._preview(
            lambda _attr, original: calculate_arithmetic(
                original, "*=", factor
            )
        )
        return float(factor)
