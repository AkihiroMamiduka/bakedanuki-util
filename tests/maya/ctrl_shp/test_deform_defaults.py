# coding: utf-8
"""本体とフォーカスの変形入力を個別に初期化し、元の履歴に戻せることを確認する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp._deform_defaults import is_default, reset_inputs

pytestmark = pytest.mark.maya


def _plug(node, name):
    """一意なノードの末端属性を取得する。"""
    return om.MSelectionList().add(node + "." + name).getPlug(0)


@pytest.mark.parametrize(
    "kind",
    ("bdCtrlShp_DeformableCube", "bdCtrlShp_DeformableFocusBoundingBox"),
)
def test_defaults_and_history(bd_util_nodes, kind):
    """変形入力を一括で初期化し、手入力値に戻せることを確認する。"""
    shape = cmds.createNode(kind)
    defaults = {
        "deformScaleX": 1.0,
        "deformScaleY": 1.0,
        "deformScaleZ": 1.0,
        "deformQuatX": 0.0,
        "deformQuatY": 0.0,
        "deformQuatZ": 0.0,
        "deformQuatW": 1.0,
        "deformRotateX": 0.0,
        "deformRotateY": 0.0,
        "deformRotateZ": 0.0,
        "deformRotateOrder": 0,
        "deformMatrix": tuple(om.MMatrix()),
    }
    plugs = [_plug(shape, name) for name in defaults]
    manager = bdu.ModifierManager()
    reset_inputs(manager, plugs)
    assert not manager.can_undo

    # 初期値と異なる行列、角度、回転順序と各成分をセットする
    matrix = om.MMatrix()
    matrix.setElement(3, 0, 2.5)
    cmds.setAttr(f"{shape}.deformMatrix", *tuple(matrix), type="matrix")
    cmds.setAttr(f"{shape}.deformType", 3)
    for name in defaults:
        if name != "deformMatrix":
            cmds.setAttr(f"{shape}.{name}", 2)
    assert all(not is_default(plug) for plug in plugs)
    before = [cmds.getAttr(plug.name()) for plug in plugs]

    # 入力の初期化で変形タイプを変更しない
    reset_inputs(manager, iter(plugs))
    assert all(is_default(plug) for plug in plugs)
    for name, value in defaults.items():
        assert cmds.getAttr(f"{shape}.{name}") == pytest.approx(value)
    assert cmds.getAttr(f"{shape}.deformType") == 3
    manager.undo_it()
    assert [cmds.getAttr(plug.name()) for plug in plugs] == before
    manager.redo_it()
    assert all(is_default(plug) for plug in plugs)


def test_matrix_disconnect_restores_identity(bd_util_nodes):
    """行列の切断と初期化を取り消し、接続元を再評価しても既定値を維持する。"""
    shape = cmds.createNode("bdCtrlShp_DeformableCube")
    driver = cmds.createNode("transform")
    src = _plug(driver, "worldMatrix[0]")
    dst = _plug(shape, "deformMatrix")
    cmds.setAttr(driver + ".tx", 2.5)
    cmds.connectAttr(src.name(), dst.name())
    assert cmds.getAttr(dst.name())[12] == 2.5
    manager = bdu.ModifierManager()
    manager.dg_mod.disconnect(src, dst)
    manager.do_it_dg()
    reset_inputs(manager, [dst])
    assert cmds.getAttr(dst.name()) == list(om.MMatrix())

    manager.undo_it()
    assert cmds.isConnected(src.name(), dst.name())
    cmds.setAttr(driver + ".tx", 5.0)
    assert cmds.getAttr(dst.name())[12] == 5.0
    manager.redo_it()
    assert cmds.getAttr(dst.name()) == list(om.MMatrix())
    assert is_default(dst)


def test_reset_free_components_after_disconnect(bd_util_nodes):
    """一括接続だけを外し、残った成分の接続に触れず他の値を戻す。"""
    shape = cmds.createNode("bdCtrlShp_DeformableCube")
    driver = cmds.createNode("transform")
    child = cmds.createNode("transform")
    cmds.setAttr(driver + ".scale", 2, 3, 4)
    cmds.setAttr(child + ".scaleX", 7)
    cmds.connectAttr(driver + ".scale", shape + ".deformScale")
    cmds.connectAttr(child + ".scaleX", shape + ".deformScaleX")
    manager = bdu.ModifierManager()
    x, y, z = (_plug(shape, "deformScale" + axis) for axis in "XYZ")
    assert y.asDouble() == 3
    assert z.asDouble() == 4
    with pytest.raises(ValueError):
        reset_inputs(manager, [y, z])
    assert not manager.can_undo

    # 一括接続を外すと Y、Z には評価値が残る
    manager.dg_mod.disconnect(
        _plug(driver, "scale"), _plug(shape, "deformScale")
    )
    manager.do_it_dg()
    with pytest.raises(ValueError):
        reset_inputs(manager, [y, x])
    assert y.asDouble() == 3
    reset_inputs(manager, [y, z])
    assert cmds.isConnected(child + ".scaleX", x.name())
    assert cmds.getAttr(shape + ".deformScale")[0] == (7, 1, 1)

    manager.undo_it()
    assert cmds.isConnected(driver + ".scale", shape + ".deformScale")
    assert cmds.isConnected(child + ".scaleX", x.name())
    manager.redo_it()
    assert cmds.getAttr(shape + ".deformScale")[0] == (7, 1, 1)
