# coding: utf-8
from __future__ import annotations

import os
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

pytestmark = pytest.mark.maya

_REPOSITORY_ROOT = Path(__file__).resolve().parents[7]
_PACKAGE_ROOT = _REPOSITORY_ROOT / "bakedanuki" / "bakedanuki-util"
_TEMPLATE_DIRECTORY = _PACKAGE_ROOT / "templates" / "node_editor"
_TRANSFORM_MATRIX = ("transformMatrix", "matrix")
_DEFORM_MATRIX = ("deformMatrix", "matrix")
_DEFORM_SCALE = ("deformScale", "double3")
_DEFORM_QUAT = ("deformQuat", "TdataCompound")
_DEFORM_ROTATE = ("deformRotate", "double3")
_DEFORM_ROTATE_ORDER = ("deformRotateOrder", "enum")
_DRAW_ON_TOP = ("drawOnTop", "bool")
_TRANSPARENCY = ("transparency", "float")
_DRAW_PORTS = (
    _DRAW_ON_TOP,
    _TRANSPARENCY,
    ("drawWidth", "float"),
)
_DEFORM_PORTS = (
    _DEFORM_MATRIX,
    _DEFORM_SCALE,
    _DEFORM_QUAT,
    _DEFORM_ROTATE,
    _DEFORM_ROTATE_ORDER,
)
_FOCUS_BOX_TYPE = "bdCtrlShp_FocusBoundingBox"
_GALLERY_TYPE = "bdCtrlShp_Gallery"
_SHAPE_PORTS = {
    "bdCtrlShp_ArrowPlanar": _DRAW_PORTS,
    "bdCtrlShp_DeformableArrowPlanar": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_SquareArrowPlanar": _DRAW_PORTS,
    "bdCtrlShp_DeformableSquareArrowPlanar": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_DiamondArrowPlanar": _DRAW_PORTS,
    "bdCtrlShp_DeformableDiamondArrowPlanar": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_CircleArrowPlanar": _DRAW_PORTS,
    "bdCtrlShp_DeformableCircleArrowPlanar": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_SquareArrowAxial": _DRAW_PORTS,
    "bdCtrlShp_DeformableSquareArrowAxial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_DiamondArrowAxial": _DRAW_PORTS,
    "bdCtrlShp_DeformableDiamondArrowAxial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_CircleArrowAxial": _DRAW_PORTS,
    "bdCtrlShp_DeformableCircleArrowAxial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_ArrowSpatial": _DRAW_PORTS,
    "bdCtrlShp_DeformableArrowSpatial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_SquareArrowSpatial": _DRAW_PORTS,
    "bdCtrlShp_DeformableSquareArrowSpatial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_DiamondArrowSpatial": _DRAW_PORTS,
    "bdCtrlShp_DeformableDiamondArrowSpatial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_CircleArrowSpatial": _DRAW_PORTS,
    "bdCtrlShp_DeformableCircleArrowSpatial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Cube": _DRAW_PORTS,
    "bdCtrlShp_DeformableCube": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Square": _DRAW_PORTS,
    "bdCtrlShp_DeformableSquare": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Circle": _DRAW_PORTS,
    "bdCtrlShp_DeformableCircle": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Sphere": _DRAW_PORTS,
    "bdCtrlShp_DeformableSphere": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Octahedron": _DRAW_PORTS,
    "bdCtrlShp_DeformableOctahedron": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Cylinder": _DRAW_PORTS,
    "bdCtrlShp_DeformableCylinder": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Capsule": _DRAW_PORTS,
    "bdCtrlShp_DeformableCapsule": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_CrossArcRadial": _DRAW_PORTS,
    "bdCtrlShp_DeformableCrossArcRadial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_CrossArcAxial": _DRAW_PORTS,
    "bdCtrlShp_DeformableCrossArcAxial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Diamond": _DRAW_PORTS,
    "bdCtrlShp_DeformableDiamond": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Gear": _DRAW_PORTS,
    "bdCtrlShp_DeformableGear": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_Triangle": _DRAW_PORTS,
    "bdCtrlShp_DeformableTriangle": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_ArcRadial": _DRAW_PORTS,
    "bdCtrlShp_DeformableArcRadial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_ArcAxial": _DRAW_PORTS,
    "bdCtrlShp_DeformableArcAxial": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_DeformableLine": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_CrossLine": _DRAW_PORTS,
    "bdCtrlShp_DeformableCrossLine": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_CrossLine3Axis": _DRAW_PORTS,
    "bdCtrlShp_DeformableCrossLine3Axis": (*_DRAW_PORTS, *_DEFORM_PORTS),
    "bdCtrlShp_ColorCornerCube": _DRAW_PORTS,
    "bdCtrlShp_DeformableColorCornerCube": (*_DRAW_PORTS, _DEFORM_SCALE),
    "bdCtrlShp_ColorCrossLine3Axis": _DRAW_PORTS,
    "bdCtrlShp_DeformableColorCrossLine3Axis": (*_DRAW_PORTS, _DEFORM_SCALE),
    "bdCtrlShp_ColorSphere": _DRAW_PORTS,
    "bdCtrlShp_DeformableColorSphere": (*_DRAW_PORTS, _DEFORM_SCALE),
    "bdCtrlShp_DeformableColorCube": (*_DRAW_PORTS, _DEFORM_SCALE),
    _FOCUS_BOX_TYPE: (),
    "bdCtrlShp_DeformableFocusBoundingBox": _DEFORM_PORTS,
}


