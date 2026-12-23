# coding: utf-8
"""コントローラー内の一つのシェイプだけを元の順序に戻す。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp._order import restore_child_order

pytestmark = pytest.mark.maya


def _object(path):
    """明示したパスからシーン内の実体を取得する。"""
    return om.MSelectionList().add(path).getDependNode(0)


@pytest.mark.parametrize("index", [0, 1, 2])
@pytest.mark.parametrize("sibling", ["transform", "locator"])
def test_reorder_shape_among_mixed_children(bd_util_nodes, index, sibling):
    """同名のシェイプがある別の親を維持し、指定した子だけを移動する。"""
    parents = ["Rig:Sub:arm", "Rig:Sub:wrist"]
    cmds.namespace(add="Rig")
    cmds.namespace(add="Sub", parent=":Rig")
    cmds.namespace(add="Other")
    for name in parents:
        cmds.createNode("joint", name=name)
        cmds.createNode("transform", name="Rig:Sub:child", parent=name)
        cmds.createNode(sibling, name="Rig:Sub:other", parent=name)
        cmds.createNode("bdCtrlShp_Cube", name="Rig:Sub:body", parent=name)
    arm, wrist = parents
    shape = _object(f"|{arm}|Rig:Sub:body")
    before = cmds.listRelatives(arm, children=True)
    after = before.copy()
    after.insert(index, after.pop())
    cmds.select(wrist, arm, replace=True)
    cmds.flushUndo()

    # 明示指定が相対名モードや同名の子と干渉しないことを確認する
    manager = bdu.ModifierManager()
    cmds.namespace(set=":Other")
    try:
        cmds.namespace(relativeNames=True)
        restore_child_order(manager, shape, index)
        assert cmds.namespace(query=True, relativeNames=True)
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(set=":")
    assert cmds.listRelatives(arm, children=True) == after
    assert cmds.listRelatives(wrist, children=True) == before
    assert cmds.ls(selection=True) == [wrist, arm]
    assert manager.can_undo == (index != 2)
    if manager.can_undo:
        manager.undo_it()
        assert cmds.listRelatives(arm, children=True) == before
        manager.redo_it()
        assert cmds.listRelatives(arm, children=True) == after
        manager.rollback()
        assert cmds.listRelatives(arm, children=True) == before
    assert cmds.listRelatives(wrist, children=True) == before
    assert cmds.ls(selection=True) == [wrist, arm]


@pytest.mark.parametrize("fail", (False, True))
def test_reorder_in_replacement_history(bd_util_nodes, monkeypatch, fail):
    """削除・再作成・並び替えをまとめて取り消し、移動失敗でも旧状態に戻す。"""
    parent = cmds.createNode("transform", name="arm")
    focus = cmds.createNode(
        "bdCtrlShp_FocusBoundingBox", name="custom", parent=parent
    )
    cmds.createNode("transform", name="other", parent=parent)
    cmds.createNode("bdCtrlShp_Cube", name="body", parent=parent)
    before = cmds.listRelatives(parent, children=True)
    old = _object(focus)
    cmds.select(parent)
    cmds.flushUndo()
    manager = bdu.ModifierManager()

    # 置換後に末尾に付くシェイプを、元と同じ先頭に復元する
    manager.dag_mod.deleteNode(old, False)
    manager.do_it_dag()
    replacement = manager.dag_mod.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", _object(parent)
    )
    manager.dag_mod.renameNode(replacement, "custom")
    manager.do_it_dag()
    assert cmds.listRelatives(parent, children=True)[-1] == "custom"

    if fail:
        # 移動先への変更が反映されなければ、呼び出し側で操作全体を巻き戻す
        def reject_reorder(*args, **kwargs):
            """並び替えが実行できなかった状態を再現する。"""
            return False

        monkeypatch.setattr(cmds, "reorder", reject_reorder)
        with pytest.raises(RuntimeError):
            restore_child_order(manager, replacement, 0)
    else:
        restore_child_order(manager, replacement, 0)
        assert cmds.listRelatives(parent, children=True) == before
        assert _object(focus) == replacement
        manager.undo_it()
        assert cmds.listRelatives(parent, children=True) == before
        assert _object(focus) == old
        manager.redo_it()
        assert cmds.listRelatives(parent, children=True) == before
        assert _object(focus) == replacement

    manager.rollback()
    assert cmds.listRelatives(parent, children=True) == before
    assert _object(focus) == old
    assert cmds.ls(selection=True) == [parent]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_reorder_rejects_invalid_input(bd_util_nodes):
    """範囲外、シェイプ以外、複数の親で共有された子には履歴を積まない。"""
    parent = cmds.createNode("transform")
    other = cmds.createNode("transform")
    cmds.createNode("locator", parent=parent)
    name = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    shape = _object(name)
    before = cmds.listRelatives(parent, children=True)
    manager = bdu.ModifierManager()
    for index in (-1, 2):
        with pytest.raises(ValueError, match="範囲外"):
            restore_child_order(manager, shape, index)
    with pytest.raises(ValueError, match="有効なシェイプ"):
        restore_child_order(manager, _object(parent), 0)
    cmds.parent(name, other, shape=True, add=True)
    with pytest.raises(ValueError, match="共有"):
        restore_child_order(manager, shape, 0)
    assert not manager.can_undo
    assert cmds.listRelatives(parent, children=True) == before
    assert cmds.listRelatives(other, children=True) == [name]
