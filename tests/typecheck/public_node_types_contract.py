from typing import assert_type

import bd_util as bdu
from bd_util.maya.node.operator.attr.define.std.at.scalar.numeric.bool import (
    BoolPlugOperator,
)
from bd_util.maya.node.operator.attr.define.std.at.scalar.numeric.range.double import (
    DoublePlugOperator,
)
from bd_util.maya.node.operator.attr.define.std.at.scalar.numeric.range.float import (
    FloatPlugOperator,
)
from bd_util.maya.node.operator.attr.define.std.at.scalar.unit.range.double_linear import (
    DoubleLinearPlugOperator,
)
from bd_util.maya.node.operator.attr.define.std.at.scalar.unit.range.double_angle import (
    DoubleAnglePlugOperator,
)
from bd_util.maya.node.operator.attr.define.std.dt.matrix import (
    DataMatrixPlugOperator,
)
from bd_util.maya.node.operator.attr.define.node_attr.bd_controller_shape import (
    ShapeBaseSpace1stAxisPlusScalePlugOperator,
    ShapeBaseSpace1stAxisMinusScalePlugOperator,
    ShapeBaseSpace2ndAxisPlusScalePlugOperator,
    ShapeBaseSpace2ndAxisMinusScalePlugOperator,
    ShapeBaseSpace3rdAxisPlusScalePlugOperator,
    ShapeBaseSpace3rdAxisMinusScalePlugOperator,
    ShapeAxisRotatePlugOperator,
    ShapeAxisScalePlugOperator,
    ShapeAxisTranslatePlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_controller_shape import (
    BoundsModeEnumPlugOperator,
    Shape1stAxisEnumPlugOperator,
    Shape2ndAxisEnumPlugOperator,
    ShapeEnumPlugOperator,
    ShapeFinTypeEnumPlugOperator,
    ShapePartShapeEnumPlugOperator,
    ShapePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_cube import (
    Shape1stAxisEnumPlugOperator as CubeShape1stAxisEnumPlugOperator,
    Shape2ndAxisEnumPlugOperator as CubeShape2ndAxisEnumPlugOperator,
    ShapeFinTypeEnumPlugOperator as CubeShapeFinTypeEnumPlugOperator,
    ShapePartShapeEnumPlugOperator as CubeShapePartShapeEnumPlugOperator,
    ShapePartTypeEnumPlugOperator as CubeShapePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_deformable_cube import (
    ShapeFinTypeEnumPlugOperator as DeformableCubeShapeFinTypeEnumPlugOperator,
    ShapePartShapeEnumPlugOperator as DeformableCubeShapePartShapeEnumPlugOperator,
    ShapePartTypeEnumPlugOperator as DeformableCubeShapePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_simple_cube import (
    Shape1stAxisEnumPlugOperator as SimpleCubeShape1stAxisEnumPlugOperator,
    Shape2ndAxisEnumPlugOperator as SimpleCubeShape2ndAxisEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_deformable_simple_cube import (
    Shape1stAxisEnumPlugOperator as SimpleDeformableCubeShape1stAxisEnumPlugOperator,
    Shape2ndAxisEnumPlugOperator as SimpleDeformableCubeShape2ndAxisEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.transform.joint import Joint


def custom_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = bd_nodes.create.with_transform.bdCtrlShpL_Cube()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpLCube)
    shape = bd_nodes.create.bdCtrlShpL_Cube(parent=transform)
    assert_type(shape, bdu.node_types.BdCtrlShpLCube)
    assert_type(shape.shapeTransparency, FloatPlugOperator)
    assert_type(shape.stp, FloatPlugOperator)
    assert_type(shape.shapeDrawOnTop, BoolPlugOperator)
    assert_type(shape.sdot, BoolPlugOperator)
    assert_type(shape.shapeDrawLineWidth, FloatPlugOperator)
    assert_type(shape.sdlw, FloatPlugOperator)
    assert_type(shape.shapeAxisSwap, BoolPlugOperator)
    assert_type(shape.sasw, BoolPlugOperator)
    assert_type(shape.shapeWide, BoolPlugOperator)
    assert_type(shape.swd, BoolPlugOperator)
    assert_type(shape.shapeWideWidth, DoubleLinearPlugOperator)
    assert_type(shape.sww, DoubleLinearPlugOperator)
    assert_type(shape.shapePart, BoolPlugOperator)
    assert_type(shape.spt, BoolPlugOperator)
    assert_type(shape.spsh, CubeShapePartShapeEnumPlugOperator)
    assert_type(shape.sptp, CubeShapePartTypeEnumPlugOperator)
    assert_type(shape.spo, DoubleLinearPlugOperator)
    assert_type(shape.sps, DoublePlugOperator)
    assert_type(shape.sppss, DoublePlugOperator)
    assert_type(shape.sposs, DoublePlugOperator)
    assert_type(shape.spls, DoublePlugOperator)
    assert_type(shape.spws, DoublePlugOperator)
    assert_type(shape.sphs, DoublePlugOperator)
    shape.spsh.set(shape.shapePartShape.ARROW2D)
    shape.sptp.set(shape.shapePartType.ATENDS)
    assert_type(paired_shape.visibility, BoolPlugOperator)
    assert_type(paired_shape.overrideEnabled, BoolPlugOperator)
    assert_type(shape.shape1stAxis, CubeShape1stAxisEnumPlugOperator)
    assert_type(shape.s1a, CubeShape1stAxisEnumPlugOperator)
    assert_type(shape.shape2ndAxis, CubeShape2ndAxisEnumPlugOperator)
    assert_type(shape.s2a, CubeShape2ndAxisEnumPlugOperator)
    shape.shape1stAxis.set(shape.s1a.PLUS_X)
    shape.shape2ndAxis.set(shape.s2a.PLUS_Y)
    assert_type(shape.shapeBaseSpace1stAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp1p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp1m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp2p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp2m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp3p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp3m, DoubleLinearPlugOperator)
    assert_type(shape.shapeGuideLine, BoolPlugOperator)
    assert_type(shape.sgl, BoolPlugOperator)
    assert_type(shape.shapeGuideLine.get(), bool)
    shape.sgl.set(True)
    assert_type(shape.shapeOffsetLine, BoolPlugOperator)
    assert_type(shape.sol, BoolPlugOperator)
    shape.sol.set(True)
    assert_type(shape.shapeFin, BoolPlugOperator)
    assert_type(shape.sfn, BoolPlugOperator)
    assert_type(shape.shapeFinType, CubeShapeFinTypeEnumPlugOperator)
    assert_type(shape.sfnt, CubeShapeFinTypeEnumPlugOperator)
    assert_type(shape.shapeFinHeight, DoubleLinearPlugOperator)
    assert_type(shape.sfnh, DoubleLinearPlugOperator)
    assert_type(shape.shapeFinWidthScale, DoublePlugOperator)
    assert_type(shape.sfnws, DoublePlugOperator)
    assert_type(shape.shapeFin.get(), bool)
    assert_type(shape.shapeFinHeight.get(), float)
    assert_type(shape.shapeFinWidthScale.get(), float)
    shape.sfn.set(True)
    shape.sfnt.set(CubeShapeFinTypeEnumPlugOperator.TAPERED)
    shape.sfnh.set(0.75)
    shape.sfnws.set(-1.5)
    assert_type(shape.shapeBaseSpace1stAxisPlusScale.get(), bdu.Double2)
    assert_type(
        shape.shapeBaseSpace1stAxisPlusScale.shapeBaseSpace1stAxisPlusScale2ndAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp1ps2, DoublePlugOperator)
    assert_type(shape.shapeRootSize, DoublePlugOperator)
    assert_type(shape.shapeTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.shapeRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.shapeScale.get(), bdu.Double3)
    assert_type(shape.shapeAxisTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.shapeAxisRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.shapeAxisScale.get(), bdu.Double3)
    assert_type(
        shape.shapeAxisTranslate.shapeAxisTranslateX, DoubleLinearPlugOperator
    )
    assert_type(shape.shapeRotateZ, DoubleAnglePlugOperator)
    shape.shapeSize.set(0.8)
    assert_type(shape.shapeBaseSpace1stAxisPlus.get(), float)
    shape.shapeBaseSpace1stAxisPlus.set(1.0)
    shape.sbsp1m.set(0.25)
    assert_type(
        bd_nodes.existing.bdCtrlShpL_Cube("cubeShape"),
        bdu.node_types.BdCtrlShpLCube,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpLCube)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpLCube)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpLCube)
    assert_type(shape, bdu.node_types.maya2025_plus.BdCtrlShpLCube)
    assert_type(shape, bdu.node_types.maya2026_plus.BdCtrlShpLCube)
    assert_type(shape, bdu.node_types.maya2027_plus.BdCtrlShpLCube)


def deformable_custom_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = (
        bd_nodes.create.with_transform.bdCtrlShpL_DeformableCube()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpLDeformableCube)
    shape = bd_nodes.create.bdCtrlShpL_DeformableCube(parent=transform)
    assert_type(shape, bdu.node_types.BdCtrlShpLDeformableCube)
    assert_type(shape.shapeTransparency, FloatPlugOperator)
    assert_type(shape.stp, FloatPlugOperator)
    assert_type(shape.shapeDrawOnTop, BoolPlugOperator)
    assert_type(shape.sdot, BoolPlugOperator)
    assert_type(shape.shapeDrawLineWidth, FloatPlugOperator)
    assert_type(shape.sdlw, FloatPlugOperator)
    assert_type(shape.shapeAxisSwap, BoolPlugOperator)
    assert_type(shape.sasw, BoolPlugOperator)
    assert_type(shape.shapeWide, BoolPlugOperator)
    assert_type(shape.swd, BoolPlugOperator)
    assert_type(shape.shapeWideWidth, DoubleLinearPlugOperator)
    assert_type(shape.sww, DoubleLinearPlugOperator)
    assert_type(shape.shapePart, BoolPlugOperator)
    assert_type(shape.spt, BoolPlugOperator)
    assert_type(shape.spsh, DeformableCubeShapePartShapeEnumPlugOperator)
    assert_type(shape.sptp, DeformableCubeShapePartTypeEnumPlugOperator)
    assert_type(shape.spo, DoubleLinearPlugOperator)
    shape.spsh.set(shape.shapePartShape.CUBE)
    shape.sptp.set(shape.shapePartType.ATAPEX)
    assert_type(shape.shapeDeformMatrix, DataMatrixPlugOperator)
    assert_type(shape.sdm, DataMatrixPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.shapeGuideLine, BoolPlugOperator)
    assert_type(shape.sgl, BoolPlugOperator)
    assert_type(shape.shapeGuideLine.get(), bool)
    shape.sgl.set(True)
    assert_type(shape.shapeOffsetLine, BoolPlugOperator)
    assert_type(shape.sol, BoolPlugOperator)
    shape.sol.set(True)
    assert_type(shape.shapeFin, BoolPlugOperator)
    assert_type(shape.sfn, BoolPlugOperator)
    assert_type(shape.shapeFinType, DeformableCubeShapeFinTypeEnumPlugOperator)
    assert_type(shape.sfnt, DeformableCubeShapeFinTypeEnumPlugOperator)
    assert_type(shape.shapeFinHeight, DoubleLinearPlugOperator)
    assert_type(shape.sfnh, DoubleLinearPlugOperator)
    assert_type(shape.shapeFinWidthScale, DoublePlugOperator)
    assert_type(shape.sfnws, DoublePlugOperator)
    assert_type(shape.shapeFin.get(), bool)
    assert_type(shape.shapeFinHeight.get(), float)
    assert_type(shape.shapeFinWidthScale.get(), float)
    shape.sfn.set(True)
    shape.sfnt.set(DeformableCubeShapeFinTypeEnumPlugOperator.TAPERED)
    shape.sfnh.set(0.75)
    shape.sfnws.set(-1.5)
    assert_type(shape.shapeBaseSpace3rdAxisMinusScale.get(), bdu.Double2)
    assert_type(shape.sbsp3ms.sbsp3ms2, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace3rdAxisMinusScale2ndAxis, DoublePlugOperator
    )
    assert_type(shape.shapeRootSize, DoublePlugOperator)
    assert_type(shape.shapeTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.shapeRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.shapeScale.get(), bdu.Double3)
    assert_type(shape.shapeAxisTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.shapeAxisRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.shapeAxisScale.get(), bdu.Double3)
    assert_type(shape.shapeScale.shapeScaleX, DoublePlugOperator)
    assert_type(shape.shapeAxisRotateY, DoubleAnglePlugOperator)
    shape.shapeSize.set(0.8)
    shape.shape1stAxis.set(shape.s1a.PLUS_X)
    shape.shape2ndAxis.set(shape.s2a.PLUS_Y)
    assert_type(
        bd_nodes.existing.bdCtrlShpL_DeformableCube("deformableCubeShape"),
        bdu.node_types.BdCtrlShpLDeformableCube,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpLDeformableCube)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpLDeformableCube)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpLDeformableCube)
    assert_type(shape, bdu.node_types.maya2025_plus.BdCtrlShpLDeformableCube)


def simple_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = (
        bd_nodes.create.with_transform.bdCtrlShpL_SimpleCube()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpLSimpleCube)
    shape = bd_nodes.create.bdCtrlShpL_SimpleCube(parent=transform)
    assert_type(shape, bdu.node_types.BdCtrlShpLSimpleCube)
    assert_type(shape.shape1stAxis, SimpleCubeShape1stAxisEnumPlugOperator)
    assert_type(shape.s1a, SimpleCubeShape1stAxisEnumPlugOperator)
    assert_type(shape.shape2ndAxis, SimpleCubeShape2ndAxisEnumPlugOperator)
    assert_type(shape.s2a, SimpleCubeShape2ndAxisEnumPlugOperator)
    shape.shape1stAxis.set(shape.s1a.MINUS_Z)
    shape.shape2ndAxis.set(shape.s2a.PLUS_Y)
    assert_type(shape.shapeBaseSpace1stAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp1p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp1m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp2p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp2m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp3p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp3m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisPlus.get(), float)
    shape.shapeBaseSpace1stAxisPlus.set(2.0)
    shape.sbsp1m.set(-1.0)
    assert_type(
        bd_nodes.existing.bdCtrlShpL_SimpleCube("cubeShape"),
        bdu.node_types.BdCtrlShpLSimpleCube,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpLSimpleCube)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpLSimpleCube)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpLSimpleCube)
    assert_type(shape, bdu.node_types.maya2025_plus.BdCtrlShpLSimpleCube)
    assert_type(shape, bdu.node_types.maya2026_plus.BdCtrlShpLSimpleCube)
    assert_type(shape, bdu.node_types.maya2027_plus.BdCtrlShpLSimpleCube)


