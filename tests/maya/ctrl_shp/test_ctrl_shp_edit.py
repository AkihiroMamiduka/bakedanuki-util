# coding: utf-8
"""通常版 Cube の作成・削除の事前確認、一括 Undo と失敗時の復旧を検証する。"""

import gc
from unittest import mock

import pytest
from maya import cmds

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import inspection

pytestmark = pytest.mark.maya


def test_preview_and_no_op_never_load_plugins(new_scene, monkeypatch):
    """事前確認、空の指定、ロックで中止した操作はプラグインを要求しない。"""

    def reject_load(*args, **kwargs):
        """変更不要の段階でロードされたら失敗させる。"""
        pytest.fail("作成前に loadPlugin が呼ばれました")

    parent = cmds.createNode("transform", name="arm")
    locked = cmds.createNode("joint", name="locked")
    cmds.lockNode(locked, lock=True)
    cmds.select(parent, replace=True)
    cmds.flushUndo()
    monkeypatch.setattr(cmds, "loadPlugin", reject_load)

    # 選択中でも引数を省略した操作は空のままにする
    empty = ctrl_shp.ShapeQuery()
    assert empty.summaries == ()
    assert empty.states == ()
    assert empty.preview_shape(shape_type="Cube").changes == ()
    assert ctrl_shp.preview_shape(shape_type="Cube").changes == ()
    ctrl_shp.set_shape(shape_type="Cube")
    ctrl_shp.set_shape(parent, shape_type=None)
    preview = ctrl_shp.preview_shape(parent, shape_type="Cube")
    query = ctrl_shp.ShapeQuery(parent)
    assert query.preview_shape(shape_type="Cube") == preview
    assert preview.can_apply and preview.would_change
    assert preview.changes[0].action == "create"
    with pytest.raises(ValueError, match=locked):
        ctrl_shp.set_shape(parent, locked, shape_type="Cube")
    assert cmds.listRelatives(parent, children=True) is None
    assert cmds.ls(selection=True) == [parent]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_load_native_plugin_only_when_creating(bd_util_nodes, monkeypatch):
    """未ロードからの初回失敗で親と原因を示し、再実行で自動ロードする。"""
    # 先行テストが削除した本体を保持する変更履歴の循環参照を解放する
    gc.collect()
    cmds.unloadPlugin(bd_util_nodes)
    parent = cmds.createNode("transform", name="arm")
    cmds.flushUndo()
    load_plugin = cmds.loadPlugin

    def fail_native_load(path, *args, **kwargs):
        """コマンドの登録を許可し、ノードのロードだけを失敗させる。"""
        if bd_util_nodes in str(path):
            raise RuntimeError("missing binary")
        return load_plugin(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(cmds, "loadPlugin", fail_native_load)
        with pytest.raises(RuntimeError) as error:
            ctrl_shp.set_shape(parent, shape_type="Cube")
        assert parent in str(error.value)
        assert "missing binary" in str(error.value)
    assert not cmds.pluginInfo(bd_util_nodes, query=True, loaded=True)
    assert ctrl_shp.main_shape(parent) is None
    assert cmds.ls(selection=True) == [parent]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    ctrl_shp.set_shape(parent, shape_type="Cube")
    assert cmds.pluginInfo(bd_util_nodes, query=True, loaded=True)
    assert ctrl_shp.main_shape(parent).name == "armBDMainShape"
    cmds.undo()
    assert ctrl_shp.main_shape(parent) is None
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_unsupported_creation_and_implicit_shape_are_rejected(new_scene):
    """必須の形状名を省略した操作と、未対応の形状の作成を拒否する。"""
    parent = cmds.createNode("transform", name="arm")
    cmds.flushUndo()
    with pytest.raises(TypeError):
        ctrl_shp.set_shape(parent)
    with pytest.raises(ValueError):
        ctrl_shp.preview_shape(parent, shape_type="unknown")
    preview = ctrl_shp.preview_shape(parent, shape_type="Sphere")
    assert not preview.can_apply and not preview.would_change
    assert preview.errors[0].action == "create"
    with pytest.raises(ValueError, match="Sphere"):
        ctrl_shp.set_shape(parent, shape_type="Sphere")
    assert not cmds.listRelatives(parent, children=True)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_instanced_parent_reported_once(new_scene):
    """複数のパスから同じ親を指定すると、作成できない理由を1件だけ返す。"""
    left = cmds.createNode("transform", name="left")
    right = cmds.createNode("transform", name="right")
    parent = cmds.createNode("transform", name="arm", parent=left)
    cmds.parent(parent, right, add=True)
    targets = ("|right|arm", "|left|arm")
    cmds.flushUndo()
    preview = ctrl_shp.preview_shape(*targets, shape_type="Cube")
    query = ctrl_shp.ShapeQuery(*targets)
    assert [s.controller_path for s in query.summaries] == [targets[0]]
    assert [s.controller_path for s in query.states] == [targets[0]]
    assert query.preview_shape(shape_type="Cube") == preview
    (error,) = preview.errors
    assert error.controller_path == targets[0] and error.reason
    with pytest.raises(ValueError, match="arm"):
        ctrl_shp.set_shape(*targets, shape_type="Cube")
    assert not cmds.listRelatives(targets[0], children=True)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_shape_query_inspects_each_parent_once(bd_util_nodes):
    """混在した親の表示と全候補の判定で、同じ実体の直下を再走査しない。"""
    arm = cmds.createNode("transform", name="arm")
    hand = cmds.createNode("joint", name="hand", parent=arm)
    cmds.createNode("bdCtrlShp_Cube", parent=hand)
    ctrl = bdu.Nodes().existing.joint(hand)
    targets = (ctrl, "|arm", ctrl.m_obj, hand)
    cmds.select(arm, replace=True)
    cmds.flushUndo()

    # 変更不要の本体、作成・削除、未対応の置換の理由も単独の照会と揃える
    expected = {
        kind: ctrl_shp.preview_shape(*targets, shape_type=kind)
        for kind in ("Cube", None, "Sphere")
    }
    switches = {
        (role, enabled): ctrl_shp.preview_deformable(
            *targets, role=role, deformable=enabled
        )
        for role in ("main", "focus")
        for enabled in (False, True)
    }
    scan = mock.Mock(wraps=inspection._inspect)
    create = mock.Mock(wraps=inspection.Nodes)
    with mock.patch.multiple(inspection, _inspect=scan, Nodes=create):
        query = ctrl_shp.ShapeQuery(*targets)
        body, blank = query.summaries
        assert body.controller == ctrl.m_obj
        assert body.main_shapes[0].node_type == "bdCtrlShp_Cube"
        assert blank.controller_name == arm and not blank.main_shapes
        for kind, preview in expected.items():
            assert query.preview_shape(shape_type=kind) == preview
        for (role, enabled), preview in switches.items():
            assert (
                query.preview_deformable(role=role, deformable=enabled)
                == preview
            )
        assert query.preview_deformable(deformable=True).would_change
        with pytest.raises(ValueError, match="role"):
            query.preview_deformable(role="bad_role", deformable=True)
        with pytest.raises(ValueError):
            query.preview_shape(shape_type="unknown")
        create.assert_not_called()

        # 本体のある親だけ、操作オブジェクトを初回の要求時に作る
        cube, empty = query.states
        assert cube.controller_name == hand and cube.shape_type == "Cube"
        assert cube.main_shape.m_obj == body.main_shapes[0].m_obj
        assert cube.main_shape.modifier_manager is ctrl.modifier_manager
        assert empty.controller_name == arm and empty.main_shape is None
        assert query.states[0].main_shape is cube.main_shape
        create.assert_called_once()
        assert scan.call_count == 2
    assert cmds.ls(selection=True) == [arm]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_shape_query_does_not_authorize_later_deletion(bd_util_nodes):
    """表示後の本体ロックと親の同名再作成を検出し、全件の削除を中止する。"""
    targets = ("editable", "locked", "replaced")
    for parent in targets:
        cmds.createNode("transform", name=parent)
        cmds.createNode("bdCtrlShp_Cube", parent=parent, name=parent + "Body")
    query = ctrl_shp.ShapeQuery(*targets)
    assert query.preview_shape(shape_type=None).would_change

    # 同じパスに別の形状があっても、以前の削除可否を適用しない
    cmds.lockNode("lockedBody", lock=True)
    cmds.delete("replaced")
    cmds.createNode("transform", name="replaced")
    cmds.createNode("bdCtrlShp_Sphere", parent="replaced", name="replacedBody")
    cmds.flushUndo()
    with pytest.raises(ValueError) as error:
        ctrl_shp.set_shape(*targets, shape_type=None)
    assert all(name in str(error.value) for name in targets[1:])
    states = ctrl_shp.shape_states(*targets)
    assert [s.shape_type for s in states] == ["Cube", "Cube", "Sphere"]
    preview = ctrl_shp.preview_shape(*targets, shape_type=None)
    assert [c.controller_name for c in preview.errors] == list(targets[1:])
    refreshed = ctrl_shp.ShapeQuery(*targets)
    assert refreshed.preview_shape(shape_type=None) == preview
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_mixed_batch_preserves_existing_shapes_and_selection(bd_util_nodes):
    """親の実体で重複を除き、既存の本体、補助、管理対象外の子を維持する。"""
    arm = cmds.createNode("transform", name="arm")
    hand = cmds.createNode("joint", name="hand", parent=arm)
    other = cmds.createNode("transform", name="other")
    cube = cmds.createNode("bdCtrlShp_Cube", parent=other, name="custom")
    cmds.setAttr(f"{cube}.geoScaleX", 2.5)
    cube_id = cmds.ls(cube, uuid=True)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=arm)
    cmds.createNode("bdCtrlShp_Gallery", parent=arm)
    cmds.createNode("locator", parent=arm)
    children = cmds.listRelatives(arm, children=True)
    ctrl = bdu.Nodes().existing.joint(hand)
    targets = (ctrl, "|arm", ctrl.m_obj, other, hand)
    cmds.select(other, hand, replace=True)
    cmds.flushUndo()

    preview = ctrl_shp.preview_shape(*targets, shape_type="Cube")
    assert preview.can_apply and not preview.errors
    assert [(c.controller_path, c.action) for c in preview.changes] == [
        ("|arm|hand", "create"),
        ("|arm", "create"),
        ("|other", "unchanged"),
    ]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.set_shape(*targets, shape_type="Cube")
    assert ctrl_shp.main_shape(arm).name == "armBDMainShape"
    assert ctrl_shp.main_shape(hand).name == "handBDMainShape"
    assert cmds.listRelatives(arm, children=True) == children + [
        "armBDMainShape"
    ]
    assert cmds.ls(selection=True) == [other, hand]

    # 再指定が履歴に入ると、直後の Undo で二つの本体が消えない
    preview = ctrl_shp.preview_shape(*targets, shape_type="Cube")
    assert not preview.would_change
    assert all(c.action == "unchanged" for c in preview.changes)
    ctrl_shp.set_shape(*targets, shape_type="Cube")
    cmds.undo()
    assert ctrl_shp.main_shape(arm) is ctrl_shp.main_shape(hand) is None
    assert cmds.listRelatives(arm, children=True) == children
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls(selection=True) == [other, hand]
    cmds.redo()
    assert ctrl_shp.main_shape(arm).name == "armBDMainShape"
    assert ctrl_shp.main_shape(hand).name == "handBDMainShape"
    assert cmds.ls(cube, uuid=True) == cube_id
    assert cmds.getAttr(f"{cube}.geoScaleX") == 2.5
    assert cmds.ls(selection=True) == [other, hand]


