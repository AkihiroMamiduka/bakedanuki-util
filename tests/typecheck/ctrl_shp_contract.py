# coding: utf-8
"""個別形状の定義、役割別の取得結果、変更の事前確認と実行の型を固定する。"""

from collections.abc import Mapping
from pathlib import Path
from typing import Literal, assert_type

from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp.shapes import cube as cube_definition
from bd_util.ui import qt

_FocusBox = (
    bdu.node_types.BdCtrlShpFocusBoundingBox
    | bdu.node_types.BdCtrlShpDeformableFocusBoundingBox
)


def check_ctrl_shp(bd_nodes: bdu.Nodes) -> None:
    """リグ構築で使う名前と既存ノードから具体型を辿れることを確認する。"""
    assert_type(ctrl_shp.shape_names(), tuple[ctrl_shp.ShapeName, ...])
    categories = ctrl_shp.shape_categories()
    assert_type(categories, tuple[ctrl_shp.ShapeCategory, ...])
    assert_type(categories[0].label, str)
    assert_type(categories[0].shape_names, tuple[ctrl_shp.ShapeName, ...])
    assert_type(
        ctrl_shp.editable_shape_names(), tuple[ctrl_shp.ShapeName, ...]
    )
    assert_type(cube_definition.NAME, cube_definition.Name)
    assert_type(cube_definition.DEFINITION, ctrl_shp.ShapeDefinition)
    assert_type(ctrl_shp.names.CUBE, Literal["Cube"])
    assert_type(ctrl_shp.names.COLOR_CORNER_CUBE, Literal["ColorCornerCube"])
    assert_type(ctrl_shp.names.CROSS_LINE3_AXIS, Literal["CrossLine3Axis"])
    assert_type(ctrl_shp.icons.CUBE, Path)
    assert_type(ctrl_shp.icons.COLOR_CORNER_CUBE, Path)
    assert_type(ctrl_shp.icons.CROSS_LINE3_AXIS, Path)
    group: ctrl_shp.LineGroup = "OffsetLine"
    assert_type(
        ctrl_shp.line_condition_attributes("Cube", group), tuple[str, ...]
    )
    assert_type(
        ctrl_shp.line_is_effective(
            "Line", "GuideLine", {"wide": False, "wideWidth": 0.05}
        ),
        bool,
    )
    assert_type(ctrl_shp.line_is_effective("Cube", group, om.MObject()), bool)
    for name in ctrl_shp.shape_names():
        assert_type(name, ctrl_shp.ShapeName)
        definition = ctrl_shp.shape_definition(name)
        assert_type(definition.icon_path, Path)
        assert_type(definition.scale_only, bool)
        assert_type(definition.has_deform_type, bool)
        item = ctrl_shp.MainSettings("body", (), shape_type=name)
        assert_type(item.shape_type, ctrl_shp.ShapeName)
        assert_type(
            ctrl_shp.MainValueMemory().transfer_values(item, shape_type=name),
            tuple[
                dict[str, ctrl_shp.AttributeValue], ctrl_shp.MainValueMemory
            ],
        )
    memory: dict[str, ctrl_shp.MainValueMemory] = {}
    assert_type(
        ctrl_shp.set_shape(
            "arm", shape_type=ctrl_shp.names.CIRCLE, value_memory=memory
        ),
        None,
    )
    cube = assert_type(
        ctrl_shp.shape_definition("Cube"), ctrl_shp.ShapeDefinition
    )
    assert_type(
        ctrl_shp.definition_for_node_type(cube.deformable_node_type),
        ctrl_shp.ShapeDefinition | None,
    )
    joint = bd_nodes.existing.joint("joint")
    inputs = assert_type(
        ctrl_shp.DeformInputs(role="focus"), ctrl_shp.DeformInputs
    )
    for entry in assert_type(
        inputs.states(joint, "ctrl"), tuple[ctrl_shp.DeformInputState, ...]
    ):
        assert_type(entry.shape, om.MObject)
        assert_type(entry.settings, ctrl_shp.DeformationSettings)
        assert_type(entry.scale_only, bool)
        scale = assert_type(
            entry.settings.for_scale(), ctrl_shp.DeformationSettings
        )
        assert_type(
            entry.settings.with_scale_from(scale), ctrl_shp.DeformationSettings
        )
        assert_type(
            entry.mode("deformScale"),
            Literal["compound", "components", "mixed"],
        )
        candidate = assert_type(
            entry.candidate("deformScaleX"), ctrl_shp.DeformConnection | None
        )
        if candidate is not None:
            assert_type(candidate.source_plug(), om.MPlug | None)
            assert_type(
                candidate.source_plug(skip_conversion=False), om.MPlug | None
            )
    assert_type(
        inputs.set_sources(
            joint, sources={"deformScaleX": "driver.sx", "deformScaleY": None}
        ),
        None,
    )
    assert_type(
        inputs.mode(joint, group="deformRotate"),
        Literal["compound", "components", "mixed"] | None,
    )
    assert_type(
        inputs.candidate(joint.m_obj, destination="deformScaleX"),
        ctrl_shp.DeformConnection | None,
    )
    assert_type(inputs.set_type("ctrl", joint, deform_type=3), None)
    assert_type(
        inputs.set_mode(joint, group="deformScale", mode="components"), None
    )
    assert_type(
        inputs.connect(
            joint, destination="deformScaleX", source="driver.scaleX"
        ),
        None,
    )
    assert_type(inputs.disconnect(joint, destination="deformScaleX"), None)
    assert_type(inputs.reconnect(joint, destination="deformScaleX"), None)
    assert_type(inputs.reset(joint, destination="deformScale"), None)
    assert_type(inputs.remap_sources({}), None)
    assert_type(
        inputs.copy_from_main(joint, "ctrl", source=ctrl_shp.DeformInputs()),
        None,
    )
    assert_type(ctrl_shp.base_bounds(joint), om.MBoundingBox)
    assert_type(
        ctrl_shp.fit_focus(joint, "ctrl", mode="center"),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        inputs.remember_restored(
            joint,
            "ctrl",
            settings={joint.full_path: ctrl_shp.DeformationSettings(1)},
        ),
        None,
    )
    assert_type(
        inputs.restore(
            joint,
            settings={joint.full_path: ctrl_shp.DeformationSettings(0)},
        ),
        None,
    )
    summary = assert_type(ctrl_shp.shape_summary(joint), ctrl_shp.ShapeSummary)
    assert_type(summary.controller, om.MObject)
    assert_type(summary.controller_name, str)
    assert_type(summary.controller_path, str)
    assert_type(summary.main_shapes, tuple[ctrl_shp.ShapeNode, ...])
    assert_type(summary.focus_bounding_boxes, tuple[om.MObject, ...])
    assert_type(summary.first_shape_index, int | None)
    assert_type(summary.focus_is_first, bool | None)
    assert_type(summary.shape_for_role("focus"), ctrl_shp.ShapeNode | None)
    assert_type(summary.to_state(), ctrl_shp.ShapeState)
    assert_type(
        inputs.remember_restored_for_summaries(summary, settings={}), None
    )
    for node in summary.main_shapes:
        assert_type(node.m_obj, om.MObject)
        assert_type(node.node_type, str)
        assert_type(node.shape_type, ctrl_shp.ShapeName | None)
        assert_type(node.deformable, bool)
    state = assert_type(ctrl_shp.shape_state(joint), ctrl_shp.ShapeState)
    assert_type(
        ctrl_shp.shape_states("ctrl", joint, joint.m_obj),
        tuple[ctrl_shp.ShapeState, ...],
    )
    assert_type(state.controller_name, str)
    assert_type(state.controller_path, str)
    assert_type(state.definition, ctrl_shp.ShapeDefinition | None)
    assert_type(state.shape_type, ctrl_shp.ShapeName | None)
    assert_type(state.deformable, bool | None)
    assert_type(state.focus_deformable, bool | None)
    assert_type(state.focus_is_first, bool | None)
    assert_type(state.has_focus_bounding_box, bool)
    assert_type(state.main_shapes, tuple[bdu.node_types.Shape, ...])
    assert_type(
        state.focus_bounding_boxes,
        tuple[_FocusBox, ...],
    )
    assert_type(state.main_shape, bdu.node_types.Shape | None)
    assert_type(
        state.focus_bounding_box,
        _FocusBox | None,
    )
    main = ctrl_shp.main_shape("ctrl")
    assert_type(main, bdu.node_types.Shape | None)
    if isinstance(main, bdu.node_types.BdCtrlShpCube):
        assert_type(main.full_path, str)
        assert_type(main.geoScaleX.get(), float)
        settings = assert_type(
            ctrl_shp.capture_main_settings(main), ctrl_shp.MainSettings
        )
        assert_type(settings.name, str)
        assert_type(settings.shape_type, ctrl_shp.ShapeName)
        assert_type(ctrl_shp.set_shape(joint, shape_type=None), None)
        assert_type(
            ctrl_shp.set_shape(
                joint,
                shape_type=ctrl_shp.names.CUBE,
                main_settings={joint.full_path: settings},
            ),
            None,
        )
    focus = assert_type(
        ctrl_shp.focus_bounding_box(joint),
        _FocusBox | None,
    )
    if focus is not None:
        assert_type(focus.showShape.get(), bool)
        if main is not None:
            saved = ctrl_shp.capture_focus_settings(focus)
            body = ctrl_shp.capture_main_settings(main)
            path = joint.full_path
            old = om.MObjectHandle(main.m_obj)
            old_box = om.MObjectHandle(focus.m_obj)
            assert_type(
                ctrl_shp.set_shape(joint, shape_type=None, on_deleted=print),
                None,
            )
            assert_type(
                ctrl_shp.set_shape(
                    joint,
                    shape_type="Cube",
                    main_settings={path: body},
                    focus_settings={path: saved},
                    originals={path: old},
                    focus_originals={path: old_box},
                ),
                None,
            )
    if isinstance(focus, bdu.node_types.BdCtrlShpDeformableFocusBoundingBox):
        assert_type(focus.deformType.get(), int)
        focus_inputs = ctrl_shp.capture_deformation_settings(focus)
        assert_type(
            ctrl_shp.set_deformable(
                joint,
                role="focus",
                deformable=False,
                retained_inputs={om.MObjectHandle(focus.m_obj): focus_inputs},
            ),
            None,
        )
    if isinstance(main, bdu.node_types.BdCtrlShpDeformableCube):
        saved_inputs = ctrl_shp.capture_deformation_settings(main)
        assert_type(
            ctrl_shp.set_shape(
                "ctrl",
                shape_type="Cube",
                deformable=False,
                retained_inputs={om.MObjectHandle(main.m_obj): saved_inputs},
            ),
            None,
        )


