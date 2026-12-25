# coding: utf-8
"""シェイプの置換後に、切断前と同じ直接接続を新しい実体に復元する。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

from maya.api import OpenMaya as om

from ..attr.query import (
    get_attribute_type_name_from_attr,
    get_data_type_name_from_attr,
)
from ..node._attribute_lookup import find_attribute_plug
from ..node.modifier import ModifierManager
from ._connections import ShapeConnection, plug_path, same_plug

if TYPE_CHECKING:
    from ._build import RetainedInputs
    from .deformation import DeformationSettings

__all__ = ["resolve_plug", "reconnect_shapes"]


def _enum_items(attribute: om.MObject) -> dict[int, str]:
    """欠番を含む列挙属性を、実際に定義された番号と項目名で比較する。"""
    enum = om.MFnEnumAttribute(attribute)
    items: dict[int, str] = {}
    for index in range(enum.getMin(), enum.getMax() + 1):
        try:
            items[index] = enum.fieldName(index)
        except RuntimeError:
            continue
    return items


def _compatible(old: om.MObject, plug: om.MPlug) -> bool:
    """接続していた単位で、ロングネーム、型、列挙、子の並びを比較する。"""
    new = plug.attribute()
    if old == new:
        return True
    original, current = om.MFnAttribute(old), om.MFnAttribute(new)
    if (
        old.apiType() != new.apiType()
        or original.name != current.name
        or original.array != current.array
        or get_attribute_type_name_from_attr(old)
        != get_attribute_type_name_from_attr(new)
        or get_data_type_name_from_attr(old)
        != get_data_type_name_from_attr(new)
    ):
        return False
    if old.hasFn(om.MFn.kEnumAttribute):
        return _enum_items(old) == _enum_items(new)

    # 数値複合属性の成分数は同じ数値型で保証される
    if old.hasFn(om.MFn.kCompoundAttribute):
        compound = om.MFnCompoundAttribute(old)
        if compound.numChildren() != plug.numChildren():
            return False
    elif old.hasFn(om.MFn.kNumericAttribute) and plug.isCompound:
        compound = om.MFnNumericAttribute(old)
    else:
        return True
    return all(
        _compatible(compound.child(i), plug.child(i))
        for i in range(plug.numChildren())
    )


def resolve_plug(node: om.MObject, path: str) -> om.MPlug | None:
    """ノードの実体から、退避時の親属性と配列番号を含むパスを辿る。

    Args:
        node: 接続先または接続元の実体。
        path: `plug_path` が返した長名の相対パス。

    Returns:
        完全に一致するプラグ。対応する属性がない場合は `None`。
    """
    plug: om.MPlug | None = None
    for part in path.split("."):
        name, bracket, index = part.partition("[")
        if not name:
            return None
        if plug is None:
            try:
                plug = find_attribute_plug(
                    om.MFnDependencyNode(node), "." + name
                )
            except (AttributeError, ValueError):
                return None
        else:
            for i in range(plug.numChildren()):
                child: om.MPlug = plug.child(i)
                if om.MFnAttribute(child.attribute()).name == name:
                    plug = child
                    break
            else:
                return None
        # 配列要素の物理的な順番は切断前と異なることがある
        if bracket:
            if (
                not plug.isArray
                or not index.endswith("]")
                or not index[:-1].isdecimal()
            ):
                return None
            try:
                plug = plug.elementByLogicalIndex(int(index[:-1]))
            except (ValueError, OverflowError):
                return None
    return plug if plug is not None and plug_path(plug) == path else None


def _endpoint(
    handle: om.MObjectHandle,
    path: str,
    attribute: om.MObject,
    replacements: Mapping[om.MObjectHandle, om.MObject],
    *,
    source: bool,
    retained_source: bool = False,
) -> om.MPlug | str | None:
    """端点を返す。置換先に属性がなければ None、非互換なら理由を返す。"""
    if handle not in replacements:
        if not handle.isValid():
            raise RuntimeError(f"外部の接続相手が失われました。{path}")
        plug = resolve_plug(handle.object(), path)
        if plug is None or plug.attribute() != attribute:
            raise RuntimeError(f"外部の属性が変更されました。{path}")
        return plug

    # deformation からも resolve_plug を使うため定義をここで参照する
    from .deformation import INPUTS

    # 非一意名も許す一般の配線は従来どおり完全なパスで探す。
    # 既知の変形入力だけは、通常版にない親属性の全件探索を省く。
    node = replacements[handle]
    root = path.partition(".")[0]
    if root in INPUTS and not om.MFnDependencyNode(node).hasAttribute(root):
        return None
    plug = resolve_plug(node, path)
    if plug is None:
        return None
    if not _compatible(attribute, plug):
        return f"{path} の型・単位・属性定義が異なります。"
    attr = om.MFnAttribute(plug.attribute())
    # 退避中は接続を作らない。静的な属性を出力に使った既存配線も同じ定義なら追跡する
    if retained_source and attr.readable and not attr.connectable:
        if not om.MFnAttribute(attribute).connectable:
            return plug
    if not attr.connectable or not (
        attr.readable if source else attr.writable
    ):
        return f"{path} はこの向きに接続できません。"
    return plug


def _is_retained_input(
    link: ShapeConnection,
    retained: RetainedInputs | None,
) -> bool:
    """置換元と入力成分、変換ノードや配列番号を含む直接の接続元を照合する。"""
    saved = retained.get(link.destination_node) if retained else None
    if saved is None:
        return False
    destination = link.destination_path.rpartition(".")[2]
    return any(
        item.destination == destination
        and item.source_node == link.source_node
        and item.source_path == link.source_path
        for item in saved.connections
    )


def reconnect_shapes(
    manager: ModifierManager,
    connections: tuple[ShapeConnection, ...],
    replacements: Mapping[om.MObjectHandle, om.MObject],
    saved_inputs: Iterable[tuple[om.MObject, DeformationSettings]] = (),
    expired: Mapping[str, om.MObject] | None = None,
    retained_inputs: RetainedInputs | None = None,
) -> tuple[str, ...]:
    """全件の置換後に接続の両端を検証し、互換性のある直接接続を一度だけ戻す。

    失敗時は呼び出し側で `manager.rollback()` により操作全体を取り消す。

    Args:
        manager: 切断と削除に使った変更履歴。
        connections: 置換前に取得した全入出力。
        replacements: 元のシェイプの実体と新しいシェイプの対応。
        saved_inputs: 変形版に戻す実体と、通常版への切り替え前の変形設定。
        expired: Undo 履歴から消えた同時復元対象の旧 UUID と新しい実体の対応。
            シーン全体を名前や UUID で検索することはない。
        retained_inputs: 通常版へ置換する旧シェイプごとに呼び出し側が退避した入力。
            置換先に入力がなく、接続元が有効な場合に限り、一致した配線の警告を省く。

    Returns:
        置換先の属性定義により復元対象外となった接続ごとの警告文。

    Raises:
        RuntimeError: 接続相手の消失、ロック、入力の競合、再接続の失敗。
    """
    warnings: list[str] = []
    pending: list[tuple[om.MPlug, om.MPlug]] = []
    for link in connections:
        # 復元できない接続でも、外部の実体を失っていないかは必ず確認する
        dst = _endpoint(
            link.destination_node,
            link.destination_path,
            link.destination_attr,
            replacements,
            source=False,
        )
        retained = dst is None and _is_retained_input(link, retained_inputs)
        src = _endpoint(
            link.source_node,
            link.source_path,
            link.source_attr,
            replacements,
            source=True,
            retained_source=retained,
        )
        # 両端が同時に置換され、接続元の属性も失われる場合は必ず警告する
        if src is None:
            src = f"{link.source_path} がありません。"
        if dst is None:
            if retained and not isinstance(src, str):
                continue
            dst = f"{link.destination_path} がありません。"
        if isinstance(src, str) or isinstance(dst, str):
            error = "".join(
                reason for reason in (src, dst) if isinstance(reason, str)
            )
            warnings.append(
                f"{link.source_name} → {link.destination_name} を復元できません。"
                f"{error}"
            )
            continue
        pending.append((src, dst))

    # 退避中に消失した接続元は別の同名ノードで代用せず初期値を残す
    for shape, saved in saved_inputs:
        node = om.MFnDependencyNode(shape)
        for item in saved.connections:
            dst = node.findPlug(item.destination, False)
            obj = replacements.get(item.source_node)
            if obj is None and item.source_node.isValid():
                obj = item.source_node.object()
            if obj is None and expired and not item.source_node.isAlive():
                obj = expired.get(item.source_uuid)
            src = (
                resolve_plug(obj, item.source_path)
                if obj is not None
                else None
            )
            if src is None:
                warnings.append(
                    f"{item.source_name}.{item.source_path} → {dst.name()} "
                    "の接続元が見つからないため、初期値を使用します。"
                )
                continue
            pending.append((src, dst))

    # 同名ノードでの再検索や単位変換の自動挿入を避け、元の両端を直接結ぶ
    if pending:
        for src, dst in pending:
            if dst.isLocked or dst.isDestination:
                raise RuntimeError(
                    f"ロックまたは入力接続があります。{dst.name()}"
                )
            manager.dg_mod.connect(src, dst)
        manager.do_it_dg()
        for src, dst in pending:
            if not same_plug(dst.sourceWithConversion(), src):
                raise RuntimeError(
                    f"接続を復元できません。{src.name()} → {dst.name()}"
                )
    return tuple(warnings)
