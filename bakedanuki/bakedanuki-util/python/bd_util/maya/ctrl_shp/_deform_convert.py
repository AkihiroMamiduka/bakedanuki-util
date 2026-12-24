# coding: utf-8
"""一括と成分別の直接接続を、意味が変わらない場合だけ初回変換する。"""

from __future__ import annotations

from dataclasses import replace
from typing import Literal

from maya.api import OpenMaya as om

from ..attr.query import (
    get_numeric_attribute_type_name,
    get_unit_attribute_type_name,
)
from ._connections import plug_path
from ._deform_source import UNITLESS
from ._reconnect import resolve_plug
from .deformation import COMPONENTS, DeformConnection

__all__ = ["convert_connections"]


def _can_connect(plug: om.MPlug) -> bool:
    """一括と成分別の両方で読み出せる非配列の属性かを調べる。"""
    attr = om.MFnAttribute(plug.attribute())
    if not attr.readable or not attr.connectable or plug.isArray:
        return False
    # 複合配列の既存接続は同方式での復元だけを許可する
    while plug.isChild and not plug.isElement:
        plug = plug.parent()
    return not plug.isElement


def _same_units(plug: om.MPlug, group: str) -> bool:
    """接続の単位を変えたときに変換ノードや丸めを生じる組み合わせを除く。"""
    attr = plug.attribute()
    kind = get_unit_attribute_type_name(attr)
    if group == "deformRotate":
        return kind == "doubleAngle"
    if kind == "doubleLinear":
        # cm 以外の表示単位では個別接続で新しい変換係数が掛かる
        return om.MDistance.uiUnit() == om.MDistance.kCentimeters
    return get_numeric_attribute_type_name(attr) in UNITLESS


def convert_connections(
    group: str,
    mode: Literal["compound", "components"],
    connections: tuple[DeformConnection, ...],
) -> tuple[DeformConnection, ...]:
    """切り替え先の記録がない場合に使う接続候補をシーンの変更なしで返す。

    Args:
        group: `deformScale`、`deformQuat`、`deformRotate` のいずれか。
        mode: 切り替え先。一括は `compound`、成分別は `components`。
        connections: 指定したグループの切り替え元の直接接続だけを渡す。

    Returns:
        切り替え先の直接接続。成分の不足や入れ替え、変換経路の相違などで
        同じ接続を表現できない場合は空のタプル。
    """
    names = COMPONENTS[group]
    destinations = (group,) if mode == "components" else names
    by_name = {link.destination: link for link in connections}
    if len(connections) != len(destinations) or by_name.keys() != set(
        destinations
    ):
        return ()

    # 変換ノードの先を辿ると既存の係数が失われるため、直接の入力元だけを見る
    first = by_name[destinations[0]]
    if not first.source_node.isValid():
        return ()
    src = resolve_plug(first.source_node.object(), first.source_path)
    if src is None:
        return ()
    if mode == "compound":
        if not src.isChild:
            return ()
        src = src.parent()
    if (
        not src.isCompound
        or src.numChildren() != len(names)
        or not _can_connect(src)
    ):
        return ()

    # 親の定義順で全成分を生成し、逆変換では実体と配列番号を含む全経路を照合する
    children: list[DeformConnection] = []
    for i, name in enumerate(names):
        child = src.child(i)
        if not _can_connect(child) or not _same_units(child, group):
            return ()
        children.append(
            replace(first, destination=name, source_path=plug_path(child))
        )
    if mode == "components":
        return tuple(children)
    if any(by_name[link.destination] != link for link in children):
        return ()
    return (replace(first, destination=group, source_path=plug_path(src)),)
