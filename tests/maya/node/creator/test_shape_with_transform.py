# coding: utf-8
from __future__ import annotations

import pytest


def test_shape_with_transform_creates_named_pair_and_supports_undo_redo(
    new_scene,
    maya_cmds,
):
    from bd_util.maya.node.creator import NodeCreator
    from bd_util.maya.node.modifier import ModifierManager
    from bd_util.maya.node.operator.node.dag.shape.mesh import Mesh
    from bd_util.maya.node.operator.node.dag.transform._core import Transform

    modifier_manager = ModifierManager()
    node_creator = NodeCreator(modifier_manager=modifier_manager)

    transform, mesh = node_creator.with_transform.mesh(name="mesh")

    assert isinstance(transform, Transform)
    assert isinstance(mesh, Mesh)
    assert transform.modifier_manager is modifier_manager
    assert mesh.modifier_manager is modifier_manager
    assert node_creator.with_transform.modifier_manager is modifier_manager

    modifier_manager.do_it_dag()

    assert transform.full_path == "|mesh"
    assert mesh.full_path == "|mesh|meshShape"
    assert maya_cmds.nodeType(mesh.full_path) == "mesh"
    assert mesh.parent is not None
    assert mesh.parent.m_obj == transform.m_obj

    modifier_manager.undo_it()
    assert not maya_cmds.objExists("mesh")

    modifier_manager.redo_it()
    assert transform.full_path == "|mesh"
    assert mesh.full_path == "|mesh|meshShape"


def test_shape_with_transform_accepts_parent_and_explicit_shape_name(
    new_scene,
    maya_cmds,
):
    from bd_util.maya.node.creator import NodeCreator
    from bd_util.maya.node.operator.node.dag.shape.camera import Camera

    node_creator = NodeCreator()
    group = node_creator.transform(name="group")
    transform, camera = node_creator.with_transform.camera(
        name="camera",
        shape_name="renderCameraShape",
        parent=group,
    )

    node_creator.modifier_manager.do_it_dag()

    assert isinstance(camera, Camera)
    assert transform.full_path == "|group|camera"
    assert camera.full_path == "|group|camera|renderCameraShape"
    assert maya_cmds.listRelatives(
        transform.full_path,
        shapes=True,
        fullPath=True,
    ) == [camera.full_path]


def test_shape_with_transform_supports_dynamic_create(new_scene, maya_cmds):
    from bd_util.maya.node.creator import NodeCreator
    from bd_util.maya.node.operator.node.dag.shape.nurbs_surface import (
        NurbsSurface,
    )

    node_creator = NodeCreator()
    transform, surface = node_creator.with_transform.create(
        "nurbsSurface",
        name="surface",
    )

    node_creator.modifier_manager.do_it_dag()

    assert isinstance(surface, NurbsSurface)
    assert transform.full_path == "|surface"
    assert surface.full_path == "|surface|surfaceShape"
    assert maya_cmds.nodeType(surface.full_path) == "nurbsSurface"


