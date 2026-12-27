# coding: utf-8
"""アイコン撮影専用の本体探索と、変形前の形状属性の取得を確認する。"""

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
    """全形状の通常版・変形版とも、親と本体から同じ初期設定を取得する。"""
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
    """変形入力・描画・カラーを除き、シーンや履歴を変えずに最新の差分を読む。"""
    parent = cmds.createNode("transform")
    body = cmds.createNode("bdCtrlShp_DeformableCube", parent=parent)
    driver = cmds.createNode("transform")
    cmds.connectAttr(driver + ".matrix", body + ".deformMatrix")
    cmds.setAttr(body + ".drawStyle", 1)
    cmds.setAttr(body + ".overrideEnabled", True)
    cmds.select(driver)
    linear = cmds.currentUnit(query=True, linear=True)
    angle = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(linear="cm", angle="deg")
        attrs = {"geoRotateX": 35, "geoOffsetZ": 5.2, "fin": True, "axis1": 4}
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
