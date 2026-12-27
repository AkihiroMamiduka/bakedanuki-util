# coding: utf-8
"""ColorCornerCube の通常版と変形版で共有する定義。"""

from typing import Final, Literal, TypeAlias

from .._shape_definition import ShapeDefinition, main_definition

__all__ = ["Name", "NAME", "DEFINITION"]

Name: TypeAlias = Literal["ColorCornerCube"]
NAME: Final[Name] = "ColorCornerCube"
DEFINITION: Final[ShapeDefinition] = main_definition(NAME, scale_only=True)
