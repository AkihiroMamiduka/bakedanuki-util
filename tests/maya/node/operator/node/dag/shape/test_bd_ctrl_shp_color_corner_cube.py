# coding: utf-8
from __future__ import annotations

import pytest

from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_ColorCornerCube", "geometry", 0x00142731),
    ("bdCtrlShp_DeformableColorCornerCube", "subscene", 0x00142732),
)
_STOCK_BOUNDS = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def color_corner_cube(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, override, type_id = request.param
    return maya_cmds.createNode(node_type), node_type, override, type_id


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_color_corner_cube_schema_and_default_bounds(
    maya_cmds, maya_om, color_corner_cube
):
    node, node_type, override, type_id = color_corner_cube
    assert f"drawdb/{override}/{node_type}" in maya_cmds.getClassification(
        node_type
    )
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert maya_cmds.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert maya_cmds.getAttr(f"{node}.drawStyle") == 0
    assert (
        maya_cmds.attributeQuery("cornerWidth", node=node, shortName=True)
        == "cornerWidth"
    )
    assert not maya_cmds.attributeQuery(
        "cornerWidth", node=node, connectable=True
    )
    assert maya_cmds.attributeQuery(
        "cornerWidth", node=node, minimum=True
    ) == [0.0]
    assert (
        maya_cmds.getAttr(f"{node}.cornerWidth", type=True) == "doubleLinear"
    )
    assert maya_cmds.getAttr(f"{node}.cornerWidth") == pytest.approx(
        maya_om.MDistance.internalToUI(0.2)
    )
    assert not maya_cmds.getAttr(f"{node}.cornerWidth", keyable=True)
    assert maya_cmds.getAttr(f"{node}.cornerWidth", channelBox=True)
    order = maya_cmds.listAttr(node)
    assert order.index("axisSwap") < order.index("cornerWidth")
    assert maya_cmds.attributeQuery("deformScale", node=node, exists=True) == (
        override == "subscene"
    )
    assert not maya_cmds.attributeQuery("deformMatrix", node=node, exists=True)
    assert _bounds(maya_om, node) == pytest.approx(_STOCK_BOUNDS)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_corner_width_does_not_expand_asymmetric_body(
    maya_cmds, maya_om, color_corner_cube, style
):
    node, *_ = color_corner_cube
    maya_cmds.setAttr(f"{node}.drawStyle", style)
    _set_distances(
        maya_cmds,
        maya_om,
        node,
        offset1P=0.24,
        offset1N=0.04,
        offset2P=0.29,
        offset2N=0.03,
        offset3P=0.17,
        offset3N=0.07,
    )
    expected = (-0.04, -0.03, -0.07, 0.24, 0.29, 0.17)
    for width in (0.2, 0.0, 2.0):
        _set_distances(maya_cmds, maya_om, node, cornerWidth=width)
        assert _bounds(maya_om, node) == pytest.approx(expected)


def test_color_corner_cube_uses_color_cube_static_transform_order(
    maya_cmds, maya_om, color_corner_cube
):
    node, *_ = color_corner_cube
    _set_distances(
        maya_cmds,
        maya_om,
        node,
        geoOffsetX=0.3,
        geoOffsetY=-0.2,
        geoOffsetZ=0.1,
    )
    maya_cmds.setAttr(f"{node}.geoScale", -2, 1, -0.5)
    maya_cmds.setAttr(f"{node}.rootSize", 2)
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.4, -1.4, -0.3, 2.6, 0.6, 0.7)
    )


def test_deformable_color_corner_cube_keeps_input_scale_sign(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    node = maya_cmds.createNode("bdCtrlShp_DeformableColorCornerCube")
    _set_distances(maya_cmds, maya_om, node, geoOffsetX=0.25, geoOffsetY=0.2)
    driver = maya_cmds.createNode("transform", name="cornerCubeScaleDriver")
    maya_cmds.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    maya_cmds.setAttr(f"{driver}.scale", -2, 0.5, 0)
    assert _bounds(maya_om, node) == pytest.approx(
        (-1.5, -0.15, 0, 0.5, 0.35, 0)
    )
