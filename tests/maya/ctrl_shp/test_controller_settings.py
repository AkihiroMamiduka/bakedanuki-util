# coding: utf-8
"""本体とフォーカスの設定を、シーンを変更せずに役割ごとに取得する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def test_capture_separates_deform_connections(bd_util_nodes):
    """非アクティブな変形入力も本体とフォーカスで取り違えずに取得する。"""
    parent = cmds.createNode("transform")
    main = cmds.createNode("bdCtrlShp_DeformableCube", parent=parent)
    focus = cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", parent=parent
    )
    first = cmds.createNode("transform")
    second = cmds.createNode("transform")
    cmds.setAttr(f"{main}.deformType", 0)
    cmds.setAttr(f"{focus}.deformType", 1)
    cmds.connectAttr(f"{first}.scale", f"{main}.deformScale")
    cmds.connectAttr(f"{second}.scaleY", f"{focus}.deformScaleX")
    cmds.flushUndo()

    (settings,) = ctrl_shp.capture_settings(parent)
    body = settings.main.deformation
    box = settings.focus.deformation
    assert body.connection_mode("deformScale") == "compound"
    assert box.connection_mode("deformScale") == "components"
    (main_input,) = body.connections
    (focus_input,) = box.connections
    assert main_input.source_name == first
    assert focus_input.source_name == second
    assert cmds.isConnected(f"{first}.scale", f"{main}.deformScale")
    assert cmds.isConnected(f"{second}.scaleY", f"{focus}.deformScaleX")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize("main_flex", [False, True])
@pytest.mark.parametrize("focus_flex", [False, True])
def test_capture_independent_roles(bd_util_nodes, main_flex, focus_flex):
    """両版の全組み合わせで、同名属性と変形設定を役割別に保持する。"""
    cmds.namespace(add="Rig")
    cmds.namespace(add="Sub", parent=":Rig")
    parent = cmds.createNode("joint", name="Rig:Sub:arm")
    main_type = ctrl_shp.shape_definition("Cube").node_type_for(
        deformable=main_flex
    )
    focus_type = ctrl_shp.FOCUS_DEFINITION.node_type_for(deformable=focus_flex)

    # 役割名とは逆の名前を指定し、短名や子の順序による判別を検出する
    focus = cmds.createNode(focus_type, parent=parent, name="Rig:Sub:body")
    main = cmds.createNode(main_type, parent=parent, name="Rig:Sub:box")
    cmds.setAttr(f"{main}.axis1", 1)
    cmds.setAttr(f"{focus}.axis1", 4)
    cmds.setAttr(f"{main}.offset1P", om.MDistance.internalToUI(2.0))
    cmds.setAttr(f"{focus}.offset1P", om.MDistance.internalToUI(-0.75))
    cmds.setAttr(f"{focus}.showShape", True)
    cmds.setAttr(f"{main}.overrideColor", 13)
    if main_flex:
        cmds.setAttr(f"{main}.deformType", 1)
        cmds.setAttr(f"{main}.deformScaleY", 4.0)
    if focus_flex:
        cmds.setAttr(f"{focus}.deformType", 3)
        cmds.setAttr(f"{focus}.deformRotateZ", 35.0)

    cmds.select(parent, replace=True)
    cmds.flushUndo()
    state = ctrl_shp.shape_state(parent)
    assert state.deformable is main_flex
    assert state.focus_deformable is focus_flex
    (settings,) = ctrl_shp.capture_settings(parent)
    assert settings.controller_path == "|Rig:Sub:arm"
    body, box = settings.main, settings.focus
    assert isinstance(body, ctrl_shp.CubeSettings)
    assert isinstance(box, ctrl_shp.FocusSettings)
    assert (body.name, body.node_type, body.deformable) == (
        "box",
        main_type,
        main_flex,
    )
    assert (box.name, box.node_type, box.deformable) == (
        "body",
        focus_type,
        focus_flex,
    )
    assert body == ctrl_shp.capture_cube_settings(ctrl_shp.main_shape(parent))
    assert box == ctrl_shp.capture_focus_settings(
        ctrl_shp.focus_bounding_box(parent)
    )
    main_values, focus_values = dict(body.values), dict(box.values)
    assert main_values["axis1"] == 1
    assert main_values["offset1P"] == pytest.approx(2.0)
    assert main_values["overrideColor"] == 13
    assert "showShape" not in main_values
    assert focus_values["axis1"] == 4
    assert focus_values["offset1P"] == pytest.approx(-0.75)
    assert focus_values["showShape"] is True
    assert "overrideColor" not in focus_values

    # 既存の手入力値は変更せず、静的な設定値にも取り込まない
    for item in (body, box):
        assert not any(key.startswith("deform") for key, _ in item.values)
    if main_flex:
        assert body.deformation == ctrl_shp.DeformationSettings(1)
        assert cmds.getAttr(f"{main}.deformScaleY") == 4.0
    else:
        assert body.deformation is None
    if focus_flex:
        assert box.deformation == ctrl_shp.DeformationSettings(3)
        assert cmds.getAttr(f"{focus}.deformRotateZ") == pytest.approx(35.0)
    else:
        assert box.deformation is None
    assert cmds.listRelatives(parent, shapes=True) == [focus, main]
    assert cmds.ls(selection=True) == [parent]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_capture_missing_roles_and_repeated_paths(bd_util_nodes):
    """親の指定順と重複を保ち、各役割の欠落を区別する。"""
    empty = cmds.createNode("transform", name="empty")
    arm = cmds.createNode("transform", name="arm")
    hand = cmds.createNode("transform", name="hand")
    cmds.createNode("bdCtrlShp_Cube", parent=arm)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=hand)
    bd_nodes = bdu.Nodes()
    assert ctrl_shp.capture_settings() == ()
    assert ctrl_shp.shape_state(empty).focus_deformable is None
    first, second, third, last = ctrl_shp.capture_settings(
        hand, bd_nodes.existing(arm), empty, "|hand"
    )
    assert first == last
    assert first.main is None and first.focus is not None
    assert second.main is not None and second.focus is None
    assert third.main is third.focus is None


@pytest.mark.parametrize("name", ["Cube", "FocusBoundingBox"])
def test_capture_rejects_duplicate_roles(bd_util_nodes, name):
    """同じ親に通常版と変形版が共存するとき、どちらも暗黙に採用しない。"""
    parent = cmds.createNode("transform")
    cmds.createNode(f"bdCtrlShp_{name}", parent=parent)
    cmds.createNode(f"bdCtrlShp_Deformable{name}", parent=parent)
    with pytest.raises(ValueError):
        ctrl_shp.capture_settings(parent)
    if name == "FocusBoundingBox":
        with pytest.raises(ValueError, match="FocusBoundingBox"):
            _ = ctrl_shp.shape_state(parent).focus_deformable


def test_capture_rejects_unrelated_shapes(bd_util_nodes):
    """役割の取り違えと、設定の取得に対応していない本体を拒否する。"""
    parent = cmds.createNode("transform")
    cmds.createNode("bdCtrlShp_Cube", parent=parent)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=parent)
    with pytest.raises(TypeError):
        ctrl_shp.capture_cube_settings(ctrl_shp.focus_bounding_box(parent))
    with pytest.raises(TypeError):
        ctrl_shp.capture_focus_settings(ctrl_shp.main_shape(parent))
    other = cmds.createNode("transform")
    cmds.createNode("bdCtrlShp_Sphere", parent=other)
    with pytest.raises((TypeError, ValueError)):
        ctrl_shp.capture_settings(parent, other)


@pytest.mark.parametrize(
    "values",
    [
        (("showShape", 1),),
        (("axis1", 99),),
        (("offset1P", float("inf")),),
        (("axisSwap", True),),
        (("showShape", True), ("showShape", False)),
        (("deformType", 1),),
    ],
)
def test_focus_settings_reject_invalid_values(bd_util_nodes, values):
    """役割別の属性名、型、範囲、重複と変形タイプの二重指定を検証する。"""
    with pytest.raises((TypeError, ValueError)):
        ctrl_shp.FocusSettings("box", values)


def test_creation_uses_saved_variant_unless_specified(bd_util_nodes):
    """版を省略すると親ごとの設定を使い、明示した場合はそちらを優先する。"""
    first = cmds.createNode("transform", name="arm")
    second = cmds.createNode("transform", name="hand")
    source = cmds.createNode("bdCtrlShp_DeformableCube")
    saved = ctrl_shp.capture_cube_settings(bdu.Nodes().existing(source))
    cmds.flushUndo()
    ctrl_shp.set_shape(
        first, second, shape_type="Cube", cube_settings={"|hand": saved}
    )
    assert ctrl_shp.shape_state(first).deformable is False
    assert ctrl_shp.shape_state(second).deformable is True
    cmds.undo()
    assert not cmds.listRelatives(first, shapes=True)
    assert not cmds.listRelatives(second, shapes=True)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.set_shape(
        second,
        shape_type="Cube",
        deformable=False,
        cube_settings={"|hand": saved},
    )
    assert ctrl_shp.shape_state(second).deformable is False
