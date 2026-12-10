# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_ArrowPlanar", "bdCtrlShp_Square", "geometry", 0x00142749),
    (
        "bdCtrlShp_DeformableArrowPlanar",
        "bdCtrlShp_DeformableSquare",
        "subscene",
        0x0014274A,
    ),
)
_STOCK = (-0.75, 0, -0.5, 0.5, 0, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def arrow(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, square_type, override, type_id = request.param
    return maya_cmds.createNode(node_type), square_type, override, type_id


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_arrow_planar_has_square_attributes_and_gallery_bounds(
    maya_cmds, maya_om, arrow
):
    c = maya_cmds
    node, square_type, override, type_id = arrow
    node_type = c.nodeType(node)
    gallery = _controller(c, "galleryArrowPlanar", "ArrowPlanar")
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert set(c.listAttr(node)) == set(c.listAttr(c.createNode(square_type)))
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        c.setAttr(f"{gallery}.fill", bool(style))
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)
        assert _bounds(maya_om, node) == pytest.approx(
            _bounds(maya_om, gallery)
        )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_arrow_planar_keeps_minimum_front_reach_and_follows_signed_axis(
    maya_cmds, maya_om, arrow, style
):
    c = maya_cmds
    node, *_ = arrow
    c.setAttr(f"{node}.drawStyle", style)
    _set_distances(
        c,
        maya_om,
        node,
        offset1P=0.3,
        offset1N=0.35,
        offset2=0.2,
        offset3P=0.6,
        offset3N=0.6,
    )
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.65, 0.2, -0.6, 0.55, 0.2, 0.6)
    )
    _set_distances(c, maya_om, node, offset1P=1.2)
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.65, 0.2, -0.6, 1.2, 0.2, 0.6)
    )
    c.setAttr(f"{node}.axis1", 1)  # -X
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.2, 0.2, -0.6, 0.65, 0.2, 0.6)
    )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_arrow_planar_keeps_its_width_driven_body_with_equal_axis_endpoints(
    maya_cmds, maya_om, arrow, style
):
    c = maya_cmds
    node, *_ = arrow
    c.setAttr(f"{node}.drawStyle", style)
    _set_distances(c, maya_om, node, offset1P=0.5, offset1N=-0.5)
    assert _bounds(maya_om, node) == pytest.approx(
        (0.25, 0, -0.5, 1.25, 0, 0.5)
    )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_arrow_planar_scaled_wide_fin_and_parts_match_gallery(
    maya_cmds, maya_om, arrow, style
):
    c = maya_cmds
    node, *_ = arrow
    gallery = _controller(c, "attachedGalleryArrow", "ArrowPlanar")
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{gallery}.fill", bool(style))
    for shape in (node, gallery):
        _set_distances(
            c,
            maya_om,
            shape,
            offset1N=0.3,
            offset1P=1.0,
            offset3P=0.5,
            offset3N=0.7,
            wideWidth=0.08,
            finOffsetH=0.31,
            partOffset=0.06,
        )
        c.setAttr(f"{shape}.scale3N1", 1.2)
        c.setAttr(f"{shape}.wide", True)
        c.setAttr(f"{shape}.fin", True)
        c.setAttr(f"{shape}.guideLine", True)
        c.setAttr(f"{shape}.part", True)
    for placement in (0, 1):
        for shape in (node, gallery):
            c.setAttr(f"{shape}.partType", placement)
        bounds = _bounds(maya_om, node)
        assert bounds == pytest.approx(_bounds(maya_om, gallery))
        assert bounds[4] > 0
        c.setAttr(f"{node}.bodyTmp", True)
        assert _bounds(maya_om, node) == pytest.approx(bounds)
        c.setAttr(f"{node}.bodyTmp", False)


def test_deformable_arrow_planar_switches_matrix_scale_quat_and_rotate(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableArrowPlanar")
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx((0.25, 2, 2.5, 1.5, 2, 3.5))

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="arrowScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx(
        (-1, 0, -0.375, 1.5, 0, 0.375)
    )

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatY", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    rotated = (-0.5, 0, -0.5, 0.5, 0, 0.75)
    assert _bounds(maya_om, node) == pytest.approx(rotated)

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateY", 90)
    assert _bounds(maya_om, node) == pytest.approx(rotated)
