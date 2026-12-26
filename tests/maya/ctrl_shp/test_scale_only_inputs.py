# coding: utf-8
"""軸カラーの変形版で、Scale だけを持つ本体と全入力を持つフォーカスを検証する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _create(parent: str, shape_type: str) -> None:
    """本体とフォーカスの両方を変形版で作成する。"""
    cmds.createNode("transform", name=parent)
    cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox",
        name=parent + "Focus",
        parent=parent,
    )
    cmds.createNode(
        "bdCtrlShp_Deformable" + shape_type,
        name=parent + "Body",
        parent=parent,
    )


@pytest.mark.parametrize(
    "shape_type",
    (
        ctrl_shp.names.COLOR_CUBE,
        ctrl_shp.names.COLOR_CORNER_CUBE,
        ctrl_shp.names.COLOR_CROSS_LINE3_AXIS,
        ctrl_shp.names.COLOR_SPHERE,
    ),
)
def test_scale_only_inputs(bd_util_nodes: str, shape_type: str) -> None:
    """軸カラー4種の Scale 入力は一括・成分別・再接続・初期化を行える。"""
    _create("arm", shape_type)
    cmds.createNode("transform", name="driver")
    main = ctrl_shp.DeformInputs()
    cmds.flushUndo()

    # 対応していない入力は新しい候補も操作履歴も作らない
    main.set_type("arm", deform_type=3)
    main.set_mode("arm", group="deformRotate", mode="components")
    main.connect("arm", destination="deformMatrix", source="driver.matrix")
    main.reset("arm", destination="deformQuat")
    assert main.mode("arm", group="deformRotate") is None
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 既定の一括接続から成分別に変換し、一部だけ切断する
    main.connect("arm", destination="deformScale", source="driver.scale")
    main.set_mode("arm", group="deformScale", mode="components")
    main.disconnect("arm", destination="deformScaleX")
    (state,) = main.states("arm")
    assert state.scale_only and state.settings.deform_type == 1
    assert state.mode("deformScale") == "components"
    assert state.candidate("deformScaleX") is not None
    assert main.states_for_query(ctrl_shp.ShapeQuery("arm")) == (state,)
    main.reconnect("arm", destination="deformScaleX")
    assert cmds.isConnected("driver.scaleX", "armBody.deformScaleX")
    main.reset("arm")
    assert main.states("arm")[0].settings == ctrl_shp.DeformationSettings(1)
    assert cmds.getAttr("armBody.deformScaleX") == 1.0
    cmds.undo()
    assert cmds.isConnected("driver.scaleX", "armBody.deformScaleX")
    cmds.redo()
    assert not cmds.isConnected("driver.scaleX", "armBody.deformScaleX")


def test_mixed_edit_and_restore(bd_util_nodes: str) -> None:
    """全入力と Scale 専用を混在させ、各本体が持つ入力だけを編集する。"""
    _create("arm", "ColorCube")
    _create("hand", "Cube")
    cmds.createNode("transform", name="driver")
    main = ctrl_shp.DeformInputs()
    targets = ("arm", "hand")
    main.set_type(*targets, deform_type=1)
    main.set_sources(
        *targets,
        sources={
            "deformMatrix": "driver.matrix",
            "deformScale": "driver.scale",
            "deformRotateOrder": "driver",
            "deformQuatX": None,
        },
    )
    states = main.states_for_query(ctrl_shp.ShapeQuery(*targets))
    assert states == main.states(*targets)
    color, cube = states
    assert color.scale_only and not cube.scale_only
    assert color.settings == cube.settings.for_scale()
    assert len(cube.settings.connections) == 3
    main.set_type(*targets, deform_type=3)
    saved = main.states("hand")[0].settings
    assert saved.deform_type == 3

    # 復元対象に他の入力が含まれていても Scale だけを照合する
    main.reset(*targets)
    settings = {"|arm": saved, "|hand": saved}
    main.remember_restored(*targets, settings=settings)
    assert main.candidate("arm", destination="deformMatrix") is None
    assert main.candidate("arm", destination="deformScale") is not None
    main.restore(*targets, settings=settings)
    assert main.states("arm")[0].settings == color.settings
    assert main.states("hand")[0].settings == saved
    cmds.undo()
    assert all(not s.settings.connections for s in main.states(*targets))
    cmds.redo()
    assert main.states("hand")[0].settings == saved

    # 軸カラーで行った切断・配線変更を、退避時のタイプと他の入力へ合成する
    main.reset("arm")
    empty = saved.with_scale_from(main.states("arm")[0].settings)
    assert len(empty.connections) == 2
    main.connect("arm", destination="deformScaleY", source="driver.scaleX")
    merged = saved.with_scale_from(main.states("arm")[0].settings)
    assert merged.deform_type == 3
    assert [link.destination for link in merged.connections] == [
        "deformMatrix",
        "deformScaleY",
        "deformRotateOrder",
    ]
    assert merged.for_scale() == main.states("arm")[0].settings


def test_scale_only_copy_and_hidden_candidates(bd_util_nodes: str) -> None:
    """置換前の候補は本体に残し、フォーカスへは Scale の記録だけを渡す。"""
    _create("arm", "Cube")
    _create("hand", "Cube")
    cmds.createNode("transform", name="driver")
    main = ctrl_shp.DeformInputs()
    focus = ctrl_shp.DeformInputs(role="focus")
    targets = ("arm", "hand")
    main.set_type(*targets, deform_type=3)
    main.set_sources(
        *targets,
        sources={
            "deformMatrix": "driver.matrix",
            "deformScale": "driver.scale",
        },
    )
    main.disconnect(*targets, destination="deformMatrix")
    main.set_mode(*targets, group="deformScale", mode="components")
    main.disconnect(*targets, destination="deformScaleX")
    ctrl_shp.set_shape("arm", shape_type=ctrl_shp.names.COLOR_CUBE)
    main.reconnect(*targets, destination="deformMatrix")
    assert main.candidate("arm", destination="deformMatrix") is None
    assert cmds.isConnected("driver.matrix", "handBody.deformMatrix")
    focus.connect(*targets, destination="deformMatrix", source="driver.matrix")
    before = focus.states(*targets)

    # Scale 専用の本体でもフォーカス自身は全タイプを選択できる
    focus.copy_from_main(*targets, source=main)
    query = ctrl_shp.ShapeQuery(*targets)
    arm, hand = focus.states_for_query(query)
    assert not arm.scale_only and not hand.scale_only
    assert arm.settings == main.states("arm")[0].settings
    assert hand.settings == main.states("hand")[0].settings
    assert arm.candidate("deformMatrix") is None
    assert arm.candidate("deformScaleX") is not None
    assert arm.mode("deformScale") == "components"
    cmds.undo()
    assert focus.states(*targets) == before
    cmds.redo()
    assert focus.states(*targets) == (arm, hand)
    focus.set_type("arm", deform_type=0)
    assert cmds.getAttr("armFocus.deformType") == 0

    # 退避した候補を持つ入力は、軸カラーで初期化しても消さない
    main.reset("arm")
    ctrl_shp.set_shape("arm", shape_type=ctrl_shp.names.CUBE)
    assert main.candidate("arm", destination="deformMatrix") is not None
    main.reconnect("arm", destination="deformMatrix")
    assert cmds.isConnected("driver.matrix", "armBody.deformMatrix")
