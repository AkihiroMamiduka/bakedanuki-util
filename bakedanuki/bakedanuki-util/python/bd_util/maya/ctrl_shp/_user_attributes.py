# coding: utf-8
"""シェイプ固有の追加属性の名前を取得する。"""

from maya.api import OpenMaya as om


def user_attributes(
    shape: om.MFnDagNode, type_counts: dict[str, int] | None = None
) -> tuple[str, ...]:
    """ノード単位で追加された属性のロングネームを返す。

    Args:
        shape: 追加属性の有無を調べるシェイプ。
        type_counts: 同じ事前確認中だけ共有する型ごとの属性数。
            省略時は拡張属性を含めて型の定義を読み直す。
    """
    # 同型でもシェイプ固有の追加属性は異なるため、実体の属性数は毎回調べる
    name = shape.typeName
    standard = type_counts.get(name) if type_counts is not None else None
    if standard is None:
        standard = om.MNodeClass(name).attributeCount
        if type_counts is not None:
            type_counts[name] = standard
    count = shape.attributeCount()
    if count == standard:
        return ()

    # 属性の並びを仮定せず、型の拡張属性と個別の追加属性を区別する
    return tuple(
        om.MFnAttribute(attr).name
        for index in range(count)
        if shape.attributeClass(attr := shape.attribute(index))
        == om.MFnDependencyNode.kLocalDynamicAttr
    )
