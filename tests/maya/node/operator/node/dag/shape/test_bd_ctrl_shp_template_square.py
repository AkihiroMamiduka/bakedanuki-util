# coding: utf-8
from __future__ import annotations

import pytest

from test_bd_controller_shape import _bounds, _load_bd_util_nodes

pytestmark = pytest.mark.maya

_TYPES = (
    ("bdCtrlShp_TemplateSquare", "bdCtrlShp_Square", 0x0014272D, "geometry"),
    (
        "bdCtrlShp_DeformableTemplateSquare",
        "bdCtrlShp_DeformableSquare",
        0x0014272E,
        "subscene",
    ),
)
_TEMPLATE_RENAMES = {
    "bodyTemplate": "bodyTmp",
    "templateRate": "rateTmp",
    "templateInvert": "invertTmp",
    "partTemplate": "partTmp",
    "finTemplate": "finTmp",
    "guideLineTemplate": "guideTmp",
    "offsetLineTemplate": "offsetTmp",
}
_TEMPLATE_TOGGLES = tuple(
    attr for attr in _TEMPLATE_RENAMES.values() if attr != "rateTmp"
)


@pytest.fixture
def create_shape(maya_cmds, new_scene):
    _load_bd_util_nodes(maya_cmds)

    def create(node_type):
        parent = maya_cmds.createNode("transform", name="squareControl")
        return maya_cmds.createNode(node_type, parent=parent)

    return create


@pytest.mark.parametrize("node_type, square_type, type_id, override", _TYPES)
def test_template_square_schema(
    maya_cmds, maya_om, create_shape, node_type, square_type, type_id, override
):
    shape = create_shape(node_type)
    square = create_shape(square_type)
    selection = maya_om.MSelectionList()
    selection.add(shape)

    assert (
        maya_om.MFnDependencyNode(selection.getDependNode(0)).typeId.id()
        == type_id
    )
    assert f"drawdb/{override}/{node_type}" in maya_cmds.getClassification(
        node_type
    )
    for previous, attr in _TEMPLATE_RENAMES.items():
        plug = f"{shape}.{attr}"
        assert (
            maya_cmds.attributeQuery(attr, node=shape, longName=True) == attr
        )
        assert (
            maya_cmds.attributeQuery(attr, node=shape, shortName=True) == attr
        )
        assert not maya_cmds.attributeQuery(attr, node=shape, connectable=True)
        assert not maya_cmds.getAttr(plug, keyable=True)
        assert maya_cmds.getAttr(plug, channelBox=True)
        assert (
            maya_cmds.attributeQuery(attr, node=square, longName=True) == attr
        )
        assert not maya_cmds.attributeQuery(previous, node=shape, exists=True)

    channels = maya_cmds.listAttr(shape, channelBox=True)
    drawing = channels.index("_________")
    template_separator = "___________"
    assert channels == maya_cmds.listAttr(square, channelBox=True)
    assert channels[drawing - len(_TEMPLATE_RENAMES) - 2 : drawing] == [
        "size",
        template_separator,
        *_TEMPLATE_RENAMES.values(),
    ]
    assert maya_cmds.getAttr(f"{shape}.{template_separator}", lock=True)

    for attr in _TEMPLATE_TOGGLES:
        assert maya_cmds.getAttr(f"{shape}.{attr}", type=True) == "bool"
        assert not maya_cmds.getAttr(f"{shape}.{attr}")
    assert maya_cmds.getAttr(f"{shape}.rateTmp") == pytest.approx(0.7)
    assert maya_cmds.attributeQuery("rateTmp", node=shape, range=True) == [
        0.0,
        1.0,
    ]
    assert (
        maya_cmds.attributeQuery("template", node=shape, shortName=True)
        == "tmp"
    )
    assert not maya_cmds.attributeQuery(
        "templateFill", node=shape, exists=True
    )
    assert maya_cmds.attributeQuery(
        "drawStyle", node=shape, listEnum=True
    ) == ["Line:Fill"]
    for attr in (
        "deformType",
        "deformMatrix",
        "deformScale",
        "deformQuat",
        "deformRotate",
        "deformRotateOrder",
    ):
        assert maya_cmds.attributeQuery(attr, node=shape, exists=True) == (
            override == "subscene"
        )


@pytest.mark.parametrize(
    ("node_type", "square_type"), [entry[:2] for entry in _TYPES]
)
@pytest.mark.parametrize("draw_style", (0, 1), ids=("line", "fill"))
def test_template_toggles_preserve_adjusted_square_bounds(
    maya_cmds, maya_om, create_shape, node_type, square_type, draw_style
):
    shape = create_shape(node_type)
    square = create_shape(square_type)
    assert _bounds(maya_om, shape) == pytest.approx(
        _bounds(maya_om, square), abs=1e-9
    )

    settings = {
        "drawStyle": draw_style,
        "wide": True,
        "wideWidth": 0.18,
        "offsetLine": True,
        "geoOffsetX": 0.25,
        "offset2": 0.15,
        "scale1P3": 1.25,
        "guideLine": True,
        "part": True,
        "partShape": 2,
        "partType": 1,
        "fin": True,
        "finOffsetH": 0.65,
    }
    for node in (shape, square):
        for attr, value in settings.items():
            maya_cmds.setAttr(f"{node}.{attr}", value)
    expected = pytest.approx(_bounds(maya_om, square), abs=1e-9)
    assert _bounds(maya_om, shape) == expected
    for attr in _TEMPLATE_TOGGLES:
        maya_cmds.setAttr(f"{shape}.{attr}", True)
    for rate in (0.0, 0.7, 1.0):
        maya_cmds.setAttr(f"{shape}.rateTmp", rate)
        assert _bounds(maya_om, shape) == expected


def test_deformable_template_square_keeps_deformation_and_undo(
    maya_cmds, maya_om, create_shape
):
    shape = create_shape("bdCtrlShp_DeformableTemplateSquare")
    driver = maya_cmds.createNode("transform", name="templateDriver")
    maya_cmds.setAttr(f"{shape}.deformType", 1)
    maya_cmds.setAttr(f"{driver}.scaleX", -2.0)
    maya_cmds.setAttr(f"{driver}.scaleZ", 1.5)
    maya_cmds.connectAttr(f"{driver}.scale", f"{shape}.deformScale")
    bounds = pytest.approx((-1.0, 0.0, -0.75, 1.0, 0.0, 0.75), abs=1e-9)

    maya_cmds.setAttr(f"{shape}.bodyTmp", True)
    assert maya_cmds.getAttr(f"{shape}.bodyTmp")
    assert _bounds(maya_om, shape) == bounds
    maya_cmds.undo()
    assert not maya_cmds.getAttr(f"{shape}.bodyTmp")
    assert _bounds(maya_om, shape) == bounds
    maya_cmds.redo()
    assert maya_cmds.getAttr(f"{shape}.bodyTmp")
    assert _bounds(maya_om, shape) == bounds
