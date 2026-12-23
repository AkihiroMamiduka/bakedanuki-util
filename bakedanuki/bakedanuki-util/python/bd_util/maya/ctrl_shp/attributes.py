# coding: utf-8
"""シェイプの設定取得・復元と属性編集で共有する末端属性の定義。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from math import degrees
from typing import Literal, TypeAlias

from ..node.operator.attr.define.std.at.scalar.enum import EnumAttrOperator
from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.shape.bd_ctrl_shp_cube import BdCtrlShpCube
from ..node.operator.node.dag.shape.bd_ctrl_shp_deformable_cube import (
    BdCtrlShpDeformableCube,
)
from ..node.operator.node.dag.shape.bd_ctrl_shp_deformable_focus_bounding_box import (
    BdCtrlShpDeformableFocusBoundingBox,
)
from ..node.operator.node.dag.shape.bd_ctrl_shp_focus_bounding_box import (
    BdCtrlShpFocusBoundingBox,
)
from .definition import FOCUS_DEFINITION

__all__ = [
    "AttributeValue",
    "AttributeDefinition",
    "AttributeGroup",
    "attribute_groups",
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
        category: 形状は `shape`、描画は `draw`、色は `color`、
            フォーカス範囲は `focus`、変形タイプは `deform`。
        attributes: 区切りや複合属性の親を除いた表示順の定義。
    """

    name: str
    category: _Category
    attributes: tuple[AttributeDefinition, ...]


def _attribute(
    node: type[Shape], group: str, name: str
) -> AttributeDefinition:
    """プラグインをロードせず、生成済みの定義から設定用の情報を取り出す。"""
    attr = (
        node.overrideColorRGB[name]
        if name in RGB_COMPONENTS
        else node.get_attr_operator(name)
    )
    if attr is None:
        raise ValueError(f"{node.NODE_TYPE} に未定義の属性です: {name}")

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


def _group(
    node: type[Shape], category: _Category, name: str, *names: str
) -> AttributeGroup:
    """表示順のロングネームを、同じ区画の末端属性に解決する。"""
    return AttributeGroup(
        name, category, tuple(_attribute(node, name, key) for key in names)
    )


# 同じ名前でも本体とフォーカスの設定は各ノードの定義から別々に作る
_OFFSET_NAMES = tuple(f"offset{i}{sign}" for i in "123" for sign in "PN")
_cube_group = partial(_group, BdCtrlShpCube)
_focus_group = partial(_group, BdCtrlShpFocusBoundingBox, "focus")

# 区切りの名前順ではなく、通常版 Cube が属性を登録する順に並べる
_CUBE_GROUPS = (
    _cube_group("shape", "Axis", "axis1", "axis2", "axisSwap"),
    _cube_group("shape", "Offset", *_OFFSET_NAMES),
    _cube_group(
        "shape",
        "Scale",
        *(
            f"scale{i}{sign}{j}"
            for i in "123"
            for sign in "PN"
            for j in "123"
            if i != j
        ),
    ),
    _cube_group("shape", "Fin", "fin", "finType", "finOffsetH", "finScaleW"),
    _cube_group(
        "shape",
        "Part",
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
    _cube_group("shape", "Wide", "wide", "wideWidth"),
    _cube_group("shape", "GuideLine", "guideLine"),
    _cube_group("shape", "OffsetLine", "offsetLine"),
    _cube_group(
        "shape",
        "Transform",
        "rootSize",
        *(
            f"{space}{kind}{axis}"
            for space, axes in (("geo", "XYZ"), ("axis", "123"))
            for kind in ("Offset", "Rotate", "Scale")
            for axis in axes
        ),
        "size",
    ),
    _cube_group(
        "draw",
        "Template",
        "bodyTmp",
        "rateTmp",
        "invertTmp",
        "partTmp",
        "finTmp",
        "guideTmp",
        "offsetTmp",
    ),
    _cube_group(
        "draw", "Draw", "drawOnTop", "transparency", "drawStyle", "drawWidth"
    ),
    _cube_group(
        "color",
        "DrawOverride",
        "overrideEnabled",
        "overrideRGBColors",
        "overrideColor",
        *RGB_COMPONENTS,
        "overrideColorA",
    ),
)
_FOCUS_DISPLAY = _focus_group("Display", "showShape")
_FOCUS_RANGE = (
    _focus_group("Axis", "axis1", "axis2"),
    _focus_group("Offset", *_OFFSET_NAMES),
)

# 同じ役割の両版で共通のグループを再利用し、変形版だけ登録順に変形タイプを挿入する
_GROUPS: dict[tuple[str, bool], tuple[AttributeGroup, ...]] = {
    ("Cube", False): _CUBE_GROUPS,
    ("Cube", True): (
        _group(BdCtrlShpDeformableCube, "deform", "Deform", "deformType"),
        *_CUBE_GROUPS,
    ),
    (FOCUS_DEFINITION.name, False): (_FOCUS_DISPLAY, *_FOCUS_RANGE),
    (FOCUS_DEFINITION.name, True): (
        _FOCUS_DISPLAY,
        _group(
            BdCtrlShpDeformableFocusBoundingBox,
            "deform",
            "Deform",
            "deformType",
        ),
        *_FOCUS_RANGE,
    ),
}
_ATTRIBUTES = {
    key: {a.name: a for group in groups for a in group.attributes}
    for key, groups in _GROUPS.items()
}


def attribute_groups(
    shape_type: str, *, deformable: bool = False
) -> tuple[AttributeGroup, ...]:
    """本体またはフォーカス範囲の設定用属性グループを表示順で取得する。

    既存ノードやプラグインのロードは不要。接続用の変形入力は含まない。

    Args:
        shape_type: 本体は `"Cube"`、フォーカス範囲は `"FocusBoundingBox"`。
        deformable: `True` では `deformType` を含む変形版。既定は通常版。

    Raises:
        ValueError: 属性定義が未対応の形状を指定した場合。
    """
    try:
        return _GROUPS[shape_type, deformable]
    except KeyError:
        raise ValueError(
            f"属性定義が未対応の形状です: {shape_type!r}"
        ) from None


def attribute_definition(
    shape_type: str, name: str, *, deformable: bool = False
) -> AttributeDefinition:
    """グループに含まれる末端属性をロングネームで検索する。

    Args:
        shape_type: `attribute_groups()` に渡す形状名。
        name: `geoScaleX` など、親属性名を含めないロングネーム。
        deformable: `True` では `deformType` を含む変形版。既定は通常版。

    Raises:
        ValueError: 未対応の形状や対象外の属性を指定した場合。
    """
    attributes = _ATTRIBUTES.get((shape_type, deformable))
    if attributes is None:
        raise ValueError(f"属性定義が未対応の形状です: {shape_type!r}")
    try:
        return attributes[name]
    except KeyError:
        raise ValueError(
            f"{shape_type} 設定の対象外の属性です: {name}"
        ) from None
