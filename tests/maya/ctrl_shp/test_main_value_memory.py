# coding: utf-8
"""異なる本体間での末端属性と、部分的に共通する列挙項目の退避を確認する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _build, names

pytestmark = pytest.mark.maya


def _part(shape_type, index):
    """形状ごとに項目の異なる Part のみを指定する。"""
    return ctrl_shp.MainSettings(
        "body", (("partType", index),), shape_type=shape_type
    )


def test_automatic_enum_fallback_and_edit():
    """項目がない形状を続けて経由し、自動補完と明示変更を区別する。"""
    initial = ctrl_shp.MainValueMemory()
    values, cube = initial.transfer_values(
        _part(names.ARC_RADIAL, 2), shape_type=names.CUBE
    )
    assert "partType" not in values
    values, circle = cube.transfer_values(
        _part(names.CUBE, 0), shape_type=names.CIRCLE
    )
    assert "partType" not in values
    values, gear = circle.transfer_values(
        _part(names.CIRCLE, 0), shape_type=names.GEAR
    )
    assert "partType" not in values
    values, _ = gear.transfer_values(
        ctrl_shp.MainSettings("body", (), shape_type=names.GEAR),
        shape_type=names.ARC_RADIAL,
    )
    assert values["partType"] == 2

    # 同じ置換前の記録を使い直し、手動変更した共通項目を優先する
    values, _ = cube.transfer_values(
        _part(names.CUBE, 1), shape_type=names.ARC_RADIAL
    )
    assert values["partType"] == 1


def test_enum_prefers_previous_shared_choice_over_default():
    """円弧だけの項目を選んだときは、Cube で前に選んだ共通項目を表示する。"""
    values, arc = ctrl_shp.MainValueMemory().transfer_values(
        _part(names.CUBE, 1), shape_type=names.ARC_RADIAL
    )
    assert values["partType"] == 1
    values, cube = arc.transfer_values(
        _part(names.ARC_RADIAL, 2), shape_type=names.CUBE
    )
    assert values["partType"] == 1
    values, _ = cube.transfer_values(
        _part(names.CUBE, 1), shape_type=names.ARC_RADIAL
    )
    assert values["partType"] == 2


def test_only_replaced_shapes_update_memory(bd_util_nodes):
    """同型、保護対象、新規作成は除き、実際に置換した親の記録だけを更新する。"""
    for name in ("arm", "hand", "circle", "empty"):
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape("arm", "hand", shape_type=names.CUBE)
    ctrl_shp.set_shape("circle", shape_type=names.CIRCLE)
    cmds.addAttr("handBDMainShape", longName="extra", attributeType="bool")
    cmds.setAttr("armBDMainShape.scale1P2", 0.7)
    memory = {}
    ctrl_shp.set_shape(
        "arm",
        "hand",
        "circle",
        "empty",
        shape_type=names.CIRCLE,
        value_memory=memory,
    )
    assert set(memory) == {"|arm"}
    cmds.setAttr("armBDMainShape.offset2", 3.5)
    ctrl_shp.set_shape("arm", shape_type=names.CUBE, value_memory=memory)
    assert cmds.getAttr("armBDMainShape.scale1P2") == pytest.approx(0.7)
    ctrl_shp.set_shape("arm", shape_type=names.CIRCLE, value_memory=memory)
    assert cmds.getAttr("armBDMainShape.offset2") == pytest.approx(3.5)


def test_failed_reconnect_does_not_publish_memory(bd_util_nodes, monkeypatch):
    """置換の最後で失敗しても、退避情報を確定させず元の本体を残す。"""
    cmds.createNode("transform", name="arm")
    ctrl_shp.set_shape("arm", shape_type=names.CUBE)
    before = cmds.ls("armBDMainShape", uuid=True)

    def fail(*args):
        """値を適用した後の接続復元の失敗を再現する。"""
        raise RuntimeError("reconnect failed")

    memory = {}
    monkeypatch.setattr(_build, "reconnect_shapes", fail)
    with pytest.raises(RuntimeError):
        ctrl_shp.set_shape("arm", shape_type=names.CIRCLE, value_memory=memory)
    assert not memory
    assert cmds.ls("armBDMainShape", uuid=True) == before
