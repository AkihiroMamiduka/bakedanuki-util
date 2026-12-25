# coding: utf-8
from __future__ import annotations

import os
from contextlib import suppress
from itertools import product
from pathlib import Path

import pytest

import bd_util as bdu

pytestmark = pytest.mark.maya

_REGISTERED_NODE_ID_START = 0x00142680
_REGISTERED_NODE_ID_END = 0x0014277F
_FOCUS_BOX_TYPE = "bdCtrlShp_FocusBoundingBox"
_DEFORMABLE_FOCUS_BOX_TYPE = "bdCtrlShp_DeformableFocusBoundingBox"
_FOCUS_BOX_TYPES = (_FOCUS_BOX_TYPE, _DEFORMABLE_FOCUS_BOX_TYPE)
_FIXED_CUBE_TYPE = "bdCtrlShp_Cube"
_DEFORMABLE_CUBE_TYPE = "bdCtrlShp_DeformableCube"
_CUBE_TYPES = (_FIXED_CUBE_TYPE, _DEFORMABLE_CUBE_TYPE)
_CUBE_BOUNDS = (-0.5, -0.5, -0.5, 0.5, 0.5, 0.5)
_DEFORMABLE_COLOR_CUBE_TYPE = "bdCtrlShp_DeformableColorCube"
_COLOR_CUBE_TYPES = {
    "bdCtrlShp_ColorCube": ("geometry", 0x00142727),
    _DEFORMABLE_COLOR_CUBE_TYPE: ("subscene", 0x00142728),
}
_ADDITIONAL_COLOR_SHAPE_TYPES = {
    "bdCtrlShp_ColorCornerCube": ("geometry", 0x00142731),
    "bdCtrlShp_DeformableColorCornerCube": ("subscene", 0x00142732),
    "bdCtrlShp_ColorCrossLine3Axis": ("geometry", 0x00142733),
    "bdCtrlShp_DeformableColorCrossLine3Axis": ("subscene", 0x00142734),
    "bdCtrlShp_ColorSphere": ("geometry", 0x00142735),
    "bdCtrlShp_DeformableColorSphere": ("subscene", 0x00142736),
}
_ARC_TYPE_IDS = {
    "bdCtrlShp_ArcRadial": 0x00142729,
    "bdCtrlShp_DeformableArcRadial": 0x0014272A,
    "bdCtrlShp_ArcAxial": 0x0014272B,
    "bdCtrlShp_DeformableArcAxial": 0x0014272C,
}
_CIRCLE_TYPES = {
    "bdCtrlShp_Circle": ("geometry", 0x00142737),
    "bdCtrlShp_DeformableCircle": ("subscene", 0x00142738),
}
_SPHERE_TYPES = {
    "bdCtrlShp_Sphere": ("geometry", 0x00142739),
    "bdCtrlShp_DeformableSphere": ("subscene", 0x0014273A),
}
_DIAMOND_TYPES = {
    "bdCtrlShp_Diamond": ("geometry", 0x0014273B),
    "bdCtrlShp_DeformableDiamond": ("subscene", 0x0014273C),
}
_GEAR_TYPES = {
    "bdCtrlShp_Gear": ("geometry", 0x0014275F),
    "bdCtrlShp_DeformableGear": ("subscene", 0x00142760),
}
_TRIANGLE_TYPES = {
    "bdCtrlShp_Triangle": ("geometry", 0x0014273D),
    "bdCtrlShp_DeformableTriangle": ("subscene", 0x0014273E),
}
_OCTAHEDRON_TYPES = {
    "bdCtrlShp_Octahedron": ("geometry", 0x0014273F),
    "bdCtrlShp_DeformableOctahedron": ("subscene", 0x00142740),
}
_CYLINDER_TYPES = {
    "bdCtrlShp_Cylinder": ("geometry", 0x00142741),
    "bdCtrlShp_DeformableCylinder": ("subscene", 0x00142742),
}
_CAPSULE_TYPES = {
    "bdCtrlShp_Capsule": ("geometry", 0x00142743),
    "bdCtrlShp_DeformableCapsule": ("subscene", 0x00142744),
}
_CROSS_ARC_TYPES = {
    "bdCtrlShp_CrossArcRadial": ("geometry", 0x00142745),
    "bdCtrlShp_DeformableCrossArcRadial": ("subscene", 0x00142746),
    "bdCtrlShp_CrossArcAxial": ("geometry", 0x00142747),
    "bdCtrlShp_DeformableCrossArcAxial": ("subscene", 0x00142748),
}
_ARROW_TYPES = {
    "bdCtrlShp_ArrowPlanar": ("geometry", 0x00142749),
    "bdCtrlShp_DeformableArrowPlanar": ("subscene", 0x0014274A),
    "bdCtrlShp_SquareArrowPlanar": ("geometry", 0x0014274B),
    "bdCtrlShp_DeformableSquareArrowPlanar": ("subscene", 0x0014274C),
    "bdCtrlShp_DiamondArrowPlanar": ("geometry", 0x0014274D),
    "bdCtrlShp_DeformableDiamondArrowPlanar": ("subscene", 0x0014274E),
    "bdCtrlShp_CircleArrowPlanar": ("geometry", 0x0014274F),
    "bdCtrlShp_DeformableCircleArrowPlanar": ("subscene", 0x00142750),
    "bdCtrlShp_SquareArrowAxial": ("geometry", 0x00142751),
    "bdCtrlShp_DeformableSquareArrowAxial": ("subscene", 0x00142752),
    "bdCtrlShp_DiamondArrowAxial": ("geometry", 0x00142753),
    "bdCtrlShp_DeformableDiamondArrowAxial": ("subscene", 0x00142754),
    "bdCtrlShp_CircleArrowAxial": ("geometry", 0x00142755),
    "bdCtrlShp_DeformableCircleArrowAxial": ("subscene", 0x00142756),
    "bdCtrlShp_ArrowSpatial": ("geometry", 0x00142757),
    "bdCtrlShp_DeformableArrowSpatial": ("subscene", 0x00142758),
    "bdCtrlShp_SquareArrowSpatial": ("geometry", 0x00142759),
    "bdCtrlShp_DeformableSquareArrowSpatial": ("subscene", 0x0014275A),
    "bdCtrlShp_DiamondArrowSpatial": ("geometry", 0x0014275B),
    "bdCtrlShp_DeformableDiamondArrowSpatial": ("subscene", 0x0014275C),
    "bdCtrlShp_CircleArrowSpatial": ("geometry", 0x0014275D),
    "bdCtrlShp_DeformableCircleArrowSpatial": ("subscene", 0x0014275E),
}
_CROSS_LINE_TYPES = {
    "bdCtrlShp_CrossLine": ("geometry", 0x0014272D),
    "bdCtrlShp_DeformableCrossLine": ("subscene", 0x0014272E),
    "bdCtrlShp_CrossLine3Axis": ("geometry", 0x0014272F),
    "bdCtrlShp_DeformableCrossLine3Axis": ("subscene", 0x00142730),
}
_FIXED_LINE_TYPE = "bdCtrlShp_Line"
_DEFORMABLE_LINE_TYPE = "bdCtrlShp_DeformableLine"
_LINE_TYPES = {
    _FIXED_LINE_TYPE: ("geometry", 0x00142725),
    _DEFORMABLE_LINE_TYPE: ("subscene", 0x00142726),
}
_LINE_BOUNDS = (-0.5, 0.0, 0.0, 0.5, 0.0, 0.0)
_LINE_TEMPLATE_ATTRIBUTES = (
    "bodyTmp",
    "rateTmp",
    "invertTmp",
    "partTmp",
    "finTmp",
    "guideTmp",
    "offsetTmp",
)
_LINE_STATIC_ATTRIBUTES = {
    "axis1",
    "axis2",
    "offset1P",
    "offset1N",
    "fin",
    "finType",
    "finOffsetH",
    "finScaleW",
    "part",
    "partShape",
    "partType",
    "partOffset",
    "partSize",
    "partMainSize",
    "partSubSize",
    "partScaleL",
    "partScaleW",
    "partScaleH",
    "wide",
    "wideWidth",
    "guideLine",
    "offsetLine",
    "rootSize",
    "size",
    *_LINE_TEMPLATE_ATTRIBUTES,
}
for _transform in ("Offset", "Rotate"):
    _LINE_STATIC_ATTRIBUTES.update(
        f"geo{_transform}{suffix}" for suffix in ("", "X", "Y", "Z")
    )
    _LINE_STATIC_ATTRIBUTES.update(
        f"axis{_transform}{suffix}" for suffix in ("", "1", "2", "3")
    )
_LINE_TEMPLATE_SEPARATOR = "__________"
_LINE_SEPARATORS = {"_" * count for count in range(1, 9)} | {
    _LINE_TEMPLATE_SEPARATOR
}
_FIXED_SQUARE_TYPE = "bdCtrlShp_Square"
_DEFORMABLE_SQUARE_TYPE = "bdCtrlShp_DeformableSquare"
_ADJUSTABLE_SQUARE_TYPES = (_FIXED_SQUARE_TYPE, _DEFORMABLE_SQUARE_TYPE)
_SQUARE_TYPES = {
    _FIXED_SQUARE_TYPE: ("geometry", 0x00142723),
    _DEFORMABLE_SQUARE_TYPE: ("subscene", 0x00142724),
}
_SQUARE_BOUNDS = (-0.5, 0.0, -0.5, 0.5, 0.0, 0.5)
_SQUARE_TEMPLATE_ATTRIBUTES = (
    "bodyTmp",
    "rateTmp",
    "invertTmp",
    "partTmp",
    "finTmp",
    "guideTmp",
    "offsetTmp",
)
_SQUARE_STATIC_ATTRIBUTES = {
    *_SQUARE_TEMPLATE_ATTRIBUTES,
    "axis1",
    "axis2",
    "offset1P",
    "offset1N",
    "offset2",
    "offset3P",
    "offset3N",
    "scale1P3",
    "scale1N3",
    "scale3P1",
    "scale3N1",
    "fin",
    "finType",
    "finOffsetH",
    "finScaleW",
    "part",
    "partShape",
    "partType",
    "partOffset",
    "partSize",
    "partMainSize",
    "partSubSize",
    "partScaleL",
    "partScaleW",
    "partScaleH",
    "wide",
    "wideWidth",
    "guideLine",
    "offsetLine",
    "rootSize",
    "size",
}
for _transform in ("Offset", "Rotate", "Scale"):
    _SQUARE_STATIC_ATTRIBUTES.update(
        f"geo{_transform}{suffix}" for suffix in ("", "X", "Y", "Z")
    )
    _SQUARE_STATIC_ATTRIBUTES.update(
        f"axis{_transform}{suffix}" for suffix in ("", "1", "2", "3")
    )
_SQUARE_SEPARATORS = {"_" * count for count in range(1, 10)} | {"___________"}
_CONTROLLER_DRAW_ATTRIBUTES = (
    "drawOnTop",
    "transparency",
    "drawStyle",
    "drawWidth",
)
_DEFORMATION_INPUTS = {
    "deformScale",
    "deformScaleX",
    "deformScaleY",
    "deformScaleZ",
    "deformQuat",
    "deformQuatX",
    "deformQuatY",
    "deformQuatZ",
    "deformQuatW",
    "deformRotate",
    "deformRotateX",
    "deformRotateY",
    "deformRotateZ",
    "deformRotateOrder",
}


def _load_bd_util_nodes(maya_cmds) -> str:
    default_path = (
        Path(__file__).resolve().parents[6]
        / "bakedanuki"
        / "bakedanuki-util"
        / "plug-ins"
        / "maya2025"
        / "bdUtilNodes.mll"
    )
    plugin_path = Path(
        os.environ.get("BD_UTIL_NODES_PLUGIN_PATH", default_path)
    )
    if not plugin_path.is_file():
        pytest.skip(
            "bdUtilNodes.mll is not built. "
            "Run scripts/build-native-maya2025.cmd first."
        )

    maya_cmds.loadPlugin(str(plugin_path), quiet=True)
    return plugin_path.stem


def _local_bounds(maya_om, node):
    selection = maya_om.MSelectionList()
    selection.add(node)
    box = maya_om.MFnDagNode(selection.getDagPath(0)).boundingBox
    return (*tuple(box.min)[:3], *tuple(box.max)[:3])


def _assert_deformation_attributes(c, parent, shape, fixed_type, separator):
    node = shape.full_path
    fixed = c.createNode(fixed_type)
    fixed_channels = c.listAttr(fixed, channelBox=True)
    axis_index = fixed_channels.index("axis1")
    assert c.listAttr(node, channelBox=True) == [
        *fixed_channels[:axis_index],
        "deformType",
        separator,
        *fixed_channels[axis_index:],
    ]
    extra = {"deformMatrix", "deformType", separator, *_DEFORMATION_INPUTS}
    assert set(c.listAttr(node)) == set(c.listAttr(fixed)) | extra
    assert not hasattr(type(shape), separator)
    assert c.attributeQuery(separator, node=node, listEnum=True) == ["-" * 35]
    assert c.getAttr(f"{node}.{separator}", lock=True)
    assert not c.getAttr(f"{node}.{separator}", keyable=True)
    for flag in ("connectable", "storable"):
        assert not c.attributeQuery(separator, node=node, **{flag: True})

    mode = f"{node}.deformType"
    assert c.attributeQuery("deformType", node=node, listEnum=True) == [
        "Matrix:Scale:Quat:Rotate"
    ]
    assert shape.deformType.get() == shape.deformType.MATRIX == 0
    assert not c.getAttr(mode, keyable=True)
    assert c.attributeQuery("deformType", node=node, storable=True)
    assert not c.attributeQuery("deformType", node=node, connectable=True)
    with pytest.raises(RuntimeError):
        c.connectAttr(f"{parent.full_path}.rotateOrder", mode)
    with suppress(RuntimeError):
        c.setKeyframe(mode, time=1, value=0)
    assert not c.keyframe(mode, query=True, keyframeCount=True)

    assert shape.deformScale.get() == bdu.Double3(1.0, 1.0, 1.0)
    assert shape.deformQuat.get() == bdu.Quat()
    assert shape.deformRotate.get() == bdu.DoubleAngle3(0.0, 0.0, 0.0)
    assert shape.deformRotateOrder.get() == shape.deformRotateOrder.XYZ == 0
    assert c.attributeQuery("deformRotateOrder", node=node, listEnum=True) == [
        "xyz:yzx:zxy:xzy:yxz:zyx"
    ]
    for attr in extra:
        assert c.attributeQuery(attr, node=node, shortName=True) == attr
    for attr in (*_DEFORMATION_INPUTS, "deformMatrix"):
        for flag in ("storable", "connectable", "writable"):
            assert c.attributeQuery(attr, node=node, **{flag: True})
    return extra


def _framed_x(maya_cmds, maya_om):
    maya_cmds.viewFit("frontShape", animate=False, noChildren=True)
    x, _, _ = maya_cmds.xform(
        "front", query=True, worldSpace=True, translation=True
    )
    return maya_om.MDistance.uiToInternal(x)


def test_plugin_metadata_matches_runtime(maya_cmds):
    plugin_name = _load_bd_util_nodes(maya_cmds)

    assert (
        maya_cmds.pluginInfo(plugin_name, query=True, version=True)
        == bdu.__version__
    )
    assert maya_cmds.pluginInfo(
        plugin_name, query=True, apiVersion=True
    ) == str(maya_cmds.about(apiVersion=True))


