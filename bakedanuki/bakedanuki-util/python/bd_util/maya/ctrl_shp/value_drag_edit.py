# coding: utf-8
"""本体、フォーカス、親 joint の数値・列挙・真偽値を開始時の各実値から編集する。"""

from __future__ import annotations

from collections.abc import Mapping

from ...py.arithmetic import calculate_arithmetic
from ._value_edit import ValueEdit
from .attributes import AttributeDefinition, AttributeValue

__all__ = ["ValueDragEdit"]


def _move_enum(
    attr: AttributeDefinition, original: AttributeValue, steps: int
) -> int:
    """列挙番号が飛び番でも表示順で移動し、先頭または末尾で止める。"""
    items = attr.enum_items
    if not items:
        raise TypeError(f"列挙属性を指定してください: {attr.name}")
    start = next(i for i, (value, _) in enumerate(items) if value == original)
    index = max(0, min(len(items) - 1, start + steps))
    return items[index][0]


def _move_number(
    attr: AttributeDefinition,
    original: AttributeValue,
    amounts: Mapping[str, int | float],
    steps: int | None = None,
) -> int | float:
    """累積増減量または刻み幅と段数を開始値に適用し、各シェイプの範囲に収める。"""
    if attr.enum_items or attr.attr_type == "bool":
        raise TypeError(f"数値属性を指定してください: {attr.name}")
    if attr.name not in amounts:
        label = "増減量" if steps is None else "刻み幅"
        raise ValueError(f"{label}が指定されていません: {attr.name}")
    delta = amounts[attr.name]
    if steps is not None:
        if type(delta) not in (int, float):
            raise TypeError(f"刻み幅は数値で指定してください: {attr.name}")
        if delta <= 0:
            raise ValueError(f"刻み幅は正の値で指定してください: {attr.name}")
        delta *= steps

    # 整数属性の加減算と非有限値の検証は数値欄の演算入力と揃える
    value = calculate_arithmetic(original, "+=", delta)
    if attr.min_value is not None:
        value = max(attr.min_value, value)
    if attr.max_value is not None:
        value = min(attr.max_value, value)
    return value


class ValueDragEdit(ValueEdit):
    """指定したノードの共通属性に数値の増減・列挙の移動・真偽値の切替を仮反映する。

    同時に編集する属性は数値・列挙・真偽値のいずれか一種類に揃える。
    毎回の仮反映は Undo の履歴を増やさずにシーンを更新するため、必ず
    `commit()` または `cancel()` で終了する。Qt や Maya の選択には依存しない。
    """

    def preview_deltas(self, deltas: Mapping[str, int | float]) -> None:
        """属性ごとの累積増減量を各シェイプの開始値に加え、個別の上下限で止める。

        Args:
            deltas: 編集可能な数値属性のロングネームごとの符号付き増減量。
                角度は度、距離は cm、整数属性には整数を使う。
                直前の仮反映にかかわらず、0 でその属性の各開始値に戻る。

        Raises:
            TypeError: 数値以外の属性や、属性と型の合わない増減量を指定した場合。
            ValueError: 増減量の不足、不正な数値、または結果を格納できない場合。
            RuntimeError: 操作が終了済み、または対象の状態が変わった場合。
        """
        self._require_open()
        self._preview(lambda attr, value: _move_number(attr, value, deltas))

    def preview_steps(
        self,
        steps: int,
        *,
        increments: Mapping[str, int | float] | None = None,
    ) -> None:
        """各開始値から指定の段数だけ移動し、個別の上下限で止める。

        Args:
            steps: 開始位置からの符号付きの段数。0 で各開始値に戻る。
            increments: 数値属性のロングネームごとの正の刻み幅。角度は度、
                距離は cm、整数属性には整数を使う。列挙属性では `None` とし、
                各定義の表示順で移動する。

        Raises:
            TypeError: 段数が整数以外、または属性と刻み幅の型が合わない場合。
            ValueError: 刻み幅の不足、不正な数値、または結果を格納できない場合。
            RuntimeError: 操作が終了済み、または対象の状態が変わった場合。
        """
        self._require_open()
        if type(steps) is not int:
            raise TypeError("段数は整数で指定してください")
        if increments is None:
            self._preview(lambda attr, value: _move_enum(attr, value, steps))
        else:
            self._preview(
                lambda attr, value: _move_number(
                    attr, value, increments, steps
                )
            )

    def preview_bool(self, value: bool | None) -> None:
        """全対象を同じ真偽値にするか、混在も含めて元の状態へ戻す。

        Args:
            value: 全対象に設定する真偽値。`None` で各開始値に戻る。

        Raises:
            TypeError: 真偽値以外の属性や無効な値を指定した場合。
            RuntimeError: 操作が終了済み、または対象の状態が変わった場合。
        """
        self._require_open()
        if value is not None and type(value) is not bool:
            raise TypeError("真偽値または None を指定してください")

        def switch(
            attr: AttributeDefinition, original: AttributeValue
        ) -> bool:
            """開始値を戻す場合も全件が真偽値であることを確認する。"""
            if not isinstance(original, bool):
                raise TypeError(f"真偽値属性を指定してください: {attr.name}")
            return original if value is None else value

        self._preview(switch)
