# coding: utf-8
"""一括編集とドラッグで解決済みの Cube の末端プラグを読み書きする。"""

from typing import cast

from maya.api import OpenMaya as om

from .attributes import AttributeValue


def read_value(plug: om.MPlug, kind: str) -> AttributeValue:
    """検証した属性型で値を読み、距離を cm、角度を度に揃える。"""
    if kind == "doubleLinear":
        return plug.asMDistance().asCentimeters()
    if kind == "doubleAngle":
        return plug.asMAngle().asDegrees()
    if kind == "double":
        return plug.asDouble()
    if kind == "float":
        return plug.asFloat()
    if kind == "bool":
        return plug.asBool()
    if kind == "enum":
        return plug.asShort()
    if kind == "byte":
        return plug.asInt()
    raise TypeError(f"未対応の属性型です: {kind}")


def queue_value(
    modifier: om.MDGModifier,
    plug: om.MPlug,
    kind: str,
    value: AttributeValue,
) -> None:
    """検証済みの値をプラグの格納型に合わせ、同じ DG 変更に予約する。"""
    if kind == "doubleLinear":
        modifier.newPlugValueMDistance(
            plug, om.MDistance(value, om.MDistance.kCentimeters)
        )
    elif kind == "doubleAngle":
        modifier.newPlugValueMAngle(plug, om.MAngle(value, om.MAngle.kDegrees))
    elif kind == "double":
        modifier.newPlugValueDouble(plug, value)
    elif kind == "float":
        modifier.newPlugValueFloat(plug, value)
    elif kind == "bool":
        modifier.newPlugValueBool(plug, cast(bool, value))
    elif kind == "enum":
        modifier.newPlugValueShort(plug, cast(int, value))
    elif kind == "byte":
        modifier.newPlugValueChar(plug, cast(int, value))
    else:
        raise TypeError(f"未対応の属性型です: {kind}")