def test_node_type_ids_are_unique_and_in_registered_block(maya_cmds, maya_om):
    plugin_name = _load_bd_util_nodes(maya_cmds)
    node_types = maya_cmds.pluginInfo(plugin_name, query=True, dependNode=True)

    assert len(node_types) == 224
    assert {
        *_ARC_TYPE_IDS,
        *_ARROW_TYPES,
        *_CIRCLE_TYPES,
        *_ADDITIONAL_COLOR_SHAPE_TYPES,
        *_COLOR_CUBE_TYPES,
        *_CROSS_LINE_TYPES,
        *_CROSS_ARC_TYPES,
        *_CUBE_TYPES,
        *_CAPSULE_TYPES,
        *_CYLINDER_TYPES,
        *_DIAMOND_TYPES,
        *_GEAR_TYPES,
        *_LINE_TYPES,
        *_OCTAHEDRON_TYPES,
        *_SQUARE_TYPES,
        *_SPHERE_TYPES,
        *_TRIANGLE_TYPES,
        *_FOCUS_BOX_TYPES,
        "bdCtrlShp_Gallery",
    }.issubset(node_types)
    assert {
        "bdControllerShape",
        "bdCtrlShpL_Cube",
        "bdCtrlShpL_DeformableCube",
        "bdCtrlShpL_FocusBoundingBox",
        "bdCtrlShpF_Cube",
        "bdCtrlShpF_DeformableCube",
        "bdCtrlShpF_SimpleCube",
        "bdCtrlShpF_DeformableSimpleCube",
        "bdShpL_FocusBoundingCrossLine3Axis",
        "bdShpL_FocusBoundingCrossLine",
        "bdShpL_FocusBoundingSquare",
        "bdShpL_Cube",
        "bdShpL_DeformableCube",
        "bdCtrlShpL_CustomCube",
        "bdCtrlShpL_DeformableCustomCube",
        "bdCtrlShpL_SimpleCube",
        "bdCtrlShpL_DeformableSimpleCube",
        "bdCtrlShp_SimpleSquare",
        "bdCtrlShp_DeformableSimpleSquare",
        "bdCtrlShp_TemplateSquare",
        "bdCtrlShp_DeformableTemplateSquare",
    }.isdisjoint(node_types)

    type_ids = [
        maya_om.MNodeClass(node_type).typeId.id() for node_type in node_types
    ]
    assert len(type_ids) == len(set(type_ids))
    assert set(range(0x00142770, 0x00142776)).isdisjoint(type_ids)
    assert maya_om.MNodeClass("bdCtrlShp_Gallery").typeId.id() == 0x0014271F
    for shape_type, shape_id in _ARC_TYPE_IDS.items():
        assert maya_om.MNodeClass(shape_type).typeId.id() == shape_id
    for shape_type, (classification, type_id) in (
        _ARROW_TYPES
        | _CIRCLE_TYPES
        | _SPHERE_TYPES
        | _DIAMOND_TYPES
        | _GEAR_TYPES
        | _TRIANGLE_TYPES
        | _OCTAHEDRON_TYPES
        | _CYLINDER_TYPES
        | _CAPSULE_TYPES
        | _CROSS_ARC_TYPES
        | _CROSS_LINE_TYPES
        | _ADDITIONAL_COLOR_SHAPE_TYPES
    ).items():
        assert maya_om.MNodeClass(shape_type).typeId.id() == type_id
        assert (
            f"drawdb/{classification}/{shape_type}"
            in maya_cmds.getClassification(shape_type)
        )
    assert all(
        _REGISTERED_NODE_ID_START <= type_id <= _REGISTERED_NODE_ID_END
        for type_id in type_ids
    )


@pytest.mark.parametrize(
    "node_type",
    (
        "bdCtrlShp_Gallery",
        *_FOCUS_BOX_TYPES,
        *_ARC_TYPE_IDS,
        *_ARROW_TYPES,
        *_CIRCLE_TYPES,
        *_DIAMOND_TYPES,
        *_GEAR_TYPES,
        *_ADDITIONAL_COLOR_SHAPE_TYPES,
        *_COLOR_CUBE_TYPES,
        *_CROSS_LINE_TYPES,
        *_CROSS_ARC_TYPES,
        *_CUBE_TYPES,
        *_CAPSULE_TYPES,
        *_CYLINDER_TYPES,
        *_OCTAHEDRON_TYPES,
        *_SQUARE_TYPES,
        *_SPHERE_TYPES,
        *_TRIANGLE_TYPES,
    ),
)
def test_controller_custom_attributes_use_long_names(maya_cmds, node_type):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(node_type)
    inherited = set(c.listAttr(c.createNode("locator")))
    attributes = set(c.listAttr(node)) - inherited
    assert attributes
    for attribute in attributes:
        assert (
            c.attributeQuery(attribute, node=node, shortName=True) == attribute
        )
    assert c.attributeQuery("visibility", node=node, shortName=True) == "v"


@pytest.mark.parametrize(
    "node_type",
    ("bdCtrlShp_CrossLine3Axis", "bdCtrlShp_DeformableCrossLine3Axis"),
)
def test_cross_line3_axis_node_operator(maya_cmds, new_scene, node_type):
    _load_bd_util_nodes(maya_cmds)
    modifier = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=modifier)
    parent, shape = getattr(bd_nodes.create.with_transform, node_type)(
        name="cross_line3_axis_ctrl"
    )
    modifier.do_it_dag()

    assert type(shape) is bdu.node_types.resolve(node_type)
    assert maya_cmds.nodeType(shape.full_path) == node_type
    assert shape.parent is not None
    assert shape.parent.m_obj == parent.m_obj
    assert (
        getattr(bd_nodes.existing, node_type)(shape.full_path).m_obj
        == shape.m_obj
    )


@pytest.mark.parametrize("node_type", _COLOR_CUBE_TYPES)
def test_color_cube_default_schema_and_bounds(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    classification, type_id = _COLOR_CUBE_TYPES[node_type]
    modifier = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=modifier)
    parent, shape = getattr(bd_nodes.create.with_transform, node_type)(
        name="color_cube_ctrl"
    )
    modifier.do_it_dag()
    node = shape.full_path

    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert f"drawdb/{classification}/{node_type}" in c.getClassification(
        node_type
    )
    assert type(shape) is bdu.node_types.resolve(node_type)
    assert getattr(bd_nodes.existing, node_type)(node).m_obj == shape.m_obj
    inherited = set(c.listAttr(c.createNode("locator")))
    cube = c.createNode(_FIXED_CUBE_TYPE)
    expected_attrs = (
        set(c.listAttr(cube))
        - inherited
        - {
            "geoRotate",
            "geoRotateX",
            "geoRotateY",
            "geoRotateZ",
            "axisRotate",
            "axisRotate1",
            "axisRotate2",
            "axisRotate3",
        }
    )
    draw_order = ("drawOnTop", "transparency", "drawStyle", "drawWidth")
    connected_draw_attrs = {"drawOnTop", "transparency", "drawWidth"}
    static_attrs = expected_attrs - connected_draw_attrs
    if node_type == _DEFORMABLE_COLOR_CUBE_TYPE:
        expected_attrs.update(
            ("deformScale", "deformScaleX", "deformScaleY", "deformScaleZ")
        )
    assert set(c.listAttr(node)) - inherited == expected_attrs
    assert (
        tuple(name for name in c.listAttr(node) if name in draw_order)
        == draw_order
    )
    for name in static_attrs:
        assert not c.attributeQuery(name, node=node, connectable=True)
        assert not c.getAttr(f"{node}.{name}", keyable=True)
    for name in connected_draw_attrs:
        assert c.attributeQuery(name, node=node, connectable=True)
        assert c.getAttr(f"{node}.{name}", type=True) == c.getAttr(
            f"{cube}.{name}", type=True
        )
        assert c.getAttr(f"{node}.{name}") == c.getAttr(f"{cube}.{name}")
        assert c.getAttr(f"{node}.{name}", channelBox=True) == c.getAttr(
            f"{cube}.{name}", channelBox=True
        )
    for name in (
        "geoOffset",
        "axisOffset",
        "geoScale",
        "axisScale",
        "size",
        "rootSize",
    ):
        assert c.getAttr(f"{node}.{name}") == c.getAttr(f"{cube}.{name}")
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert not c.attributeQuery("drawStyle", node=node, connectable=True)
    assert shape.drawStyle.get() == 0
    assert _local_bounds(maya_om, node) == _CUBE_BOUNDS
    c.setAttr(f"{node}.drawStyle", 1)
    assert _local_bounds(maya_om, node) == _CUBE_BOUNDS
    c.setAttr(f"{parent.full_path}.scale", 2, 3, 4)
    convert = maya_om.MDistance.internalToUI
    assert c.exactWorldBoundingBox(node) == pytest.approx(
        tuple(convert(value) for value in (-1, -1.5, -2, 1, 1.5, 2))
    )


@pytest.mark.parametrize("node_type", _COLOR_CUBE_TYPES)
def test_color_cube_draw_attributes_animate_without_changing_bounds(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm")
    shape = c.createNode(node_type)
    c.setAttr(f"{shape}.offset1P", 1.5)
    c.setAttr(f"{shape}.fin", True)
    bounds = _local_bounds(maya_om, shape)
    assert bounds[3] == 1.5 and bounds[4] > 0.5
    attributes = ("drawOnTop", "transparency", "drawWidth")
    default = (False, 0.0, 1.0)
    edited = (True, 1.0, 4.5)
    for attribute, initial, final in zip(attributes, default, edited):
        c.setKeyframe(shape, attribute=attribute, time=1, value=initial)
        c.setKeyframe(shape, attribute=attribute, time=8, value=final)
    for frame, values in ((1, default), (8, edited), (1, default)):
        c.currentTime(frame)
        assert (
            tuple(c.getAttr(f"{shape}.{attr}") for attr in attributes)
            == values
        )
        assert _local_bounds(maya_om, shape) == bounds


@pytest.mark.parametrize("node_type", _COLOR_CUBE_TYPES)
def test_color_cube_static_shape_uses_selected_axes_and_fixed_faces(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm")
    shape = c.createNode(node_type)
    c.setAttr(f"{shape}.axis1", 4)
    c.setAttr(f"{shape}.axisOffset1", 0.25)
    c.setAttr(f"{shape}.axisScale1", -2)
    c.setAttr(f"{shape}.geoOffsetX", 0.75)
    c.setAttr(f"{shape}.geoScaleX", -3)
    expected = (-0.75, -0.5, -0.75, 2.25, 0.5, 1.25)
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    c.setAttr(f"{shape}.axis1", 1)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-3, -0.5, -0.5, 3, 0.5, 0.5)
    )
    c.undo()
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    c.redo()
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-3, -0.5, -0.5, 3, 0.5, 0.5)
    )
    assert c.getAttr(f"{shape}.axisScale1") == -2
    assert c.getAttr(f"{shape}.geoScaleX") == -3

    shape = c.createNode(node_type)
    c.setAttr(f"{shape}.axis1", 4)
    c.setAttr(f"{shape}.offset1P", -1.25)
    c.setAttr(f"{shape}.offset1N", -0.25)
    c.setAttr(f"{shape}.scale1P2", -2)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-1.25, -1, -0.5, 0.25, 1, 0.5)
    )
    c.setAttr(f"{shape}.geoScaleZ", 0)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-1.25, -1, 0, 0.25, 1, 0)
    )
    assert c.getAttr(f"{shape}.offset1P") == -1.25
    assert c.getAttr(f"{shape}.scale1P2") == -2


@pytest.mark.parametrize("node_type", _COLOR_CUBE_TYPES)
def test_color_cube_static_additions_follow_shape_and_deform_scale(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm")
    shape = c.ls(c.createNode(node_type), long=True)[0]
    c.setAttr(f"{shape}.axis1", 4)
    c.setAttr(f"{shape}.part", True)
    bounds = _local_bounds(maya_om, shape)
    assert bounds[0] == -0.5 and bounds[3] == 0.5 and bounds[5] > 0.5
    c.setAttr(f"{shape}.axis1", 5)
    negative_bounds = _local_bounds(maya_om, shape)
    assert negative_bounds[2] < -0.5 and negative_bounds[5] == 0.5
    c.setAttr(f"{shape}.axis1", 4)

    c.setAttr(f"{shape}.fin", True)
    c.setAttr(f"{shape}.wide", True)
    c.setAttr(f"{shape}.guideLine", True)
    c.setAttr(f"{shape}.offsetLine", True)
    c.setAttr(f"{shape}.geoOffsetX", 1)
    c.setAttr(f"{shape}.drawStyle", 1)
    bounds = _local_bounds(maya_om, shape)
    assert (
        bounds[0] == 0
        and bounds[3] == 1.5
        and bounds[4] > 0.5
        and bounds[5] > 0.5
    )

    (parent,) = c.listRelatives(shape, parent=True)
    (duplicate,) = c.duplicate(parent, returnRootsOnly=True)
    (duplicate_shape,) = c.listRelatives(duplicate, shapes=True, fullPath=True)
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(bounds)
    c.setAttr(f"{shape}.part", False)
    assert _local_bounds(maya_om, shape)[5] == 0.5
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(bounds)

    if node_type == _DEFORMABLE_COLOR_CUBE_TYPE:
        scale = (-0.5, 2, -3)
        c.setAttr(f"{duplicate_shape}.deformScale", *scale, type="double3")
        scaled_ends = tuple(
            sorted((bounds[axis] * factor, bounds[axis + 3] * factor))
            for axis, factor in enumerate(scale)
        )
        expected = tuple(ends[side] for side in (0, 1) for ends in scaled_ends)
        assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
            expected
        )


def test_deformable_color_cube_scale_connections_and_bounds(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm")
    shape = c.createNode(_DEFORMABLE_COLOR_CUBE_TYPE)
    scale = f"{shape}.deformScale"
    assert c.getAttr(scale, type=True) == "double3"
    assert c.getAttr(scale) == [(1.0, 1.0, 1.0)]
    assert c.attributeQuery("deformScale", node=shape, listChildren=True) == [
        "deformScaleX",
        "deformScaleY",
        "deformScaleZ",
    ]
    for attr in (
        "deformScale",
        "deformScaleX",
        "deformScaleY",
        "deformScaleZ",
    ):
        assert c.attributeQuery(attr, node=shape, connectable=True)
    c.setAttr(scale, -2.0, 0.5, 0.0, type="double3")
    assert c.getAttr(scale) == [(-2.0, 0.5, 0.0)]
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-1, -0.25, 0, 1, 0.25, 0)
    )

    driver = c.createNode("transform")
    c.setKeyframe(driver, attribute="scaleX", time=1, value=1)
    c.setKeyframe(driver, attribute="scaleX", time=12, value=4)
    source = f"{driver}.scale"
    c.connectAttr(source, scale)
    for frame, bound in ((1, 0.5), (12, 2), (1, 0.5), (12, 2)):
        c.currentTime(frame)
        assert _local_bounds(maya_om, shape) == pytest.approx(
            (-bound, -0.5, -0.5, bound, 0.5, 0.5)
        )
    c.disconnectAttr(source, scale)
    c.setAttr(scale, 1, 1, 1, type="double3")
    assert _local_bounds(maya_om, shape) == _CUBE_BOUNDS

    child = f"{shape}.deformScaleY"
    source = f"{driver}.scaleY"
    c.setAttr(f"{shape}.offset2P", 1.25)
    c.connectAttr(source, child)
    c.setAttr(source, -3)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-0.5, -3.75, -0.5, 0.5, 1.5, 0.5)
    )
    c.disconnectAttr(source, child)
    c.setAttr(child, 1)
    c.setAttr(f"{shape}.offset2P", 0.5)
    assert _local_bounds(maya_om, shape) == _CUBE_BOUNDS


