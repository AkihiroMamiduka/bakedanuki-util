# coding: utf-8
"""変形タイプ、配線、手入力値の変更範囲を公開 API から確認する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _pair():
    """同じ親に変形版の両役割を作成する。"""
    parent = cmds.createNode("joint", name="arm")
    cmds.createNode("bdCtrlShp_DeformableCube", parent=parent, name="body")
    cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", parent=parent, name="frame"
    )
    return parent


def test_change_type_preserves_all_inputs(bd_util_nodes):
    """タイプの変更で非表示になる入力や別の役割の配線を変更しない。"""
    arm = _pair()
    hand = cmds.createNode("transform", name="hand")
    cmds.createNode("bdCtrlShp_DeformableCube", parent=hand, name="palm")
    driver = cmds.createNode("transform", name="driver")
    for shape in ("body", "frame", "palm"):
        cmds.connectAttr("driver.worldMatrix[0]", f"{shape}.deformMatrix")
        cmds.connectAttr("driver.scale", f"{shape}.deformScale")
        cmds.setAttr(f"{shape}.deformRotateY", 22.0)
    cmds.select(driver, hand)
    cmds.flushUndo()
    api = ctrl_shp.DeformInputs(role="main")
    api.set_type(hand, arm, hand, deform_type=1)
    api.set_type(arm, hand, deform_type=1)
    assert cmds.getAttr("body.deformType") == 1
    assert cmds.getAttr("palm.deformType") == 1
    assert cmds.getAttr("frame.deformType") == 0
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.getAttr("body.deformType") == 0
    assert cmds.getAttr("palm.deformType") == 0
    cmds.redo()
    assert cmds.getAttr("body.deformType") == 1
    assert cmds.ls(selection=True) == [driver, hand]
    for shape in ("body", "frame", "palm"):
        assert cmds.isConnected(
            "driver.worldMatrix[0]", f"{shape}.deformMatrix"
        )
        assert cmds.isConnected("driver.scale", f"{shape}.deformScale")
        assert cmds.getAttr(f"{shape}.deformRotateY") == pytest.approx(22.0)


@pytest.mark.parametrize(
    "destination, source, axes, defaults",
    (
        ("deformMatrix", "driver.worldMatrix[0]", "", tuple(om.MMatrix())),
        ("deformScale", "driver.scale", "XYZ", (1, 1, 1)),
        ("deformQuat", "parts.outputQuat", "XYZW", (0, 0, 0, 1)),
        ("deformRotate", "driver.rotate", "XYZ", (0, 0, 0)),
        ("deformRotateOrder", "driver.rotateOrder", "", (0,)),
    ),
)
def test_disconnect_resets_only_connected_input(
    bd_util_nodes, destination, source, axes, defaults
):
    """一括入力、行列、回転順序をそれぞれ切断して既定値に戻す。"""
    arm = _pair()
    cmds.createNode("transform", name="driver")
    cmds.setAttr("driver.rotateOrder", 3)
    cmds.setAttr("driver.rotate", 20, 40, 60)
    cmds.setAttr("driver.scale", 2, 3, 4)
    cmds.createNode("decomposeMatrix", name="parts")
    cmds.connectAttr("driver.matrix", "parts.inputMatrix")
    api = ctrl_shp.DeformInputs(role="focus")
    target = f"frame.{destination}"

    def values():
        """行列と各成分を同じ形式で比較する。"""
        if destination == "deformMatrix":
            return tuple(cmds.getAttr(target))
        return tuple(cmds.getAttr(target + axis) for axis in axes or ("",))

    api.connect(arm, destination=destination, source=source)
    assert cmds.isConnected(source, target)
    before = values()
    assert before != pytest.approx(defaults)
    cmds.flushUndo()
    api.disconnect(arm, destination=destination)
    assert not cmds.isConnected(source, target)
    assert values() == pytest.approx(defaults)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.isConnected(source, target)
    assert values() == pytest.approx(before)
    cmds.redo()
    assert values() == pytest.approx(defaults)


def test_group_and_full_reset(bd_util_nodes):
    """切断で残る手入力値は明示的な初期化で戻し、変形タイプは維持する。"""
    arm = _pair()
    cmds.createNode("transform", name="driver")
    cmds.setAttr("frame.deformType", 2)
    cmds.setAttr("frame.deformQuatW", 0.5)
    cmds.setAttr("frame.deformRotateZ", 45)
    cmds.setAttr("body.deformQuatW", 0.25)
    cmds.connectAttr("driver.scaleX", "frame.deformQuatX")
    cmds.connectAttr("driver.rotateOrder", "frame.deformRotateOrder")
    cmds.flushUndo()
    api = ctrl_shp.DeformInputs(role="focus")
    api.disconnect(arm, destination="deformQuatW")
    assert cmds.getAttr("frame.deformQuatW") == 0.5
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # グループ指定で手入力値と接続済みの成分をまとめて初期化する
    api.reset(arm, destination="deformQuat")
    assert not cmds.isConnected("driver.scaleX", "frame.deformQuatX")
    assert cmds.getAttr("frame.deformQuatX") == 0
    assert cmds.getAttr("frame.deformQuatW") == 1
    assert cmds.getAttr("frame.deformRotateZ") == pytest.approx(45)
    assert cmds.isConnected("driver.rotateOrder", "frame.deformRotateOrder")
    cmds.undo()
    assert cmds.isConnected("driver.scaleX", "frame.deformQuatX")
    assert cmds.getAttr("frame.deformQuatW") == 0.5
    cmds.redo()

    # 全入力を初期化しても本体側やフォーカスの変形タイプを保つ
    api.reset(arm)
    assert not cmds.isConnected(
        "driver.rotateOrder", "frame.deformRotateOrder"
    )
    assert cmds.getAttr("frame.deformRotateZ") == 0
    assert cmds.getAttr("frame.deformType") == 2
    assert cmds.getAttr("body.deformQuatW") == 0.25
    cmds.undo()
    assert cmds.getAttr("frame.deformRotateZ") == pytest.approx(45)
    assert cmds.isConnected("driver.rotateOrder", "frame.deformRotateOrder")
    cmds.redo()
    assert cmds.getAttr("frame.deformRotateZ") == 0
