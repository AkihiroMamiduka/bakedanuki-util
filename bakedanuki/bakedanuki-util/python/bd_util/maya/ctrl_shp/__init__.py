# coding: utf-8
"""コントローラーシェイプの照会、通常版 Cube の属性編集と作成・削除・復元。"""

from .attribute_edit import (
    AttributeEditResult,
    AttributeTarget,
    attribute_editability,
)
from .attributes import (
    AttributeDefinition,
    AttributeGroup,
    AttributeValue,
    attribute_definition,
    attribute_groups,
)
from .definition import (
    ShapeDefinition,
    definition_for_node_type,
    shape_definition,
    shape_names,
)
from .facade import reset_attributes, set_attributes, set_shape
from .inspection import (
    ShapeState,
    focus_bounding_box,
    main_shape,
    shape_state,
    shape_states,
)
from .operation import ShapeChange, ShapePreview, preview_shape
from .settings import CubeSettings, attribute_values, capture_cube_settings

__all__ = [
    "ShapeDefinition",
    "definition_for_node_type",
    "shape_definition",
    "shape_names",
    "ShapeState",
    "focus_bounding_box",
    "main_shape",
    "shape_state",
    "shape_states",
    "AttributeValue",
    "AttributeDefinition",
    "AttributeGroup",
    "attribute_groups",
    "attribute_definition",
    "attribute_values",
    "AttributeTarget",
    "AttributeEditResult",
    "attribute_editability",
    "set_attributes",
    "reset_attributes",
    "ShapeChange",
    "ShapePreview",
    "preview_shape",
    "set_shape",
    "CubeSettings",
    "capture_cube_settings",
]
