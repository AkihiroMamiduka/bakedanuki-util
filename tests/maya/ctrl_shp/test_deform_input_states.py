# coding: utf-8
"""変形入力の一括照会、複数欄の指定と Undo による候補の復元を検証する。"""

from unittest.mock import patch

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp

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
