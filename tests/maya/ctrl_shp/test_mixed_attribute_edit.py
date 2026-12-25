# coding: utf-8
"""Cube と Circle に共通する末端と形状固有の末端を一括で編集する。"""

from dataclasses import replace

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import attributes, facade

pytestmark = pytest.mark.maya


@pytest.fixture
def mixed(bd_util_nodes):
    """通常版 Cube と変形版 Circle を用意し、互いの固有値を区別する。"""
    for parent, shape_type in (("arm", "Cube"), ("hand", "Circle")):
        cmds.createNode("joint", name=parent)
        ctrl_shp.set_shape(
            parent, shape_type=shape_type, deformable=shape_type == "Circle"
        )
    return ctrl_shp.main_shape("arm"), ctrl_shp.main_shape("hand")


def test_controller_values_match_requested_leaves(mixed):
    """親のフルパス単位で、指定順に取得し、ロックした値も読める。"""
    cube, circle = mixed
    cmds.createNode("transform", name="empty")
    cmds.setAttr(circle.name + ".offset2", 2.0)
    cmds.setAttr(circle.name + ".offset2", lock=True)
    cmds.flushUndo()
    values = ctrl_shp.get_controller_values(
        "hand",
        "arm",
        "hand",
        "empty",
        names=iter(("offset2", "scale1P2", "size", "offset2")),
    )
    assert tuple(values) == ("|hand", "|arm", "|empty")
    assert values["|hand"] == {"offset2": 2.0, "size": 1.0}
    assert values["|arm"] == {"scale1P2": 1.0, "size": 1.0}
    assert not values["|empty"]
    with pytest.raises(ValueError, match="offset2"):
        ctrl_shp.get_values(cube, "offset2")
    with pytest.raises(ValueError, match="unknown"):
        ctrl_shp.get_controller_values("arm", names="unknown")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_only_declared_leaves_can_be_edited(mixed):
    """同名の追加属性を保護し、複合親のロックは独立した末端に波及させない。"""
    cube, circle = mixed
    cmds.addAttr(cube.name, longName="offset2", attributeType="doubleLinear")
    cmds.setAttr(cube.name + ".scale1P", lock=True)
    cmds.flushUndo()
    values = {"offset2": 3.0, "scale1P3": 0.5, "offset2P": 4.0}
    targets = ctrl_shp.attribute_editability("arm", "hand", names=values)
    assert [(i.controller_name, i.name) for i in targets if i.editable] == [
        ("arm", "offset2P"),
        ("hand", "offset2"),
        ("hand", "scale1P3"),
    ]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    result = ctrl_shp.set_values("arm", "hand", values=values)
    assert result.changed == tuple(i for i in targets if i.editable)
    assert result.skipped == tuple(i for i in targets if not i.editable)
    assert [i.name for i in result.skipped if i.applies] == ["scale1P3"]
    assert [i.name for i in result.skipped if not i.applies] == [
        "offset2",
        "offset2P",
    ]
    assert cmds.getAttr(cube.name + ".offset2") == 0
    assert cube.scale1P3.get() == 1 and circle.scale1P3.get() == 0.5
    assert cube.offset2P.get() == 4 and circle.offset2.get() == 3
    cmds.undo()
    assert cube.offset2P.get() == 0.5 and circle.offset2.get() == 0
    assert circle.scale1P3.get() == 1
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_group_reset_expands_for_each_shape(mixed):
    """Offset を各本体の順で展開し、重複を除いて形状ごとの初期値に戻す。"""
    cube, circle = mixed
    parents = ("hand", "arm")
    values = {"offset2": -3, "offset2P": 2, "offset2N": 4, "size": 2}
    ctrl_shp.set_values(*parents, values=values)
    cmds.flushUndo()
    result = ctrl_shp.reset_values(
        *parents, names="offset1P", groups=("Offset", "Offset")
    )
    assert [(i.controller_name, i.name) for i in result.changed] == [
        ("hand", "offset2"),
        ("arm", "offset2P"),
        ("arm", "offset2N"),
    ]
    assert not result.skipped and len(result.unchanged) == 8
    assert circle.offset2.get() == 0
    assert cube.offset2P.get() == cube.offset2N.get() == 0.5
    assert cube.size.get() == circle.size.get() == 2
    cmds.undo()
    assert circle.offset2.get() == -3
    assert cube.offset2P.get() == 2 and cube.offset2N.get() == 4
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_reset_uses_the_default_of_each_definition(mixed, monkeypatch):
    """実際には既定値の等しい共通属性に、形状ごとに違う既定値を与えて検証する。"""
    cube, circle = mixed
    attr = ctrl_shp.attribute_definition("Circle", "size")
    monkeypatch.setitem(
        attributes._layout("Circle", False).by_name,
        "size",
        replace(attr, default_value=2.5),
    )
    ctrl_shp.set_values("arm", "hand", values={"size": 4})
    ctrl_shp.reset_values("arm", "hand", groups="Transform")
    assert cube.size.get() == 1 and circle.size.get() == 2.5
    cmds.undo()
    assert cube.size.get() == circle.size.get() == 4