def check_icon_capture_settings() -> None:
    """撮影条件の取得と JSON の往復で形状名や属性値の型を保つ。"""
    definition = ctrl_shp.shape_definition(ctrl_shp.names.CUBE)
    assert_type(definition.icon_capture_settings_path, Path)
    settings = assert_type(
        ctrl_shp.icon_capture_settings(ctrl_shp.names.CUBE),
        ctrl_shp.IconCaptureSettings,
    )
    assert_type(settings.shape_type, ctrl_shp.ShapeName)
    assert_type(settings.azimuth, float)
    assert_type(settings.elevation, float)
    assert_type(settings.roll, float)
    assert_type(settings.attributes, Mapping[str, ctrl_shp.AttributeValue])
    assert_type(settings.line_width_ratio, float | None)
    assert_type(settings.to_dict(), dict[str, object])
    assert_type(
        ctrl_shp.icon_capture.development_root(settings.shape_type), Path
    )
    assert_type(
        ctrl_shp.icon_capture.publish_command(settings.shape_type),
        tuple[str, ...],
    )
    assert_type(
        ctrl_shp.icon_capture.save_settings(settings.shape_type, settings),
        Path,
    )
    text = assert_type(settings.to_json(), str)
    assert_type(
        ctrl_shp.IconCaptureSettings.from_json(text),
        ctrl_shp.IconCaptureSettings,
    )


