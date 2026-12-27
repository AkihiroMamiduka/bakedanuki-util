# coding: utf-8
"""Circle の通常版と変形版で共有する定義。"""

from pathlib import Path
from typing import Final, Literal, TypeAlias

from .._shape_definition import ShapeDefinition, main_definition

__all__ = ["Name", "NAME", "DEFINITION"]

Name: TypeAlias = Literal["Circle"]
NAME: Final[Name] = "Circle"
DEFINITION: Final[ShapeDefinition] = main_definition(
    NAME, Path(__file__).parent
)