@pytest.fixture
def load_plugin(maya_cmds, new_scene):
    version = maya_cmds.about(version=True)
    plugin_path = Path(
        os.environ.get(
            "BD_UTIL_NODES_PLUGIN_PATH",
            _PACKAGE_ROOT / "plug-ins" / f"maya{version}" / "bdUtilNodes.mll",
        )
    )
    assert plugin_path.is_file(), f"Staged plug-in not found: {plugin_path}"
    maya_cmds.loadPlugin(str(plugin_path), quiet=True)


@pytest.mark.parametrize(
    ("node_type", "ports"),
    [
        pytest.param(
            _GALLERY_TYPE,
            (_TRANSFORM_MATRIX,),
            marks=pytest.mark.controller_shape,
        ),
        *_SHAPE_PORTS.items(),
    ],
)
def test_custom_view_ports(maya_cmds, load_plugin, node_type, ports):
    expected_ports = tuple(name for name, _ in ports)
    root = ET.parse(
        _TEMPLATE_DIRECTORY / f"NE{node_type}Template.xml"
    ).getroot()
    assert root.tag == "templates"
    template = root.find("template")
    view = root.find("view")
    template_name = f"NE{node_type}"
    assert template.attrib == {"name": template_name}
    assert view.attrib == {"name": "NEDefault", "template": template_name}
    assert tuple(property_.attrib for property_ in view) == tuple(
        {"name": name} for name in expected_ports
    )
    assert all(
        property_.tag == "property" and not list(property_)
        for property_ in view
    )

    shape = maya_cmds.createNode(node_type)
    assert maya_cmds.nodeType(shape) == node_type
    attributes = tuple(template)
    assert (
        tuple(attribute.attrib["name"] for attribute in attributes)
        == expected_ports
    )
    if node_type in _SHAPE_PORTS:
        for port in (_TRANSFORM_MATRIX, *_DEFORM_PORTS, *_DRAW_PORTS):
            if port in ports:
                continue
            name, _ = port
            assert not maya_cmds.attributeQuery(name, node=shape, exists=True)
    if node_type == _FOCUS_BOX_TYPE:
        assert maya_cmds.attributeQuery("showShape", node=shape, exists=True)

    if ports:
        assert root.find("using").attrib == {"package": "maya"}
    for attribute, (name, attribute_type) in zip(attributes, ports):
        assert attribute.tag == "attribute"
        assert attribute.attrib == {
            "name": name,
            "type": f"maya.{attribute_type}",
        }
        runtime_type = "double4" if name == "deformQuat" else attribute_type
        assert maya_cmds.getAttr(f"{shape}.{name}", type=True) == runtime_type
        assert (
            maya_cmds.attributeQuery(name, node=shape, shortName=True) == name
        )
        assert maya_cmds.attributeQuery(name, node=shape, connectable=True)
        assert attribute.findtext("label") == maya_cmds.attributeQuery(
            name, node=shape, niceName=True
        )


def test_every_module_version_resolves_the_distributed_templates():
    module_path = _REPOSITORY_ROOT / "bakedanuki" / "modules" / "bd_util.mod"
    blocks = []
    for raw_line in module_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("+ "):
            blocks.append((line.split(), []))
        elif line and not line.startswith("#"):
            assert blocks
            blocks[-1][1].append(line)

    assert blocks
    for header, settings in blocks:
        assignments = [
            setting.removeprefix("MAYA_CUSTOM_TEMPLATE_PATH+:=")
            for setting in settings
            if setting.startswith("MAYA_CUSTOM_TEMPLATE_PATH+:=")
        ]
        assert len(assignments) == 1, header
        template_directory = (
            module_path.parent / header[-1] / assignments[0]
        ).resolve()
        assert template_directory == _TEMPLATE_DIRECTORY.resolve()
        for node_type in (_GALLERY_TYPE, *_SHAPE_PORTS):
            assert (
                template_directory / f"NE{node_type}Template.xml"
            ).is_file()
        for node_type in (
            "bdCtrlShp_TemplateSquare",
            "bdCtrlShp_DeformableTemplateSquare",
        ):
            assert not (
                template_directory / f"NE{node_type}Template.xml"
            ).exists()
