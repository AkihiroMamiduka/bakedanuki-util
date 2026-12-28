# coding: utf-8
"""シェイプの設定取得・復元と属性編集で共有する末端属性の定義。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from math import degrees
from typing import Literal, TypeAlias

from ..node._node_class_resolver import (
    DAG_SHAPE_NODE_PACKAGE,
    resolve_node_class,
)
from ..node.operator.attr.define.std.at.scalar.enum import EnumAttrOperator
from ..node.operator.node.dag._core import DAG
from ..node.operator.node.dag.shape._core import Shape
from .definition import FOCUS_DEFINITION, shape_definition, shape_names

__all__ = [
    "AttributeValue",
    "AttributeDefinition",
    "AttributeGroup",
    "attribute_group_names",
    "attribute_groups",
    "joint_attribute_group",
    "attribute_definition",
]

AttributeValue: TypeAlias = bool | int | float
_Category: TypeAlias = Literal["shape", "draw", "color", "focus", "deform"]
RGB_COMPONENTS = ("overrideColorR", "overrideColorG", "overrideColorB")


@dataclass(frozen=True, slots=True)
class AttributeDefinition:
    """シェイプの設定に使う末端属性の定義。シーンのノード参照を持たない。

    Attributes:
        name: 属性を指定するときに使うロングネーム。
        group_name: 所属する属性グループの名前。
        attr_path: 複合属性の親を含む相対パス。
        attr_type: `doubleLinear` などの Maya の属性型名。
        default_value: 初期値。距離は cm、角度は度で表す。
        min_value: 数値の下限。指定なし、bool、enum では `None`。
        max_value: 数値の上限。指定なし、bool、enum では `None`。
        enum_items: enum の整数値と項目名の組。ほかの型では空。
    """

    name: str
    group_name: str
    attr_path: str
    attr_type: str
    default_value: AttributeValue
    min_value: int | float | None
    max_value: int | float | None
    enum_items: tuple[tuple[int, str], ...]

    @property
    def unit(self) -> Literal["cm", "deg"] | None:
        """設定値の単位を返す。単位がない属性では `None`。"""
        if self.attr_type == "doubleLinear":
            return "cm"
        if self.attr_type == "doubleAngle":
            return "deg"
        return None


@dataclass(frozen=True, slots=True)
class AttributeGroup:
    """Channel Box の表示順や設定の役割に合わせた属性のまとまり。

    Attributes:
        name: `Axis` などのグループ名。
        category: 形状は `shape`、描画は `draw`、表示設定は `color`、
            フォーカス範囲は `focus`、変形タイプは `deform`。
        attributes: 区切りや複合属性の親を除いた表示順の定義。
    """

    name: str
    category: _Category
    attributes: tuple[AttributeDefinition, ...]


def _attribute(
    node: type[DAG], group: str, name: str
) -> AttributeDefinition | None:
    """生成済みの定義から末端属性を取り出す。該当しない型では `None` を返す。"""
    attr = (
        node.overrideColorRGB[name]
        if name in RGB_COMPONENTS and issubclass(node, Shape)
        else node.get_attr_operator(name)
    )
    if attr is None:
        return None

    # 角度の既定値は内部でラジアン。プラグから取得する値と同じ度に揃える
    default: AttributeValue = attr.default_value
    if attr.type == "doubleAngle":
        default = degrees(default)
    return AttributeDefinition(
        name=name,
        group_name=group,
        attr_path=attr.attr_path,
        attr_type=attr.type,
        default_value=default,
        min_value=attr.min_value,
        max_value=attr.max_value,
        enum_items=(
            tuple(attr.NAME_MAP.items())
            if isinstance(attr, EnumAttrOperator) and attr.NAME_MAP
            else ()
        ),
    )


# 全型のチャンネルボックスに共通する順序で候補を置き、各型にある末端だけを使う
_OFFSET_NAMES = tuple(f"offset{i}{sign}" for i in "123" for sign in "PN")
_GroupSpec: TypeAlias = tuple[_Category, str, tuple[str, ...]]
_MAIN_GROUPS: tuple[_GroupSpec, ...] = (
    ("shape", "Axis", ("axis1", "axis2", "axisSwap")),
    ("shape", "Offset", (*_OFFSET_NAMES[:2], "offset2", *_OFFSET_NAMES[2:])),
    (
        "shape",
        "Scale",
        tuple(
            f"scale{i}{sign}{j}"
            for i in "123"
            for sign in "PN"
            for j in "123"
            if i != j
        ),
    ),
    ("shape", "Arc", ("arcAngle",)),
    ("shape", "Corner", ("cornerWidth",)),
    ("shape", "Fin", ("fin", "finType", "finOffsetH", "finScaleW")),
    (
        "shape",
        "Part",
        (
            "part",
            "partShape",
            "partType",
            "partOffset",
            "partSize",
            "partMainSize",
            "partSubSize",
            "partScaleL",
            "partScaleW",
            "partScaleH",
        ),
    ),
    ("shape", "Wide", ("wide", "wideWidth")),
    ("shape", "GuideLine", ("guideLine",)),
    ("shape", "OffsetLine", ("offsetLine",)),
    (
        "shape",
        "Transform",
        (
            "rootSize",
            *(
                f"{space}{kind}{axis}"
                for space, axes in (("geo", "XYZ"), ("axis", "123"))
                for kind in ("Offset", "Rotate", "Scale")
                for axis in axes
            ),
            "size",
        ),
    ),
    (
        "draw",
        "Template",
        (
            "bodyTmp",
            "rateTmp",
            "invertTmp",
            "partTmp",
            "finTmp",
            "guideTmp",
            "offsetTmp",
        ),
    ),
    ("draw", "Draw", ("drawOnTop", "transparency", "drawStyle", "drawWidth")),
    (
        "color",
        "DrawOverride",
        (
            "overrideEnabled",
            "overrideRGBColors",
            "overrideColor",
            *RGB_COMPONENTS,
            "overrideColorA",
            "overrideDisplayType",
        ),
    ),
)
_FOCUS_GROUPS: tuple[_GroupSpec, ...] = (
    ("focus", "Display", ("showShape",)),
    ("focus", "Axis", ("axis1", "axis2")),
    ("focus", "Offset", _OFFSET_NAMES),
)


def _shape_class(node_type: str) -> type[Shape]:
    """照会された Maya 型の生成済み定義だけを解決する。"""
    node = resolve_node_class(node_type, (DAG_SHAPE_NODE_PACKAGE,))
    if not issubclass(node, Shape) or node.NODE_TYPE != node_type:
        raise TypeError(f"シェイプ定義が一致しません: {node_type}")
    return node


@dataclass(frozen=True, slots=True)
class _Layout:
    """各型の表示順と末端名からの逆引きで同一の定義を共有する。"""

    groups: tuple[AttributeGroup, ...]
    by_name: dict[str, AttributeDefinition]


@lru_cache(maxsize=2 * (len(shape_names()) + 1))
def _layout(shape_type: str, deformable: bool) -> _Layout:
    """本体とフォーカス範囲の両版を上限に、初回照会時に定義を組み立てる。"""
    focus = shape_type == FOCUS_DEFINITION.name
    definition = FOCUS_DEFINITION if focus else shape_definition(shape_type)
    groups: list[AttributeGroup]
    if deformable:
        # 共通区画は通常版と共有し、軸カラーには変形タイプを追加しない
        normal = _layout(shape_type, False)
        if not definition.has_deform_type:
            return normal
        node = _shape_class(definition.deformable_node_type)
        attr = _attribute(node, "Deform", "deformType")
        if attr is None:
            raise ValueError(f"{node.NODE_TYPE} に deformType がありません")
        groups = list(normal.groups)
        groups.insert(
            1 if focus else 0, AttributeGroup("Deform", "deform", (attr,))
        )
    else:
        node = _shape_class(definition.node_type)
        groups = []
        layout = _FOCUS_GROUPS if focus else _MAIN_GROUPS
        for category, group, keys in layout:
            attributes = tuple(
                item
                for key in keys
                if (item := _attribute(node, group, key)) is not None
            )
            if attributes:
                groups.append(AttributeGroup(group, category, attributes))

    return _Layout(
        tuple(groups),
        {a.name: a for group in groups for a in group.attributes},
    )


@lru_cache(maxsize=1)
def joint_attribute_group() -> AttributeGroup:
    """親 joint の表示属性だけを、シェイプの設定定義から独立して返す。"""
    from ..node.operator.node.dag.transform.joint import Joint

    attr = _attribute(Joint, "Joint", "drawStyle")
    if attr is None:
        raise ValueError("joint に drawStyle がありません")
    return AttributeGroup("Joint", "color", (attr,))


def attribute_group_names(
    category: Literal["shape", "draw", "color", "focus"],
) -> tuple[str, ...]:
    """個々のノード定義を読み込まず、全形状で使う区画名を表示順に返す。"""
    layout = _FOCUS_GROUPS if category == "focus" else _MAIN_GROUPS
    return tuple(name for kind, name, _ in layout if kind == category)


def attribute_groups(
    shape_type: str, *, deformable: bool = False
) -> tuple[AttributeGroup, ...]:
    """本体またはフォーカス範囲の設定用属性グループを表示順で取得する。

    既存ノードやプラグインのロードは不要。接続用の変形入力は含まない。

    Args:
        shape_type: `shape_names()` の本体名または `"FocusBoundingBox"`。
        deformable: `True` で変形版。Scale 専用の軸カラーでは
            `deformType` を含まない。既定は通常版。

    Raises:
        ValueError: 属性定義が未対応の形状を指定した場合。
    """
    return _layout(shape_type, deformable).groups


def static_definitions(shape_type: str) -> Mapping[str, AttributeDefinition]:
    """両版に共通する編集用の末端属性を、形状定義の順に名前で引けるようにする。"""
    return _layout(shape_type, False).by_name


def attribute_definition(
    shape_type: str, name: str, *, deformable: bool = False
) -> AttributeDefinition:
    """グループに含まれる末端属性をロングネームで検索する。

    Args:
        shape_type: `attribute_groups()` に渡す形状名。
        name: `geoScaleX` など、親属性名を含めないロングネーム。
        deformable: `True` で変形版。既定は通常版。

    Raises:
        ValueError: 未対応の形状や対象外の属性を指定した場合。
    """
    attributes = _layout(shape_type, deformable).by_name
    try:
        return attributes[name]
    except KeyError:
        raise ValueError(
            f"{shape_type} 設定の対象外の属性です: {name}"
        ) from None
