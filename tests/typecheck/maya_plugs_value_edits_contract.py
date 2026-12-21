# coding: utf-8
"""異種属性の一括入力でbinding型と値型の対応が辿れることを固定する。"""

from collections.abc import Sequence
from typing import assert_type

from bd_util.maya.ui import (
    MayaArithmeticEdit,
    MayaBoolPlugsBinding,
    MayaBoolValueEdit,
    MayaEnumPlugsBinding,
    MayaEnumValueEdit,
    MayaFloatPlugsBinding,
    MayaFloatValueEdit,
    MayaFloatOffsetEdit,
    MayaFloatRoundEdit,
    MayaIntPlugsBinding,
    MayaIntValueEdit,
    MayaIntOffsetEdit,
    MayaPlugsDragEdit,
    MayaPlugsValueEdit,
    MayaStringPlugsBinding,
    MayaStringValueEdit,
    apply_plugs_values,
    can_negate_plugs_values,
    negate_plugs_values,
    resolve_bool_plug,
    resolve_enum_plug,
    resolve_float_plug,
    resolve_int_plug,
    resolve_string_plug,
)
from bd_util.ui import ArithmeticOperator

bool_edit = MayaBoolValueEdit(
    MayaBoolPlugsBinding([resolve_bool_plug("node", "visibility")]), False
)
float_edit = MayaFloatValueEdit(
    MayaFloatPlugsBinding([resolve_float_plug("node", "translateX")]), 5.0
)
int_edit = MayaIntValueEdit(
    MayaIntPlugsBinding([resolve_int_plug("node", "count")]), 5
)
scale = MayaArithmeticEdit(int_edit.binding, "*=", 0.5)
add = MayaArithmeticEdit(float_edit.binding, "+=", 1.0)
enum_edit = MayaEnumValueEdit(
    MayaEnumPlugsBinding([resolve_enum_plug("node", "rotateOrder")]), 5
)
string_edit = MayaStringValueEdit(
    MayaStringPlugsBinding([resolve_string_plug("node", "caption")]),
    "text",
)
assert_type(bool_edit.binding, MayaBoolPlugsBinding)
assert_type(bool_edit.value, bool)
assert_type(float_edit.binding, MayaFloatPlugsBinding)
assert_type(float_edit.value, float)
assert_type(int_edit.binding, MayaIntPlugsBinding)
assert_type(int_edit.value, int)
int_offset = MayaIntOffsetEdit(int_edit.binding, 1)
assert_type(int_offset.binding, MayaIntPlugsBinding)
assert_type(int_offset.offset, int)
float_offset = MayaFloatOffsetEdit(float_edit.binding, 1.0)
assert_type(float_offset.binding, MayaFloatPlugsBinding)
assert_type(float_offset.offset, float)
float_round = MayaFloatRoundEdit(float_edit.binding, 2)
assert_type(float_round.binding, MayaFloatPlugsBinding)
assert_type(float_round.decimals, int)
assert_type(enum_edit.binding, MayaEnumPlugsBinding)
assert_type(enum_edit.value, int)
assert_type(string_edit.binding, MayaStringPlugsBinding)
assert_type(string_edit.value, str)

numeric_bindings = (int_edit.binding, float_edit.binding)
drag = MayaPlugsDragEdit(numeric_bindings, steps=(1, 0.5))
assert_type(drag.preview_steps(2), None)
assert_type(drag.preview_deltas((-3, 0.125)), None)
assert_type(drag.minimum, float | None)
assert_type(drag.maximum, float | None)
assert_type(drag.preview_factor(1.5), float)
assert_type(drag.commit(), bool)
assert_type(MayaPlugsDragEdit([bool_edit.binding]).preview_bool(None), None)
assert_type(MayaPlugsDragEdit([enum_edit.binding]).cancel(), None)
assert_type(can_negate_plugs_values(numeric_bindings), bool)
assert_type(negate_plugs_values(numeric_bindings), bool)


def apply_edits(edits: Sequence[MayaPlugsValueEdit]) -> bool:
    """型の異なる入力列とbool戻り値を公開APIへ受け渡す。"""
    assert_type(apply_plugs_values(edits), bool)
    for edit in edits:
        if isinstance(edit, MayaArithmeticEdit):
            assert_type(
                edit.binding, MayaFloatPlugsBinding | MayaIntPlugsBinding
            )
            assert_type(edit.operator, ArithmeticOperator)
            assert_type(edit.operand, int | float)
        elif isinstance(edit, MayaBoolValueEdit):
            assert_type(edit.binding, MayaBoolPlugsBinding)
            assert_type(edit.value, bool)
        elif isinstance(edit, MayaFloatValueEdit):
            assert_type(edit.binding, MayaFloatPlugsBinding)
            assert_type(edit.value, float)
        elif isinstance(edit, MayaFloatOffsetEdit):
            assert_type(edit.binding, MayaFloatPlugsBinding)
            assert_type(edit.offset, float)
        elif isinstance(edit, MayaFloatRoundEdit):
            assert_type(edit.binding, MayaFloatPlugsBinding)
            assert_type(edit.decimals, int)
        elif isinstance(edit, MayaIntValueEdit):
            assert_type(edit.binding, MayaIntPlugsBinding)
            assert_type(edit.value, int)
        elif isinstance(edit, MayaIntOffsetEdit):
            assert_type(edit.binding, MayaIntPlugsBinding)
            assert_type(edit.offset, int)
        elif isinstance(edit, MayaEnumValueEdit):
            assert_type(edit.binding, MayaEnumPlugsBinding)
            assert_type(edit.value, int)
        else:
            assert_type(edit.binding, MayaStringPlugsBinding)
            assert_type(edit.value, str)
    return apply_plugs_values(edits)


assert_type(
    apply_edits([bool_edit, float_edit, int_edit, enum_edit, string_edit]),
    bool,
)
assert_type(
    apply_plugs_values((float_edit, float_offset, float_round, enum_edit)),
    bool,
)
assert_type(apply_plugs_values([scale, add]), bool)