def simple_deformable_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = (
        bd_nodes.create.with_transform.bdCtrlShpL_DeformableSimpleCube()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpLDeformableSimpleCube)
    shape = bd_nodes.create.bdCtrlShpL_DeformableSimpleCube(parent=transform)
    assert_type(shape, bdu.node_types.BdCtrlShpLDeformableSimpleCube)
    assert_type(
        shape.shape1stAxis, SimpleDeformableCubeShape1stAxisEnumPlugOperator
    )
    assert_type(shape.s1a, SimpleDeformableCubeShape1stAxisEnumPlugOperator)
    assert_type(
        shape.shape2ndAxis, SimpleDeformableCubeShape2ndAxisEnumPlugOperator
    )
    assert_type(shape.s2a, SimpleDeformableCubeShape2ndAxisEnumPlugOperator)
    shape.shape1stAxis.set(shape.s1a.MINUS_Z)
    shape.shape2ndAxis.set(shape.s2a.PLUS_Y)
    assert_type(shape.shapeDeformMatrix, DataMatrixPlugOperator)
    assert_type(shape.sdm, DataMatrixPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp1p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp1m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp2p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp2m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp3p, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsp3m, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisPlus.get(), float)
    shape.shapeBaseSpace1stAxisPlus.set(2.0)
    shape.sbsp1m.set(-1.0)
    assert_type(
        bd_nodes.existing.bdCtrlShpL_DeformableSimpleCube(
            "deformableCubeShape"
        ),
        bdu.node_types.BdCtrlShpLDeformableSimpleCube,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpLDeformableSimpleCube)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpLDeformableSimpleCube)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpLDeformableSimpleCube)
    assert_type(
        shape, bdu.node_types.maya2025_plus.BdCtrlShpLDeformableSimpleCube
    )
    assert_type(
        shape, bdu.node_types.maya2026_plus.BdCtrlShpLDeformableSimpleCube
    )
    assert_type(
        shape, bdu.node_types.maya2027_plus.BdCtrlShpLDeformableSimpleCube
    )