def test_deformable_color_cube_keeps_other_axis_after_disconnect(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    shape = c.createNode(_DEFORMABLE_COLOR_CUBE_TYPE)
    driver = c.createNode("transform")
    x_input = f"{shape}.deformScaleX"
    z_input = f"{shape}.deformScaleZ"
    x_output = f"{driver}.scaleX"
    c.setAttr(x_output, -3)
    c.setKeyframe(driver, attribute="scaleZ", time=1, value=1)
    c.setKeyframe(driver, attribute="scaleZ", time=12, value=4)
    c.connectAttr(x_output, x_input)
    c.connectAttr(f"{driver}.scaleZ", z_input)
    c.currentTime(1)
    assert _local_bounds(maya_om, shape) == (-1.5, -0.5, -0.5, 1.5, 0.5, 0.5)
    c.disconnectAttr(x_output, x_input)
    c.undo()
    assert c.isConnected(x_output, x_input)
    c.redo()
    assert not c.isConnected(x_output, x_input)
    c.currentTime(12)
    assert _local_bounds(maya_om, shape)[2::3] == (-2, 2)
    c.currentTime(1)
    assert _local_bounds(maya_om, shape)[2::3] == (-0.5, 0.5)


def test_deformable_color_cube_reopens_with_scale(
    maya_cmds, maya_om, new_scene, tmp_path
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    shape = c.createNode(
        _DEFORMABLE_COLOR_CUBE_TYPE, name="reopenColorCubeShape"
    )
    c.setAttr(f"{shape}.drawStyle", 1)
    c.setAttr(f"{shape}.deformScale", -2, 0.5, 0, type="double3")
    c.setAttr(f"{shape}.offset1P", 1.25)
    c.setAttr(f"{shape}.axisScale1", -2)
    c.setAttr(f"{shape}.drawOnTop", True)
    c.setAttr(f"{shape}.transparency", 0.375)
    c.setAttr(f"{shape}.drawWidth", 5)
    path = str(tmp_path / "color_cube.ma")
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(new=True, force=True)
    c.file(path, open=True, force=True)

    assert c.getAttr(f"{shape}.drawStyle") == 1
    assert c.getAttr(f"{shape}.deformScale") == [(-2.0, 0.5, 0.0)]
    assert c.getAttr(f"{shape}.axisScale1") == -2
    assert c.getAttr(f"{shape}.drawOnTop")
    assert c.getAttr(f"{shape}.transparency") == 0.375
    assert c.getAttr(f"{shape}.drawWidth") == 5
    assert _local_bounds(maya_om, shape) == (-5, -0.25, 0, 2, 0.25, 0)


@pytest.mark.parametrize("node_type", _LINE_TYPES)
def test_line_default_schema_and_bounds(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    classification, type_id = _LINE_TYPES[node_type]
    modifier = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=modifier)
    parent, shape = getattr(bd_nodes.create.with_transform, node_type)(
        name="line_ctrl"
    )
    modifier.do_it_dag()
    node = shape.full_path

    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert f"drawdb/{classification}/{node_type}" in c.getClassification(
        node_type
    )
    assert type(shape) is bdu.node_types.resolve(node_type)
    assert getattr(bd_nodes.existing, node_type)(node).m_obj == shape.m_obj
    expected_attrs = (
        _LINE_STATIC_ATTRIBUTES
        | _LINE_SEPARATORS
        | set(_CONTROLLER_DRAW_ATTRIBUTES)
    )
    if node_type == _DEFORMABLE_LINE_TYPE:
        expected_attrs |= _assert_deformation_attributes(
            c, parent, shape, _FIXED_LINE_TYPE, "_________"
        )
    inherited = set(c.listAttr(c.createNode("locator")))
    assert set(c.listAttr(node)) - inherited == expected_attrs
    for attribute in expected_attrs:
        assert (
            c.attributeQuery(attribute, node=node, shortName=True) == attribute
        )
    displayed = c.listAttr(node, channelBox=True)
    template_start = displayed.index(_LINE_TEMPLATE_SEPARATOR)
    draw_start = displayed.index("________")
    assert displayed[template_start - 1] == "size"
    assert displayed[template_start + 1 : draw_start] == list(
        _LINE_TEMPLATE_ATTRIBUTES
    )
    assert c.getAttr(f"{node}.{_LINE_TEMPLATE_SEPARATOR}", lock=True)
    for attribute in _LINE_TEMPLATE_ATTRIBUTES:
        plug = f"{node}.{attribute}"
        assert (
            c.attributeQuery(attribute, node=node, longName=True) == attribute
        )
        assert not c.attributeQuery(attribute, node=node, connectable=True)
        assert not c.getAttr(plug, keyable=True)
        assert c.getAttr(plug) == (0.7 if attribute == "rateTmp" else False)
    assert c.attributeQuery("rateTmp", node=node, range=True) == [0.0, 1.0]
    assert _local_bounds(maya_om, node) == _LINE_BOUNDS

    c.setAttr(f"{node}.bodyTmp", True)
    for style in (0, 1):
        c.setAttr(f"{node}.drawStyle", style)
        assert _local_bounds(maya_om, node) == _LINE_BOUNDS

    c.setAttr(f"{parent.full_path}.translate", 3, 4, 5)
    c.setAttr(f"{parent.full_path}.scale", 2, 3, 4)
    half = maya_om.MDistance.internalToUI(0.5)
    assert c.exactWorldBoundingBox(node) == pytest.approx(
        (3 - 2 * half, 4, 5, 3 + 2 * half, 4, 5)
    )


@pytest.mark.parametrize("node_type", _LINE_TYPES)
def test_line_static_offsets_and_attachments(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(node_type)
    distance = maya_om.MDistance.internalToUI
    for attribute in ("offset1P", "offset1N"):
        plug = f"{node}.{attribute}"
        assert c.getAttr(plug) == pytest.approx(distance(0.5))
        assert c.getAttr(plug, type=True) == "doubleLinear"
        assert c.getAttr(plug, channelBox=True)
        assert not c.getAttr(plug, keyable=True)
        assert not c.attributeQuery(attribute, node=node, connectable=True)
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]

    c.setAttr(f"{node}.offset1P", distance(1.5))
    c.setAttr(f"{node}.offset1N", distance(-0.25))
    assert _local_bounds(maya_om, node) == pytest.approx(
        (0.25, 0, 0, 1.5, 0, 0)
    )
    c.setAttr(f"{node}.wideWidth", distance(0.4))
    c.setAttr(f"{node}.wide", True)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (0.25, 0, -0.2, 1.5, 0, 0.2)
    )
    c.setAttr(f"{node}.wideWidth", 0)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (0.25, 0, 0, 1.5, 0, 0)
    )
    c.setAttr(f"{node}.wide", False)
    c.setAttr(f"{node}.finOffsetH", distance(0.4))
    c.setAttr(f"{node}.fin", True)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (0.25, 0, 0, 1.5, 0.4, 0)
    )
    c.setAttr(f"{node}.fin", False)
    c.setAttr(f"{node}.geoOffsetY", distance(0.75))
    assert _local_bounds(maya_om, node) == pytest.approx(
        (0.25, 0.75, 0, 1.5, 0.75, 0)
    )
    c.setAttr(f"{node}.offsetLine", True)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (0, 0, 0, 1.5, 0.75, 0)
    )


@pytest.mark.parametrize("node_type", _LINE_TYPES)
def test_line_draw_settings_and_fill_bounds(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(node_type)
    displayed = c.listAttr(node, channelBox=True)
    start = displayed.index("________")
    assert displayed[start + 1 : start + 5] == list(
        _CONTROLLER_DRAW_ATTRIBUTES
    )
    assert tuple(
        c.getAttr(f"{node}.{name}") for name in _CONTROLLER_DRAW_ATTRIBUTES
    ) == (False, 0.0, 0, 1.0)
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert not c.attributeQuery("drawStyle", node=node, connectable=True)
    for attribute in ("drawOnTop", "transparency", "drawWidth"):
        assert c.attributeQuery(attribute, node=node, connectable=True)
    c.setAttr(f"{node}.drawStyle", 1)
    assert _local_bounds(maya_om, node) == _LINE_BOUNDS
    c.setAttr(f"{node}.wideWidth", maya_om.MDistance.internalToUI(0.4))
    c.setAttr(f"{node}.wide", True)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (-0.5, 0, -0.2, 0.5, 0, 0.2)
    )
    c.setAttr(f"{node}.wideWidth", 0)
    assert _local_bounds(maya_om, node) == _LINE_BOUNDS


def test_deformable_line_affine_matrix_undo_redo_and_save(
    maya_cmds, maya_om, new_scene, tmp_path
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    modifier = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=modifier)
    parent, shape = bd_nodes.create.with_transform.bdCtrlShp_DeformableLine(
        name="line_ctrl"
    )
    modifier.do_it_dag()
    node = shape.full_path
    plug = f"{node}.deformMatrix"

    assert (
        c.attributeQuery("deformMatrix", node=node, shortName=True)
        == "deformMatrix"
    )
    assert c.getAttr(plug, type=True) == "matrix"
    assert shape.deformMatrix.get().matrix == maya_om.MMatrix()
    assert not c.getAttr(plug, keyable=True)
    assert not c.getAttr(plug, channelBox=True)
    for flag in ("storable", "connectable", "writable"):
        assert c.attributeQuery("deformMatrix", node=node, **{flag: True})

    matrix = maya_om.MMatrix(
        [
            (-2, 1, 4, 0),
            (3, 2, -2, 0),
            (1, 0, 3, 0),
            (2, 3, -1, 1),
        ]
    )
    local_bounds = (1, 2.5, -3, 3, 3.5, 1)
    edit_modifier = bdu.ModifierManager()
    edit_nodes = bdu.Nodes(modifier_manager=edit_modifier)
    edit_nodes.existing.bdCtrlShp_DeformableLine(node).deformMatrix.set(matrix)
    assert _local_bounds(maya_om, node) == _LINE_BOUNDS
    edit_modifier.do_it_dg()
    assert _local_bounds(maya_om, node) == pytest.approx(local_bounds)
    edit_modifier.undo_it()
    assert _local_bounds(maya_om, node) == _LINE_BOUNDS
    edit_modifier.redo_it()
    assert _local_bounds(maya_om, node) == pytest.approx(local_bounds)

    convert = maya_om.MDistance.internalToUI
    c.setAttr(
        f"{parent.full_path}.translate", *(convert(v) for v in (3, 4, 5))
    )
    c.setAttr(f"{parent.full_path}.scale", 2, 3, 4)
    world_bounds = tuple(convert(v) for v in (5, 11.5, -7, 9, 14.5, 9))
    assert c.exactWorldBoundingBox(node) == pytest.approx(world_bounds)

    c.setAttr(f"{node}.deformScale", -3.0, 0.5, 1.0, type="double3")
    c.setAttr(f"{node}.deformType", 1)
    (duplicate,) = c.duplicate(parent.full_path, name="scaledLineCtrl")
    (duplicate_shape,) = c.listRelatives(duplicate, shapes=True, fullPath=True)
    scale_bounds = (-1.5, 0, 0, 1.5, 0, 0)
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        scale_bounds
    )
    c.setAttr(f"{node}.deformType", 0)

    path = (tmp_path / "deformable_line.ma").as_posix()
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(path, open=True, force=True)
    assert _local_bounds(maya_om, node) == pytest.approx(local_bounds)
    assert c.exactWorldBoundingBox(node) == pytest.approx(world_bounds)
    assert c.getAttr(f"{duplicate_shape}.deformType") == 1
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        scale_bounds
    )


def test_deformable_line_connected_matrix_follows_time_and_disconnects(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    shape = c.createNode(_DEFORMABLE_LINE_TYPE)
    driver = c.createNode("transform")
    c.setKeyframe(driver, attribute="scaleX", time=1, value=1)
    c.setKeyframe(driver, attribute="scaleX", time=12, value=5)
    source, destination = f"{driver}.matrix", f"{shape}.deformMatrix"
    c.connectAttr(source, destination)
    for frame, half_width in ((1, 0.5), (12, 2.5), (1, 0.5), (12, 2.5)):
        c.currentTime(frame)
        assert _local_bounds(maya_om, shape) == pytest.approx(
            (-half_width, 0, 0, half_width, 0, 0)
        )

    c.setAttr(f"{driver}.translateY", maya_om.MDistance.internalToUI(2.0))
    last_bounds = (-2.5, 2, 0, 2.5, 2, 0)
    assert _local_bounds(maya_om, shape) == pytest.approx(last_bounds)
    c.disconnectAttr(source, destination)
    c.currentTime(1)
    assert _local_bounds(maya_om, shape) == pytest.approx(last_bounds)
    c.setAttr(destination, *list(maya_om.MMatrix()), type="matrix")
    assert _local_bounds(maya_om, shape) == _LINE_BOUNDS
    c.connectAttr(source, destination)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-0.5, 2, 0, 0.5, 2, 0)
    )


