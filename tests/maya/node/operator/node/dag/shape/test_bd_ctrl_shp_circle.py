# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_Circle", "bdCtrlShp_Square", "geometry", 0x00142737),
    (
        "bdCtrlShp_DeformableCircle",
        "bdCtrlShp_DeformableSquare",
        "subscene",
        0x00142738,
    ),
)
_STOCK = (-0.5, 0, -0.5, 0.5, 0, 0.5)
_EDGE_SCALES = ("scale1P3", "scale1N3", "scale3P1", "scale3N1")


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def circle(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, square_type, override, type_id = request.param
    return (
        maya_cmds.createNode(node_type),
        node_type,
        square_type,
        override,
        type_id,
    )


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_circle_shares_square_schema_and_has_the_fixed_circle_diameter(
    maya_cmds, maya_om, circle
):
    c = maya_cmds
    node, node_type, square_type, override, type_id = circle
    square = c.createNode(square_type)
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert set(c.listAttr(node)) == set(c.listAttr(square))
    assert not c.attributeQuery("arcAngle", node=node, exists=True)
    assert c.getAttr(f"{node}.axis1") == 0
    assert c.getAttr(f"{node}.axis2") == 2
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    for name in _EDGE_SCALES:
        assert c.attributeQuery(name, node=node, shortName=True) == name
        assert not c.attributeQuery(name, node=node, connectable=True)
        assert c.getAttr(f"{node}.{name}") == 1
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


def test_circle_plane_offset_and_orientation_follow_the_signed_axes(
    maya_cmds, maya_om, circle
):
    c = maya_cmds
    node, *_ = circle
    _set_distances(
        c,
        maya_om,
        node,
        offset1P=0.9,
        offset1N=0.4,
        offset2=0.2,
        offset3P=0.75,
        offset3N=0.25,
    )
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.4, 0.2, -0.25, 0.9, 0.2, 0.75)
    )
    c.setAttr(f"{node}.axis1", 4)  # +Z
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.75, 0.2, -0.4, 0.25, 0.2, 0.9)
    )


def test_circle_edge_scaling_matches_gallery(maya_cmds, maya_om, circle):
    c = maya_cmds
    node, *_ = circle
    gallery = _controller(c, "galleryCircle", "Circle")
    values = (1.8, 0.65, 0.8, 1.6)
    for shape in (node, gallery):
        for attr, value in zip(_EDGE_SCALES, values):
            c.setAttr(f"{shape}.{attr}", value)
    expected = _bounds(maya_om, gallery)
    assert expected != pytest.approx(_STOCK)
    assert _bounds(maya_om, node) == pytest.approx(expected)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_circle_wide_expands_the_outer_radius_and_zero_width_falls_back(
    maya_cmds, maya_om, circle, style
):
    c = maya_cmds
    node, *_ = circle
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{node}.wide", True)
    for width, radius in ((0.2, 0.6), (1.2, 1.1), (0.0, 0.5)):
        _set_distances(c, maya_om, node, wideWidth=width)
        expected = (-radius, 0, -radius, radius, 0, radius)
        assert _bounds(maya_om, node) == pytest.approx(expected)
        c.setAttr(f"{node}.transparency", 1)
        assert _bounds(maya_om, node) == pytest.approx(expected)
        c.setAttr(f"{node}.transparency", 0)


def test_circle_part_and_fin_follow_the_planar_attachment_rules(
    maya_cmds, maya_om, circle
):
    c = maya_cmds
    node, *_ = circle
    _set_distances(c, maya_om, node, partOffset=0.2, finOffsetH=0.8)
    c.setAttr(f"{node}.part", True)
    one = _bounds(maya_om, node)
    assert one[3] > 0.5
    assert (one[0], one[2], one[5]) == pytest.approx((-0.5, -0.5, 0.5))
    c.setAttr(f"{node}.partType", 1)
    four = _bounds(maya_om, node)
    assert (
        four[0] < -0.5 and four[2] < -0.5 and four[3] > 0.5 and four[5] > 0.5
    )
    c.setAttr(f"{node}.part", False)
    c.setAttr(f"{node}.fin", True)
    assert _bounds(maya_om, node)[4] > 0.5


def test_deformable_circle_uses_each_deformation_mode(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableCircle")
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx((0.5, 2, 2.5, 1.5, 2, 3.5))

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="circleScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 1, 0.5)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx((-1, 0, -0.25, 1, 0, 0.25))

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatX", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.5, -0.5, 0, 0.5, 0.5, 0)
    )

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateZ", 90)
    assert _bounds(maya_om, node) == pytest.approx(
        (0, -0.5, -0.5, 0, 0.5, 0.5)
    )
