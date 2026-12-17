# coding: utf-8
"""通常版 Cube の事前確認と一括作成、Undo と失敗時の復旧を検証する。"""

import pytest
from maya import cmds

import bd_util as bdu
from bd_util.maya import ctrl_shp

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
    assert ctrl_shp.preview_shape(shape_type="Cube").changes == ()
    ctrl_shp.set_shape(shape_type="Cube")
    preview = ctrl_shp.preview_shape(parent, shape_type="Cube")
    assert preview.can_apply and preview.would_change
    assert preview.changes[0].action == "create"
    with pytest.raises(ValueError, match=locked):
        ctrl_shp.set_shape(parent, locked, shape_type="Cube")
    assert cmds.listRelatives(parent, children=True) is None
    assert cmds.ls(selection=True) == [parent]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_load_native_plugin_only_when_creating(bd_util_nodes, monkeypatch):
    """未ロードからの初回失敗で親と原因を示し、再実行で自動ロードする。"""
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
    (error,) = preview.errors
    assert error.controller_path == targets[0] and error.reason
    with pytest.raises(ValueError, match="arm"):
        ctrl_shp.set_shape(*targets, shape_type="Cube")
    assert not cmds.listRelatives(targets[0], children=True)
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
    assert [c.controller_name for c in preview.errors] == list(names[1:])
    assert all(c.reason for c in preview.errors)
    assert preview.changes[1].action == "replace"
    with pytest.raises(ValueError) as error:
        ctrl_shp.set_shape(*names, shape_type="Cube")
    assert all(name in str(error.value) for name in names[1:])
    assert cmds.ls(long=True) == before
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_delete_is_unavailable_until_restoration_is_supported(bd_util_nodes):
    """本体の削除予定と未対応の理由を示し、既存の Cube を維持する。"""
    parent = cmds.createNode("transform", name="ctrl")
    shape = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    cmds.flushUndo()
    preview = ctrl_shp.preview_shape(parent, shape_type=None)
    assert preview.changes[0].action == "delete"
    assert preview.errors[0].reason
    with pytest.raises(ValueError):
        ctrl_shp.set_shape(parent, shape_type=None)
    assert ctrl_shp.main_shape(parent).name == shape
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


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