@pytest.mark.parametrize("node_type", _SQUARE_TYPES)
def test_square_planar_bounds_and_scene_round_trip(
    maya_cmds, maya_om, new_scene, tmp_path, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    section, type_id = _SQUARE_TYPES[node_type]
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    parent, shape = getattr(bd_nodes.create.with_transform, node_type)(
        name="square_ctrl"
    )
    mod.do_it_dag()
    node = shape.full_path

    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert f"drawdb/{section}/{node_type}" in c.getClassification(node_type)
    assert type(shape) is bdu.node_types.resolve(node_type)
    assert getattr(bd_nodes.existing, node_type)(node).m_obj == shape.m_obj
    extra_attributes = (
        _SQUARE_STATIC_ATTRIBUTES
        | _SQUARE_SEPARATORS
        | set(_CONTROLLER_DRAW_ATTRIBUTES)
    )
    if node_type == _DEFORMABLE_SQUARE_TYPE:
        extra_attributes |= _assert_deformation_attributes(
            c, parent, shape, _FIXED_SQUARE_TYPE, "__________"
        )
    assert (
        set(c.listAttr(node)) - set(c.listAttr(c.createNode("locator")))
        == extra_attributes
    )
    assert _local_bounds(maya_om, node) == _SQUARE_BOUNDS

    c.setAttr(f"{parent.full_path}.translate", 3, 4, 5)
    c.setAttr(f"{parent.full_path}.scale", 2, 3, 4)
    half = maya_om.MDistance.internalToUI(0.5)
    expected_world = (
        3 - 2 * half,
        4,
        5 - 4 * half,
        3 + 2 * half,
        4,
        5 + 4 * half,
    )
    assert c.exactWorldBoundingBox(node) == pytest.approx(expected_world)

    path = (tmp_path / "square.ma").as_posix()
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(path, open=True, force=True)
    assert c.nodeType(node) == node_type
    assert _local_bounds(maya_om, node) == _SQUARE_BOUNDS
    assert c.exactWorldBoundingBox(node) == pytest.approx(expected_world)


@pytest.mark.parametrize("node_type", _ADJUSTABLE_SQUARE_TYPES)
def test_square_static_shape_attributes_and_axis_transform(
    maya_cmds, maya_om, new_scene, tmp_path, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(node_type)
    for attribute in _SQUARE_STATIC_ATTRIBUTES:
        assert c.getAttr(f"{node}.{attribute}", channelBox=True)
        assert not c.getAttr(f"{node}.{attribute}", keyable=True)
        assert not c.attributeQuery(attribute, node=node, connectable=True)
    assert all(
        c.getAttr(f"{node}.{attribute}", lock=True)
        for attribute in _SQUARE_SEPARATORS
    )
    assert c.listAttr(node, channelBox=True)[-14:] == [
        "size",
        "___________",
        *_SQUARE_TEMPLATE_ATTRIBUTES,
        "_________",
        *_CONTROLLER_DRAW_ATTRIBUTES,
    ]
    for attribute in _SQUARE_TEMPLATE_ATTRIBUTES:
        assert (
            c.attributeQuery(attribute, node=node, longName=True) == attribute
        )
        assert (
            c.attributeQuery(attribute, node=node, shortName=True) == attribute
        )
        plug = f"{node}.{attribute}"
        if attribute == "rateTmp":
            assert c.getAttr(plug, type=True) == "double"
            assert c.getAttr(plug) == pytest.approx(0.7)
        else:
            assert c.getAttr(plug, type=True) == "bool"
            assert not c.getAttr(plug)
    assert c.attributeQuery("rateTmp", node=node, range=True) == [0.0, 1.0]
    assert c.attributeQuery("template", node=node, shortName=True) == "tmp"
    for attribute in (
        "bodyTemplate",
        "templateRate",
        "templateInvert",
        "partTemplate",
        "finTemplate",
        "guideLineTemplate",
        "offsetLineTemplate",
        "templateFill",
    ):
        assert not c.attributeQuery(attribute, node=node, exists=True)

    distance = maya_om.MDistance.internalToUI
    c.setAttr(f"{node}.offset1P", distance(2.5))
    c.setAttr(f"{node}.offset1N", distance(1.5))
    c.setAttr(f"{node}.offset2", distance(0.25))
    c.setAttr(f"{node}.offset3P", distance(0.25))
    c.setAttr(f"{node}.offset3N", distance(0.25))
    c.setAttr(f"{node}.scale3P1", 1.5)
    c.setAttr(f"{node}.scale1P3", 2.0)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (-2.5, 0.25, -0.5, 3.5, 0.25, 0.5)
    )

    c.setAttr(f"{node}.axis1", 4)  # +Z
    c.setAttr(f"{node}.axis2", 0)  # +X
    c.setAttr(f"{node}.size", 2.0)
    c.setAttr(f"{node}.axisOffset2", distance(0.25))
    c.setAttr(f"{node}.geoOffsetZ", distance(1.0))
    c.setAttr(f"{node}.rootSize", 0.5)
    before_edit = (0.375, -0.5, -2.0, 0.375, 0.5, 4.0)
    after_edit = (1.375, -0.5, -2.0, 1.375, 0.5, 4.0)
    assert _local_bounds(maya_om, node) == pytest.approx(before_edit)
    undo_enabled = c.undoInfo(query=True, state=True)
    c.undoInfo(stateWithoutFlush=True)
    try:
        c.setAttr(f"{node}.offset2", distance(1.25))
        assert _local_bounds(maya_om, node) == pytest.approx(after_edit)
        c.undo()
        assert _local_bounds(maya_om, node) == pytest.approx(before_edit)
        c.redo()
        assert _local_bounds(maya_om, node) == pytest.approx(after_edit)
    finally:
        c.undoInfo(stateWithoutFlush=undo_enabled)

    path = (tmp_path / "adjusted_square.ma").as_posix()
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(path, open=True, force=True)
    assert _local_bounds(maya_om, node) == pytest.approx(after_edit)


@pytest.mark.parametrize("node_type", _ADJUSTABLE_SQUARE_TYPES)
@pytest.mark.parametrize("draw_style", (0, 1), ids=("line", "fill"))
def test_square_template_toggles_preserve_adjusted_bounds(
    maya_cmds, maya_om, new_scene, node_type, draw_style
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(node_type)
    distance = maya_om.MDistance.internalToUI
    settings = {
        "drawStyle": draw_style,
        "wide": True,
        "wideWidth": distance(0.18),
        "offsetLine": True,
        "geoOffsetX": distance(0.25),
        "offset2": distance(0.15),
        "scale1P3": 1.25,
        "guideLine": True,
        "part": True,
        "partShape": 2,
        "partType": 1,
        "fin": True,
        "finOffsetH": distance(0.65),
    }
    for attribute, value in settings.items():
        c.setAttr(f"{node}.{attribute}", value)
    adjusted = _local_bounds(maya_om, node)
    assert adjusted != _SQUARE_BOUNDS
    for attribute in ("bodyTmp", "partTmp", "finTmp", "guideTmp", "offsetTmp"):
        c.setAttr(f"{node}.{attribute}", True)
    for invert in (False, True):
        c.setAttr(f"{node}.invertTmp", invert)
        for rate in (0.0, 0.7, 1.0):
            c.setAttr(f"{node}.rateTmp", rate)
            assert _local_bounds(maya_om, node) == pytest.approx(
                adjusted, abs=1e-9
            )


def test_deformable_square_template_keeps_deformation_and_undo(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(_DEFORMABLE_SQUARE_TYPE)
    driver = c.createNode("transform", name="templateDriver")
    c.setAttr(f"{node}.deformType", 1)
    c.setAttr(f"{driver}.scaleX", -2.0)
    c.setAttr(f"{driver}.scaleZ", 1.5)
    c.connectAttr(f"{driver}.scale", f"{node}.deformScale")
    bounds = pytest.approx((-1.0, 0.0, -0.75, 1.0, 0.0, 0.75), abs=1e-9)

    undo_enabled = c.undoInfo(query=True, state=True)
    c.undoInfo(stateWithoutFlush=True)
    try:
        c.setAttr(f"{node}.bodyTmp", True)
        assert c.getAttr(f"{node}.bodyTmp")
        assert _local_bounds(maya_om, node) == bounds
        c.undo()
        assert not c.getAttr(f"{node}.bodyTmp")
        assert _local_bounds(maya_om, node) == bounds
        c.redo()
        assert c.getAttr(f"{node}.bodyTmp")
        assert _local_bounds(maya_om, node) == bounds
    finally:
        c.undoInfo(stateWithoutFlush=undo_enabled)


@pytest.mark.parametrize("node_type", _ADJUSTABLE_SQUARE_TYPES)
def test_square_static_additions_follow_the_adjusted_plane(
    maya_cmds, maya_om, new_scene, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(node_type)
    c.setAttr(f"{node}.offset2", maya_om.MDistance.internalToUI(0.25))
    c.setAttr(f"{node}.guideLine", True)
    c.setAttr(f"{node}.wide", True)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (-0.5, 0.25, -0.5, 0.5, 0.25, 0.5)
    )
    c.setAttr(f"{node}.offsetLine", True)
    c.setAttr(f"{node}.fin", True)
    assert _local_bounds(maya_om, node) == pytest.approx(
        (-0.5, 0.0, -0.5, 0.5, 0.75, 0.5)
    )
    c.setAttr(f"{node}.finOffsetH", maya_om.MDistance.internalToUI(-0.5))
    assert _local_bounds(maya_om, node) == pytest.approx(
        (-0.5, -0.25, -0.5, 0.5, 0.25, 0.5)
    )

    c.setAttr(f"{node}.part", True)
    assert c.attributeQuery("partType", node=node, listEnum=True) == [
        "AtEnd:AtEnds"
    ]
    assert (
        len(
            c.attributeQuery("partShape", node=node, listEnum=True)[0].split(
                ":"
            )
        )
        == 11
    )
    for shape in range(11):
        c.setAttr(f"{node}.partShape", shape)
        assert _local_bounds(maya_om, node)[3] > 0.5
    c.setAttr(f"{node}.partType", 1)  # AtEnds
    c.setAttr(f"{node}.partMainSize", 0)
    bounds = _local_bounds(maya_om, node)
    assert bounds[0] < -0.5 and bounds[2] < -0.5 and bounds[5] > 0.5
    assert bounds[3] == pytest.approx(0.5)


def test_deformable_square_matrix_compose_and_round_trip(
    maya_cmds, maya_om, new_scene, tmp_path
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    parent, shape = bd_nodes.create.with_transform.bdCtrlShp_DeformableSquare(
        name="square_ctrl"
    )
    mod.do_it_dag()
    node = shape.full_path
    plug = f"{node}.deformMatrix"

    assert (
        c.attributeQuery("deformMatrix", node=node, shortName=True)
        == "deformMatrix"
    )
    assert c.getAttr(plug, type=True) == "matrix"
    assert shape.deformMatrix.get().matrix == maya_om.MMatrix()
    assert not c.getAttr(plug, keyable=True)
    assert not c.getAttr(plug, channelBox=True)
    for flag in ("storable", "connectable", "writable"):
        assert c.attributeQuery("deformMatrix", node=node, **{flag: True})

    local = maya_om.MMatrix(
        [
            (-2, 1, 0, 0),
            (0, 1, 0, 0),
            (1, 0, 3, 0),
            (2, 3, -1, 1),
        ]
    )
    expected_local = (0.5, 2.5, -2.5, 3.5, 3.5, 0.5)
    edit_mod = bdu.ModifierManager()
    edit_nodes = bdu.Nodes(modifier_manager=edit_mod)
    edit_nodes.existing.bdCtrlShp_DeformableSquare(node).deformMatrix.set(
        local
    )
    edit_mod.do_it_dg()
    assert _local_bounds(maya_om, node) == pytest.approx(expected_local)
    edit_mod.undo_it()
    assert _local_bounds(maya_om, node) == _SQUARE_BOUNDS
    edit_mod.redo_it()
    assert _local_bounds(maya_om, node) == pytest.approx(expected_local)

    convert = maya_om.MDistance.internalToUI
    c.setAttr(
        f"{parent.full_path}.translate", *(convert(v) for v in (3, 4, 5))
    )
    c.setAttr(f"{parent.full_path}.scale", 2, 3, 4)
    expected_world = tuple(convert(v) for v in (4, 11.5, -5, 10, 14.5, 7))
    assert c.exactWorldBoundingBox(node) == pytest.approx(expected_world)

    duplicate = c.duplicate(parent.full_path)[0]
    (duplicate_shape,) = c.listRelatives(duplicate, shapes=True, fullPath=True)
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        expected_local
    )
    c.currentUnit(angle="deg")
    c.setAttr(f"{duplicate_shape}.deformRotateX", 90.0)
    c.setAttr(f"{duplicate_shape}.deformRotateOrder", 5)
    c.setAttr(f"{duplicate_shape}.deformType", 3)
    rotated_bounds = (-0.5, -0.5, 0, 0.5, 0.5, 0)
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        rotated_bounds
    )
    path = (tmp_path / "deformable_square.ma").as_posix()
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(path, open=True, force=True)
    assert _local_bounds(maya_om, node) == pytest.approx(expected_local)
    assert c.exactWorldBoundingBox(node) == pytest.approx(expected_world)
    assert c.getAttr(f"{duplicate_shape}.deformType") == 3
    assert c.getAttr(f"{duplicate_shape}.deformRotateOrder") == 5
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        rotated_bounds
    )


def test_deformable_square_matrix_bounds_use_adjusted_vertices(
    maya_cmds, maya_om, new_scene
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node = c.createNode(_DEFORMABLE_SQUARE_TYPE)
    c.setAttr(f"{node}.offset2", maya_om.MDistance.internalToUI(0.25))
    c.setAttr(f"{node}.scale1P3", 2.0)
    c.setAttr(f"{node}.fin", True)
    c.setAttr(f"{node}.offsetLine", True)

    matrix = maya_om.MMatrix(
        [
            (1, 0, 0, 0),
            (0, 1, 0, 0),
            (1, 0, 1, 0),
            (0, 0, 0, 1),
        ]
    )
    c.setAttr(f"{node}.deformMatrix", *list(matrix), type="matrix")
    assert _local_bounds(maya_om, node) == pytest.approx(
        (-1.0, 0.0, -1.0, 1.5, 0.75, 1.0)
    )


@pytest.mark.parametrize("draw_style", (0, 1), ids=("line", "fill"))
def test_deformable_square_connected_matrix_follows_time_and_disconnects(
    maya_cmds, maya_om, new_scene, draw_style
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    shape = c.createNode(_DEFORMABLE_SQUARE_TYPE)
    c.setAttr(f"{shape}.drawStyle", draw_style)
    driver = c.createNode("transform")
    c.setKeyframe(driver, attribute="scaleX", time=1, value=1)
    c.setKeyframe(driver, attribute="scaleX", time=12, value=5)
    source, destination = f"{driver}.matrix", f"{shape}.deformMatrix"
    c.connectAttr(source, destination)
    for frame, half_width in ((1, 0.5), (12, 2.5), (1, 0.5), (12, 2.5)):
        c.currentTime(frame)
        assert _local_bounds(maya_om, shape) == pytest.approx(
            (-half_width, 0, -0.5, half_width, 0, 0.5)
        )

    c.setAttr(f"{driver}.translateY", maya_om.MDistance.internalToUI(2.0))
    expected = (-2.5, 2, -0.5, 2.5, 2, 0.5)
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    c.disconnectAttr(source, destination)
    c.currentTime(1)
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    c.setAttr(destination, *list(maya_om.MMatrix()), type="matrix")
    assert _local_bounds(maya_om, shape) == _SQUARE_BOUNDS
    c.connectAttr(source, destination)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-0.5, 2, -0.5, 0.5, 2, 0.5)
    )


@pytest.mark.parametrize(
    "node_type", (_DEFORMABLE_LINE_TYPE, _DEFORMABLE_SQUARE_TYPE)
)
@pytest.mark.parametrize(
    ("rotate_axes", "draw_style"),
    ((True, 0), (False, 1)),
    ids=("line", "fill"),
)
def test_line_and_square_connected_deform_modes(
    maya_cmds, maya_om, new_scene, node_type, rotate_axes, draw_style
):
    """各モードを独立した変換で駆動し、現在の入力の境界を確認する。"""
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.loadPlugin("quatNodes", quiet=True)
    c.currentUnit(linear="cm", angle="deg")
    shape, scale_ref, quat_ref, rotate_ref = (
        c.createNode(node_type) for _ in range(4)
    )
    for node in (shape, scale_ref, quat_ref, rotate_ref):
        for attr, value in {
            "drawStyle": draw_style,
            "offset1P": 1.25,
            "geoOffsetY": 0.35,
            "fin": True,
            "finOffsetH": 0.45,
            "wide": True,
            "wideWidth": 0.2,
            "offsetLine": True,
        }.items():
            c.setAttr(f"{node}.{attr}", value)
    rest = _local_bounds(maya_om, shape)
    scale_driver = c.createNode("transform")
    quat_driver = c.createNode("transform")
    rotate_driver = c.createNode("transform")
    scale_matrix = c.createNode("composeMatrix")
    rotate_matrix = c.createNode("composeMatrix")
    quaternion = c.createNode("eulerToQuat")
    shift = (1.2, -0.65, 0.3)
    c.setAttr(f"{rotate_driver}.translate", *shift)
    c.setAttr(f"{quat_driver}.rotate", 32.0, 15.0, -46.0)
    c.setAttr(f"{quat_driver}.rotateOrder", 4)
    c.setAttr(f"{scale_driver}.scale", -2.0, 0.0, 1.0)
    for source, target in (
        (f"{rotate_driver}.matrix", f"{shape}.deformMatrix"),
        (f"{rotate_driver}.rotateOrder", f"{shape}.deformRotateOrder"),
        (f"{rotate_driver}.rotateOrder", f"{rotate_matrix}.inputRotateOrder"),
        (f"{rotate_driver}.rotate", f"{rotate_matrix}.inputRotate"),
        (f"{rotate_matrix}.outputMatrix", f"{rotate_ref}.deformMatrix"),
        (f"{quat_driver}.rotate", f"{quaternion}.inputRotate"),
        (f"{quat_driver}.rotateOrder", f"{quaternion}.inputRotateOrder"),
        (f"{quat_driver}.matrix", f"{quat_ref}.deformMatrix"),
        (f"{scale_driver}.scale", f"{scale_matrix}.inputScale"),
        (f"{scale_matrix}.outputMatrix", f"{scale_ref}.deformMatrix"),
    ):
        c.connectAttr(source, target)
    for source, target, axes in (
        (
            f"{rotate_driver}.rotate",
            f"{shape}.deformRotate",
            "XYZ" if rotate_axes else ("",),
        ),
        (
            f"{quaternion}.outputQuat",
            f"{shape}.deformQuat",
            ("",) if rotate_axes else "XYZW",
        ),
        (
            f"{scale_driver}.scale",
            f"{shape}.deformScale",
            "XYZ" if rotate_axes else ("",),
        ),
    ):
        for axis in axes:
            c.connectAttr(source + axis, target + axis)

    for frame in range(1, 8):
        c.setKeyframe(
            f"{rotate_driver}.rotateOrder", time=frame, value=(frame - 1) % 6
        )
    for axis, start, end in zip("XYZ", (12, -19, 22), (44, 29, -31)):
        c.setKeyframe(f"{rotate_driver}.rotate{axis}", time=1, value=start)
        c.setKeyframe(f"{rotate_driver}.rotate{axis}", time=6, value=end)
    c.setKeyframe(f"{quat_driver}.rotateZ", time=1, value=-46.0)
    c.setKeyframe(f"{quat_driver}.rotateZ", time=6, value=23.0)
    c.setKeyframe(f"{scale_driver}.scaleZ", time=1, value=1.0)
    c.setKeyframe(f"{scale_driver}.scaleZ", time=6, value=1.5)

    mode_attr = f"{shape}.deformType"
    rotation_by_frame = {}
    for frame in (1, 4, 2, 6, 7, 3, 5, 1):
        c.currentTime(frame)
        rotate_bounds = _local_bounds(maya_om, rotate_ref)
        rotation_by_frame[frame] = rotate_bounds
        matrix_bounds = tuple(
            value + shift[index % 3]
            for index, value in enumerate(rotate_bounds)
        )
        quat_bounds = _local_bounds(maya_om, quat_ref)
        scale_bounds = _local_bounds(maya_om, scale_ref)
        scale = c.getAttr(f"{scale_driver}.scale")[0]
        ends = tuple(
            sorted((rest[axis] * value, rest[axis + 3] * value))
            for axis, value in enumerate(scale)
        )
        assert scale_bounds == pytest.approx(
            tuple(pair[side] for side in (0, 1) for pair in ends)
        )
        assert quat_bounds != pytest.approx(rotate_bounds)
        for mode, expected in enumerate(
            (matrix_bounds, scale_bounds, quat_bounds, rotate_bounds)
        ):
            c.setAttr(mode_attr, mode)
            assert _local_bounds(maya_om, shape) == pytest.approx(
                expected, abs=1e-9
            )
    assert rotation_by_frame[6] != pytest.approx(rotation_by_frame[7])
    for frame in (6, 7, 6):
        c.currentTime(frame)
        assert _local_bounds(maya_om, shape) == pytest.approx(
            rotation_by_frame[frame], abs=1e-9
        )

    c.currentTime(1)
    c.setAttr(mode_attr, 1)
    c.setAttr(f"{rotate_driver}.translateX", -2.5)
    assert _local_bounds(maya_om, shape) == pytest.approx(scale_bounds)
    c.setAttr(f"{scale_driver}.scaleY", 0.4)
    edited_bounds = _local_bounds(maya_om, scale_ref)
    assert edited_bounds != pytest.approx(scale_bounds)
    assert _local_bounds(maya_om, shape) == pytest.approx(edited_bounds)


@pytest.mark.parametrize("node_type", _ADJUSTABLE_SQUARE_TYPES)
def test_square_draw_style_switch_and_scene_round_trip(
    maya_cmds, maya_om, new_scene, tmp_path, node_type
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    (node,) = c.ls(c.createNode(node_type), long=True)
    parent = c.listRelatives(node, parent=True, fullPath=True)[0]
    plug = f"{node}.drawStyle"

    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert (
        c.attributeQuery("drawStyle", node=node, shortName=True) == "drawStyle"
    )
    assert c.getAttr(plug, type=True) == "enum"
    assert c.getAttr(plug) == 0
    assert c.getAttr(plug, channelBox=True)
    assert not c.getAttr(plug, keyable=True)
    assert not c.attributeQuery("drawStyle", node=node, connectable=True)
    driver = c.createNode("transform")
    with pytest.raises(RuntimeError):
        c.connectAttr(f"{driver}.rotateOrder", plug)
    assert c.setKeyframe(node, attribute="drawStyle", time=1) == 0
    assert not c.connectionInfo(plug, isDestination=True)

    c.setAttr(f"{node}.offset2", maya_om.MDistance.internalToUI(0.25))
    c.setAttr(f"{node}.fin", True)
    c.setAttr(f"{node}.offsetLine", True)
    expected = (-0.5, 0, -0.5, 0.5, 0.75, 0.5)
    if node_type == _DEFORMABLE_SQUARE_TYPE:
        matrix = maya_om.MTransformationMatrix()
        matrix.setScale((2.0, 1.0, 1.0), maya_om.MSpace.kTransform)
        matrix.setTranslation(
            maya_om.MVector(0.0, 1.0, 0.0), maya_om.MSpace.kTransform
        )
        c.setAttr(
            f"{node}.deformMatrix", *list(matrix.asMatrix()), type="matrix"
        )
        expected = (-1, 1, -0.5, 1, 1.75, 0.5)
    assert _local_bounds(maya_om, node) == pytest.approx(expected)

    undo_enabled = c.undoInfo(query=True, state=True)
    c.undoInfo(stateWithoutFlush=True)
    try:
        c.setAttr(f"{node}.drawStyle", 1)
        assert c.getAttr(plug) == 1
        assert _local_bounds(maya_om, node) == pytest.approx(expected)
        c.undo()
        assert c.getAttr(plug) == 0
        assert _local_bounds(maya_om, node) == pytest.approx(expected)
        c.redo()
        assert c.getAttr(plug) == 1
        assert _local_bounds(maya_om, node) == pytest.approx(expected)
    finally:
        c.undoInfo(stateWithoutFlush=undo_enabled)

    duplicate = c.duplicate(parent)[0]
    duplicate_shape = c.listRelatives(duplicate, shapes=True, fullPath=True)[0]
    assert c.getAttr(f"{duplicate_shape}.drawStyle") == 1
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)

    path = (tmp_path / "square_draw_style.ma").as_posix()
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(path, open=True, force=True)
    assert c.getAttr(plug) == 1
    assert _local_bounds(maya_om, node) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("kind", "section", "type_id"),
    (
        ("Cube", "geometry", 0x00142721),
        ("DeformableCube", "subscene", 0x00142722),
    ),
)
def test_unified_cube_switch_and_scene_round_trip(
    maya_cmds, maya_om, new_scene, tmp_path, kind, section, type_id
):
    c = maya_cmds
    _load_bd_util_nodes(c)
    node_type = f"bdCtrlShp_{kind}"
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    parent, shape = bd_nodes.create.with_transform.create(
        node_type, name="unified_ctrl"
    )
    mod.do_it_dag()
    node = shape.full_path

    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    assert f"drawdb/{section}/{node_type}" in c.getClassification(node_type)
    assert type(shape) is bdu.node_types.resolve(node_type)
    assert bd_nodes.existing(node).m_obj == shape.m_obj
    assert c.attributeQuery("drawStyle", node=node, listEnum=True) == [
        "Line:Fill"
    ]
    assert (
        c.attributeQuery("drawStyle", node=node, shortName=True) == "drawStyle"
    )
    assert c.getAttr(f"{node}.drawStyle") == 0
    assert c.getAttr(f"{node}.drawStyle", channelBox=True)
    assert not c.getAttr(f"{node}.drawStyle", keyable=True)
    assert not c.attributeQuery("drawStyle", node=node, connectable=True)

    assert _local_bounds(maya_om, node) == _CUBE_BOUNDS
    c.setAttr(f"{node}.geoOffsetX", maya_om.MDistance.internalToUI(2.0))
    expected_bounds = (1.5, -0.5, -0.5, 2.5, 0.5, 0.5)
    if section == "subscene":
        transform = maya_om.MTransformationMatrix()
        transform.setScale((1.0, 2.0, 1.0), maya_om.MSpace.kTransform)
        transform.setTranslation(
            maya_om.MVector(0.0, 3.0, 0.0), maya_om.MSpace.kTransform
        )
        c.setAttr(
            f"{node}.deformMatrix", *list(transform.asMatrix()), type="matrix"
        )
        expected_bounds = (1.5, 2.0, -0.5, 2.5, 4.0, 0.5)

    def check_bounds(shape_path):
        assert _local_bounds(maya_om, shape_path) == pytest.approx(
            expected_bounds
        )

    check_bounds(node)
    undo_enabled = c.undoInfo(query=True, state=True)
    c.undoInfo(stateWithoutFlush=True)
    try:
        c.setAttr(f"{node}.drawStyle", 1)
        check_bounds(node)
        c.undo()
        assert c.getAttr(f"{node}.drawStyle") == 0
        check_bounds(node)
        c.redo()
        assert c.getAttr(f"{node}.drawStyle") == 1
        check_bounds(node)
    finally:
        c.undoInfo(stateWithoutFlush=undo_enabled)

    duplicate = c.duplicate(parent.full_path)[0]
    duplicate_shape = c.listRelatives(duplicate, shapes=True, fullPath=True)[0]
    assert c.getAttr(f"{duplicate_shape}.drawStyle") == 1
    check_bounds(duplicate_shape)

    scene = (tmp_path / "unified_cube.ma").as_posix()
    c.file(rename=scene)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(scene, open=True, force=True)
    assert c.nodeType(node) == node_type
    assert c.getAttr(f"{node}.drawStyle") == 1
    check_bounds(node)
    c.setAttr(f"{node}.drawStyle", 0)
    check_bounds(node)


