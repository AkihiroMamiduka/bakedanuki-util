# coding: utf-8
"""親 joint の表示設定と本体の同名属性を独立して編集できることを確認する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp

pytestmark = [pytest.mark.maya, pytest.mark.usefixtures("new_scene")]


def test_joint_group_and_non_joint():
    """本体の有無に依存せず、親 joint の列挙型だけを取得する。"""
    group = ctrl_shp.joint_attribute_group()
    assert (group.name, group.category) == ("Joint", "color")
    (attr,) = group.attributes
    assert (attr.name, attr.attr_type, attr.default_value) == (
        "drawStyle",
        "enum",
        0,
    )
    assert attr.enum_items == (
        (0, "Bone"),
        (1, "Multi-child as Box"),
        (2, "None"),
        (3, "Joint"),
    )
    cmds.createNode("transform", name="root")
    cmds.createNode("joint", name="bone", parent="root")
    assert ctrl_shp.get_controller_values("bone", "root", role="joint") == {
        "|root|bone": {"drawStyle": 0},
        "|root": {},
    }
    joint, transform = ctrl_shp.attribute_editability(
        "bone", "root", role="joint", names="drawStyle"
    )
    assert joint.editable and joint.applies
    assert not transform.editable and not transform.applies
    with pytest.raises(ValueError, match="radius"):
        ctrl_shp.set_values("bone", role="joint", values={"radius": 2})
    with pytest.raises(ValueError, match="drawStyle"):
        ctrl_shp.set_values("bone", role="joint", values={"drawStyle": 4})
    with pytest.raises(ValueError, match="Draw"):
        ctrl_shp.reset_values("bone", role="joint", groups="Draw")
    with pytest.raises(ValueError, match="Joint"):
        ctrl_shp.reset_values("bone", groups="Joint")


def test_joint_values_reset_and_undo(bd_util_nodes):
    """混在選択時も親 joint だけを一括変更し、本体の同名属性を保つ。"""
    names = ("arm", "hand", "ctrl")
    for name in names:
        cmds.createNode("transform" if name == "ctrl" else "joint", name=name)
    ctrl_shp.set_shape(*names, shape_type="Cube")
    ctrl_shp.set_values(*names, values={"drawStyle": 1})
    before = ctrl_shp.capture_settings(*names)
    cmds.flushUndo()

    result = ctrl_shp.set_values(*names, role="joint", values={"drawStyle": 3})
    assert len(result.changed) == 2
    assert len(result.skipped) == 1 and not result.skipped[0].applies
    assert ctrl_shp.capture_settings(*names) == before
    assert [cmds.getAttr(f"{n}.drawStyle") for n in names[:2]] == [3, 3]
    ctrl_shp.reset_values(*names, role="joint", groups="Joint")
    assert [cmds.getAttr(f"{n}.drawStyle") for n in names[:2]] == [0, 0]
    cmds.undo()
    assert [cmds.getAttr(f"{n}.drawStyle") for n in names[:2]] == [3, 3]
    cmds.undo()
    assert [cmds.getAttr(f"{n}.drawStyle") for n in names[:2]] == [0, 0]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert [cmds.getAttr(f"{n}.drawStyle") for n in names[:2]] == [3, 3]
    assert ctrl_shp.capture_settings(*names) == before


def test_joint_uneditable():
    """ロックや接続、複数パスのある親を除き、履歴を増やさない。"""
    names = ("fixed", "locked", "connected", "instancedBone")
    for name in names:
        cmds.createNode("joint", name=name)
    cmds.setAttr("fixed.drawStyle", lock=True)
    cmds.lockNode("locked", lock=True)
    cmds.connectAttr("fixed.drawStyle", "connected.drawStyle")
    cmds.createNode("transform", name="other")
    cmds.parent("|instancedBone", "other", add=True)
    cmds.flushUndo()
    targets = (*names[:3], "|instancedBone")
    items = ctrl_shp.attribute_editability(
        *targets, names="drawStyle", role="joint"
    )
    assert all(item.applies and not item.editable for item in items)
    assert len({item.reason for item in items}) == 4
    result = ctrl_shp.set_values(
        *targets, role="joint", values={"drawStyle": 2}
    )
    assert result.skipped == items
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.lockNode("locked", lock=False)


def test_referenced_joint(tmp_path):
    """参照先の joint は読み取りだけに留め、ローカルの親だけを変更する。"""
    path = str(tmp_path / "bone.ma")
    cmds.createNode("joint", name="arm")
    cmds.file(path, force=True, type="mayaAscii", exportSelected=True)
    cmds.file(path, reference=True, namespace="ref")
    result = ctrl_shp.set_values(
        "arm", "ref:arm", role="joint", values={"drawStyle": 2}
    )
    assert len(result.changed) == len(result.skipped) == 1
    assert result.skipped[0].applies
    assert cmds.getAttr("arm.drawStyle") == 2
    assert cmds.getAttr("ref:arm.drawStyle") == 0


def test_joint_drag_validate():
    """仮反映中に親が外部で変更された場合、確定前に検出して外部の値を保つ。"""
    cmds.createNode("joint", name="arm")
    drag = ctrl_shp.ValueDragEdit("arm", names="drawStyle", role="joint")
    drag.preview_steps(1)
    drag.validate()
    assert cmds.getAttr("arm.drawStyle") == 1
    cmds.setAttr("arm.drawStyle", 3)
    with pytest.raises(RuntimeError, match="arm.drawStyle"):
        drag.validate()
    drag.cancel()
    assert cmds.getAttr("arm.drawStyle") == 3
    with pytest.raises(RuntimeError, match="終了"):
        drag.validate()


def test_joint_drag():
    """階層内の親 joint の列挙を開始値から移動し、取消と一括確定を確認する。"""
    cmds.createNode("joint", name="arm")
    cmds.createNode("joint", name="hand", parent="arm")
    cmds.setAttr("hand.drawStyle", 1)
    cmds.flushUndo()
    for commit in (False, True):
        drag = ctrl_shp.ValueDragEdit(
            "arm", "hand", names="drawStyle", role="joint"
        )
        drag.preview_steps(1)
        drag.preview_steps(2)
        assert cmds.getAttr("arm.drawStyle") == 2
        assert cmds.getAttr("hand.drawStyle") == 3
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)
        if commit:
            assert len(drag.commit().changed) == 2
            cmds.undo()
        else:
            drag.cancel()
        assert cmds.getAttr("arm.drawStyle") == 0
        assert cmds.getAttr("hand.drawStyle") == 1
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_joint_replaced_during_drag():
    """仮反映後に同じパスで別の親が作成されても書き込まない。"""
    cmds.createNode("joint", name="arm")
    drag = ctrl_shp.ValueDragEdit("arm", names="drawStyle", role="joint")
    drag.preview_steps(2)
    cmds.rename("arm", "oldArm")
    cmds.createNode("joint", name="arm")
    with pytest.raises(RuntimeError, match="対象が変わりました"):
        drag.commit()
    assert cmds.getAttr("oldArm.drawStyle") == 0
    assert cmds.getAttr("arm.drawStyle") == 0
