# coding: utf-8
from __future__ import annotations

import math

import pytest

from test_bd_controller_arc_contract import _controller
from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_PRESETS = ("ArcRadial", "ArcAxial")
_TEMPLATE_TOGGLES = ("bodyTmp", "invertTmp", "partTmp", "offsetTmp")


@pytest.fixture
def arc_pair(maya_cmds, new_scene):
    _load_bd_util_nodes(maya_cmds)

    def create(preset, *, deformable=False):
        parent = maya_cmds.createNode("transform", name="arcControl")
        prefix = "bdCtrlShp_Deformable" if deformable else "bdCtrlShp_"
        return (
            maya_cmds.createNode(prefix + preset, parent=parent),
            _controller(maya_cmds, "galleryArc", preset),
        )

    return create


@pytest.mark.parametrize("preset", _PRESETS)
@pytest.mark.parametrize("deformable", (False, True))
def test_arc_attributes_and_angle_match_the_gallery(
    maya_cmds, maya_om, arc_pair, preset, deformable
):
    arc, gallery = arc_pair(preset, deformable=deformable)
    assert maya_cmds.getAttr(f"{arc}.arcAngle") == pytest.approx(180.0)
    assert maya_cmds.getAttr(f"{arc}.arcAngle", type=True) == "doubleAngle"
    assert maya_cmds.attributeQuery("partType", node=arc, listEnum=True) == [
        "AtEnd:AtEnds:AtApex"
    ]
    assert maya_cmds.attributeQuery("drawStyle", node=arc, listEnum=True) == [
        "Line:Fill"
    ]
    for attr in ("arcAngle", "scale1P3", "scale1N3", "scale3P1", "scale3N1"):
        assert maya_cmds.attributeQuery(attr, node=arc, exists=True)
        assert not maya_cmds.attributeQuery(attr, node=arc, connectable=True)
        assert not maya_cmds.getAttr(f"{arc}.{attr}", keyable=True)
    for attr in ("fin", "guideLine", "partMainSize", "partSubSize"):
        assert not maya_cmds.attributeQuery(attr, node=arc, exists=True)
    for attr in (*_TEMPLATE_TOGGLES, "rateTmp"):
        assert maya_cmds.attributeQuery(attr, node=arc, shortName=True) == attr
        assert not maya_cmds.attributeQuery(attr, node=arc, connectable=True)
        assert not maya_cmds.getAttr(f"{arc}.{attr}", keyable=True)
        assert maya_cmds.getAttr(f"{arc}.{attr}", channelBox=True)
    for attr in _TEMPLATE_TOGGLES:
        assert not maya_cmds.getAttr(f"{arc}.{attr}")
    assert maya_cmds.getAttr(f"{arc}.rateTmp") == pytest.approx(0.7)
    assert maya_cmds.attributeQuery("rateTmp", node=arc, range=True) == [
        0.0,
        1.0,
    ]
    for attr in ("finTmp", "guideTmp", "templateFill"):
        assert not maya_cmds.attributeQuery(attr, node=arc, exists=True)
    assert maya_cmds.getAttr(f"{arc}.___________", lock=True)
    for attr in (
        "deformType",
        "deformMatrix",
        "deformScale",
        "deformQuat",
        "deformRotate",
        "deformRotateOrder",
    ):
        assert (
            maya_cmds.attributeQuery(attr, node=arc, exists=True) == deformable
        )

    assert _bounds(maya_om, arc) == pytest.approx(
        (0, 0, -0.5, 0.5, 0, 0.5), abs=1e-9
    )
    for angle in (0.0, 90.0, 180.0, 360.0):
        for shape in (arc, gallery):
            maya_cmds.setAttr(f"{shape}.arcAngle", angle)
            maya_cmds.setAttr(f"{shape}.part", angle == 0.0)
            maya_cmds.setAttr(f"{shape}.partType", 2)
        for filled in (False, True):
            maya_cmds.setAttr(f"{arc}.drawStyle", int(filled))
            maya_cmds.setAttr(f"{gallery}.fill", filled)
            assert _bounds(maya_om, arc) == pytest.approx(
                _bounds(maya_om, gallery), abs=1e-9
            ), (angle, filled)


@pytest.mark.parametrize("preset", _PRESETS)
def test_arc_wide_and_parts_match_the_gallery(
    maya_cmds, maya_om, arc_pair, preset
):
    arc, gallery = arc_pair(preset)
    for shape in (arc, gallery):
        maya_cmds.setAttr(f"{shape}.arcAngle", 100.0)
        maya_cmds.setAttr(f"{shape}.wideWidth", 0.12)
        maya_cmds.setAttr(f"{shape}.wide", True)
    maya_cmds.setAttr(f"{arc}.drawStyle", 1)
    maya_cmds.setAttr(f"{gallery}.fill", True)
    assert _bounds(maya_om, arc) == pytest.approx(
        _bounds(maya_om, gallery), abs=1e-9
    )
    assert _bounds(maya_om, arc)[4] == pytest.approx(
        0.06 if preset == "ArcAxial" else 0.0
    )

    for shape in (arc, gallery):
        maya_cmds.setAttr(f"{shape}.part", True)
        maya_cmds.setAttr(f"{shape}.partOffset", 0.19)
        maya_cmds.setAttr(f"{shape}.partSize", 1.3)
        maya_cmds.setAttr(f"{shape}.partScaleL", 1.2)
        maya_cmds.setAttr(f"{shape}.partScaleW", 0.9)
    for part in range(11):
        placement = part % 3
        filled = part % 2 == 0
        for shape in (arc, gallery):
            maya_cmds.setAttr(f"{shape}.partShape", part)
            maya_cmds.setAttr(f"{shape}.partType", placement)
        maya_cmds.setAttr(f"{arc}.drawStyle", int(filled))
        maya_cmds.setAttr(f"{gallery}.fill", filled)
        assert _bounds(maya_om, arc) == pytest.approx(
            _bounds(maya_om, gallery), abs=1e-9
        ), (part, placement, filled)


