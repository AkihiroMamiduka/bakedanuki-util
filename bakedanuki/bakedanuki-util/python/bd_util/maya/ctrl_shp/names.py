# coding: utf-8
"""本体の通常版・変形版で共有する形状名の定数と型。"""

from typing import Final, Literal, TypeAlias

__all__ = [
    "ShapeName",
    "CUBE",
    "SQUARE",
    "LINE",
    "COLOR_CUBE",
    "ARC_RADIAL",
    "ARC_AXIAL",
    "CROSS_LINE",
    "CROSS_LINE3_AXIS",
    "COLOR_CORNER_CUBE",
    "COLOR_CROSS_LINE3_AXIS",
    "COLOR_SPHERE",
    "CIRCLE",
    "SPHERE",
    "DIAMOND",
    "TRIANGLE",
    "OCTAHEDRON",
    "CYLINDER",
    "CAPSULE",
    "CROSS_ARC_RADIAL",
    "CROSS_ARC_AXIAL",
    "ARROW_PLANAR",
    "SQUARE_ARROW_PLANAR",
    "DIAMOND_ARROW_PLANAR",
    "CIRCLE_ARROW_PLANAR",
    "SQUARE_ARROW_AXIAL",
    "DIAMOND_ARROW_AXIAL",
    "CIRCLE_ARROW_AXIAL",
    "ARROW_SPATIAL",
    "SQUARE_ARROW_SPATIAL",
    "DIAMOND_ARROW_SPATIAL",
    "CIRCLE_ARROW_SPATIAL",
    "GEAR",
]

# 各定数の型を文字列リテラルまで推論できるようにする
CUBE: Final = "Cube"
SQUARE: Final = "Square"
LINE: Final = "Line"
COLOR_CUBE: Final = "ColorCube"
ARC_RADIAL: Final = "ArcRadial"
ARC_AXIAL: Final = "ArcAxial"
CROSS_LINE: Final = "CrossLine"
CROSS_LINE3_AXIS: Final = "CrossLine3Axis"
COLOR_CORNER_CUBE: Final = "ColorCornerCube"
COLOR_CROSS_LINE3_AXIS: Final = "ColorCrossLine3Axis"
COLOR_SPHERE: Final = "ColorSphere"
CIRCLE: Final = "Circle"
SPHERE: Final = "Sphere"
DIAMOND: Final = "Diamond"
TRIANGLE: Final = "Triangle"
OCTAHEDRON: Final = "Octahedron"
CYLINDER: Final = "Cylinder"
CAPSULE: Final = "Capsule"
CROSS_ARC_RADIAL: Final = "CrossArcRadial"
CROSS_ARC_AXIAL: Final = "CrossArcAxial"
ARROW_PLANAR: Final = "ArrowPlanar"
SQUARE_ARROW_PLANAR: Final = "SquareArrowPlanar"
DIAMOND_ARROW_PLANAR: Final = "DiamondArrowPlanar"
CIRCLE_ARROW_PLANAR: Final = "CircleArrowPlanar"
SQUARE_ARROW_AXIAL: Final = "SquareArrowAxial"
DIAMOND_ARROW_AXIAL: Final = "DiamondArrowAxial"
CIRCLE_ARROW_AXIAL: Final = "CircleArrowAxial"
ARROW_SPATIAL: Final = "ArrowSpatial"
SQUARE_ARROW_SPATIAL: Final = "SquareArrowSpatial"
DIAMOND_ARROW_SPATIAL: Final = "DiamondArrowSpatial"
CIRCLE_ARROW_SPATIAL: Final = "CircleArrowSpatial"
GEAR: Final = "Gear"

# 配布ノードの型 ID 順で `shape_names()` の列挙順と揃える
ShapeName: TypeAlias = Literal[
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
]
