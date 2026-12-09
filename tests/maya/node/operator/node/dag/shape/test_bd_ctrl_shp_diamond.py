# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_Diamond", "bdCtrlShp_Square", "geometry", 0x0014273B),
    (
        "bdCtrlShp_DeformableDiamond",
        "bdCtrlShp_DeformableSquare",
        "subscene",
        0x0014273C,
    ),
)
_STOCK = (-0.5, 0, -0.5, 0.5, 0, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def diamond(maya_cmds, new_scene, request):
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


def test_diamond_shares_square_schema_and_has_unit_diagonals(
    maya_cmds, maya_om, diamond
):
    c = maya_cmds
    node, node_type, square_type, override, type_id = diamond
    square = c.createNode(square_type)
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert set(c.listAttr(node)) == set(c.listAttr(square))
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


def test_diamond_diagonals_and_plane_offset_follow_the_signed_basis(
    maya_cmds, maya_om, diamond
):
    c = maya_cmds
    node, *_ = diamond
    _set_distances(
        c,
        maya_om,
        node,
        offset1P=0.95,
        offset1N=0.4,
        offset2=0.25,
        offset3P=0.8,
        offset3N=0.3,
    )
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.4, 0.25, -0.3, 0.95, 0.25, 0.8)
    )
    c.setAttr(f"{node}.axis1", 4)  # +Z
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.8, 0.25, -0.4, 0.3, 0.25, 0.95)
    )


def test_diamond_scaled_wide_and_asymmetric_part_match_gallery(
    maya_cmds, maya_om, diamond
):
    c = maya_cmds
    node, *_ = diamond
    gallery = _controller(c, "galleryDiamond", "Diamond")
    for shape in (node, gallery):
        c.setAttr(f"{shape}.scale1P3", 1.8)
    scaled = (-0.5, 0, -0.7, 0.5, 0, 0.7)
    assert _bounds(maya_om, gallery) == pytest.approx(scaled)
    assert _bounds(maya_om, node) == pytest.approx(scaled)

    for shape in (node, gallery):
        _set_distances(
            c,
            maya_om,
            shape,
            offset1P=0.8,
            offset1N=0.42,
            offset3P=0.64,
            offset3N=0.3,
            wideWidth=0.15,
            partOffset=0.12,
        )
        c.setAttr(f"{shape}.axis1", 4)
        c.setAttr(f"{shape}.axis2", 3)
        c.setAttr(f"{shape}.wide", True)
        c.setAttr(f"{shape}.scale3N1", 1.2)
        c.setAttr(f"{shape}.part", True)
        c.setAttr(f"{shape}.partShape", 0)
    c.setAttr(f"{node}.drawStyle", 1)
    c.setAttr(f"{gallery}.fill", True)
    assert _bounds(maya_om, node) == pytest.approx(_bounds(maya_om, gallery))


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_diamond_wide_offsets_diagonals_and_zero_width_falls_back(
    maya_cmds, maya_om, diamond, style
):
    c = maya_cmds
    node, *_ = diamond
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{node}.wide", True)
    for width in (0.2, 0.8, 0):
        _set_distances(c, maya_om, node, wideWidth=width)
        outer_tip = 0.5 + width / math.sqrt(2)
        expected = (-outer_tip, 0, -outer_tip, outer_tip, 0, outer_tip)
        assert _bounds(maya_om, node) == pytest.approx(expected)
        c.setAttr(f"{node}.transparency", 1)
        assert _bounds(maya_om, node) == pytest.approx(expected)
        c.setAttr(f"{node}.transparency", 0)


def test_diamond_places_parts_at_vertices_and_fin_toward_axis2(
    maya_cmds, maya_om, diamond
):
    c = maya_cmds
    node, *_ = diamond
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


def test_deformable_diamond_uses_each_deformation_mode(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableDiamond")
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx((0.5, 2, 2.5, 1.5, 2, 3.5))

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="diamondScaleDriver")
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
