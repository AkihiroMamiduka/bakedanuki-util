# coding: utf-8
"""アイコン撮影用の本体探索、変形前の形状と撮影方向の取得を確認する。"""

import math

from maya import cmds
from maya.api import OpenMaya as om
import pytest

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import icon_capture

pytestmark = pytest.mark.maya


def _node(name: str) -> om.MObject:
    """テスト用に作成したノードの実体を返す。"""
    return om.MSelectionList().add(name).getDependNode(0)


@pytest.mark.parametrize("name", ctrl_shp.shape_names())
def test_all_main_shapes(bd_util_nodes, name):
    """全形状の通常版・変形版とも、初期設定と Fill の差分を取得する。"""
    definition = ctrl_shp.shape_definition(name)
    for node_type in (definition.node_type, definition.deformable_node_type):
        parent = cmds.createNode("joint")
        body = cmds.createNode(node_type, parent=parent)
        node = _node(body)
        assert icon_capture.resolve_source(_node(parent)) == node
        assert icon_capture.resolve_source(body) == node
        expected = ctrl_shp.IconCaptureSettings(name, 0, 0)
        assert icon_capture.settings_from_source(parent) == expected
        assert icon_capture.settings_from_source(node) == expected
        cmds.setAttr(body + ".drawStyle", 1)
        assert icon_capture.settings_from_source(node).attributes == {
            "drawStyle": 1
        }


def test_source_search_order(bd_util_nodes):
    """浅い階層を優先し、同じ階層では親と本体の並び順に追従する。"""
    root = cmds.createNode("transform")
    left = cmds.createNode("transform", parent=root)
    right = cmds.createNode("joint", parent=root)
    nested = cmds.createNode("transform", parent=left)
    cmds.createNode("bdCtrlShp_Cube", parent=nested)
    cmds.createNode("bdCtrlShp_Gallery", parent=root)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=root)
    focus = cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", parent=right
    )
    a = cmds.createNode("bdCtrlShp_DeformableCircle", parent=right)
    b = cmds.createNode("bdCtrlShp_Gear", parent=right)

    # 深い左枝を飛ばして右枝へ進み、通常の直下照会には影響を与えない
    assert icon_capture.resolve_source(root) == _node(a)
    with pytest.raises(ValueError):
        icon_capture.resolve_source(focus)
    assert ctrl_shp.main_shape(root) is None
    with pytest.raises(ValueError, match="本体"):
        ctrl_shp.main_shape(right)
    cmds.reorder(b, front=True)
    assert icon_capture.resolve_source(root) == _node(b)
    first = cmds.createNode("bdCtrlShp_Line", parent=left)
    assert icon_capture.resolve_source(root) == _node(first)
    direct = cmds.createNode("bdCtrlShp_Sphere", parent=root)
    assert icon_capture.resolve_source(root) == _node(direct)


def test_ineligible_sources(bd_util_nodes):
    """本体がない親、補助シェイプ、DAG 外のノード、削除済み実体を拒否する。"""
    root = cmds.createNode("transform")
    for node_type in (
        "bdCtrlShp_Gallery",
        "bdCtrlShp_FocusBoundingBox",
        "bdCtrlShp_DeformableFocusBoundingBox",
        "locator",
    ):
        shape = cmds.createNode(node_type, parent=root)
        with pytest.raises(ValueError):
            icon_capture.resolve_source(shape)
    with pytest.raises(ValueError):
        icon_capture.resolve_source(root)
    with pytest.raises(ValueError):
        icon_capture.resolve_source(cmds.createNode("network"))

    deleted = cmds.createNode("bdCtrlShp_Cube", parent=root)
    old = _node(deleted)
    cmds.delete(deleted)
    cmds.createNode("bdCtrlShp_Cube", name=deleted, parent=root)
    with pytest.raises(ValueError):
        icon_capture.settings_from_source(old)


def test_source_names(bd_util_nodes):
    """曖昧な短名は拒否し、明示した DAG パスの側を使う。"""
    cmds.namespace(add="rig")
    for name, shape in (("a", "Cube"), ("b", "Gear")):
        parent = cmds.createNode("transform", name=name)
        cmds.createNode("transform", name="rig:arm", parent=parent)
        cmds.createNode("bdCtrlShp_" + shape, parent=f"|{name}|rig:arm")
    for invalid in ("rig:arm", "missing", "a.translateX", "rig:*", ""):
        with pytest.raises(ValueError):
            icon_capture.resolve_source(invalid)
    assert icon_capture.settings_from_source("|b|rig:arm").shape_type == "Gear"


