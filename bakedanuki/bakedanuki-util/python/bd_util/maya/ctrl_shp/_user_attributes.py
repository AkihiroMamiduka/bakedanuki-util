# coding: utf-8
"""シェイプ固有の追加属性の名前を取得する。"""

from maya.api import OpenMaya as om


def user_attributes(shape: om.MFnDagNode) -> tuple[str, ...]:
    """ノード単位で追加された属性のロングネームを返す。"""
    # 型に備わる属性だけなら、選択変更のたびに数百個の属性を走査しない
    count = shape.attributeCount()
    if count == om.MNodeClass(shape.typeName).attributeCount:
        return ()

    # 属性の並びを仮定せず、型の拡張属性と個別の追加属性を区別する
    return tuple(
        om.MFnAttribute(attr).name
        for index in range(count)
        if shape.attributeClass(attr := shape.attribute(index))
        == om.MFnDependencyNode.kLocalDynamicAttr
    )
