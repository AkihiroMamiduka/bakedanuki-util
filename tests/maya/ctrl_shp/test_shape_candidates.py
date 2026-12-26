# coding: utf-8
"""形状候補の一括判定を個別の事前確認と照合する。"""

from unittest.mock import patch

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _connections, operation

pytestmark = pytest.mark.maya


def _previews(*parents):
    """候補順と、親ごとの操作・除外・中止理由が個別確認と一致するか調べる。"""
    query = ctrl_shp.ShapeQuery(*parents)
    previews = query.preview_shapes()
    assert tuple(previews) == (None, *ctrl_shp.editable_shape_names())
    for name, preview in previews.items():
        assert preview == ctrl_shp.preview_shape(*parents, shape_type=name)

    # 全削除の可否と、本体または枠だけを置換・削除する可否を区別する
    for enabled in (False, True):
        assert query.preview_focus(enabled=enabled) == ctrl_shp.preview_focus(
            *parents, enabled=enabled
        )
        for role in ("main", "focus"):
            assert query.preview_deformable(
                role=role, deformable=enabled
            ) == ctrl_shp.preview_deformable(
                *parents, role=role, deformable=enabled
            )
    return previews


def test_candidates_for_empty_and_locked_parents(new_scene):
    """空の指定に選択を補わず、新しい照会では親のロックを読み直す。"""
    parent = cmds.createNode("transform", name="arm")
    names = ctrl_shp.editable_shape_names()
    assert len(names) == 32
    assert set(names) == set(ctrl_shp.shape_names())
    assert all(not p.changes for p in _previews().values())
    assert _previews(parent)["Circle"].would_change
    cmds.lockNode(parent, lock=True)
    previews = _previews(parent)
    assert not previews[None].would_change
    assert previews["Cube"].errors and previews["Circle"].errors


def test_all_variants_share_link_checks_for_unlocked_inputs(bd_util_nodes):
    """全64型が混在しても、保護もロックもない配線を候補ごとに再走査しない。"""
    cmds.createNode("transform", name="driver")
    parents = []
    for name in ctrl_shp.shape_names():
        for deformable in (False, True):
            parent = cmds.createNode("transform", name="ctrl#")
            parents.append(parent)
            kind = ctrl_shp.shape_definition(name).node_type_for(
                deformable=deformable
            )
            shape = cmds.createNode(kind, parent=parent)
            cmds.connectAttr("driver.visibility", shape + ".visibility")

    with (
        patch.object(
            _connections,
            "_destination_error",
            wraps=_connections._destination_error,
        ) as locks,
        patch.object(
            operation, "_check_links", wraps=operation._check_links
        ) as checked,
    ):
        previews = ctrl_shp.ShapeQuery(*parents).preview_shapes()
        assert locks.call_count == len(parents)
        checked.assert_not_called()
    assert previews == _previews(*parents)
    for name in ctrl_shp.shape_names():
        actions = [change.action for change in previews[name].changes]
        assert actions.count("unchanged") == 2
        assert actions.count("replace") == 62


def test_candidates_share_deletion_checks_with_version_switches(bd_util_nodes):
    """本体と枠の版が混在しても、全件削除可なら各実体の検査は一度で済む。"""
    parents = ("arm", "hand")
    for parent in parents:
        cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape("arm", shape_type="Cube")
    ctrl_shp.set_shape("hand", shape_type="Circle", deformable=True)
    ctrl_shp.set_focus(*parents, enabled=True)
    ctrl_shp.set_deformable("arm", role="focus", deformable=True)
    cmds.connectAttr(
        "handBDMainShape.deformScale", "armBDFocusBBShape.deformScale"
    )
    cmds.flushUndo()

    with (
        patch.object(
            operation, "user_attributes", wraps=operation.user_attributes
        ) as inspect,
        patch.object(
            operation, "_parent_error", wraps=operation._parent_error
        ) as check_parent,
        patch.object(
            operation, "_shape_error", wraps=operation._shape_error
        ) as check_shape,
    ):
        query = ctrl_shp.ShapeQuery(*parents)
        query.preview_shapes()
        assert query.preview_focus(enabled=False).would_change
        for role in ("main", "focus"):
            for value in (False, True):
                assert query.preview_deformable(
                    role=role, deformable=value
                ).would_change
        assert inspect.call_count == check_shape.call_count == 4
        assert check_parent.call_count == 2
    _previews(*parents)
    with pytest.raises(TypeError, match="deformable"):
        query.preview_deformable(deformable=1)
    with pytest.raises(TypeError, match="enabled"):
        query.preview_focus(enabled=0)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 絞り込みで共有するのは配線だけ。全削除の結果は別の対象へ渡さない
    subset = ctrl_shp.ShapeQuery("arm", share_connections_with=query)
    assert subset.preview_focus(enabled=False) == ctrl_shp.preview_focus(
        "arm", enabled=False
    )

    # 事前確認後のロックは新しい照会と実行直前の検査で検出する
    cmds.lockNode("armBDFocusBBShape", lock=True)
    locked = ctrl_shp.ShapeQuery(*parents)
    assert locked.preview_shapes()[None].errors
    assert locked.preview_focus(enabled=False).errors
    assert locked.preview_deformable(deformable=True).would_change
    with pytest.raises(ValueError, match="ロック"):
        ctrl_shp.set_focus(*parents, enabled=False)


