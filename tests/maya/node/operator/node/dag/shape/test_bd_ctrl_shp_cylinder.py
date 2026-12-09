# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_Cylinder", "bdCtrlShp_Cube", "geometry", 0x00142741),
    (
        "bdCtrlShp_DeformableCylinder",
        "bdCtrlShp_DeformableCube",
        "subscene",
        0x00142742,
    ),
)
_STOCK = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def cylinder(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, cube_type, override, type_id = request.param
    return (
        maya_cmds.createNode(node_type),
        node_type,
        cube_type,
        override,
        type_id,
    )


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_cylinder_shares_cube_schema_and_has_unit_stock_dimensions(
    maya_cmds, maya_om, cylinder
):
    c = maya_cmds
    node, node_type, cube_type, override, type_id = cylinder
    cube = c.createNode(cube_type)
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert set(c.listAttr(node)) == set(c.listAttr(cube))
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


def test_cylinder_asymmetric_axis_and_radii_follow_the_signed_basis(
    maya_cmds, maya_om, cylinder
):
    c = maya_cmds
    node, *_ = cylinder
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
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.7, -0.3, -1.3, 1.1, 0.9, 0.4)
    )
    c.setAttr(f"{node}.axis1", 4)  # +Z
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.4, -0.3, -0.7, 1.3, 0.9, 1.1)
    )


def test_cylinder_taper_and_wide_dimensions_match_gallery(
    maya_cmds, maya_om, cylinder
):
    c = maya_cmds
    node, *_ = cylinder
    c.currentUnit(angle="deg")
    gallery = _controller(c, "galleryCylinder", "Cylinder")
    for shape in (node, gallery):
        _set_distances(
            c,
            maya_om,
            shape,
            offset1P=0.75,
            offset2N=0.43,
            offset3P=0.6,
            geoOffsetX=0.21,
            wideWidth=0.15,
        )
        c.setAttr(f"{shape}.axis1", 4)
        c.setAttr(f"{shape}.axis2", 1)
        c.setAttr(f"{shape}.scale1P2", 1.3)
        c.setAttr(f"{shape}.scale1N2", 0.8)
        c.setAttr(f"{shape}.geoRotateY", 21)
    reference = _bounds(maya_om, gallery)
    assert reference != pytest.approx(_STOCK)
    assert _bounds(maya_om, node) == pytest.approx(reference)
    for shape in (node, gallery):
        c.setAttr(f"{shape}.wide", True)
    c.setAttr(f"{node}.drawStyle", 1)
    c.setAttr(f"{gallery}.fill", True)
    assert _bounds(maya_om, node) == pytest.approx(_bounds(maya_om, gallery))


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_cylinder_wide_bands_stay_inside_the_stock_bounds(
    maya_cmds, maya_om, cylinder, style
):
    c = maya_cmds
    node, *_ = cylinder
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{node}.wide", True)
    for width in (0.16, 0.85, 1.2, 0):
        _set_distances(c, maya_om, node, wideWidth=width)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)
        c.setAttr(f"{node}.transparency", 1)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)
        c.setAttr(f"{node}.transparency", 0)


def test_cylinder_parts_follow_cap_normals_and_fin_uses_axis2(
    maya_cmds, maya_om, cylinder
):
    c = maya_cmds
    node, *_ = cylinder
    _set_distances(c, maya_om, node, partOffset=0.2, finOffsetH=0.8)
    c.setAttr(f"{node}.part", True)
    positive = _bounds(maya_om, node)
    assert positive[3] > 0.5 and positive[0] == pytest.approx(-0.5)
    c.setAttr(f"{node}.partType", 1)
    ends = _bounds(maya_om, node)
    assert ends[0] < -0.5 and ends[3] > 0.5
    assert (*ends[1:3], *ends[4:6]) == pytest.approx((-0.5, -0.5, 0.5, 0.5))
    c.setAttr(f"{node}.axisSwap", True)
    swapped = _bounds(maya_om, node)
    assert swapped[1] < -0.5 and swapped[4] > 0.5
    assert (swapped[0], swapped[3]) == pytest.approx((-0.5, 0.5))
    c.setAttr(f"{node}.part", False)
    c.setAttr(f"{node}.axisSwap", False)
    c.setAttr(f"{node}.fin", True)
    assert _bounds(maya_om, node)[4] > 0.5


def test_cylinder_zero_radii_fill_keeps_the_axis_bounds(
    maya_cmds, maya_om, cylinder
):
    c = maya_cmds
    node, *_ = cylinder
    c.setAttr(f"{node}.drawStyle", 1)
    c.setAttr(f"{node}.geoScale", 1, 0, 0)
    assert _bounds(maya_om, node) == pytest.approx((-0.5, 0, 0, 0.5, 0, 0))


def test_deformable_cylinder_uses_each_deformation_mode(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableCylinder")
    c.setAttr(f"{node}.drawStyle", 1)
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx(
        (0.5, 1.5, 2.5, 1.5, 2.5, 3.5)
    )

    c.setAttr(f"{node}.deformType", 1)
    _set_distances(c, maya_om, node, offset1P=0.8, offset1N=0.25)
    driver = c.createNode("transform", name="cylinderScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.6, -0.25, -0.375, 0.5, 0.25, 0.375)
    )

    _set_distances(c, maya_om, node, offset1P=0.5, offset1N=0.5)
    c.setAttr(f"{node}.geoScale", 2, 1, 0.5)
    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatX", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    assert _bounds(maya_om, node) == pytest.approx(
        (-1, -0.25, -0.5, 1, 0.25, 0.5)
    )

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateZ", 90)
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.5, -1, -0.25, 0.5, 1, 0.25)
    )
