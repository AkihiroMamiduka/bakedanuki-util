# coding: utf-8
"""本体の通常版・変形版で共有する形状名の定数と型。"""

from typing import Literal, TypeAlias

from .shapes.cube.definition import NAME as CUBE, Name as _Cube
from .shapes.square.definition import NAME as SQUARE, Name as _Square
from .shapes.line.definition import NAME as LINE, Name as _Line
from .shapes.color_cube.definition import (
    NAME as COLOR_CUBE,
    Name as _ColorCube,
)
from .shapes.arc_radial.definition import (
    NAME as ARC_RADIAL,
    Name as _ArcRadial,
)
from .shapes.arc_axial.definition import NAME as ARC_AXIAL, Name as _ArcAxial
from .shapes.cross_line.definition import (
    NAME as CROSS_LINE,
    Name as _CrossLine,
)
from .shapes.cross_line3_axis.definition import (
    NAME as CROSS_LINE3_AXIS,
    Name as _CrossLine3Axis,
)
from .shapes.color_corner_cube.definition import (
    NAME as COLOR_CORNER_CUBE,
    Name as _ColorCornerCube,
)
from .shapes.color_cross_line3_axis.definition import (
    NAME as COLOR_CROSS_LINE3_AXIS,
    Name as _ColorCrossLine3Axis,
)
from .shapes.color_sphere.definition import (
    NAME as COLOR_SPHERE,
    Name as _ColorSphere,
)
from .shapes.circle.definition import NAME as CIRCLE, Name as _Circle
from .shapes.sphere.definition import NAME as SPHERE, Name as _Sphere
from .shapes.diamond.definition import NAME as DIAMOND, Name as _Diamond
from .shapes.triangle.definition import NAME as TRIANGLE, Name as _Triangle
from .shapes.octahedron.definition import (
    NAME as OCTAHEDRON,
    Name as _Octahedron,
)
from .shapes.cylinder.definition import NAME as CYLINDER, Name as _Cylinder
from .shapes.capsule.definition import NAME as CAPSULE, Name as _Capsule
from .shapes.cross_arc_radial.definition import (
    NAME as CROSS_ARC_RADIAL,
    Name as _CrossArcRadial,
)
from .shapes.cross_arc_axial.definition import (
    NAME as CROSS_ARC_AXIAL,
    Name as _CrossArcAxial,
)
from .shapes.arrow_planar.definition import (
    NAME as ARROW_PLANAR,
    Name as _ArrowPlanar,
)
from .shapes.square_arrow_planar.definition import (
    NAME as SQUARE_ARROW_PLANAR,
    Name as _SquareArrowPlanar,
)
from .shapes.diamond_arrow_planar.definition import (
    NAME as DIAMOND_ARROW_PLANAR,
    Name as _DiamondArrowPlanar,
)
from .shapes.circle_arrow_planar.definition import (
    NAME as CIRCLE_ARROW_PLANAR,
    Name as _CircleArrowPlanar,
)
from .shapes.square_arrow_axial.definition import (
    NAME as SQUARE_ARROW_AXIAL,
    Name as _SquareArrowAxial,
)
from .shapes.diamond_arrow_axial.definition import (
    NAME as DIAMOND_ARROW_AXIAL,
    Name as _DiamondArrowAxial,
)
from .shapes.circle_arrow_axial.definition import (
    NAME as CIRCLE_ARROW_AXIAL,
    Name as _CircleArrowAxial,
)
from .shapes.arrow_spatial.definition import (
    NAME as ARROW_SPATIAL,
    Name as _ArrowSpatial,
)
from .shapes.square_arrow_spatial.definition import (
    NAME as SQUARE_ARROW_SPATIAL,
    Name as _SquareArrowSpatial,
)
from .shapes.diamond_arrow_spatial.definition import (
    NAME as DIAMOND_ARROW_SPATIAL,
    Name as _DiamondArrowSpatial,
)
from .shapes.circle_arrow_spatial.definition import (
    NAME as CIRCLE_ARROW_SPATIAL,
    Name as _CircleArrowSpatial,
)
from .shapes.gear.definition import NAME as GEAR, Name as _Gear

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

# 配布ノードの型 ID 順で `shape_names()` の列挙順と揃える
ShapeName: TypeAlias = Literal[
    _Cube,
    _Square,
    _Line,
    _ColorCube,
    _ArcRadial,
    _ArcAxial,
    _CrossLine,
    _CrossLine3Axis,
    _ColorCornerCube,
    _ColorCrossLine3Axis,
    _ColorSphere,
    _Circle,
    _Sphere,
    _Diamond,
    _Triangle,
    _Octahedron,
    _Cylinder,
    _Capsule,
    _CrossArcRadial,
    _CrossArcAxial,
    _ArrowPlanar,
    _SquareArrowPlanar,
    _DiamondArrowPlanar,
    _CircleArrowPlanar,
    _SquareArrowAxial,
    _DiamondArrowAxial,
    _CircleArrowAxial,
    _ArrowSpatial,
    _SquareArrowSpatial,
    _DiamondArrowSpatial,
    _CircleArrowSpatial,
    _Gear,
]
