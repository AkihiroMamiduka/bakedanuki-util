# coding: utf-8
"""本体とフォーカスを None で削除し、両役の設定と配線を同時に戻す。"""

import gc

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _build

pytestmark = pytest.mark.maya


def _saved(*parents):
    """削除前の実体と、各親のフルパスに対応する復元用の設定を用意する。"""
    states = ctrl_shp.shape_states(*parents)
    records = ctrl_shp.capture_settings(*parents)
    return {
        "main_settings": {r.controller_path: r.main for r in records},
        "focus_settings": {r.controller_path: r.focus for r in records},
        "originals": {
            s.controller_path: om.MObjectHandle(s.main_shape.m_obj)
            for s in states
        },
        "focus_originals": {
            s.controller_path: om.MObjectHandle(s.focus_bounding_box.m_obj)
            for s in states
        },
    }


def test_restore_cross_role_links_and_history(bd_util_nodes):
    """親と役割をまたぐ変形接続を全実体の作成後に戻し、1回ずつ取り消す。"""
    parents = ("arm", "hand")
    for name in parents:
        cmds.createNode("joint", name=name)
        cmds.createNode(
            "bdCtrlShp_DeformableCube", parent=name, name=name + "Body"
        )
        cmds.createNode(
            "bdCtrlShp_DeformableFocusBoundingBox",
            parent=name,
            name=name + "Box",
        )
    links = (
        ("arm.scale", "armBody.deformScale"),
        ("armBody.deformScale", "handBox.deformScale"),
        ("handBox.deformScaleX", "handBody.deformScaleY"),
        ("handBody.deformScaleY", "armBox.deformScaleZ"),
    )
    for source, destination in links:
        cmds.connectAttr(source, destination)
    cmds.setAttr("armBody.deformType", 1)
    cmds.setAttr("armBody.overrideColor", 21)
    cmds.setAttr("armBox.offset1P", 3.25)
    cmds.setAttr("handBox.showShape", True)
    cmds.select(*parents)
    original = cmds.ls("armBody", "handBody", "armBox", "handBox", uuid=True)
    saved = _saved(*parents)
    cmds.flushUndo()

    ctrl_shp.set_shape(*parents, shape_type=None)
    assert all(not cmds.listRelatives(p, shapes=True) for p in parents)
    ctrl_shp.set_shape("hand", "arm", "|hand", shape_type="Cube", **saved)
    for parent in parents:
        assert cmds.listRelatives(parent, shapes=True) == [
            parent + "Box",
            parent + "Body",
        ]
    assert all(cmds.isConnected(*pair) for pair in links)
    assert cmds.getAttr("armBody.deformType") == 1
    assert cmds.getAttr("armBody.overrideColor") == 21
    assert cmds.getAttr("armBox.offset1P") == 3.25
    assert cmds.getAttr("handBox.showShape")
    assert cmds.ls(selection=True) == list(parents)

    # 再作成と削除はそれぞれ独立した1件の履歴
    cmds.undo()
    assert all(not cmds.listRelatives(p, shapes=True) for p in parents)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert (
        cmds.ls("armBody", "handBody", "armBox", "handBox", uuid=True)
        == original
    )
    assert all(cmds.isConnected(*pair) for pair in links)
    cmds.redo()
    assert all(not cmds.listRelatives(p, shapes=True) for p in parents)
    cmds.redo()
    assert all(cmds.isConnected(*pair) for pair in links)
    assert all(ctrl_shp.shape_state(p).focus_is_first for p in parents)
    assert cmds.ls(selection=True) == list(parents)


def test_restore_after_flush_only_rebinds_recreated_nodes(
    bd_util_nodes, monkeypatch
):
    """Undo 履歴を消しても同時復元する配線だけ戻し、同名の別実体を使わない。"""
    parents = ("arm", "hand")
    for name in (*parents, "driver"):
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape(*parents, shape_type="Cube", deformable=True)
    ctrl_shp.set_focus(*parents, enabled=True)
    ctrl_shp.set_deformable(*parents, role="focus", deformable=True)
    internal = ("armBDMainShape.geoScaleX", "handBDFocusBBShape.deformScaleY")
    external = ("driver.scaleX", "handBDMainShape.deformScaleX")
    cmds.connectAttr(*internal)
    cmds.connectAttr(*external)
    saved = _saved(*parents)
    ctrl_shp.set_shape(*parents, shape_type=None)

    # 本体と補助の旧実体も外部の接続元も消滅させる
    cmds.delete("driver")
    cmds.flushUndo()
    cmds.createNode("transform", name="driver")
    cmds.setAttr("driver.scaleX", 7)
    reconnect = _build.reconnect_shapes

    def collect_before_connect(*args):
        """実体の対応付け後、再接続前に履歴の参照が解放される場合を再現する。"""
        gc.collect()
        return reconnect(*args)

    monkeypatch.setattr(_build, "reconnect_shapes", collect_before_connect)
    ctrl_shp.set_shape(*parents, shape_type="Cube", **saved)
    assert cmds.isConnected(*internal)
    assert not cmds.isConnected(*external)
    assert cmds.getAttr(external[1]) == 1