def test_candidates_share_protection_only_for_this_update(bd_util_nodes):
    """本体と枠を一度ずつ調べ、削除時だけ枠の追加属性も保護する。"""
    parents = ("arm", "hand", "foot", "empty", "|arm")
    for parent in parents[:-1]:
        cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape("arm", "hand", shape_type="Cube")
    ctrl_shp.set_shape("foot", shape_type="Circle", deformable=True)
    ctrl_shp.set_focus("hand", enabled=True)
    cmds.addAttr("armBDMainShape", longName="keepBody", attributeType="bool")
    cmds.addAttr(
        "handBDFocusBBShape", longName="keepBox", attributeType="bool"
    )
    cmds.select("empty")
    cmds.flushUndo()

    with patch.object(
        operation, "user_attributes", wraps=operation.user_attributes
    ) as inspect:
        previews = ctrl_shp.ShapeQuery(*parents).preview_shapes()
        assert inspect.call_count == 4
    assert previews == _previews(*parents)
    assert [c.controller_name for c in previews[None].skipped] == [
        "arm",
        "hand",
    ]
    assert [c.controller_name for c in previews["Circle"].skipped] == ["arm"]
    assert not previews["Cube"].skipped
    assert cmds.ls(selection=True) == ["empty"]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 同じ親でも、次の更新には以前の保護結果を使わない
    cmds.deleteAttr("armBDMainShape.keepBody")
    assert not _previews(*parents)["Circle"].skipped


def test_candidates_check_links_between_affected_shapes(bd_util_nodes):
    """同型で残す親と保護で残す親を区別し、接続先のロックも検出する。"""
    for parent in ("arm", "hand"):
        cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape("arm", shape_type="Cube")
    ctrl_shp.set_shape("hand", shape_type="Circle")
    source = "armBDMainShape.visibility"
    destination = "handBDMainShape.visibility"
    cmds.connectAttr(source, destination)
    cmds.addAttr("armBDMainShape", longName="keepBody", attributeType="bool")

    previews = _previews("arm", "hand")
    assert previews[None].errors
    assert previews["Cube"].would_change
    assert not previews["Circle"].can_apply
    cmds.setAttr(destination, lock=True)
    assert _previews("arm", "hand")["Cube"].errors
    assert cmds.isConnected(source, destination)


def test_candidates_keep_ambiguous_reasons(bd_util_nodes):
    """複数の本体、枠だけの親をまとめても個別の理由を保つ。"""
    for parent in ("other", "many", "box"):
        cmds.createNode("transform", name=parent)
    cmds.createNode("bdCtrlShp_Sphere", parent="other")
    cmds.createNode("bdCtrlShp_Cube", parent="many")
    cmds.createNode("bdCtrlShp_Circle", parent="many")
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent="box")
    previews = _previews("other", "many", "box")
    assert len(previews[None].errors) == 2
    assert len(previews["Cube"].errors) == 1
    assert previews["Sphere"].changes[0].action == "unchanged"


def test_candidates_share_locks_and_recheck_for_execution(bd_util_nodes):
    """枠のロックと本体の配線を分け、照会後に変わったロックも実行時に守る。"""
    parent = cmds.createNode("transform")
    other = cmds.createNode("transform")
    body = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    box = cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=parent)
    destination = other + ".visibility"
    cmds.connectAttr(body + ".visibility", destination)
    with patch.object(
        _connections,
        "_destination_error",
        wraps=_connections._destination_error,
    ) as locks:
        query = ctrl_shp.ShapeQuery(parent)
        assert query.preview_shapes()["Circle"].would_change
        assert locks.call_count == 1

    cmds.lockNode(box, lock=True)
    previews = _previews(parent)
    assert previews[None].errors
    assert previews["Circle"].would_change
    cmds.setAttr(destination, lock=True)
    assert _previews(parent)["Circle"].errors
    with pytest.raises(ValueError, match="ロック"):
        ctrl_shp.set_shape(parent, shape_type="Circle")
    assert cmds.isConnected(body + ".visibility", destination)


def test_candidates_protect_main_and_focus_together(bd_util_nodes):
    """本体と枠の追加属性を削除理由に併記し、置換時は本体だけを保護する。"""
    parent = cmds.createNode("transform")
    body = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    box = cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=parent)
    cmds.addAttr(body, longName="keepBody", attributeType="bool")
    cmds.addAttr(box, longName="keepFocus", attributeType="bool")
    previews = _previews(parent)
    assert "keepFocus" in previews[None].skipped[0].reason
    assert "keepFocus" not in previews["Circle"].skipped[0].reason