def test_name_collision_in_relative_nested_namespace(bd_util_nodes):
    """相対名モードでも親と同じ名前空間を使い、既存の同名の子を残す。"""
    cmds.namespace(add="Rig")
    cmds.namespace(add="Sub", parent=":Rig")
    cmds.createNode("transform", name="arm")
    cmds.createNode("transform", name="Rig:arm")
    ctrl = cmds.createNode("transform", name="Rig:Sub:arm")
    locator = cmds.createNode(
        "locator", parent=ctrl, name=ctrl + "BDMainShape"
    )
    cmds.namespace(set=":Rig")
    try:
        cmds.namespace(relativeNames=True)
        ctrl_shp.set_shape(":arm", ":Rig:Sub:arm", shape_type="Cube")
        assert cmds.namespace(query=True, relativeNames=True)
        assert (
            cmds.namespaceInfo(currentNamespace=True, absoluteName=True)
            == ":Rig"
        )
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(set=":")

    assert ctrl_shp.main_shape("arm").name == "armBDMainShape"
    assert ctrl_shp.main_shape("Rig:arm") is None
    assert ctrl_shp.main_shape(ctrl).name == "Rig:Sub:armBDMainShape1"
    assert cmds.nodeType(locator) == "locator"


def test_preflight_reports_all_errors_and_aborts_batch(bd_util_nodes):
    """未対応の置換や本体の重複をまとめて知らせ、変更可能な親も維持する。"""
    names = ("empty", "sphere", "deformable", "multiple")
    for name in names:
        cmds.createNode("transform", name=name)
    cmds.createNode("bdCtrlShp_Sphere", parent="sphere")
    cmds.createNode("bdCtrlShp_DeformableCube", parent="deformable")
    for _ in range(2):
        cmds.createNode("bdCtrlShp_Cube", parent="multiple")
    before = cmds.ls(long=True)
    cmds.flushUndo()

    preview = ctrl_shp.preview_shape(*names, shape_type="Cube")
    assert not preview.can_apply
    assert [c.controller_name for c in preview.errors] == [
        "sphere",
        "multiple",
    ]
    assert preview.changes[2].action == "unchanged"
    assert all(c.reason for c in preview.errors)
    assert preview.changes[1].action == "replace"
    with pytest.raises(ValueError) as error:
        ctrl_shp.set_shape(*names, shape_type="Cube")
    assert all(name in str(error.value) for name in ("sphere", "multiple"))
    assert cmds.ls(long=True) == before
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_delete_cubes_preserves_parents_and_siblings(bd_util_nodes):
    """唯一の子も本体だけを削除し、ほかの子や選択順を保って一括で戻す。"""
    arm = cmds.createNode("transform", name="arm")
    wrist = cmds.createNode("joint", name="wrist")
    mixed = cmds.createNode("transform", name="mixed")
    empty = cmds.createNode("transform", name="empty")
    cmds.setAttr("wrist.tx", 7.0)
    cmds.createNode("locator", parent=mixed, name="before")
    for parent in (arm, wrist, mixed):
        cmds.createNode("bdCtrlShp_Cube", parent=parent, name=parent + "Body")
    cmds.createNode("bdCtrlShp_Gallery", parent=mixed, name="after")
    cmds.setAttr("armBody.geoScaleX", 2.5)
    parents = [wrist, empty, mixed, arm]
    parent_ids = cmds.ls(*parents, uuid=True)
    cube_ids = cmds.ls("armBody", "wristBody", "mixedBody", uuid=True)
    cmds.select(*parents, replace=True)
    cmds.flushUndo()

    # 同じ実体を二重に指定しても一度だけ削除する
    targets = (arm, wrist, "|arm", empty, mixed)
    preview = ctrl_shp.preview_shape(*targets, shape_type=None)
    assert preview.can_apply and preview.would_change
    assert [(c.controller_name, c.action) for c in preview.changes] == [
        (arm, "delete"),
        (wrist, "delete"),
        (empty, "unchanged"),
        (mixed, "delete"),
    ]
    assert cmds.ls("armBody", "wristBody", "mixedBody", uuid=True) == cube_ids
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.set_shape(*targets, shape_type=None)
    assert not cmds.ls(type="bdCtrlShp_Cube")
    assert cmds.ls(*parents, uuid=True) == parent_ids
    assert cmds.getAttr("wrist.tx") == 7.0
    assert cmds.listRelatives(mixed, children=True) == ["before", "after"]
    assert cmds.ls(selection=True) == parents

    # 空になった親の再指定は履歴に残さず、削除前の実体と並びを復元する
    ctrl_shp.set_shape(*targets, shape_type=None)
    cmds.undo()
    assert cmds.ls("armBody", "wristBody", "mixedBody", uuid=True) == cube_ids
    assert cmds.getAttr("armBody.geoScaleX") == 2.5
    assert cmds.listRelatives(mixed, children=True) == [
        "before",
        "mixedBody",
        "after",
    ]
    assert cmds.ls(selection=True) == parents
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert not cmds.ls(type="bdCtrlShp_Cube")
    assert cmds.ls(*parents, uuid=True) == parent_ids
    assert cmds.listRelatives(mixed, children=True) == ["before", "after"]
    assert cmds.ls(selection=True) == parents