@pytest.mark.parametrize("preset", _PRESETS)
def test_arc_offset_and_face_scale_match_the_gallery(
    maya_cmds, maya_om, arc_pair, preset
):
    arc, gallery = arc_pair(preset)
    settings = {
        "axis1": 4,
        "axis2": 3,
        "arcAngle": 140.0,
        "offset1P": 0.75,
        "offset1N": 0.42,
        "offset3P": 0.91,
        "offset3N": 0.62,
        "scale1P3": 0.75,
        "scale1N3": 1.31,
        "scale3P1": 1.2,
        "scale3N1": 0.7,
        "wide": True,
        "wideWidth": 0.06,
        "part": True,
        "partShape": 3,
        "partType": 1,
        "offsetLine": True,
    }
    for shape in (arc, gallery):
        for attr, value in settings.items():
            maya_cmds.setAttr(f"{shape}.{attr}", value)
    maya_cmds.setAttr(f"{arc}.offset2", 0.3)
    # Gallery の第2軸の両端を同じ距離だけ動かし、軸方向の幅を保つ。
    maya_cmds.setAttr(f"{gallery}.offset2P", 0.8)
    maya_cmds.setAttr(f"{gallery}.offset2N", 0.2)
    maya_cmds.setAttr(f"{arc}.drawStyle", 1)
    maya_cmds.setAttr(f"{gallery}.fill", True)
    assert _bounds(maya_om, arc) == pytest.approx(
        _bounds(maya_om, gallery), abs=1e-9
    )


@pytest.mark.parametrize("preset", _PRESETS)
@pytest.mark.parametrize("deformable", (False, True))
@pytest.mark.parametrize("draw_style", (0, 1), ids=("line", "fill"))
def test_arc_templates_preserve_bounds(
    maya_cmds, maya_om, arc_pair, preset, deformable, draw_style
):
    arc, _ = arc_pair(preset, deformable=deformable)
    settings = {
        "drawStyle": draw_style,
        "wide": True,
        "part": True,
        "partShape": 2,
        "offsetLine": True,
        "geoOffsetX": 0.25,
    }
    for attr, value in settings.items():
        maya_cmds.setAttr(f"{arc}.{attr}", value)
    for angle, width, placement in (
        (0.0, 0.12, 2),
        (100.0, 0.12, 1),
        (180.0, 0.0, 0),
        (360.0, 0.12, 2),
    ):
        maya_cmds.setAttr(f"{arc}.arcAngle", angle)
        maya_cmds.setAttr(f"{arc}.wideWidth", width)
        maya_cmds.setAttr(f"{arc}.partType", placement)
        for attr in _TEMPLATE_TOGGLES:
            maya_cmds.setAttr(f"{arc}.{attr}", False)
        expected = pytest.approx(_bounds(maya_om, arc), abs=1e-9)
        for attr in ("bodyTmp", "partTmp", "offsetTmp"):
            maya_cmds.setAttr(f"{arc}.{attr}", True)
            assert _bounds(maya_om, arc) == expected
        for rate, invert in ((0.0, False), (0.7, True), (1.0, False)):
            maya_cmds.setAttr(f"{arc}.rateTmp", rate)
            maya_cmds.setAttr(f"{arc}.invertTmp", invert)
            assert _bounds(maya_om, arc) == expected


@pytest.mark.parametrize("preset", _PRESETS)
def test_arc_deformation_modes_update_local_bounds(
    maya_cmds, maya_om, arc_pair, preset
):
    arc, _ = arc_pair(preset, deformable=True)
    translate = maya_om.MTransformationMatrix()
    translate.setTranslation(
        maya_om.MVector(0, 2, 3), maya_om.MSpace.kTransform
    )
    maya_cmds.setAttr(
        f"{arc}.deformMatrix", *list(translate.asMatrix()), type="matrix"
    )
    assert _bounds(maya_om, arc) == pytest.approx(
        (0, 2, 2.5, 0.5, 2, 3.5), abs=1e-9
    )

    maya_cmds.setAttr(f"{arc}.deformType", 1)
    driver = maya_cmds.createNode("transform", name="arcScaleDriver")
    maya_cmds.setAttr(f"{driver}.scaleX", -2.0)
    maya_cmds.setAttr(f"{driver}.scaleZ", 0.5)
    maya_cmds.connectAttr(f"{driver}.scale", f"{arc}.deformScale")
    assert _bounds(maya_om, arc) == pytest.approx(
        (-1, 0, -0.25, 0, 0, 0.25), abs=1e-9
    )

    maya_cmds.setAttr(f"{arc}.deformType", 2)
    maya_cmds.setAttr(f"{arc}.deformQuatY", math.sin(math.pi / 4))
    maya_cmds.setAttr(f"{arc}.deformQuatW", math.cos(math.pi / 4))
    rotated = (-0.5, 0, -0.5, 0.5, 0, 0)
    assert _bounds(maya_om, arc) == pytest.approx(rotated, abs=1e-9)

    maya_cmds.setAttr(f"{arc}.deformType", 3)
    maya_cmds.setAttr(f"{arc}.deformRotateY", 90.0)
    assert _bounds(maya_om, arc) == pytest.approx(rotated, abs=1e-9)
