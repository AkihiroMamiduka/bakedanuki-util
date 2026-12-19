# coding: utf-8
"""通常版 Cube の属性編集で開始値からの仮反映と差分の確定を共有する。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from maya.api import OpenMaya as om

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
from .attributes import (
    AttributeDefinition,
    AttributeValue,
    attribute_definition,
)
from .facade import commit_edits
from .inspection import ControllerInput
from .settings import ScalarPlug, cube_plug, validate_cube_value

__all__ = ["ValueEdit"]


@dataclass(slots=True)
class _Value:
    """押下時の本体と開始値を維持し、外部からの上書きを識別する。"""

    target: AttributeTarget
    attr: AttributeDefinition
    shape: BdCtrlShpCube
    handle: om.MObjectHandle
    plug: ScalarPlug
    original: AttributeValue
    angle: om.MAngle | None
    current: AttributeValue
    requested: AttributeValue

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
                "ドラッグ編集中に対象が変わりました。"
                f"{self.target.controller_name}.{self.target.name}"
            )

    def queue(self, bd_nodes: Nodes, value: AttributeValue) -> None:
        """角度を開始値に戻す場合は、度への換算を挟まず元の精度で復元する。"""
        if self.angle is not None and value == self.original:
            bd_nodes.modifier_manager.dg_mod.newPlugValueMAngle(
                self.plug.plug, self.angle
            )
        else:
            self.plug.set(value)


class ValueEdit:
    """各本体の開始値を基準に仮反映し、確定時に差分を1回の履歴にまとめる。"""

    def __init__(
        self, *controllers: ControllerInput, names: Iterable[str]
    ) -> None:
        """編集できる本体と属性を固定し、開始時の各実値を取得する。

        Args:
            *controllers: `shape_state` と同じ親の指定。重複は除く。
            names: 末端属性のロングネーム、またはその列。

        Raises:
            ValueError: 親や属性名が不正、または開始値が範囲外の場合。
            TypeError: 親が transform 系以外の場合。
        """
        self._nodes = Nodes()
        self._values: list[_Value] = []
        self._closed = False
        skipped: list[AttributeTarget] = []
        keys = unique_names(names)
        for target, cube in iter_targets(
            controllers, keys, bd_nodes=self._nodes
        ):
            if cube is None or not target.editable:
                skipped.append(target)
                continue
            attr = attribute_definition("Cube", target.name)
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
        self._skipped = tuple(skipped)

    @property
    def has_targets(self) -> bool:
        """開始時に編集可能な属性があったかを返す。"""
        return bool(self._values)

    @property
    def skipped(self) -> tuple[AttributeTarget, ...]:
        """開始時のロックや入力接続などで除外した項目を返す。"""
        return self._skipped

    def _require_open(self) -> None:
        """確定・取消後の古い入力を拒否する。"""
        if self._closed:
            raise RuntimeError("編集は終了しています。")

    def _preview(
        self,
        calculate: Callable[
            [AttributeDefinition, AttributeValue], AttributeValue
        ],
    ) -> None:
        """全件の計算と検証を済ませてから、直前の仮反映と異なる項目だけを書く。"""
        changes: list[tuple[_Value, AttributeValue]] = []
        for item in self._values:
            item.check()
            requested = calculate(item.attr, item.original)
            value = stored_value(item.attr, item.original, requested)
            if value != item.requested:
                changes.append((item, value))
        if changes:
            self._write(changes)

    def _write(self, changes: list[tuple[_Value, AttributeValue]]) -> None:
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
            `set_values` と同じく、変更・同値・除外を分類した結果。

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