def check_icon_capture(panel: str) -> None:
    """撮影順と専用ビューから取得する画像の型を固定する。"""
    source = assert_type(
        ctrl_shp.icon_capture.resolve_source("arm"), om.MObject
    )
    assert_type(ctrl_shp.icon_capture.resolve_source(source), om.MObject)
    assert_type(
        ctrl_shp.icon_capture.apply_settings(
            source,
            "|persp",
            ctrl_shp.icon_capture_settings(ctrl_shp.names.CUBE),
        ),
        None,
    )
    assert_type(
        ctrl_shp.icon_capture.settings_from_camera(source, "|persp"),
        ctrl_shp.IconCaptureSettings,
    )
    assert_type(
        ctrl_shp.icon_capture.settings_from_camera(
            source, "|persp", panel=panel
        ),
        ctrl_shp.IconCaptureSettings,
    )
    assert_type(
        ctrl_shp.icon_capture.settings_from_source(
            source, azimuth=32, elevation=24, roll=5
        ),
        ctrl_shp.IconCaptureSettings,
    )
    names = assert_type(
        ctrl_shp.icon_capture.shape_order(ctrl_shp.names.CUBE),
        tuple[ctrl_shp.ShapeName, ...],
    )
    assert_type(
        ctrl_shp.icon_capture.capture_preview(
            panel, ctrl_shp.icon_capture_settings(names[0])
        ),
        qt.QImage,
    )
    with ctrl_shp.icon_capture.session(panel) as capture:
        image = assert_type(
            capture(ctrl_shp.icon_capture_settings(names[0])), qt.QImage
        )
    assert_type(ctrl_shp.icon_capture.preview_image(image, 16), qt.QImage)