def focus_bounding_box_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = (
        bd_nodes.create.with_transform.bdShpL_FocusBoundingBox()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdShpLFocusBoundingBox)
    shape = bd_nodes.create.bdShpL_FocusBoundingBox(parent=transform)
    assert_type(shape.showShape, BoolPlugOperator)
    assert_type(shape.ss, BoolPlugOperator)
    assert_type(shape.shapeBaseSpaceXPlus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpaceXMinus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpaceYPlus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpaceYMinus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpaceZPlus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpaceZMinus, DoubleLinearPlugOperator)
    assert_type(shape.sbsxp, DoubleLinearPlugOperator)
    assert_type(
        bd_nodes.existing.bdShpL_FocusBoundingBox("focusShape"),
        bdu.node_types.BdShpLFocusBoundingBox,
    )
    assert_type(shape, bdu.node_types.maya2025.BdShpLFocusBoundingBox)
    assert_type(shape, bdu.node_types.maya2026.BdShpLFocusBoundingBox)
    assert_type(shape, bdu.node_types.maya2027.BdShpLFocusBoundingBox)


def controller_shape_face_scale_compound_contract() -> None:
    _, shape = bdu.Nodes().create.controllerShape()
    assert_type(
        shape.shapeBaseSpace1stAxisPlusScale,
        ShapeBaseSpace1stAxisPlusScalePlugOperator,
    )
    assert_type(shape.sbsp1ps, ShapeBaseSpace1stAxisPlusScalePlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisPlusScale.get(), bdu.Double2)
    shape.shapeBaseSpace1stAxisPlusScale.set(0.5, 1.5)
    shape.sbsp1ps.set((1.0, 1.0))
    assert_type(
        shape.shapeBaseSpace1stAxisPlusScale.shapeBaseSpace1stAxisPlusScale2ndAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp1ps.sbsp1ps2, DoublePlugOperator)
    shape.shapeBaseSpace1stAxisPlusScale.shapeBaseSpace1stAxisPlusScale2ndAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace1stAxisPlusScale.shapeBaseSpace1stAxisPlusScale3rdAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp1ps.sbsp1ps3, DoublePlugOperator)
    shape.shapeBaseSpace1stAxisPlusScale.shapeBaseSpace1stAxisPlusScale3rdAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace1stAxisMinusScale,
        ShapeBaseSpace1stAxisMinusScalePlugOperator,
    )
    assert_type(shape.sbsp1ms, ShapeBaseSpace1stAxisMinusScalePlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisMinusScale.get(), bdu.Double2)
    shape.shapeBaseSpace1stAxisMinusScale.set(0.5, 1.5)
    shape.sbsp1ms.set((1.0, 1.0))
    assert_type(
        shape.shapeBaseSpace1stAxisMinusScale.shapeBaseSpace1stAxisMinusScale2ndAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp1ms.sbsp1ms2, DoublePlugOperator)
    shape.shapeBaseSpace1stAxisMinusScale.shapeBaseSpace1stAxisMinusScale2ndAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace1stAxisMinusScale.shapeBaseSpace1stAxisMinusScale3rdAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp1ms.sbsp1ms3, DoublePlugOperator)
    shape.shapeBaseSpace1stAxisMinusScale.shapeBaseSpace1stAxisMinusScale3rdAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace2ndAxisPlusScale,
        ShapeBaseSpace2ndAxisPlusScalePlugOperator,
    )
    assert_type(shape.sbsp2ps, ShapeBaseSpace2ndAxisPlusScalePlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisPlusScale.get(), bdu.Double2)
    shape.shapeBaseSpace2ndAxisPlusScale.set(0.5, 1.5)
    shape.sbsp2ps.set((1.0, 1.0))
    assert_type(
        shape.shapeBaseSpace2ndAxisPlusScale.shapeBaseSpace2ndAxisPlusScale1stAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp2ps.sbsp2ps1, DoublePlugOperator)
    shape.shapeBaseSpace2ndAxisPlusScale.shapeBaseSpace2ndAxisPlusScale1stAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace2ndAxisPlusScale.shapeBaseSpace2ndAxisPlusScale3rdAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp2ps.sbsp2ps3, DoublePlugOperator)
    shape.shapeBaseSpace2ndAxisPlusScale.shapeBaseSpace2ndAxisPlusScale3rdAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace2ndAxisMinusScale,
        ShapeBaseSpace2ndAxisMinusScalePlugOperator,
    )
    assert_type(shape.sbsp2ms, ShapeBaseSpace2ndAxisMinusScalePlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisMinusScale.get(), bdu.Double2)
    shape.shapeBaseSpace2ndAxisMinusScale.set(0.5, 1.5)
    shape.sbsp2ms.set((1.0, 1.0))
    assert_type(
        shape.shapeBaseSpace2ndAxisMinusScale.shapeBaseSpace2ndAxisMinusScale1stAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp2ms.sbsp2ms1, DoublePlugOperator)
    shape.shapeBaseSpace2ndAxisMinusScale.shapeBaseSpace2ndAxisMinusScale1stAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace2ndAxisMinusScale.shapeBaseSpace2ndAxisMinusScale3rdAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp2ms.sbsp2ms3, DoublePlugOperator)
    shape.shapeBaseSpace2ndAxisMinusScale.shapeBaseSpace2ndAxisMinusScale3rdAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace3rdAxisPlusScale,
        ShapeBaseSpace3rdAxisPlusScalePlugOperator,
    )
    assert_type(shape.sbsp3ps, ShapeBaseSpace3rdAxisPlusScalePlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisPlusScale.get(), bdu.Double2)
    shape.shapeBaseSpace3rdAxisPlusScale.set(0.5, 1.5)
    shape.sbsp3ps.set((1.0, 1.0))
    assert_type(
        shape.shapeBaseSpace3rdAxisPlusScale.shapeBaseSpace3rdAxisPlusScale1stAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp3ps.sbsp3ps1, DoublePlugOperator)
    shape.shapeBaseSpace3rdAxisPlusScale.shapeBaseSpace3rdAxisPlusScale1stAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace3rdAxisPlusScale.shapeBaseSpace3rdAxisPlusScale2ndAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp3ps.sbsp3ps2, DoublePlugOperator)
    shape.shapeBaseSpace3rdAxisPlusScale.shapeBaseSpace3rdAxisPlusScale2ndAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace3rdAxisMinusScale,
        ShapeBaseSpace3rdAxisMinusScalePlugOperator,
    )
    assert_type(shape.sbsp3ms, ShapeBaseSpace3rdAxisMinusScalePlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisMinusScale.get(), bdu.Double2)
    shape.shapeBaseSpace3rdAxisMinusScale.set(0.5, 1.5)
    shape.sbsp3ms.set((1.0, 1.0))
    assert_type(
        shape.shapeBaseSpace3rdAxisMinusScale.shapeBaseSpace3rdAxisMinusScale1stAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp3ms.sbsp3ms1, DoublePlugOperator)
    shape.shapeBaseSpace3rdAxisMinusScale.shapeBaseSpace3rdAxisMinusScale1stAxis.set(
        1.25
    )
    assert_type(
        shape.shapeBaseSpace3rdAxisMinusScale.shapeBaseSpace3rdAxisMinusScale2ndAxis,
        DoublePlugOperator,
    )
    assert_type(shape.sbsp3ms.sbsp3ms2, DoublePlugOperator)
    shape.shapeBaseSpace3rdAxisMinusScale.shapeBaseSpace3rdAxisMinusScale2ndAxis.set(
        1.25
    )


