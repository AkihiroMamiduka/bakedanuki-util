# coding: utf-8
"""DiamondArrowAxial の通常版と変形版で共有する定義。"""

from pathlib import Path
from typing import Final, Literal, TypeAlias

from .._shape_definition import ShapeDefinition, main_definition

__all__ = ["Name", "NAME", "DEFINITION"]

Name: TypeAlias = Literal["DiamondArrowAxial"]
NAME: Final[Name] = "DiamondArrowAxial"
DEFINITION: Final[ShapeDefinition] = main_definition(
    NAME, Path(__file__).parent
)
