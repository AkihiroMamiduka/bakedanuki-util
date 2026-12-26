# coding: utf-8
"""本体の形状名に対応する配布アイコンの絶対パス。"""

from pathlib import Path
from typing import Final

from . import names
from .definition import shape_definition

__all__ = [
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


def _path(name: names.ShapeName) -> Path:
    """形状定義と同じパスを画像の読み込みなしで取得する。"""
    return shape_definition(name).icon_path


CUBE: Final[Path] = _path(names.CUBE)
SQUARE: Final[Path] = _path(names.SQUARE)
LINE: Final[Path] = _path(names.LINE)
COLOR_CUBE: Final[Path] = _path(names.COLOR_CUBE)
ARC_RADIAL: Final[Path] = _path(names.ARC_RADIAL)
ARC_AXIAL: Final[Path] = _path(names.ARC_AXIAL)
CROSS_LINE: Final[Path] = _path(names.CROSS_LINE)
CROSS_LINE3_AXIS: Final[Path] = _path(names.CROSS_LINE3_AXIS)
COLOR_CORNER_CUBE: Final[Path] = _path(names.COLOR_CORNER_CUBE)
COLOR_CROSS_LINE3_AXIS: Final[Path] = _path(names.COLOR_CROSS_LINE3_AXIS)
COLOR_SPHERE: Final[Path] = _path(names.COLOR_SPHERE)
CIRCLE: Final[Path] = _path(names.CIRCLE)
SPHERE: Final[Path] = _path(names.SPHERE)
DIAMOND: Final[Path] = _path(names.DIAMOND)
TRIANGLE: Final[Path] = _path(names.TRIANGLE)
OCTAHEDRON: Final[Path] = _path(names.OCTAHEDRON)
CYLINDER: Final[Path] = _path(names.CYLINDER)
CAPSULE: Final[Path] = _path(names.CAPSULE)
CROSS_ARC_RADIAL: Final[Path] = _path(names.CROSS_ARC_RADIAL)
CROSS_ARC_AXIAL: Final[Path] = _path(names.CROSS_ARC_AXIAL)
ARROW_PLANAR: Final[Path] = _path(names.ARROW_PLANAR)
SQUARE_ARROW_PLANAR: Final[Path] = _path(names.SQUARE_ARROW_PLANAR)
DIAMOND_ARROW_PLANAR: Final[Path] = _path(names.DIAMOND_ARROW_PLANAR)
CIRCLE_ARROW_PLANAR: Final[Path] = _path(names.CIRCLE_ARROW_PLANAR)
SQUARE_ARROW_AXIAL: Final[Path] = _path(names.SQUARE_ARROW_AXIAL)
DIAMOND_ARROW_AXIAL: Final[Path] = _path(names.DIAMOND_ARROW_AXIAL)
CIRCLE_ARROW_AXIAL: Final[Path] = _path(names.CIRCLE_ARROW_AXIAL)
ARROW_SPATIAL: Final[Path] = _path(names.ARROW_SPATIAL)
SQUARE_ARROW_SPATIAL: Final[Path] = _path(names.SQUARE_ARROW_SPATIAL)
DIAMOND_ARROW_SPATIAL: Final[Path] = _path(names.DIAMOND_ARROW_SPATIAL)
CIRCLE_ARROW_SPATIAL: Final[Path] = _path(names.CIRCLE_ARROW_SPATIAL)
GEAR: Final[Path] = _path(names.GEAR)
