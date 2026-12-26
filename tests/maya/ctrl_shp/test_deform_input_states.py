# coding: utf-8
"""変形入力の一括照会、複数欄の指定と Undo による候補の復元を検証する。"""

from unittest.mock import patch

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _connections, deform_inputs, inspection

pytestmark = pytest.mark.maya


@pytest.fixture
def inputs(bd_util_nodes: str) -> ctrl_shp.DeformInputs:
    """変形版の本体を持つ親2つと、独立した接続元を用意する。"""
    for name in ("arm", "hand"):
        cmds.createNode("transform", name=name)
        cmds.createNode(
            "bdCtrlShp_DeformableCube", name=name + "Body", parent=name
        )
    for name in ("driver", "other"):
        cmds.createNode("transform", name=name)
    cmds.flushUndo()
    return ctrl_shp.DeformInputs()


def _plug(name: str) -> om.MPlug:
    """属性の名前をシーン上の実体に解決する。"""
    return om.MSelectionList().add(name).getPlug(0)


def test_single_capture_per_shape(inputs: ctrl_shp.DeformInputs) -> None:
    """一括照会では親ごとに一度だけ読み、再接続候補と変換前の入力を取得する。"""
    inputs.set_sources(
        "arm",
        "hand",
        sources={"deformRotateX": "driver.sx", "deformRotateOrder": "other"},
    )
    direct = _plug("handBody.deformRotateX").sourceWithConversion()
    inputs.disconnect("hand", destination="deformRotateX")
    cmds.flushUndo()
    with patch(
        "bd_util.maya.ctrl_shp.deform_inputs.capture_deformation_settings",
        wraps=ctrl_shp.capture_deformation_settings,
    ) as capture:
        hand, arm = inputs.states("hand", "arm", "other", "arm")
        assert hand.shape == _plug("handBody.deformType").node()
        assert hand.mode("deformRotate") == "components"
        assert arm.mode("deformRotate") == "components"
        assert arm.mode("deformScale") == "compound"
        assert arm.candidate("deformRotateX") is None
        assert arm.settings.connections[0].source_plug() == _plug("driver.sx")
        assert arm.settings.connections[1].source_plug() == _plug("other.ro")
        link = hand.candidate("deformRotateX")
        assert link is not None
        assert link.source_plug() == _plug("driver.sx")
        assert link.source_plug(skip_conversion=False) == direct
        assert capture.call_count == 2
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    inputs.reconnect("hand", destination="deformRotateX")
    assert hand.candidate("deformRotateX") == link
    assert _plug("handBody.deformRotateX").sourceWithConversion() == direct
    assert inputs.states("hand")[0].candidate("deformRotateX") is None


@pytest.mark.parametrize("delete", (False, True))
def test_circle_keeps_manual_candidate(
    inputs: ctrl_shp.DeformInputs, delete: bool
) -> None:
    """形状・版の変更や削除後も、親ごとに接続方式と手動切断した候補を保つ。"""
    inputs.connect("arm", destination="deformScale", source="driver.scale")
    inputs.set_mode("arm", group="deformScale", mode="components")
    inputs.disconnect("arm", destination="deformScaleX")
    ctrl_shp.set_shape("arm", shape_type=ctrl_shp.names.CIRCLE)

    # 異なる形状をまとめた表示用照会と個別の編集用照会を照合する
    targets = ("arm", "hand")
    states = inputs.states_for_query(ctrl_shp.ShapeQuery(*targets))
    assert states == inputs.states(*targets)
    circle, cube = states
    assert circle.mode("deformScale") == "components"
    candidate = circle.candidate("deformScaleX")
    assert candidate is not None
    assert candidate.source_plug() == _plug("driver.sx")
    assert cube.candidate("deformScaleX") is None

    # 直接接続を復元する際、未接続の X は候補にだけ残す
    saved = ctrl_shp.capture_settings("arm")[0].main
    assert saved is not None and saved.deformation is not None
    if delete:
        ctrl_shp.set_shape("arm", shape_type=None)
    else:
        ctrl_shp.set_deformable("arm", deformable=False)
    assert not inputs.states("arm")
    ctrl_shp.set_shape(
        "arm",
        shape_type=ctrl_shp.names.CIRCLE,
        deformable=True,
        main_settings={"|arm": saved},
    )
    inputs.remember_restored("arm", settings={"|arm": saved.deformation})
    (restored,) = inputs.states("arm")
    assert restored.settings == circle.settings
    assert restored.candidate("deformScaleX") == candidate
    inputs.reconnect("arm", destination="deformScaleX")
    assert cmds.isConnected("driver.sx", "armBody.deformScaleX")
    cmds.undo()
    assert inputs.candidate("arm", destination="deformScaleX") == candidate