def test_delete_reports_all_unsupported_targets(bd_util_nodes):
    """ロック、共有、重複、未対応の型だけを中止理由として報告する。"""
    targets = (
        "editable",
        "lockedParent",
        "lockedShape",
        "outgoing",
        "incoming",
        "sharedCtrl",
        "focus",
        "multiple",
        "deformable",
        "sphere",
    )
    for parent in targets:
        cmds.createNode("transform", name=parent)
        kind = {
            "deformable": "bdCtrlShp_DeformableCube",
            "sphere": "bdCtrlShp_Sphere",
        }.get(parent, "bdCtrlShp_Cube")
        cmds.createNode(kind, parent=parent, name=parent + "Body")
    cmds.lockNode("lockedParent", "lockedShapeBody", lock=True)
    cmds.connectAttr("outgoingBody.visibility", "incomingBody.visibility")
    side = cmds.createNode("transform", name="otherParent")
    cmds.parent("sharedCtrlBody", side, add=True, shape=True)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent="focus")
    cmds.createNode("bdCtrlShp_Cube", parent="multiple")
    before = cmds.ls(long=True)
    cmds.flushUndo()

    preview = ctrl_shp.preview_shape(*targets, shape_type=None)
    assert not preview.can_apply and not preview.would_change
    blocked = [
        "lockedParent",
        "lockedShape",
        "sharedCtrl",
        "multiple",
        "sphere",
    ]
    assert [c.controller_name for c in preview.errors] == blocked
    assert all(c.action == "delete" and c.reason for c in preview.errors)
    # 本体を直接共有する場合の判定を、操作オブジェクトでの判定と照合する
    query = ctrl_shp.ShapeQuery("editable", "sharedCtrl", side)
    changes = query.preview_shape(shape_type=None).changes
    for state, change in zip(query.states, changes, strict=True):
        assert state.main_shape.is_instanced == (change.reason is not None)
        if change.reason:
            assert "複数の親" in change.reason
    with pytest.raises(ValueError) as error:
        ctrl_shp.set_shape(*targets, shape_type=None)
    assert all(name in str(error.value) for name in blocked)
    assert cmds.ls(long=True) == before
    assert cmds.isConnected(
        "outgoingBody.visibility", "incomingBody.visibility"
    )
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_delete_rejects_reference_and_rechecks_lock(bd_util_nodes, tmp_path):
    """参照中の本体と事前確認後にロックした本体を削除しない。"""
    source = str(tmp_path / "cube.ma")
    arm = cmds.createNode("transform", name="arm")
    cmds.createNode("bdCtrlShp_Cube", parent=arm, name="armBody")
    cmds.select(arm, replace=True)
    cmds.file(source, force=True, type="mayaAscii", exportSelected=True)
    cmds.file(new=True, force=True)
    cmds.file(source, reference=True, namespace="ref")
    local = cmds.createNode("transform", name="local")
    cube = cmds.createNode("bdCtrlShp_Cube", parent=local)
    targets = (local, "ref:arm")
    preview = ctrl_shp.preview_shape(*targets, shape_type=None)
    assert [c.controller_name for c in preview.errors] == ["ref:arm"]
    cmds.lockNode(cube, lock=True)
    cmds.flushUndo()
    with pytest.raises(ValueError) as error:
        ctrl_shp.set_shape(*targets, shape_type=None)
    assert all(name in str(error.value) for name in targets)
    assert all(s.shape_type == "Cube" for s in ctrl_shp.shape_states(*targets))
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_second_delete_failure_rolls_back(bd_util_nodes, monkeypatch):
    """2件目の削除直後に失敗しても本体を全て戻し、直前の Undo を保つ。"""
    first = cmds.createNode("transform", name="first")
    second = cmds.createNode("joint", name="second")
    cmds.createNode("bdCtrlShp_Cube", parent=first, name="firstBody")
    cmds.createNode("bdCtrlShp_Cube", parent=second, name="secondBody")
    ids = cmds.ls("firstBody", "secondBody", uuid=True)
    cmds.select(second, first, replace=True)
    cmds.flushUndo()
    cmds.setAttr("first.tx", 3.0)
    remaining = []
    do_it = bdu.ModifierManager.do_it_dag

    def fail_after_second(manager):
        """2つの本体が実際に消えた時点で例外を発生させる。"""
        do_it(manager)
        remaining.append(len(cmds.ls(type="bdCtrlShp_Cube")))
        if not remaining[-1]:
            raise RuntimeError("injected error")

    monkeypatch.setattr(bdu.ModifierManager, "do_it_dag", fail_after_second)
    with pytest.raises(RuntimeError):
        ctrl_shp.set_shape(first, second, shape_type=None)
    assert remaining == [1, 0]
    assert cmds.ls("firstBody", "secondBody", uuid=True) == ids
    assert cmds.ls(selection=True) == [second, first]
    assert cmds.getAttr("first.tx") == 3.0
    cmds.undo()
    assert cmds.getAttr("first.tx") == 0.0


