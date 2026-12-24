# coding: utf-8
"""コントローラーを変更せず、直下の個別形状だけを認識する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def test_empty_controller_needs_no_plugin(new_scene, monkeypatch):
    """本体のない親の照会ではロードも選択からの対象補完も行わない。"""

    def reject_load(*args, **kwargs):
        """照会中のプラグインロードを検出する。"""
        pytest.fail("シェイプの照会で loadPlugin が呼び出されました")

    parent = cmds.createNode("transform")
    monkeypatch.setattr(cmds, "loadPlugin", reject_load)
    assert ctrl_shp.shape_states() == ()
    state = ctrl_shp.shape_state(parent)
    assert state.main_shapes == state.focus_bounding_boxes == ()
    assert state.definition is state.shape_type is state.deformable is None
    assert not state.has_focus_bounding_box
    assert ctrl_shp.main_shape(parent) is None
    assert ctrl_shp.focus_bounding_box(parent) is None


@pytest.mark.parametrize("name", ctrl_shp.shape_names())
def test_all_shape_pairs_on_joint(bd_util_nodes, name):
    """全形状の実ノードから、形状名と通常版・変形版を判別する。"""
    definition = ctrl_shp.shape_definition(name)
    normal = cmds.createNode("joint", name="normal")
    deformable = cmds.createNode("joint", name="deformable")
    cmds.createNode(definition.node_type, name="original", parent=normal)
    cmds.createNode(
        definition.deformable_node_type, name="flex", parent=deformable
    )

    states = ctrl_shp.shape_states(deformable, normal)
    assert [s.controller_name for s in states] == [deformable, normal]
    assert [s.deformable for s in states] == [True, False]
    for state in states:
        assert state.definition is definition
        assert state.shape_type == name
        assert state.main_shape is not None
        assert state.main_shape.full_path.startswith(
            state.controller_path + "|"
        )
        assert not state.has_focus_bounding_box


def test_only_managed_direct_children(bd_util_nodes):
    """子孫、Gallery、標準shape、役割と異なる名前に影響されない。"""
    parent = cmds.createNode("transform", name="arm")
    child = cmds.createNode("transform", parent=parent, name="child")
    cmds.createNode("bdCtrlShp_Sphere", parent=child)
    cmds.createNode("bdCtrlShp_Gallery", parent=parent)
    cmds.createNode("nurbsCurve", parent=parent, name="armBDMainShape")
    cmds.createNode("locator", parent=parent, name="armBDFocusBBShape")
    focus = cmds.createNode(
        "bdCtrlShp_FocusBoundingBox", parent=parent, name="customFocus"
    )
    assert ctrl_shp.main_shape(parent) is None
    assert ctrl_shp.shape_state(parent).has_focus_bounding_box
    (error,) = ctrl_shp.preview_shape(parent, shape_type=None).errors
    assert "FocusBoundingBox" in error.reason
    assert ctrl_shp.shape_state(child).shape_type == "Sphere"

    # 本体を先頭に移動してから照会し、位置が補正されないことも確認する
    main = cmds.createNode("bdCtrlShp_Cube", parent=parent, name="custom")
    cmds.reorder(main, front=True)
    before = cmds.listRelatives(parent, children=True)
    cube = ctrl_shp.main_shape(parent)
    box = ctrl_shp.focus_bounding_box(parent)
    assert isinstance(cube, bdu.node_types.BdCtrlShpCube)
    assert isinstance(box, bdu.node_types.BdCtrlShpFocusBoundingBox)
    assert cube.name == main
    assert box.name == focus
    assert cube.geoScaleX.get() == cmds.getAttr(f"{main}.geoScaleX")
    assert box.showShape.get() == cmds.getAttr(f"{focus}.showShape")
    assert cmds.listRelatives(parent, children=True) == before


def test_deformable_focus_deleted_with_body(bd_util_nodes):
    """通常版本体と変形版フォーカスを区別して照会し、一緒に削除・復元する。"""
    parent = cmds.createNode("transform", name="arm")
    focus = cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", parent=parent
    )
    main = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    state = ctrl_shp.shape_state(parent)
    assert state.shape_type == "Cube"
    assert state.deformable is False
    box = state.focus_bounding_box
    assert isinstance(box, bdu.node_types.BdCtrlShpDeformableFocusBoundingBox)
    assert box.name == focus
    assert box.deformType.get() == box.deformType.MATRIX
    cmds.flushUndo()
    assert ctrl_shp.preview_shape(parent, shape_type=None).would_change
    ctrl_shp.set_shape(parent, shape_type=None)
    assert not cmds.listRelatives(parent, shapes=True)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.listRelatives(parent, shapes=True) == [focus, main]


def test_duplicate_candidates_remain_available(bd_util_nodes):
    """本体と補助の候補を別々に列挙し、一意に取れない役割だけ例外にする。"""
    parent = cmds.createNode("transform", name="hand")
    for node_type, name in (
        ("bdCtrlShp_Cube", "first"),
        ("bdCtrlShp_FocusBoundingBox", "boxA"),
        ("bdCtrlShp_DeformableCube", "second"),
    ):
        cmds.createNode(node_type, name=name, parent=parent)
    state = ctrl_shp.shape_state(parent)
    assert [s.name for s in state.main_shapes] == ["first", "second"]
    assert state.focus_bounding_box.name == "boxA"
    for attr in ("main_shape", "shape_type", "deformable", "definition"):
        with pytest.raises(ValueError, match=r"hand.*first.*second"):
            getattr(state, attr)
    with pytest.raises(ValueError, match="本体"):
        ctrl_shp.main_shape(parent)

    cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", name="boxB", parent=parent
    )
    state = ctrl_shp.shape_state(parent)
    assert [s.name for s in state.focus_bounding_boxes] == ["boxA", "boxB"]
    summary = ctrl_shp.shape_summary(parent)
    assert summary.main_shapes == tuple(
        ctrl_shp.ShapeNode(s.m_obj, s.NODE_TYPE) for s in state.main_shapes
    )
    assert summary.focus_bounding_boxes == tuple(
        s.m_obj for s in state.focus_bounding_boxes
    )
    with pytest.raises(ValueError, match=r"hand.*boxA.*boxB"):
        ctrl_shp.focus_bounding_box(parent)


def test_paths_namespaces_and_duplicate_names(bd_util_nodes):
    """ネームスペースと明示パスを尊重し、同名の短名で親を取り違えない。"""
    cmds.namespace(add="Rig")
    cmds.namespace(add="Sub", parent=":Rig")
    rig = cmds.createNode("transform", name="Rig:Sub:arm")
    cmds.createNode("bdCtrlShp_Cube", parent=rig)
    for name in ("Left", "Right"):
        group = cmds.createNode("transform", name=name)
        cmds.createNode("transform", name="arm", parent=group)
    cmds.createNode("bdCtrlShp_Square", parent="|Right|arm")
    with pytest.raises(ValueError):
        ctrl_shp.shape_state("arm")
    left, nested, right = ctrl_shp.shape_states(
        "|Left|arm", ":Rig:Sub:arm", "|Right|arm"
    )
    assert [left.shape_type, nested.shape_type, right.shape_type] == [
        None,
        "Cube",
        "Square",
    ]
    assert nested.controller_name == "Rig:Sub:arm"
    assert right.controller_path == "|Right|arm"


def test_relative_names_keep_the_controller_namespace(bd_util_nodes):
    """相対名モードでも同名のルートとリグのコントローラーを区別する。"""
    cmds.createNode("transform", name="arm")
    cmds.namespace(add="Rig")
    parent = cmds.createNode("transform", name="Rig:arm")
    cmds.createNode("bdCtrlShp_Cube", parent=parent)
    cmds.namespace(set=":Rig")
    cmds.namespace(relativeNames=True)
    try:
        root, rig = ctrl_shp.shape_states(":arm", ":Rig:arm")
        assert root.controller_name == "arm"
        assert root.main_shape is None
        assert rig.controller_name == "Rig:arm"
        assert rig.shape_type == "Cube"
        assert cmds.namespace(query=True, relativeNames=True)
        assert (
            cmds.namespaceInfo(currentNamespace=True, absoluteName=True)
            == ":Rig"
        )
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(set=":")


def test_explicit_instance_path(bd_util_nodes):
    """親がインスタンスの場合も、名前で指定した経路から本体を取得する。"""
    left = cmds.createNode("transform", name="left")
    right = cmds.createNode("transform", name="right")
    ctrl = cmds.createNode("transform", name="arm", parent=left)
    cmds.createNode("bdCtrlShp_Cube", parent=ctrl, name="custom")
    cmds.parent(ctrl, right, add=True)
    first, second = ctrl_shp.shape_states("|left|arm", "|right|arm")
    assert first.controller_path == "|left|arm"
    assert second.controller_path == "|right|arm"
    assert first.main_shape.m_obj == second.main_shape.m_obj

    # 親の共有による間接インスタンスでも全経路を数えた場合と一致する
    summary = ctrl_shp.shape_summary("|right|arm")
    shape = om.MFnDagNode(summary.main_shapes[0].m_obj)
    assert second.main_shape.is_instanced
    assert shape.isInstanced(True) == second.main_shape.is_instanced
    (error,) = ctrl_shp.preview_shape("|right|arm", shape_type=None).errors
    assert "複数の DAG パスを持つ親" in error.reason


def test_queries_do_not_edit_or_flush_pending_operations(bd_util_nodes):
    """選択・Undo履歴と未実行の変更を保ち、渡された操作履歴を共有する。"""
    parent = cmds.createNode("transform", name="controller")
    cube = cmds.createNode("bdCtrlShp_Cube", parent=parent)
    cmds.createNode("bdCtrlShp_FocusBoundingBox", parent=parent)
    other = cmds.createNode("transform", name="other")
    cmds.createNode("bdCtrlShp_Cube", parent=other)
    cmds.select(other, parent, replace=True)
    selection = cmds.ls(selection=True, long=True)
    undo = cmds.undoInfo(query=True, undoName=True)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    ctrl = bd_nodes.existing.transform(parent)
    ctrl.tx.set(3.0)

    state = ctrl_shp.shape_state(ctrl)
    assert state.main_shape.modifier_manager is mod
    assert state.focus_bounding_box.modifier_manager is mod
    # 実体を先に指定した親は、後から指定した操作履歴や別の親と共有しない
    first, second = ctrl_shp.ShapeQuery(ctrl.m_obj, ctrl, other).states
    local = first.main_shape.modifier_manager
    assert local is first.focus_bounding_box.modifier_manager
    assert local is not mod and local is not second.main_shape.modifier_manager
    assert ctrl_shp.main_shape(ctrl.m_obj).name == cube
    assert cmds.getAttr(f"{parent}.tx") == 0.0
    assert cmds.ls(selection=True, long=True) == selection
    assert cmds.undoInfo(query=True, undoName=True) == undo
    mod.do_it_dg()
    assert cmds.getAttr(f"{parent}.tx") == 3.0


def test_reread_after_rename_delete_and_undo(bd_util_nodes):
    """改名、外部削除、Undo後に現在の構成を再取得できる。"""
    parent = cmds.createNode("transform", name="before")
    cmds.createNode("bdCtrlShp_Cube", parent=parent, name="custom")
    ctrl = bdu.Nodes().existing.transform(parent)
    assert ctrl_shp.shape_state(ctrl).controller_name == "before"
    cmds.rename(parent, "after")
    assert ctrl_shp.shape_state(ctrl).controller_name == "after"
    cmds.delete("custom")
    assert ctrl_shp.main_shape(ctrl) is None
    cmds.undo()
    assert ctrl_shp.shape_state(ctrl).shape_type == "Cube"


def test_invalid_controller_inputs(new_scene):
    """未作成や削除済みの親、パターン、属性、transform系以外を受け付けない。"""
    parent = cmds.createNode("transform", name="ctrl")
    shape = cmds.createNode("locator", parent=parent)
    for name in ("", "missing", "ctrl*", "ctrl.tx"):
        with pytest.raises(ValueError):
            ctrl_shp.shape_state(name)
    for value in (shape, cmds.createNode("network"), [parent], None):
        with pytest.raises(TypeError):
            ctrl_shp.shape_state(value)

    ctrl = bdu.Nodes().existing.transform(parent)
    cmds.delete(parent)
    for value in (ctrl, ctrl.m_obj, om.MObject.kNullObj):
        with pytest.raises(ValueError):
            ctrl_shp.shape_state(value)

    pending = bdu.Nodes().create.transform(name="pending")
    with pytest.raises(ValueError):
        ctrl_shp.shape_state(pending)
    assert not cmds.objExists("pending")
