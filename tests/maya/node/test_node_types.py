# coding: utf-8
from __future__ import annotations

import pytest


def test_node_types_exposes_base_and_concrete_classes(new_scene):
    import bd_util
    from bd_util.maya.node.operator.node._core import NodeOperator
    from bd_util.maya.node.operator.node.dag._core import DAG
    from bd_util.maya.node.operator.node.dag.shape._core import Shape
    from bd_util.maya.node.operator.node.dag.shape.locator import Locator
    from bd_util.maya.node.operator.node.dag.shape.sphere_locator import (
        SphereLocator,
    )
    from bd_util.maya.node.operator.node.dag.transform._core import Transform
    from bd_util.maya.node.operator.node.dag.transform.base_geometry_var_group import (
        BaseGeometryVarGroup,
    )
    from bd_util.maya.node.operator.node.dag.transform.ik_handle import (
        IkHandle,
    )
    from bd_util.maya.node.operator.node.dag.unknown_dag import UnknownDag

    node_types = bd_util.node_types

    assert node_types.NodeOperator is NodeOperator
    assert node_types.DAG is DAG
    assert node_types.Transform is Transform
    assert node_types.Shape is Shape
    assert node_types.BaseGeometryVarGroup is BaseGeometryVarGroup
    assert node_types.Locator is Locator
    assert node_types.SphereLocator is SphereLocator
    assert node_types.IkHandle is IkHandle
    assert node_types.UnknownDag is UnknownDag


def test_public_node_types_reference_the_same_classes(new_scene):
    import bd_util

    from bd_util.maya.node.operator.node.dag.transform.joint import Joint

    assert bd_util.node_types.Joint is Joint
    assert bd_util.node_types.maya2025.Joint is Joint
    assert bd_util.node_types.maya2026.Joint is Joint
    assert bd_util.node_types.maya2027.Joint is Joint
    assert bd_util.node_types.maya2025_plus.Joint is Joint
    assert bd_util.node_types.maya2026_plus.Joint is Joint
    assert bd_util.node_types.maya2027_plus.Joint is Joint
    assert "Joint" in dir(bd_util.node_types)


def test_minimum_version_node_types_follow_the_running_maya(new_scene):
    import bd_util as bdu
    from bd_util.maya.node._maya_version import maya_major_version

    if maya_major_version() == 2025:
        with pytest.raises(AttributeError, match="absoluteDL.*unavailable"):
            _ = bdu.node_types.maya2026_plus.AbsoluteDL
    else:
        assert (
            bdu.node_types.maya2026_plus.AbsoluteDL
            is bdu.node_types.maya2026.AbsoluteDL
        )


def test_node_types_resolves_exact_maya_node_type_names(new_scene):
    import bd_util
    from bd_util.maya.node.operator.node.dag.shape.locator import Locator
    from bd_util.maya.node.operator.node.dg.mash_audio import MASHAudio

    node_types = bd_util.node_types

    assert node_types.resolve("locator") is Locator
    assert node_types.resolve("MASH_Audio") is MASHAudio
    assert node_types.resolve("and") is node_types.And
    assert node_types.And.__name__ == "And"

    with pytest.raises(AttributeError, match="Unsupported node type"):
        node_types.resolve("Locator")
    with pytest.raises(AttributeError, match="Unsupported node type"):
        node_types.resolve("plus_minus_average")
    with pytest.raises(TypeError, match="node_type must be str"):
        node_types.resolve(1)  # type: ignore[arg-type]


