# coding: utf-8
"""本体とフォーカスの置換、配線保護、変形前の範囲取得を組み合わせる。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _create_pairs(*parents):
    """変形版の本体とフォーカスを揃え、共通の接続元を用意する。"""
    for name in (*parents, "driver"):
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape(*parents, shape_type="Cube", deformable=True)
    ctrl_shp.set_focus(*parents, enabled=True)
    ctrl_shp.set_deformable(*parents, role="focus", deformable=True)


@pytest.mark.parametrize("role", ["main", "focus"])
def test_shared_input_survives_partial_replacement(bd_util_nodes, role):
    """同じ出力を追加属性と変形入力で共有し、保護対象以外を往復置換する。"""
    parents = ("arm", "elbow", "hand")
    _create_pairs(*parents)
    inputs = ctrl_shp.DeformInputs(role=role)
    inputs.set_type(*parents, deform_type=1)
    inputs.connect(*parents, destination="deformScaleX", source="driver.sx")
    suffix = "BDMainShape" if role == "main" else "BDFocusBBShape"
    left, kept, right = (parent + suffix for parent in parents)
    cmds.addAttr(kept, longName="rigWeight", attributeType="double")
    cmds.connectAttr("driver.sx", kept + ".rigWeight")
    cmds.connectAttr(left + ".visibility", right + ".visibility")
    before = ctrl_shp.capture_settings(*parents)
    saved = {item.controller_path: getattr(item, role) for item in before}
    original = cmds.ls(kept, uuid=True)
    cmds.flushUndo()

    def check_state(expected):
        """設定に含まれない保護対象の実体と配線も各段階で照合する。"""
        assert ctrl_shp.capture_settings(*parents) == expected
        assert cmds.ls(kept, uuid=True) == original
        for plug in ("rigWeight", "deformScaleX"):
            assert cmds.isConnected("driver.sx", f"{kept}.{plug}")
        assert cmds.isConnected(left + ".visibility", right + ".visibility")

    ctrl_shp.set_deformable(*parents, role=role, deformable=False)
    regular = ctrl_shp.capture_settings(*parents)
    variants = [getattr(item, role).deformable for item in regular]
    assert variants == [False, True, False]
    check_state(regular)
    ctrl_shp.set_deformable(
        *parents, role=role, deformable=True, settings=saved
    )
    check_state(before)

    # 往復の各操作が独立した1件の履歴であることを確認する
    cmds.undo()
    check_state(regular)
    cmds.undo()
    check_state(before)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    check_state(regular)
    cmds.redo()
    check_state(before)


@pytest.mark.parametrize(
    "mode,expected",
    [("shape", (-3, 9)), ("center", (1, 13)), ("contain", (-3, 17))],
)
def test_fit_after_copy_applies_matrix_once(bd_util_nodes, mode, expected):
    """コピー後の範囲取得で、負の倍率と平行移動を一度だけ適用する。"""
    _create_pairs("arm")
    ctrl_shp.set_values("arm", values={"offset1N": 1, "offset1P": 5})
    cmds.setAttr("driver.sx", -2)
    cmds.setAttr("driver.tx", 7)
    main = ctrl_shp.DeformInputs()
    focus = ctrl_shp.DeformInputs(role="focus")
    main.connect("arm", destination="deformMatrix", source="driver.matrix")
    focus.copy_from_main("arm", source=main)

    # 変形前の X 範囲は順に [-1, 5]、[-3, 3]、[-5, 5]。実際の境界で照合する
    result = ctrl_shp.fit_focus("arm", mode=mode)
    assert result.changed and not result.skipped
    box = ctrl_shp.focus_bounding_box("arm")
    assert box is not None
    bounds = om.MFnDagNode(box.m_obj).boundingBox
    assert (bounds.min.x, bounds.max.x) == pytest.approx(expected)
    assert cmds.isConnected("driver.matrix", "armBDFocusBBShape.deformMatrix")