def test_read_static_source_without_editing(bd_util_nodes):
    """変形入力・線幅・カラーを除き、シーンや履歴を変えずに最新の差分を読む。"""
    parent = cmds.createNode("transform")
    body = cmds.createNode("bdCtrlShp_DeformableCube", parent=parent)
    driver = cmds.createNode("transform")
    cmds.connectAttr(driver + ".matrix", body + ".deformMatrix")
    cmds.setAttr(body + ".drawWidth", 57)
    cmds.setAttr(body + ".overrideEnabled", True)
    cmds.select(driver)
    linear = cmds.currentUnit(query=True, linear=True)
    angle = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(linear="cm", angle="deg")
        attrs = {
            "geoRotateX": 35,
            "geoOffsetZ": 5.2,
            "fin": True,
            "axis1": 4,
            "drawStyle": 1,
        }
        for name, value in attrs.items():
            cmds.setAttr(f"{body}.{name}", value)
        cmds.currentUnit(linear="m", angle="rad")
        cmds.flushUndo()

        # 読み取り時にはカメラの回転を変更せず、指定した角度をそのまま渡す
        settings = icon_capture.settings_from_source(
            parent, azimuth=26, elevation=58, roll=-12
        )
        assert settings.attributes == pytest.approx(attrs)
        assert (settings.azimuth, settings.elevation, settings.roll) == (
            26,
            58,
            -12,
        )
        assert cmds.ls(selection=True) == [driver]
        assert cmds.isConnected(driver + ".matrix", body + ".deformMatrix")
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)

        cmds.setAttr(body + ".fin", False)
        assert "fin" not in icon_capture.settings_from_source(body).attributes
        assert settings.attributes["fin"] is True
    finally:
        cmds.currentUnit(linear=linear, angle=angle)


def test_camera_relative_to_source(bd_util_nodes):
    """シーンや履歴を変えず、親階層と非一様スケールを除いた撮影方向を読む。"""
    root = cmds.createNode("transform")
    parent = cmds.createNode("transform", parent=root)
    body = cmds.createNode("bdCtrlShp_DeformableGear", parent=parent)
    cmds.setAttr(body + ".rootSize", 1.5)
    driver = cmds.createNode("transform")
    cmds.connectAttr(driver + ".matrix", body + ".deformMatrix")
    camera = cmds.createNode("transform", parent=root)
    lens = cmds.createNode("camera", parent=camera)
    cmds.setAttr(parent + ".translate", -2, 10, 3)
    cmds.setAttr(parent + ".scale", 3, 2, 7)
    cmds.setAttr(camera + ".translate", 12, 9, 2)
    cmds.setAttr(camera + ".scale", 2, 4, 3)
    cmds.setAttr(root + ".rotate", 15, 35, -70)
    cmds.xform(camera, rotateOrder="zxy")
    cmds.setAttr(camera + ".rotate", -28, 130, 35)
    cmds.select(driver)
    unit = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(angle="rad")
        cmds.flushUndo()
        for source, view in ((body, _node(lens)), (_node(parent), camera)):
            settings = icon_capture.settings_from_camera(source, view)
            assert settings.shape_type == "Gear"
            assert settings.attributes == {"rootSize": 1.5}
            assert (
                settings.azimuth,
                settings.elevation,
                settings.roll,
            ) == pytest.approx((130, 28, 35))
        assert cmds.isConnected(driver + ".matrix", body + ".deformMatrix")
        assert cmds.ls(selection=True) == [driver]
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)

        # カメラの移動では変化せず、本体の回転だけを反映する
        cmds.setAttr(camera + ".translate", -13, -7, -5)
        cmds.setAttr(parent + ".rotateY", math.radians(30))
        result = icon_capture.settings_from_camera(root, lens)
        assert result.azimuth == pytest.approx(100)
    finally:
        cmds.currentUnit(angle=unit)


@pytest.mark.parametrize("elevation", (-90, 90))
def test_camera_vertical(bd_util_nodes, elevation):
    """真上・真下で方位角とロールの組が変化しても、画面の上下を再現する。"""
    body = cmds.createNode("bdCtrlShp_Circle")
    camera, lens = cmds.camera()
    cmds.xform(camera, rotateOrder="zxy")
    cmds.setAttr(camera + ".rotate", -elevation, 72, -10)
    settings = icon_capture.settings_from_camera(body, lens)
    expected = om.MDagPath.getAPathTo(_node(lens)).inclusiveMatrix()
    actual = om.MEulerRotation(
        math.radians(-settings.elevation),
        math.radians(settings.azimuth),
        math.radians(settings.roll),
        om.MEulerRotation.kZXY,
    )
    assert actual.asMatrix().isEquivalent(expected, 1e-10)


def test_camera_paths(bd_util_nodes):
    """本体とカメラに複数の経路がある場合は明示した経路から姿勢を取得する。"""
    left = cmds.createNode("transform")
    right = cmds.createNode("transform")
    cmds.setAttr(right + ".rotateY", 45)
    body = cmds.createNode("bdCtrlShp_Cube", parent=left)
    lens = cmds.createNode("camera", parent=left)
    for child in (body, lens):
        cmds.parent(child, right, shape=True, add=True)
    result = icon_capture.settings_from_camera(
        f"|{right}|{body}", f"|{left}|{lens}"
    )
    assert result.azimuth == pytest.approx(-45)
    with pytest.raises(ValueError, match="DAG"):
        icon_capture.settings_from_camera(_node(body), "|persp")


def test_camera_not_available(bd_util_nodes):
    """無効なカメラ、複数カメラを持つ親、回転を取り出せない場合は拒否する。"""
    parent = cmds.createNode("transform")
    body = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    camera, lens = cmds.camera()
    cmds.createNode("camera", parent=camera)
    for invalid in (parent, body, camera, cmds.createNode("network")):
        with pytest.raises(ValueError):
            icon_capture.settings_from_camera(body, invalid)
    cmds.setAttr(parent + ".scaleZ", 0)
    with pytest.raises(ValueError, match="スケール"):
        icon_capture.settings_from_camera(body, lens)
