# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_Sphere", "bdCtrlShp_Cube", "geometry", 0x00142739),
    (
        "bdCtrlShp_DeformableSphere",
        "bdCtrlShp_DeformableCube",
        "subscene",
        0x0014273A,
    ),
)
_STOCK = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)


@pytest.fixture(params=_TYPES, ids=("fixed", "deformable"))
def sphere(maya_cmds, new_scene, request):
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


def test_sphere_shares_cube_schema_and_has_the_fixed_diameter(
    maya_cmds, maya_om, sphere
):
    c = maya_cmds
    node, node_type, cube_type, override, type_id = sphere
    cube = c.createNode(cube_type)
    assert f"drawdb/{override}/{node_type}" in c.getClassification(node_type)
    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert set(c.listAttr(node)) == set(c.listAttr(cube))
    assert not c.attributeQuery("cornerWidth", node=node, exists=True)
    assert not c.attributeQuery("arcAngle", node=node, exists=True)
    assert c.getAttr(f"{node}.axis1") == 0
    assert c.getAttr(f"{node}.axis2") == 2
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _bounds(maya_om, node) == pytest.approx(_STOCK)


def test_sphere_asymmetric_offsets_follow_the_signed_basis(
    maya_cmds, maya_om, sphere
):
    c = maya_cmds
    node, *_ = sphere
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


def test_sphere_face_scaling_and_static_rotation_match_gallery(
    maya_cmds, maya_om, sphere
):
    c = maya_cmds
    node, *_ = sphere
    c.currentUnit(angle="deg")
    gallery = _controller(c, "gallerySphere", "Sphere")
    for shape in (node, gallery):
        _set_distances(
            c,
            maya_om,
            shape,
            offset1P=0.7,
            offset2N=0.43,
            offset3P=0.6,
            geoOffsetX=0.21,
        )
        c.setAttr(f"{shape}.axis1", 4)
        c.setAttr(f"{shape}.axis2", 1)
        c.setAttr(f"{shape}.axisSwap", True)
        c.setAttr(f"{shape}.scale1P2", 1.3)
        c.setAttr(f"{shape}.scale2N3", 0.8)
        c.setAttr(f"{shape}.axisRotate3", 15)
        c.setAttr(f"{shape}.geoRotateY", 21)
    reference = _bounds(maya_om, gallery)
    assert reference != pytest.approx(_STOCK)
    assert _bounds(maya_om, node) == pytest.approx(reference)


@pytest.mark.parametrize("style", (0, 1), ids=("line", "fill"))
def test_sphere_wide_width_does_not_expand_the_shell_bounds(
    maya_cmds, maya_om, sphere, style
):
    c = maya_cmds
    node, *_ = sphere
    c.setAttr(f"{node}.drawStyle", style)
    c.setAttr(f"{node}.wide", True)
    for width in (0.16, 0.8, 0):
        _set_distances(c, maya_om, node, wideWidth=width)
        visible_bounds = _bounds(maya_om, node)
        if style == 0 and width == 0.16:
            assert visible_bounds[:3] == pytest.approx(
                tuple(-value for value in visible_bounds[3:])
            )
            assert all(0 < value < 0.5 for value in visible_bounds[3:])
        else:
            assert visible_bounds == pytest.approx(_STOCK)
        c.setAttr(f"{node}.transparency", 1)
        assert _bounds(maya_om, node) == pytest.approx(visible_bounds)
        c.setAttr(f"{node}.transparency", 0)


def test_sphere_attachments_follow_the_axis_swap(maya_cmds, maya_om, sphere):
    c = maya_cmds
    node, *_ = sphere
    _set_distances(c, maya_om, node, partOffset=0.2, finOffsetH=0.8)
    c.setAttr(f"{node}.part", True)
    first = _bounds(maya_om, node)
    assert first[3] > 0.5 and first[4] == pytest.approx(0.5)
    c.setAttr(f"{node}.axisSwap", True)
    swapped = _bounds(maya_om, node)
    assert swapped[3] == pytest.approx(0.5) and swapped[4] > 0.5
    c.setAttr(f"{node}.partType", 1)
    both = _bounds(maya_om, node)
    assert all(
        low < -0.5 and high > 0.5 for low, high in zip(both[:3], both[3:])
    )
    c.setAttr(f"{node}.part", False)
    c.setAttr(f"{node}.axisSwap", False)
    c.setAttr(f"{node}.fin", True)
    assert _bounds(maya_om, node)[4] > 0.5


def test_deformable_sphere_uses_each_deformation_mode(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(angle="deg")
    node = c.createNode("bdCtrlShp_DeformableSphere")
    c.setAttr(f"{node}.drawStyle", 1)
    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(maya_om.MVector(1, 2, 3), maya_om.MSpace.kTransform)
    c.setAttr(f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix")
    assert _bounds(maya_om, node) == pytest.approx(
        (0.5, 1.5, 2.5, 1.5, 2.5, 3.5)
    )
    sheared = matrix.asMatrix()
    sheared.setElement(1, 0, 2)
    c.setAttr(f"{node}.deformMatrix", *list(sheared), type="matrix")
    radius_x = math.sqrt(5) / 2
    assert _bounds(maya_om, node) == pytest.approx(
        (1 - radius_x, 1.5, 2.5, 1 + radius_x, 2.5, 3.5)
    )

    c.setAttr(f"{node}.deformType", 1)
    _set_distances(c, maya_om, node, offset1P=0.8, offset1N=0.25)
    driver = c.createNode("transform", name="sphereScaleDriver")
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
