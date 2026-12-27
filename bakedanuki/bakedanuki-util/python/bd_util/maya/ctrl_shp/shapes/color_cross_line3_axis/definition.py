# coding: utf-8
"""ColorCrossLine3Axis の通常版と変形版で共有する定義。"""

from pathlib import Path
from typing import Final, Literal, TypeAlias

from .._shape_definition import ShapeDefinition, main_definition

__all__ = ["Name", "NAME", "DEFINITION"]

Name: TypeAlias = Literal["ColorCrossLine3Axis"]
NAME: Final[Name] = "ColorCrossLine3Axis"
DEFINITION: Final[ShapeDefinition] = main_definition(
    NAME, Path(__file__).parent, scale_only=True
)