def test_restore_preserves_existing_names_and_values(bd_util_nodes):
    """保存名が使用中なら連番を許容し、既存の本体には設定を適用しない。"""
    first = cmds.createNode("transform", name="arm")
    other = cmds.createNode("joint", name="hand")
    cmds.createNode("bdCtrlShp_Cube", parent=first, name="custom")
    cmds.setAttr("custom.geoScaleX", 2.5)
    state = ctrl_shp.shape_state(first)
    saved = ctrl_shp.capture_main_settings(state.main_shape)
    ctrl_shp.set_shape(first, shape_type=None)

    # 削除した本体の短名と同じ子を追加しておく
    cmds.createNode("locator", parent=first, name="custom")
    cmds.createNode("bdCtrlShp_Cube", parent=other, name="existing")
    cmds.setAttr("existing.geoScaleX", 0.5)
    records = {state.controller_path: saved, "|hand": saved}
    cmds.flushUndo()
    ctrl_shp.set_shape(first, other, shape_type="Cube", main_settings=records)
    assert cmds.nodeType("custom") == "locator"
    assert ctrl_shp.main_shape(first).name == "custom1"
    assert cmds.getAttr("custom1.geoScaleX") == 2.5
    assert ctrl_shp.main_shape(other).name == "existing"
    assert cmds.getAttr("existing.geoScaleX") == 0.5
    cmds.undo()
    assert cmds.listRelatives(first, children=True) == ["custom"]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert cmds.getAttr("custom1.geoScaleX") == 2.5