def check_controller_settings() -> None:
    """本体とフォーカスの設定を別々に辿り、変形入力を共通の型で扱える。"""
    definition = assert_type(
        ctrl_shp.FOCUS_DEFINITION, ctrl_shp.ShapeDefinition
    )
    assert_type(definition.role, Literal["main", "focus"])
    node_type = assert_type(definition.node_type_for(deformable=True), str)
    assert_type(
        ctrl_shp.definition_for_node_type(node_type, include_focus=True),
        ctrl_shp.ShapeDefinition | None,
    )
    assert_type(
        ctrl_shp.attribute_groups(definition.name, deformable=True),
        tuple[ctrl_shp.AttributeGroup, ...],
    )
    assert_type(
        ctrl_shp.attribute_definition(
            definition.name, "deformType", deformable=True
        ),
        ctrl_shp.AttributeDefinition,
    )
    focus = ctrl_shp.focus_bounding_box("arm")
    if focus is not None:
        assert_type(
            ctrl_shp.capture_focus_settings(focus), ctrl_shp.FocusSettings
        )
        if isinstance(
            focus, bdu.node_types.BdCtrlShpDeformableFocusBoundingBox
        ):
            assert_type(
                ctrl_shp.capture_deformation_settings(focus),
                ctrl_shp.DeformationSettings,
            )
    for item in assert_type(
        ctrl_shp.capture_settings("arm", "hand"),
        tuple[ctrl_shp.ControllerSettings, ...],
    ):
        assert_type(item.controller_path, str)
        assert_type(item.main, ctrl_shp.MainSettings | None)
        assert_type(item.focus, ctrl_shp.FocusSettings | None)
        for shape in (item.main, item.focus):
            if shape is None:
                continue
            assert_type(shape.name, str)
            assert_type(shape.original_uuid, str)
            assert_type(shape.deformable, bool)
            assert_type(shape.node_type, str)
            assert_type(
                shape.values, tuple[tuple[str, ctrl_shp.AttributeValue], ...]
            )
            deform = assert_type(
                shape.deformation, ctrl_shp.DeformationSettings | None
            )
            if deform is None:
                continue
            assert_type(deform.deform_type, int)
            assert_type(
                deform.connection_mode("deformScale"),
                Literal["compound", "components", "mixed"] | None,
            )
            for connection in deform.connections:
                assert_type(connection, ctrl_shp.DeformConnection)
                assert_type(connection.source_uuid, str)
                assert_type(
                    connection.remap_source(), ctrl_shp.DeformConnection
                )
                assert_type(connection.source_node, om.MObjectHandle)
                assert_type(connection.source_name, str)
                assert_type(connection.source_path, str)
                assert_type(connection.destination, str)


def check_attribute_queries() -> None:
    """属性の所属と定義、実際の本体から得る末端の値の型を固定する。"""
    assert_type(ctrl_shp.attribute_group_names("shape"), tuple[str, ...])
    groups = assert_type(
        ctrl_shp.attribute_groups("Cube"), tuple[ctrl_shp.AttributeGroup, ...]
    )
    assert_type(groups[0].name, str)
    assert_type(
        groups[0].category,
        Literal["shape", "draw", "color", "focus", "deform"],
    )
    assert_type(groups[0].attributes, tuple[ctrl_shp.AttributeDefinition, ...])
    attr = assert_type(
        ctrl_shp.attribute_definition("Cube", "axis1"),
        ctrl_shp.AttributeDefinition,
    )
    assert_type(attr.name, str)
    assert_type(attr.group_name, str)
    assert_type(attr.attr_path, str)
    assert_type(attr.attr_type, str)
    assert_type(attr.unit, Literal["cm", "deg"] | None)
    assert_type(attr.default_value, bool | int | float)
    assert_type(attr.min_value, int | float | None)
    assert_type(attr.max_value, int | float | None)
    assert_type(attr.enum_items, tuple[tuple[int, str], ...])
    main = ctrl_shp.main_shape("ctrl")
    if main is not None:
        assert_type(
            ctrl_shp.get_values(main, "drawStyle", "size"),
            dict[str, ctrl_shp.AttributeValue],
        )


