# coding: utf-8
"""本体から同じ親のフォーカスへの変形設定のコピーを確認する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


@pytest.fixture
def inputs(bd_util_nodes):
    """変形版の組がある親を2つ用意し、本体とフォーカスの編集を分ける。"""
    for name in ("arm", "hand"):
        cmds.createNode("transform", name=name)
        cmds.createNode(
            "bdCtrlShp_DeformableFocusBoundingBox",
            name=name + "Frame",
            parent=name,
        )
        cmds.createNode(
            "bdCtrlShp_DeformableCube", name=name + "Body", parent=name
        )
    cmds.createNode("transform", name="driver")
    cmds.createNode("transform", name="other")
    cmds.setAttr("driver.scale", 2.0, 3.0, 4.0)
    return ctrl_shp.DeformInputs(), ctrl_shp.DeformInputs(role="focus")


def test_copy_all_types_per_parent_and_undo(inputs):
    """各親の変換経路、配列番号、未使用タイプを保ち、全件で履歴を1つにする。"""
    main, focus = inputs
    cmds.createNode("multMatrix", name="mat")
    cmds.connectAttr("driver.worldMatrix[0]", "mat.matrixIn[7]")
    cmds.connectAttr("mat.matrixIn[7]", "armBody.deformMatrix")
    main.set_sources(
        "arm",
        sources={
            "deformScale": "driver.scale",
            "deformRotateX": "driver.scaleX",
            "deformRotateOrder": "driver",
        },
    )
    main.set_type("arm", deform_type=1)
    main.connect("hand", destination="deformScaleZ", source="other.scaleY")
    main.set_type("hand", deform_type=3)
    focus.connect("arm", destination="deformScaleX", source="other.scaleX")
    cmds.setAttr("armBody.deformQuatW", 0.25)
    cmds.setAttr("armFrame.deformQuatW", 0.5)
    cmds.setAttr("armFrame.offset1P", 5.0)
    cmds.setAttr("armFrame.showShape", False)
    cmds.select("other", "driver")
    before = ctrl_shp.capture_settings("arm", "hand")
    cmds.flushUndo()

    focus.copy_from_main("arm", "hand", "|arm", source=main)
    copied = ctrl_shp.capture_settings("arm", "hand")
    for old, new in zip(before, copied):
        assert new.main == old.main
        assert new.focus.values == old.focus.values
        assert new.focus.deformation == new.main.deformation
    assert cmds.isConnected("mat.matrixIn[7]", "armFrame.deformMatrix")
    assert cmds.getAttr("armFrame.deformQuatW") == 1.0
    assert cmds.getAttr("armBody.deformQuatW") == 0.25
    assert len(cmds.ls(type="unitConversion")) == 1
    assert cmds.ls(selection=True) == ["other", "driver"]

    # 同じ状態への再コピーは余分な履歴を作らない
    focus.copy_from_main("arm", "hand", source=main)
    cmds.undo()
    assert ctrl_shp.capture_settings("arm", "hand") == before
    assert cmds.getAttr("armFrame.deformQuatW") == 0.5
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert ctrl_shp.capture_settings("arm", "hand") == copied


def test_copy_modes_candidates_and_saved_connections(inputs):
    """未接続の方式と切断候補も複製し、別方式の復元はコピー後に独立させる。"""
    main, focus = inputs
    main.connect("arm", destination="deformScale", source="driver.scale")
    main.set_mode("arm", group="deformScale", mode="components")
    main.disconnect("arm", destination="deformScaleY")
    main.set_mode("hand", group="deformQuat", mode="components")
    focus.connect("arm", destination="deformScaleY", source="other.scaleX")
    focus.disconnect("arm", destination="deformScaleY")
    cmds.flushUndo()

    focus.copy_from_main("arm", "hand", source=main)
    assert focus.mode("hand", group="deformQuat") == "components"
    assert (
        focus.candidate("arm", destination="deformScaleY").source_name
        == "driver"
    )
    cmds.undo()
    assert focus.mode("hand", group="deformQuat") == "compound"
    assert (
        focus.candidate("arm", destination="deformScaleY").source_name
        == "other"
    )
    cmds.redo()
    assert focus.mode("hand", group="deformQuat") == "components"

    main.reset("arm")
    focus.set_mode("arm", group="deformScale", mode="compound")
    assert cmds.isConnected("driver.scale", "armFrame.deformScale")
    focus.set_mode("arm", group="deformScale", mode="components")
    assert not cmds.connectionInfo("armFrame.deformScaleY", isDestination=True)
    focus.reconnect("arm", destination="deformScaleY")
    assert cmds.isConnected("driver.scaleY", "armFrame.deformScaleY")
    assert not main.states("arm")[0].settings.connections


def test_copy_ignores_missing_or_regular_shapes(inputs):
    """対象外の親は飛ばし、シーン変更のない方式のコピーは履歴に残さない。"""
    main, focus = inputs
    main.set_mode("arm", "hand", group="deformScale", mode="components")
    ctrl_shp.set_deformable("hand", deformable=False)
    cmds.createNode("transform", name="otherArm")
    cmds.createNode("bdCtrlShp_DeformableCube", parent="otherArm")
    cmds.flushUndo()
    focus.copy_from_main(source=main)
    focus.copy_from_main("hand", "otherArm", "arm", "driver", source=main)
    assert focus.mode("arm", group="deformScale") == "components"
    assert focus.mode("hand", group="deformScale") == "compound"
    assert focus.mode("otherArm", group="deformScale") is None
    with pytest.raises(ValueError):
        focus.copy_from_main("arm", source=focus)
    with pytest.raises(ValueError):
        main.copy_from_main("arm", source=main)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize(
    "problem", ["handBody", "handFrame", "lock", "cycle", "cross"]
)
def test_copy_rejects_conflicts_before_edit(inputs, problem):
    """後続の混在、ロック、間接的な循環を検出した場合も全件を維持する。"""
    main, focus = inputs
    main.set_type("arm", "hand", deform_type=1)
    main.set_mode("arm", group="deformQuat", mode="components")
    if problem == "lock":
        cmds.setAttr("handFrame.deformType", lock=True)
    elif problem in ("cycle", "cross"):
        cmds.createNode("multiplyDivide", name="convert")
        upstream = "handFrame" if problem == "cycle" else "armFrame"
        cmds.connectAttr(f"{upstream}.deformScaleX", "convert.input1X")
        cmds.connectAttr("convert.outputX", "handBody.deformScaleX")
        if problem == "cross":
            cmds.connectAttr("handFrame.deformScaleX", "armBody.deformScaleX")
    else:
        cmds.connectAttr("driver.scale", f"{problem}.deformScale")
        cmds.connectAttr("other.scaleY", f"{problem}.deformScaleY")
    before = ctrl_shp.capture_settings("arm", "hand")
    cmds.flushUndo()
    with pytest.raises(ValueError):
        focus.copy_from_main("arm", "hand", source=main)
    assert ctrl_shp.capture_settings("arm", "hand") == before
    assert focus.mode("arm", group="deformQuat") == "compound"
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