def test_restore_nested_parent_from_another_namespace(bd_util_nodes):
    """相対名モード中も親の改名を予約せず、別の名前空間から子だけを戻す。"""
    cmds.namespace(add="Rig")
    cmds.namespace(add="Sub", parent=":Rig")
    cmds.namespace(add="Other")
    arm = cmds.createNode("transform", name="Rig:Sub:arm")
    hand = cmds.createNode("joint", parent=arm, name="Rig:Sub:hand")
    body = cmds.createNode("bdCtrlShp_Cube", parent=hand, name="Rig:Sub:body")
    cmds.setAttr(body + ".geoScaleX", 2.5)
    ids = cmds.ls(arm, hand, uuid=True)
    cmds.namespace(set=":Rig:Sub")
    try:
        cmds.namespace(relativeNames=True)
        saved = ctrl_shp.capture_main_settings(ctrl_shp.main_shape("hand"))
        ctrl_shp.set_shape("hand", shape_type=None)

        # 現在の名前空間を変更したら、復元用の親パスも取得し直す
        cmds.namespace(set=":Other")
        state = ctrl_shp.shape_state(":Rig:Sub:hand")
        ctrl_shp.set_shape(
            state.controller_path,
            shape_type="Cube",
            main_settings={state.controller_path: saved},
        )
        assert cmds.namespace(query=True, relativeNames=True)
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(set=":")

    assert cmds.ls(arm, hand, uuid=True) == ids
    assert cmds.listRelatives(hand, parent=True) == [arm]
    assert cmds.listRelatives(hand, children=True) == [body]
    assert cmds.getAttr(body + ".geoScaleX") == 2.5


