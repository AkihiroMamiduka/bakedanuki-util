# coding: utf-8
"""本体とフォーカスの数値属性を開始値からプレビューし、差分だけを確定する。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from ...py._factor_limits import FactorLimits
from ...py.arithmetic import calculate_arithmetic
from ._value_edit import ValueEdit
from .attributes import AttributeValue
from .inspection import ControllerInput
from .operation import ShapeRole

__all__ = ["ValueScaleEdit"]


class ValueScaleEdit(ValueEdit):
    """指定したシェイプの共通属性に同じ正の倍率を仮反映し、最後に1回で確定する。

    開始時のシェイプと属性を固定する。`preview()` は Maya の Undo 履歴を
    使わずにシーンを更新するため、必ず `commit()` または `cancel()` で
    操作を終了する。Qt や Maya の選択には依存しない。
    """

    def __init__(
        self,
        *controllers: ControllerInput,
        names: Iterable[str],
        linked_values: Mapping[str, AttributeValue] | None = None,
        role: ShapeRole = "main",
    ) -> None:
        """編集できる各実値を取得し、全対象に共通する倍率の範囲を求める。

        Args:
            *controllers: `shape_state` と同じ親の指定。重複は除く。
            names: 数値属性のロングネーム、またはその列。
            linked_values: 主属性の変更中だけ、倍率を掛けずに設定する属性と値。
            role: 既定の `"main"` は本体、`"focus"` はフォーカス。

        Raises:
            ValueError: 親や属性名が不正、または開始値が範囲外の場合。
            TypeError: 親の型が不正、または bool や enum を指定した場合。
        """
        super().__init__(
            *controllers, names=names, linked_values=linked_values, role=role
        )
        self._limits = FactorLimits()
        for item in self._values:
            attr = item.attr
            if attr.enum_items or attr.attr_type == "bool":
                raise TypeError(f"演算できない属性です: {attr.name}")
            self._limits.include(item.original, attr.min_value, attr.max_value)

    @property
    def minimum(self) -> float | None:
        """共通倍率の下限を返す。任意の正の倍率まで縮小できれば `None`。"""
        return self._limits.minimum

    @property
    def maximum(self) -> float | None:
        """共通倍率の上限を返す。上限が無ければ `None`。"""
        return self._limits.maximum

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
        factor = self._limits.clamp(factor)

        self._preview(
            lambda _attr, original: calculate_arithmetic(
                original, "*=", factor
            )
        )
        return float(factor)