def test_query_shares_direct_connections(
    inputs: ctrl_shp.DeformInputs,
) -> None:
    """削除・置換の判定と両役割の詳細で同じシェイプを二度調べない。"""
    cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", name="frame", parent="arm"
    )
    focus = ctrl_shp.DeformInputs(role="focus")
    inputs.connect(
        "arm", "hand", destination="deformRotateX", source="driver.sx"
    )
    inputs.disconnect("hand", destination="deformRotateX")
    focus.set_type("arm", deform_type=1)
    cmds.connectAttr("driver.worldMatrix[0]", "frame.deformMatrix")
    cmds.connectAttr("armBody.deformScale", "frame.deformScale")
    cmds.connectAttr("other.scaleZ", "frame.deformScaleZ")
    targets = ("hand", "arm", "other", "arm")
    cmds.flushUndo()

    # 共有しない場合と同じ順序、親と子の混在、変換元と切断候補を保つ
    deletion = ctrl_shp.preview_shape(*targets, shape_type=None)
    main = ctrl_shp.preview_deformable(*targets, deformable=False)
    boxes = ctrl_shp.preview_focus(*targets, enabled=False)
    switch = ctrl_shp.preview_deformable(
        *targets, role="focus", deformable=False
    )
    bodies = inputs.states(*targets)
    frames = focus.states(*targets)
    with patch.object(
        _connections,
        "_direct_connections",
        wraps=getattr(_connections, "_direct_connections"),
    ) as scan:
        query = ctrl_shp.ShapeQuery(*targets)
        scan.assert_not_called()
        assert query.preview_shape(shape_type=None) == deletion
        assert query.preview_deformable(deformable=False) == main
        assert query.preview_focus(enabled=False) == boxes
        assert (
            query.preview_deformable(role="focus", deformable=False) == switch
        )
        hand, arm = inputs.states_for_query(query)
        (frame,) = focus.states_for_query(query)
        assert (hand, arm) == bodies and (frame,) == frames
        subset = ctrl_shp.ShapeQuery("arm", share_connections_with=query)
        assert inputs.states_for_query(subset) == (arm,)
        assert frame.mode("deformScale") == "mixed"
        assert hand.candidate("deformRotateX") is not None
        (rotation,) = arm.settings.connections
        assert rotation.source_plug() == _plug("driver.sx")
        assert (
            rotation.source_plug(skip_conversion=False)
            == _plug("armBody.deformRotateX").sourceWithConversion()
        )
        assert scan.call_count == 3
        assert {call.args[0] for call in scan.call_args_list} == {
            om.MObjectHandle(state.shape) for state in (hand, arm, frame)
        }
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_replacement_uses_separate_shape_summaries(
    inputs: ctrl_shp.DeformInputs,
) -> None:
    """退避までの直接接続と、同名で作り直した後の実配線を混同しない。"""
    cmds.createNode("bdCtrlShp_FocusBoundingBox", name="frame", parent="arm")
    cmds.connectAttr("driver.sx", "armBody.deformScaleX")
    cmds.connectAttr("driver.sy", "armBody.deformScaleY")
    with (
        patch.object(
            inspection, "_inspect", wraps=getattr(inspection, "_inspect")
        ) as scans,
        patch.object(
            _connections,
            "_direct_connections",
            wraps=getattr(_connections, "_direct_connections"),
        ) as links,
    ):
        query = ctrl_shp.ShapeQuery("arm", "arm")
        assert query.preview_shape(shape_type="Circle").would_change
        (summary,) = query.summaries
        body = summary.shape_for_role("main")
        box = summary.shape_for_role("focus")
        assert body and body.deformable and body.shape_type == "Cube"
        assert box and not box.deformable and box.shape_type is None
        assert query.deformation_for(box) is None
        saved = query.deformation_for(body)
        assert saved and len(saved.connections) == 2
        assert summary.to_state().deformable
        scans.assert_called_once()
        links.assert_called_once()

    # 新しい本体は別の接続元を優先し、失われたYだけを候補に残す
    old = om.MObjectHandle(body.m_obj)
    ctrl_shp.set_shape("arm", shape_type="Circle")
    cmds.disconnectAttr("driver.sy", "armBody.deformScaleY")
    cmds.connectAttr("other.sx", "armBody.deformScaleX", force=True)
    after = ctrl_shp.ShapeQuery("arm", "hand", "other").summaries
    new = after[0].shape_for_role("main")
    assert not old.isValid() and new and new.shape_type == "Circle"
    assert new.m_obj == _plug("armBody.deformScale").node()
    with pytest.raises(ValueError, match="再照会"):
        inputs.remember_restored_for_summaries(
            summary, settings={"|arm": saved}
        )
    cmds.flushUndo()
    with (
        patch.object(inspection, "_controller_path") as paths,
        patch.object(inspection, "_shape_children") as children,
        patch.object(
            deform_inputs,
            "read_deformation",
            wraps=getattr(deform_inputs, "read_deformation"),
        ) as read,
    ):
        inputs.remember_restored_for_summaries(
            *after, settings={"|arm": saved}
        )
        paths.assert_not_called()
        children.assert_not_called()
        read.assert_called_once()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    (current,) = inputs.states("arm")
    assert current.candidate("deformScaleX") is None
    assert current.candidate("deformScaleY") == saved.connections[1]
    assert current.settings.connections[0].source_plug() == _plug("other.sx")