def test_changed_type_before_command_aborts_the_whole_edit(mixed, monkeypatch):
    """事前確認後に同じ値の別形状に変わっても、変更前の親を含めて書き込まない。"""
    cube, circle = mixed

    def replace_shape():
        """属性編集の準備中に変形版の Circle を通常版 Cube に差し替える。"""
        cmds.delete(circle.name)
        cmds.createNode("bdCtrlShp_Cube", name="newBody", parent="hand")

    monkeypatch.setattr(
        facade, "ensure_util_commands_plugin_loaded", replace_shape
    )
    with pytest.raises(RuntimeError):
        ctrl_shp.set_values("arm", "hand", values={"size": 3})
    assert cube.size.get() == cmds.getAttr("newBody.size") == 1.0


def test_arithmetic_and_linked_color_on_mixed_shapes(mixed):
    """固有値は持つ親だけで演算し、色とモードの変更も同時に取り消せる。"""
    cube, circle = mixed
    parents = ("arm", "hand")
    linked = {"overrideEnabled": True, "overrideRGBColors": True}
    cmds.setAttr(cube.name + ".overrideRGBColors", lock=True)
    cmds.flushUndo()
    result = ctrl_shp.add_values(
        *parents, values={"overrideColorR": 0.25}, linked_values=linked
    )
    assert [i.controller_name for i in result.skipped] == ["arm"]
    assert not cube.overrideEnabled.get()
    assert cmds.getAttr(circle.name + ".overrideColorR") == 0.25
    assert all(ctrl_shp.get_values(circle, *linked).values())
    cmds.undo()
    assert cmds.getAttr(circle.name + ".overrideColorR") == 0
    assert not any(ctrl_shp.get_values(circle, *linked).values())
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    ctrl_shp.add_values(*parents, values={"offset2": 4, "offset2P": 1})
    ctrl_shp.multiply_values(*parents, values={"offset2": -2, "offset2P": 2})
    ctrl_shp.divide_values(*parents, values={"offset2": 4, "offset2P": 2})
    assert cube.offset2P.get() == 1.5 and circle.offset2.get() == -2
    assert ctrl_shp.can_negate_values(*parents, names="offset2")
    result = ctrl_shp.negate_values(*parents, names="offset2")
    assert [i.controller_name for i in result.changed] == ["hand"]
    assert [i.controller_name for i in result.skipped] == ["arm"]
    assert circle.offset2.get() == 2


def test_invalid_requests_leave_other_shapes_intact(mixed):
    """未定義名と後続の親だけでの範囲超過を、最初の書き込み前に拒否する。"""
    cube, circle = mixed
    parents = ("arm", "hand")
    cmds.setAttr(circle.name + ".overrideColor", 31)
    cmds.flushUndo()
    with pytest.raises(ValueError, match="unknown"):
        ctrl_shp.set_values(*parents, values={"offset2": 1, "unknown": 3})
    with pytest.raises(ValueError, match="overrideColor"):
        ctrl_shp.add_values(
            *parents, values={"offset2P": 1, "overrideColor": 1}
        )
    assert cube.overrideColor.get() == 0 and circle.overrideColor.get() == 31
    assert cube.offset2P.get() == 0.5 and circle.offset2.get() == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_drag_and_scale_keep_per_shape_targets(mixed):
    """同じ属性列で固有値の仮反映を取り消し、倍率の確定分だけを履歴に残す。"""
    cube, circle = mixed
    parents = ("arm", "hand")
    steps = {"offset2P": 0.5, "offset2": 1.0, "geoOffsetX": 0.25}
    ctrl_shp.set_values(*parents, values={"offset2": 3, "geoOffsetX": 1})
    cmds.flushUndo()
    drag = ctrl_shp.ValueDragEdit(*parents, names=steps)
    drag.preview_steps(2, increments=steps)
    assert cube.offset2P.get() == 1.5 and circle.offset2.get() == 5
    assert cube.geoOffsetX.get() == circle.geoOffsetX.get() == 1.5
    drag.cancel()
    assert cube.offset2P.get() == 0.5 and circle.offset2.get() == 3
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    scale = ctrl_shp.ValueScaleEdit(*parents, names=steps)
    assert scale.skipped == drag.skipped and len(scale.skipped) == 2
    scale.preview(3)
    scale.preview(2)
    result = scale.commit()
    assert len(result.changed) == 4 and result.skipped == scale.skipped
    assert cube.geoOffsetX.get() == circle.geoOffsetX.get() == 2
    assert cube.offset2P.get() == 1 and circle.offset2.get() == 6
    cmds.undo()
    assert cube.offset2P.get() == 0.5 and circle.offset2.get() == 3
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert cube.offset2P.get() == 1 and circle.offset2.get() == 6
