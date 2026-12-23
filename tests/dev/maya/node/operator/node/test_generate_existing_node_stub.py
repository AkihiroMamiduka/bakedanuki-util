# coding: utf-8
import ast
from pathlib import Path


def test_transform_stub_uses_public_manual_class():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    definitions = stub_generator.collect_node_definitions(python_root)
    transform = next(
        definition
        for definition in definitions
        if definition.node_type == "transform"
    )

    assert transform.class_name == "Transform"
    assert transform.module_name.endswith(".dag.transform._core")


def test_transform_stub_includes_concrete_classes():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    definitions = stub_generator.collect_node_definitions(python_root)
    definitions_by_type = {
        definition.node_type: definition for definition in definitions
    }

    expected_classes = {
        "aimConstraint": "AimConstraint",
        "airField": "AirField",
        "clipGhostShape": "ClipGhostShape",
        "collisionModel": "CollisionModel",
        "curveVarGroup": "CurveVarGroup",
        "dagContainer": "DagContainer",
        "dragField": "DragField",
        "fluidEmitter": "FluidEmitter",
        "fosterParent": "FosterParent",
        "geometryConstraint": "GeometryConstraint",
        "geometryVarGroup": "GeometryVarGroup",
        "gravityField": "GravityField",
        "hikEffector": "HikEffector",
        "hikFKJoint": "HikFKJoint",
        "hikGroundPlane": "HikGroundPlane",
        "hikHandle": "HikHandle",
        "hikIKEffector": "HikIKEffector",
        "ikEffector": "IkEffector",
        "ikHandle": "IkHandle",
        "instancer": "Instancer",
        "lodGroup": "LodGroup",
        "lookAt": "LookAt",
        "meshVarGroup": "MeshVarGroup",
        "newtonField": "NewtonField",
        "normalConstraint": "NormalConstraint",
        "nucleus": "Nucleus",
        "oldNormalConstraint": "OldNormalConstraint",
        "oldTangentConstraint": "OldTangentConstraint",
        "orientConstraint": "OrientConstraint",
        "parentConstraint": "ParentConstraint",
        "pointConstraint": "PointConstraint",
        "pointEmitter": "PointEmitter",
        "pointOnPolyConstraint": "PointOnPolyConstraint",
        "poleVectorConstraint": "PoleVectorConstraint",
        "place3dTexture": "Place3dTexture",
        "primitiveFalloff": "PrimitiveFalloff",
        "radialField": "RadialField",
        "rigidConstraint": "RigidConstraint",
        "scaleConstraint": "ScaleConstraint",
        "symmetryConstraint": "SymmetryConstraint",
        "subdivSurfaceVarGroup": "SubdivSurfaceVarGroup",
        "surfaceVarGroup": "SurfaceVarGroup",
        "tangentConstraint": "TangentConstraint",
        "textureDeformerHandle": "TextureDeformerHandle",
        "turbulenceField": "TurbulenceField",
        "uniformField": "UniformField",
        "ufeProxyTransform": "UfeProxyTransform",
        "unknownDag": "UnknownDag",
        "unknownTransform": "UnknownTransform",
        "volumeAxisField": "VolumeAxisField",
        "vortexField": "VortexField",
    }

    assert {
        node_type: definitions_by_type[node_type].class_name
        for node_type in expected_classes
    } == expected_classes


def test_stub_excludes_abstract_base_classes():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    definitions = stub_generator.collect_node_definitions(python_root)

    assert {definition.node_type for definition in definitions}.isdisjoint(
        {"baseGeometryVarGroup", "shape"}
    )


def test_gallery_is_in_public_definitions():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    node_types = {
        definition.node_type
        for definition in stub_generator.collect_node_definitions(python_root)
    }

    assert "bdCtrlShp_Gallery" in node_types
    assert "bdControllerShape" not in node_types


