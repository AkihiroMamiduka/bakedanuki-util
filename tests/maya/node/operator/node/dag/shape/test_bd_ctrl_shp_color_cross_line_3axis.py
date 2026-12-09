# coding: utf-8
from __future__ import annotations

import pytest

from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_ColorCrossLine3Axis", "geometry", 0x00142733),
    ("bdCtrlShp_DeformableColorCrossLine3Axis", "subscene", 0x00142734),
)
_OFFSETS = tuple(f"offset{axis}{sign}" for axis in "123" for sign in "PN")
_STOCK = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def color_cross_line_3axis(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, override, type_id = request.param
    return maya_cmds.createNode(node_type), node_type, override, type_id


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_color_cross_line_3axis_schema_and_stock_bounds(
    maya_cmds, maya_om, color_cross_line_3axis
):
    c = maya_cmds
    node, node_type, override, type_id = color_cross_line_3axis
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert c.getAttr(f"{node}.axis1") == 0
    assert c.getAttr(f"{node}.axis2") == 2
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    for name in (
        "scale1P2",
        "scale3N2",
        "geoRotate",
        "axisRotate",
        "cornerWidth",
        "deformMatrix",
        "deformType",
    ):
        assert not c.attributeQuery(name, node=node, exists=True)
    for name in (
        "deformScale",
        "deformScaleX",
        "deformScaleY",
        "deformScaleZ",
    ):
        assert c.attributeQuery(name, node=node, exists=True) == (
            override == "subscene"
        )
    for name in _OFFSETS:
        plug = f"{node}.{name}"
        assert c.attributeQuery(name, node=node, shortName=True) == name
        assert not c.attributeQuery(name, node=node, connectable=True)
        assert c.getAttr(plug, channelBox=True)
        assert c.getAttr(plug, type=True) == "doubleLinear"
        assert c.getAttr(plug) == pytest.approx(
            maya_om.MDistance.internalToUI(0.5)
        )
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


def test_color_cross_line_3axis_offsets_stay_on_xyz_when_attachment_axes_change(
    maya_cmds, maya_om, color_cross_line_3axis
):
    c = maya_cmds
    node, *_ = color_cross_line_3axis
    _set_distances(
        c,
        maya_om,
        node,
        offset1P=1.1,
        offset1N=0.7,
        offset2P=0.9,
        offset2N=0.3,
        offset3P=0.4,
        offset3N=1.3,
    )
    expected = (-0.7, -0.3, -1.3, 1.1, 0.9, 0.4)
    assert _bounds(maya_om, node) == pytest.approx(expected)
    c.setAttr(f"{node}.axis1", 4)
    c.setAttr(f"{node}.axis2", 0)
    c.setAttr(f"{node}.axisSwap", True)
    assert _bounds(maya_om, node) == pytest.approx(expected)


def test_color_cross_line_3axis_static_axis_and_geo_scaling(
    maya_cmds, maya_om, color_cross_line_3axis
):
    c = maya_cmds
    node, *_ = color_cross_line_3axis
    c.setAttr(f"{node}.axis1", 4)  # +Z
    _set_distances(c, maya_om, node, axisOffset1=0.25, geoOffsetY=0.1)
    c.setAttr(f"{node}.axisScale1", -2)
    c.setAttr(f"{node}.geoScaleX", 3)
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.5, -0.4, -0.75, 1.5, 0.6, 1.25)
    )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_color_cross_line_3axis_wide_bounds_and_zero_fallback(
    maya_cmds, maya_om, color_cross_line_3axis, style
):
    c = maya_cmds
    node, *_ = color_cross_line_3axis
    c.setAttr(f"{node}.drawStyle", style)
    _set_distances(
        c, maya_om, node, offset2P=0.03, offset2N=0.04, wideWidth=0.4
    )
    narrow = (-0.5, -0.04, -0.5, 0.5, 0.03, 0.5)
    assert _bounds(maya_om, node) == pytest.approx(narrow)
    c.setAttr(f"{node}.wide", True)
    widened = (-0.5, -0.205, -0.5, 0.5, 0.195, 0.5)
    assert _bounds(maya_om, node) == pytest.approx(widened)
    c.setAttr(f"{node}.transparency", 1)
    assert _bounds(maya_om, node) == pytest.approx(widened)
    c.setAttr(f"{node}.transparency", 0)
    c.setAttr(f"{node}.wideWidth", 0)
    assert _bounds(maya_om, node) == pytest.approx(narrow)


def test_color_cross_line_3axis_part_follows_axis_swap_and_all_six_ends(
    maya_cmds, maya_om, color_cross_line_3axis
):
    c = maya_cmds
    node, *_ = color_cross_line_3axis
    _set_distances(c, maya_om, node, partOffset=0.2)
    c.setAttr(f"{node}.part", True)
    at_end = _bounds(maya_om, node)
    assert at_end[3] > 0.5
    assert (*at_end[:3], *at_end[4:]) == pytest.approx(
        (-0.5, -0.5, -0.5, 0.5, 0.5)
    )
    c.setAttr(f"{node}.axisSwap", True)
    swapped = _bounds(maya_om, node)
    assert swapped[4] > 0.5
    assert (*swapped[:4], swapped[5]) == pytest.approx(
        (-0.5, -0.5, -0.5, 0.5, 0.5)
    )
    c.setAttr(f"{node}.partType", 1)
    at_ends = _bounds(maya_om, node)
    assert all(
        low < -0.5 and high > 0.5
        for low, high in zip(at_ends[:3], at_ends[3:])
    )


def test_deformable_color_cross_line_3axis_signed_scale_keeps_scaled_bounds(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode("bdCtrlShp_DeformableColorCrossLine3Axis")
    _set_distances(c, maya_om, node, offset1P=0.8, offset1N=0.25, offset2N=0.7)
    driver = c.createNode("transform", name="colorCrossLine3AxisDriver")
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0)
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.6, -0.35, 0, 0.5, 0.25, 0)
    )
