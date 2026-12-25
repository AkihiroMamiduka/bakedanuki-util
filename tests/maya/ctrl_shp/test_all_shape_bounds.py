# coding: utf-8
"""全形状の変形前の範囲を同じ設定の通常版のローカル境界と照合する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from test_focus_range import _limits, _local_box

pytestmark = pytest.mark.maya


@pytest.mark.parametrize("name", ctrl_shp.shape_names())
def test_base_bounds_keep_live_inputs_for_every_shape(bd_util_nodes, name):
    """両版で静的な調整だけを取り出し、配線・変形結果・選択・履歴を保つ。"""
    definition = ctrl_shp.shape_definition(name)
    arm = cmds.createNode("transform", name="arm")
    hand = cmds.createNode("joint", name="hand")
    fixed = cmds.createNode(definition.node_type, parent=arm)
    moving = cmds.createNode(definition.deformable_node_type, parent=hand)
    driver = cmds.createNode("transform", name="driver")
    cmds.setAttr(f"{hand}.translateY", om.MDistance.internalToUI(-42))
    cmds.setAttr(f"{driver}.scale", -2, 0.5, 3)
    if definition.scale_only:
        source, target = f"{driver}.scale", f"{moving}.deformScale"
    else:
        # 逆変換できない行列でも、変形前の頂点から境界を得られる
        cmds.setAttr(f"{driver}.scaleZ", 0)
        cmds.setAttr(f"{driver}.translateX", om.MDistance.internalToUI(40))
        source, target = f"{driver}.matrix", f"{moving}.deformMatrix"
    cmds.connectAttr(source, target)
    cmds.select(driver)

    # 既定形状のキャッシュと、非表示で描画更新を経ない場合も照合する
    stock = _local_box(fixed)
    for parent in (arm, hand):
        assert _limits(ctrl_shp.base_bounds(parent)) == pytest.approx(stock)
    cmds.setAttr(f"{moving}.visibility", False)

    # 同じ実体で Line から Fill へ切り替え、静的な調整後の再取得も調べる
    unit = cmds.currentUnit(query=True, linear=True)
    try:
        cmds.currentUnit(linear="m")
        for style, offset in ((0, 3.25), (1, -7.5)):
            for body in (fixed, moving):
                cmds.setAttr(f"{body}.drawStyle", style)
                cmds.setAttr(f"{body}.offset1P", om.MDistance.internalToUI(2))
                cmds.setAttr(
                    f"{body}.geoOffsetX", om.MDistance.internalToUI(offset)
                )
                if not definition.scale_only:
                    cmds.setAttr(
                        f"{body}.geoRotateY", om.MAngle.internalToUI(0.5)
                    )
                if cmds.objExists(f"{body}.arcAngle"):
                    cmds.setAttr(
                        f"{body}.arcAngle", om.MAngle.internalToUI(1.25)
                    )
                if cmds.objExists(f"{body}.part"):
                    cmds.setAttr(f"{body}.part", True)
                cmds.setAttr(f"{body}.wide", True)

            expected = _local_box(fixed)
            cmds.flushUndo()
            for parent in (arm, hand):
                result = _limits(ctrl_shp.base_bounds(parent))
                assert result == pytest.approx(expected), (name, style)
            deformed = _local_box(moving)
            assert deformed != pytest.approx(expected)
            assert _limits(ctrl_shp.base_bounds(hand)) == pytest.approx(
                expected
            )
            assert _local_box(moving) == pytest.approx(deformed)
            assert cmds.isConnected(source, target)
            assert cmds.ls(selection=True) == [driver]
            assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    finally:
        cmds.currentUnit(linear=unit)


def test_fit_focus_for_all_shapes_in_one_edit(bd_util_nodes):
    """全形状の両版が混在しても各親の静的境界を一度の Undo で戻せる。"""
    driver = cmds.createNode("transform")
    cmds.setAttr(f"{driver}.scale", -2, 3, 4)
    expected = {}
    for name in ctrl_shp.shape_names():
        definition = ctrl_shp.shape_definition(name)
        for deformable in (False, True):
            parent = cmds.createNode("transform", name=f"{name}Ctrl#")
            box = cmds.createNode(
                ctrl_shp.FOCUS_DEFINITION.node_type_for(deformable=deformable),
                parent=parent,
            )
            body = cmds.createNode(
                definition.node_type_for(deformable=deformable), parent=parent
            )
            cmds.setAttr(f"{body}.geoOffsetX", 3)
            if deformable:
                if definition.scale_only:
                    cmds.connectAttr(f"{driver}.scale", f"{body}.deformScale")
                else:
                    cmds.connectAttr(
                        f"{driver}.matrix", f"{body}.deformMatrix"
                    )
            expected[parent] = (
                box,
                _local_box(box),
                _limits(ctrl_shp.base_bounds(parent)),
            )

    # 本体だけの変形を除き、各枠のローカル境界と直接照合する
    cmds.flushUndo()
    result = ctrl_shp.fit_focus(*expected)
    assert not result.skipped
    assert {item.controller_name for item in result.changed} == set(expected)
    for box, _, bounds in expected.values():
        assert _local_box(box) == pytest.approx(bounds)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    for box, initial, _ in expected.values():
        assert _local_box(box) == pytest.approx(initial)
    cmds.redo()
    for box, _, bounds in expected.values():
        assert _local_box(box) == pytest.approx(bounds)
