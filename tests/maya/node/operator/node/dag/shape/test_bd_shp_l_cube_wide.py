"""標準 Cube の Wide の静的属性、境界、保存と更新を確認する。"""

from itertools import product
import math

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from test_bd_shp_l_cube_fin import (
    AFFINE,
    NODE_TYPES,
    _bounds,
    _create,
    _fn,
    fin_scene,
)

pytestmark = pytest.mark.maya


@pytest.mark.parametrize("node_type", NODE_TYPES)
def test_wide_static_attributes_and_distance_units(node_type):
    """既定値・入力制約と、表示単位を変えたときの cm 換算を確認する。"""
    _, shape = _create(node_type)
    _, source = _create(node_type)
    for name, short, kind, default in (
        ("wide", "wd", "bool", False),
        ("wideWidth", "ww", "doubleLinear", 0.05),
    ):
        plug = f"{shape}.{name}"
        assert cmds.attributeQuery(name, node=shape, shortName=True) == short
        assert cmds.getAttr(plug, type=True) == kind
        assert cmds.getAttr(f"{shape}.{short}") == pytest.approx(default)
        assert cmds.getAttr(plug, channelBox=True)
        assert not cmds.getAttr(plug, keyable=True)
        assert not cmds.attributeQuery(name, node=shape, connectable=True)
        for flag in ("readable", "writable", "storable"):
            assert cmds.attributeQuery(name, node=shape, **{flag: True})
        with pytest.raises(RuntimeError):
            cmds.connectAttr(f"{source}.{short}", plug)
        assert cmds.setKeyframe(shape, attribute=name, time=1) == 0

    assert cmds.attributeQuery("ww", node=shape, minimum=True) == [0.0]
    assert not cmds.attributeQuery("ww", node=shape, maxExists=True)
    assert not cmds.attributeQuery(
        "shapeWideTemplate", node=shape, exists=True
    )
    cmds.currentUnit(linear="mm")
    assert cmds.getAttr(f"{shape}.ww") == pytest.approx(0.5)
    cmds.setAttr(f"{shape}.ww", 2.5)
    physical = _fn(shape).findPlug("wideWidth", False).asMDistance()
    assert physical.asCentimeters() == pytest.approx(0.25)


@pytest.mark.parametrize("node_type", NODE_TYPES)
def test_wide_preserves_outer_corners_under_signed_axes_and_affine(node_type):
    """内枠が消える幅でも、符号付き軸と変形行列を通した外枠の境界を保つ。"""
    _, shape = _create(node_type)
    cmds.setAttr(f"{shape}.a1", 1)
    cmds.setAttr(f"{shape}.a2", 4)
    limits = ((-1, 3), (-0.25, 1.25), (-2.5, 0.5))
    for axis, (minus, plus) in enumerate(limits, 1):
        cmds.setAttr(f"{shape}.fo{axis}n", -minus)
        cmds.setAttr(f"{shape}.fo{axis}p", plus)
    cmds.setAttr(f"{shape}.shapeTranslate", 2.0, 0.5, -1.0, type="double3")
    matrix = AFFINE if node_type == NODE_TYPES[1] else om.MMatrix()
    if node_type == NODE_TYPES[1]:
        cmds.setAttr(f"{shape}.dm", *matrix, type="matrix")
    expected = om.MBoundingBox()
    for x, y, z in product(*limits):
        # 第1軸は -X、第2軸は +Z、外積の第3軸は +Y。
        expected.expand(om.MPoint(2 - x, 0.5 + z, -1 + y) * matrix)
    for enabled, width in (
        (False, 0.2),
        (True, 0.2),
        (True, 8),
        (True, 0),
        (False, 1),
    ):
        cmds.setAttr(f"{shape}.wd", enabled)
        cmds.setAttr(f"{shape}.ww", width)
        assert _bounds(shape) == pytest.approx(
            (*tuple(expected.min)[:3], *tuple(expected.max)[:3]), abs=1e-8
        )


@pytest.mark.parametrize("node_type", NODE_TYPES)
def test_wide_with_part_fin_and_offset_updates_after_reload(
    node_type, tmp_path
):
    """Wide と各補助線を併用したシーンを再読込し、Part の編集と Undo を確かめる。"""
    _, shape = _create(node_type)
    for name, value in (
        ("wd", True),
        ("ww", 0.2),
        ("pt", True),
        ("psh", 6),
        ("po", 0.5),
        ("fn", True),
        ("gl", True),
        ("ol", True),
        ("stx", 2.0),
    ):
        cmds.setAttr(f"{shape}.{name}", value)
    # OffsetLine 始点は原点、Part の先は 2 + 0.5 + 0.5 + 0.05、Fin の先は y=1。
    expected = (0, -0.5, -0.5, 3.05, 1, 0.5)
    assert _bounds(shape) == pytest.approx(expected)
    path = str(tmp_path / "wide.ma")
    cmds.file(rename=path)
    cmds.file(save=True, type="mayaAscii", force=True)
    cmds.file(path, open=True, force=True)
    assert cmds.getAttr(f"{shape}.wd")
    assert cmds.getAttr(f"{shape}.ww") == pytest.approx(0.2)
    assert _bounds(shape) == pytest.approx(expected)
    cmds.setAttr(f"{shape}.pt", False)
    assert _bounds(shape)[3] == pytest.approx(2.5)
    cmds.undo()
    assert _bounds(shape) == pytest.approx(expected)


@pytest.mark.parametrize("node_type", NODE_TYPES)
def test_folded_and_collapsed_wide_faces_have_finite_bounds(node_type):
    """面の縮退・反転で境界に無限大や NaN が入らないことを確認する。"""
    _, shape = _create(node_type)
    for name, value in (
        ("wd", True),
        ("ww", 0.2),
        ("pt", True),
        ("fs1p2", 0),
        ("fs3n1", -1),
    ):
        cmds.setAttr(f"{shape}.{name}", value)
    for side in (1.0, 0.0, -1.0):
        cmds.setAttr(f"{shape}.fo2p", side)
        cmds.setAttr(f"{shape}.fo2n", side)
        box = _bounds(shape)
        assert all(math.isfinite(value) for value in box)
        assert all(low <= high for low, high in zip(box[:3], box[3:]))