def test_restore_only_missing_pair(bd_util_nodes):
    """新規本体の親だけに補助を戻し、既存の補助や管理外の子を維持する。"""
    for name in ("arm", "hand", "leg"):
        cmds.createNode("transform", name=name)
    cmds.createNode("transform", name="before", parent="arm")
    cmds.createNode("locator", name="guide", parent="arm")
    cmds.createNode("transform", name="after", parent="arm")
    cmds.createNode("bdCtrlShp_FocusBoundingBox", name="keep", parent="hand")
    cmds.createNode("bdCtrlShp_Cube", name="body", parent="leg")
    cmds.setAttr("keep.offset2P", 7)
    current = cmds.ls("keep", "body", uuid=True)
    settings = {
        "|" + name: ctrl_shp.FocusSettings(name + "Box", (("offset2P", 4.0),))
        for name in ("arm", "hand", "leg")
    }
    cmds.flushUndo()
    ctrl_shp.set_shape(
        "arm", "hand", "leg", shape_type="Cube", focus_settings=settings
    )
    assert cmds.listRelatives("arm", children=True) == [
        "before",
        "armBox",
        "guide",
        "after",
        "armBDMainShape",
    ]
    assert cmds.getAttr("armBox.offset2P") == 4
    assert not cmds.objExists("handBox") and not cmds.objExists("legBox")
    assert cmds.ls("keep", "body", uuid=True) == current
    assert cmds.getAttr("keep.offset2P") == 7
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.listRelatives("arm", children=True) == [
        "before",
        "guide",
        "after",
    ]
    assert cmds.listRelatives("hand", shapes=True) == ["keep"]


def test_restore_failure_rolls_back_both_roles(bd_util_nodes, monkeypatch):
    """再接続後の例外で作成全体が戻り、削除の履歴とコールバックを維持する。"""
    cmds.createNode("transform", name="arm")
    ctrl_shp.set_shape("arm", shape_type="Cube", deformable=True)
    ctrl_shp.set_focus("arm", enabled=True)
    cmds.connectAttr("arm.scale", "armBDMainShape.deformScale")
    saved = _saved("arm")
    history = []
    cmds.flushUndo()
    ctrl_shp.set_shape("arm", shape_type=None, on_deleted=history.append)
    reconnect = _build.reconnect_shapes
    connected = []

    def fail(*args, **kwargs):
        """配線と補助の作成を実際に終えた時点で例外を発生させる。"""
        reconnect(*args, **kwargs)
        connected.append(
            cmds.isConnected("arm.scale", "armBDMainShape.deformScale")
        )
        connected.append(ctrl_shp.shape_state("arm").focus_is_first)
        raise RuntimeError("再接続後の失敗")

    monkeypatch.setattr(_build, "reconnect_shapes", fail)
    with pytest.raises(RuntimeError):
        ctrl_shp.set_shape("arm", shape_type="Cube", **saved)
    assert connected == [True, True]
    assert history == [True] and not cmds.listRelatives("arm", shapes=True)
    cmds.undo()
    assert history == [True, False]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.isConnected("arm.scale", "armBDMainShape.deformScale")
    assert ctrl_shp.shape_state("arm").focus_is_first


def test_protection_and_lock_before_none(bd_util_nodes):
    """補助のロックは全件の削除を中止し、追加属性は親単位で両方を守る。"""
    parents = ("arm", "hand")
    for name in parents:
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape(*parents, shape_type="Cube")
    ctrl_shp.set_focus(*parents, enabled=True)
    box = "handBDFocusBBShape"
    cmds.lockNode(box, lock=True)
    cmds.flushUndo()
    history = []
    with pytest.raises(ValueError, match="hand"):
        ctrl_shp.set_shape(
            *parents, shape_type=None, on_deleted=history.append
        )
    assert not history and cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.lockNode(box, lock=False)
    cmds.addAttr(box, longName="userSetting", at="bool")
    cmds.flushUndo()
    preview = ctrl_shp.ShapeQuery(*parents).preview_shape(shape_type=None)
    assert preview.would_change and [
        c.controller_name for c in preview.skipped
    ] == ["hand"]
    ctrl_shp.set_shape(*parents, shape_type=None, on_deleted=history.append)
    assert history == [True] and not cmds.listRelatives("arm", shapes=True)
    assert cmds.objExists(box + ".userSetting")
    assert cmds.objExists("handBDMainShape")
    cmds.undo()
    assert history == [True, False]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert all(ctrl_shp.shape_state(p).focus_is_first for p in parents)
