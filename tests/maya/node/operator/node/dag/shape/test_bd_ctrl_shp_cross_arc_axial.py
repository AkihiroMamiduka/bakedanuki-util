# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_NODE_TYPES = (
    (
        "bdCtrlShp_CrossArcAxial",
        "bdCtrlShp_ArcAxial",
        "geometry",
        0x00142747,
    ),
    (
        "bdCtrlShp_DeformableCrossArcAxial",
        "bdCtrlShp_DeformableArcAxial",
        "subscene",
        0x00142748,
    ),
)
_STOCK = (0, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=_NODE_TYPES, ids=("fixed", "deformable"))
def cross_arc(maya_cmds, new_scene, request):
    _load_bd_util_nodes(maya_cmds)
    node_type, base_type, override, type_id = request.param
    return maya_cmds.createNode(node_type), base_type, override, type_id


def _set_distances(maya_cmds, maya_om, node, **values):
    for name, value in values.items():
        maya_cmds.setAttr(
            f"{node}.{name}", maya_om.MDistance.internalToUI(value)
        )


def test_cross_arc_axial_shares_arc_schema_and_has_two_orthogonal_half_arcs(
    maya_cmds, maya_om, cross_arc
):
    c = maya_cmds
    node, base_type, override, type_id = cross_arc
    node_type = c.nodeType(node)
    base = c.createNode(base_type)
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert set(c.listAttr(node)) == set(c.listAttr(base))
    assert c.getAttr(f"{node}.arcAngle") == pytest.approx(180)
    assert not c.attributeQuery("arcAngle", node=node, connectable=True)
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds:AtApex"
    ]
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_cross_arc_axial_sweep_bounds_follow_two_arcs(
    maya_cmds, maya_om, cross_arc, style
):
    c = maya_cmds
    node, *_ = cross_arc
    c.setAttr(f"{node}.drawStyle", style)
    for angle, expected in (
        (0, (0,) * 6),
        (
            90,
            (
                math.sqrt(0.125),
                -math.sqrt(0.125),
                -math.sqrt(0.125),
                0.5,
                math.sqrt(0.125),
                math.sqrt(0.125),
            ),
        ),
        (180, _STOCK),
        (360, (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)),
    ):
        c.setAttr(f"{node}.arcAngle", angle)
        assert _bounds(maya_om, node) == pytest.approx(expected, abs=1e-9)
    c.setAttr(f"{node}.arcAngle", 0)
    c.setAttr(f"{node}.part", True)
    c.setAttr(f"{node}.partType", 2)
    assert _bounds(maya_om, node) == pytest.approx((0,) * 6, abs=1e-9)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_cross_arc_axial_wide_and_part_placements_match_gallery(
    maya_cmds, maya_om, cross_arc, style
):
    c = maya_cmds
    node, *_ = cross_arc
    gallery = _controller(c, "galleryCrossArcAxial", "CrossArcAxial")
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{gallery}.fill", bool(style))
    for shape in (node, gallery):
        c.setAttr(f"{shape}.wide", True)
        _set_distances(c, maya_om, shape, wideWidth=0.2, partOffset=0.18)
    joint = math.sqrt(0.25 - 0.1**2)
    for angle, low_x in ((180, 0), (360, -joint)):
        for shape in (node, gallery):
            c.setAttr(f"{shape}.arcAngle", angle)
        assert _bounds(maya_om, node) == pytest.approx(
            (low_x, -0.5, -0.5, joint, 0.5, 0.5)
        )
        assert _bounds(maya_om, node) == pytest.approx(
            _bounds(maya_om, gallery)
        )
    for shape in (node, gallery):
        c.setAttr(f"{shape}.part", True)
        c.setAttr(f"{shape}.arcAngle", 130)
        c.setAttr(f"{shape}.partShape", 1)
    for placement in range(3):
        for shape in (node, gallery):
            c.setAttr(f"{shape}.partType", placement)
        assert _bounds(maya_om, node) == pytest.approx(
            _bounds(maya_om, gallery)
        )
        for attr in ("bodyTmp", "partTmp"):
            c.setAttr(f"{node}.{attr}", True)
        assert _bounds(maya_om, node) == pytest.approx(
            _bounds(maya_om, gallery)
        )
        for attr in ("bodyTmp", "partTmp"):
            c.setAttr(f"{node}.{attr}", False)
    _set_distances(c, maya_om, node, wideWidth=0)
    zero_width = _bounds(maya_om, node)
    c.setAttr(f"{node}.wide", False)
    assert _bounds(maya_om, node) == pytest.approx(zero_width)


def test_cross_arc_axial_remaps_both_planes_like_gallery(
    maya_cmds, maya_om, cross_arc
):
    c = maya_cmds
    node, *_ = cross_arc
    gallery = _controller(c, "mappedCrossArcAxial", "CrossArcAxial")
    for shape in (node, gallery):
        _set_distances(
            c,
            maya_om,
            shape,
            offset1P=0.75,
            offset1N=0.42,
            offset3P=0.91,
            offset3N=0.62,
            wideWidth=0.06,
        )
        c.setAttr(f"{shape}.axis1", 4)
        c.setAttr(f"{shape}.axis2", 3)
        c.setAttr(f"{shape}.arcAngle", 140)
        c.setAttr(f"{shape}.scale1P3", 0.75)
        c.setAttr(f"{shape}.scale3N1", 0.7)
        c.setAttr(f"{shape}.wide", True)
        c.setAttr(f"{shape}.offsetLine", True)
    # Gallery の両側オフセットから第2軸を等距離だけ平行移動する。
    _set_distances(c, maya_om, gallery, offset2P=0.8, offset2N=0.2)
    _set_distances(c, maya_om, node, offset2=0.3)
    c.setAttr(f"{node}.drawStyle", 1)
    c.setAttr(f"{gallery}.fill", True)
    assert _bounds(maya_om, node) == pytest.approx(_bounds(maya_om, gallery))


def test_deformable_cross_arc_axial_uses_each_deformation_mode(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableCrossArcAxial")
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx(
        (1, 1.5, 2.5, 1.5, 2.5, 3.5)
    )

    c.setAttr(f"{node}.deformType", 1)
    driver = c.createNode("transform", name="crossArcAxialScaleDriver")
    c.setAttr(f"{driver}.scale", -2, 0.5, 0.75)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    assert _bounds(maya_om, node) == pytest.approx(
        (-1, -0.25, -0.375, 0, 0.25, 0.375)
    )

    c.setAttr(f"{node}.deformType", 2)
    c.setAttr(f"{node}.deformQuatY", math.sin(math.pi / 4))
    c.setAttr(f"{node}.deformQuatW", math.cos(math.pi / 4))
    rotated = (-0.5, -0.5, -0.5, 0.5, 0.5, 0)
    assert _bounds(maya_om, node) == pytest.approx(rotated, abs=1e-9)

    c.setAttr(f"{node}.deformType", 3)
    c.setAttr(f"{node}.deformRotateY", 90)
    assert _bounds(maya_om, node) == pytest.approx(rotated, abs=1e-9)