def test_query_rechecks_output_lock_and_protection(
    inputs: ctrl_shp.DeformInputs,
) -> None:
    """外部接続後に両端対象・出力のみのロック判定と親単位の保護を区別する。"""
    cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", name="frame", parent="hand"
    )
    targets = ("arm", "hand")
    focus = ctrl_shp.DeformInputs(role="focus")
    query = ctrl_shp.ShapeQuery(*targets)
    assert query.preview_deformable(deformable=False).would_change
    assert not focus.states_for_query(query)[0].settings.connections

    # 本体だけの置換でも、削除を伴わない接続先のロックを見落とさない
    cmds.connectAttr("armBody.deformScale", "frame.deformScale")
    cmds.setAttr("frame.deformScale", lock=True)
    cmds.flushUndo()
    with pytest.raises(ValueError, match="ロック"):
        ctrl_shp.set_deformable(*targets, deformable=False)
    locked = ctrl_shp.ShapeQuery(*targets)
    both = locked.preview_shape(shape_type=None)
    assert both == ctrl_shp.preview_shape(*targets, shape_type=None)
    assert len(both.errors) == 2
    main = locked.preview_deformable(deformable=False)
    assert main == ctrl_shp.preview_deformable(*targets, deformable=False)
    assert [c.controller_name for c in main.errors] == ["arm"]
    assert focus.states_for_query(locked)[0].mode("deformScale") == "compound"
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 本体の追加属性で除外した親への出力を保護し、単独の枠削除は許可する
    cmds.setAttr("frame.deformScale", lock=False)
    cmds.addAttr("handBody", longName="keepMe", attributeType="bool")
    protected = ctrl_shp.ShapeQuery(*targets)
    assert protected.preview_focus(enabled=False).would_change
    main = protected.preview_deformable(deformable=False)
    assert main == ctrl_shp.preview_deformable(*targets, deformable=False)
    assert [c.controller_name for c in main.skipped] == ["hand"]
    assert [c.controller_name for c in main.errors] == ["arm"]
    assert inputs.states_for_query(protected) == inputs.states(*targets)


def test_logical_index_change(inputs: ctrl_shp.DeformInputs) -> None:
    """同じ属性の別の配列要素へつなぎ替え、同じ番号の再指定では履歴を作らない。"""
    cmds.addAttr("driver", longName="matrices", dataType="matrix", multi=True)
    dst = _plug("armBody.deformMatrix")
    inputs.connect(
        "arm", destination="deformMatrix", source="driver.matrices[0]"
    )
    cmds.flushUndo()
    for _ in range(2):
        inputs.set_sources(
            "arm", sources={"deformMatrix": _plug("driver.matrices[3]")}
        )
        assert dst.source().logicalIndex() == 3
    cmds.undo()
    assert dst.source().logicalIndex() == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert dst.source().logicalIndex() == 3


