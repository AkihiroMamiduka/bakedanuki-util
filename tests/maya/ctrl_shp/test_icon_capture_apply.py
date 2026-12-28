# coding: utf-8
"""配布用の撮影条件を既存の本体とカメラにまとめて反映する処理を確認する。"""

import math

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import icon_capture

pytestmark = pytest.mark.maya


def _path(name: str) -> om.MDagPath:
    """テスト対象の実体とワールド行列を照合するためのパスを返す。"""
    return om.MSelectionList().add(name).getDagPath(0)


def _orientation(settings: ctrl_shp.IconCaptureSettings) -> om.MMatrix:
    """真上の構図でも個々の角度に依存せず比較できるよう撮影方向を復元する。"""
    return om.MEulerRotation(
        math.radians(-settings.elevation),
        math.radians(settings.azimuth),
        math.radians(settings.roll),
        om.MEulerRotation.kZXY,
    ).asMatrix()


@pytest.mark.parametrize("name", ctrl_shp.shape_names())
def test_apply_distributed_settings(bd_util_nodes, name):
    """全形状の撮影条件を両版に適用し、初期値への復帰と構図の一致を調べる。"""
    settings = ctrl_shp.icon_capture_settings(name)
    definition = ctrl_shp.shape_definition(name)
    for node_type in (definition.node_type, definition.deformable_node_type):
        parent = cmds.createNode("transform")
        body = cmds.createNode(node_type, parent=parent)
        cmds.setAttr(body + ".rootSize", 2.5)
        style = settings.attributes.get("drawStyle", 0)
        cmds.setAttr(body + ".drawStyle", 1 - style)
        cmds.setAttr(body + ".drawWidth", 7)

        icon_capture.apply_settings(parent, "|persp", settings)
        assert cmds.getAttr(body + ".drawStyle") == style
        # パネルを指定しない再取得では線幅の割合を計算しない
        expected = dict(settings.attributes)
        default_width = 1 if settings.line_width_ratio is not None else 7
        width = expected.pop("drawWidth", default_width)
        assert cmds.getAttr(body + ".drawWidth") == pytest.approx(width)
        actual = icon_capture.settings_from_camera(body, "|persp")
        assert actual.shape_type == name
        assert actual.attributes == pytest.approx(expected)
        assert actual.line_width_ratio is None
        assert _orientation(actual).isEquivalent(_orientation(settings), 1e-9)
        assert cmds.nodeType(body) == node_type


def test_apply_color_cube_fill(bd_util_nodes):
    """ColorCube の太枠と Fill を通常版・変形版の両方で再現する。"""
    attrs = {"wide": True, "wideWidth": 0.32, "drawStyle": 1}
    settings = ctrl_shp.IconCaptureSettings(
        "ColorCube", 32, 24, attributes=attrs
    )
    definition = ctrl_shp.shape_definition("ColorCube")
    for node_type in (definition.node_type, definition.deformable_node_type):
        body = cmds.createNode(node_type)
        cmds.setAttr(body + ".drawWidth", 57)
        icon_capture.apply_settings(body, "|persp", settings)
        assert cmds.getAttr(body + ".drawStyle") == 1
        assert cmds.getAttr(body + ".drawWidth") == 57
        actual = icon_capture.settings_from_camera(body, "|persp")
        assert actual.attributes == pytest.approx(attrs)


@pytest.mark.parametrize("width", [1, 57])
def test_apply_line_width_and_undo(bd_util_nodes, width):
    """割合から逆算せず、元の線幅とカメラの向きを1操作で復元する。"""
    body = cmds.createNode("bdCtrlShp_DeformableColorCube")
    camera, _ = cmds.camera()
    cmds.setAttr(body + ".drawStyle", 1)
    cmds.setAttr(body + ".drawWidth", 7)
    original = _path(camera).inclusiveMatrix()
    settings = ctrl_shp.IconCaptureSettings(
        "ColorCube",
        32,
        24,
        attributes={"drawWidth": width} if width != 1 else {},
        line_width_ratio=0.3290669284519905,
    )
    cmds.flushUndo()
    icon_capture.apply_settings(body, camera, settings)
    updated = _path(camera).inclusiveMatrix()
    assert not updated.isEquivalent(original)
    assert cmds.getAttr(body + ".drawStyle") == 0
    assert cmds.getAttr(body + ".drawWidth") == width
    cmds.undo()
    assert cmds.getAttr(body + ".drawStyle") == 1
    assert cmds.getAttr(body + ".drawWidth") == 7
    assert _path(camera).inclusiveMatrix().isEquivalent(original)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert cmds.getAttr(body + ".drawStyle") == 0
    assert cmds.getAttr(body + ".drawWidth") == width
    assert _path(camera).inclusiveMatrix().isEquivalent(updated)


