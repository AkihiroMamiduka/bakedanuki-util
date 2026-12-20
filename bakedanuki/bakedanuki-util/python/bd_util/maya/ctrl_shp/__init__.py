# coding: utf-8
"""コントローラーシェイプの照会、通常版 Cube の属性編集と作成・削除・復元。"""

from .attribute_edit import (
    AttributeEditResult,
    AttributeTarget,
    attribute_editability,
    can_negate_values,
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
from .facade import (
    add_values,
    divide_values,
    multiply_values,
    negate_values,
    reset_values,
    set_shape,
    set_values,
)
from .inspection import (
    ShapeNode,
    ShapeState,
    ShapeSummary,
    focus_bounding_box,
    main_shape,
    shape_state,
    shape_states,
    shape_summary,
)
from .operation import ShapeChange, ShapePreview, ShapeQuery, preview_shape
from .settings import CubeSettings, capture_cube_settings, get_values
from .value_drag_edit import ValueDragEdit
from .value_scale_edit import ValueScaleEdit

__all__ = [
    "ShapeDefinition",
    "definition_for_node_type",
    "shape_definition",
    "shape_names",
    "ShapeState",
    "ShapeNode",
    "ShapeSummary",
    "shape_summary",
    "focus_bounding_box",
    "main_shape",
    "shape_state",
    "shape_states",
    "AttributeValue",
    "AttributeDefinition",
    "AttributeGroup",
    "attribute_groups",
    "attribute_definition",
    "AttributeTarget",
    "AttributeEditResult",
    "ValueDragEdit",
    "ValueScaleEdit",
    "attribute_editability",
    "can_negate_values",
    "get_values",
    "set_values",
    "add_values",
    "multiply_values",
    "divide_values",
    "negate_values",
    "reset_values",
    "ShapeChange",
    "ShapePreview",
    "ShapeQuery",
    "preview_shape",
    "set_shape",
    "CubeSettings",
    "capture_cube_settings",
]
