# coding: utf-8
"""本体とフォーカス範囲の作成時に、役割ごとに設定値を引き継ぐ。"""

from dataclasses import replace

import pytest
from maya import cmds

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import settings
from bd_util.maya.ctrl_shp.settings import queue_shape_settings

pytestmark = pytest.mark.maya


@pytest.mark.parametrize("focus", [False, True])
@pytest.mark.parametrize("from_flex", [False, True])
@pytest.mark.parametrize("to_flex", [False, True])
def test_role_settings_transfer(bd_util_nodes, focus, from_flex, to_flex):
    """同じ役割の両版で静的値を引き継ぎ、変形入力値や接続は予約しない。"""
    if focus:
        definition = ctrl_shp.FOCUS_DEFINITION
        capture = ctrl_shp.capture_focus_settings
    else:
        definition = ctrl_shp.shape_definition("Cube")
        capture = ctrl_shp.capture_main_settings
    source = cmds.createNode(definition.node_type_for(deformable=from_flex))
    target = cmds.createNode(definition.node_type_for(deformable=to_flex))
    cmds.setAttr(f"{source}.offset1P", 2.75)
    cmds.setAttr(f"{source}.axis1", 4)
    if focus:
        cmds.setAttr(f"{source}.showShape", True)
    else:
        cmds.setAttr(f"{source}.overrideColorG", 0.25)
        cmds.setAttr(f"{source}.geoRotateY", 35.0)
    if from_flex:
        cmds.setAttr(f"{source}.deformType", 3)
        cmds.setAttr(f"{source}.deformScaleZ", 2.0)
        driver = cmds.createNode("transform")
        cmds.connectAttr(f"{driver}.scaleX", f"{source}.deformScaleX")

    # 全属性を一度に予約し、未指定の変形タイプは作成時の値に任せる
    bd_nodes = bdu.Nodes()
    current = capture(bd_nodes.existing(source))
    shape = bd_nodes.existing(target)
    before = capture(shape)
    queue_shape_settings(shape, current)
    assert capture(shape) == before
    bd_nodes.modifier_manager.do_it_dg()
    applied = capture(shape)
    assert dict(applied.values) == pytest.approx(dict(current.values))
    if to_flex:
        assert applied.deformation == (
            ctrl_shp.DeformationSettings(3)
            if from_flex
            else before.deformation
        )
        assert cmds.getAttr(f"{target}.deformScaleZ") == 1.0
    else:
        assert applied.deformation is None

    # 設定全体を同じ履歴で取り消し、やり直せる
    bd_nodes.modifier_manager.undo_it()
    assert capture(shape) == before
    bd_nodes.modifier_manager.redo_it()
    assert capture(shape) == applied


@pytest.mark.parametrize("current_type", [None, 0])
def test_saved_fills_only_missing_settings(bd_util_nodes, current_type):
    """通常版で変更した値や指定済みの変形タイプを保持値で上書きしない。"""
    node = cmds.createNode("bdCtrlShp_DeformableFocusBoundingBox")
    shape = bdu.Nodes().existing.bdCtrlShp_DeformableFocusBoundingBox(node)
    current = ctrl_shp.FocusSettings(
        "box",
        (("axis1", 0), ("showShape", False)),
        None if current_type is None else ctrl_shp.DeformationSettings(0),
    )
    saved = ctrl_shp.FocusSettings(
        "saved",
        (("axis1", 3), ("showShape", True), ("offset2N", -3.5)),
        ctrl_shp.DeformationSettings(2),
    )
    expected = ctrl_shp.get_values(shape)
    expected.update(
        axis1=0,
        showShape=False,
        offset2N=-3.5,
        deformType=2 if current_type is None else 0,
    )
    queue_shape_settings(shape, current, saved)
    shape.modifier_manager.do_it_dg()
    assert ctrl_shp.get_values(shape) == expected


def test_mismatched_role_does_not_queue(bd_util_nodes):
    """保持値の役割が異なる場合は、現在の値を含めて予約を拒否する。"""
    node = cmds.createNode("bdCtrlShp_Cube")
    shape = bdu.Nodes().existing.bdCtrlShp_Cube(node)
    current = ctrl_shp.MainSettings(
        "body", (("size", 3.0),), shape_type="Cube"
    )
    saved = ctrl_shp.FocusSettings("box", (("axis1", 3),))
    before = ctrl_shp.get_values(shape)
    with pytest.raises(TypeError):
        queue_shape_settings(shape, current, saved)
    shape.modifier_manager.do_it_dg()
    assert ctrl_shp.get_values(shape) == before


