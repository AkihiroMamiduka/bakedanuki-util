# coding: utf-8
"""ArrowSpatial の通常版と変形版で共有する定義。"""

from pathlib import Path
from typing import Final, Literal, TypeAlias

from .._shape_definition import ShapeDefinition, main_definition

__all__ = ["Name", "NAME", "DEFINITION"]

Name: TypeAlias = Literal["ArrowSpatial"]
NAME: Final[Name] = "ArrowSpatial"
DEFINITION: Final[ShapeDefinition] = main_definition(
    NAME, Path(__file__).parent
)
