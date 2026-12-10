# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_base_space import _set_base_space
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_STOCK = (-0.75, -0.5, -0.5, 0.5, 0.5, 0.5)
_PROFILE = (
    (0.5, 0),
    (-0.5, -0.5),
    (-0.75, -0.25),
    (-0.5, 0),
    (-0.75, 0.25),
    (-0.5, 0.5),
)


@pytest.fixture(params=("", "Deformable"), ids=("fixed", "deformable"))
def arrow(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    prefix = request.param
    maya_cmds.currentUnit(linear="cm", angle="deg")
    return (
        maya_cmds.createNode(f"bdCtrlShp_{prefix}ArrowSpatial"),
        f"bdCtrlShp_{prefix}Cube",
    )


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_arrow_spatial_uses_cube_attributes_and_two_notched_profiles(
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

    rotation = (17, -29, 37)
    c.setAttr(f"{node}.geoRotate", *rotation)
    matrix = maya_om.MEulerRotation(
        *(math.radians(angle) for angle in rotation)
    ).asMatrix()
    expected = [
        point * matrix
        for x, width in _PROFILE
        for point in (maya_om.MPoint(x, width, 0), maya_om.MPoint(x, 0, width))
    ]
    bounds = tuple(min(p[i] for p in expected) for i in range(3)) + tuple(
        max(p[i] for p in expected) for i in range(3)
    )
    assert _bounds(maya_om, node) == pytest.approx(bounds)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
@pytest.mark.parametrize("swapped", (False, True))
def test_arrow_spatial_short_or_reversed_span_uses_transverse_radius(
    maya_cmds, maya_om, arrow, style, swapped
):
    c = maya_cmds
    node, _ = arrow
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{node}.axisSwap", swapped)
    axis = int(swapped)
    for requested_end, low, high in ((0.2, -0.05, 0.95), (-0.1, -0.55, 0.45)):
        limits = [(-0.3, 0.9), (-0.3, 0.9), (-0.7, 0.1)]
        limits[axis] = (0.2, requested_end)
        _set_base_space(c, node, limits)
        limits[axis] = (low, high)
        expected = tuple(pair[0] for pair in limits) + tuple(
            pair[1] for pair in limits
        )
        assert _bounds(maya_om, node) == pytest.approx(expected)

    limits = [(0.1, 0.1)] * 3
    limits[axis] = (-0.4, 0.8)
    _set_base_space(c, node, limits)
    expected = tuple(pair[0] for pair in limits) + tuple(
        pair[1] for pair in limits
    )
    assert _bounds(maya_om, node) == pytest.approx(expected)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_arrow_spatial_asymmetric_cage_wide_fin_and_guide_match_gallery(
    maya_cmds, maya_om, arrow, style
):
    c = maya_cmds
    node, _ = arrow
    gallery = _controller(c, "gallerySpatialAttachments", "ArrowSpatial")
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{gallery}.fill", bool(style))
    for shape in (node, gallery):
        _set_base_space(c, shape, ((-0.4, 0.8), (-0.35, 0.7), (-0.5, 0.6)))
        c.setAttr(f"{shape}.scale1N3", 1.3)
        c.setAttr(f"{shape}.axisRotate1", -17)
        c.setAttr(f"{shape}.wide", True)
        c.setAttr(f"{shape}.wideWidth", 0.08)
        c.setAttr(f"{shape}.guideLine", True)
    before_fin = _bounds(maya_om, node)
    assert before_fin == pytest.approx(_bounds(maya_om, gallery))
    for fin_type in (0, 1):
        for shape in (node, gallery):
            c.setAttr(f"{shape}.finOffsetH", 1.1)
            c.setAttr(f"{shape}.finType", fin_type)
            c.setAttr(f"{shape}.fin", True)
        enlarged = _bounds(maya_om, node)
        assert enlarged[4] > before_fin[4]
        assert enlarged == pytest.approx(_bounds(maya_om, gallery))
    c.setAttr(f"{node}.bodyTmp", True)
    c.setAttr(f"{node}.finTmp", True)
    c.setAttr(f"{node}.guideTmp", True)
    assert _bounds(maya_om, node) == pytest.approx(enlarged)


@pytest.mark.parametrize("swapped", (False, True))
def test_arrow_spatial_part_uses_tip_and_four_shoulders(
    maya_cmds, maya_om, arrow, swapped
):
    c = maya_cmds
    node, _ = arrow
    gallery = _controller(c, "gallerySpatialParts", "ArrowSpatial")
    c.setAttr(f"{node}.drawStyle", 1)
    c.setAttr(f"{gallery}.fill", True)
    for shape in (node, gallery):
        c.setAttr(f"{shape}.axisSwap", swapped)
        c.setAttr(f"{shape}.part", True)
        c.setAttr(f"{shape}.partShape", 6)
        c.setAttr(f"{shape}.partOffset", 0.6)
        c.setAttr(f"{shape}.partMainSize", 2.0)
        c.setAttr(f"{shape}.partSubSize", 1.4)
    axis = int(swapped)
    for part_type, tip, shoulder in ((0, 1.15, 0.5), (1, 1.2, 1.17)):
        for shape in (node, gallery):
            c.setAttr(f"{shape}.partType", part_type)
        expected = [-shoulder] * 3 + [shoulder] * 3
        expected[axis], expected[axis + 3] = -0.75, tip
        assert _bounds(maya_om, node) == pytest.approx(expected)
        assert _bounds(maya_om, gallery) == pytest.approx(expected)


def test_deformable_arrow_spatial_switches_deformation_modes(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm", angle="deg")
    node = c.createNode("bdCtrlShp_DeformableArrowSpatial")
    c.setAttr(f"{node}.drawStyle", 1)
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx(
        (0.25, 1.5, 2.5, 1.5, 2.5, 3.5)
    )

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="arrowSpatialScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx(
        (-1, -0.25, -0.375, 1.5, 0.25, 0.375)
    )

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatZ", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    rotated = (-0.5, -0.75, -0.5, 0.5, 0.5, 0.5)
    assert _bounds(maya_om, node) == pytest.approx(rotated)

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateZ", 90)
    assert _bounds(maya_om, node) == pytest.approx(rotated)
