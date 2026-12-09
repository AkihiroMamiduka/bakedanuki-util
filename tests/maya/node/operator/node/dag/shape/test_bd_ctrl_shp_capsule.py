# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_Capsule", "bdCtrlShp_Cube", "geometry", 0x00142743),
    (
        "bdCtrlShp_DeformableCapsule",
        "bdCtrlShp_DeformableCube",
        "subscene",
        0x00142744,
    ),
)
_STOCK = (-1, -0.5, -0.5, 1, 0.5, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def capsule(maya_cmds, new_scene, request):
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


def test_capsule_shares_cube_schema_and_has_two_hemispheres(
    maya_cmds, maya_om, capsule
):
    c = maya_cmds
    node, node_type, cube_type, override, type_id = capsule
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


def test_capsule_core_endpoints_and_transverse_radii_follow_the_signed_basis(
    maya_cmds, maya_om, capsule
):
    c = maya_cmds
    node, *_ = capsule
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
        (-1.425, -0.3, -1.3, 1.825, 0.9, 0.4)
    )
    c.setAttr(f"{node}.axis1", 4)  # +Z
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.4, -0.3, -1.425, 1.3, 0.9, 1.825)
    )


def test_capsule_scaled_half_spheres_and_wide_bounds_match_gallery(
    maya_cmds, maya_om, capsule
):
    c = maya_cmds
    node, *_ = capsule
    gallery = _controller(c, "galleryCapsule", "Capsule")
    for shape in (node, gallery):
        _set_distances(
            c,
            maya_om,
            shape,
            offset1P=0.8,
            offset1N=1.15,
            offset2N=0.4,
            offset3P=0.7,
            wideWidth=0.16,
        )
        c.setAttr(f"{shape}.scale1P2", 1.4)
        c.setAttr(f"{shape}.scale1N3", 0.8)
        c.setAttr(f"{shape}.axis1", 4)
        c.setAttr(f"{shape}.axis2", 3)
    expected = _bounds(maya_om, gallery)
    assert expected != pytest.approx(_STOCK)
    assert _bounds(maya_om, node) == pytest.approx(expected)
    for shape in (node, gallery):
        c.setAttr(f"{shape}.wide", True)
    c.setAttr(f"{node}.drawStyle", 1)
    c.setAttr(f"{gallery}.fill", True)
    assert _bounds(maya_om, node) == pytest.approx(_bounds(maya_om, gallery))


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_capsule_wide_keeps_the_stock_bounds(
    maya_cmds, maya_om, capsule, style
):
    c = maya_cmds
    node, *_ = capsule
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{node}.wide", True)
    for width in (0.16, 2, 0):
        _set_distances(c, maya_om, node, wideWidth=width)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)
        c.setAttr(f"{node}.transparency", 1)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)
        c.setAttr(f"{node}.transparency", 0)


def test_capsule_parts_follow_tips_and_fin_uses_axis2(
    maya_cmds, maya_om, capsule
):
    c = maya_cmds
    node, *_ = capsule
    _set_distances(c, maya_om, node, partOffset=0.2, finOffsetH=0.8)
    c.setAttr(f"{node}.part", True)
    positive = _bounds(maya_om, node)
    assert positive[0] == pytest.approx(-1) and positive[3] > 1
    c.setAttr(f"{node}.partType", 1)
    ends = _bounds(maya_om, node)
    assert ends[0] < -1 and ends[3] > 1
    assert (*ends[1:3], *ends[4:6]) == pytest.approx((-0.5, -0.5, 0.5, 0.5))
    c.setAttr(f"{node}.axisSwap", True)
    swapped = _bounds(maya_om, node)
    assert swapped[1] < -1 and swapped[4] > 1
    assert (swapped[0], swapped[3]) == pytest.approx((-0.5, 0.5))
    c.setAttr(f"{node}.part", False)
    c.setAttr(f"{node}.axisSwap", False)
    c.setAttr(f"{node}.fin", True)
    assert _bounds(maya_om, node)[4] > 0.5


def test_capsule_zero_transverse_radii_keep_the_core_axis(
    maya_cmds, maya_om, capsule
):
    c = maya_cmds
    node, *_ = capsule
    _set_distances(
        c,
        maya_om,
        node,
        offset2P=0,
        offset2N=0,
        offset3P=0,
        offset3N=0,
        wideWidth=0.2,
    )
    c.setAttr(f"{node}.wide", True)
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx((-0.5, 0, 0, 0.5, 0, 0))


def test_deformable_capsule_uses_each_deformation_mode(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableCapsule")
    matrix = maya_om.MMatrix(
        (
            0.8,
            0.4,
            0.35,
            0,
            -0.3,
            1.15,
            0.2,
            0,
            0.45,
            0.2,
            0.9,
            0,
            1,
            2,
            3,
            1,
        )
    )
    center = maya_om.MPoint() * matrix
    axes = [
        maya_om.MVector(*(int(axis == component) for component in range(3)))
        * matrix
        for axis in range(3)
    ]
    radii = [
        0.5
        * (abs(axes[0][axis]) + math.hypot(*(vector[axis] for vector in axes)))
        for axis in range(3)
    ]
    expected = tuple(center[axis] - radii[axis] for axis in range(3)) + tuple(
        center[axis] + radii[axis] for axis in range(3)
    )
    c.setAttr(f"{node}.deformMatrix", *list(matrix), type="matrix")
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(expected)

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="capsuleScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx(
        (-2, -0.25, -0.375, 2, 0.25, 0.375)
    )

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatZ", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.5, -1, -0.5, 0.5, 1, 0.5)
    )

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateY", 90)
    assert _bounds(maya_om, node) == pytest.approx(
        (-0.5, -0.5, -1, 0.5, 0.5, 1)
    )
