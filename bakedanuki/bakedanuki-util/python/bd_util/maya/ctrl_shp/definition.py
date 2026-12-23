# coding: utf-8
"""本体とフォーカス範囲を役割別に分け、通常版と変形版を対応付ける。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

__all__ = [
    "ShapeDefinition",
    "FOCUS_DEFINITION",
    "shape_names",
    "shape_definition",
    "definition_for_node_type",
]


@dataclass(frozen=True, slots=True)
class ShapeDefinition:
    """同じ役割と形状を持つ通常版と変形版の定義。

    Attributes:
        name: `Cube` などの両版で共通の形状名。
        node_type: 通常版の Maya ノード型名。
        deformable_node_type: 変形版の Maya ノード型名。
        role: 本体は `main`、フォーカス範囲は `focus`。
    """

    name: str
    node_type: str
    deformable_node_type: str
    role: Literal["main", "focus"] = "main"

    def node_type_for(self, *, deformable: bool) -> str:
        """`deformable` が真なら変形版、偽なら通常版のノード型名を返す。"""
        return self.deformable_node_type if deformable else self.node_type


FOCUS_DEFINITION = ShapeDefinition(
    "FocusBoundingBox",
    "bdCtrlShp_FocusBoundingBox",
    "bdCtrlShp_DeformableFocusBoundingBox",
    role="focus",
)


# 配布ノードの型 ID 順に、本体として扱う形状だけを列挙する
_SHAPE_NAMES = (
    "Cube",
    "Square",
    "Line",
    "ColorCube",
    "ArcRadial",
    "ArcAxial",
    "CrossLine",
    "CrossLine3Axis",
    "ColorCornerCube",
    "ColorCrossLine3Axis",
    "ColorSphere",
    "Circle",
    "Sphere",
    "Diamond",
    "Triangle",
    "Octahedron",
    "Cylinder",
    "Capsule",
    "CrossArcRadial",
    "CrossArcAxial",
    "ArrowPlanar",
    "SquareArrowPlanar",
    "DiamondArrowPlanar",
    "CircleArrowPlanar",
    "SquareArrowAxial",
    "DiamondArrowAxial",
    "CircleArrowAxial",
    "ArrowSpatial",
    "SquareArrowSpatial",
    "DiamondArrowSpatial",
    "CircleArrowSpatial",
    "Gear",
)
_BY_NAME = {
    name: ShapeDefinition(
        name, f"bdCtrlShp_{name}", f"bdCtrlShp_Deformable{name}"
    )
    for name in _SHAPE_NAMES
}
_BY_NODE_TYPE = {
    node_type: definition
    for definition in (*_BY_NAME.values(), FOCUS_DEFINITION)
    for node_type in (definition.node_type, definition.deformable_node_type)
}


def shape_names() -> tuple[str, ...]:
    """プラグインをロードせず、認識できる本体の形状名を定義順に返す。"""
    return _SHAPE_NAMES


def shape_definition(name: str) -> ShapeDefinition:
    """形状名から本体の定義を取得する。

    Args:
        name: `shape_names()` に含まれる大文字・小文字を区別した形状名。

    Raises:
        ValueError: `name` が未定義の場合。
    """
    try:
        return _BY_NAME[name]
    except KeyError:
        raise ValueError(f"未定義の形状名です: {name!r}") from None


def definition_for_node_type(
    node_type: str, *, include_focus: bool = False
) -> ShapeDefinition | None:
    """Maya ノード型名から通常版・変形版で共通の定義を取得する。

    Args:
        node_type: `bdCtrlShp_Cube` などの正確なノード型名。
        include_focus: `True` で通常版と変形版のフォーカス範囲も照会する。

    Returns:
        対応する定義。対象外や未定義の型は `None`。
    """
    definition = _BY_NODE_TYPE.get(node_type)
    if not include_focus and definition is FOCUS_DEFINITION:
        return None
    return definition