def test_other_body_settings_do_not_replace_or_queue(bd_util_nodes):
    """別形状の設定が混ざっても削除・切断や共通項目だけの部分適用を行わない。"""
    parent = cmds.createNode("transform", name="ctrl")
    driver = cmds.createNode("transform", name="driver")
    body = cmds.createNode("bdCtrlShp_DeformableCube", parent=parent)
    cmds.connectAttr(f"{driver}.matrix", f"{body}.deformMatrix")
    target = ctrl_shp.main_shape(parent)
    saved = ctrl_shp.MainSettings(
        "body", (("size", 3.0),), shape_type=ctrl_shp.names.CIRCLE
    )
    before = ctrl_shp.capture_main_settings(target)
    with pytest.raises(ValueError, match="Cube"):
        queue_shape_settings(target, None, saved)
    target.modifier_manager.do_it_dg()
    with pytest.raises((RuntimeError, ValueError), match="Cube"):
        ctrl_shp.set_deformable(
            parent, deformable=False, settings={"|ctrl": saved}
        )
    assert ctrl_shp.capture_main_settings(target) == before
    assert cmds.isConnected(f"{driver}.matrix", f"{body}.deformMatrix")


def test_queue_keeps_last_setting_even_when_equal_to_original(bd_util_nodes):
    """同一の変更履歴で元の値を再予約しても、先に予約した値を残さない。"""
    node = cmds.createNode("bdCtrlShp_Cube")
    bd_nodes = bdu.Nodes()
    shape = bd_nodes.existing(node)
    before = ctrl_shp.get_values(shape, "offset1P")["offset1P"]
    queue_shape_settings(
        shape,
        ctrl_shp.MainSettings(
            "body",
            (("offset1P", 3.0), ("overrideColor", 17)),
            shape_type="Cube",
        ),
    )
    queue_shape_settings(
        shape,
        ctrl_shp.MainSettings(
            "body", (("offset1P", before),), shape_type="Cube"
        ),
    )
    bd_nodes.modifier_manager.do_it_dg()
    assert ctrl_shp.get_values(shape, "offset1P")["offset1P"] == before
    assert cmds.getAttr(f"{node}.overrideColor") == 17
    bd_nodes.modifier_manager.undo_it()
    assert cmds.getAttr(f"{node}.overrideColor") == 0


def test_new_cube_partial_saved_settings(bd_util_nodes):
    """本体なしからの再作成では、保持情報にない項目を既定のままにする。"""
    node = cmds.createNode("bdCtrlShp_DeformableCube")
    shape = bdu.Nodes().existing.bdCtrlShp_DeformableCube(node)
    saved = ctrl_shp.MainSettings(
        "body",
        (("overrideColorB", 0.5),),
        ctrl_shp.DeformationSettings(1),
        shape_type="Cube",
    )
    expected = ctrl_shp.get_values(shape)
    expected.update(overrideColorB=0.5, deformType=1)
    queue_shape_settings(shape, None, saved)
    shape.modifier_manager.do_it_dg()
    assert ctrl_shp.get_values(shape) == expected


@pytest.mark.parametrize(
    "name, value, changes",
    [
        ("offset1P", 1.5, {"attr_type": "doubleAngle"}),
        ("axis1", 3, {"enum_items": ((3, "Other"),)}),
        ("overrideColorR", 0.5, {"attr_path": "other.overrideColorR"}),
        ("size", 2.0, {"max_value": 1.0}),
    ],
)
def test_reject_incompatible_target(
    bd_util_nodes, monkeypatch, name, value, changes
):
    """同名でも型・単位・列挙項目・親・範囲が合わなければ予約しない。"""
    node = cmds.createNode("bdCtrlShp_DeformableCube")
    shape = bdu.Nodes().existing.bdCtrlShp_DeformableCube(node)
    current = ctrl_shp.MainSettings(
        "body", (("overrideEnabled", True), (name, value)), shape_type="Cube"
    )
    original = settings.attribute_definition

    def changed_definition(shape_type, key, *, deformable):
        """変形版だけ対象属性の定義が変更された場合を再現する。"""
        attr = original(shape_type, key, deformable=deformable)
        return replace(attr, **changes) if deformable and key == name else attr

    monkeypatch.setattr(settings, "attribute_definition", changed_definition)
    with pytest.raises(ValueError, match=name):
        queue_shape_settings(shape, current)
    shape.modifier_manager.do_it_dg()
    assert not cmds.getAttr(f"{node}.overrideEnabled")
