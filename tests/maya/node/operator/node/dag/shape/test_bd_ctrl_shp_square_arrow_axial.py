# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_STOCK = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=("", "Deformable"), ids=("fixed", "deformable"))
def arrow(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    prefix = request.param
    maya_cmds.currentUnit(angle="deg")
    return (
        maya_cmds.createNode(f"bdCtrlShp_{prefix}SquareArrowAxial"),
        f"bdCtrlShp_{prefix}Cube",
    )


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_square_arrow_axial_uses_cube_attributes_and_square_base(
    maya_cmds, maya_om, arrow, style
):
    c = maya_cmds
    node, cube_type = arrow
    assert set(c.listAttr(node)) == set(c.listAttr(c.createNode(cube_type)))
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    c.setAttr(f"{node}.drawStyle", style)
    assert _bounds(maya_om, node) == pytest.approx(_STOCK)

    c.setAttr(f"{node}.geoRotateX", 45)
    corner = math.sqrt(0.5)
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.5, -corner, -corner, 0.5, corner, corner)
    )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
@pytest.mark.parametrize("swapped", (False, True))
def test_square_arrow_axial_accepts_reversed_and_collapsed_spans(
    maya_cmds, maya_om, arrow, style, swapped
):
    c = maya_cmds
    node, _ = arrow
    gallery = _controller(c, "galleryAxialSpans", "SquareArrowAxial")
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{gallery}.fill", bool(style))
    for shape in (node, gallery):
        c.setAttr(f"{shape}.axisSwap", swapped)
        _set_distances(
            c,
            maya_om,
            shape,
            offset1N=-0.2,
            offset1P=-0.3,
            offset2N=0.4,
            offset2P=0.7,
            offset3N=-0.1,
            offset3P=0.1,
        )
    expected = (-0.3, -0.4, 0.1, 0.2, 0.7, 0.1)
    assert _bounds(maya_om, node) == pytest.approx(expected)
    assert _bounds(maya_om, gallery) == pytest.approx(expected)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_square_arrow_axial_adjusted_wide_fin_and_guide_match_gallery(
    maya_cmds, maya_om, arrow, style
):
    c = maya_cmds
    node, _ = arrow
    gallery = _controller(c, "galleryAxialAttachments", "SquareArrowAxial")
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{gallery}.fill", bool(style))
    for shape in (node, gallery):
        _set_distances(
            c,
            maya_om,
            shape,
            offset1P=0.8,
            offset2N=0.35,
            offset3P=0.6,
            wideWidth=0.08,
            finOffsetH=1.1,
        )
        c.setAttr(f"{shape}.scale1N3", 1.3)
        c.setAttr(f"{shape}.axisRotate1", -17)
        c.setAttr(f"{shape}.wide", True)
        c.setAttr(f"{shape}.guideLine", True)
    before_fin = _bounds(maya_om, node)
    assert before_fin == pytest.approx(_bounds(maya_om, gallery))
    for shape in (node, gallery):
        c.setAttr(f"{shape}.fin", True)
    enlarged = _bounds(maya_om, node)
    assert enlarged[4] > before_fin[4]
    assert enlarged == pytest.approx(_bounds(maya_om, gallery))
    c.setAttr(f"{node}.bodyTmp", True)
    c.setAttr(f"{node}.finTmp", True)
    c.setAttr(f"{node}.guideTmp", True)
    assert _bounds(maya_om, node) == pytest.approx(enlarged)


@pytest.mark.parametrize("swapped", (False, True))
def test_square_arrow_axial_part_uses_only_the_tip(
    maya_cmds, maya_om, arrow, swapped
):
    c = maya_cmds
    node, _ = arrow
    gallery = _controller(c, "galleryAxialPart", "SquareArrowAxial")
    c.setAttr(f"{node}.drawStyle", 1)
    c.setAttr(f"{gallery}.fill", True)
    for shape in (node, gallery):
        c.setAttr(f"{shape}.axisSwap", swapped)
        c.setAttr(f"{shape}.part", True)
        c.setAttr(f"{shape}.partShape", 6)
        c.setAttr(f"{shape}.partMainSize", 2.0)
        c.setAttr(f"{shape}.partSubSize", 4.0)
        _set_distances(c, maya_om, shape, partOffset=0.6)
    for part_type, tip in ((0, 1.15), (1, 1.2)):
        for shape in (node, gallery):
            c.setAttr(f"{shape}.partType", part_type)
        expected = list(_STOCK)
        expected[3 + int(swapped)] = tip
        assert _bounds(maya_om, node) == pytest.approx(expected)
        assert _bounds(maya_om, gallery) == pytest.approx(expected)


def test_deformable_square_arrow_axial_switches_deformation_modes(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableSquareArrowAxial")
    c.setAttr(f"{node}.drawStyle", 1)
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx(
        (0.5, 1.5, 2.5, 1.5, 2.5, 3.5)
    )

    c.setAttr(f"{node}.deformType", 1)
    _set_distances(c, maya_om, node, offset1P=0.8, offset1N=0.25)
    driver = c.createNode("transform", name="axialArrowScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.6, -0.25, -0.375, 0.5, 0.25, 0.375)
    )

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatZ", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    rotated = (-0.5, -0.25, -0.5, 0.5, 0.8, 0.5)
    assert _bounds(maya_om, node) == pytest.approx(rotated)

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateZ", 90)
    assert _bounds(maya_om, node) == pytest.approx(rotated)
