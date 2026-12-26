# coding: utf-8
"""実際の置換コマンドで、配線と他の親の変更を同じ履歴で復旧する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _build

pytestmark = pytest.mark.maya


def _connected_scene():
    """同時置換する本体、残すフォーカス、外部ノードをつなぐ。"""
    for name in ("a", "b", "empty", "driver"):
        cmds.createNode("transform", name=name)
    for parent in ("a", "b"):
        cmds.createNode("bdCtrlShp_Cube", name=parent + "Shape", parent=parent)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", name="box", parent="a")
    cmds.createNode("multMatrix", name="matrixOut")
    cmds.connectAttr("driver.rx", "aShape.visibility")
    conversion = cmds.listConnections("aShape.visibility")[0]
    cmds.connectAttr("aShape.visibility", "bShape.visibility")
    cmds.connectAttr("bShape.visibility", "box.visibility")
    cmds.connectAttr("bShape.worldMatrix[0]", "matrixOut.matrixIn[7]")
    cmds.select("b", "empty", "a")
    cmds.flushUndo()
    return conversion


def _check_connections(conversion):
    """両端の接続、変換ノード、子の位置と選択順を検証する。"""
    assert cmds.ls(type="unitConversion") == [conversion]
    assert cmds.isConnected("driver.rx", conversion + ".input")
    assert cmds.isConnected(conversion + ".output", "aShape.visibility")
    assert cmds.isConnected("aShape.visibility", "bShape.visibility")
    assert cmds.isConnected("bShape.visibility", "box.visibility")
    assert cmds.isConnected("bShape.worldMatrix[0]", "matrixOut.matrixIn[7]")
    assert cmds.listRelatives("a", children=True) == ["aShape", "box"]
    assert cmds.ls(selection=True) == ["b", "empty", "a"]


@pytest.mark.parametrize("shape", ["Cube", "Circle"])
def test_replace_create_and_reconnect_together(bd_util_nodes, shape):
    """新規作成と両端の置換をまとめた後も入力・出力を一度ずつ復元する。"""
    conversion = _connected_scene()
    names = ["aShape", "bShape", "box", conversion]
    before = cmds.ls(*names, uuid=True)
    ctrl_shp.set_shape("b", "empty", "a", shape_type=shape, deformable=True)
    after = cmds.ls(*names, uuid=True)
    assert before[2:] == after[2:]
    assert not set(before[:2]).intersection(after[:2])
    assert cmds.nodeType("emptyBDMainShape") == f"bdCtrlShp_Deformable{shape}"
    _check_connections(conversion)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls(*names, uuid=True) == before
    assert not cmds.objExists("emptyBDMainShape")
    _check_connections(conversion)
    cmds.redo()
    assert cmds.ls(*names, uuid=True) == after
    _check_connections(conversion)

    # 残した側を単独で置換しても同じ接続を保つ
    ctrl_shp.set_deformable("a", role="focus", deformable=True)
    assert cmds.nodeType("box") == "bdCtrlShp_DeformableFocusBoundingBox"
    _check_connections(conversion)


@pytest.mark.parametrize("shape", ["Cube", "Circle"])
def test_replace_failure_after_reconnect(bd_util_nodes, monkeypatch, shape):
    """配線の復元直後の失敗で、作成、並べ替え、削除、切断を全て戻す。"""
    conversion = _connected_scene()
    cmds.setAttr("a.tx", 5)
    before = cmds.ls("aShape", "bShape", "box", uuid=True)
    reconnect = _build.reconnect_shapes
    restored = []

    def fail_after_connect(*args):
        """実際の配線まで完了した時点で、後続の処理の失敗を再現する。"""
        reconnect(*args)
        restored.append(
            cmds.isConnected("aShape.visibility", "bShape.visibility")
        )
        raise RuntimeError("配線復元後の失敗")

    monkeypatch.setattr(_build, "reconnect_shapes", fail_after_connect)
    with pytest.raises(RuntimeError):
        ctrl_shp.set_shape(
            "a", "empty", "b", shape_type=shape, deformable=True
        )
    assert restored == [True]
    assert not cmds.objExists("emptyBDMainShape")
    assert cmds.ls("aShape", "bShape", "box", uuid=True) == before
    _check_connections(conversion)
    cmds.undo()
    assert cmds.getAttr("a.tx") == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.fixture
def warnings():
    """置換時に Maya が出力した警告だけを集める。"""
    received = []

    def capture(message, kind, _data):
        """置換中の Maya の警告を記録する。"""
        if kind == om.MCommandMessage.kWarning:
            received.append(message)

    callback = om.MCommandMessage.addCommandOutputCallback(capture)
    try:
        yield received
    finally:
        om.MMessage.removeCallback(callback)


def test_warn_only_for_unavailable_endpoint(bd_util_nodes, warnings):
    """退避を指定しなければ、通常版にない入出力をどちらも警告する。"""
    parent = cmds.createNode("transform", name="arm")
    body = cmds.createNode(
        "bdCtrlShp_DeformableCube", name="body", parent=parent
    )
    other = cmds.createNode("transform", name="other")
    cmds.createNode("transform", name="driver")
    cmds.connectAttr("driver.matrix", body + ".deformMatrix")
    cmds.connectAttr(body + ".deformScaleX", other + ".sx")
    cmds.connectAttr(body + ".visibility", other + ".visibility")
    ctrl_shp.set_deformable(parent, deformable=False)
    assert len(warnings) == 2
    assert any(
        "driver.matrix" in s and "body.deformMatrix" in s for s in warnings
    )
    assert any(
        "body.deformScaleX" in s and "other.scaleX" in s for s in warnings
    )
    assert cmds.isConnected("body.visibility", "other.visibility")
    assert cmds.nodeType(body) == "bdCtrlShp_Cube"
    cmds.undo()
    assert cmds.isConnected("body.deformScaleX", "other.sx")
    assert cmds.isConnected("driver.matrix", "body.deformMatrix")


def _deformable_pair():
    """同時に置換する2つの本体を作成する。"""
    for parent in ("arm", "hand"):
        cmds.createNode("transform", name=parent)
        cmds.createNode(
            "bdCtrlShp_DeformableCube", parent=parent, name=parent + "Body"
        )


def _retain(parent):
    """一方の本体の実体と、現時点の接続を控える。"""
    shape = ctrl_shp.shape_state(parent).main_shape
    handle = om.MObjectHandle(shape.m_obj)
    return {handle: ctrl_shp.capture_deformation_settings(shape)}


@pytest.mark.parametrize(
    "color",
    ["ColorCube", "ColorCornerCube", "ColorCrossLine3Axis", "ColorSphere"],
)
def test_restore_only_inputs_missing_on_axis_colors(
    bd_util_nodes, warnings, color
):
    """軸カラーで変更・切断した Scale を保ち、他の入力だけ退避から戻す。"""
    _deformable_pair()
    cmds.createNode("transform", name="driver")
    cmds.setAttr("armBody.deformType", 3)
    cmds.connectAttr("driver.matrix", "armBody.deformMatrix")
    cmds.connectAttr("driver.rotateOrder", "armBody.deformRotateOrder")
    cmds.connectAttr("driver.sx", "armBody.deformScaleX")
    cmds.connectAttr("driver.sy", "armBody.deformScaleY")
    (saved,) = ctrl_shp.capture_settings("arm")

    ctrl_shp.set_shape("arm", shape_type=color, retained_inputs=_retain("arm"))
    assert not cmds.objExists("armBody.deformType")
    assert not cmds.objExists("armBody.deformMatrix")
    cmds.disconnectAttr("driver.sx", "armBody.deformScaleX")
    cmds.connectAttr("driver.sz", "armBody.deformScaleY", force=True)
    cmds.flushUndo()

    ctrl_shp.set_shape(
        "arm", shape_type="Cube", main_settings={"|arm": saved.main}
    )
    assert cmds.getAttr("armBody.deformType") == 3
    assert cmds.isConnected("driver.matrix", "armBody.deformMatrix")
    assert cmds.isConnected("driver.rotateOrder", "armBody.deformRotateOrder")
    assert not cmds.isConnected("driver.sx", "armBody.deformScaleX")
    assert cmds.isConnected("driver.sz", "armBody.deformScaleY")
    assert not warnings
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.nodeType("armBody") == f"bdCtrlShp_Deformable{color}"
    assert cmds.isConnected("driver.sz", "armBody.deformScaleY")
    cmds.redo()
    assert cmds.isConnected("driver.matrix", "armBody.deformMatrix")


def test_warn_for_unretained_color_inputs(bd_util_nodes, warnings):
    """一時保持を使わない場合は軸カラーで失う入力だけを警告する。"""
    _deformable_pair()
    cmds.createNode("transform", name="driver")
    cmds.connectAttr("driver.matrix", "armBody.deformMatrix")
    cmds.connectAttr("driver.scale", "armBody.deformScale")
    ctrl_shp.set_shape("arm", shape_type="ColorCube")
    (warning,) = warnings
    assert "driver.matrix" in warning and "armBody.deformMatrix" in warning
    assert cmds.isConnected("driver.scale", "armBody.deformScale")


def test_warn_for_changes_since_capture(bd_util_nodes, warnings):
    """両端の実体と属性が退避時と一致する入力だけを警告から除外する。"""
    _deformable_pair()
    cmds.createNode("transform", name="driver")
    cmds.createNode("transform", name="other")
    cmds.connectAttr("driver.matrix", "armBody.deformMatrix")
    cmds.connectAttr("driver.scaleX", "armBody.deformScaleX")
    cmds.connectAttr("other.scaleY", "armBody.deformScaleY")
    retained = _retain("arm")

    # 同名の別実体、同じ実体の別成分、同じ入力元を使う別の接続先を区別する
    cmds.rename("other", "previous")
    cmds.createNode("transform", name="other")
    changed = (
        ("driver.scaleY", "armBody.deformScaleX"),
        ("other.scaleY", "armBody.deformScaleY"),
        ("driver.scaleX", "armBody.deformScaleZ"),
        ("driver.matrix", "handBody.deformMatrix"),
    )
    for source, target in changed:
        cmds.connectAttr(source, target, force=True)
    ctrl_shp.set_deformable(
        "arm", "hand", deformable=False, retained_inputs=retained
    )
    assert len(warnings) == len(changed)
    for source, target in changed:
        assert any(source in s and target in s for s in warnings)


def test_warn_if_retained_source_also_disappears(bd_util_nodes, warnings):
    """退避した入力でも、同時置換で接続元の属性もなくなる場合は警告する。"""
    _deformable_pair()
    source = "armBody.deformScaleX"
    target = "handBody.deformScaleX"
    cmds.connectAttr(source, target)
    ctrl_shp.set_deformable(
        "arm", "hand", deformable=False, retained_inputs=_retain("hand")
    )
    (warning,) = warnings
    assert source in warning and target in warning
    cmds.undo()
    assert cmds.isConnected(source, target)