def test_restore_failure_rolls_back_creation(bd_util_nodes, monkeypatch):
    """復元直後の失敗で新規作成分も取り消し、直前の Undo を保つ。"""
    first = cmds.createNode("transform", name="first")
    second = cmds.createNode("joint", name="second")
    cmds.createNode("bdCtrlShp_Cube", parent=first, name="custom")
    cmds.setAttr("custom.geoScaleX", 2.0)
    state = ctrl_shp.shape_state(first)
    saved = ctrl_shp.capture_main_settings(state.main_shape)
    ctrl_shp.set_shape(first, shape_type=None)
    cmds.flushUndo()
    cmds.setAttr("first.tx", 3.0)
    restored = []
    do_it = bdu.ModifierManager.do_it_dg

    def fail_after_restore(manager):
        """属性を復元できたことを記録してから例外を発生させる。"""
        do_it(manager)
        restored.append(cmds.getAttr("custom.geoScaleX"))
        raise RuntimeError("injected error")

    monkeypatch.setattr(bdu.ModifierManager, "do_it_dg", fail_after_restore)
    with pytest.raises(RuntimeError):
        ctrl_shp.set_shape(
            first,
            second,
            shape_type="Cube",
            main_settings={state.controller_path: saved},
        )
    assert restored == [2.0]
    assert not cmds.ls(type="bdCtrlShp_Cube")
    assert cmds.getAttr("first.tx") == 3.0
    cmds.undo()
    assert cmds.getAttr("first.tx") == 0.0


