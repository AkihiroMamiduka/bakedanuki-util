# coding: utf-8
"""シェイプの全入出力を削除前に切断し、同じ履歴で取り消す。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp._connections import (
    disconnect_error,
    disconnect_shapes,
    shape_connections,
)

pytestmark = pytest.mark.maya


def _node(name):
    """対象のシーン内のノードを実体として受け取る。"""
    return om.MSelectionList().add(name).getDependNode(0)


def test_all_direct_connections_before_delete(bd_util_nodes):
    """変換ノード、配列、対象同士の配線、複合属性と成分の混在を保持する。"""
    main = cmds.createNode("bdCtrlShp_DeformableCube")
    focus = cmds.createNode("bdCtrlShp_DeformableFocusBoundingBox")
    driver = cmds.createNode("transform")
    output = cmds.createNode("transform")
    multiply = cmds.createNode("multMatrix")
    cmds.connectAttr(f"{driver}.scale", f"{main}.deformScale")
    cmds.connectAttr(f"{main}.deformScale", f"{focus}.deformScale")
    cmds.connectAttr(f"{driver}.scaleZ", f"{focus}.deformScaleZ")
    cmds.connectAttr(f"{main}.deformScaleY", f"{output}.scaleY")
    cmds.connectAttr(f"{main}.worldMatrix[0]", f"{multiply}.matrixIn[7]")
    cmds.connectAttr(f"{driver}.scaleX", f"{main}.deformRotateX")
    cmds.connectAttr(f"{main}.deformScaleX", f"{output}.rotateY")
    cmds.connectAttr(f"{main}.deformScaleX", f"{output}.scaleX")
    incoming = cmds.listConnections(
        f"{main}.deformRotateX", source=True, destination=False
    )[0]
    outgoing = cmds.listConnections(
        f"{output}.rotateY", source=True, destination=False
    )[0]
    assert (
        cmds.nodeType(incoming) == cmds.nodeType(outgoing) == "unitConversion"
    )

    # 通常版と変形版で共用する接続情報に、実際の両端だけを退避する
    shapes = _node(main), _node(focus)
    cmds.flushUndo()
    links = shape_connections((*shapes, shapes[0]))
    assert len(links) == 8
    assert {
        (
            om.MFnDependencyNode(link.source_node.object()).name(),
            link.source_path,
            om.MFnDependencyNode(link.destination_node.object()).name(),
            link.destination_path,
        )
        for link in links
    } == {
        (driver, "scale", main, "deformScale"),
        (main, "deformScale", focus, "deformScale"),
        (driver, "scale.scaleZ", focus, "deformScale.deformScaleZ"),
        (main, "deformScale.deformScaleY", output, "scale.scaleY"),
        (main, "worldMatrix[0]", multiply, "matrixIn[7]"),
        (incoming, "output", main, "deformRotate.deformRotateX"),
        (main, "deformScale.deformScaleX", outgoing, "input"),
        (main, "deformScale.deformScaleX", output, "scale.scaleX"),
    }
    assert all(disconnect_error(link) is None for link in links)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 切断を先に反映しても、両端の変換ノードと対象外の配線はそのまま残す
    manager = bdu.ModifierManager()
    disconnect_shapes(manager, shapes, links)
    assert shape_connections(shapes) == ()
    assert cmds.isConnected(f"{driver}.scaleX", f"{incoming}.input")
    assert cmds.isConnected(f"{outgoing}.output", f"{output}.rotateY")
    manager.undo_it()
    assert set(shape_connections(shapes)) == set(links)
    manager.redo_it()
    assert shape_connections(shapes) == ()
    manager.rollback()
    assert set(shape_connections(shapes)) == set(links)
    assert not manager.can_undo and not manager.can_redo


def test_disconnect_refuses_locked_destination_before_any_edit(bd_util_nodes):
    """親属性のロックも検出し、ほかの切断を予約する前に中止する。"""
    main = cmds.createNode("bdCtrlShp_DeformableCube")
    driver = cmds.createNode("transform")
    output = cmds.createNode("transform")
    cmds.connectAttr(f"{driver}.scaleX", f"{main}.deformScaleX")
    cmds.connectAttr(f"{main}.deformScaleX", f"{output}.scaleX")
    shapes = (_node(main),)
    links = shape_connections(shapes)
    manager = bdu.ModifierManager()
    cmds.setAttr(f"{output}.scale", lock=True)
    locked = next(link for link in links if link.destination.isLocked)
    assert f"{output}.scaleX" in disconnect_error(locked)
    with pytest.raises(ValueError, match="ロック"):
        disconnect_shapes(manager, shapes, links)
    assert not manager.can_undo
    assert set(shape_connections(shapes)) == set(links)

    # 接続元のロックを維持したまま、切断と取り消しができる
    cmds.setAttr(f"{output}.scale", lock=False)
    cmds.setAttr(f"{driver}.scaleX", lock=True)
    disconnect_shapes(manager, shapes, links)
    manager.undo_it()
    assert set(shape_connections(shapes)) == set(links)
    assert cmds.getAttr(f"{driver}.scaleX", lock=True)


def test_disconnect_rechecks_current_nodes_before_edit(bd_util_nodes):
    """接続元が同名で作り直された場合、別の実体に対する切断を行わない。"""
    main = cmds.createNode("bdCtrlShp_Cube")
    shapes = (_node(main),)
    manager = bdu.ModifierManager()
    disconnect_shapes(manager, shapes, ())
    assert not manager.can_undo
    driver = cmds.createNode("transform", name="source")
    cmds.connectAttr(f"{driver}.visibility", f"{main}.visibility")
    links = shape_connections(shapes)
    cmds.delete(driver)
    cmds.createNode("transform", name=driver)
    cmds.connectAttr(f"{driver}.visibility", f"{main}.visibility")
    with pytest.raises(RuntimeError, match="事前確認後"):
        disconnect_shapes(manager, shapes, links)
    assert cmds.isConnected(f"{driver}.visibility", f"{main}.visibility")
    assert not manager.can_undo


def test_disconnect_distinguishes_same_name_outputs(bd_util_nodes):
    """同じ名前と属性でも、別の実体へ出ている接続を取りこぼさない。"""
    main = cmds.createNode("bdCtrlShp_Cube")
    shapes = (_node(main),)
    for parent in ("left", "right"):
        cmds.createNode("transform", name=parent)
        cmds.createNode("transform", name="display", parent=parent)
        cmds.connectAttr(f"{main}.visibility", f"|{parent}|display.visibility")
    links = shape_connections(shapes)
    assert len(links) == 2
    assert links[0].destination_node != links[1].destination_node
    assert links[0].destination_path == links[1].destination_path
    manager = bdu.ModifierManager()
    disconnect_shapes(manager, shapes, links)
    assert not shape_connections(shapes)
    manager.undo_it()
    assert set(shape_connections(shapes)) == set(links)


def test_refuse_remaining_connections_after_disconnect(
    bd_util_nodes, monkeypatch
):
    """切断の反映が不完全なとき、削除へ進まず操作全体を巻き戻せる。"""
    main = cmds.createNode("bdCtrlShp_Cube")
    driver = cmds.createNode("transform")
    cmds.connectAttr(f"{driver}.visibility", f"{main}.visibility")
    output = cmds.createNode("transform")
    cmds.connectAttr(f"{main}.visibility", f"{output}.visibility")
    shapes = (_node(main),)
    links = shape_connections(shapes)
    manager = bdu.ModifierManager()
    execute = manager.do_it_dg

    def keep_first(instance):
        """反映時に配線の一部が戻る状態を再現する。"""
        instance.dg_mod.connect(links[0].source, links[0].destination)
        execute()

    monkeypatch.setattr(bdu.ModifierManager, "do_it_dg", keep_first)
    with pytest.raises(RuntimeError, match="接続が残って"):
        disconnect_shapes(manager, shapes, links)
    assert len(shape_connections(shapes)) == 1
    manager.rollback()
    assert set(shape_connections(shapes)) == set(links)