def test_apply_scene_units_and_undo(bd_util_nodes):
    """単位と回転順が異なる環境でも、本体とカメラを一度に変更・復元できる。"""
    linear = cmds.currentUnit(query=True, linear=True)
    angle = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(linear="cm", angle="deg")
        root = cmds.createNode("transform")
        parent = cmds.createNode("joint", parent=root)
        cmds.setAttr(root + ".translate", 120, -22, 14)
        cmds.setAttr(root + ".rotate", -20, 44, 18)
        cmds.setAttr(parent + ".translate", 3, -8, 9)
        cmds.setAttr(parent + ".rotate", 11, 35, -19)
        cmds.setAttr(parent + ".scale", 2, 3, 4)
        focus = cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=parent)
        body = cmds.createNode("bdCtrlShp_DeformableCube", parent=parent)
        driver = cmds.createNode("transform")
        cmds.connectAttr(driver + ".matrix", body + ".deformMatrix")
        cmds.setAttr(body + ".rootSize", 2.5)
        cmds.setAttr(body + ".drawStyle", 1)
        cmds.setAttr(body + ".drawWidth", 57)
        cmds.setAttr(body + ".overrideEnabled", True)
        cmds.setAttr(body + ".overrideColor", 14)
        camera, lens = cmds.camera()
        cmds.xform(camera, rotateOrder="yzx")
        cmds.setAttr(camera + ".rotate", 9, 19, -17)
        cmds.setAttr(lens + ".centerOfInterest", 35)
        cmds.select(driver)

        # 貼り付け先の表示単位を変えてもJSON内の距離はcm、角度は度
        settings = ctrl_shp.IconCaptureSettings(
            "Cube",
            27,
            -39,
            14,
            {"geoOffsetZ": 5.2, "geoRotateX": 35, "fin": True, "axis1": 4},
        )
        cmds.currentUnit(linear="m", angle="rad")
        old = icon_capture.settings_from_source(body)
        original = _path(camera).inclusiveMatrix()
        parent_matrix = _path(parent).inclusiveMatrix()
        cmds.flushUndo()
        icon_capture.apply_settings(
            _path(body).node(), _path(lens).node(), settings
        )
        actual = icon_capture.settings_from_camera(parent, camera)
        assert actual.attributes == pytest.approx(dict(settings.attributes))
        assert _orientation(actual).isEquivalent(_orientation(settings), 1e-9)
        assert cmds.getAttr(body + ".drawStyle") == 0

        # カメラの視線は本体の原点を通り、撮影前の注視距離を保つ
        updated = _path(camera).inclusiveMatrix()
        center = om.MPoint(0, 0, -35) * updated
        assert center.isEquivalent(om.MPoint() * parent_matrix, 1e-8)
        assert cmds.getAttr(lens + ".centerOfInterest") == pytest.approx(0.35)
        assert _path(parent).inclusiveMatrix().isEquivalent(parent_matrix)

        # 撮影対象外の設定、接続、選択をそのまま残す
        assert cmds.listRelatives(parent, shapes=True) == [focus, body]
        assert cmds.isConnected(driver + ".matrix", body + ".deformMatrix")
        assert cmds.getAttr(body + ".drawWidth") == 57
        assert cmds.getAttr(body + ".overrideEnabled")
        assert cmds.getAttr(body + ".overrideColor") == 14
        assert cmds.ls(selection=True) == [driver]

        cmds.undo()
        assert cmds.getAttr(body + ".drawStyle") == 1
        assert icon_capture.settings_from_source(body) == old
        assert _path(camera).inclusiveMatrix().isEquivalent(original)
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)
        cmds.redo()
        assert cmds.getAttr(body + ".drawStyle") == 0
        assert icon_capture.settings_from_camera(body, camera) == actual
        assert _path(camera).inclusiveMatrix().isEquivalent(updated)
    finally:
        cmds.currentUnit(linear=linear, angle=angle)


def test_reapply_does_not_add_history(bd_util_nodes):
    """既に設定済みの構図を読み直しても空の履歴を作らない。"""
    body = cmds.createNode("bdCtrlShp_ColorCornerCube")
    camera, _ = cmds.camera()
    settings = ctrl_shp.icon_capture_settings("ColorCornerCube")
    icon_capture.apply_settings(body, camera, settings)
    cmds.flushUndo()
    icon_capture.apply_settings(body, camera, settings)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize(
    "reason",
    [
        "mismatch",
        "body_lock",
        "style_lock",
        "width_lock",
        "camera_lock",
        "camera_input",
    ],
)
def test_rejected_settings_leave_scene_intact(bd_util_nodes, reason):
    """一方を編集できないときは、書き込み可能な側も変更せず履歴を保つ。"""
    body = cmds.createNode("bdCtrlShp_Cube")
    camera, _ = cmds.camera()
    cmds.setAttr(body + ".rootSize", 2.5)
    if reason == "body_lock":
        cmds.setAttr(body + ".rootSize", lock=True)
    elif reason == "style_lock":
        cmds.setAttr(body + ".drawStyle", 1)
        cmds.setAttr(body + ".drawStyle", lock=True)
    elif reason == "width_lock":
        cmds.setAttr(body + ".drawWidth", 7)
        cmds.setAttr(body + ".drawWidth", lock=True)
    elif reason == "camera_lock":
        cmds.setAttr(camera + ".translateX", lock=True)
    elif reason == "camera_input":
        driver = cmds.createNode("transform")
        cmds.connectAttr(driver + ".rotateY", camera + ".rotateY")
    settings = ctrl_shp.IconCaptureSettings(
        "Circle" if reason == "mismatch" else "Cube",
        35,
        19,
        attributes={"geoOffsetZ": 1.5},
        line_width_ratio=0.01 if reason == "width_lock" else None,
    )
    before = icon_capture.settings_from_source(body)
    original = _path(camera).inclusiveMatrix()
    cmds.flushUndo()
    with pytest.raises(ValueError):
        icon_capture.apply_settings(body, camera, settings)
    assert icon_capture.settings_from_source(body) == before
    if reason == "width_lock":
        assert cmds.getAttr(body + ".drawWidth") == 7
    assert _path(camera).inclusiveMatrix().isEquivalent(original)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
