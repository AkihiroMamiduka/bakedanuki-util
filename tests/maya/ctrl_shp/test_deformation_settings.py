# coding: utf-8
"""本体と補助シェイプから変形設定を変更せずに取得する。"""

from dataclasses import FrozenInstanceError

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp.deformation import (
    DeformConnection,
    DeformationSettings,
    capture_deformation_settings,
)

pytestmark = pytest.mark.maya

_TYPES = ("bdCtrlShp_DeformableCube", "bdCtrlShp_DeformableFocusBoundingBox")


@pytest.mark.parametrize("node_type", _TYPES)
def test_capture_input_connections(bd_util_nodes, node_type):
    """別タイプの接続も保持し、直接入力と単位変換ノードを区別する。"""
    shape = cmds.createNode(node_type)
    driver = cmds.createNode("transform", name="driver")
    source = cmds.createNode("network", name="source")
    cmds.addAttr(source, longName="items", at="compound", nc=1, multi=True)
    cmds.addAttr(source, longName="weight", at="double", parent="items")
    cmds.setAttr(f"{shape}.deformType", 2)
    cmds.setAttr(f"{shape}.deformQuatX", 0.25)
    for output, destination in (
        ("rotateOrder", "deformRotateOrder"),
        ("scaleY", "deformScaleY"),
        ("scaleX", "deformRotateX"),
        ("worldMatrix[0]", "deformMatrix"),
        ("visibility", "visibility"),
    ):
        cmds.connectAttr(f"{driver}.{output}", f"{shape}.{destination}")
    cmds.connectAttr(f"{source}.items[7].weight", f"{shape}.deformQuatW")
    convert = cmds.connectionInfo(
        f"{shape}.deformRotateX", sourceFromDestination=True
    ).split(".")[0]
    assert cmds.nodeType(convert) == "unitConversion"

    # 既存の手入力値と Undo 履歴を変更せず、配線を定義順で取得する
    wrapped = bdu.Nodes().existing(shape)
    cmds.select(driver, replace=True)
    cmds.flushUndo()
    settings = capture_deformation_settings(wrapped)
    assert settings.deform_type == 2
    assert [
        (conn.destination, conn.source_name, conn.source_path)
        for conn in settings.connections
    ] == [
        ("deformMatrix", driver, "worldMatrix[0]"),
        ("deformScaleY", driver, "scale.scaleY"),
        ("deformQuatW", source, "items[7].weight"),
        ("deformRotateX", convert, "output"),
        ("deformRotateOrder", driver, "rotateOrder"),
    ]
    for conn in settings.connections:
        assert (
            om.MFnDependencyNode(conn.source_node.object()).name()
            == conn.source_name
        )
    assert settings.connection_mode("deformQuat") == "components"
    assert settings.connection_mode("deformRotate") == "components"
    assert cmds.getAttr(f"{shape}.deformQuatX") == 0.25
    assert cmds.ls(selection=True) == [driver]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    with pytest.raises(FrozenInstanceError):
        setattr(settings, "deform_type", 1)
    with pytest.raises(FrozenInstanceError):
        setattr(settings.connections[0], "destination", "deformRotate")


@pytest.mark.parametrize("node_type", _TYPES)
def test_capture_independent_and_mixed_inputs(bd_util_nodes, node_type):
    """親だけの配線から子を推測せず、明示接続が混在した場合だけ両方を保持する。"""
    shape = cmds.createNode(node_type)
    wrapped = bdu.Nodes().existing(shape)
    driver = cmds.createNode("transform")
    other = cmds.createNode("transform")
    assert capture_deformation_settings(wrapped) == DeformationSettings(0)
    cmds.connectAttr(f"{driver}.rotateOrder", f"{shape}.deformRotateOrder")
    assert (
        capture_deformation_settings(wrapped).connection_mode("deformRotate")
        is None
    )
    cmds.connectAttr(f"{driver}.scale", f"{shape}.deformScale")
    whole = capture_deformation_settings(wrapped)
    assert whole.connection_mode("deformScale") == "compound"
    assert [c.destination for c in whole.connections] == [
        "deformScale",
        "deformRotateOrder",
    ]

    cmds.connectAttr(f"{other}.scaleZ", f"{shape}.deformScaleZ")
    mixed = capture_deformation_settings(wrapped)
    assert mixed.connection_mode("deformScale") == "mixed"
    assert [(c.destination, c.source_name) for c in mixed.connections] == [
        ("deformScale", driver),
        ("deformScaleZ", other),
        ("deformRotateOrder", driver),
    ]
    cmds.disconnectAttr(f"{driver}.scale", f"{shape}.deformScale")
    assert (
        capture_deformation_settings(wrapped).connection_mode("deformScale")
        == "components"
    )
    assert whole.connection_mode("deformScale") == "compound"


def test_source_identity_after_rename_and_delete(bd_util_nodes):
    """相対名モードでも登録時の名前を保持し、同名の別実体を拾わない。"""
    cmds.namespace(add="Rig")
    shape = cmds.createNode(_TYPES[0])
    wrapped = bdu.Nodes().existing(shape)
    driver = cmds.createNode("transform", name="Rig:driver")
    cmds.connectAttr(f"{driver}.matrix", f"{shape}.deformMatrix")
    cmds.namespace(set=":Rig")
    cmds.namespace(relativeNames=True)
    try:
        saved = capture_deformation_settings(wrapped)
        (conn,) = saved.connections
        assert conn.source_name == "Rig:driver"
        cmds.rename("driver", "moved")
        assert (
            om.MFnDependencyNode(conn.source_node.object()).absoluteName()
            == ":Rig:moved"
        )
        assert saved == capture_deformation_settings(wrapped)
        cmds.delete("moved")
        assert not conn.source_node.isValid()
        cmds.createNode("transform", name="driver")
        assert not conn.source_node.isValid()
        assert conn.source_name == "Rig:driver"
        assert capture_deformation_settings(wrapped).connections == ()
        cmds.connectAttr("driver.matrix", f":{shape}.deformMatrix")
        assert capture_deformation_settings(wrapped) != saved
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(set=":")


def test_capture_requires_valid_deformable_box(bd_util_nodes):
    """対象外や削除済みのノード、未定義の入力を受け付けない。"""
    bd_nodes = bdu.Nodes()
    for name in ("bdCtrlShp_Cube", "bdCtrlShp_Sphere", "locator"):
        with pytest.raises(TypeError):
            capture_deformation_settings(
                bd_nodes.existing(cmds.createNode(name))
            )
    shape = cmds.createNode(_TYPES[0])
    wrapped = bd_nodes.existing(shape)
    conn = DeformConnection(
        "deformScale", om.MObjectHandle(wrapped.m_obj), "localScale", shape
    )
    with pytest.raises(ValueError):
        DeformationSettings(0, (conn, conn))
    with pytest.raises(TypeError):
        DeformationSettings(True)
    for invalid in (-1, 4):
        with pytest.raises(ValueError):
            DeformationSettings(invalid)
    with pytest.raises(ValueError):
        DeformationSettings(0).connection_mode("deformRotateOrder")
    cmds.delete(shape)
    with pytest.raises(ValueError):
        capture_deformation_settings(wrapped)
