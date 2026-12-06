"""標準 Cube の Part 属性・配置寸法・境界・履歴を検証する。"""

from __future__ import annotations

from itertools import product

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from test_bd_shp_l_cube_fin import (
    AFFINE,
    DEFAULT,
    NODE_TYPES,
    _bounds,
    _create,
    fin_scene,
)

pytestmark = pytest.mark.maya

PART_SHAPES = (
    "Arrow2D",
    "Arrow3D",
    "Triangle",
    "Square",
    "Diamond",
    "Circle",
    "Cube",
    "Octahedron",
    "Sphere",
    "Pyramid",
    "Cone",
)
PART_TYPES = ("AtEnd", "AtEnds")
PART_SPECS = (
    ("part", "bool", False),
    ("partShape", "enum", 0),
    ("partType", "enum", 0),
    ("partOffset", "doubleLinear", 0.0),
    ("partSize", "double", 1.0),
    ("partMainSize", "double", 1.0),
    ("partSubSize", "double", 0.5),
    ("partScaleL", "double", 1.0),
    ("partScaleW", "double", 1.0),
    ("partScaleH", "double", 1.0),
)


def _set_settings(shape, **settings):
    for attr, value in settings.items():
        cmds.setAttr(f"{shape}.{attr}", value)


@pytest.mark.parametrize("node_type", NODE_TYPES)
def test_part_static_attribute_contract(node_type):
    _, shape = _create(node_type)
    _, source = _create(node_type)
    for name, kind, default in PART_SPECS:
        plug = f"{shape}.{name}"
        assert cmds.attributeQuery(name, node=shape, shortName=True) == name
        assert cmds.getAttr(plug, type=True) == kind
        assert cmds.getAttr(plug) == default
        assert cmds.getAttr(plug, channelBox=True)
        assert not cmds.getAttr(plug, keyable=True)
        assert not cmds.attributeQuery(name, node=shape, connectable=True)
        assert cmds.attributeQuery(name, node=shape, storable=True)
        with pytest.raises(RuntimeError):
            cmds.connectAttr(f"{source}.{name}", plug)
        assert cmds.setKeyframe(shape, attribute=name, time=1) == 0

    assert cmds.attributeQuery("partShape", node=shape, listEnum=True) == [
        ":".join(PART_SHAPES)
    ]
    assert cmds.attributeQuery("partType", node=shape, listEnum=True) == [
        ":".join(PART_TYPES)
    ]
    assert not cmds.attributeQuery("partTemplate", node=shape, exists=True)


@pytest.mark.parametrize("node_type", NODE_TYPES)
@pytest.mark.parametrize("part", range(len(PART_SHAPES)), ids=PART_SHAPES)
def test_part_dimensions_are_independent_of_face_positions(node_type, part):
    """細い箱でもオフセットした各 Part の寸法が維持される。"""
    _, shape = _create(node_type)
    _set_settings(
        shape,
        offset1N=-1.0,
        offset1P=3.0,
        offset2N=-0.99,
        offset2P=1.01,
        offset3N=-5.485,
        offset3P=5.515,
    )
    body = _bounds(shape)
    _set_settings(
        shape,
        partShape=part,
        partSize=1.3,
        partScaleL=1.7,
        partScaleW=1.8,
        partScaleH=0.8,
        partOffset=4,
    )
    assert _bounds(shape) == body
    _set_settings(shape, part=True)

    length, width, height = 1.3 * 1.7, 1.3 * 1.8, 1.3 * 0.8
    if part <= 1:
        extent, half_width = 0.125 * length, 0.072 * width
        low_y, high_y = 1, 1 + (0.0625 * height if part == 1 else 0)
    else:
        extent = (0.1 if part in (2, 9, 10) else 0.05) * length
        half_width = 0.05 * width
        half_height = 0.05 * height if part >= 6 else 0
        low_y, high_y = 1 - half_height, 1 + half_height
    assert _bounds(shape) == pytest.approx(
        (
            body[0],
            min(body[1], low_y),
            min(body[2], 5.5 - half_width),
            7 + extent,
            max(body[4], high_y),
            max(body[5], 5.5 + half_width),
        ),
        abs=1e-9,
    )
    _set_settings(shape, part=False)
    assert _bounds(shape) == body
    assert cmds.getAttr(f"{shape}.partShape") == part