def test_shape_with_transform_stub_uses_only_creatable_shapes():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    definitions = stub_generator.collect_creatable_shape_definitions(
        python_root
    )

    assert len(definitions) == 147
    assert {
        ("bdCtrlShp_ArcAxial", "BdCtrlShpArcAxial"),
        ("bdCtrlShp_ArcRadial", "BdCtrlShpArcRadial"),
        ("bdCtrlShp_ArrowPlanar", "BdCtrlShpArrowPlanar"),
        ("bdCtrlShp_ArrowSpatial", "BdCtrlShpArrowSpatial"),
        ("bdCtrlShp_Capsule", "BdCtrlShpCapsule"),
        ("bdCtrlShp_Circle", "BdCtrlShpCircle"),
        ("bdCtrlShp_CircleArrowAxial", "BdCtrlShpCircleArrowAxial"),
        ("bdCtrlShp_CircleArrowPlanar", "BdCtrlShpCircleArrowPlanar"),
        ("bdCtrlShp_CircleArrowSpatial", "BdCtrlShpCircleArrowSpatial"),
        ("bdCtrlShp_Diamond", "BdCtrlShpDiamond"),
        ("bdCtrlShp_DiamondArrowAxial", "BdCtrlShpDiamondArrowAxial"),
        ("bdCtrlShp_DiamondArrowPlanar", "BdCtrlShpDiamondArrowPlanar"),
        ("bdCtrlShp_DiamondArrowSpatial", "BdCtrlShpDiamondArrowSpatial"),
        ("bdCtrlShp_Gear", "BdCtrlShpGear"),
        ("bdCtrlShp_Sphere", "BdCtrlShpSphere"),
        ("bdCtrlShp_ColorCornerCube", "BdCtrlShpColorCornerCube"),
        ("bdCtrlShp_ColorCrossLine3Axis", "BdCtrlShpColorCrossLine3Axis"),
        ("bdCtrlShp_ColorSphere", "BdCtrlShpColorSphere"),
        ("bdCtrlShp_ColorCube", "BdCtrlShpColorCube"),
        ("bdCtrlShp_CrossLine", "BdCtrlShpCrossLine"),
        ("bdCtrlShp_CrossArcRadial", "BdCtrlShpCrossArcRadial"),
        ("bdCtrlShp_CrossArcAxial", "BdCtrlShpCrossArcAxial"),
        ("bdCtrlShp_CrossLine3Axis", "BdCtrlShpCrossLine3Axis"),
        ("bdCtrlShp_Cube", "BdCtrlShpCube"),
        ("bdCtrlShp_Cylinder", "BdCtrlShpCylinder"),
        ("bdCtrlShp_DeformableArcAxial", "BdCtrlShpDeformableArcAxial"),
        ("bdCtrlShp_DeformableArcRadial", "BdCtrlShpDeformableArcRadial"),
        ("bdCtrlShp_DeformableArrowPlanar", "BdCtrlShpDeformableArrowPlanar"),
        (
            "bdCtrlShp_DeformableArrowSpatial",
            "BdCtrlShpDeformableArrowSpatial",
        ),
        ("bdCtrlShp_DeformableCapsule", "BdCtrlShpDeformableCapsule"),
        (
            "bdCtrlShp_DeformableColorCornerCube",
            "BdCtrlShpDeformableColorCornerCube",
        ),
        (
            "bdCtrlShp_DeformableColorCrossLine3Axis",
            "BdCtrlShpDeformableColorCrossLine3Axis",
        ),
        ("bdCtrlShp_DeformableColorSphere", "BdCtrlShpDeformableColorSphere"),
        ("bdCtrlShp_DeformableCircle", "BdCtrlShpDeformableCircle"),
        (
            "bdCtrlShp_DeformableCircleArrowAxial",
            "BdCtrlShpDeformableCircleArrowAxial",
        ),
        (
            "bdCtrlShp_DeformableCircleArrowPlanar",
            "BdCtrlShpDeformableCircleArrowPlanar",
        ),
        (
            "bdCtrlShp_DeformableCircleArrowSpatial",
            "BdCtrlShpDeformableCircleArrowSpatial",
        ),
        ("bdCtrlShp_DeformableDiamond", "BdCtrlShpDeformableDiamond"),
        (
            "bdCtrlShp_DeformableFocusBoundingBox",
            "BdCtrlShpDeformableFocusBoundingBox",
        ),
        ("bdCtrlShp_DeformableGear", "BdCtrlShpDeformableGear"),
        (
            "bdCtrlShp_DeformableDiamondArrowAxial",
            "BdCtrlShpDeformableDiamondArrowAxial",
        ),
        (
            "bdCtrlShp_DeformableDiamondArrowPlanar",
            "BdCtrlShpDeformableDiamondArrowPlanar",
        ),
        (
            "bdCtrlShp_DeformableDiamondArrowSpatial",
            "BdCtrlShpDeformableDiamondArrowSpatial",
        ),
        ("bdCtrlShp_DeformableSphere", "BdCtrlShpDeformableSphere"),
        ("bdCtrlShp_DeformableColorCube", "BdCtrlShpDeformableColorCube"),
        ("bdCtrlShp_DeformableCrossLine", "BdCtrlShpDeformableCrossLine"),
        (
            "bdCtrlShp_DeformableCrossArcAxial",
            "BdCtrlShpDeformableCrossArcAxial",
        ),
        (
            "bdCtrlShp_DeformableCrossArcRadial",
            "BdCtrlShpDeformableCrossArcRadial",
        ),
        (
            "bdCtrlShp_DeformableCrossLine3Axis",
            "BdCtrlShpDeformableCrossLine3Axis",
        ),
        ("bdCtrlShp_DeformableCube", "BdCtrlShpDeformableCube"),
        ("bdCtrlShp_DeformableCylinder", "BdCtrlShpDeformableCylinder"),
        ("bdCtrlShp_DeformableLine", "BdCtrlShpDeformableLine"),
        ("bdCtrlShp_DeformableOctahedron", "BdCtrlShpDeformableOctahedron"),
        ("bdCtrlShp_DeformableSquare", "BdCtrlShpDeformableSquare"),
        (
            "bdCtrlShp_DeformableSquareArrowAxial",
            "BdCtrlShpDeformableSquareArrowAxial",
        ),
        (
            "bdCtrlShp_DeformableSquareArrowPlanar",
            "BdCtrlShpDeformableSquareArrowPlanar",
        ),
        (
            "bdCtrlShp_DeformableSquareArrowSpatial",
            "BdCtrlShpDeformableSquareArrowSpatial",
        ),
        ("bdCtrlShp_Gallery", "BdCtrlShpGallery"),
        ("bdCtrlShp_Line", "BdCtrlShpLine"),
        ("bdCtrlShp_Octahedron", "BdCtrlShpOctahedron"),
        ("bdCtrlShp_Square", "BdCtrlShpSquare"),
        ("bdCtrlShp_SquareArrowAxial", "BdCtrlShpSquareArrowAxial"),
        ("bdCtrlShp_SquareArrowPlanar", "BdCtrlShpSquareArrowPlanar"),
        ("bdCtrlShp_SquareArrowSpatial", "BdCtrlShpSquareArrowSpatial"),
        ("bdCtrlShp_Triangle", "BdCtrlShpTriangle"),
        ("bdCtrlShp_DeformableTriangle", "BdCtrlShpDeformableTriangle"),
    }.issubset((item.node_type, item.class_name) for item in definitions)
    assert any(definition.node_type == "mesh" for definition in definitions)
    assert {
        "bdControllerShape",
        "bdCtrlShpL_Cube",
        "bdCtrlShpL_DeformableCube",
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
    }.isdisjoint(definition.node_type for definition in definitions)
    assert any(
        definition.node_type == "bdCtrlShp_FocusBoundingBox"
        and definition.class_name == "BdCtrlShpFocusBoundingBox"
        for definition in definitions
    )
    assert all(
        definition.node_type
        not in {"SphereLocator", "bdShpL_FocusBoundingSquare"}
        for definition in definitions
    )


