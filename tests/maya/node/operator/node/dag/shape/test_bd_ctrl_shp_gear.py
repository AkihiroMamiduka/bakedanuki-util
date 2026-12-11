# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_STOCK = (-0.5, 0, -0.5, 0.5, 0, 0.5)
_UNSUPPORTED = ("part", "guideLine", "guideTmp")


@pytest.fixture(params=("", "Deformable"), ids=("fixed", "deformable"))
def gear(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    maya_cmds.currentUnit(linear="cm", angle="deg")
    prefix = request.param
    return (
        maya_cmds.createNode(f"bdCtrlShp_{prefix}Gear"),
        f"bdCtrlShp_{prefix}Square",
    )


def _attributes(cmds, node):
    return {name for name in cmds.listAttr(node) if name.strip("_")}


def test_gear_stock_extents_and_planar_attributes(maya_cmds, maya_om, gear):
    c = maya_cmds
    node, square_type = gear
    square_attrs = _attributes(c, c.createNode(square_type))
    unsupported = {name for name in square_attrs if name.startswith("part")}
    unsupported.update(_UNSUPPORTED)
    assert _attributes(c, node) == square_attrs - unsupported
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert c.getAttr(f"{node}.axis1") == 0
    assert c.getAttr(f"{node}.axis2") == 2
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_gear_adjusted_wide_and_fin_match_gallery(
    maya_cmds, maya_om, gear, style
):
    c = maya_cmds
    node, _ = gear
    gallery = _controller(c, "galleryGear", "Gear")
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{gallery}.fill", bool(style))
    for shape in (node, gallery):
        for name, value in (
            ("offset1P", 0.85),
            ("offset1N", 0.4),
            ("offset3P", 0.62),
            ("offset3N", 0.37),
            ("scale1N3", 1.3),
            ("axis1", 4),
        ):
            c.setAttr(f"{shape}.{name}", value)
    c.setAttr(f"{node}.offset2", 0.2)
    c.setAttr(f"{gallery}.offset2P", 0.7)
    c.setAttr(f"{gallery}.offset2N", 0.3)
    adjusted = _bounds(maya_om, node)
    assert adjusted[1] == pytest.approx(0.2)
    assert adjusted[4] == pytest.approx(0.2)
    assert adjusted == pytest.approx(_bounds(maya_om, gallery))

    for shape in (node, gallery):
        c.setAttr(f"{shape}.wide", True)
        c.setAttr(f"{shape}.wideWidth", 0.08)
    widened = _bounds(maya_om, node)
    assert widened[3] - widened[0] > adjusted[3] - adjusted[0]
    assert widened == pytest.approx(_bounds(maya_om, gallery))

    for shape in (node, gallery):
        c.setAttr(f"{shape}.fin", True)
        c.setAttr(f"{shape}.finOffsetH", 0.7)
    with_fin = _bounds(maya_om, node)
    assert with_fin[4] > widened[4]
    assert with_fin == pytest.approx(_bounds(maya_om, gallery))
    c.setAttr(f"{node}.bodyTmp", True)
    c.setAttr(f"{node}.finTmp", True)
    assert _bounds(maya_om, node) == pytest.approx(with_fin)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_deformable_gear_switches_deformation_modes(
    maya_cmds, maya_om, new_scene, style
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm", angle="deg")
    node = c.createNode("bdCtrlShp_DeformableGear")
    c.setAttr(f"{node}.drawStyle", style)
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx((0.5, 2, 2.5, 1.5, 2, 3.5))

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="gearScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 1, 0.5)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx((-1, 0, -0.25, 1, 0, 0.25))

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatZ", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    rotated = (0, -0.5, -0.5, 0, 0.5, 0.5)
    assert _bounds(maya_om, node) == pytest.approx(rotated)

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateZ", 90)
    assert _bounds(maya_om, node) == pytest.approx(rotated)
