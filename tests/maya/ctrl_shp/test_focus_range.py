# coding: utf-8
"""変形前の範囲取得、フォーカスの軸への変換と一括編集の履歴を検証する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


@pytest.fixture
def parents(bd_util_nodes):
    """静的な形状が等しく、変形と親の変換が異なる二つの本体を用意する。"""
    names = ("arm", "hand")
    for name in (*names, "driver"):
        cmds.createNode("transform", name=name, skipSelect=True)
    ctrl_shp.set_shape(*names, shape_type="Cube")
    ctrl_shp.set_deformable("arm", deformable=True)
    ctrl_shp.set_values(
        *names,
        values={
            "offset1N": 1,
            "offset1P": 5,
            "offset2P": 4,
            "offset2N": -2,
            "offset3P": -3,
            "offset3N": 7,
        },
    )
    cmds.setAttr("arm.tx", 40)
    cmds.setAttr("driver.sx", 0)
    cmds.connectAttr("driver.matrix", "armBDMainShape.deformMatrix")
    return names


def _limits(bounds):
    """比較用に最小点と最大点を XYZ 順に並べる。"""
    return tuple(
        point[i] for point in (bounds.min, bounds.max) for i in range(3)
    )


def _local_box(shape):
    """親による変換を含めず、Maya が実際に返すローカル境界を読む。"""
    selection = om.MSelectionList()
    selection.add(shape)
    return _limits(om.MFnDagNode(selection.getDagPath(0)).boundingBox)


@pytest.mark.parametrize("style", [0, 1])
def test_base_bounds_without_focus(parents, style):
    """描画形式、静的な回転と位置を含み、逆変換できない変形も除く。"""
    ctrl_shp.set_values(
        *parents,
        values={"drawStyle": style, "geoOffsetX": 3.25, "geoRotateZ": 30.0},
    )
    expected = _local_box("handBDMainShape")
    assert _local_box("armBDMainShape") != pytest.approx(expected)
    cmds.select("driver")
    cmds.flushUndo()
    for parent in parents:
        assert _limits(ctrl_shp.base_bounds(parent)) == pytest.approx(expected)
    assert cmds.ls(selection=True) == ["driver"]
    assert cmds.isConnected("driver.matrix", "armBDMainShape.deformMatrix")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize(
    "mode,expected",
    [
        ("shape", (-1, 2, -7, 5, 4, -3)),
        ("center", (-3, -1, -2, 3, 1, 2)),
        ("contain", (-5, -4, -7, 5, 4, 7)),
    ],
)
def test_signed_axes_and_history(parents, mode, expected):
    """負軸・重複軸を維持し、距離の表示単位に依存せず全親を一度で戻せる。"""
    ctrl_shp.set_focus(*parents, enabled=True)
    ctrl_shp.set_deformable("hand", role="focus", deformable=True)
    ctrl_shp.set_values(
        "arm", role="focus", values={"axis1": 3, "axis2": 2, "showShape": True}
    )
    ctrl_shp.set_values("hand", role="focus", values={"axis1": 5, "axis2": 0})
    unit = cmds.currentUnit(query=True, linear=True)
    try:
        cmds.currentUnit(linear="m")
        before = ctrl_shp.capture_settings(*parents)
        cmds.flushUndo()
        result = ctrl_shp.fit_focus(*parents, "arm", mode=mode)
        assert len(result.changed) == 12 and not result.skipped
        for parent in parents:
            assert _local_box(parent + "BDFocusBBShape") == pytest.approx(
                expected
            )
        after = ctrl_shp.capture_settings(*parents)
        assert cmds.getAttr("armBDFocusBBShape.showShape")
        assert cmds.getAttr("armBDFocusBBShape.axis2") == 2
        assert cmds.getAttr("handBDFocusBBShape.axis1") == 5
        assert len(ctrl_shp.fit_focus(*parents, mode=mode).unchanged) == 12
        cmds.undo()
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)
        assert ctrl_shp.capture_settings(*parents) == before
        cmds.redo()
        assert ctrl_shp.capture_settings(*parents) == after
    finally:
        cmds.currentUnit(linear=unit)


def test_protected_and_missing_ranges(parents):
    """1端でも変更できない親や対象のない親だけを除き、作成や部分適用をしない。"""
    ctrl_shp.set_focus(*parents, enabled=True)
    cmds.setAttr("armBDFocusBBShape.offset2N", lock=True)
    before = ctrl_shp.capture_settings("arm")
    result = ctrl_shp.fit_focus(*parents, "driver")
    assert ctrl_shp.capture_settings("arm") == before
    assert len(result.skipped) == 12 and all(x.reason for x in result.skipped)
    assert {x.controller_name for x in result.changed} == {"hand"}
    cmds.setAttr("armBDFocusBBShape.offset2N", lock=False)
    cmds.lockNode("armBDFocusBBShape", lock=True)
    ctrl_shp.set_focus("hand", enabled=False)
    cmds.flushUndo()
    assert len(ctrl_shp.fit_focus(*parents).skipped) == 12
    assert not ctrl_shp.focus_bounding_box("hand")
    with pytest.raises(ValueError, match="本体"):
        ctrl_shp.base_bounds("driver")
    with pytest.raises(ValueError, match="未定義"):
        ctrl_shp.fit_focus("arm", mode="invalid")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
