# coding: utf-8
"""Cube と Circle の置換で版、値、接続とシェイプの配置を確認する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import names

pytestmark = pytest.mark.maya


@pytest.mark.parametrize("deformable", [None, False, True])
def test_circle_batch_preserves_or_overrides_each_variant(
    bd_util_nodes, deformable
):
    """置換・同型維持・新規作成をまとめ、版の明示と省略を区別する。"""
    parents = ("arm", "hand", "elbow", "wrist")
    for parent in parents:
        cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape("arm", shape_type=names.CUBE)
    ctrl_shp.set_shape("hand", shape_type=names.CUBE, deformable=True)
    ctrl_shp.set_shape(
        "elbow", shape_type=names.CIRCLE, deformable=bool(deformable)
    )
    bodies = [parent + "BDMainShape" for parent in parents]
    before = cmds.ls(*bodies[:3], uuid=True)
    cmds.select("hand", "arm")
    cmds.flushUndo()

    query = ctrl_shp.ShapeQuery(*parents)
    options = {"shape_type": names.CIRCLE, "deformable": deformable}
    preview = query.preview_shape(**options)
    assert preview == ctrl_shp.preview_shape(*parents, **options)
    assert preview.can_apply and preview.would_change
    assert [change.action for change in preview.changes] == [
        "replace",
        "replace",
        "unchanged",
        "create",
    ]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    ctrl_shp.set_shape(*parents, **options)
    states = ctrl_shp.shape_states(*parents)
    assert all(state.shape_type == names.CIRCLE for state in states)
    expected = (
        [False, True, False, False] if deformable is None else [deformable] * 4
    )
    assert [state.deformable for state in states] == expected
    after = cmds.ls(*bodies, uuid=True)
    assert len(after) == 4 and after[2] == before[2]
    assert cmds.ls(selection=True) == ["hand", "arm"]

    # 同じ指定を繰り返しても最初の変更を1回で取り消せる
    ctrl_shp.set_shape(*parents, **options)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls(*bodies[:3], uuid=True) == before
    assert not cmds.objExists(bodies[3])
    cmds.redo()
    assert cmds.ls(*bodies, uuid=True) == after
    assert cmds.ls(selection=True) == ["hand", "arm"]


def test_round_trip_keeps_common_values_connections_and_focus(bd_util_nodes):
    """複合属性の子と独立属性の間で同名の値を引き継ぎ、両役の配線を保つ。"""
    cmds.createNode("joint", name="arm")
    cmds.createNode("transform", name="driver")
    cmds.createNode("bdCtrlShp_DeformableCube", parent="arm", name="custom")
    ctrl_shp.set_focus("arm", enabled=True)
    ctrl_shp.set_deformable("arm", role="focus", deformable=True)
    box = "armBDFocusBBShape"
    cmds.createNode("locator", name="guide", parent="arm")
    kept = cmds.ls(box, "guide", uuid=True)
    cmds.setAttr("custom.scale1P3", 0.75)
    cmds.setAttr("custom.offset2P", 4.5)
    cmds.setAttr("custom.drawStyle", 1)
    cmds.setAttr("custom.overrideEnabled", True)
    cmds.setAttr("custom.overrideColor", 21)
    cmds.setAttr("custom.deformType", 1)
    cmds.connectAttr("driver.scale", "custom.deformScale")
    cmds.connectAttr("custom.visibility", "guide.visibility")
    cmds.connectAttr("driver.matrix", box + ".deformMatrix")

    def check_body(node_type, scale):
        """本体を置換してもフォーカスと管理外の子の実体・位置を守る。"""
        assert cmds.nodeType("custom") == node_type
        assert cmds.listRelatives("arm", shapes=True) == [
            box,
            "custom",
            "guide",
        ]
        assert cmds.ls(box, "guide", uuid=True) == kept
        assert cmds.getAttr("custom.scale1P3") == scale
        assert cmds.getAttr("custom.drawStyle") == 1
        assert cmds.getAttr("custom.overrideEnabled")
        assert cmds.getAttr("custom.overrideColor") == 21
        assert cmds.getAttr("custom.deformType") == 1
        assert cmds.isConnected("driver.scale", "custom.deformScale")
        assert cmds.isConnected("custom.visibility", "guide.visibility")
        assert cmds.isConnected("driver.matrix", box + ".deformMatrix")

    ctrl_shp.set_shape("arm", shape_type=names.CIRCLE)
    check_body("bdCtrlShp_DeformableCircle", 0.75)
    assert cmds.getAttr("custom.offset2") == 0
    cmds.setAttr("custom.scale1P3", 0.5)
    ctrl_shp.set_shape("arm", shape_type=names.CUBE)
    check_body("bdCtrlShp_DeformableCube", 0.5)
    cmds.undo()
    check_body("bdCtrlShp_DeformableCircle", 0.5)
    cmds.redo()
    check_body("bdCtrlShp_DeformableCube", 0.5)


def test_round_trip_fills_only_missing_values_from_saved_body(bd_util_nodes):
    """固有値を補っても現在の共通値、接続元と手動で切断した入力を維持する。"""
    cmds.createNode("transform", name="arm")
    cmds.createNode("transform", name="driver")
    ctrl_shp.set_shape("arm", shape_type=names.CUBE, deformable=True)
    body = "armBDMainShape"
    cmds.setAttr(body + ".scale1P2", 0.7)
    cmds.setAttr(body + ".geoScaleX", 1.5)
    cmds.connectAttr("driver.sx", body + ".deformScaleX")
    cmds.connectAttr("driver.sy", body + ".deformScaleY")
    (cube,) = ctrl_shp.capture_settings("arm")

    ctrl_shp.set_shape("arm", shape_type=names.CIRCLE)
    cmds.setAttr(body + ".geoScaleX", 3.0)
    cmds.setAttr(body + ".offset2", 1.5)
    cmds.setAttr(body + ".deformType", 1)
    cmds.disconnectAttr("driver.sx", body + ".deformScaleX")
    cmds.connectAttr("driver.sz", body + ".deformScaleY", force=True)
    (circle,) = ctrl_shp.capture_settings("arm")

    # 直接の接続と退避した接続は同時に復元しない
    ctrl_shp.set_shape(
        "arm", shape_type=names.CUBE, main_settings={"|arm": cube.main}
    )
    assert cmds.getAttr(body + ".scale1P2") == pytest.approx(0.7)
    assert cmds.getAttr(body + ".geoScaleX") == 3.0
    assert cmds.getAttr(body + ".deformType") == 1
    assert not cmds.isConnected("driver.sx", body + ".deformScaleX")
    assert cmds.isConnected("driver.sz", body + ".deformScaleY")
    cmds.setAttr(body + ".geoScaleX", 4.0)
    ctrl_shp.set_shape(
        "arm", shape_type=names.CIRCLE, main_settings={"|arm": circle.main}
    )
    assert cmds.getAttr(body + ".offset2") == 1.5
    assert cmds.getAttr(body + ".geoScaleX") == 4.0


def test_switch_mixed_shapes_and_restore_deleted_circle(bd_util_nodes):
    """版だけの一括変更では形状を維持し、削除後に Circle 固有値と補助を戻す。"""
    cmds.createNode("transform", name="arm")
    cmds.createNode("transform", name="hand")
    ctrl_shp.set_shape("arm", shape_type=names.CUBE)
    ctrl_shp.set_shape("hand", shape_type=names.CIRCLE)
    ctrl_shp.set_focus("hand", enabled=True)
    cmds.setAttr("handBDMainShape.offset2", 3.25)
    ctrl_shp.set_deformable("arm", "hand", deformable=True)
    assert cmds.nodeType("armBDMainShape") == "bdCtrlShp_DeformableCube"
    assert cmds.nodeType("handBDMainShape") == "bdCtrlShp_DeformableCircle"
    assert cmds.getAttr("handBDMainShape.offset2") == 3.25
    (saved,) = ctrl_shp.capture_settings("hand")
    cmds.flushUndo()

    ctrl_shp.set_shape("hand", shape_type=None)
    assert not cmds.listRelatives("hand", shapes=True)
    ctrl_shp.set_shape(
        "hand",
        shape_type=names.CIRCLE,
        main_settings={"|hand": saved.main},
        focus_settings={"|hand": saved.focus},
    )
    assert ctrl_shp.capture_settings("hand") == (saved,)
    assert ctrl_shp.shape_state("hand").focus_is_first
    cmds.undo()
    assert not cmds.listRelatives("hand", shapes=True)
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert ctrl_shp.capture_settings("hand") == (saved,)


def test_protect_circle_with_user_attribute(bd_util_nodes):
    """追加属性を持つ Circle だけを置換と削除の両方から除外する。"""
    parents = ("arm", "hand")
    for parent in parents:
        cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape(*parents, shape_type=names.CIRCLE)
    cmds.addAttr("handBDMainShape", longName="keepMe", attributeType="bool")
    before = cmds.ls("handBDMainShape", uuid=True)
    for target in (names.CUBE, None):
        preview = ctrl_shp.preview_shape(*parents, shape_type=target)
        assert preview.would_change
        (skipped,) = preview.skipped
        assert skipped.controller_name == "hand" and "keepMe" in skipped.reason
        ctrl_shp.set_shape(*parents, shape_type=target)
        assert ctrl_shp.shape_state("arm").shape_type == target
        assert cmds.ls("handBDMainShape", uuid=True) == before
        assert cmds.objExists("handBDMainShape.keepMe")


def test_explicit_delete_and_mismatched_settings(bd_util_nodes):
    """作成先を間違えた設定は切断前に拒否し、明示的な削除も1回で戻せる。"""
    for name in ("arm", "hand", "driver"):
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape("arm", "hand", shape_type=names.CIRCLE, deformable=True)
    cmds.connectAttr("driver.matrix", "armBDMainShape.deformMatrix")
    (saved,) = ctrl_shp.capture_settings("hand")
    before = cmds.ls("armBDMainShape", "handBDMainShape", uuid=True)
    cmds.flushUndo()
    with pytest.raises((RuntimeError, ValueError), match="Cube"):
        ctrl_shp.set_shape(
            "arm",
            "hand",
            shape_type=names.CUBE,
            main_settings={"|hand": saved.main},
        )
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls("armBDMainShape", "handBDMainShape", uuid=True) == before
    assert cmds.isConnected("driver.matrix", "armBDMainShape.deformMatrix")

    assert ctrl_shp.preview_delete_shapes(
        "arm", "hand", scope="all"
    ).would_change
    ctrl_shp.delete_shapes("arm", "hand", scope="all")
    assert not cmds.ls("armBDMainShape", "handBDMainShape")
    cmds.undo()
    assert cmds.ls("armBDMainShape", "handBDMainShape", uuid=True) == before
    assert cmds.isConnected("driver.matrix", "armBDMainShape.deformMatrix")


def test_command_flags_keep_legacy_scope(bd_util_nodes):
    """コマンドの形状指定と版切替を区別し、旧削除コマンドの範囲を保つ。"""
    cmds.createNode("transform", name="arm")
    ctrl_shp.set_shape("arm", shape_type=names.CIRCLE)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        cmds.bdCreateCtrlShpCubes(
            "arm", shapeType="Cube", existingRole="main", deformable=True
        )
    with pytest.raises(RuntimeError):
        cmds.bdDeleteCtrlShpCubes("arm")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.nodeType("armBDMainShape") == "bdCtrlShp_Circle"
    cmds.bdCreateCtrlShpCubes("arm")
    assert cmds.nodeType("armBDMainShape") == "bdCtrlShp_Cube"
    cmds.undo()
    assert cmds.nodeType("armBDMainShape") == "bdCtrlShp_Circle"
