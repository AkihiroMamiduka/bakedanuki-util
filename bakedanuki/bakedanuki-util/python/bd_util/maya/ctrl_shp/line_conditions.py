# coding: utf-8
"""本体の静的な調整値から Guide Line と Offset Line の有効条件を求める。"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import lru_cache
from math import isfinite, radians
from typing import Literal, TypeAlias, cast

from maya.api import OpenMaya as om

from . import names
from ._edit_plug import read_value
from .attributes import AttributeValue, static_definitions
from .definition import shape_definition

__all__ = ["LineGroup", "line_condition_attributes", "line_is_effective"]

LineGroup: TypeAlias = Literal["GuideLine", "OffsetLine"]
_Read: TypeAlias = Callable[[str], AttributeValue]

# Line と CrossLine は幅、3軸の2形状は半幅で描画可能な帯を判定する
_WIDE_MINIMUM = {
    names.LINE: 1e-12,
    names.CROSS_LINE: 1e-12,
    names.CROSS_LINE3_AXIS: 2e-12,
    names.COLOR_CROSS_LINE3_AXIS: 2e-12,
}


@lru_cache(maxsize=64)
def line_condition_attributes(
    shape_type: str, group: LineGroup
) -> tuple[str, ...]:
    """補助線の有効条件が変わり得る静的属性を定義順で返す。

    Args:
        shape_type: 通常版と変形版で共通の本体の形状名。
        group: `"GuideLine"` または `"OffsetLine"`。

    Returns:
        監視する末端属性のロングネーム。追加の条件がなければ空のタプル。
        補助線自体の表示スイッチは含まない。

    Raises:
        ValueError: 未定義の本体名またはグループ名を指定した場合。
    """
    shape_definition(shape_type)
    if group == "GuideLine":
        return ("wide", "wideWidth") if shape_type in _WIDE_MINIMUM else ()
    if group != "OffsetLine":
        raise ValueError(f"未定義の補助線です: {group!r}")
    return tuple(
        attr.name
        for attr in static_definitions(shape_type).values()
        if attr.name in ("axis1", "axis2")
        or attr.group_name in ("Offset", "Transform")
    )


def _axes(read: _Read) -> tuple[om.MVector, om.MVector, om.MVector]:
    """同じ軸を選んだ場合も SignedShapeAxes.h と同じ直交基底を作る。"""
    first = int(read("axis1"))
    second = int(read("axis2"))
    first = first if 0 <= first <= 5 else 0
    second = second if 0 <= second <= 5 else 0
    if first // 2 == second // 2:
        second = 4 if first // 2 == 1 else 2
    x, y = om.MVector(), om.MVector()
    x[first // 2] = -1.0 if first % 2 else 1.0
    y[second // 2] = -1.0 if second % 2 else 1.0
    return x, y, x ^ y


def _rotate(point: om.MVector, angles: om.MVector) -> om.MVector:
    """描画処理と同じ XYZ 順の回転を適用する。"""
    if angles == om.MVector.kZeroVector:
        return point
    rotation = om.MEulerRotation(angles.x, angles.y, angles.z)
    return cast(om.MVector, point.rotateBy(rotation.asQuaternion()))


def _offset_center(shape_type: str, read: _Read) -> om.MVector:
    """面倍率や付属形状に依存しない基準中心だけを親空間に変換する。"""
    fields = static_definitions(shape_type)
    center = om.MVector()
    for i, axis in enumerate("123"):
        positive = f"offset{axis}P"
        if positive in fields:
            center[i] = (read(positive) - read(f"offset{axis}N")) * 0.5
        elif axis == "2" and "offset2" in fields:
            center[i] = read("offset2")

    # 通常の対称形状は軸空間の移動もなければ回転や倍率の取得が不要
    local = om.MVector(*(read(f"axisOffset{i}") for i in "123"))
    move = om.MVector(*(read(f"geoOffset{i}") for i in "XYZ"))
    if center == om.MVector.kZeroVector and local == om.MVector.kZeroVector:
        return move

    # 軸カラーの本体は XYZ 固定で、軸空間の移動と倍率だけが選択軸に従う
    x, y, z = _axes(read)
    size = read("size")
    if shape_definition(shape_type).scale_only:
        local = x * local.x + y * local.y + z * local.z
        scale = (
            x * read("axisScale1")
            + y * read("axisScale2")
            + z * read("axisScale3")
        )
        for i, axis in enumerate("XYZ"):
            value = center[i] * abs(size) * abs(scale[i]) + local[i]
            move[i] += value * abs(read(f"geoScale{axis}"))
        return move

    # 通常の本体は軸空間で調整してから符号付きの軸へ写し、XYZの調整を行う
    for i, axis in enumerate("123"):
        center[i] *= size
        if shape_type != names.LINE:
            center[i] *= read(f"axisScale{axis}")
    local += _rotate(
        center, om.MVector(*(read(f"axisRotate{i}") for i in "123"))
    )
    point = x * local.x + y * local.y + z * local.z
    if shape_type != names.LINE:
        for i, axis in enumerate("XYZ"):
            point[i] *= read(f"geoScale{axis}")
    move += _rotate(point, om.MVector(*(read(f"geoRotate{i}") for i in "XYZ")))
    return move


def line_is_effective(
    shape_type: str,
    group: LineGroup,
    values: Mapping[str, AttributeValue] | om.MObject,
) -> bool:
    """補助線の表示スイッチを編集する意味があるかを返す。

    通常版・変形版とも変形入力を適用する前の条件を使う。補助線の表示
    スイッチや可視性は考慮せず、形状の生成、シーンの変更は行わない。

    Args:
        shape_type: 通常版と変形版で共通の本体の形状名。
        group: `"GuideLine"` または `"OffsetLine"`。
        values: `line_condition_attributes()` の各属性を含む値の辞書
            （距離は cm、角度は度）、または本体の `MObject`。

    Raises:
        ValueError: 形状名、グループ名または指定した本体が不正な場合。
        KeyError: 判定に必要な値が辞書にない場合。
    """
    fields = line_condition_attributes(shape_type, group)
    attributes = static_definitions(shape_type)
    if isinstance(values, om.MObject):
        if not om.MObjectHandle(values).isValid():
            raise ValueError("有効な本体を指定してください")
        node = om.MFnDependencyNode(values)
        definition = shape_definition(shape_type)
        if node.typeName not in (
            definition.node_type,
            definition.deformable_node_type,
        ):
            raise ValueError(f"{shape_type} の本体を指定してください")

        def from_node(name: str) -> AttributeValue:
            """参照したプラグだけを読み、回転角は内部単位のまま保持する。"""
            plug = node.findPlug(name, False)
            kind = attributes[name].attr_type
            if kind == "doubleAngle":
                return cast(float, plug.asMAngle().asRadians())
            return read_value(plug, kind)

        read = from_node
    else:

        def from_mapping(name: str) -> AttributeValue:
            """公開 API で度に揃えた角度をラジアンに戻す。"""
            value = values[name]
            if attributes[name].attr_type == "doubleAngle":
                return radians(value)
            return value

        read = from_mapping

    if group == "GuideLine":
        if not fields:
            return True
        if not read("wide"):
            return False
        width = read("wideWidth")
        return isfinite(width) and width > _WIDE_MINIMUM[shape_type]

    root = read("rootSize")
    if not root:
        return False
    center = _offset_center(shape_type, read)
    return any(value * root != 0.0 for value in (center.x, center.y, center.z))