def joint_list_contract() -> None:
    bd_nodes = bdu.Nodes()
    joints: list[bdu.node_types.Joint] = []
    for i in range(10):
        joints.append(bd_nodes.create.joint(name=f"j_{i}"))

    assert_type(joints, list[Joint])
    for joint in joints:
        joint.t.set(1, 2, 3)
        joint.r.set(3, 4, 5)
        joint.s.set(6, 7, 8)
        joint.v.set(False)
        assert_type(joint, Joint)

    other = bd_nodes.create.plusMinusAverage()
    joints.append(other)  # pyright: ignore[reportArgumentType]


def versioned_node_type_list_contract() -> None:
    bd_nodes_common = bdu.Nodes()
    bd_nodes_2025 = bdu.Nodes(typing_maya_version="2025")
    bd_nodes_2026 = bdu.Nodes(typing_maya_version="2026")
    bd_nodes_2027 = bdu.Nodes(typing_maya_version="2027")
    bd_nodes_2025_plus = bdu.Nodes(typing_maya_version="2025+")
    bd_nodes_2026_plus = bdu.Nodes(typing_maya_version="2026+")
    bd_nodes_2027_plus = bdu.Nodes(typing_maya_version="2027+")

    common: list[bdu.node_types.Absolute] = [bd_nodes_common.create.absolute()]
    absolute_2025: list[bdu.node_types.maya2025.Absolute] = [
        bd_nodes_2025.create.absolute()
    ]
    absolute_2026: list[bdu.node_types.maya2026.Absolute] = [
        bd_nodes_2026.create.absolute()
    ]
    absolute_2027: list[bdu.node_types.maya2027.Absolute] = [
        bd_nodes_2027.create.absolute()
    ]
    absolute_2025_plus: list[bdu.node_types.maya2025_plus.Absolute] = [
        bd_nodes_2025_plus.create.absolute()
    ]
    absolute_2026_plus: list[bdu.node_types.maya2026_plus.Absolute] = [
        bd_nodes_2026_plus.create.absolute()
    ]
    absolute_2027_plus: list[bdu.node_types.maya2027_plus.Absolute] = [
        bd_nodes_2027_plus.create.absolute()
    ]

    assert_type(
        common[0].input,
        DoubleLinearPlugOperator | DoublePlugOperator,
    )
    assert_type(absolute_2025[0].input, DoubleLinearPlugOperator)
    assert_type(absolute_2026[0].input, DoublePlugOperator)
    assert_type(absolute_2027[0].input, DoublePlugOperator)
    assert_type(
        absolute_2025_plus[0].input,
        DoubleLinearPlugOperator | DoublePlugOperator,
    )
    assert_type(absolute_2026_plus[0].input, DoublePlugOperator)
    assert_type(absolute_2027_plus[0].input, DoublePlugOperator)

    bevels: list[bdu.node_types.maya2026_plus.PolySmartBevel] = [
        bd_nodes_2026_plus.create.polySmartBevel()
    ]
    bevels.append(bd_nodes_2027.create.polySmartBevel())
    bevel = bevels[0]
    bevel.cutbackRelaxation  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType]

    _, area_light = bd_nodes_2026_plus.create.with_transform.aiAreaLight()
    assert_type(area_light, bdu.node_types.maya2026_plus.AiAreaLight)

    bdu.node_types.AbsoluteDL  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType]
    bdu.node_types.maya2025.AbsoluteDL  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType]
    bdu.node_types.maya2025_plus.AbsoluteDL  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType]
    bdu.node_types.maya2026_plus.ShotLabel  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType]
    assert_type(
        bd_nodes_2026.create.absoluteDL(),
        bdu.node_types.maya2026.AbsoluteDL,
    )
    assert_type(
        bd_nodes_2026_plus.create.absoluteDL(),
        bdu.node_types.maya2026_plus.AbsoluteDL,
    )


