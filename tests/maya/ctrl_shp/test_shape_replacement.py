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


def test_replace_create_and_reconnect_together(bd_util_nodes):
    """新規作成と両端の置換をまとめた後も入力・出力を一度ずつ復元する。"""
    conversion = _connected_scene()
    names = ["aShape", "bShape", "box", conversion]
    before = cmds.ls(*names, uuid=True)
    ctrl_shp.set_shape("b", "empty", "a", shape_type="Cube", deformable=True)
    after = cmds.ls(*names, uuid=True)
    assert before[2:] == after[2:]
    assert not set(before[:2]).intersection(after[:2])
    assert cmds.nodeType("emptyBDMainShape") == "bdCtrlShp_DeformableCube"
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


def test_replace_failure_after_reconnect(bd_util_nodes, monkeypatch):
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
            "a", "empty", "b", shape_type="Cube", deformable=True
        )
    assert restored == [True]
    assert not cmds.objExists("emptyBDMainShape")
    assert cmds.ls("aShape", "bShape", "box", uuid=True) == before
    _check_connections(conversion)
    cmds.undo()
    assert cmds.getAttr("a.tx") == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_warn_only_for_unavailable_endpoint(bd_util_nodes):
    """通常版にない出力は両端を警告し、その他の接続と上流を残す。"""
    parent = cmds.createNode("transform", name="arm")
    body = cmds.createNode(
        "bdCtrlShp_DeformableCube", name="body", parent=parent
    )
    other = cmds.createNode("transform", name="other")
    cmds.connectAttr(body + ".deformScaleX", other + ".sx")
    cmds.connectAttr(body + ".visibility", other + ".visibility")
    warnings = []

    def capture(message, kind, _data):
        """置換中の Maya の警告を記録する。"""
        if kind == om.MCommandMessage.kWarning:
            warnings.append(message)

    callback = om.MCommandMessage.addCommandOutputCallback(capture)
    try:
        ctrl_shp.set_deformable(parent, deformable=False)
    finally:
        om.MMessage.removeCallback(callback)
    assert any(
        "body.deformScaleX" in s and "other.scaleX" in s for s in warnings
    )
    assert cmds.isConnected("body.visibility", "other.visibility")
    assert cmds.nodeType(body) == "bdCtrlShp_Cube"
    cmds.undo()
    assert cmds.isConnected("body.deformScaleX", "other.sx")
