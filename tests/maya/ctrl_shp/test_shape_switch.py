# coding: utf-8
"""公開 API からの通常版・変形版の作成、切り替えと役割別の設定引き継ぎ。"""

import pytest
from maya import cmds

import bd_util as bdu
from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _type(name, deformable):
    """指定した形状の通常版または変形版の Maya 型名を返す。"""
    return f"bdCtrlShp_{'Deformable' if deformable else ''}{name}"


def _pair(parent, deformable):
    """軸や範囲の同名属性に別々の値を設定し、ほかの子も混在させる。"""
    cmds.createNode("joint", name=parent)
    box = cmds.createNode(
        _type("FocusBoundingBox", deformable),
        name=f"{parent}Frame",
        parent=parent,
    )
    cmds.createNode("transform", name=f"{parent}Child", parent=parent)
    main = cmds.createNode(
        _type("Cube", deformable), name=f"{parent}Custom", parent=parent
    )
    cmds.createNode("locator", name=f"{parent}Locator", parent=parent)
    cmds.setAttr(f"{box}.axis1", 4)
    cmds.setAttr(f"{box}.offset1P", -0.75)
    cmds.setAttr(f"{box}.showShape", True)
    cmds.setAttr(f"{main}.axis1", 1)
    cmds.setAttr(f"{main}.offset1P", 2.5)
    cmds.setAttr(f"{main}.geoScaleX", 4.0)
    cmds.setAttr(f"{main}.drawStyle", 1)
    cmds.setAttr(f"{main}.overrideEnabled", True)
    cmds.setAttr(f"{main}.overrideRGBColors", True)
    cmds.setAttr(f"{main}.overrideColorG", 0.25)
    return main, box


@pytest.mark.parametrize("explicit", (False, True))
def test_shape_only_keeps_each_variant_and_creates_regular(
    bd_util_nodes, explicit
):
    """形状だけの指定では両版の実体を維持し、本体のない親だけ通常版にする。"""
    regular, _ = _pair("arm", False)
    deform, _ = _pair("hand", True)
    empty = cmds.createNode("transform", name="elbow")
    cmds.addAttr(deform, longName="keepMe", attributeType="bool")
    ids = cmds.ls(regular, deform, uuid=True)
    targets = ("hand", "arm", empty, "|arm")
    options = {"deformable": None} if explicit else {}
    cmds.flushUndo()

    preview = ctrl_shp.preview_shape(*targets, shape_type="Cube", **options)
    assert preview.would_change and not preview.skipped
    assert [item.action for item in preview.changes] == [
        "unchanged",
        "unchanged",
        "create",
    ]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.set_shape(*targets, shape_type="Cube", **options)
    assert cmds.nodeType("elbowBDMainShape") == "bdCtrlShp_Cube"
    assert cmds.objExists(f"{deform}.keepMe")
    assert cmds.ls(regular, deform, uuid=True) == ids
    ctrl_shp.set_shape(*targets, shape_type="Cube", **options)
    cmds.undo()
    assert not cmds.objExists("elbowBDMainShape")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert cmds.nodeType("elbowBDMainShape") == "bdCtrlShp_Cube"
    assert cmds.ls(regular, deform, uuid=True) == ids


@pytest.mark.parametrize("target", (False, True))
def test_mix_replacement_creation_and_reuse(bd_util_nodes, target):
    """一括指定で作成・置換・同型維持を組み合わせ、二重指定や再実行を省く。"""
    main, box = _pair("arm", not target)
    same, _ = _pair("hand", target)
    elbow = cmds.createNode("transform", name="elbow")
    bd_nodes = bdu.Nodes()
    arm = bd_nodes.existing("arm")
    targets = (arm, elbow, "hand", arm.m_obj)
    retained = cmds.ls(box, same, "armLocator", "armChild", uuid=True)
    original = cmds.ls(main, uuid=True)
    children = cmds.listRelatives("arm", children=True)
    cmds.select(elbow, "hand", "arm")
    cmds.flushUndo()
    preview = ctrl_shp.preview_shape(
        *targets, shape_type="Cube", deformable=target
    )
    assert preview.can_apply and preview.would_change
    assert [item.action for item in preview.changes] == [
        "replace",
        "create",
        "unchanged",
    ]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.set_shape(*targets, shape_type="Cube", deformable=target)
    assert cmds.nodeType(main) == _type("Cube", target)
    assert cmds.nodeType("elbowBDMainShape") == _type("Cube", target)
    assert cmds.listRelatives("arm", children=True) == children
    assert cmds.ls(box, same, "armLocator", "armChild", uuid=True) == retained
    assert cmds.ls(selection=True) == [elbow, "hand", "arm"]
    assert cmds.getAttr(f"{main}.geoScaleX") == 4.0
    assert cmds.getAttr(f"{main}.drawStyle") == 1
    assert cmds.getAttr(f"{main}.overrideEnabled")
    assert cmds.getAttr(f"{main}.overrideRGBColors")
    assert cmds.getAttr(f"{main}.overrideColorG") == pytest.approx(0.25)
    updated = cmds.ls(main, "elbowBDMainShape", uuid=True)
    assert updated[0] != original[0]

    # 変更済みの再指定では追加の Undo が不要
    ctrl_shp.set_shape(*targets, shape_type="Cube", deformable=target)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls(main, uuid=True) == original
    assert not cmds.objExists("elbowBDMainShape")
    assert cmds.listRelatives("arm", children=True) == children
    cmds.redo()
    assert cmds.ls(main, "elbowBDMainShape", uuid=True) == updated
    assert cmds.listRelatives("arm", children=True) == children
    assert cmds.ls(selection=True) == [elbow, "hand", "arm"]


