# coding: utf-8
"""全形状の作成・置換・削除と候補の一括判定を実際のノードで確認する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _check_pair(name, focus_ids):
    """本体ごとの版、色、表示タイプ、接続と、フォーカスの実体・順序を照合する。"""
    assert cmds.nodeType("armBDMainShape") == f"bdCtrlShp_{name}"
    assert cmds.nodeType("handBDMainShape") == f"bdCtrlShp_Deformable{name}"
    for parent, color, display, original in zip(
        ("arm", "hand"), (21, 14), (1, 2), focus_ids, strict=True
    ):
        main = parent + "BDMainShape"
        box = parent + "BDFocusBBShape"
        assert cmds.listRelatives(parent, shapes=True) == [box, main]
        assert cmds.ls(box, uuid=True) == [original]
        assert cmds.getAttr(main + ".overrideEnabled")
        assert cmds.getAttr(main + ".overrideColor") == color
        assert cmds.getAttr(main + ".overrideDisplayType") == display
    assert cmds.isConnected("driver.scale", "handBDMainShape.deformScale")
    assert cmds.isConnected("driver.matrix", "handBDFocusBBShape.deformMatrix")


@pytest.mark.parametrize("name", ctrl_shp.editable_shape_names())
def test_create_replace_delete_both_versions(bd_util_nodes, name):
    """各形状を両版で作成し、表示順の次の形状へまとめて置換・削除する。"""
    parents = ("arm", "hand")
    cmds.createNode("transform", name="arm")
    cmds.createNode("joint", name="hand")
    cmds.createNode("transform", name="driver")
    ctrl_shp.set_shape("arm", shape_type=name)
    ctrl_shp.set_shape("hand", shape_type=name, deformable=True)
    ctrl_shp.set_focus(*parents, enabled=True)
    ctrl_shp.set_deformable("hand", role="focus", deformable=True)
    for parent, color, display in zip(parents, (21, 14), (1, 2), strict=True):
        ctrl_shp.set_values(
            parent,
            values={"overrideColor": color, "overrideDisplayType": display},
            linked_values={"overrideEnabled": True},
        )
    cmds.connectAttr("driver.scale", "handBDMainShape.deformScale")
    cmds.connectAttr("driver.matrix", "handBDFocusBBShape.deformMatrix")
    boxes = cmds.ls("armBDFocusBBShape", "handBDFocusBBShape", uuid=True)
    _check_pair(name, boxes)

    # 同型維持以外の候補は全て同じ親を変更するので、結果を共有できる
    names = ctrl_shp.editable_shape_names()
    other = names[(names.index(name) + 1) % len(names)]
    previews = ctrl_shp.ShapeQuery(*parents).preview_shapes()
    assert not previews[name].would_change
    assert previews[other].can_apply
    assert all(previews[n] is previews[other] for n in names if n != name)
    cmds.flushUndo()
    ctrl_shp.set_shape(*parents, shape_type=other)
    _check_pair(other, boxes)
    if (
        ctrl_shp.shape_definition(name).scale_only
        and ctrl_shp.shape_definition(other).has_deform_type
    ):
        # 全入力型を初めて使う場合も、接続済みの Scale をそのまま有効にする
        assert cmds.getAttr("handBDMainShape.deformType") == 1
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    _check_pair(name, boxes)
    cmds.redo()
    _check_pair(other, boxes)

    # 本体と両方の枠をまとめて削除し、Undo で元の配線を確認する
    ctrl_shp.set_shape(*parents, shape_type=None)
    assert all(not cmds.listRelatives(p, shapes=True) for p in parents)
    cmds.undo()
    _check_pair(other, boxes)


@pytest.mark.parametrize("deformable", [False, True])
def test_transfer_arc_line_gear_and_color(bd_util_nodes, deformable):
    """一時保持した固有値と列挙項目を、構成の異なる複数形状の往復で確認する。"""
    cmds.createNode("transform", name="arm")
    ctrl_shp.set_shape("arm", shape_type="ArcRadial", deformable=deformable)
    body = "armBDMainShape."
    cmds.setAttr(body + "partType", 2)
    cmds.setAttr(body + "arcAngle", 112)
    cmds.setAttr(body + "scale1P3", 0.45)
    memory = {}

    # Line には Scale がなく、Gear には Part がない
    ctrl_shp.set_shape("arm", shape_type="Line", value_memory=memory)
    assert cmds.getAttr(body + "partType") == 0
    ctrl_shp.set_shape("arm", shape_type="Gear", value_memory=memory)
    assert not cmds.objExists(body + "partType")
    assert cmds.getAttr(body + "scale1P3") == pytest.approx(0.45)

    # 軸カラーで親属性の異なる Scale を変更し、円弧固有の項目とともに戻す
    color = "ColorCornerCube"
    ctrl_shp.set_shape("arm", shape_type=color, value_memory=memory)
    assert cmds.getAttr(body + "scale1P3") == pytest.approx(0.45)
    cmds.setAttr(body + "scale1P3", 0.75)
    cmds.setAttr(body + "cornerWidth", 1.5)
    ctrl_shp.set_shape("arm", shape_type="CrossArcAxial", value_memory=memory)
    assert cmds.getAttr(body + "arcAngle") == pytest.approx(112)
    assert cmds.getAttr(body + "partType") == 2
    assert cmds.getAttr(body + "scale1P3") == pytest.approx(0.75)
    ctrl_shp.set_shape("arm", shape_type=color, value_memory=memory)
    assert cmds.getAttr(body + "cornerWidth") == pytest.approx(1.5)