def test_transform_creator_stub_uses_only_creatable_transforms():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    definitions = stub_generator.collect_creatable_transform_definitions(
        python_root
    )

    assert len(definitions) == 52
    assert any(
        definition.node_type == "ikHandle" for definition in definitions
    )
    assert all(
        definition.node_type != "baseGeometryVarGroup"
        for definition in definitions
    )


def test_underscore_node_type_uses_pascal_case_class_and_exact_method_name():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    definitions = stub_generator.collect_node_definitions(python_root)
    mash_audio = next(
        definition
        for definition in definitions
        if definition.node_type == "MASH_Audio"
    )

    assert mash_audio.class_name == "MASHAudio"
    assert mash_audio.method_name == "MASH_Audio"


def test_existing_node_stub_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    output_path = stub_generator.existing_node_stub_path(python_root)

    assert stub_generator.stub_code_is_current(
        output_path,
        stub_generator.generate_existing_node_stub_code(python_root),
    )


def test_nodes_stub_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    output_path = stub_generator.nodes_stub_path(python_root)

    assert stub_generator.stub_code_is_current(
        output_path,
        stub_generator.generate_nodes_stub_code(python_root),
    )


def test_versioned_accessors_stub_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    output_path = stub_generator.versioned_accessors_stub_path(python_root)

    assert stub_generator.stub_code_is_current(
        output_path,
        stub_generator.generate_versioned_accessors_stub_code(python_root),
    )


