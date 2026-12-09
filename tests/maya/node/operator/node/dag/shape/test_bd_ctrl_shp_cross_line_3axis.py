# coding: utf-8
from __future__ import annotations

import pytest

from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_CrossLine3Axis", "geometry", 0x0014272F),
    ("bdCtrlShp_DeformableCrossLine3Axis", "subscene", 0x00142730),
)
_OFFSETS = tuple(f"offset{axis}{sign}" for axis in "123" for sign in "PN")
_STOCK_BOUNDS = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def cross_line_3axis(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, override, type_id = request.param
    return maya_cmds.createNode(node_type), node_type, override, type_id


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_cross_line_3axis_schema_and_stock_bounds(
    maya_cmds, maya_om, cross_line_3axis
):
    node, node_type, override, type_id = cross_line_3axis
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
    for attr in (
        "deformType",
        "deformMatrix",
        "deformScale",
        "deformQuat",
        "deformRotate",
        "deformRotateOrder",
    ):
        assert maya_cmds.attributeQuery(attr, node=node, exists=True) == (
            override == "subscene"
        )
    assert not maya_cmds.attributeQuery("offset2", node=node, exists=True)
    default_offset = maya_om.MDistance.internalToUI(0.5)
    for attr in _OFFSETS:
        plug = f"{node}.{attr}"
        assert maya_cmds.getAttr(plug, type=True) == "doubleLinear"
        assert maya_cmds.getAttr(plug) == pytest.approx(default_offset)
        assert (
            maya_cmds.attributeQuery(attr, node=node, shortName=True) == attr
        )
        assert not maya_cmds.attributeQuery(attr, node=node, connectable=True)
        assert not maya_cmds.getAttr(plug, keyable=True)
        assert maya_cmds.getAttr(plug, channelBox=True)
    for style in (0, 1):
        maya_cmds.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK_BOUNDS)


def test_cross_line_3axis_signed_basis_maps_each_offset_endpoint(
    maya_cmds, maya_om, cross_line_3axis
):
    node, *_ = cross_line_3axis
    _set_distances(
        maya_cmds,
        maya_om,
        node,
        offset1P=1.1,
        offset1N=0.7,
        offset2P=0.9,
        offset2N=0.3,
        offset3P=0.4,
        offset3N=1.3,
    )
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.7, -0.3, -1.3, 1.1, 0.9, 0.4)
    )
    maya_cmds.setAttr(f"{node}.axis1", 4)  # +Z
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.4, -0.3, -0.7, 1.3, 0.9, 1.1)
    )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_cross_line_3axis_wide_covers_short_arm_and_zero_width_falls_back(
    maya_cmds, maya_om, cross_line_3axis, style
):
    node, *_ = cross_line_3axis
    maya_cmds.setAttr(f"{node}.drawStyle", style)
    _set_distances(
        maya_cmds, maya_om, node, offset2P=0.025, offset2N=0.025, wideWidth=0.4
    )
    narrow = (-0.5, -0.025, -0.5, 0.5, 0.025, 0.5)
    widened = (-0.5, -0.2, -0.5, 0.5, 0.2, 0.5)
    assert _bounds(maya_om, node) == pytest.approx(narrow)
    maya_cmds.setAttr(f"{node}.wide", True)
    assert _bounds(maya_om, node) == pytest.approx(widened)
    maya_cmds.setAttr(f"{node}.transparency", 1)
    assert _bounds(maya_om, node) == pytest.approx(widened)
    maya_cmds.setAttr(f"{node}.transparency", 0)
    maya_cmds.setAttr(f"{node}.wideWidth", 0)
    assert _bounds(maya_om, node) == pytest.approx(narrow)
    maya_cmds.setAttr(f"{node}.axisScale2", 0)
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.5, 0, -0.5, 0.5, 0, 0.5)
    )


def test_cross_line_3axis_parts_extend_one_or_all_six_ends(
    maya_cmds, maya_om, cross_line_3axis
):
    node, *_ = cross_line_3axis
    _set_distances(maya_cmds, maya_om, node, partOffset=0.2)
    maya_cmds.setAttr(f"{node}.part", True)
    at_end = _bounds(maya_om, node)
    assert at_end[3] > 0.5
    assert (*at_end[:3], *at_end[4:]) == pytest.approx(
        (-0.5, -0.5, -0.5, 0.5, 0.5)
    )
    maya_cmds.setAttr(f"{node}.partType", 1)
    at_ends = _bounds(maya_om, node)
    assert all(
        low < -0.5 and high > 0.5
        for low, high in zip(at_ends[:3], at_ends[3:])
    )


def test_deformable_cross_line_3axis_matrix_moves_all_axes(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    node = maya_cmds.createNode("bdCtrlShp_DeformableCrossLine3Axis")
    driver = maya_cmds.createNode("transform", name="crossLine3AxisDriver")
    maya_cmds.connectAttr(f"{driver}.matrix", f"{node}.deformMatrix")
    _set_distances(
        maya_cmds,
        maya_om,
        driver,
        translateX=0.25,
        translateY=-0.4,
        translateZ=0.1,
    )
    maya_cmds.setAttr(f"{driver}.scale", 1, 0.5, -2)
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.25, -0.65, -0.9, 0.75, -0.15, 1.1)
    )
