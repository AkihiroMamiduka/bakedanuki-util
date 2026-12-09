# coding: utf-8
from __future__ import annotations

import pytest

from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_ColorSphere", "geometry", 0x00142735),
    ("bdCtrlShp_DeformableColorSphere", "subscene", 0x00142736),
)
_OFFSETS = tuple(f"offset{axis}{sign}" for axis in "123" for sign in "PN")
_STOCK = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def color_sphere(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, override, type_id = request.param
    return maya_cmds.createNode(node_type), node_type, override, type_id


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_color_sphere_schema_and_default_diameter(
    maya_cmds, maya_om, color_sphere
):
    c = maya_cmds
    node, node_type, override, type_id = color_sphere
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert c.getAttr(f"{node}.axis1") == 0
    assert c.getAttr(f"{node}.axis2") == 2
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    for attr in (
        "scale1P2",
        "scale3N2",
        "geoRotate",
        "axisRotate",
        "cornerWidth",
        "deformMatrix",
        "deformType",
    ):
        assert not c.attributeQuery(attr, node=node, exists=True)
    for attr in (
        "deformScale",
        "deformScaleX",
        "deformScaleY",
        "deformScaleZ",
    ):
        assert c.attributeQuery(attr, node=node, exists=True) == (
            override == "subscene"
        )
    default_offset = maya_om.MDistance.internalToUI(0.5)
    for attr in _OFFSETS:
        assert c.attributeQuery(attr, node=node, shortName=True) == attr
        assert not c.attributeQuery(attr, node=node, connectable=True)
        assert c.getAttr(f"{node}.{attr}", type=True) == "doubleLinear"
        assert c.getAttr(f"{node}.{attr}") == pytest.approx(default_offset)
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_color_sphere_bands_stay_on_the_ellipsoid_when_axes_change(
    maya_cmds, maya_om, color_sphere, style
):
    c = maya_cmds
    node, *_ = color_sphere
    c.setAttr(f"{node}.drawStyle", style)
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
        wideWidth=0.15,
    )
    ellipsoid = (-0.7, -0.3, -1.3, 1.1, 0.9, 0.4)
    assert _bounds(maya_om, node) == pytest.approx(ellipsoid)
    c.setAttr(f"{node}.wide", True)
    c.setAttr(f"{node}.axis1", 4)
    c.setAttr(f"{node}.axis2", 0)
    c.setAttr(f"{node}.axisSwap", True)
    assert _bounds(maya_om, node) == pytest.approx(ellipsoid)
    c.setAttr(f"{node}.transparency", 1)
    assert _bounds(maya_om, node) == pytest.approx(ellipsoid)
    c.setAttr(f"{node}.wideWidth", 0)
    c.setAttr(f"{node}.transparency", 0)
    assert _bounds(maya_om, node) == pytest.approx(ellipsoid)


def test_color_sphere_attachment_axes_control_part_and_fin(
    maya_cmds, maya_om, color_sphere
):
    c = maya_cmds
    node, *_ = color_sphere
    _set_distances(c, maya_om, node, partOffset=0.2, finOffsetH=0.9)
    c.setAttr(f"{node}.part", True)
    assert _bounds(maya_om, node)[3] > 0.5
    c.setAttr(f"{node}.axisSwap", True)
    swapped = _bounds(maya_om, node)
    assert swapped[3] == pytest.approx(0.5)
    assert swapped[4] > 0.5
    c.setAttr(f"{node}.partType", 1)
    all_ends = _bounds(maya_om, node)
    assert all(
        low < -0.5 and high > 0.5
        for low, high in zip(all_ends[:3], all_ends[3:])
    )
    c.setAttr(f"{node}.part", False)
    c.setAttr(f"{node}.axisSwap", False)
    c.setAttr(f"{node}.fin", True)
    assert _bounds(maya_om, node)[4] > 0.5


def test_deformable_color_sphere_applies_the_sign_of_connected_scale(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode("bdCtrlShp_DeformableColorSphere")
    _set_distances(c, maya_om, node, offset1P=0.8, offset1N=0.25, offset2N=0.7)
    driver = c.createNode("transform", name="colorSphereScaleDriver")
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.6, -0.35, -0.375, 0.5, 0.25, 0.375)
    )