def test_typing_profiles_stub_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    assert stub_generator.stub_code_is_current(
        stub_generator.typing_profiles_stub_path(python_root),
        stub_generator.generate_typing_profiles_stub_code(),
    )


def test_versioned_creator_surfaces_follow_node_availability():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    tree = ast.parse(
        stub_generator.generate_versioned_accessors_stub_code(python_root)
    )
    classes = {
        statement.name: statement
        for statement in tree.body
        if isinstance(statement, ast.ClassDef)
    }

    def method_names(class_name: str) -> set[str]:
        return {
            statement.name
            for statement in classes[class_name].body
            if isinstance(statement, ast.FunctionDef)
        }

    common_names = method_names("_NodeCreatorCommon")
    maya_2025_names = method_names("_NodeCreatorMaya2025")
    maya_2026_names = method_names("_NodeCreatorMaya2026")
    maya_2027_names = method_names("_NodeCreatorMaya2027")
    maya_2026_plus_names = method_names("_NodeCreatorMaya2026Plus")

    assert "absolute" in common_names
    assert "bdCtrlShp_Gallery" in method_names(
        "_ShapeWithTransformCreatorCommon"
    )
    assert {
        "bdCtrlShp_Cube",
        "bdCtrlShp_DeformableCube",
        "bdCtrlShp_Gallery",
    }.issubset(common_names)
    assert {
        "controllerShape",
        "controllerShapeGallery",
        "bdControllerShape",
        "bdCtrlShpL_Cube",
        "bdCtrlShpL_DeformableCube",
        "bdShpL_Cube",
        "bdShpL_DeformableCube",
        "bdCtrlShpL_SimpleCube",
        "bdCtrlShpL_DeformableSimpleCube",
    }.isdisjoint(common_names)
    assert "__getattr__" not in common_names
    assert {"addDoubleLinear", "absoluteDL", "shotLabel"}.isdisjoint(
        common_names
    )
    assert "addDoubleLinear" in maya_2025_names
    assert "absoluteDL" not in maya_2025_names
    assert "addDoubleLinear" not in maya_2026_names
    assert "absoluteDL" in maya_2026_names
    assert "shotLabel" not in maya_2026_names
    assert {"absoluteDL", "shotLabel"}.issubset(maya_2027_names)
    assert "absoluteDL" in maya_2026_plus_names
    assert {"addDoubleLinear", "shotLabel"}.isdisjoint(maya_2026_plus_names)

    existing_common_names = method_names("_ExistingNodeAccessorCommon")
    assert "__getattr__" not in existing_common_names

    def public_node_type_names(
        maya_version: int | None = None,
        *,
        minimum_maya_version: int | None = None,
    ) -> set[str]:
        public_tree = ast.parse(
            stub_generator.generate_public_node_types_stub_code(
                python_root,
                maya_version,
                minimum_maya_version=minimum_maya_version,
            )
        )
        return {
            statement.target.id
            for statement in public_tree.body
            if isinstance(statement, ast.AnnAssign)
            and isinstance(statement.target, ast.Name)
        }

    common_names = public_node_type_names(None)
    maya_2025_names = public_node_type_names(2025)
    maya_2026_names = public_node_type_names(2026)
    maya_2027_names = public_node_type_names(2027)
    maya_2026_plus_names = public_node_type_names(minimum_maya_version=2026)

    assert "Absolute" in common_names
    assert {
        "BdCtrlShpGallery",
        "BdCtrlShpCube",
        "BdCtrlShpDeformableCube",
    }.issubset(common_names)
    assert {
        "BdControllerShape",
        "BdCtrlShpLCube",
        "BdCtrlShpLDeformableCube",
        "BdShpLCube",
        "BdShpLDeformableCube",
        "BdCtrlShpLSimpleCube",
        "BdCtrlShpLDeformableSimpleCube",
    }.isdisjoint(common_names)
    assert {"AddDoubleLinear", "AbsoluteDL", "ShotLabel"}.isdisjoint(
        common_names
    )
    assert "AddDoubleLinear" in maya_2025_names
    assert "AbsoluteDL" not in maya_2025_names
    assert "AddDoubleLinear" not in maya_2026_names
    assert "AbsoluteDL" in maya_2026_names
    assert "ShotLabel" not in maya_2026_names
    assert {"AbsoluteDL", "ShotLabel"}.issubset(maya_2027_names)
    assert "AbsoluteDL" in maya_2026_plus_names
    assert {"AddDoubleLinear", "ShotLabel"}.isdisjoint(maya_2026_plus_names)

    standard_surface_2026 = classes["_StandardSurfaceMaya2026"]
    assert len(standard_surface_2026.bases) == 1
    assert isinstance(standard_surface_2026.bases[0], ast.Name)
    assert (
        standard_surface_2026.bases[0].id
        == "_GeneratedStandardSurfaceMaya2026"
    )