def check_joint_attribute_edit(role: ctrl_shp.AttributeRole = "joint") -> None:
    """親 joint を属性編集専用の役割で照会、設定、初期化、ドラッグできる。"""
    assert_type(role, Literal["main", "focus", "joint"])
    assert_type(ctrl_shp.joint_attribute_group(), ctrl_shp.AttributeGroup)
    assert_type(
        ctrl_shp.get_controller_values("ctrl", role=role),
        dict[str, dict[str, ctrl_shp.AttributeValue]],
    )
    assert_type(
        ctrl_shp.attribute_editability("ctrl", names="drawStyle", role=role),
        tuple[ctrl_shp.AttributeTarget, ...],
    )
    assert_type(
        ctrl_shp.set_values("ctrl", values={"drawStyle": 2}, role=role),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.reset_values("ctrl", groups="Joint", role=role),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.ValueDragEdit("ctrl", names="drawStyle", role=role),
        ctrl_shp.ValueDragEdit,
    )


def check_focus_attribute_edit() -> None:
    """フォーカスの指定を一括編集・履歴付きドラッグの両方で受け付ける。"""
    frames = assert_type(
        ctrl_shp.focus_frame_states(*ctrl_shp.ShapeQuery("ctrl").summaries),
        tuple[ctrl_shp.FocusFrameState, ...],
    )
    assert_type(frames[0].show_shape, bool)
    assert_type(frames[0].target, ctrl_shp.AttributeTarget)
    assert_type(
        ctrl_shp.attribute_editability(
            "ctrl", names="showShape", role="focus"
        ),
        tuple[ctrl_shp.AttributeTarget, ...],
    )
    assert_type(
        ctrl_shp.get_controller_values("ctrl", names=("size", "offset2")),
        dict[str, dict[str, ctrl_shp.AttributeValue]],
    )
    assert_type(
        ctrl_shp.attribute_editability("ctrl", names="offset2")[0].applies,
        bool,
    )
    assert_type(
        ctrl_shp.can_negate_values("ctrl", names="offset1P", role="focus"),
        bool,
    )
    assert_type(
        ctrl_shp.set_values("ctrl", values={"showShape": True}, role="focus"),
        ctrl_shp.AttributeEditResult,
    )
    for edit in (
        ctrl_shp.add_values,
        ctrl_shp.multiply_values,
        ctrl_shp.divide_values,
    ):
        assert_type(
            edit("ctrl", values={"offset1P": 2.0}, role="focus"),
            ctrl_shp.AttributeEditResult,
        )
    assert_type(
        ctrl_shp.negate_values("ctrl", names="offset1P", role="focus"),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.reset_values("ctrl", groups="Axis", role="focus"),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.ValueDragEdit("ctrl", names="axis1", role="focus"),
        ctrl_shp.ValueDragEdit,
    )
    assert_type(
        ctrl_shp.ValueScaleEdit("ctrl", names="offset1P", role="focus"),
        ctrl_shp.ValueScaleEdit,
    )