@pytest.mark.parametrize("node_type", _CUBE_TYPES)
def test_filled_cube_parent_transform_and_creation_undo(
    maya_cmds, maya_om, new_scene, node_type
):
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = bd_nodes.create.with_transform.create(
        node_type, name="fill_ctrl"
    )
    mod.do_it_dag()

    maya_cmds.setAttr(f"{shape.full_path}.drawStyle", 1)
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    maya_cmds.setAttr(f"{transform.full_path}.translateX", 3.0)
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    half = maya_om.MDistance.internalToUI(0.5)
    assert maya_cmds.exactWorldBoundingBox(shape.full_path) == pytest.approx(
        (3.0 - half, -half, -half, 3.0 + half, half, half)
    )
    mod.undo_it()
    assert not maya_cmds.objExists("|fill_ctrl")
    mod.redo_it()
    assert maya_cmds.objExists(shape.full_path)


@pytest.mark.parametrize("node_type", _CUBE_TYPES + _ADJUSTABLE_SQUARE_TYPES)
@pytest.mark.parametrize(
    ("name", "kind", "default", "edited"),
    (
        ("drawOnTop", "bool", False, True),
        ("transparency", "float", 0.0, 1.0),
        ("drawWidth", "float", 1.0, 2.5),
    ),
)
def test_filled_controller_animatable_draw_input(
    maya_cmds,
    maya_om,
    new_scene,
    tmp_path,
    node_type,
    name,
    kind,
    default,
    edited,
):
    """表示入力の接続、キー設定、シーン復元と境界を確認する。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(node_type)
    maya_cmds.setAttr(f"{shape}.drawStyle", 1)
    plug = f"{shape}.{name}"
    assert maya_cmds.attributeQuery(name, node=shape, shortName=True) == name
    assert maya_cmds.getAttr(plug, type=True) == kind
    assert maya_cmds.getAttr(plug) == default
    assert maya_cmds.getAttr(plug, channelBox=True)
    assert not maya_cmds.getAttr(plug, keyable=True)
    for flag in ("readable", "writable", "connectable", "storable"):
        assert maya_cmds.attributeQuery(name, node=shape, **{flag: True})
    if name == "transparency":
        value_range = maya_cmds.attributeQuery(name, node=shape, range=True)
        assert value_range == [0.0, 1.0]
    if name == "drawWidth":
        assert maya_cmds.attributeQuery(name, node=shape, minimum=True) == [
            1.0
        ]
        assert not maya_cmds.attributeQuery(name, node=shape, maxExists=True)

    maya_cmds.setAttr(f"{shape}.fin", True)
    original_bounds = _local_bounds(maya_om, shape)
    maya_cmds.setAttr(plug, edited)
    assert maya_cmds.getAttr(plug) == edited
    assert _local_bounds(maya_om, shape) == original_bounds
    maya_cmds.undo()
    assert maya_cmds.getAttr(plug) == default

    for frame, value in ((1, default), (5, edited)):
        assert (
            maya_cmds.setKeyframe(
                shape, attribute=name, time=frame, value=value
            )
            == 1
        )
    driven = maya_cmds.createNode(node_type)
    maya_cmds.setAttr(f"{driven}.drawStyle", 1)
    driven_plug = f"{driven}.{name}"
    maya_cmds.connectAttr(plug, driven_plug)
    maya_cmds.file(rename=str(tmp_path / "filled_draw_input.ma"))
    path = maya_cmds.file(save=True, type="mayaAscii")
    maya_cmds.file(path, open=True, force=True)
    for frame, expected in ((5, edited), (1, default), (5, edited)):
        maya_cmds.currentTime(frame)
        assert maya_cmds.getAttr(plug) == expected
        assert maya_cmds.getAttr(driven_plug) == expected
        assert _local_bounds(maya_om, shape) == original_bounds


@pytest.mark.parametrize("node_type", _CUBE_TYPES)
def test_cube_modes_share_adjusted_body_bounds(
    maya_cmds, maya_om, new_scene, node_type
):
    """軸交換、面調整、静的 TRS と行列を適用した本体境界が両モードで一致する。"""
    _load_bd_util_nodes(maya_cmds)
    filled = maya_cmds.createNode(node_type)
    maya_cmds.setAttr(f"{filled}.drawStyle", 1)
    line = maya_cmds.createNode(node_type)
    for shape in (filled, line):
        for name, value in (
            ("axis1", 4),
            ("axis2", 1),
            ("axisSwap", True),
            ("offset1P", maya_om.MDistance.internalToUI(1.25)),
            ("offset2N", maya_om.MDistance.internalToUI(0.75)),
            ("scale1P2", -1.5),
            ("scale2N3", 0.25),
            ("size", -1.25),
            ("axisScale3", -1.5),
            ("axisRotate2", 19.0),
            ("geoRotateZ", -32.0),
            ("geoOffsetY", maya_om.MDistance.internalToUI(1.5)),
            ("rootSize", 0.7),
        ):
            maya_cmds.setAttr(f"{shape}.{name}", value)
        if node_type == _DEFORMABLE_CUBE_TYPE:
            matrix = maya_om.MMatrix(
                (
                    (-2.0, 0.5, 0.25, 0.0),
                    (1.5, 3.0, -0.5, 0.0),
                    (0.25, -0.5, 0.75, 0.0),
                    (4.0, -5.0, 6.0, 1.0),
                )
            )
            maya_cmds.setAttr(
                f"{shape}.deformMatrix", *list(matrix), type="matrix"
            )
    line_bounds = _local_bounds(maya_om, line)
    assert line_bounds != _CUBE_BOUNDS
    assert _local_bounds(maya_om, filled) == pytest.approx(line_bounds)


@pytest.mark.parametrize("node_type", _CUBE_TYPES)
def test_filled_cube_extra_geometry_survives_undo_duplicate_and_save(
    maya_cmds, maya_om, new_scene, tmp_path, node_type
):
    """幅0の枠、縮退した Fin と補助線を含む境界とシーン復元を確認する。"""
    _load_bd_util_nodes(maya_cmds)
    parent = maya_cmds.createNode("transform", name="fillCtrl")
    shape = maya_cmds.createNode(node_type, parent=parent, name="fillShape")
    maya_cmds.setAttr(f"{shape}.drawStyle", 1)
    deformed = node_type == _DEFORMABLE_CUBE_TYPE
    if deformed:
        matrix = maya_om.MMatrix(
            ((-2, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (4, 0, 0, 1))
        )
        maya_cmds.setAttr(
            f"{shape}.deformMatrix", *list(matrix), type="matrix"
        )
    initial_bounds = (
        (3.0, -0.5, -0.5, 5.0, 0.5, 0.5) if deformed else _CUBE_BOUNDS
    )
    edited_bounds = (
        (-1.0, -0.5, -0.5, 4.0, 1.25, 0.5)
        if deformed
        else (0.0, -0.5, -0.5, 2.5, 1.25, 0.5)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(initial_bounds)
    original_undo = maya_cmds.undoInfo(query=True, state=True)
    maya_cmds.undoInfo(stateWithoutFlush=True)
    try:
        maya_cmds.undoInfo(openChunk=True)
        try:
            for name, value in (
                ("geoOffsetX", maya_om.MDistance.internalToUI(2.0)),
                ("guideLine", True),
                ("offsetLine", True),
                ("wide", True),
                ("wideWidth", 0.0),
                ("fin", True),
                ("finScaleW", 0.0),
                ("finOffsetH", maya_om.MDistance.internalToUI(0.75)),
            ):
                maya_cmds.setAttr(f"{shape}.{name}", value)
        finally:
            maya_cmds.undoInfo(closeChunk=True)
        assert _local_bounds(maya_om, shape) == pytest.approx(edited_bounds)
        maya_cmds.undo()
        assert _local_bounds(maya_om, shape) == pytest.approx(initial_bounds)
        maya_cmds.redo()
        assert _local_bounds(maya_om, shape) == pytest.approx(edited_bounds)
    finally:
        maya_cmds.undoInfo(stateWithoutFlush=original_undo)

    maya_cmds.setAttr(f"{shape}.part", True)
    maya_cmds.setAttr(f"{shape}.partShape", 6)
    maya_cmds.setAttr(
        f"{shape}.partOffset", maya_om.MDistance.internalToUI(0.75)
    )
    attached_bounds = _local_bounds(maya_om, shape)
    if deformed:
        assert attached_bounds[0] < edited_bounds[0]
    else:
        assert attached_bounds[3] > edited_bounds[3]

    (duplicate,) = maya_cmds.duplicate(parent, name="duplicateFillCtrl")
    (duplicate_shape,) = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert maya_cmds.getAttr(f"{duplicate_shape}.drawStyle") == 1
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        attached_bounds
    )
    maya_cmds.setAttr(f"{duplicate_shape}.partSize", 0.0)
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        edited_bounds
    )

    path = tmp_path / "filled_cube_extra.ma"
    maya_cmds.file(rename=str(path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(str(path), open=True, force=True)
    assert maya_cmds.getAttr(f"|{parent}|{shape}.drawStyle") == 1
    assert _local_bounds(maya_om, f"|{parent}|{shape}") == pytest.approx(
        attached_bounds
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        edited_bounds
    )


def test_deformable_filled_cube_matrix_input_and_undo_redo(
    maya_cmds, maya_om, new_scene
):
    """行列の型と既定値、親変換より先に形状に適用されることを確認する。"""
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    parent, shape = bd_nodes.create.with_transform.bdCtrlShp_DeformableCube(
        name="fillCtrl", shape_name="fillCubeShape"
    )
    mod.do_it_dag()
    maya_cmds.setAttr(f"{shape.full_path}.drawStyle", 1)
    attribute = maya_om.MNodeClass(_DEFORMABLE_CUBE_TYPE).attribute(
        "deformMatrix"
    )
    matrix_attribute = maya_om.MFnTypedAttribute(attribute)
    assert matrix_attribute.attrType() == maya_om.MFnData.kMatrix
    assert matrix_attribute.shortName == "deformMatrix"
    assert matrix_attribute.storable
    assert matrix_attribute.connectable
    assert matrix_attribute.writable
    plug = f"{shape.full_path}.deformMatrix"
    assert maya_cmds.getAttr(plug) == list(maya_om.MMatrix())
    assert not maya_cmds.getAttr(plug, keyable=True)
    assert not maya_cmds.getAttr(plug, channelBox=True)

    maya_cmds.setAttr(f"{parent.full_path}.translateX", 3.0)
    maya_cmds.setAttr(f"{parent.full_path}.scaleX", 2.0)
    transform = maya_om.MTransformationMatrix()
    transform.setTranslation(
        maya_om.MVector(2.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    edit_mod = bdu.ModifierManager()
    edit_nodes = bdu.Nodes(modifier_manager=edit_mod)
    edit_shape = edit_nodes.existing.bdCtrlShp_DeformableCube(shape.full_path)
    edit_shape.deformMatrix.set(transform.asMatrix())
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    edit_mod.do_it_dg()
    expected = (1.5, -0.5, -0.5, 2.5, 0.5, 0.5)
    assert _local_bounds(maya_om, shape.full_path) == pytest.approx(expected)
    unit = maya_om.MDistance.internalToUI(1.0)
    assert maya_cmds.exactWorldBoundingBox(shape.full_path) == pytest.approx(
        (
            3.0 + 3.0 * unit,
            -0.5 * unit,
            -0.5 * unit,
            3.0 + 5.0 * unit,
            0.5 * unit,
            0.5 * unit,
        )
    )
    edit_mod.undo_it()
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    edit_mod.redo_it()
    assert _local_bounds(maya_om, shape.full_path) == pytest.approx(expected)


def test_deformable_filled_cube_affine_bounds_duplicate_and_save(
    maya_cmds, maya_om, new_scene, tmp_path
):
    """負スケールとシアーを含む形状の境界を、複製と再読込でも維持する。"""
    _load_bd_util_nodes(maya_cmds)
    parent = maya_cmds.createNode("transform", name="fillCtrl")
    shape = maya_cmds.createNode(
        _DEFORMABLE_CUBE_TYPE, parent=parent, name="fillCubeShape"
    )
    maya_cmds.setAttr(f"{shape}.drawStyle", 1)
    matrix = maya_om.MMatrix(
        (
            (-2.0, 0.5, 0.25, 0.0),
            (1.5, 3.0, -0.5, 0.0),
            (0.25, -0.5, 0.75, 0.0),
            (4.0, -5.0, 6.0, 1.0),
        )
    )
    maya_cmds.setAttr(f"{shape}.deformMatrix", *list(matrix), type="matrix")
    points = [
        maya_om.MPoint(*point) * matrix
        for point in product((-0.5, 0.5), repeat=3)
    ]
    expected = tuple(
        extreme(point[axis] for point in points)
        for extreme in (min, max)
        for axis in range(3)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    (duplicate,) = maya_cmds.duplicate(parent, name="duplicateFillCtrl")
    (duplicate_shape,) = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert maya_cmds.getAttr(f"{duplicate_shape}.drawStyle") == 1
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)

    path = tmp_path / "deformable_filled_cube.ma"
    maya_cmds.file(rename=str(path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(str(path), open=True, force=True)
    assert maya_cmds.getAttr(f"|{parent}|{shape}.drawStyle") == 1
    assert _local_bounds(maya_om, f"|{parent}|{shape}") == pytest.approx(
        expected
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)


def test_deformable_cube_modes_keep_independent_matrix_values(
    maya_cmds, maya_om, new_scene
):
    """同じ型の Line と Fill を別々の行列で変形できることを確認する。"""
    _load_bd_util_nodes(maya_cmds)
    filled = maya_cmds.createNode(_DEFORMABLE_CUBE_TYPE)
    maya_cmds.setAttr(f"{filled}.drawStyle", 1)
    line = maya_cmds.createNode(_DEFORMABLE_CUBE_TYPE)

    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(
        maya_om.MVector(2.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    maya_cmds.setAttr(
        f"{filled}.deformMatrix", *list(matrix.asMatrix()), type="matrix"
    )
    expected_filled = (1.5, -0.5, -0.5, 2.5, 0.5, 0.5)
    assert _local_bounds(maya_om, filled) == pytest.approx(expected_filled)
    assert _local_bounds(maya_om, line) == _CUBE_BOUNDS

    matrix.setTranslation(
        maya_om.MVector(-3.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    maya_cmds.setAttr(
        f"{line}.deformMatrix", *list(matrix.asMatrix()), type="matrix"
    )
    assert _local_bounds(maya_om, line) == pytest.approx(
        (-3.5, -0.5, -0.5, -2.5, 0.5, 0.5)
    )
    assert _local_bounds(maya_om, filled) == pytest.approx(expected_filled)


def test_fixed_cube_public_creator_and_existing_support_undo_redo(
    maya_cmds, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Cube(
        name="cube_ctrl", shape_name="cubeShape"
    )

    assert isinstance(shape, bdu.node_types.BdCtrlShpCube)
    assert shape.modifier_manager is mod
    mod.do_it_dag()

    assert transform.full_path == "|cube_ctrl"
    assert shape.full_path == "|cube_ctrl|cubeShape"
    assert maya_cmds.nodeType(shape.full_path) == _FIXED_CUBE_TYPE
    assert bdu.node_types.resolve(_FIXED_CUBE_TYPE) is type(shape)
    existing = bd_nodes.existing.bdCtrlShp_Cube(shape.full_path)
    assert isinstance(existing, bdu.node_types.BdCtrlShpCube)
    assert existing.m_obj == shape.m_obj
    assert existing.visibility.get() is True

    mod.undo_it()
    assert not maya_cmds.objExists("cube_ctrl")
    mod.redo_it()
    assert shape.full_path == "|cube_ctrl|cubeShape"
    assert maya_cmds.objExists(shape.full_path)


def test_deformable_cube_public_type_and_matrix_input(
    maya_cmds, maya_om, new_scene
):
    """配布ノードの型、作成・取得 API、変形入力の既定値を確認する。"""
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_DeformableCube(
        name="control", shape_name="deformableCubeShape"
    )
    fixed = bd_nodes.create.bdCtrlShp_Cube(
        parent=transform, name="fixedCubeShape"
    )
    mod.do_it_dag()

    assert maya_om.MNodeClass(_DEFORMABLE_CUBE_TYPE).typeId.id() == 0x00142722
    assert maya_cmds.getClassification(_DEFORMABLE_CUBE_TYPE) == [
        f"drawdb/subscene/{_DEFORMABLE_CUBE_TYPE}"
    ]
    assert type(shape) is bdu.node_types.BdCtrlShpDeformableCube
    assert bdu.node_types.resolve(_DEFORMABLE_CUBE_TYPE) is type(shape)
    assert (
        bd_nodes.existing.bdCtrlShp_DeformableCube(shape.full_path).m_obj
        == shape.m_obj
    )
    separator = "__________"
    assert not hasattr(type(shape), separator)
    assert set(maya_cmds.listAttr(shape.full_path)) - set(
        maya_cmds.listAttr(fixed.full_path)
    ) == {"deformMatrix", "deformType", separator, *_DEFORMATION_INPUTS}
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    mode = f"{shape.full_path}.deformType"
    assert maya_cmds.attributeQuery(
        "deformType", node=shape.full_path, listEnum=True
    ) == ["Matrix:Scale:Quat:Rotate"]
    assert shape.deformType.get() == shape.deformType.MATRIX == 0
    assert shape.deformType.SCALE == 1
    assert shape.deformType.QUAT == 2
    assert shape.deformType.ROTATE == 3
    assert not maya_cmds.getAttr(mode, keyable=True)
    assert maya_cmds.getAttr(mode, channelBox=True)
    assert maya_cmds.attributeQuery(
        "deformType", node=shape.full_path, storable=True
    )
    assert not maya_cmds.attributeQuery(
        "deformType", node=shape.full_path, connectable=True
    )
    with pytest.raises(RuntimeError):
        maya_cmds.connectAttr(f"{transform.full_path}.rotateOrder", mode)
    with suppress(RuntimeError):
        maya_cmds.setKeyframe(
            shape.full_path, attribute="deformType", time=1, value=0
        )
    assert not maya_cmds.listConnections(mode, source=True, destination=False)
    assert not maya_cmds.keyframe(mode, query=True, keyframeCount=True)
    scale = f"{shape.full_path}.deformScale"
    assert maya_cmds.getAttr(scale, type=True) == "double3"
    assert maya_cmds.getAttr(scale) == [(1.0, 1.0, 1.0)]
    for attr in _DEFORMATION_INPUTS:
        assert (
            maya_cmds.attributeQuery(
                attr, node=shape.full_path, shortName=True
            )
            == attr
        )
        for flag in ("storable", "connectable", "writable"):
            assert maya_cmds.attributeQuery(
                attr, node=shape.full_path, **{flag: True}
            )
    assert shape.deformQuat.get() == bdu.Quat()
    assert shape.deformRotate.get() == bdu.DoubleAngle3(0.0, 0.0, 0.0)
    assert maya_cmds.attributeQuery(
        "deformRotateOrder", node=shape.full_path, listEnum=True
    ) == ["xyz:yzx:zxy:xzy:yxz:zyx"]
    assert shape.deformRotateOrder.get() == shape.deformRotateOrder.XYZ == 0
    assert (
        maya_cmds.attributeQuery(
            "deformMatrix", node=shape.full_path, shortName=True
        )
        == "deformMatrix"
    )
    plug = f"{shape.full_path}.deformMatrix"
    assert maya_cmds.getAttr(plug, type=True) == "matrix"
    assert maya_cmds.getAttr(plug) == list(maya_om.MMatrix())
    assert not maya_cmds.getAttr(plug, keyable=True)
    assert not maya_cmds.getAttr(plug, channelBox=True)
    for flag in ("storable", "connectable", "writable"):
        assert maya_cmds.attributeQuery(
            "deformMatrix", node=shape.full_path, **{flag: True}
        )
    assert not maya_cmds.attributeQuery(
        "offset1P", node=shape.full_path, connectable=True
    )
    assert shape.guideLine.get() is False
    assert (
        maya_cmds.attributeQuery(
            "guideLine", node=shape.full_path, shortName=True
        )
        == "guideLine"
    )
    guide_plug = f"{shape.full_path}.guideLine"
    assert maya_cmds.getAttr(guide_plug, type=True) == "bool"
    assert not maya_cmds.getAttr(guide_plug, keyable=True)
    assert maya_cmds.getAttr(guide_plug, channelBox=True)
    assert not maya_cmds.attributeQuery(
        "guideLine", node=shape.full_path, connectable=True
    )
    assert maya_cmds.attributeQuery(
        "guideLine", node=shape.full_path, storable=True
    )
    assert not maya_cmds.attributeQuery(
        "guideLineTemplate", node=shape.full_path, exists=True
    )

    matrix = maya_om.MTransformationMatrix()
    matrix.setTranslation(
        maya_om.MVector(2.0, 0.0, 0.0), maya_om.MSpace.kTransform
    )
    edit_mod = bdu.ModifierManager()
    edit_nodes = bdu.Nodes(modifier_manager=edit_mod)
    edit_shape = edit_nodes.existing.bdCtrlShp_DeformableCube(shape.full_path)
    edit_shape.deformMatrix.set(matrix.asMatrix())
    edit_shape.guideLine.set(True)
    assert shape.guideLine.get() is False
    edit_mod.do_it_dg()
    assert shape.guideLine.get() is True
    assert _local_bounds(maya_om, shape.full_path) == (
        1.5,
        -0.5,
        -0.5,
        2.5,
        0.5,
        0.5,
    )
    edit_mod.undo_it()
    assert _local_bounds(maya_om, shape.full_path) == _CUBE_BOUNDS
    assert shape.guideLine.get() is False
    edit_mod.redo_it()
    assert shape.guideLine.get() is True
    assert _local_bounds(maya_om, shape.full_path)[0] == pytest.approx(1.5)

    scale_mod = bdu.ModifierManager()
    scale_nodes = bdu.Nodes(modifier_manager=scale_mod)
    scale_shape = scale_nodes.existing.bdCtrlShp_DeformableCube(
        shape.full_path
    )
    scale_shape.deformType.set(scale_shape.deformType.SCALE)
    scale_shape.deformScale.set(bdu.Double3(-2.0, 0.0, 0.5))
    scale_mod.do_it_dg()
    scaled = (-1.0, 0.0, -0.25, 1.0, 0.0, 0.25)
    assert _local_bounds(maya_om, shape.full_path) == pytest.approx(scaled)
    scale_mod.undo_it()
    assert shape.deformType.get() == shape.deformType.MATRIX
    assert _local_bounds(maya_om, shape.full_path)[0] == pytest.approx(1.5)
    scale_mod.redo_it()
    assert _local_bounds(maya_om, shape.full_path) == pytest.approx(scaled)


@pytest.mark.parametrize(
    ("node_type", "draw_style"),
    (
        (_DEFORMABLE_CUBE_TYPE, 0),
        (_FIXED_CUBE_TYPE, 1),
        (_DEFORMABLE_CUBE_TYPE, 1),
    ),
)
def test_cube_guide_rejects_inputs_and_keys(
    maya_cmds, maya_om, new_scene, node_type, draw_style
):
    """ガイドは直接編集に限定し、modifier からも入力接続を拒否する。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(node_type)
    maya_cmds.setAttr(f"{shape}.drawStyle", draw_style)
    source = maya_cmds.createNode("network")
    maya_cmds.addAttr(source, longName="enabled", attributeType="bool")
    source_plug = f"{source}.enabled"
    guide_plug = f"{shape}.guideLine"
    with pytest.raises(RuntimeError):
        maya_cmds.connectAttr(source_plug, guide_plug)
    selected = maya_om.MSelectionList()
    selected.add(source_plug)
    selected.add(guide_plug)
    modifier = maya_om.MDGModifier()
    with pytest.raises(RuntimeError):
        modifier.connect(selected.getPlug(0), selected.getPlug(1))
        modifier.doIt()
    assert not maya_cmds.connectionInfo(guide_plug, isDestination=True)
    assert maya_cmds.setKeyframe(shape, attribute="guideLine", time=1) == 0
    assert maya_cmds.keyframe(guide_plug, query=True, keyframeCount=True) == 0
    maya_cmds.connectAttr(guide_plug, source_plug)
    maya_cmds.setAttr(f"{shape}.guideLine", True)
    assert maya_cmds.getAttr(source_plug) is True