def test_reference_and_lock_rechecked_before_creation(new_scene, tmp_path):
    """参照した親と事前確認後にロックした親を両方検出し、一括作成を止める。"""
    source = str(tmp_path / "rig.ma")
    cmds.createNode("transform", name="arm")
    cmds.file(source, force=True, type="mayaAscii", exportSelected=True)
    cmds.file(new=True, force=True)
    cmds.file(source, reference=True, namespace="ref")
    parent = cmds.createNode("transform", name="local")
    locked = cmds.createNode("joint", name="wrist")
    targets = (parent, "ref:arm", locked)
    preview = ctrl_shp.preview_shape(*targets, shape_type="Cube")
    assert [c.controller_name for c in preview.errors] == ["ref:arm"]
    cmds.lockNode(locked, lock=True)
    cmds.flushUndo()
    with pytest.raises(ValueError) as error:
        ctrl_shp.set_shape(*targets, shape_type="Cube")
    assert "ref:arm" in str(error.value) and locked in str(error.value)
    assert all(not s.main_shapes for s in ctrl_shp.shape_states(*targets))
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_failure_after_dag_execution_rolls_back(bd_util_nodes, monkeypatch):
    """作成を確定した直後の例外でも、全件を巻き戻し元の Undo を残す。"""
    first = cmds.createNode("transform", name="first")
    second = cmds.createNode("joint", name="second")
    cmds.flushUndo()
    cmds.setAttr("first.tx", 3.0)
    executed = []
    do_it = bdu.ModifierManager.do_it_dag

    def fail_after_create(manager):
        """DAG に本体が現れたことを記録してから失敗させる。"""
        do_it(manager)
        executed.extend(cmds.ls(type="bdCtrlShp_Cube"))
        raise RuntimeError("injected error")

    monkeypatch.setattr(bdu.ModifierManager, "do_it_dag", fail_after_create)
    with pytest.raises(RuntimeError):
        ctrl_shp.set_shape(first, second, shape_type="Cube")
    assert executed
    assert not cmds.ls(type="bdCtrlShp_Cube")
    assert cmds.ls(selection=True) == [second]
    assert cmds.getAttr("first.tx") == 3.0
    cmds.undo()
    assert cmds.getAttr("first.tx") == 0.0