def test_shape_with_transform_stub_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    output_path = stub_generator.shape_with_transform_stub_path(python_root)

    assert stub_generator.stub_code_is_current(
        output_path,
        stub_generator.generate_shape_with_transform_stub_code(python_root),
    )


def test_transform_creator_stub_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    output_path = stub_generator.transform_creator_stub_path(python_root)

    assert stub_generator.stub_code_is_current(
        output_path,
        stub_generator.generate_transform_creator_stub_code(python_root),
    )


def test_node_type_registry_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    output_path = stub_generator.node_type_registry_path(python_root)

    assert stub_generator.stub_code_is_current(
        output_path,
        stub_generator.generate_node_type_registry_code(python_root),
    )


def test_node_types_stub_matches_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    output_path = stub_generator.node_types_stub_path(python_root)

    assert stub_generator.stub_code_is_current(
        output_path,
        stub_generator.generate_node_types_stub_code(python_root),
    )


def test_public_node_types_stubs_match_generated_code():
    import bd_util
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    python_root = Path(bd_util.__file__).resolve().parent.parent
    for maya_version in (None, 2025, 2026, 2027):
        output_path = stub_generator.public_node_types_stub_path(
            python_root, maya_version
        )
        assert stub_generator.stub_code_is_current(
            output_path,
            stub_generator.generate_public_node_types_stub_code(
                python_root, maya_version
            ),
        )
    for minimum_version in (2025, 2026, 2027):
        output_path = stub_generator.public_node_types_stub_path(
            python_root, minimum_maya_version=minimum_version
        )
        assert stub_generator.stub_code_is_current(
            output_path,
            stub_generator.generate_public_node_types_stub_code(
                python_root, minimum_maya_version=minimum_version
            ),
        )


def test_stub_code_is_current_ignores_formatting_only(tmp_path):
    from bd_util._dev.maya.node.operator.node import (
        generate_existing_node_stub as stub_generator,
    )

    output_path = tmp_path / "example.pyi"
    output_path.write_text(
        "from example import (\n" "    Example,\n" ")\n",
        encoding="utf-8",
    )

    assert stub_generator.stub_code_is_current(
        output_path,
        "from example import Example\n",
    )
    assert not stub_generator.stub_code_is_current(
        output_path,
        "from example import Other\n",
    )