def controller_shape_offset_line_contract() -> None:
    _, shape = bdu.Nodes().create.controllerShape()
    assert_type(shape, bdu.node_types.BdControllerShape)
    assert_type(shape.shape, ShapeEnumPlugOperator)
    for preset in (
        ShapeEnumPlugOperator.GEAR,
        ShapeEnumPlugOperator.COLORCROSSLINE3AXIS,
        ShapeEnumPlugOperator.COLORCUBE,
        ShapeEnumPlugOperator.COLORCORNERCUBE,
        ShapeEnumPlugOperator.COLORSPHERE,
        ShapeEnumPlugOperator.LINE,
        ShapeEnumPlugOperator.CROSSLINE,
        ShapeEnumPlugOperator.TRIANGLE,
        ShapeEnumPlugOperator.SQUARE,
        ShapeEnumPlugOperator.DIAMOND,
        ShapeEnumPlugOperator.CIRCLE,
        ShapeEnumPlugOperator.ARCRADIAL,
        ShapeEnumPlugOperator.ARCAXIAL,
        ShapeEnumPlugOperator.CROSSARCRADIAL,
        ShapeEnumPlugOperator.CROSSARCAXIAL,
        ShapeEnumPlugOperator.CROSSLINE3AXIS,
        ShapeEnumPlugOperator.CUBE,
        ShapeEnumPlugOperator.OCTAHEDRON,
        ShapeEnumPlugOperator.SPHERE,
        ShapeEnumPlugOperator.CYLINDER,
        ShapeEnumPlugOperator.CAPSULE,
        ShapeEnumPlugOperator.ARROWPLANAR,
        ShapeEnumPlugOperator.SQUAREARROWPLANAR,
        ShapeEnumPlugOperator.DIAMONDARROWPLANAR,
        ShapeEnumPlugOperator.CIRCLEARROWPLANAR,
        ShapeEnumPlugOperator.SQUAREARROWAXIAL,
        ShapeEnumPlugOperator.DIAMONDARROWAXIAL,
        ShapeEnumPlugOperator.CIRCLEARROWAXIAL,
        ShapeEnumPlugOperator.ARROWSPATIAL,
        ShapeEnumPlugOperator.SQUAREARROWSPATIAL,
        ShapeEnumPlugOperator.DIAMONDARROWSPATIAL,
        ShapeEnumPlugOperator.CIRCLEARROWSPATIAL,
    ):
        shape.shape.set(preset)
    assert_type(shape.shapeFin, BoolPlugOperator)
    assert_type(shape.shapeAxisSwap, BoolPlugOperator)
    assert_type(shape.sasw, BoolPlugOperator)
    assert_type(shape.shapeWide, BoolPlugOperator)
    assert_type(shape.swd, BoolPlugOperator)
    assert_type(shape.shapeTemplateLine, BoolPlugOperator)
    assert_type(shape.stl, BoolPlugOperator)
    assert_type(shape.shapeTemplateLineRate, DoublePlugOperator)
    assert_type(shape.stlr, DoublePlugOperator)
    assert_type(shape.shapeTemplateFill, BoolPlugOperator)
    assert_type(shape.stf, BoolPlugOperator)
    assert_type(shape.shapeTemplateLineInvert, BoolPlugOperator)
    assert_type(shape.stli, BoolPlugOperator)
    assert_type(shape.shapePartTemplate, BoolPlugOperator)
    assert_type(shape.spte, BoolPlugOperator)
    assert_type(shape.shapeFinTemplate, BoolPlugOperator)
    assert_type(shape.sft, BoolPlugOperator)
    shape.shapeTemplateLineInvert.set(True)
    shape.stli.set(False)
    shape.shapePartTemplate.set(True)
    shape.spte.set(False)
    shape.shapeFinTemplate.set(True)
    shape.sft.set(False)
    shape.shapeAxisSwap.set(True)
    shape.sasw.set(False)
    shape.shapeWide.set(True)
    shape.swd.set(False)
    shape.shapeTemplateLine.set(True)
    shape.stl.set(False)
    shape.shapeTemplateLineRate.set(0.35)
    shape.stlr.set(0.7)
    shape.shapeTemplateFill.set(True)
    shape.stf.set(False)
    assert_type(shape.shapeGuideLine, BoolPlugOperator)
    assert_type(shape.sgl, BoolPlugOperator)
    assert_type(shape.shapeGuideLineTemplate, BoolPlugOperator)
    assert_type(shape.sglt, BoolPlugOperator)
    shape.shapeGuideLine.set(True)
    shape.sgl.set(False)
    shape.shapeGuideLineTemplate.set(True)
    shape.sglt.set(False)
    assert_type(shape.sfn, BoolPlugOperator)
    assert_type(shape.shapeFinType, ShapeFinTypeEnumPlugOperator)
    assert_type(shape.sfnt, ShapeFinTypeEnumPlugOperator)
    shape.shapeFin.set(True)
    shape.shapeFinType.set(ShapeFinTypeEnumPlugOperator.TAPERED)
    shape.sfnt.set(ShapeFinTypeEnumPlugOperator.STANDARD)
    assert_type(shape.shape1stAxis, Shape1stAxisEnumPlugOperator)
    assert_type(shape.shape2ndAxis, Shape2ndAxisEnumPlugOperator)
    assert_type(shape.shapeTransformMatrix, DataMatrixPlugOperator)
    assert_type(shape.stm, DataMatrixPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace1stAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace2ndAxisPlus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisMinus, DoubleLinearPlugOperator)
    assert_type(shape.shapeBaseSpace3rdAxisPlus, DoubleLinearPlugOperator)
    assert_type(
        shape.shapeBaseSpace1stAxisPlusScale2ndAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp1ps2, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace1stAxisPlusScale3rdAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp1ps3, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace1stAxisMinusScale2ndAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp1ms2, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace1stAxisMinusScale3rdAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp1ms3, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace2ndAxisPlusScale1stAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp2ps1, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace2ndAxisPlusScale3rdAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp2ps3, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace2ndAxisMinusScale1stAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp2ms1, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace2ndAxisMinusScale3rdAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp2ms3, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace3rdAxisPlusScale1stAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp3ps1, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace3rdAxisPlusScale2ndAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp3ps2, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace3rdAxisMinusScale1stAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp3ms1, DoublePlugOperator)
    assert_type(
        shape.shapeBaseSpace3rdAxisMinusScale2ndAxis, DoublePlugOperator
    )
    assert_type(shape.sbsp3ms2, DoublePlugOperator)
    shape.shapeBaseSpace1stAxisMinus.set(-1.0)
    shape.shapeBaseSpace1stAxisPlus.set(2.0)
    shape.shapeBaseSpace2ndAxisMinus.set(0.75)
    shape.shapeBaseSpace2ndAxisPlus.set(0.75)
    shape.shapeBaseSpace3rdAxisMinus.set(1.0)
    shape.shapeBaseSpace3rdAxisPlus.set(1.0)
    shape.shapeBaseSpace1stAxisPlusScale2ndAxis.set(0.75)
    shape.sbsp1ps2.set(1.0)
    shape.shapeBaseSpace1stAxisPlusScale3rdAxis.set(0.75)
    shape.sbsp1ps3.set(1.0)
    shape.shapeBaseSpace1stAxisMinusScale2ndAxis.set(0.75)
    shape.sbsp1ms2.set(1.0)
    shape.shapeBaseSpace1stAxisMinusScale3rdAxis.set(0.75)
    shape.sbsp1ms3.set(1.0)
    shape.shapeBaseSpace2ndAxisPlusScale1stAxis.set(0.75)
    shape.sbsp2ps1.set(1.0)
    shape.shapeBaseSpace2ndAxisPlusScale3rdAxis.set(0.75)
    shape.sbsp2ps3.set(1.0)
    shape.shapeBaseSpace2ndAxisMinusScale1stAxis.set(0.75)
    shape.sbsp2ms1.set(1.0)
    shape.shapeBaseSpace2ndAxisMinusScale3rdAxis.set(0.75)
    shape.sbsp2ms3.set(1.0)
    shape.shapeBaseSpace3rdAxisPlusScale1stAxis.set(0.75)
    shape.sbsp3ps1.set(1.0)
    shape.shapeBaseSpace3rdAxisPlusScale2ndAxis.set(0.75)
    shape.sbsp3ps2.set(1.0)
    shape.shapeBaseSpace3rdAxisMinusScale1stAxis.set(0.75)
    shape.sbsp3ms1.set(1.0)
    shape.shapeBaseSpace3rdAxisMinusScale2ndAxis.set(0.75)
    shape.sbsp3ms2.set(1.0)
    assert_type(shape.shapeWideWidth, DoubleLinearPlugOperator)
    assert_type(shape.sww, DoubleLinearPlugOperator)
    assert_type(shape.shapePart, BoolPlugOperator)
    assert_type(shape.spt, BoolPlugOperator)
    assert_type(shape.shapePartShape, ShapePartShapeEnumPlugOperator)
    assert_type(shape.spsh, ShapePartShapeEnumPlugOperator)
    assert_type(shape.shapePartType, ShapePartTypeEnumPlugOperator)
    assert_type(shape.sptp, ShapePartTypeEnumPlugOperator)
    shape.shapePart.set(True)
    shape.spt.set(False)
    for part_shape in (
        ShapePartShapeEnumPlugOperator.ARROW2D,
        ShapePartShapeEnumPlugOperator.ARROW3D,
        ShapePartShapeEnumPlugOperator.TRIANGLE,
        ShapePartShapeEnumPlugOperator.SQUARE,
        ShapePartShapeEnumPlugOperator.DIAMOND,
        ShapePartShapeEnumPlugOperator.CIRCLE,
        ShapePartShapeEnumPlugOperator.CUBE,
        ShapePartShapeEnumPlugOperator.OCTAHEDRON,
        ShapePartShapeEnumPlugOperator.SPHERE,
        ShapePartShapeEnumPlugOperator.PYRAMID,
        ShapePartShapeEnumPlugOperator.CONE,
    ):
        shape.shapePartShape.set(part_shape)
    shape.spsh.set(shape.spsh.CUBE)
    for part_type in (
        ShapePartTypeEnumPlugOperator.ATEND,
        ShapePartTypeEnumPlugOperator.ATENDS,
        ShapePartTypeEnumPlugOperator.ATAPEX,
    ):
        shape.shapePartType.set(part_type)
    shape.sptp.set(shape.sptp.ATENDS)
    shape.shapeWideWidth.set(0.075)
    assert_type(shape.shapePartOffset, DoubleLinearPlugOperator)
    assert_type(shape.shapeArcAngle, DoubleAnglePlugOperator)
    assert_type(shape.saa, DoubleAnglePlugOperator)
    assert_type(shape.shapeFinHeight, DoubleLinearPlugOperator)
    assert_type(shape.sfnh, DoubleLinearPlugOperator)
    assert_type(shape.shapeFinWidthScale, DoublePlugOperator)
    assert_type(shape.sfnws, DoublePlugOperator)
    shape.sfnh.set(1.25)
    shape.sfnws.set(0.75)
    shape.shapeFinWidthScale.set(0.75)
    assert_type(shape.shapePartSize, DoublePlugOperator)
    assert_type(shape.shapePartPrimarySizeScale, DoublePlugOperator)
    assert_type(shape.shapePartOtherSizeScale, DoublePlugOperator)
    assert_type(shape.shapePartLengthScale, DoublePlugOperator)
    assert_type(shape.shapePartWidthScale, DoublePlugOperator)
    assert_type(shape.shapePartHeightScale, DoublePlugOperator)
    assert_type(shape.sphs, DoublePlugOperator)
    assert_type(shape.sps, DoublePlugOperator)
    assert_type(shape.sppss, DoublePlugOperator)
    assert_type(shape.sposs, DoublePlugOperator)
    shape.shapePartOffset.set(0.1)
    shape.shapeArcAngle.set(240)
    shape.saa.set(180)
    shape.shapeFinHeight.set(0.75)
    shape.shapePartSize.set(2.0)
    shape.shapePartPrimarySizeScale.set(1.5)
    shape.shapePartOtherSizeScale.set(0.75)
    shape.sppss.set(1.0)
    shape.sposs.set(0.5)
    shape.shapePartLengthScale.set(2.0)
    shape.shapePartWidthScale.set(3.0)
    shape.shapePartHeightScale.set(0.5)
    shape.sphs.set(1.0)
    assert_type(shape.shapeAxisTranslate, ShapeAxisTranslatePlugOperator)
    assert_type(shape.shapeAxisRotate, ShapeAxisRotatePlugOperator)
    assert_type(shape.shapeAxisScale, ShapeAxisScalePlugOperator)
    shape.shape1stAxis.set(Shape1stAxisEnumPlugOperator.PLUS_X)
    shape.shape2ndAxis.set(Shape2ndAxisEnumPlugOperator.PLUS_Y)
    shape.shapeTransformMatrix.set(
        (
            1.0,
            0.0,
            0.0,
            0.0,
            0.0,
            1.0,
            0.0,
            0.0,
            0.0,
            0.0,
            1.0,
            0.0,
            0.0,
            0.0,
            0.0,
            1.0,
        )
    )
    shape.shapeAxisTranslate.set(1.0, 2.0, 3.0)
    shape.shapeAxisRotate.set(0.0, 0.0, 90.0)
    shape.shapeAxisScale.set(2.0, 1.0, 1.0)
    assert_type(shape.shapeOffsetLine, BoolPlugOperator)
    assert_type(shape.sol, BoolPlugOperator)
    assert_type(shape.shapeOffsetLineTemplate, BoolPlugOperator)
    shape.shapeOffsetLine.set(True)
    shape.shapeOffsetLineTemplate.set(False)