def test_node_types_has_completion_names_and_caches_classes(new_scene):
    import bd_util
    from bd_util.maya.node._maya_version import maya_major_version

    node_types = bd_util.node_types
    class_names = node_types.available_class_names()

    expected_counts = {
        2025: 1336,
        2026: 1395,
        2027: 1404,
    }
    assert len(class_names) == expected_counts[maya_major_version()]
    assert class_names == tuple(sorted(class_names))
    assert {
        "NodeOperator",
        "DAG",
        "Transform",
        "Shape",
        "BaseGeometryVarGroup",
        "Locator",
        "IkHandle",
        "UnknownDag",
        "SphereLocator",
        "BdDeleteWithOwner",
        "BdCtrlShpArcAxial",
        "BdCtrlShpArcRadial",
        "BdCtrlShpArrowPlanar",
        "BdCtrlShpArrowSpatial",
        "BdCtrlShpCircle",
        "BdCtrlShpCircleArrowAxial",
        "BdCtrlShpCircleArrowPlanar",
        "BdCtrlShpCircleArrowSpatial",
        "BdCtrlShpGear",
        "BdCtrlShpSphere",
        "BdCtrlShpColorCornerCube",
        "BdCtrlShpColorCrossLine3Axis",
        "BdCtrlShpColorSphere",
        "BdCtrlShpColorCube",
        "BdCtrlShpCrossLine",
        "BdCtrlShpCrossLine3Axis",
        "BdCtrlShpCube",
        "BdCtrlShpDeformableArcAxial",
        "BdCtrlShpDeformableArcRadial",
        "BdCtrlShpDeformableArrowPlanar",
        "BdCtrlShpDeformableArrowSpatial",
        "BdCtrlShpDeformableCircle",
        "BdCtrlShpDeformableCircleArrowAxial",
        "BdCtrlShpDeformableCircleArrowPlanar",
        "BdCtrlShpDeformableCircleArrowSpatial",
        "BdCtrlShpDeformableGear",
        "BdCtrlShpDeformableSphere",
        "BdCtrlShpDeformableColorCornerCube",
        "BdCtrlShpDeformableColorCrossLine3Axis",
        "BdCtrlShpDeformableColorSphere",
        "BdCtrlShpDeformableColorCube",
        "BdCtrlShpDeformableCrossLine",
        "BdCtrlShpDeformableCrossLine3Axis",
        "BdCtrlShpDeformableCube",
        "BdCtrlShpDeformableDiamondArrowAxial",
        "BdCtrlShpDeformableDiamondArrowPlanar",
        "BdCtrlShpDeformableDiamondArrowSpatial",
        "BdCtrlShpDeformableFocusBoundingBox",
        "BdCtrlShpDeformableLine",
        "BdCtrlShpDeformableSquare",
        "BdCtrlShpDeformableSquareArrowAxial",
        "BdCtrlShpDeformableSquareArrowPlanar",
        "BdCtrlShpDeformableSquareArrowSpatial",
        "BdCtrlShpDiamondArrowAxial",
        "BdCtrlShpDiamondArrowPlanar",
        "BdCtrlShpDiamondArrowSpatial",
        "BdCtrlShpGallery",
        "BdCtrlShpFocusBoundingBox",
        "BdCtrlShpLine",
        "BdCtrlShpSquare",
        "BdCtrlShpSquareArrowAxial",
        "BdCtrlShpSquareArrowPlanar",
        "BdCtrlShpSquareArrowSpatial",
    }.issubset(class_names)
    assert "BdShpLFocusBoundingSquare" not in class_names
    assert {
        "BdControllerShape",
        "BdCtrlShpFCube",
        "BdCtrlShpFDeformableCube",
        "BdCtrlShpFSimpleCube",
        "BdCtrlShpFDeformableSimpleCube",
        "BdCtrlShpDeformableSimpleSquare",
        "BdCtrlShpSimpleSquare",
        "BdCtrlShpDeformableTemplateSquare",
        "BdCtrlShpTemplateSquare",
        "BdCtrlShpLCube",
        "BdCtrlShpLDeformableCube",
        "BdCtrlShpLFocusBoundingBox",
        "BdShpLCube",
        "BdShpLDeformableCube",
        "BdCtrlShpLSimpleCube",
        "BdCtrlShpLDeformableSimpleCube",
    }.isdisjoint(class_names)
    assert set(class_names).issubset(dir(node_types))
    assert node_types.Locator is node_types.Locator


def test_node_types_can_import_every_available_class(new_scene):
    import bd_util

    node_types = bd_util.node_types

    for class_name in node_types.available_class_names():
        node_cls = getattr(node_types, class_name)
        assert node_cls.__name__ == class_name


def test_node_types_rejects_unknown_class_name(new_scene):
    import bd_util

    node_types = bd_util.node_types

    with pytest.raises(AttributeError, match="Unsupported NodeOperator class"):
        _ = node_types.NotExistingNode
    with pytest.raises(AttributeError, match="Unsupported NodeOperator class"):
        _ = node_types.locator
