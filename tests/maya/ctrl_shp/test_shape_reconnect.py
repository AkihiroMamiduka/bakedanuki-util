# coding: utf-8
"""削除済みの両端を新しいシェイプへ対応付け、元の直接接続だけを復元する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp._connections import (
    disconnect_shapes,
    shape_connections,
)
from bd_util.maya.ctrl_shp._reconnect import reconnect_shapes, resolve_plug

pytestmark = pytest.mark.maya


def _node(name):
    """ノード名からテスト対象の実体を取得する。"""
    return om.MSelectionList().add(name).getDependNode(0)


def _replace(manager, *changes):
    """両端の切断と削除後も、元の実体を辞書のキーとして引けることを確認する。"""
    nodes = tuple(_node(name) for name, _ in changes)
    parents = [om.MFnDagNode(obj).parent(0) for obj in nodes]
    connections = shape_connections(nodes)
    replacements = dict.fromkeys(om.MObjectHandle(obj) for obj in nodes)
    disconnect_shapes(manager, nodes, connections)
    for obj in nodes:
        manager.dag_mod.deleteNode(obj, False)
        manager.do_it_dag()
    for handle, parent, (_, kind) in zip(
        tuple(replacements), parents, changes, strict=True
    ):
        assert handle.isAlive() and not handle.isValid()
        assert handle in replacements
        replacements[handle] = manager.dag_mod.createNode(kind, parent)
    manager.do_it_dag()
    assert len(replacements) == len(nodes)
    return connections, replacements


def test_restore_both_ends_in_one_edit(bd_util_nodes):
    """両端の置換、共有、変換、配列、非一意名を含め、元の接続を一度だけ作り直す。"""
    a = cmds.createNode("bdCtrlShp_Cube")
    b = cmds.createNode("bdCtrlShp_Cube")
    driver = cmds.createNode("transform")
    matrix = cmds.createNode("multMatrix")
    cmds.addAttr(driver, ln="items", at="compound", nc=1, multi=True)
    cmds.addAttr(driver, ln="visible", at="bool", parent="items")
    cmds.connectAttr(f"{driver}.items[7].visible", f"{a}.visibility")
    cmds.connectAttr(f"{a}.visibility", f"{b}.visibility")
    cmds.connectAttr(f"{b}.worldMatrix[0]", f"{matrix}.matrixIn[5]")
    cmds.connectAttr(f"{a}.visibility", f"{driver}.rx")
    for parent in ("left", "right"):
        cmds.createNode("transform", name=parent)
        cmds.createNode("transform", name="out", parent=parent)
        cmds.connectAttr(f"{a}.visibility", f"|{parent}|out.visibility")
    conversion = cmds.listConnections(f"{driver}.rx")[0]
    assert cmds.nodeType(conversion) == "unitConversion"
    cmds.rename(driver, "source")

    manager = bdu.ModifierManager()
    kind = "bdCtrlShp_DeformableCube"
    links, replacements = _replace(manager, (a, kind), (b, kind))
    assert len(links) == 6
    assert reconnect_shapes(manager, links, replacements) == ()

    def check():
        """削除前の実体になかった余分な変換や接続がないことも照合する。"""
        current = shape_connections(replacements.values())
        assert len(current) == len(links)
        assert cmds.ls(type="unitConversion") == [conversion]
        for link in links:
            source = replacements.get(
                link.source_node, link.source_node.object()
            )
            dest = replacements.get(
                link.destination_node, link.destination_node.object()
            )
            plug = resolve_plug(dest, link.destination_path)
            assert plug.sourceWithConversion() == resolve_plug(
                source, link.source_path
            )

    check()
    manager.undo_it()
    assert cmds.isConnected(f"{a}.visibility", f"{b}.visibility")
    assert cmds.isConnected(f"{b}.worldMatrix[0]", f"{matrix}.matrixIn[5]")
    manager.redo_it()
    check()


def test_restore_compound_and_component_together(bd_util_nodes):
    """一括・成分別の混在と、入力の単位変換を含めて別の型にもそのまま戻す。"""
    body = cmds.createNode("bdCtrlShp_DeformableCube")
    driver = cmds.createNode("transform")
    other = cmds.createNode("transform")
    cmds.connectAttr(f"{driver}.scale", f"{body}.deformScale")
    cmds.connectAttr(f"{other}.scaleZ", f"{body}.deformScaleZ")
    cmds.connectAttr(f"{driver}.rotateOrder", f"{body}.deformRotateOrder")
    cmds.connectAttr(f"{driver}.scaleX", f"{body}.deformRotateX")
    conversion = cmds.listConnections(f"{body}.deformRotateX")[0]
    assert cmds.nodeType(conversion) == "unitConversion"

    manager = bdu.ModifierManager()
    kind = "bdCtrlShp_DeformableFocusBoundingBox"
    links, replacements = _replace(manager, (body, kind))
    assert len(links) == 4
    driver = cmds.rename(driver, "renamed")
    assert reconnect_shapes(manager, links, replacements) == ()
    new = om.MFnDependencyNode(next(iter(replacements.values()))).name()
    assert cmds.isConnected(f"{driver}.scale", f"{new}.deformScale")
    assert cmds.isConnected(f"{other}.scaleZ", f"{new}.deformScaleZ")
    assert cmds.isConnected(
        f"{driver}.rotateOrder", f"{new}.deformRotateOrder"
    )
    assert cmds.isConnected(f"{conversion}.output", f"{new}.deformRotateX")
    assert cmds.ls(type="unitConversion") == [conversion]
    manager.rollback()
    assert cmds.isConnected(f"{driver}.scale", f"{body}.deformScale")
    assert cmds.isConnected(f"{other}.scaleZ", f"{body}.deformScaleZ")


def test_incompatible_plug_definition():
    """疑似的な置換先で、同名でも単位や列挙値が異なる接続を復元対象から外す。"""
    old = cmds.createNode("network")
    new = cmds.createNode("network")
    driver = cmds.createNode("transform")
    cmds.addAttr(old, ln="factor", at="double")
    cmds.addAttr(new, ln="factor", at="doubleAngle")
    cmds.addAttr(old, ln="state", at="enum", en="A:B=3")
    cmds.addAttr(new, ln="state", at="enum", en="A:C=3")
    cmds.connectAttr(f"{driver}.scaleX", f"{old}.factor")
    cmds.connectAttr(f"{driver}.rotateOrder", f"{old}.state")
    manager = bdu.ModifierManager()
    target = _node(old)
    links = shape_connections((target,))
    disconnect_shapes(manager, (target,), links)
    warnings = reconnect_shapes(
        manager, links, {om.MObjectHandle(target): _node(new)}
    )
    assert len(warnings) == 2
    assert all("型" in message for message in warnings)
    assert not shape_connections((_node(new),))
    manager.rollback()
    assert cmds.isConnected(f"{driver}.scaleX", f"{old}.factor")
    assert cmds.isConnected(f"{driver}.rotateOrder", f"{old}.state")


def test_unsupported_connection_is_reported(bd_util_nodes):
    """対応する属性が片方にしかない入出力を警告し、そのほかは復元する。"""
    body = cmds.createNode("bdCtrlShp_DeformableCube")
    driver = cmds.createNode("transform")
    output = cmds.createNode("transform")
    cmds.connectAttr(f"{driver}.scale", f"{body}.deformScale")
    cmds.connectAttr(f"{body}.deformScaleY", f"{output}.scaleY")
    cmds.connectAttr(f"{driver}.visibility", f"{body}.visibility")
    manager = bdu.ModifierManager()
    links, replacements = _replace(manager, (body, "bdCtrlShp_Cube"))
    warnings = reconnect_shapes(manager, links, replacements)
    assert len(warnings) == 2
    assert all(
        body in message and "deformScale" in message for message in warnings
    )
    assert any(driver in message for message in warnings)
    assert any(output in message for message in warnings)
    assert len(shape_connections(replacements.values())) == 1
    manager.rollback()
    assert cmds.isConnected(f"{driver}.scale", f"{body}.deformScale")
    assert cmds.isConnected(f"{body}.deformScaleY", f"{output}.scaleY")


@pytest.mark.parametrize("case", ("other", "locked", "removed", "unsupported"))
def test_reconnect_refuses_changed_external_end(bd_util_nodes, case):
    """失われた外部実体、既存入力、接続先ロックを上書きせず実行前に中止する。"""
    ordinary = "bdCtrlShp_Cube"
    deformable = "bdCtrlShp_DeformableCube"
    body = cmds.createNode(deformable if case == "unsupported" else ordinary)
    driver = cmds.createNode("transform")
    output = cmds.createNode("transform")
    cmds.connectAttr(f"{driver}.visibility", f"{body}.visibility")
    if case == "unsupported":
        cmds.connectAttr(f"{body}.deformScaleX", f"{output}.scaleX")
    else:
        cmds.connectAttr(f"{body}.visibility", f"{output}.visibility")
    manager = bdu.ModifierManager()
    kind = ordinary if case == "unsupported" else deformable
    links, replacements = _replace(manager, (body, kind))
    if case == "other":
        cmds.connectAttr(f"{driver}.visibility", f"{output}.visibility")
    elif case == "locked":
        cmds.setAttr(f"{output}.visibility", lock=True)
    else:
        cmds.delete(output)
        cmds.createNode("transform", name=output)
    with pytest.raises(RuntimeError):
        reconnect_shapes(manager, links, replacements)
    assert not shape_connections(replacements.values())
    if case == "other":
        assert cmds.isConnected(f"{driver}.visibility", f"{output}.visibility")