def controller_shape_bounds_contract() -> None:
    _, shape = bdu.Nodes().create.controllerShape()
    assert_type(shape.boundsMode, BoundsModeEnumPlugOperator)
    assert_type(shape.showBoundsPreview, BoolPlugOperator)
    assert_type(shape.customBoundsBaseSpaceXPlus, DoubleLinearPlugOperator)
    assert_type(shape.customBoundsBaseSpaceXMinus, DoubleLinearPlugOperator)
    assert_type(shape.customBoundsBaseSpaceYPlus, DoubleLinearPlugOperator)
    assert_type(shape.customBoundsBaseSpaceYMinus, DoubleLinearPlugOperator)
    assert_type(shape.customBoundsBaseSpaceZPlus, DoubleLinearPlugOperator)
    assert_type(shape.customBoundsBaseSpaceZMinus, DoubleLinearPlugOperator)
    shape.boundsMode.set(BoundsModeEnumPlugOperator.CUSTOM)
    shape.showBoundsPreview.set(True)
    shape.customBoundsBaseSpaceXPlus.set(2.0)
    shape.customBoundsBaseSpaceXMinus.set(-1.0)
    shape.customBoundsBaseSpaceYPlus.set(3.0)
    shape.customBoundsBaseSpaceYMinus.set(1.0)
    shape.customBoundsBaseSpaceZPlus.set(4.0)
    shape.customBoundsBaseSpaceZMinus.set(2.0)


def controller_shape_draw_style_contract() -> None:
    _, shape = bdu.Nodes().create.controllerShape()
    assert_type(shape.shapeLineWidth, FloatPlugOperator)
    assert_type(shape.shapeLineTransparency, FloatPlugOperator)
    assert_type(shape.slt, FloatPlugOperator)
    assert_type(shape.shapeFill, BoolPlugOperator)
    assert_type(shape.sfl, BoolPlugOperator)
    shape.shapeFill.set(True)
    assert_type(shape.shapeFillTransparency, FloatPlugOperator)
    assert_type(shape.shapeDrawOnTop, BoolPlugOperator)
    shape.shapeLineWidth.set(2.5)
    shape.shapeLineTransparency.set(0.375)
    shape.shapeFillTransparency.set(0.25)
    shape.shapeDrawOnTop.set(True)
