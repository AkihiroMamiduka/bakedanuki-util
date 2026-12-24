# coding: utf-8
"""フォーカスだけの作成・復元・削除と、既存シェイプの明示的な移動を検証する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _body(parent, *, deformable=False):
    """本体の前後に管理外のシェイプや transform を置く。"""
    cmds.createNode("joint", name=parent)
    cmds.createNode("transform", name=parent + "Child", parent=parent)
    cmds.createNode("locator", name=parent + "Guide", parent=parent)
    cmds.createNode("transform", name=parent + "Pivot", parent=parent)
    return cmds.createNode(
        "bdCtrlShp_DeformableCube" if deformable else "bdCtrlShp_Cube",
        name=parent + "Body",
        parent=parent,
    )


def _children(parent):
    """シェイプ以外も含めた子の順序を返す。"""
    return cmds.listRelatives(parent, children=True)


def test_focus_no_body_never_loads_plugins(new_scene, monkeypatch):
    """対象が空か本体がない場合は、選択・シーン・変更履歴に触れない。"""

    def reject_load(*args, **kwargs):
        """変更不要の操作でプラグインを要求した場合に失敗させる。"""
        pytest.fail("不要なプラグインのロード")

    parent = cmds.createNode("transform", name="empty")
    guide = cmds.createNode("locator", parent=parent)
    cmds.select(parent)
    cmds.flushUndo()
    monkeypatch.setattr(cmds, "loadPlugin", reject_load)
    assert ctrl_shp.preview_focus(enabled=True).changes == ()
    assert not ctrl_shp.preview_focus(parent, enabled=True).would_change
    assert ctrl_shp.shape_state(parent).focus_is_first is None
    ctrl_shp.set_focus(enabled=True)
    ctrl_shp.set_focus(parent, enabled=True)
    ctrl_shp.set_focus(parent, enabled=False)
    ctrl_shp.move_focus_first(parent)
    assert _children(parent) == [guide]
    assert cmds.ls(selection=True) == [parent]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_create_first_shape_on_mixed_parents(bd_util_nodes):
    """各親の最初の shape の位置に通常版を作り、重複指定や再実行を省く。"""
    mains = [_body("arm"), _body("hand", deformable=True)]
    empty = cmds.createNode("transform", name="empty")
    cmds.setAttr(mains[0] + ".offset1P", 5)
    before = {name: _children(name) for name in ("arm", "hand")}
    ids = cmds.ls(*mains, uuid=True)
    targets = ("hand", empty, "arm", "|hand")
    cmds.select(empty, "arm", "hand")
    cmds.flushUndo()

    query = ctrl_shp.ShapeQuery(*targets)
    assert [s.first_shape_index for s in query.summaries] == [1, None, 1]
    plan = query.preview_focus(enabled=True)
    assert plan == ctrl_shp.preview_focus(*targets, enabled=True)
    assert [item.action for item in plan.changes] == [
        "create",
        "unchanged",
        "create",
    ]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.set_focus(*targets, enabled=True)
    for parent, children in before.items():
        name = parent + "BDFocusBBShape"
        assert _children(parent) == [children[0], name, *children[1:]]
        assert ctrl_shp.shape_state(parent).focus_is_first is True
        assert cmds.nodeType(name) == "bdCtrlShp_FocusBoundingBox"
        assert cmds.getAttr(name + ".visibility")
        assert not cmds.getAttr(name + ".showShape")
        assert cmds.getAttr(name + ".axis1") == 0
        assert cmds.getAttr(name + ".axis2") == 2
        values = dict(ctrl_shp.capture_settings(parent)[0].focus.values)
        for axis in (1, 2, 3):
            for side in ("P", "N"):
                assert values[f"offset{axis}{side}"] == 0.5
    assert not _children(empty)
    assert cmds.ls(*mains, uuid=True) == ids
    assert cmds.getAttr(mains[0] + ".offset1P") == 5
    assert cmds.ls(selection=True) == [empty, "arm", "hand"]

    # 再指定と既に先頭の項目の移動は履歴を追加しない
    ctrl_shp.set_focus(*targets, enabled=True)
    ctrl_shp.move_focus_first(*targets)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    for parent, children in before.items():
        assert _children(parent) == children
    cmds.redo()
    assert all(ctrl_shp.shape_state(p).focus_is_first for p in before)
    assert cmds.ls(selection=True) == [empty, "arm", "hand"]


def test_restore_each_focus_from_settings(bd_util_nodes):
    """独自名・距離・変形版の接続を親のフルパスに対応させてまとめて戻す。"""
    cmds.namespace(add="Rig")
    cmds.namespace(add="Other")
    cmds.createNode("transform", name="driver")
    flex, regular = "Rig:arm", "Other:arm"
    _body(flex)
    _body(regular, deformable=True)
    box = cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", name="Rig:frame", parent=flex
    )
    cmds.setAttr(box + ".deformType", 1)
    cmds.setAttr(box + ".axis1", 4)
    cmds.setAttr(box + ".offset1P", -0.75)
    cmds.setAttr(box + ".showShape", True)
    cmds.connectAttr("driver.sy", box + ".deformScaleX")
    cmds.connectAttr("driver.worldMatrix[0]", box + ".deformMatrix")
    saved = ctrl_shp.capture_settings(flex)[0].focus
    settings = {
        "|Rig:arm": saved,
        "|Other:arm": ctrl_shp.FocusSettings("frame", (("offset1P", 3.5),)),
    }
    ctrl_shp.set_focus(flex, enabled=False)
    cmds.flushUndo()

    # 名前空間や指定順に依存せず、非アクティブなタイプの入力も復元する
    ctrl_shp.set_focus(regular, flex, enabled=True, settings=settings)
    assert ctrl_shp.capture_settings(flex)[0].focus == saved
    assert cmds.isConnected("driver.sy", box + ".deformScaleX")
    assert cmds.isConnected("driver.worldMatrix[0]", box + ".deformMatrix")
    assert cmds.nodeType("Other:frame") == "bdCtrlShp_FocusBoundingBox"
    restored = ctrl_shp.capture_settings(regular)[0].focus
    assert dict(restored.values)["offset1P"] == 3.5
    assert _children(flex)[1] == box
    assert _children(regular)[1] == "Other:frame"
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert not cmds.objExists(box) and not cmds.objExists("Other:frame")
    cmds.redo()
    assert ctrl_shp.capture_settings(flex)[0].focus == saved


def test_move_only_on_explicit_request(bd_util_nodes):
    """追加属性や配線のある既存シェイプは実体を変更せずに位置だけを直す。"""
    parents = ("arm", "hand")
    for parent in parents:
        body = _body(parent)
        box = cmds.createNode(
            "bdCtrlShp_DeformableFocusBoundingBox",
            name=parent + "Box",
            parent=parent,
        )
        cmds.addAttr(box, longName="keepMe", attributeType="bool")
        cmds.connectAttr(body + ".visibility", box + ".visibility")
    ids = cmds.ls("armBox", "handBox", uuid=True)
    before = [_children(p) for p in parents]
    cmds.flushUndo()

    # ON の再指定では順序を変更せず、最新の実体と設定を維持する
    ctrl_shp.set_focus(
        *parents,
        enabled=True,
        settings={"|arm": ctrl_shp.FocusSettings("different", ())},
    )
    query = ctrl_shp.ShapeQuery(*parents, "|arm")
    assert all(s.focus_is_first is False for s in query.states)
    plan = ctrl_shp.preview_move_focus_first(*parents)
    assert plan == query.preview_move_focus_first()
    assert [c.action for c in plan.changes] == ["reorder", "reorder"]
    assert plan.would_change and not plan.skipped
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.move_focus_first(*parents, "|arm")
    after = [[old[0], old[-1], *old[1:-1]] for old in before]
    assert [_children(p) for p in parents] == after
    assert cmds.ls("armBox", "handBox", uuid=True) == ids
    for parent in parents:
        assert cmds.objExists(parent + "Box.keepMe")
        assert cmds.isConnected(
            parent + "Body.visibility", parent + "Box.visibility"
        )
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert [_children(p) for p in parents] == before
    cmds.redo()
    assert [_children(p) for p in parents] == after


def test_focus_delete_protects_only_affected_parent(bd_util_nodes):
    """OFF のときだけ削除対象の追加属性を保護し、本体の追加属性は残す。"""
    body = _body("arm")
    _body("hand")
    ctrl_shp.set_focus("arm", "hand", enabled=True)
    cmds.addAttr(body, longName="keep", attributeType="bool")
    cmds.addAttr("handBDFocusBBShape", longName="keep", attributeType="bool")
    cmds.flushUndo()
    plan = ctrl_shp.ShapeQuery("arm", "hand").preview_focus(enabled=False)
    assert plan == ctrl_shp.preview_focus("arm", "hand", enabled=False)
    assert plan.would_change and plan.changes[0].action == "delete"
    assert [c.controller_name for c in plan.skipped] == ["hand"]
    ctrl_shp.set_focus("arm", "hand", enabled=False)
    assert cmds.objExists("handBDFocusBBShape.keep")
    assert cmds.objExists(body + ".keep")
    assert not cmds.objExists("armBDFocusBBShape")
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert ctrl_shp.shape_state("arm").focus_is_first is True


def test_focus_rejects_invalid_requests_before_editing(bd_util_nodes):
    """誤った設定、ロックや役割の重複で他の親にも変更を加えない。"""
    _body("arm")
    _body("hand")
    cmds.lockNode("hand", lock=True)
    cmds.flushUndo()
    with pytest.raises(TypeError):
        ctrl_shp.set_focus("arm", enabled=True, settings={"|arm": object()})
    with pytest.raises(ValueError):
        ctrl_shp.set_focus(
            "arm",
            enabled=False,
            settings={"|arm": ctrl_shp.FocusSettings("box", ())},
        )
    with pytest.raises(ValueError, match="hand"):
        ctrl_shp.set_focus("arm", "hand", enabled=True)
    assert ctrl_shp.focus_bounding_box("arm") is None
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    cmds.lockNode("hand", lock=False)
    for parent in ("arm", "hand"):
        cmds.createNode(
            "bdCtrlShp_FocusBoundingBox", name=parent + "Box", parent=parent
        )
    cmds.lockNode("handBox", lock=True)
    cmds.flushUndo()
    with pytest.raises(ValueError, match="hand"):
        ctrl_shp.move_focus_first("arm", "hand")
    assert ctrl_shp.shape_state("arm").focus_is_first is False
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.lockNode("handBox", lock=False)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent="hand")
    assert ctrl_shp.preview_move_focus_first("hand").errors
    assert ctrl_shp.preview_focus("hand", enabled=True).errors
    assert ctrl_shp.shape_summary("hand").focus_is_first is None
    with pytest.raises(ValueError):
        _ = ctrl_shp.shape_state("hand").focus_is_first


@pytest.mark.parametrize("create", [False, True])
def test_second_reorder_failure_rolls_back(bd_util_nodes, monkeypatch, create):
    """二つ目の位置変更に失敗した場合、最初の親も含め操作前に戻す。"""
    parents = ("arm", "hand")
    for parent in parents:
        _body(parent)
        if not create:
            cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=parent)
    before = [_children(p) for p in parents]
    reorder = cmds.reorder
    moved = []

    def fail_second(path, **kwargs):
        """一つ目は Maya で実行し、二つ目だけ位置が変わらない状況を作る。"""
        moved.append(path)
        if len(moved) == 1:
            return reorder(path, **kwargs)
        return False

    monkeypatch.setattr(cmds, "reorder", fail_second)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        if create:
            ctrl_shp.set_focus(*parents, enabled=True)
        else:
            ctrl_shp.move_focus_first(*parents)
    assert len(moved) == 2
    assert [_children(p) for p in parents] == before
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