@pytest.mark.parametrize("role", ("main", "focus"))
@pytest.mark.parametrize("target", (False, True))
def test_switch_one_role_preserves_the_other(bd_util_nodes, role, target):
    """指定した役割だけを置換し、反対の役割の追加属性や同名の設定を維持する。"""
    main, box = _pair("arm", not target)
    changed, kept = (main, box) if role == "main" else (box, main)
    cmds.addAttr(kept, longName="protected", attributeType="bool")
    fixed, _ = _pair("hand", target)
    empty = cmds.createNode("transform")
    targets = ("arm", empty, "hand", "|arm")
    kept_ids = cmds.ls(kept, fixed, "handFrame", uuid=True)
    old_id = cmds.ls(changed, uuid=True)
    children = cmds.listRelatives("arm", children=True)
    cmds.flushUndo()
    preview = ctrl_shp.preview_deformable(
        *targets, role=role, deformable=target
    )
    assert not preview.skipped and preview.would_change
    assert [item.action for item in preview.changes] == [
        "replace",
        "unchanged",
        "unchanged",
    ]
    ctrl_shp.set_deformable(*targets, role=role, deformable=target)
    assert not cmds.listRelatives(empty, children=True)
    assert cmds.ls(kept, fixed, "handFrame", uuid=True) == kept_ids
    assert cmds.objExists(f"{kept}.protected")
    assert cmds.nodeType(changed) == _type(
        "Cube" if role == "main" else "FocusBoundingBox", target
    )
    assert cmds.getAttr(f"{main}.axis1") == 1
    assert cmds.getAttr(f"{main}.offset1P") == pytest.approx(2.5)
    assert cmds.getAttr(f"{box}.axis1") == 4
    assert cmds.getAttr(f"{box}.offset1P") == pytest.approx(-0.75)
    assert cmds.getAttr(f"{box}.showShape")
    assert cmds.listRelatives("arm", children=True) == children
    new_id = cmds.ls(changed, uuid=True)
    assert new_id != old_id
    ctrl_shp.set_deformable(*targets, role=role, deformable=target)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls(changed, uuid=True) == old_id
    assert cmds.listRelatives("arm", children=True) == children
    cmds.redo()
    assert cmds.ls(changed, uuid=True) == new_id
    assert cmds.listRelatives("arm", children=True) == children


@pytest.mark.parametrize("role", ("main", "focus"))
def test_protect_only_affected_controller(bd_util_nodes, role):
    """中央の親だけ除外し、前後の変更を1回で取り消せる。"""
    parents = ("arm", "elbow", "hand")
    index = 0 if role == "main" else 1
    names = [_pair(parent, False)[index] for parent in parents]
    cmds.addAttr(names[1], longName="keepMe", attributeType="bool")
    before = cmds.ls(*names, uuid=True)
    cmds.flushUndo()
    preview = ctrl_shp.preview_deformable(*parents, role=role, deformable=True)
    assert not preview.errors and preview.would_change
    (skipped,) = preview.skipped
    assert skipped.controller_name == "elbow" and "keepMe" in skipped.reason
    ctrl_shp.set_deformable(*parents, role=role, deformable=True)
    after = cmds.ls(*names, uuid=True)
    assert [a != b for a, b in zip(before, after)] == [True, False, True]
    assert cmds.objExists(f"{names[1]}.keepMe")
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls(*names, uuid=True) == before
    cmds.redo()
    assert cmds.ls(*names, uuid=True) == after


def test_switch_from_another_namespace(bd_util_nodes):
    """相対名モードで別リグの同じ短名を巻き込まず、独自名と並びを保持する。"""
    cmds.namespace(add="Rig")
    cmds.namespace(add="Sub", parent=":Rig")
    cmds.namespace(add="Other")
    main, _ = _pair("Rig:Sub:arm", False)
    other, _ = _pair("Other:arm", False)
    ids = cmds.ls(main, other, uuid=True)
    children = cmds.listRelatives("Rig:Sub:arm", children=True)
    cmds.namespace(set=":Other")
    try:
        cmds.namespace(relativeNames=True)
        ctrl_shp.set_shape(":Rig:Sub:arm", shape_type="Cube", deformable=True)
        assert cmds.namespace(query=True, relativeNames=True)
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(set=":")
    assert cmds.nodeType(main) == "bdCtrlShp_DeformableCube"
    assert cmds.ls(other, uuid=True) == ids[1:]
    assert cmds.listRelatives("Rig:Sub:arm", children=True) == children