@pytest.mark.parametrize("deformed", [False, True])
@pytest.mark.parametrize(
    "limits",
    [
        ((-0.5, 0.5),) * 3,
        ((1, 3), (-2, 4), (5, 7)),
        ((3, 1), (4, -2), (7, 5)),
        ((2, 2), (-1, 3), (4, 7)),
        ((2, 2), (-1, -1), (4, 7)),
        ((2, 2), (-1, -1), (4, 4)),
    ],
    ids=["default", "asymmetric", "reversed", "plane", "line", "point"],
)
def test_deformable_cube_guide_toggle_preserves_bounds(
    maya_cmds, maya_om, new_scene, deformed, limits
):
    """非対称・反転・縮退とアフィン変形でもガイドは境界を広げない。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(_DEFORMABLE_CUBE_TYPE)
    maya_cmds.setAttr(f"{shape}.axis1", 4)
    maya_cmds.setAttr(f"{shape}.axis2", 1)
    for axis, (minus, plus) in zip(("1", "2", "3"), limits):
        maya_cmds.setAttr(
            f"{shape}.offset{axis}N",
            maya_om.MDistance.internalToUI(-minus),
        )
        maya_cmds.setAttr(
            f"{shape}.offset{axis}P",
            maya_om.MDistance.internalToUI(plus),
        )
    matrix = maya_om.MMatrix()
    if deformed:
        matrix = maya_om.MMatrix(
            (
                (-2.0, 0.5, 0.25, 0.0),
                (1.5, 3.0, -0.5, 0.0),
                (0.25, -0.5, 0.75, 0.0),
                (4.0, -5.0, 6.0, 1.0),
            )
        )
        maya_cmds.setAttr(
            f"{shape}.deformMatrix", *list(matrix), type="matrix"
        )
    points = [
        maya_om.MPoint(-second, -third, first) * matrix
        for first, second, third in product(*limits)
    ]
    expected = tuple(
        extreme(point[axis] for point in points)
        for extreme in (min, max)
        for axis in range(3)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    for enabled in (True, False, True, False):
        maya_cmds.setAttr(f"{shape}.guideLine", enabled)
        assert maya_cmds.getAttr(f"{shape}.guideLine") is enabled
        assert _local_bounds(maya_om, shape) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("node_type", "display_attr"),
    (
        (_DEFORMABLE_CUBE_TYPE, "guideLine"),
        (_DEFORMABLE_FOCUS_BOX_TYPE, "showShape"),
    ),
)
def test_deformable_box_affine_bounds_duplicate_and_save(
    maya_cmds, maya_om, new_scene, tmp_path, node_type, display_attr
):
    """軸・寸法の後に行列を適用し、複製と保存でも同じ境界を復元する。"""
    _load_bd_util_nodes(maya_cmds)
    parent = maya_cmds.createNode("joint", name="deformCtrl")
    shape = maya_cmds.createNode(node_type, parent=parent, name="deformShape")
    maya_cmds.setAttr(f"{parent}.jointOrient", 23, 17, 11)
    parent_matrix = maya_cmds.getAttr(f"{parent}.worldMatrix[0]")
    maya_cmds.setAttr(f"{shape}.axis1", 4)
    maya_cmds.setAttr(f"{shape}.axis2", 1)
    maya_cmds.setAttr(
        f"{shape}.offset1P",
        maya_om.MDistance.internalToUI(1.25),
    )
    matrix = maya_om.MMatrix(
        (
            (-2.0, 0.5, 0.25, 0.0),
            (1.5, 3.0, -0.5, 0.0),
            (0.25, -0.5, 0.75, 0.0),
            (4.0, -5.0, 6.0, 1.0),
        )
    )
    maya_cmds.setAttr(f"{shape}.deformMatrix", *list(matrix), type="matrix")
    maya_cmds.setAttr(f"{shape}.{display_attr}", True)
    # 親の変換を含めず、符号付き軸で決めた箱の8頂点から境界を求める
    points = [
        maya_om.MPoint(*point) * matrix
        for point in product((-0.5, 0.5), (-0.5, 0.5), (-0.5, 1.25))
    ]
    expected = tuple(
        extreme(point[axis] for point in points)
        for extreme in (min, max)
        for axis in range(3)
    )
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    assert maya_cmds.getAttr(f"{parent}.worldMatrix[0]") == parent_matrix

    (duplicate,) = maya_cmds.duplicate(parent, name="duplicateCtrl")
    (duplicate_shape,) = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)
    original_plug = f"|{parent}|{shape}.{display_attr}"
    duplicate_plug = f"{duplicate_shape}.{display_attr}"
    assert maya_cmds.getAttr(duplicate_plug) is True
    maya_cmds.setAttr(duplicate_plug, False)
    assert maya_cmds.getAttr(original_plug) is True
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)

    path = tmp_path / "deformable_box.ma"
    maya_cmds.file(rename=str(path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(str(path), open=True, force=True)
    assert _local_bounds(maya_om, f"|{parent}|{shape}") == pytest.approx(
        expected
    )
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)
    assert maya_cmds.getAttr(original_plug) is True
    assert maya_cmds.getAttr(duplicate_plug) is False


@pytest.mark.parametrize("draw_style", (0, 1), ids=("line", "filled"))
def test_deformable_cube_connected_matrix_follows_time_and_disconnects(
    maya_cmds, maya_om, new_scene, draw_style
):
    """接続中は現在値を読み、切断後は保持値を使って形状を更新する。"""
    _load_bd_util_nodes(maya_cmds)
    shape = maya_cmds.createNode(_DEFORMABLE_CUBE_TYPE)
    maya_cmds.setAttr(f"{shape}.drawStyle", draw_style)
    driver = maya_cmds.createNode("transform")
    maya_cmds.setKeyframe(driver, attribute="scaleX", time=1, value=1)
    maya_cmds.setKeyframe(driver, attribute="scaleX", time=12, value=5)
    source, destination = f"{driver}.matrix", f"{shape}.deformMatrix"
    maya_cmds.connectAttr(source, destination)
    guide_settings = (False, True, False) if draw_style == 0 else (None,)
    for frame, half_width in ((1, 0.5), (12, 2.5), (1, 0.5), (12, 2.5)):
        maya_cmds.currentTime(frame)
        for enabled in guide_settings:
            if enabled is not None:
                maya_cmds.setAttr(f"{shape}.guideLine", enabled)
            assert _local_bounds(maya_om, shape) == pytest.approx(
                (-half_width, -0.5, -0.5, half_width, 0.5, 0.5)
            )
    maya_cmds.disconnectAttr(source, destination)
    maya_cmds.currentTime(1)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-2.5, -0.5, -0.5, 2.5, 0.5, 0.5)
    )
    maya_cmds.setAttr(destination, *list(maya_om.MMatrix()), type="matrix")
    assert _local_bounds(maya_om, shape) == _CUBE_BOUNDS


@pytest.mark.parametrize("draw_style", (0, 1), ids=("line", "filled"))
def test_deformable_cube_signed_scale_bounds_include_shape_additions(
    maya_cmds, maya_om, new_scene, draw_style
):
    """Part、Fin、Offset Line を含む形状全体に符号付きスケールを適用する。"""
    c = maya_cmds
    _load_bd_util_nodes(c)
    parent = c.createNode("transform", name="scaleCtrl")
    shape = c.createNode(
        _DEFORMABLE_CUBE_TYPE, parent=parent, name="scaleShape"
    )
    distance = maya_om.MDistance.internalToUI
    for name, value in {
        "drawStyle": draw_style,
        "offset1P": distance(1.25),
        "offset2N": distance(0.62),
        "fin": True,
        "finType": 1,
        "finOffsetH": distance(0.31),
        "finScaleW": 1.35,
        "wide": True,
        "wideWidth": distance(0.12),
        "part": True,
        "partType": 1,
        "guideLine": True,
        "offsetLine": True,
    }.items():
        c.setAttr(f"{shape}.{name}", value)
    c.setAttr(
        f"{shape}.geoOffset",
        *(distance(v) for v in (4.0, -0.45, 0.7)),
        type="double3",
    )
    initial = _local_bounds(maya_om, shape)
    assert initial[0] == pytest.approx(0.0)
    scale = (-1.75, 0.0, 0.5)
    c.setAttr(f"{shape}.deformScale", *scale, type="double3")
    assert _local_bounds(maya_om, shape) == pytest.approx(initial)

    c.setAttr(f"{shape}.deformType", 1)
    ends = tuple(
        sorted((initial[axis] * value, initial[axis + 3] * value))
        for axis, value in enumerate(scale)
    )
    expected = tuple(bound[side] for side in (0, 1) for bound in ends)
    assert _local_bounds(maya_om, shape) == pytest.approx(expected)
    (duplicate,) = c.duplicate(parent, name="duplicateScaleCtrl")
    (duplicate_shape,) = c.listRelatives(duplicate, shapes=True, fullPath=True)
    assert c.getAttr(f"{duplicate_shape}.deformType") == 1
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(expected)


@pytest.mark.parametrize(
    "wire_children", (False, True), ids=("compound", "axes")
)
@pytest.mark.parametrize(
    "node_type", (_DEFORMABLE_CUBE_TYPE, _DEFORMABLE_FOCUS_BOX_TYPE)
)
def test_deformable_box_switches_connected_deform_inputs(
    maya_cmds, maya_om, new_scene, tmp_path, wire_children, node_type
):
    """両方を接続したまま入力を切り替え、シーンを開き直しても接続を保持する。"""
    c = maya_cmds
    _load_bd_util_nodes(c)
    shape = c.createNode(node_type, name="switchBoxShape")
    matrix_driver = c.createNode("transform", name="matrixDriver")
    scale_driver = c.createNode("transform", name="scaleDriver")
    to_ui = maya_om.MDistance.internalToUI
    c.setAttr(f"{shape}.offset1P", to_ui(1.25))
    c.setKeyframe(
        matrix_driver, attribute="translateX", time=1, value=to_ui(2.0)
    )
    c.setKeyframe(
        matrix_driver, attribute="translateX", time=12, value=to_ui(4.0)
    )
    c.setKeyframe(scale_driver, attribute="scaleX", time=1, value=-2.0)
    c.setKeyframe(scale_driver, attribute="scaleX", time=12, value=3.0)
    c.setKeyframe(scale_driver, attribute="scaleZ", time=1, value=1.5)
    c.setKeyframe(scale_driver, attribute="scaleZ", time=12, value=2.0)
    c.setAttr(f"{scale_driver}.scaleY", 0.0)

    links = [(f"{matrix_driver}.matrix", f"{shape}.deformMatrix")]
    if wire_children:
        c.setAttr(f"{shape}.deformScaleY", 0.0)
        links.extend(
            (f"{scale_driver}.scale{axis}", f"{shape}.deformScale{axis}")
            for axis in "XZ"
        )
    else:
        links.append((f"{scale_driver}.scale", f"{shape}.deformScale"))
    for source, destination in links:
        c.connectAttr(source, destination)

    mode = f"{shape}.deformType"
    assert c.getAttr(mode) == 0
    for frame, matrix_x, scaled in (
        (1, 2.0, (-2.5, 0.0, -0.75, 1.0, 0.0, 0.75)),
        (12, 4.0, (-1.5, 0.0, -1.0, 3.75, 0.0, 1.0)),
    ):
        c.currentTime(frame)
        c.setAttr(mode, 0)
        assert _local_bounds(maya_om, shape) == pytest.approx(
            (matrix_x - 0.5, -0.5, -0.5, matrix_x + 1.25, 0.5, 0.5)
        )
        c.setAttr(mode, 1)
        assert _local_bounds(maya_om, shape) == pytest.approx(scaled)

    path = str(tmp_path / "deformable_box_scale.ma")
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(path, open=True, force=True)
    assert c.getAttr(mode) == 1
    assert all(
        c.isConnected(source, destination) for source, destination in links
    )
    c.currentTime(1)
    assert _local_bounds(maya_om, shape) == pytest.approx(
        (-2.5, 0.0, -0.75, 1.0, 0.0, 0.75)
    )

    if wire_children:
        source, destination = links[1]
        c.disconnectAttr(source, destination)
        c.setAttr(destination, 1.0)
        c.currentTime(12)
        assert _local_bounds(maya_om, shape) == pytest.approx(
            (-0.5, 0.0, -1.0, 1.25, 0.0, 1.0)
        )


@pytest.mark.parametrize(
    ("node_type", "draw_style"),
    (
        pytest.param(_DEFORMABLE_CUBE_TYPE, 0, id="line"),
        pytest.param(_DEFORMABLE_CUBE_TYPE, 1, id="filled"),
        pytest.param(_DEFORMABLE_FOCUS_BOX_TYPE, None, id="focus"),
    ),
)
@pytest.mark.parametrize("individual", (False, True), ids=("compound", "axes"))
def test_deformable_box_connected_rotation_modes_follow_time_and_order(
    maya_cmds, maya_om, new_scene, individual, node_type, draw_style
):
    """同時接続中も Matrix、Quat、Rotate が選択された入力を使う。"""
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.loadPlugin("quatNodes", quiet=True)
    c.currentUnit(linear="cm", angle="deg")
    shape = c.createNode(node_type)
    c.setAttr(f"{shape}.offset1P", 1.25)
    c.setAttr(f"{shape}.offset2N", 0.62)
    if draw_style is not None:
        c.setAttr(f"{shape}.drawStyle", draw_style)
        c.setAttr(f"{shape}.fin", True)
        c.setAttr(f"{shape}.part", True)
        c.setAttr(f"{shape}.offsetLine", True)
        c.setAttr(f"{shape}.geoOffset", 0.2, -0.35, 0.41, type="double3")
    driver = c.createNode("transform")
    converter = c.createNode("eulerToQuat")
    translate = (1.2, -0.65, 0.3)
    c.setAttr(f"{driver}.translate", *translate)
    c.connectAttr(f"{driver}.rotate", f"{converter}.inputRotate")
    c.connectAttr(f"{driver}.rotateOrder", f"{converter}.inputRotateOrder")
    c.connectAttr(f"{driver}.matrix", f"{shape}.deformMatrix")
    c.connectAttr(f"{driver}.rotateOrder", f"{shape}.deformRotateOrder")
    for source, target, axes in (
        (f"{converter}.outputQuat", f"{shape}.deformQuat", "XYZW"),
        (f"{driver}.rotate", f"{shape}.deformRotate", "XYZ"),
    ):
        for axis in axes if individual else ("",):
            c.connectAttr(source + axis, target + axis)
    for order in range(6):
        c.setKeyframe(f"{driver}.rotateOrder", time=order + 1, value=order)
    for axis, start, end in zip("XYZ", (12, -19, 22), (44, 29, -31)):
        c.setKeyframe(f"{driver}.rotate{axis}", time=1, value=start)
        c.setKeyframe(f"{driver}.rotate{axis}", time=6, value=end)
    c.setKeyframe(f"{driver}.rotateOrder", time=7, value=0)

    bounds_by_frame = {}
    for frame in (1, 4, 2, 6, 7, 3, 5, 1):
        c.currentTime(frame)
        assert c.getAttr(f"{shape}.deformRotateOrder") == (frame - 1) % 6
        c.setAttr(f"{shape}.deformType", 0)
        matrix_bounds = _local_bounds(maya_om, shape)
        bounds_by_frame[frame] = matrix_bounds
        expected = tuple(
            value - translate[index % 3]
            for index, value in enumerate(matrix_bounds)
        )
        for mode in (2, 3):
            c.setAttr(f"{shape}.deformType", mode)
            assert _local_bounds(maya_om, shape) == pytest.approx(
                expected, abs=1e-9
            )
    assert bounds_by_frame[6] != pytest.approx(bounds_by_frame[7])


def test_deformable_cube_authored_rotations_duplicate_and_reopen(
    maya_cmds, maya_om, new_scene, tmp_path
):
    """保存した Quaternion と Euler が複製および再読込後も形状を回転する。"""
    c = maya_cmds
    _load_bd_util_nodes(c)
    c.currentUnit(linear="cm", angle="deg")
    parent = c.createNode("transform", name="rotationCtrl")
    shape = c.createNode(
        _DEFORMABLE_CUBE_TYPE, parent=parent, name="rotationShape"
    )
    shape = c.ls(shape, long=True)[0]
    c.setAttr(f"{shape}.drawStyle", 1)
    c.setAttr(f"{shape}.offset1P", 1.25)
    rest = (-0.5, -0.5, -0.5, 1.25, 0.5, 0.5)
    quat_bounds = (-0.5, -0.5, -0.5, 0.5, 1.25, 0.5)
    c.setAttr(f"{shape}.deformType", 2)
    assert _local_bounds(maya_om, shape) == pytest.approx(rest)
    for quat, expected in (
        ((0.0, 0.0, 0.0, 0.0), rest),
        ((0.0, 0.0, 1.0, 1.0), quat_bounds),
        ((0.0, 0.0, 1e200, 1e200), quat_bounds),
        ((0.0, 0.0, -1e-200, -1e-200), quat_bounds),
        ((0.0, 0.0, -2.0, -2.0), quat_bounds),
    ):
        for axis, value in zip("XYZW", quat):
            c.setAttr(f"{shape}.deformQuat{axis}", value)
        assert _local_bounds(maya_om, shape) == pytest.approx(expected)

    (duplicate,) = c.duplicate(parent, name="rotationDuplicateCtrl")
    (duplicate_shape,) = c.listRelatives(duplicate, shapes=True, fullPath=True)
    assert c.getAttr(f"{duplicate_shape}.deformType") == 2
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        quat_bounds
    )

    c.setAttr(f"{shape}.deformRotateY", -90.0)
    c.setAttr(f"{shape}.deformRotateOrder", 5)
    c.setAttr(f"{shape}.deformType", 3)
    euler_bounds = (-0.5, -0.5, -0.5, 0.5, 0.5, 1.25)
    assert _local_bounds(maya_om, shape) == pytest.approx(euler_bounds)
    path = str(tmp_path / "cube_authored_rotations.ma")
    c.file(rename=path)
    c.file(save=True, type="mayaAscii", force=True)
    c.file(path, open=True, force=True)

    assert c.getAttr(f"{shape}.deformType") == 3
    assert c.getAttr(f"{shape}.deformRotateOrder") == 5
    assert _local_bounds(maya_om, shape) == pytest.approx(euler_bounds)
    assert c.getAttr(f"{duplicate_shape}.deformType") == 2
    assert c.getAttr(f"{duplicate_shape}.deformQuatW") == -2.0
    assert _local_bounds(maya_om, duplicate_shape) == pytest.approx(
        quat_bounds
    )


@pytest.mark.parametrize(
    ("node_type", "type_id"),
    ((_FOCUS_BOX_TYPE, 0x00142720), (_DEFORMABLE_FOCUS_BOX_TYPE, 0x00142761)),
)
def test_focus_shape_public_type_and_static_attributes(
    maya_cmds, maya_om, new_scene, node_type, type_id
):
    """通常版と変形版の共通属性、変形入力、公開型を確認する。"""
    _load_bd_util_nodes(maya_cmds)
    mod = bdu.ModifierManager()
    bd_nodes = bdu.Nodes(modifier_manager=mod)
    transform, shape = getattr(bd_nodes.create.with_transform, node_type)(
        name="control", shape_name="focusShape"
    )
    bd_nodes.create.bdCtrlShp_Cube(parent=transform, name="cubeShape")
    mod.do_it_dag()

    assert maya_om.MNodeClass(node_type).typeId.id() == type_id
    draw = "geometry" if node_type == _FOCUS_BOX_TYPE else "subscene"
    assert maya_cmds.getClassification(node_type) == [
        f"drawdb/{draw}/{node_type}"
    ]
    assert bdu.node_types.resolve(node_type) is type(shape)
    existing = getattr(bd_nodes.existing, node_type)(shape.full_path)
    assert existing.m_obj == shape.m_obj
    assert existing.visibility.get() is True
    assert existing.showShape.get() is False
    for name in ("transformMatrix", "tm"):
        assert not maya_cmds.attributeQuery(
            name, node=shape.full_path, exists=True
        )
        assert not hasattr(type(existing), name)

    # 通常版の静的な9属性に、変形版だけが本体と同じ変形入力を加える
    extra = set()
    if node_type == _DEFORMABLE_FOCUS_BOX_TYPE:
        assert (
            type(shape) is bdu.node_types.BdCtrlShpDeformableFocusBoundingBox
        )
        assert shape.deformMatrix.get().matrix == maya_om.MMatrix()
        extra = _assert_deformation_attributes(
            maya_cmds, transform, shape, _FOCUS_BOX_TYPE, "_"
        )
    else:
        assert type(shape) is bdu.node_types.BdCtrlShpFocusBoundingBox

    attrs: list[tuple[str, str, bool | int | float]] = [
        ("showShape", "bool", False),
        ("axis1", "enum", 0),
        ("axis2", "enum", 2),
    ]
    half_unit = maya_om.MDistance.internalToUI(0.5)
    attrs.extend(
        (
            f"offset{axis}{side}",
            "doubleLinear",
            half_unit,
        )
        for axis in ("1", "2", "3")
        for side in ("P", "N")
    )
    locator = maya_cmds.createNode("locator")
    custom_names = {name for name, *_ in attrs}
    assert (
        set(maya_cmds.listAttr(shape.full_path))
        - set(maya_cmds.listAttr(locator))
        == custom_names | extra
    )
    assert [
        name
        for name in maya_cmds.listAttr(shape.full_path, channelBox=True)
        if name in custom_names
    ] == [name for name, *_ in attrs]
    node_fn = maya_om.MFnDependencyNode(shape.m_obj)
    for name, kind, default in attrs:
        plug = f"{shape.full_path}.{name}"
        assert (
            maya_cmds.attributeQuery(
                name, node=shape.full_path, shortName=True
            )
            == name
        )
        assert maya_cmds.getAttr(plug, type=True) == kind
        if kind == "enum":
            enum = maya_om.MFnEnumAttribute(node_fn.attribute(name))
            assert [enum.fieldName(value) for value in range(6)] == [
                "+X",
                "-X",
                "+Y",
                "-Y",
                "+Z",
                "-Z",
            ]
        assert maya_cmds.getAttr(plug) == pytest.approx(default)
        assert not maya_cmds.getAttr(plug, keyable=True)
        assert maya_cmds.getAttr(plug, channelBox=True)
        assert not maya_cmds.attributeQuery(
            name, node=shape.full_path, connectable=True
        )
        assert maya_cmds.attributeQuery(
            name, node=shape.full_path, storable=True
        )


def test_focus_shape_static_bounds_survive_scene_round_trip(
    maya_cmds, maya_om, new_scene, tmp_path
):
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE, parent=ctrl)
    (focus,) = maya_cmds.ls(focus, long=True)
    expected = (-0.5, -0.5, -2.25, 0.5, 0.5, 0.5)
    maya_cmds.setAttr(f"{focus}.axis1", 5)
    maya_cmds.setAttr(
        f"{focus}.offset1P", maya_om.MDistance.internalToUI(2.25)
    )
    maya_cmds.setAttr(f"{focus}.showShape", True)
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)

    scene_path = tmp_path / "focus_static.ma"
    maya_cmds.file(rename=str(scene_path))
    maya_cmds.file(save=True, type="mayaAscii", force=True)
    maya_cmds.file(new=True, force=True)
    maya_cmds.file(str(scene_path), open=True, force=True)
    assert maya_cmds.getAttr(f"{focus}.showShape")
    assert maya_cmds.getAttr(f"{focus}.axis1") == 5
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)


def test_focus_shape_frames_follow_keyed_parent_at_current_time(
    maya_cmds, maya_om, new_scene
):
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(_FOCUS_BOX_TYPE, parent=ctrl)
    to_ui = maya_om.MDistance.internalToUI
    maya_cmds.setAttr(f"{focus}.offset1N", to_ui(-1.25))
    maya_cmds.setAttr(f"{focus}.offset1P", to_ui(2.25))
    original = _local_bounds(maya_om, focus)
    maya_cmds.createNode(_FIXED_CUBE_TYPE, parent=ctrl)
    frames_and_offsets = ((1, 3.0), (10, 13.0))
    for frame, offset in frames_and_offsets:
        maya_cmds.setKeyframe(
            ctrl,
            attribute="translateX",
            time=frame,
            value=to_ui(offset),
        )
    maya_cmds.select(ctrl)

    for visible in (False, True):
        maya_cmds.setAttr(f"{focus}.showShape", visible)
        for frame, offset in (*frames_and_offsets, *frames_and_offsets):
            maya_cmds.currentTime(frame)
            assert _framed_x(maya_cmds, maya_om) == pytest.approx(
                offset + 1.75
            )
            assert _local_bounds(maya_om, focus) == pytest.approx(original)


def test_deformable_focus_frames_follow_connected_matrix(
    maya_cmds, maya_om, new_scene
):
    """調整線の表示にかかわらず接続先の変形と親の移動を一度ずつ反映する。"""
    c = maya_cmds
    _load_bd_util_nodes(c)
    ctrl = c.createNode("transform")
    focus = c.createNode(_DEFORMABLE_FOCUS_BOX_TYPE, parent=ctrl)
    c.createNode(_FIXED_CUBE_TYPE, parent=ctrl)
    driver = c.createNode("transform")
    to_ui = maya_om.MDistance.internalToUI
    c.setAttr(f"{ctrl}.translateX", to_ui(3.0))
    c.setAttr(f"{focus}.offset1N", to_ui(-1.0))
    c.setAttr(f"{focus}.offset1P", to_ui(2.0))
    c.connectAttr(f"{driver}.matrix", f"{focus}.deformMatrix")
    frames = ((1, 4.0), (10, -2.0))
    for frame, x in frames:
        c.setKeyframe(f"{driver}.translateX", time=frame, value=to_ui(x))
    c.select(ctrl)

    # 境界の直接照会でキャッシュを更新する前にフォーカス先を検査する
    for visible in (False, True, False):
        c.setAttr(f"{focus}.showShape", visible)
        for frame, x in (*frames, *frames):
            c.currentTime(frame)
            assert _framed_x(c, maya_om) == pytest.approx(3.0 + x + 1.5)
            expected = (x + 1.0, -0.5, -0.5, x + 2.0, 0.5, 0.5)
            assert _local_bounds(maya_om, focus) == pytest.approx(expected)

    # 非アクティブな入力の変更は、方式を切り替えて初めて反映する
    c.setAttr(f"{focus}.deformScaleX", -2.0)
    assert _framed_x(c, maya_om) == pytest.approx(2.5)
    c.setAttr(f"{focus}.deformType", 1)
    assert _framed_x(c, maya_om) == pytest.approx(0.0)
    c.currentTime(1)
    assert _framed_x(c, maya_om) == pytest.approx(0.0)


@pytest.mark.parametrize("node_type", _FOCUS_BOX_TYPES)
def test_focus_shape_hidden_edits_update_framing_through_undo_redo(
    maya_cmds, maya_om, new_scene, node_type
):
    """調整線を隠したまま軸と範囲の編集や取り消しを反映する。"""
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(node_type, parent=ctrl)
    maya_cmds.createNode(_FIXED_CUBE_TYPE, parent=ctrl)
    maya_cmds.select(ctrl)
    assert maya_cmds.getAttr(f"{focus}.showShape") is False

    def assert_bounds_and_framing(bounds, center_x):
        """履歴を進めず境界とフォーカス先を確認する。"""
        assert _local_bounds(maya_om, focus) == pytest.approx(bounds)
        recording = maya_cmds.undoInfo(query=True, state=True)
        maya_cmds.undoInfo(stateWithoutFlush=False)
        try:
            assert _framed_x(maya_cmds, maya_om) == pytest.approx(center_x)
        finally:
            maya_cmds.undoInfo(stateWithoutFlush=recording)

    assert_bounds_and_framing(_CUBE_BOUNDS, 0.0)
    maya_cmds.setAttr(
        f"{focus}.offset1P",
        maya_om.MDistance.internalToUI(3.5),
    )
    adjusted = (-0.5, -0.5, -0.5, 3.5, 0.5, 0.5)
    assert_bounds_and_framing(adjusted, 1.5)
    maya_cmds.undo()
    assert_bounds_and_framing(_CUBE_BOUNDS, 0.0)
    maya_cmds.redo()
    assert_bounds_and_framing(adjusted, 1.5)

    maya_cmds.setAttr(f"{focus}.axis1", 1)
    flipped = (-3.5, -0.5, -0.5, 0.5, 0.5, 0.5)
    assert_bounds_and_framing(flipped, -1.5)
    maya_cmds.undo()
    assert_bounds_and_framing(adjusted, 1.5)
    maya_cmds.redo()
    assert_bounds_and_framing(flipped, -1.5)


@pytest.mark.parametrize(
    ("first", "second", "flat", "expected"),
    [
        pytest.param(
            0,
            2,
            (7.0, 0.0, -1.25, 9.0, 0.0, 2.75),
            (7.0, 2.0, -1.25, 9.0, 5.0, 2.75),
            id="xy",
        ),
        pytest.param(
            3,
            2,
            (-2.75, -9.0, 0.0, 1.25, -7.0, 0.0),
            (-2.75, -9.0, 2.0, 1.25, -7.0, 5.0),
            id="minus-y-same-axis",
        ),
    ],
)
@pytest.mark.parametrize("node_type", _FOCUS_BOX_TYPES)
def test_focus_shape_bounds_stay_independent_of_preview_and_sibling(
    maya_cmds, maya_om, new_scene, first, second, flat, expected, node_type
):
    """平面や符号付き軸の境界が調整線や本体の状態に依存しないことを確認する。"""
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(node_type, parent=ctrl)
    body = maya_cmds.createNode(_FIXED_CUBE_TYPE, parent=ctrl)

    assert _local_bounds(maya_om, focus) == pytest.approx(_CUBE_BOUNDS)
    to_ui = maya_om.MDistance.internalToUI
    maya_cmds.setAttr(f"{focus}.axis1", first)
    maya_cmds.setAttr(f"{focus}.axis2", second)
    distances = {
        "offset1P": 7.0,
        "offset1N": -9.0,
        "offset2P": 0.0,
        "offset2N": 0.0,
        "offset3P": 2.75,
        "offset3N": 1.25,
    }
    for attr, value in distances.items():
        maya_cmds.setAttr(f"{focus}.{attr}", to_ui(value))
    assert _local_bounds(maya_om, focus) == pytest.approx(flat)

    distances["offset2N"] = -2.0
    distances["offset2P"] = 5.0
    for attr in ("offset2N", "offset2P"):
        maya_cmds.setAttr(f"{focus}.{attr}", to_ui(distances[attr]))
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)
    maya_cmds.setAttr(f"{focus}.showShape", True)
    assert _local_bounds(maya_om, focus) == pytest.approx(expected)
    assert _local_bounds(maya_om, body) == pytest.approx(_CUBE_BOUNDS)

    maya_cmds.setAttr(f"{body}.axis1", first)
    maya_cmds.setAttr(f"{body}.axis2", second)
    for attr, value in distances.items():
        maya_cmds.setAttr(f"{body}.{attr}", to_ui(value))
    assert _local_bounds(maya_om, body) == pytest.approx(expected)

    (duplicate,) = maya_cmds.duplicate(ctrl, name="copy")
    duplicated_focus, _ = maya_cmds.listRelatives(
        duplicate, shapes=True, fullPath=True
    )
    assert _local_bounds(maya_om, duplicated_focus) == pytest.approx(expected)
    assert maya_cmds.getAttr(f"{duplicated_focus}.showShape")


@pytest.mark.parametrize("node_type", _FOCUS_BOX_TYPES)
def test_focus_shape_rejects_incoming_connections_and_keys(
    maya_cmds, new_scene, node_type
):
    """静的な調整線と距離の属性への接続やキーを拒否する。"""
    _load_bd_util_nodes(maya_cmds)
    focus = maya_cmds.createNode(node_type)
    source = maya_cmds.createNode("network")
    for attribute, kind in (
        ("showShape", "bool"),
        ("offset1N", "doubleLinear"),
    ):
        maya_cmds.addAttr(source, longName=attribute, attributeType=kind)
        destination = f"{focus}.{attribute}"
        with pytest.raises(RuntimeError):
            maya_cmds.connectAttr(f"{source}.{attribute}", destination)
        assert not maya_cmds.connectionInfo(destination, isDestination=True)
        assert maya_cmds.setKeyframe(focus, attribute=attribute, time=1) == 0
        assert (
            maya_cmds.keyframe(destination, query=True, keyframeCount=True)
            == 0
        )


@pytest.mark.parametrize("node_type", _FOCUS_BOX_TYPES)
def test_fixed_shape_channel_box_and_focus_override_defaults(
    maya_cmds, new_scene, node_type
):
    """ロケーター属性の表示とフォーカスの描画上書きのロックを確認する。"""
    _load_bd_util_nodes(maya_cmds)
    cube = maya_cmds.createNode(_FIXED_CUBE_TYPE)
    focus = maya_cmds.createNode(node_type)
    locator = maya_cmds.createNode("locator")

    for attribute in ("localPosition", "localScale"):
        for axis in "XYZ":
            name = f"{attribute}{axis}"
            for shape in (cube, focus):
                plug = f"{shape}.{name}"
                assert not maya_cmds.getAttr(plug, channelBox=True)
                assert not maya_cmds.getAttr(plug, keyable=True)
            assert maya_cmds.getAttr(f"{locator}.{name}", channelBox=True)

    focus_override = f"{focus}.overrideEnabled"
    assert maya_cmds.getAttr(focus_override, lock=True)
    with pytest.raises(RuntimeError):
        maya_cmds.setAttr(focus_override, True)
    assert not maya_cmds.getAttr(focus_override)

    for shape in (cube, locator):
        assert not maya_cmds.getAttr(f"{shape}.overrideEnabled", lock=True)


@pytest.mark.parametrize("node_type", _FOCUS_BOX_TYPES)
def test_focus_shape_frames_first_visible_sibling(
    maya_cmds, maya_om, new_scene, node_type
):
    """先頭の可視シェイプからフォーカス先が決まることを確認する。"""
    _load_bd_util_nodes(maya_cmds)
    ctrl = maya_cmds.createNode("transform")
    focus = maya_cmds.createNode(node_type, parent=ctrl)
    body = maya_cmds.createNode(_FIXED_CUBE_TYPE, parent=ctrl)
    to_ui = maya_om.MDistance.internalToUI
    maya_cmds.setAttr(f"{ctrl}.translateX", to_ui(3.0))
    maya_cmds.setAttr(f"{focus}.offset1N", to_ui(-9.5))
    maya_cmds.setAttr(f"{focus}.offset1P", to_ui(10.5))
    maya_cmds.select(ctrl)

    assert _framed_x(maya_cmds, maya_om) == pytest.approx(13.0)
    maya_cmds.reorder(body, front=True)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(3.0)
    maya_cmds.reorder(focus, front=True)
    maya_cmds.setAttr(f"{focus}.visibility", False)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(3.0)
    maya_cmds.setAttr(f"{focus}.visibility", True)
    maya_cmds.setAttr(f"{focus}.showShape", True)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(13.0)

    maya_cmds.setAttr(f"{focus}.showShape", False)
    maya_cmds.setAttr(f"{focus}.overrideVisibility", False)
    maya_cmds.setAttr(f"{focus}.overrideEnabled", lock=False)
    maya_cmds.setAttr(f"{focus}.overrideEnabled", True)
    assert _framed_x(maya_cmds, maya_om) == pytest.approx(13.0)


@pytest.mark.parametrize(
    ("extension", "file_type"),
    (("ma", "mayaAscii"), ("mb", "mayaBinary")),
)
def test_registered_nodes_round_trip(
    maya_cmds,
    maya_om,
    new_scene,
    tmp_path,
    extension,
    file_type,
):
    plugin_name = _load_bd_util_nodes(maya_cmds)
    node_types = maya_cmds.pluginInfo(plugin_name, query=True, dependNode=True)
    expected_nodes = {}
    for index, node_type in enumerate(node_types):
        node_name = maya_cmds.createNode(
            node_type, name=f"bd_round_trip_{index:03d}"
        )
        expected_nodes[node_name] = (
            node_type,
            maya_om.MNodeClass(node_type).typeId.id(),
        )

    scene_path = tmp_path / f"bd_util_nodes.{extension}"
    maya_cmds.file(rename=str(scene_path))
    maya_cmds.file(save=True, type=file_type, force=True)
    maya_cmds.file(new=True, force=True)
    maya_cmds.file(str(scene_path), open=True, force=True)

    for node_name, (node_type, type_id) in expected_nodes.items():
        assert maya_cmds.nodeType(node_name) == node_type

        selection = maya_om.MSelectionList()
        selection.add(node_name)
        node_fn = maya_om.MFnDependencyNode(selection.getDependNode(0))
        assert node_fn.typeId.id() == type_id
