# coding: utf-8
"""通常版 Cube の数値属性を開始値からプレビューし、差分だけを確定する。"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import isfinite, nextafter

from maya.api import OpenMaya as om

from ...py.arithmetic import calculate_arithmetic
from ..node.nodes import Nodes
from ..node.operator.node.dag.shape.bd_ctrl_shp_cube import BdCtrlShpCube
from .attribute_edit import (
    AttributeEditResult,
    AttributeTarget,
    Edits,
    iter_targets,
    plug_error,
    stored_value,
    unique_names,
)
from .attributes import AttributeDefinition, attribute_definition
from .facade import commit_edits
from .inspection import ControllerInput
from .settings import ScalarPlug, cube_plug, validate_cube_value

__all__ = ["ValueScaleEdit"]


@dataclass(slots=True)
class _Value:
    """押下時の本体と開始値を維持し、外部からの上書きを識別する。"""

    target: AttributeTarget
    attr: AttributeDefinition
    shape: BdCtrlShpCube
    handle: om.MObjectHandle
    plug: ScalarPlug
    original: int | float
    angle: om.MAngle | None
    current: int | float
    requested: int | float

    def available(self) -> bool:
        """削除された本体や、直前の仮反映から状態が変わった値を除く。"""
        return (
            self.handle.isValid()
            and not self.shape.fn_node.isLocked
            and plug_error(self.plug.plug) is None
            and self.plug.get() == self.current
        )

    def check(self) -> None:
        """本体や入力状態が変わったら、別の対象に操作を引き継がない。"""
        if (
            not self.available()
            or self.shape.is_instanced
            or (
                self.shape.full_path.rpartition("|")[0]
                != self.target.controller_path
            )
        ):
            raise RuntimeError(
                "倍率編集中に対象が変わりました。"
                f"{self.target.controller_name}.{self.target.name}"
            )

    def queue(self, bd_nodes: Nodes, value: int | float) -> None:
        """角度を開始値に戻す場合は、度への換算を挟まず元の精度で復元する。"""
        if self.angle is not None and value == self.original:
            bd_nodes.modifier_manager.dg_mod.newPlugValueMAngle(
                self.plug.plug, self.angle
            )
        else:
            self.plug.set(value)


class ValueScaleEdit:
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
        self._nodes = Nodes()
        self._values: list[_Value] = []
        self._closed = False
        self._minimum: float | None = None
        self._maximum: float | None = None
        skipped: list[AttributeTarget] = []
        keys = unique_names(names)
        for target, cube in iter_targets(
            controllers, keys, bd_nodes=self._nodes
        ):
            if cube is None or not target.editable:
                skipped.append(target)
                continue
            attr = attribute_definition("Cube", target.name)
            if attr.enum_items or attr.attr_type == "bool":
                raise TypeError(f"演算できない属性です: {attr.name}")
            plug = cube_plug(cube, target.name)
            value = plug.get()
            validate_cube_value(attr.name, value)
            angle = plug.plug.asMAngle() if attr.unit == "deg" else None
            self._values.append(
                _Value(
                    target,
                    attr,
                    cube,
                    om.MObjectHandle(cube.m_obj),
                    plug,
                    value,
                    angle,
                    value,
                    value,
                )
            )
            self._limit(attr, value)
        self._skipped = tuple(skipped)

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
    def has_targets(self) -> bool:
        """開始時に編集可能な数値属性があったかを返す。"""
        return bool(self._values)

    @property
    def skipped(self) -> tuple[AttributeTarget, ...]:
        """開始時のロックや入力接続などで除外した項目を返す。"""
        return self._skipped

    @property
    def minimum(self) -> float | None:
        """共通倍率の下限を返す。任意の正の倍率まで縮小できれば `None`。"""
        return self._minimum

    @property
    def maximum(self) -> float | None:
        """共通倍率の上限を返す。上限が無ければ `None`。"""
        return self._maximum

    def _require_open(self) -> None:
        """確定・取消後の古い入力を拒否する。"""
        if self._closed:
            raise RuntimeError("倍率編集は終了しています。")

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

        # 先に全件を計算し、整数の丸めや表示精度を次の倍率計算に持ち込まない
        changes: list[tuple[_Value, int | float]] = []
        for item in self._values:
            item.check()
            value = stored_value(
                item.attr,
                item.original,
                calculate_arithmetic(item.original, "*=", factor),
            )
            if value != item.requested:
                changes.append((item, value))
        if changes:
            self._write(changes)
        return float(factor)

    def _write(self, changes: list[tuple[_Value, int | float]]) -> None:
        """この操作専用の変更予約を一括適用し、フレームごとの履歴を残さない。"""
        manager = self._nodes.modifier_manager
        try:
            for item, value in changes:
                item.queue(self._nodes, value)
            manager.do_it_dg()
        finally:
            manager.clear()
        for item, value in changes:
            item.requested = value
            item.current = item.plug.get() if item.angle is not None else value

    def cancel(self) -> None:
        """仮反映中の値を復元する。終了済みなら何もしない。

        削除済みの本体や、外部で変更・ロック・入力接続された属性は上書きしない。
        """
        if self._closed:
            return
        self._closed = True
        changes = [
            (item, item.original)
            for item in self._values
            if item.requested != item.original and item.available()
        ]
        if changes:
            self._write(changes)

    def commit(self) -> AttributeEditResult:
        """仮反映を戻し、開始時と異なる最終値だけを1回の Undo で確定する。

        Returns:
            `multiply_values` と同じく、変更・同値・除外を分類した結果。

        Raises:
            RuntimeError: 操作が終了済み、対象の変更、または書き込みの失敗。
            ValueError: 実行時に対象の属性が変更できない場合。
        """
        self._require_open()
        edits: Edits = {}
        changed: list[AttributeTarget] = []
        unchanged: list[AttributeTarget] = []
        try:
            for item in self._values:
                item.check()
                target = item.target
                if item.original == item.current:
                    unchanged.append(target)
                    continue
                changed.append(target)
                edits.setdefault(target.controller_path, {})[target.name] = (
                    item.original,
                    item.requested,
                )
        finally:
            self.cancel()

        # 既存の属性編集コマンドでも変更前の値と接続状態を再確認する
        commit_edits(edits)
        return AttributeEditResult(
            tuple(changed), tuple(unchanged), self.skipped
        )
