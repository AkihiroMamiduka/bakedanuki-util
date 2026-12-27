# coding: utf-8
"""本体とフォーカス範囲を役割別に分け、通常版と変形版を対応付ける。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import get_args

from . import names
from .names import ShapeName
from .shapes._shape_definition import ShapeDefinition
from .shapes.cube.definition import DEFINITION as _CUBE
from .shapes.square.definition import DEFINITION as _SQUARE
from .shapes.line.definition import DEFINITION as _LINE
from .shapes.color_cube.definition import DEFINITION as _COLOR_CUBE
from .shapes.arc_radial.definition import DEFINITION as _ARC_RADIAL
from .shapes.arc_axial.definition import DEFINITION as _ARC_AXIAL
from .shapes.cross_line.definition import DEFINITION as _CROSS_LINE
from .shapes.cross_line3_axis.definition import DEFINITION as _CROSS_LINE3_AXIS
from .shapes.color_corner_cube.definition import (
    DEFINITION as _COLOR_CORNER_CUBE,
)
from .shapes.color_cross_line3_axis.definition import (
    DEFINITION as _COLOR_CROSS_LINE3_AXIS,
)
from .shapes.color_sphere.definition import DEFINITION as _COLOR_SPHERE
from .shapes.circle.definition import DEFINITION as _CIRCLE
from .shapes.sphere.definition import DEFINITION as _SPHERE
from .shapes.diamond.definition import DEFINITION as _DIAMOND
from .shapes.triangle.definition import DEFINITION as _TRIANGLE
from .shapes.octahedron.definition import DEFINITION as _OCTAHEDRON
from .shapes.cylinder.definition import DEFINITION as _CYLINDER
from .shapes.capsule.definition import DEFINITION as _CAPSULE
from .shapes.cross_arc_radial.definition import DEFINITION as _CROSS_ARC_RADIAL
from .shapes.cross_arc_axial.definition import DEFINITION as _CROSS_ARC_AXIAL
from .shapes.arrow_planar.definition import DEFINITION as _ARROW_PLANAR
from .shapes.square_arrow_planar.definition import (
    DEFINITION as _SQUARE_ARROW_PLANAR,
)
from .shapes.diamond_arrow_planar.definition import (
    DEFINITION as _DIAMOND_ARROW_PLANAR,
)
from .shapes.circle_arrow_planar.definition import (
    DEFINITION as _CIRCLE_ARROW_PLANAR,
)
from .shapes.square_arrow_axial.definition import (
    DEFINITION as _SQUARE_ARROW_AXIAL,
)
from .shapes.diamond_arrow_axial.definition import (
    DEFINITION as _DIAMOND_ARROW_AXIAL,
)
from .shapes.circle_arrow_axial.definition import (
    DEFINITION as _CIRCLE_ARROW_AXIAL,
)
from .shapes.arrow_spatial.definition import DEFINITION as _ARROW_SPATIAL
from .shapes.square_arrow_spatial.definition import (
    DEFINITION as _SQUARE_ARROW_SPATIAL,
)
from .shapes.diamond_arrow_spatial.definition import (
    DEFINITION as _DIAMOND_ARROW_SPATIAL,
)
from .shapes.circle_arrow_spatial.definition import (
    DEFINITION as _CIRCLE_ARROW_SPATIAL,
)
from .shapes.gear.definition import DEFINITION as _GEAR

__all__ = [
    "ShapeDefinition",
    "ShapeCategory",
    "FOCUS_DEFINITION",
    "shape_names",
    "shape_categories",
    "shape_definition",
    "definition_for_node_type",
]


FOCUS_DEFINITION = ShapeDefinition(
    "FocusBoundingBox",
    "bdCtrlShp_FocusBoundingBox",
    "bdCtrlShp_DeformableFocusBoundingBox",
    role="focus",
)


@dataclass(frozen=True, slots=True)
class ShapeCategory:
    """形状の選択欄で通常版と変形版が共有するカテゴリ。

    Attributes:
        label: カテゴリの表示名。
        shape_names: カテゴリ内の表示順に並べた本体の形状名。
    """

    label: str
    shape_names: tuple[ShapeName, ...]


# 型 ID や変形入力の仕様と分けて、編集に使う形状の所属と順序をここで決める
_SHAPE_CATEGORIES = (
    ShapeCategory("1D", (names.LINE,)),
    ShapeCategory(
        "2D",
        (
            names.CROSS_LINE,
            names.TRIANGLE,
            names.SQUARE,
            names.DIAMOND,
            names.CIRCLE,
        ),
    ),
    ShapeCategory(
        "3D",
        (
            names.CROSS_LINE3_AXIS,
            names.CUBE,
            names.OCTAHEDRON,
            names.SPHERE,
            names.CYLINDER,
            names.CAPSULE,
        ),
    ),
    ShapeCategory(
        "円弧",
        (
            names.ARC_RADIAL,
            names.ARC_AXIAL,
            names.CROSS_ARC_RADIAL,
            names.CROSS_ARC_AXIAL,
        ),
    ),
    ShapeCategory(
        "矢印2D",
        (
            names.ARROW_PLANAR,
            names.SQUARE_ARROW_PLANAR,
            names.DIAMOND_ARROW_PLANAR,
            names.CIRCLE_ARROW_PLANAR,
        ),
    ),
    ShapeCategory(
        "矢印3D",
        (
            names.SQUARE_ARROW_AXIAL,
            names.DIAMOND_ARROW_AXIAL,
            names.CIRCLE_ARROW_AXIAL,
            names.ARROW_SPATIAL,
            names.SQUARE_ARROW_SPATIAL,
            names.DIAMOND_ARROW_SPATIAL,
            names.CIRCLE_ARROW_SPATIAL,
        ),
    ),
    ShapeCategory(
        "軸カラー",
        (
            names.COLOR_CUBE,
            names.COLOR_CORNER_CUBE,
            names.COLOR_CROSS_LINE3_AXIS,
            names.COLOR_SPHERE,
        ),
    ),
    ShapeCategory("設定", (names.GEAR,)),
)

# 型注釈と実行時の候補を同じ `Literal` から取得する
_SHAPE_NAMES: tuple[ShapeName, ...] = get_args(ShapeName)

# ディレクトリの走査を行わず、本体の定義を型 ID 順に集約する
_DEFINITIONS = (
    _CUBE,
    _SQUARE,
    _LINE,
    _COLOR_CUBE,
    _ARC_RADIAL,
    _ARC_AXIAL,
    _CROSS_LINE,
    _CROSS_LINE3_AXIS,
    _COLOR_CORNER_CUBE,
    _COLOR_CROSS_LINE3_AXIS,
    _COLOR_SPHERE,
    _CIRCLE,
    _SPHERE,
    _DIAMOND,
    _TRIANGLE,
    _OCTAHEDRON,
    _CYLINDER,
    _CAPSULE,
    _CROSS_ARC_RADIAL,
    _CROSS_ARC_AXIAL,
    _ARROW_PLANAR,
    _SQUARE_ARROW_PLANAR,
    _DIAMOND_ARROW_PLANAR,
    _CIRCLE_ARROW_PLANAR,
    _SQUARE_ARROW_AXIAL,
    _DIAMOND_ARROW_AXIAL,
    _CIRCLE_ARROW_AXIAL,
    _ARROW_SPATIAL,
    _SQUARE_ARROW_SPATIAL,
    _DIAMOND_ARROW_SPATIAL,
    _CIRCLE_ARROW_SPATIAL,
    _GEAR,
)
if tuple(item.name for item in _DEFINITIONS) != _SHAPE_NAMES:
    raise ValueError("本体の定義と ShapeName の登録内容または順序が異なります")

_BY_NAME = {definition.name: definition for definition in _DEFINITIONS}
_BY_NODE_TYPE = {
    node_type: definition
    for definition in (*_DEFINITIONS, FOCUS_DEFINITION)
    for node_type in (definition.node_type, definition.deformable_node_type)
}


def shape_names() -> tuple[ShapeName, ...]:
    """プラグインをロードせず、認識できる本体の形状名を定義順に返す。"""
    return _SHAPE_NAMES


def shape_categories() -> tuple[ShapeCategory, ...]:
    """編集可能な本体のカテゴリを表示順に返す。

    各カテゴリの `shape_names` を順に連結すると `editable_shape_names()` と
    同じ順序になります。削除や混在を示す項目は含みません。
    """
    return _SHAPE_CATEGORIES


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
