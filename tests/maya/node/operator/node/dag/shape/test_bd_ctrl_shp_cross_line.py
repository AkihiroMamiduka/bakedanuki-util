# coding: utf-8
from __future__ import annotations

import pytest

from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_CrossLine", "geometry", 0x0014272D),
    ("bdCtrlShp_DeformableCrossLine", "subscene", 0x0014272E),
)
_OFFSETS = {
    "offset1P": 0.5,
    "offset1N": 0.5,
    "offset2": 0.0,
    "offset3P": 0.5,
    "offset3N": 0.5,
}
_STOCK_BOUNDS = (-0.5, 0, -0.5, 0.5, 0, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def cross_line(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, override, type_id = request.param
    node = maya_cmds.createNode(node_type)
    return node, node_type, override, type_id


def test_cross_line_schema_and_stock_bounds(maya_cmds, maya_om, cross_line):
    node, node_type, override, type_id = cross_line
    assert maya_cmds.nodeType(node) == node_type
    assert f"drawdb/{override}/{node_type}" in maya_cmds.getClassification(
        node_type
    )
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert maya_cmds.getAttr(f"{node}.axis1") == 0
    assert maya_cmds.getAttr(f"{node}.axis2") == 2
    assert maya_cmds.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert maya_cmds.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert maya_cmds.attributeQuery(
        "deformMatrix", node=node, exists=True
    ) == (override == "subscene")
    distance = maya_om.MDistance.internalToUI
    for name, value in _OFFSETS.items():
        plug = f"{node}.{name}"
        assert maya_cmds.getAttr(plug, type=True) == "doubleLinear"
        assert maya_cmds.getAttr(plug) == pytest.approx(distance(value))
        assert (
            maya_cmds.attributeQuery(name, node=node, shortName=True) == name
        )
        assert not maya_cmds.attributeQuery(name, node=node, connectable=True)
        assert not maya_cmds.getAttr(plug, keyable=True)
        assert maya_cmds.getAttr(plug, channelBox=True)
    for style in (0, 1):
        maya_cmds.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK_BOUNDS)


def test_cross_line_offsets_follow_both_arms_and_the_plane(
    maya_cmds, maya_om, cross_line
):
    node, *_ = cross_line
    distance = maya_om.MDistance.internalToUI
    for name, value in {
        "offset1P": 1.25,
        "offset1N": 0.75,
        "offset2": 0.2,
        "offset3P": 2.0,
        "offset3N": 0.25,
    }.items():
        maya_cmds.setAttr(f"{node}.{name}", distance(value))
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.75, 0.2, -0.25, 1.25, 0.2, 2.0)
    )
    maya_cmds.setAttr(f"{node}.axis1", 4)  # +Z
    assert _bounds(maya_om, node) == pytest.approx(
        (-2.0, 0.2, -0.75, 0.25, 0.2, 1.25)
    )


def test_cross_line_geometry_and_axis_scales_follow_their_coordinate_systems(
    maya_cmds, maya_om, cross_line
):
    node, *_ = cross_line
    maya_cmds.setAttr(f"{node}.axis1", 4)  # +Z
    maya_cmds.setAttr(f"{node}.geoScaleX", 2)
    maya_cmds.setAttr(f"{node}.axisScale1", 3)
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.0, 0, -1.5, 1.0, 0, 1.5)
    )


@pytest.mark.parametrize("draw_style", (0, 1), ids=("line", "fill"))
def test_cross_line_wide_zero_fallback_and_transparent_bounds(
    maya_cmds, maya_om, cross_line, draw_style
):
    node, *_ = cross_line
    distance = maya_om.MDistance.internalToUI
    maya_cmds.setAttr(f"{node}.drawStyle", draw_style)
    for name in ("offset1P", "offset1N"):
        maya_cmds.setAttr(f"{node}.{name}", distance(0.05))
    narrow = pytest.approx((-0.05, 0, -0.5, 0.05, 0, 0.5))
    widened = pytest.approx((-0.2, 0, -0.5, 0.2, 0, 0.5))
    maya_cmds.setAttr(f"{node}.wideWidth", distance(0.4))
    assert _bounds(maya_om, node) == narrow
    maya_cmds.setAttr(f"{node}.wide", True)
    assert _bounds(maya_om, node) == widened
    maya_cmds.setAttr(f"{node}.transparency", 1.0)
    assert _bounds(maya_om, node) == widened
    maya_cmds.setAttr(f"{node}.transparency", 0.0)
    maya_cmds.setAttr(f"{node}.wideWidth", 0)
    assert _bounds(maya_om, node) == narrow


def test_cross_line_parts_attach_to_one_or_four_endpoints(
    maya_cmds, maya_om, cross_line
):
    node, *_ = cross_line
    maya_cmds.setAttr(f"{node}.part", True)
    maya_cmds.setAttr(
        f"{node}.partOffset", maya_om.MDistance.internalToUI(0.2)
    )
    at_end = _bounds(maya_om, node)
    assert at_end[3] > 0.5
    assert (at_end[0], at_end[2], at_end[5]) == pytest.approx(
        (-0.5, -0.5, 0.5)
    )
    maya_cmds.setAttr(f"{node}.partType", 1)
    at_ends = _bounds(maya_om, node)
    assert at_ends[3] > 0.5 and at_ends[5] > 0.5
    assert at_ends[0] < -0.5 and at_ends[2] < -0.5


def test_deformable_cross_line_matrix_moves_both_arms(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    node = maya_cmds.createNode("bdCtrlShp_DeformableCrossLine")
    driver = maya_cmds.createNode("transform", name="crossLineDriver")
    maya_cmds.connectAttr(f"{driver}.matrix", f"{node}.deformMatrix")
    maya_cmds.setAttr(
        f"{driver}.translateX", maya_om.MDistance.internalToUI(0.25)
    )
    maya_cmds.setAttr(f"{driver}.scaleZ", -2)
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.25, 0, -1.0, 0.75, 0, 1.0)
    )