def test_shape_with_transform_exposes_only_creatable_shapes(new_scene):
    from bd_util.maya.node.creator import NodeCreator

    node_creator = NodeCreator()
    creator = node_creator.with_transform
    mesh_creator = creator.mesh

    assert node_creator.with_transform is creator
    assert creator.mesh is mesh_creator
    assert len(creator.available_node_names()) == 147
    assert {
        "bdCtrlShp_ArcAxial",
        "bdCtrlShp_ArcRadial",
        "bdCtrlShp_ArrowPlanar",
        "bdCtrlShp_ArrowSpatial",
        "bdCtrlShp_Circle",
        "bdCtrlShp_CircleArrowAxial",
        "bdCtrlShp_CircleArrowPlanar",
        "bdCtrlShp_CircleArrowSpatial",
        "bdCtrlShp_Sphere",
        "bdCtrlShp_Octahedron",
        "bdCtrlShp_Cylinder",
        "bdCtrlShp_Capsule",
        "bdCtrlShp_Diamond",
        "bdCtrlShp_DiamondArrowAxial",
        "bdCtrlShp_DiamondArrowPlanar",
        "bdCtrlShp_DiamondArrowSpatial",
        "bdCtrlShp_Gear",
        "bdCtrlShp_Triangle",
        "bdCtrlShp_ColorCornerCube",
        "bdCtrlShp_ColorCrossLine3Axis",
        "bdCtrlShp_ColorSphere",
        "bdCtrlShp_ColorCube",
        "bdCtrlShp_CrossLine",
        "bdCtrlShp_CrossArcRadial",
        "bdCtrlShp_CrossArcAxial",
        "bdCtrlShp_CrossLine3Axis",
        "bdCtrlShp_Cube",
        "bdCtrlShp_DeformableArcAxial",
        "bdCtrlShp_DeformableArcRadial",
        "bdCtrlShp_DeformableArrowPlanar",
        "bdCtrlShp_DeformableArrowSpatial",
        "bdCtrlShp_DeformableCircle",
        "bdCtrlShp_DeformableCircleArrowAxial",
        "bdCtrlShp_DeformableCircleArrowPlanar",
        "bdCtrlShp_DeformableCircleArrowSpatial",
        "bdCtrlShp_DeformableSphere",
        "bdCtrlShp_DeformableOctahedron",
        "bdCtrlShp_DeformableCylinder",
        "bdCtrlShp_DeformableCapsule",
        "bdCtrlShp_DeformableDiamond",
        "bdCtrlShp_DeformableFocusBoundingBox",
        "bdCtrlShp_DeformableGear",
        "bdCtrlShp_DeformableDiamondArrowAxial",
        "bdCtrlShp_DeformableDiamondArrowPlanar",
        "bdCtrlShp_DeformableDiamondArrowSpatial",
        "bdCtrlShp_DeformableTriangle",
        "bdCtrlShp_DeformableColorCornerCube",
        "bdCtrlShp_DeformableColorCrossLine3Axis",
        "bdCtrlShp_DeformableColorSphere",
        "bdCtrlShp_DeformableColorCube",
        "bdCtrlShp_DeformableCrossLine",
        "bdCtrlShp_DeformableCrossArcRadial",
        "bdCtrlShp_DeformableCrossArcAxial",
        "bdCtrlShp_DeformableCrossLine3Axis",
        "bdCtrlShp_DeformableCube",
        "bdCtrlShp_DeformableLine",
        "bdCtrlShp_DeformableSquare",
        "bdCtrlShp_DeformableSquareArrowAxial",
        "bdCtrlShp_DeformableSquareArrowPlanar",
        "bdCtrlShp_DeformableSquareArrowSpatial",
        "bdCtrlShp_Gallery",
        "bdCtrlShp_Line",
        "bdCtrlShp_Square",
        "bdCtrlShp_SquareArrowAxial",
        "bdCtrlShp_SquareArrowPlanar",
        "bdCtrlShp_SquareArrowSpatial",
    }.issubset(creator.available_node_names())
    assert "mesh" in creator.available_node_names()
    assert {
        "bdControllerShape",
        "bdCtrlShpL_Cube",
        "bdCtrlShpL_DeformableCube",
        "bdCtrlShpL_FocusBoundingBox",
        "bdCtrlShpF_Cube",
        "bdCtrlShpF_DeformableCube",
        "bdCtrlShpF_DeformableSimpleCube",
        "bdCtrlShpF_SimpleCube",
        "bdCtrlShp_DeformableSimpleSquare",
        "bdCtrlShp_SimpleSquare",
        "bdCtrlShp_DeformableTemplateSquare",
        "bdCtrlShp_TemplateSquare",
        "bdShpL_Cube",
        "bdShpL_DeformableCube",
        "bdCtrlShpL_SimpleCube",
        "bdCtrlShpL_DeformableSimpleCube",
    }.isdisjoint(creator.available_node_names())
    assert "bdCtrlShp_FocusBoundingBox" in creator.available_node_names()
    assert "bdShpL_FocusBoundingSquare" not in creator.available_node_names()
    assert "nurbsSurface" in dir(creator)
    assert "plusMinusAverage" not in dir(creator)
    assert "SphereLocator" not in dir(creator)

    with pytest.raises(AttributeError, match="Unsupported shape node type"):
        creator.plusMinusAverage()
    with pytest.raises(AttributeError, match="Unsupported node type"):
        creator.SphereLocator()
