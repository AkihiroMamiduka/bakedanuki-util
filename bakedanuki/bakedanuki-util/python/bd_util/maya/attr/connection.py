# coding: utf-8
"""数値・行列・回転順序の入力へ接続できる属性の照合と列挙。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, cast

from maya.api import OpenMaya as om

from .query import (
    get_data_type_name_from_attr,
    get_numeric_attribute_type_name,
    get_unit_attribute_type_name,
)

__all__ = [
    "UNITLESS",
    "SourceCandidate",
    "candidate_name",
    "connection_priority",
    "in_compound_array",
    "source_candidates",
]

UNITLESS = frozenset(
    ("byte", "char", "short", "long", "long long int", "float", "double")
)
_Priority = Literal[0, 1, 2]


@dataclass(frozen=True, slots=True)
class SourceCandidate:
    """接続元として指定できる属性の名前と互換性。

    Attributes:
        name: 論理番号を含まないロングネーム。非一意名は完全な相対パス。
        is_array: 接続する要素の論理番号を別途指定する場合は `True`。
        priority: 同型・同単位は 0、変換不要の互換型は 1、単位変換ありは 2。
    """

    name: str
    is_array: bool
    priority: _Priority


def candidate_name(plug: om.MPlug) -> str:
    """プラグの属性定義から別名や論理番号を含まない候補名を返す。"""
    return cast(str, om.MFnAttribute(plug.attribute()).pathName())


def in_compound_array(plug: om.MPlug) -> bool:
    """複合配列そのものか、その配下にあるプラグなら `True` を返す。"""
    # 多段配列の末端要素では `isChild` が偽になるため、定義上の親を辿る
    attr = om.MFnAttribute(plug.attribute())
    if attr.array and plug.isCompound:
        return True
    while not attr.parent.isNull():
        attr = om.MFnAttribute(attr.parent)
        if attr.array:
            return True
    return False


def _numeric(attr: om.MObject) -> str | None:
    """単位なし数値、距離、角度の単一成分に絞る。"""
    kind = get_numeric_attribute_type_name(attr)
    if kind in UNITLESS:
        return kind
    unit = get_unit_attribute_type_name(attr)
    return unit if unit in ("doubleLinear", "doubleAngle") else None


def _scaled(kind: str) -> bool:
    """シーンの表示単位と Maya の内部単位との間で倍率が変わるか調べる。"""
    if kind == "doubleLinear":
        return om.MDistance.uiUnit() != om.MDistance.kCentimeters
    if kind == "doubleAngle":
        return om.MAngle.uiUnit() != om.MAngle.kRadians
    return False


def _numeric_priority(src: om.MObject, dst: om.MObject) -> _Priority | None:
    """成分の数値型と単位変換の有無を照合する。"""
    source = _numeric(src)
    target = _numeric(dst)
    if source is None or target is None:
        return None
    if source == target:
        # 同じ距離・角度でも単精度と倍精度を区別する
        return 0 if src.apiType() == dst.apiType() else 1
    if _scaled(source) or _scaled(target):
        return 2
    return 1


def _rotate_order(src: om.MObject, dst: om.MObject) -> bool:
    """回転順序は属性名と全項目の番号・名前が合致する場合だけ許容する。"""
    if not src.hasFn(om.MFn.kEnumAttribute):
        return False
    order = om.MFnEnumAttribute(src)
    expected = om.MFnEnumAttribute(dst)
    if (
        order.name != "rotateOrder"
        or order.getMin() != expected.getMin()
        or order.getMax() != expected.getMax()
    ):
        return False
    try:
        return all(
            order.fieldName(i) == expected.fieldName(i)
            for i in range(expected.getMin(), expected.getMax() + 1)
        )
    except RuntimeError:
        # 番号に欠けがある同名の追加属性も除外する
        return False


def _matrix(attr: om.MObject) -> bool:
    """行列属性と行列データ属性をどちらも受け付ける。"""
    return attr.hasFn(om.MFn.kMatrixAttribute) or (
        get_data_type_name_from_attr(attr) == "matrix"
    )


def connection_priority(src: om.MPlug, dst: om.MPlug) -> _Priority | None:
    """型と読み書きの許可から接続の優先度を返す。非互換なら `None`。

    配列の構成や論理番号、現在のロック・配線状態は検査しない。
    """
    src_attr = src.attribute()
    dst_attr = dst.attribute()
    source = om.MFnAttribute(src_attr)
    target = om.MFnAttribute(dst_attr)
    if not (
        source.readable
        and source.connectable
        and target.writable
        and target.connectable
        and target.acceptsAttribute(source)
    ):
        return None
    if dst_attr.hasFn(om.MFn.kEnumAttribute):
        if target.name in ("rotateOrder", "deformRotateOrder"):
            return 0 if _rotate_order(src_attr, dst_attr) else None
        return None
    if _matrix(dst_attr):
        if not _matrix(src_attr):
            return None
        single = om.MFn.kFloatMatrixAttribute
        return 0 if src_attr.hasFn(single) == dst_attr.hasFn(single) else 1
    if not dst.isCompound:
        return _numeric_priority(src_attr, dst_attr)

    # 親が同じ型でも子の単位が異なるため、変換が必要な成分を優先する
    if not src.isCompound or src.numChildren() != dst.numChildren():
        return None
    priority: _Priority = 0 if src_attr.apiType() == dst_attr.apiType() else 1
    for i in range(src.numChildren()):
        child = src.child(i)
        expected = dst.child(i)
        if child.isArray or expected.isArray:
            return None
        rank = _numeric_priority(child.attribute(), expected.attribute())
        if rank is None:
            return None
        priority = max(priority, rank)
    return priority


def source_candidates(
    node: om.MObject, destination: om.MPlug
) -> tuple[SourceCandidate, ...]:
    """配列要素を作らず、指定ノードの接続元候補を優先度順に返す。

    Args:
        node: 接続元のノード。
        destination: 型と単位の照合先。現在の接続は変更しない。

    Returns:
        同じ優先度では属性定義順の候補。複合配列とその子は含まない。
    """
    fn = om.MFnDependencyNode(node)
    candidates: list[SourceCandidate] = []
    for index in range(fn.attributeCount()):
        plug = fn.findPlug(fn.attribute(index), False)
        if plug == destination or in_compound_array(plug):
            continue
        rank = connection_priority(plug, destination)
        if rank is not None:
            candidates.append(
                SourceCandidate(candidate_name(plug), plug.isArray, rank)
            )
    return tuple(sorted(candidates, key=lambda item: item.priority))