def check_attribute_edit(bd_nodes: bdu.Nodes) -> None:
    """属性単位の除外理由と編集結果を Python から辿れることを確認する。"""
    joint = bd_nodes.existing.joint("joint")
    items = assert_type(
        ctrl_shp.attribute_editability(
            joint, "ctrl", joint.m_obj, names=("size", "axis1")
        ),
        tuple[ctrl_shp.AttributeTarget, ...],
    )
    for item in items:
        assert_type(item.controller_name, str)
        assert_type(item.controller_path, str)
        assert_type(item.name, str)
        assert_type(item.reason, str | None)
        assert_type(item.editable, bool)
    result = assert_type(
        ctrl_shp.set_values(
            joint, "ctrl", values={"axisSwap": True, "axis1": 2, "size": 1.5}
        ),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(result.changed, tuple[ctrl_shp.AttributeTarget, ...])
    assert_type(result.unchanged, tuple[ctrl_shp.AttributeTarget, ...])
    assert_type(result.skipped, tuple[ctrl_shp.AttributeTarget, ...])
    assert_type(
        ctrl_shp.add_values(joint.m_obj, values={"size": 1}),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.multiply_values(
            joint, "ctrl", values={"geoOffsetX": -2, "overrideColor": 0.5}
        ),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.divide_values(
            joint, "ctrl", values={"geoOffsetX": -2.0, "overrideColor": 6}
        ),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.can_negate_values(
            joint.m_obj, "ctrl", names=("geoRotateY", "axisSwap")
        ),
        bool,
    )
    assert_type(
        ctrl_shp.negate_values(joint, "ctrl", names=("geoRotateY", "size")),
        ctrl_shp.AttributeEditResult,
    )
    assert_type(
        ctrl_shp.reset_values(joint, names="size", groups=("Axis", "Fin")),
        ctrl_shp.AttributeEditResult,
    )


def check_linked_values() -> None:
    """数値操作と同時に真偽値を指定しても、各編集の戻り値型を維持する。"""
    values = {"overrideColor": 2}
    linked = {"overrideEnabled": True, "overrideRGBColors": False}
    for operation in (
        ctrl_shp.set_values,
        ctrl_shp.add_values,
        ctrl_shp.multiply_values,
        ctrl_shp.divide_values,
    ):
        assert_type(
            operation("arm", values=values, linked_values=linked),
            ctrl_shp.AttributeEditResult,
        )
    assert_type(
        ctrl_shp.ValueDragEdit("arm", names=values, linked_values=linked),
        ctrl_shp.ValueDragEdit,
    )
    assert_type(
        ctrl_shp.ValueScaleEdit("arm", names=values, linked_values=linked),
        ctrl_shp.ValueScaleEdit,
    )


def check_value_drag_edit(bd_nodes: bdu.Nodes) -> None:
    """増減量・段数・真偽値の仮反映でも共通の親指定と確定結果を使用する。"""
    joint = bd_nodes.existing.joint("joint")
    edit = assert_type(
        ctrl_shp.ValueDragEdit("arm", joint, joint.m_obj, names="geoOffsetX"),
        ctrl_shp.ValueDragEdit,
    )
    assert_type(edit.has_targets, bool)
    assert_type(edit.skipped, tuple[ctrl_shp.AttributeTarget, ...])
    assert_type(edit.preview_deltas({"geoOffsetX": -6.8}), None)
    assert_type(edit.preview_steps(3, increments={"geoOffsetX": 0.1}), None)
    assert_type(edit.validate(), None)
    assert_type(edit.commit(), ctrl_shp.AttributeEditResult)
    axis = ctrl_shp.ValueDragEdit("arm", names=("axis1", "axis2"))
    assert_type(axis.preview_steps(-1), None)
    assert_type(axis.cancel(), None)
    flag = ctrl_shp.ValueDragEdit("arm", names="axisSwap")
    assert_type(flag.preview_bool(True), None)
    assert_type(flag.preview_bool(None), None)
    assert_type(flag.cancel(), None)


def check_value_scale_edit(bd_nodes: bdu.Nodes) -> None:
    """倍率の上下限、適用可能な対象、取消と確定の型を固定する。"""
    joint = bd_nodes.existing.joint("joint")
    edit = assert_type(
        ctrl_shp.ValueScaleEdit(
            "arm", joint, joint.m_obj, names=("size", "geoRotateY")
        ),
        ctrl_shp.ValueScaleEdit,
    )
    assert_type(edit.has_targets, bool)
    assert_type(edit.minimum, float | None)
    assert_type(edit.maximum, float | None)
    assert_type(edit.skipped, tuple[ctrl_shp.AttributeTarget, ...])
    if edit.has_targets:
        assert_type(edit.preview(1.5), float)
        assert_type(edit.commit(), ctrl_shp.AttributeEditResult)
    else:
        assert_type(edit.cancel(), None)


def check_shape_edit(bd_nodes: bdu.Nodes) -> None:
    """照会と同じ指定方法で変更予定、エラー、実行結果の型を確認する。"""
    joint = bd_nodes.existing.joint("joint")
    query = assert_type(
        ctrl_shp.ShapeQuery("ctrl", joint, joint.m_obj), ctrl_shp.ShapeQuery
    )
    assert_type(query.summaries, tuple[ctrl_shp.ShapeSummary, ...])
    for summary in query.summaries:
        main = summary.shape_for_role("main")
        if main is not None:
            assert_type(
                query.deformation_for(main),
                ctrl_shp.DeformationSettings | None,
            )
    assert_type(
        ctrl_shp.ShapeQuery(joint, share_connections_with=query),
        ctrl_shp.ShapeQuery,
    )
    assert_type(query.states, tuple[ctrl_shp.ShapeState, ...])
    assert_type(
        next(query.iter_deformations(role="focus")),
        tuple[om.MObject, om.MObject, ctrl_shp.DeformationSettings],
    )
    assert_type(
        ctrl_shp.DeformInputs().states_for_query(query),
        tuple[ctrl_shp.DeformInputState, ...],
    )
    assert_type(query.preview_shape(shape_type=None), ctrl_shp.ShapePreview)
    assert_type(
        query.preview_shapes(),
        dict[ctrl_shp.ShapeName | None, ctrl_shp.ShapePreview],
    )
    assert_type(query.preview_focus(enabled=True), ctrl_shp.ShapePreview)
    assert_type(query.preview_move_focus_first(), ctrl_shp.ShapePreview)
    assert_type(
        ctrl_shp.preview_focus("ctrl", joint, enabled=False),
        ctrl_shp.ShapePreview,
    )
    assert_type(
        ctrl_shp.set_focus(
            joint,
            enabled=True,
            settings={joint.full_path: ctrl_shp.FocusSettings("box", ())},
        ),
        None,
    )
    assert_type(
        ctrl_shp.preview_move_focus_first(joint.m_obj, "ctrl"),
        ctrl_shp.ShapePreview,
    )
    assert_type(ctrl_shp.move_focus_first("ctrl", joint), None)
    assert_type(ctrl_shp.set_focus(joint.m_obj, enabled=False), None)
    assert_type(
        query.preview_shape(shape_type="Cube", deformable=True),
        ctrl_shp.ShapePreview,
    )
    assert_type(
        query.preview_shape(shape_type=ctrl_shp.names.CIRCLE),
        ctrl_shp.ShapePreview,
    )
    assert_type(
        ctrl_shp.set_shape("ctrl", joint, shape_type=ctrl_shp.names.CIRCLE),
        None,
    )
    assert_type(
        query.preview_deformable(deformable=True), ctrl_shp.ShapePreview
    )
    assert_type(
        query.preview_deformable(role="focus", deformable=False),
        ctrl_shp.ShapePreview,
    )
    assert_type(
        ctrl_shp.preview_deformable(joint, role="focus", deformable=False),
        ctrl_shp.ShapePreview,
    )
    assert_type(ctrl_shp.set_deformable("ctrl", joint, deformable=True), None)
    assert_type(
        ctrl_shp.set_deformable(
            joint,
            role="focus",
            deformable=True,
            settings={joint.full_path: ctrl_shp.FocusSettings("box", ())},
        ),
        None,
    )
    preview = assert_type(
        ctrl_shp.preview_shape("ctrl", joint, joint.m_obj, shape_type="Cube"),
        ctrl_shp.ShapePreview,
    )
    assert_type(preview.can_apply, bool)
    assert_type(preview.would_change, bool)
    assert_type(preview.changes, tuple[ctrl_shp.ShapeChange, ...])
    assert_type(preview.errors, tuple[ctrl_shp.ShapeChange, ...])
    assert_type(preview.skipped, tuple[ctrl_shp.ShapeChange, ...])
    assert_type(preview.warn_skipped(), None)
    assert_type(
        ctrl_shp.preview_delete_shapes("ctrl", joint, scope="all"),
        ctrl_shp.ShapePreview,
    )
    assert_type(ctrl_shp.delete_shapes(joint.m_obj, scope="focus"), None)
    for change in preview.changes:
        assert_type(change.skipped, bool)
        assert_type(change.controller_name, str)
        assert_type(change.controller_path, str)
        assert_type(
            change.action,
            Literal["create", "replace", "delete", "reorder", "unchanged"],
        )
        assert_type(change.reason, str | None)
    assert_type(
        ctrl_shp.set_shape(
            "ctrl", joint, joint.m_obj, shape_type="Cube", deformable=False
        ),
        None,
    )
