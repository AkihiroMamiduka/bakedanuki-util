# coding: utf-8
"""公開 API から一時保持した変形設定を元の接続相手にだけ復元する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


@pytest.mark.parametrize("role", ["main", "focus"])
def test_restore_after_editing_regular_shape(bd_util_nodes, role):
    """通常版で変更した範囲を優先し、改名後の入力元に変形接続を戻す。"""
    parent = cmds.createNode("joint", name="arm")
    focus = cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", parent=parent, name="frame"
    )
    main = cmds.createNode(
        "bdCtrlShp_DeformableCube", parent=parent, name="body"
    )
    shape = main if role == "main" else focus
    driver = cmds.createNode("transform", name="driver")
    cmds.setAttr(f"{shape}.deformType", 1)
    cmds.connectAttr(f"{driver}.scale", f"{shape}.deformScale")
    cmds.connectAttr(f"{driver}.worldMatrix[0]", f"{shape}.deformMatrix")
    (initial,) = ctrl_shp.capture_settings(parent)
    saved = initial.main if role == "main" else initial.focus

    # 改名後の旧名を別ノードに割り当て、名前だけで接続先を探す誤りを検出する
    ctrl_shp.set_deformable(parent, role=role, deformable=False)
    cmds.setAttr(f"{shape}.offset2N", 2.5)
    renamed = cmds.rename(driver, "newDriver")
    cmds.createNode("transform", name="driver")
    before = ctrl_shp.capture_settings(parent)
    cmds.flushUndo()
    ctrl_shp.set_deformable(
        parent,
        role=role,
        deformable=True,
        settings={initial.controller_path: saved},
    )
    assert cmds.getAttr(f"{shape}.offset2N") == pytest.approx(2.5)
    assert cmds.getAttr(f"{shape}.deformType") == 1
    assert cmds.isConnected(f"{renamed}.scale", f"{shape}.deformScale")
    assert cmds.isConnected(
        f"{renamed}.worldMatrix[0]", f"{shape}.deformMatrix"
    )
    restored = ctrl_shp.capture_settings(parent)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert ctrl_shp.capture_settings(parent) == before
    cmds.redo()
    assert ctrl_shp.capture_settings(parent) == restored


@pytest.mark.parametrize("reuse_name", [False, True])
def test_recreate_without_missing_source(bd_util_nodes, reuse_name):
    """消失した入力だけを警告して初期値に戻し、同名の別実体には接続しない。"""
    parent = cmds.createNode("transform", name="hand")
    main = cmds.createNode(
        "bdCtrlShp_DeformableCube", parent=parent, name="body"
    )
    missing = cmds.createNode("transform", name="driver")
    kept = cmds.createNode("transform", name="other")
    cmds.setAttr(f"{missing}.scaleX", 5.0)
    cmds.setAttr(f"{main}.deformType", 1)
    cmds.connectAttr(f"{missing}.scaleX", f"{main}.deformScaleX")
    cmds.connectAttr(f"{kept}.scaleY", f"{main}.deformScaleY")
    (saved,) = ctrl_shp.capture_settings(parent)
    ctrl_shp.delete_shapes(parent, scope="all")
    cmds.delete(missing)
    if reuse_name:
        cmds.createNode("transform", name=missing)
    cmds.flushUndo()
    warnings = []

    def capture(message, kind, _data):
        """再作成中に Maya が出力した警告だけを記録する。"""
        if kind == om.MCommandMessage.kWarning:
            warnings.append(message)

    callback = om.MCommandMessage.addCommandOutputCallback(capture)
    try:
        ctrl_shp.set_shape(
            parent,
            shape_type="Cube",
            deformable=True,
            main_settings={saved.controller_path: saved.main},
        )
    finally:
        om.MMessage.removeCallback(callback)
    assert any("deformScaleX" in warning for warning in warnings)
    assert not cmds.connectionInfo(f"{main}.deformScaleX", isDestination=True)
    assert cmds.getAttr(f"{main}.deformScaleX") == 1.0
    assert cmds.isConnected(f"{kept}.scaleY", f"{main}.deformScaleY")
    cmds.undo()
    assert not cmds.objExists(main)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert cmds.isConnected(f"{kept}.scaleY", f"{main}.deformScaleY")