def test_batch_changes_and_undo(inputs: ctrl_shp.DeformInputs) -> None:
    """2親の複数成分に対する変換を含む上書きと明示消去を1回の履歴で戻す。"""
    inputs.connect(
        "arm", "hand", destination="deformRotate", source="driver.r"
    )
    inputs.set_mode("arm", "hand", group="deformRotate", mode="components")
    inputs.disconnect("arm", destination="deformRotateY")
    cmds.flushUndo()
    inputs.set_sources(
        "hand",
        "arm",
        sources={
            "deformRotateX": "other.scaleX",
            "deformRotateY": None,
            "deformRotateZ": _plug("other.scaleZ"),
        },
    )
    for state in inputs.states("hand", "arm"):
        x, z = state.settings.connections
        assert x.source_plug() == _plug("other.sx")
        assert z.source_plug() == _plug("other.sz")
        assert state.candidate("deformRotateY") is None
    assert len(cmds.ls(type="unitConversion")) == 4
    cmds.undo()
    assert not cmds.ls(type="unitConversion")
    assert inputs.candidate("arm", destination="deformRotateY")
    assert cmds.isConnected("driver.ry", "handBody.deformRotateY")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert inputs.candidate("arm", destination="deformRotateY") is None
    cmds.flushUndo()
    inputs.set_sources(
        "hand",
        "arm",
        sources={"deformRotateX": "other.sx", "deformRotateZ": "other.sz"},
    )
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_saved_modes_and_explicit_clear(inputs: ctrl_shp.DeformInputs) -> None:
    """保存済みの各成分を一度だけ復元し、親欄の消去後も変更済みの成分を保つ。"""
    inputs.connect("arm", destination="deformScale", source="driver.s")
    inputs.set_mode("arm", group="deformScale", mode="components")
    inputs.set_mode("arm", group="deformScale", mode="compound")
    inputs.set_sources(
        "arm", sources={"deformScaleX": "other.sx", "deformScaleY": "other.sy"}
    )
    inputs.set_mode("arm", group="deformScale", mode="compound")
    inputs.set_sources("arm", sources={"deformScale": None})
    assert not inputs.states("arm")[0].settings.connections
    inputs.set_mode("arm", group="deformScale", mode="components")
    for src, axis in (("other", "X"), ("other", "Y"), ("driver", "Z")):
        assert cmds.isConnected(
            src + ".scale" + axis, "armBody.deformScale" + axis
        )
    inputs.set_mode("arm", group="deformScale", mode="compound")
    assert not inputs.states("arm")[0].settings.connections


def test_reject_conflicts_and_locked_inputs(
    inputs: ctrl_shp.DeformInputs,
) -> None:
    """競合や変更対象のロックでは、他の入力にも変更を加えない。"""
    inputs.connect(
        "arm", "hand", destination="deformScaleY", source="driver.sy"
    )
    cmds.setAttr("handBody.deformScaleY", lock=True)
    cmds.flushUndo()
    with pytest.raises(ValueError):
        inputs.set_sources(
            "arm", sources={"deformScale": None, "deformScaleX": "other.sx"}
        )
    with pytest.raises(ValueError):
        inputs.set_sources(
            "arm",
            "hand",
            sources={"deformScaleX": "other.sx", "deformScaleY": None},
        )
    assert cmds.isConnected("driver.sy", "armBody.deformScaleY")
    assert not _plug("armBody.deformScaleX").isDestination
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_focus_and_source_loss(inputs: ctrl_shp.DeformInputs) -> None:
    """同じ親の本体とフォーカスを区別し、退避元が消失したら同名で再検索しない。"""
    cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", name="frame", parent="arm"
    )
    focus = ctrl_shp.DeformInputs(role="focus")
    focus.set_sources("arm", sources={"deformMatrix": "driver.worldMatrix[0]"})
    assert not inputs.states("arm")[0].settings.connections
    focus.disconnect("arm", destination="deformMatrix")
    (state,) = focus.states("arm", "hand")
    assert state.shape == _plug("frame.deformMatrix").node()
    link = state.candidate("deformMatrix")
    assert link is not None
    assert link.source_plug() == _plug("driver.worldMatrix[0]")
    cmds.delete("driver")
    cmds.createNode("transform", name="driver")
    assert link.source_plug() is None
