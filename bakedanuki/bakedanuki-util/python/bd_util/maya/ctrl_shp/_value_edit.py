# coding: utf-8
"""本体、フォーカス、親 joint の属性編集で仮反映と差分の確定を共有する。"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass

from maya.api import OpenMaya as om

from ..node.modifier import ModifierManager
from ._edit_plug import queue_value, read_value
from .attribute_edit import (
    AttributeEditResult,
    AttributeRole,
    AttributeTarget,
    Edits,
    iter_targets,
    plug_error,
    stored_value,
    unique_names,
)
from .attributes import AttributeDefinition, AttributeValue
from .facade import commit_edits
from .inspection import ControllerInput
from .settings import validate_setting_value

__all__ = ["ValueEdit"]


@dataclass(slots=True)
class _Value:
    """押下時のシェイプと開始値を維持し、外部からの上書きを識別する。"""

    target: AttributeTarget
    node_type: str
    attr: AttributeDefinition
    shape: om.MFnDagNode
    handle: om.MObjectHandle
    plug: om.MPlug
    original: AttributeValue
    angle: om.MAngle | None
    current: AttributeValue
    requested: AttributeValue

    def available(self) -> bool:
        """削除されたシェイプや、直前の仮反映から状態が変わった値を除く。"""
        return (
            self.handle.isValid()
            and not self.shape.isLocked
            and plug_error(self.plug) is None
            and read_value(self.plug, self.attr.attr_type) == self.current
        )

    def _controller_path(self) -> str:
        """親 joint 自体を編集する場合は、親階層を取り除かず照合する。"""
        path = self.shape.fullPathName()
        return path if self.node_type == "joint" else path.rpartition("|")[0]

    def check(self) -> None:
        """ノードや入力状態が変わったら、別の対象に操作を引き継がない。"""
        if (
            not self.available()
            or self.shape.isInstanced(True)
            or self._controller_path() != self.target.controller_path
        ):
            raise RuntimeError(
                "ドラッグ編集中に対象が変わりました。"
                f"{self.target.controller_name}.{self.target.name}"
            )

    def queue(self, modifier: om.MDGModifier, value: AttributeValue) -> None:
        """角度を開始値に戻す場合は、度への換算を挟まず元の精度で復元する。"""
        if self.angle is not None and value == self.original:
            modifier.newPlugValueMAngle(self.plug, self.angle)
        else:
            queue_value(modifier, self.plug, self.attr.attr_type, value)


class ValueEdit:
    """各シェイプの開始値を基準に仮反映し、確定時に差分を1回の履歴にまとめる。"""

    def __init__(
        self,
        *controllers: ControllerInput,
        names: Iterable[str],
        linked_values: Mapping[str, AttributeValue] | None = None,
        role: AttributeRole = "main",
    ) -> None:
        """編集できるノードと属性を固定し、開始時の各実値を取得する。

        Args:
            *controllers: `shape_state` と同じ親の指定。重複は除く。
            names: 末端属性のロングネーム、またはその列。
            linked_values: 主属性の変更中だけ同時に設定する別の属性と絶対値。
                連動属性を指定値にできないシェイプはまとめて除外する。
            role: 既定の `"main"` は本体、`"focus"` はフォーカス、
                `"joint"` は親 joint の `drawStyle` のみ。

        Raises:
            ValueError: 親や属性名が不正、または開始値が範囲外の場合。
            TypeError: 親が transform 系以外の場合。
        """
        self._role: AttributeRole = role
        self._manager = ModifierManager()
        self._values: list[_Value] = []
        self._linked: list[tuple[_Value, AttributeValue]] = []
        self._closed = False
        skipped: list[AttributeTarget] = []
        keys = unique_names(names)
        for target, resolved in iter_targets(
            controllers, keys, role, linked_values
        ):
            if resolved is None:
                skipped.append(target)
                continue
            attr, plug = resolved.attr, resolved.plug
            value = read_value(plug, attr.attr_type)
            validate_setting_value(attr, value)
            angle = plug.asMAngle() if attr.unit == "deg" else None
            node = plug.node()
            item = _Value(
                target,
                resolved.node_type,
                attr,
                om.MFnDagNode(node),
                om.MObjectHandle(node),
                plug,
                value,
                angle,
                value,
                value,
            )
            # 連動属性は増減量や共通倍率の計算から外す
            if linked_values and target.name in linked_values:
                fixed = stored_value(attr, value, linked_values[target.name])
                self._linked.append((item, fixed))
            else:
                self._values.append(item)
        self._skipped = tuple(skipped)

    def _all_values(self) -> Iterator[_Value]:
        """復元と確定では主属性と連動属性を一緒に扱う。"""
        yield from self._values
        for item, _ in self._linked:
            yield item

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

    def validate(self) -> None:
        """仮反映の内容を変えず、確定可能な状態が続いているか検証する。

        複数の操作をまとめて確定する場合に、最初の書き込み前に全対象を調べる。
        既に終了した操作や、外部で変更された対象があれば RuntimeError を送出する。
        """
        self._require_open()
        for item in self._all_values():
            item.check()

    def _preview(
        self,
        calculate: Callable[
            [AttributeDefinition, AttributeValue], AttributeValue
        ],
    ) -> None:
        """全件の計算と検証を済ませてから、直前の仮反映と異なる項目だけを書く。"""
        changes: list[tuple[_Value, AttributeValue]] = []
        modified = False
        for item in self._values:
            item.check()
            requested = calculate(item.attr, item.original)
            value = stored_value(item.attr, item.original, requested)
            modified = modified or value != item.original
            if value != item.requested:
                changes.append((item, value))

        # 開始位置に戻した場合は、各シェイプで異なる連動属性の開始値も戻す
        for item, fixed in self._linked:
            item.check()
            value = fixed if modified else item.original
            if value != item.requested:
                changes.append((item, value))
        if changes:
            self._write(changes)

    def _write(self, changes: list[tuple[_Value, AttributeValue]]) -> None:
        """この操作専用の変更予約を一括適用し、フレームごとの履歴を残さない。"""
        manager = self._manager
        modifier = manager.dg_mod
        try:
            for item, value in changes:
                item.queue(modifier, value)
            manager.do_it_dg()
        finally:
            manager.clear()
        for item, value in changes:
            item.requested = value
            item.current = (
                item.plug.asMAngle().asDegrees()
                if item.angle is not None
                else value
            )

    def cancel(self) -> None:
        """仮反映中の値を復元する。終了済みなら何もしない。

        削除済みのシェイプや、外部で変更・ロック・入力接続された属性は上書きしない。
        """
        if self._closed:
            return
        self._closed = True
        changes = [
            (item, item.original)
            for item in self._all_values()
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
            for item in self._all_values():
                item.check()
                target = item.target
                if item.original == item.current:
                    unchanged.append(target)
                    continue
                changed.append(target)
                _, changes = edits.setdefault(
                    target.controller_path, (item.node_type, {})
                )
                changes[target.name] = item.original, item.requested
        finally:
            self.cancel()

        # 既存の属性編集コマンドでも変更前の値と接続状態を再確認する
        commit_edits(edits, self._role)
        return AttributeEditResult(
            tuple(changed), tuple(unchanged), self.skipped
        )
