# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_arrow_shapes import (
    _body_bounds,
    _limits,
    _solid_support_bounds,
)
from test_bd_controller_base_space import _set_base_space
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_PRESET = "CircleArrowSpatial"
_STOCK = (-1, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=("", "Deformable"), ids=("fixed", "deformable"))
def arrow(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    maya_cmds.currentUnit(linear="cm", angle="deg")
    prefix = request.param
    return (
        maya_cmds.createNode(f"bdCtrlShp_{prefix}{_PRESET}"),
        f"bdCtrlShp_{prefix}Cube",
    )


def test_circle_arrow_spatial_uses_cube_attributes_and_stock_extents(
    maya_cmds, maya_om, arrow
):
    c = maya_cmds
    node, cube_type = arrow
    assert set(c.listAttr(node)) == set(c.listAttr(c.createNode(cube_type)))
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


@pytest.mark.parametrize("swapped", (False, True))
def test_circle_arrow_spatial_preserves_the_body_at_the_tip_threshold(
    maya_cmds, maya_om, arrow, swapped
):
    c = maya_cmds
    node, _ = arrow
    c.setAttr(f"{node}.axisSwap", swapped)
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        for center, tip, transverse in (
            (0.2, 0.2, (1, 1)),
            (0.2, 0.7 - 1e-5, (1, 1)),
            (0.2, 0.7, (1, 1)),
            (0.2, 0.7 + 1e-5, (1, 1)),
            (0.2, -0.8, (-1.4, 0.6)),
            (0.2, -0.8, (1.4, 0)),
            (0.2, -0.8, (0, 0)),
            (0.2, 0.2, (0, 0)),
        ):
            limits = _limits((center, tip), swapped, transverse)
            _set_base_space(c, node, limits)
            assert _bounds(maya_om, node) == pytest.approx(
                _body_bounds(_PRESET, limits, swapped), abs=1e-9
            )


@pytest.mark.parametrize("swapped", (False, True))
def test_circle_arrow_spatial_fill_has_the_rotated_sphere_and_tip_bounds(
    maya_cmds, maya_om, arrow, swapped
):
    c = maya_cmds
    node, _ = arrow
    c.setAttr(f"{node}.axisSwap", swapped)
    c.setAttr(f"{node}.drawStyle", 1)
    angles = (17, -29, 37)
    c.setAttr(f"{node}.geoRotate", *angles)
    for main in ((0.2, 0.4), (-1, 3), (2, -1)):
        limits = _limits(main, swapped, (2, 0.5))
        _set_base_space(c, node, limits)
        # 球面の三角形分割により、回転後の外接寸法には理論値との差が残る。
        expected = _solid_support_bounds(
            maya_om, _PRESET, limits, swapped, angles
        )
        assert _bounds(maya_om, node) == pytest.approx(expected, abs=0.008)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_circle_arrow_spatial_cage_wide_fin_and_guide_match_gallery(
    maya_cmds, maya_om, arrow, style
):
    c = maya_cmds
    node, _ = arrow
    gallery = _controller(c, "galleryCircleSpatialAttachments", _PRESET)
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{gallery}.fill", bool(style))
    limits = ((-0.4, 0.8), (-0.35, 0.7), (-0.5, 0.6))
    for shape in (node, gallery):
        _set_base_space(c, shape, limits)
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
def test_circle_arrow_spatial_part_uses_tip_and_sphere_sites(
    maya_cmds, maya_om, arrow, swapped
):
    c = maya_cmds
    node, _ = arrow
    gallery = _controller(c, "galleryCircleSpatialParts", _PRESET)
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
    for part_type, rear, tip, side in (
        (0, -1, 1.15, 0.5),
        (1, -1.67, 1.2, 1.17),
    ):
        for shape in (node, gallery):
            c.setAttr(f"{shape}.partType", part_type)
        expected = [-side] * 3 + [side] * 3
        expected[axis], expected[axis + 3] = rear, tip
        assert _bounds(maya_om, node) == pytest.approx(expected)
        assert _bounds(maya_om, gallery) == pytest.approx(expected)


def test_deformable_circle_arrow_spatial_switches_deformation_modes(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm", angle="deg")
    node = c.createNode("bdCtrlShp_DeformableCircleArrowSpatial")
    c.setAttr(f"{node}.drawStyle", 1)
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx(
        (0, 1.5, 2.5, 1.5, 2.5, 3.5)
    )

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="circleArrowSpatialScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx(
        (-1, -0.25, -0.375, 2, 0.25, 0.375)
    )

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatZ", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    rotated = (-0.5, -1, -0.5, 0.5, 0.5, 0.5)
    assert _bounds(maya_om, node) == pytest.approx(rotated)

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateZ", 90)
    assert _bounds(maya_om, node) == pytest.approx(rotated)
