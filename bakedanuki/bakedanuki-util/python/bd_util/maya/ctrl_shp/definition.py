# coding: utf-8
"""本体とフォーカス範囲を役割別に分け、通常版と変形版を対応付ける。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, get_args

from . import names
from .names import ShapeName

__all__ = [
    "ShapeDefinition",
    "ShapeCategory",
    "FOCUS_DEFINITION",
    "shape_names",
    "shape_categories",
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

    @property
    def icon_path(self) -> Path:
        """本体の通常版・変形版で共有する配布アイコンの絶対パスを返す。

        Raises:
            ValueError: フォーカス範囲または未定義の形状名の場合。
        """
        if self.role != "main" or self.name not in _ICON_PATHS:
            raise ValueError(
                f"本体のアイコンが定義されていません: {self.name!r}"
            )
        return _ICON_PATHS[self.name]

    @property
    def scale_only(self) -> bool:
        """変形版の入力が `deformScale` とその成分に限られる場合に真を返す。"""
        return self.name in _SCALE_ONLY

    @property
    def has_deform_type(self) -> bool:
        """変形版で `deformType` を選択できる場合に真を返す。"""
        return not self.scale_only

    def node_type_for(self, *, deformable: bool) -> str:
        """`deformable` が真なら変形版、偽なら通常版のノード型名を返す。"""
        return self.deformable_node_type if deformable else self.node_type


FOCUS_DEFINITION = ShapeDefinition(
    "FocusBoundingBox",
    "bdCtrlShp_FocusBoundingBox",
    "bdCtrlShp_DeformableFocusBoundingBox",
    role="focus",
)


_SCALE_ONLY = (
    names.COLOR_CUBE,
    names.COLOR_CORNER_CUBE,
    names.COLOR_CROSS_LINE3_AXIS,
    names.COLOR_SPHERE,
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
_ICON_DIR = Path(__file__).absolute().with_name("icons")
_ICON_PATHS: dict[str, Path] = {
    name: _ICON_DIR / f"{name}.png" for name in _SHAPE_NAMES
}
_BY_NAME: dict[str, ShapeDefinition] = {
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