@pytest.mark.parametrize("node_type", NODE_TYPES)
def test_part_modes_and_zero_multipliers(node_type):
    _, shape = _create(node_type)
    body = _bounds(shape)
    _set_settings(shape, part=True, partShape=6, partSize=2, partOffset=0.5)
    at_end = _bounds(shape)
    assert at_end == pytest.approx((-0.5, -0.5, -0.5, 1.1, 0.5, 0.5))
    _set_settings(shape, partMainSize=0.0, partSubSize=0.5)
    assert _bounds(shape) == at_end
    _set_settings(shape, partType=1, partMainSize=1.0)
    assert _bounds(shape) == pytest.approx(
        (-1.05, -1.05, -1.05, 1.1, 1.05, 1.05)
    )
    _set_settings(shape, partMainSize=0.0)
    assert _bounds(shape) == pytest.approx(
        (-1.05, -1.05, -1.05, 0.5, 1.05, 1.05)
    )
    _set_settings(shape, partSubSize=0.0)
    assert _bounds(shape) == body
    _set_settings(shape, partType=0, partSize=0)
    assert _bounds(shape) == body
    _set_settings(shape, axisSwap=True, partSize=2, partType=1, partMainSize=1)
    swapped_primary = _bounds(shape)
    assert swapped_primary == pytest.approx((-0.5, -0.5, -0.5, 0.5, 1.1, 0.5))
    _set_settings(shape, partType=0, partMainSize=0)
    assert _bounds(shape) == swapped_primary


def test_part_uses_the_same_static_and_deform_transforms_as_the_body():
    _, shape = _create(NODE_TYPES[1])
    _set_settings(shape, part=True, partShape=6, partOffset=0.5, geoOffsetX=2)
    cmds.setAttr(f"{shape}.deformMatrix", *AFFINE, type="matrix")
    part_extents = ((0.95, 1.05), (-0.05, 0.05), (-0.05, 0.05))
    expected = om.MBoundingBox()
    for limits in (DEFAULT, part_extents):
        for x, y, z in product(*limits):
            expected.expand(om.MPoint(x + 2, y, z) * AFFINE)
    assert _bounds(shape) == pytest.approx(
        (*tuple(expected.min)[:3], *tuple(expected.max)[:3])
    )


@pytest.mark.parametrize("node_type", NODE_TYPES)
def test_part_hidden_edit_undo_duplicate_and_reload(node_type, tmp_path):
    parent, shape = _create(node_type)
    _set_settings(shape, partShape=1, partOffset=1.0, visibility=False)
    body = _bounds(shape)
    _set_settings(shape, part=True)
    enabled = _bounds(shape)
    assert enabled[3] == pytest.approx(1.625)
    cmds.undo()
    assert _bounds(shape) == body
    cmds.redo()
    assert _bounds(shape) == enabled

    duplicate = cmds.duplicate(parent)[0]
    duplicate_shape = cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )[0]
    assert _bounds(duplicate_shape) == enabled
    _set_settings(duplicate_shape, partOffset=2)
    assert _bounds(duplicate_shape)[3] == pytest.approx(2.625)
    assert _bounds(shape) == enabled

    path = str(tmp_path / "part.ma")
    cmds.file(rename=path)
    cmds.file(save=True, type="mayaAscii", force=True)
    cmds.file(path, open=True, force=True)
    assert _bounds(shape) == enabled
    assert _bounds(duplicate_shape)[3] == pytest.approx(2.625)
