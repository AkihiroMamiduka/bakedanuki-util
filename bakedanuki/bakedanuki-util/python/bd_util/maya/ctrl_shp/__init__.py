# coding: utf-8
"""本体とフォーカス範囲の照会、通常版・変形版の置換と設定の復元。"""

from . import names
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
    FOCUS_DEFINITION,
    ShapeDefinition,
    definition_for_node_type,
    shape_definition,
    shape_names,
)
from .deform_inputs import DeformInputs, DeformInputState
from .deformation import (
    DeformConnection,
    DeformationSettings,
    capture_deformation_settings,
)
from .facade import (
    add_values,
    delete_shapes,
    divide_values,
    move_focus_first,
    multiply_values,
    negate_values,
    reset_values,
    set_deformable,
    set_focus,
    set_shape,
    set_values,
)
from .focus_range import FocusFitMode, base_bounds, fit_focus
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
from .names import ShapeName
from .operation import (
    ShapeChange,
    ShapePreview,
    ShapeQuery,
    ShapeRole,
    preview_deformable,
    preview_delete_shapes,
    preview_focus,
    preview_move_focus_first,
    preview_shape,
)
from .settings import (
    ControllerSettings,
    FocusSettings,
    MainSettings,
    MainValueMemory,
    capture_focus_settings,
    capture_main_settings,
    capture_settings,
    get_values,
)
from .value_drag_edit import ValueDragEdit
from .value_scale_edit import ValueScaleEdit

__all__ = [
    "names",
    "ShapeName",
    "ShapeDefinition",
    "FOCUS_DEFINITION",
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
    "ShapeRole",
    "preview_deformable",
    "set_deformable",
    "preview_focus",
    "set_focus",
    "FocusFitMode",
    "base_bounds",
    "fit_focus",
    "preview_move_focus_first",
    "move_focus_first",
    "preview_shape",
    "preview_delete_shapes",
    "delete_shapes",
    "set_shape",
    "MainSettings",
    "MainValueMemory",
    "FocusSettings",
    "ControllerSettings",
    "DeformationSettings",
    "DeformInputs",
    "DeformInputState",
    "DeformConnection",
    "capture_main_settings",
    "capture_focus_settings",
    "capture_settings",
    "capture_deformation_settings",
]
