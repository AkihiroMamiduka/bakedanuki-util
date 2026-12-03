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
    FaceScale1PPlugOperator,
    FaceScale1NPlugOperator,
    FaceScale2PPlugOperator,
    FaceScale2NPlugOperator,
    FaceScale3PPlugOperator,
    FaceScale3NPlugOperator,
    AxisRotatePlugOperator,
    AxisScalePlugOperator,
    AxisTranslatePlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_controller_shape import (
    BoundsModeEnumPlugOperator,
    Axis1EnumPlugOperator,
    Axis2EnumPlugOperator,
    ShapeEnumPlugOperator,
    FinTypeEnumPlugOperator,
    PartShapeEnumPlugOperator,
    PartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_cube import (
    Axis1EnumPlugOperator as CubeAxis1EnumPlugOperator,
    Axis2EnumPlugOperator as CubeAxis2EnumPlugOperator,
    FinTypeEnumPlugOperator as CubeFinTypeEnumPlugOperator,
    PartShapeEnumPlugOperator as CubePartShapeEnumPlugOperator,
    PartTypeEnumPlugOperator as CubePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_deformable_cube import (
    FinTypeEnumPlugOperator as DeformableCubeFinTypeEnumPlugOperator,
    PartShapeEnumPlugOperator as DeformableCubePartShapeEnumPlugOperator,
    PartTypeEnumPlugOperator as DeformableCubePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_simple_cube import (
    Axis1EnumPlugOperator as SimpleCubeAxis1EnumPlugOperator,
    Axis2EnumPlugOperator as SimpleCubeAxis2EnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_l_deformable_simple_cube import (
    Axis1EnumPlugOperator as SimpleDeformableCubeAxis1EnumPlugOperator,
    Axis2EnumPlugOperator as SimpleDeformableCubeAxis2EnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_shp_l_focus_bounding_box import (
    Axis1EnumPlugOperator as FocusAxis1EnumPlugOperator,
    Axis2EnumPlugOperator as FocusAxis2EnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.transform.joint import Joint


def custom_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = bd_nodes.create.with_transform.bdCtrlShpL_Cube()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpLCube)
    shape = bd_nodes.create.bdCtrlShpL_Cube(parent=transform)
    assert_type(shape, bdu.node_types.BdCtrlShpLCube)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.tp, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.dot, BoolPlugOperator)
    assert_type(shape.drawLineWidth, FloatPlugOperator)
    assert_type(shape.dlw, FloatPlugOperator)
    assert_type(shape.axisSwap, BoolPlugOperator)
    assert_type(shape.asw, BoolPlugOperator)
    assert_type(shape.wide, BoolPlugOperator)
    assert_type(shape.wd, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.ww, DoubleLinearPlugOperator)
    assert_type(shape.part, BoolPlugOperator)
    assert_type(shape.pt, BoolPlugOperator)
    assert_type(shape.psh, CubePartShapeEnumPlugOperator)
    assert_type(shape.ptp, CubePartTypeEnumPlugOperator)
    assert_type(shape.po, DoubleLinearPlugOperator)
    assert_type(shape.ps, DoublePlugOperator)
    assert_type(shape.pps, DoublePlugOperator)
    assert_type(shape.pos, DoublePlugOperator)
    assert_type(shape.pls, DoublePlugOperator)
    assert_type(shape.pws, DoublePlugOperator)
    assert_type(shape.phs, DoublePlugOperator)
    shape.psh.set(shape.partShape.ARROW2D)
    shape.ptp.set(shape.partType.ATENDS)
    assert_type(paired_shape.visibility, BoolPlugOperator)
    assert_type(paired_shape.overrideEnabled, BoolPlugOperator)
    assert_type(shape.axis1, CubeAxis1EnumPlugOperator)
    assert_type(shape.a1, CubeAxis1EnumPlugOperator)
    assert_type(shape.axis2, CubeAxis2EnumPlugOperator)
    assert_type(shape.a2, CubeAxis2EnumPlugOperator)
    shape.axis1.set(shape.a1.PLUS_X)
    shape.axis2.set(shape.a2.PLUS_Y)
    assert_type(shape.faceOffset1P, DoubleLinearPlugOperator)
    assert_type(shape.fo1p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset1N, DoubleLinearPlugOperator)
    assert_type(shape.fo1n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2P, DoubleLinearPlugOperator)
    assert_type(shape.fo2p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2N, DoubleLinearPlugOperator)
    assert_type(shape.fo2n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3P, DoubleLinearPlugOperator)
    assert_type(shape.fo3p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3N, DoubleLinearPlugOperator)
    assert_type(shape.fo3n, DoubleLinearPlugOperator)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.gl, BoolPlugOperator)
    assert_type(shape.guideLine.get(), bool)
    shape.gl.set(True)
    assert_type(shape.offsetLine, BoolPlugOperator)
    assert_type(shape.ol, BoolPlugOperator)
    shape.ol.set(True)
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.fn, BoolPlugOperator)
    assert_type(shape.finType, CubeFinTypeEnumPlugOperator)
    assert_type(shape.fnt, CubeFinTypeEnumPlugOperator)
    assert_type(shape.finHeight, DoubleLinearPlugOperator)
    assert_type(shape.fnh, DoubleLinearPlugOperator)
    assert_type(shape.finWidthScale, DoublePlugOperator)
    assert_type(shape.fnws, DoublePlugOperator)
    assert_type(shape.fin.get(), bool)
    assert_type(shape.finHeight.get(), float)
    assert_type(shape.finWidthScale.get(), float)
    shape.fn.set(True)
    shape.fnt.set(CubeFinTypeEnumPlugOperator.TAPERED)
    shape.fnh.set(0.75)
    shape.fnws.set(-1.5)
    assert_type(shape.faceScale1P.get(), bdu.Double2)
    assert_type(
        shape.faceScale1P.faceScale1P2,
        DoublePlugOperator,
    )
    assert_type(shape.fs1p2, DoublePlugOperator)
    assert_type(shape.rootSize, DoublePlugOperator)
    assert_type(shape.shapeTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.shapeRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.shapeScale.get(), bdu.Double3)
    assert_type(shape.axisTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.axisRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.axisScale.get(), bdu.Double3)
    assert_type(shape.axisTranslate.axisTranslateX, DoubleLinearPlugOperator)
    assert_type(shape.shapeRotateZ, DoubleAnglePlugOperator)
    shape.size.set(0.8)
    assert_type(shape.faceOffset1P.get(), float)
    shape.faceOffset1P.set(1.0)
    shape.fo1n.set(0.25)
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
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.tp, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.dot, BoolPlugOperator)
    assert_type(shape.drawLineWidth, FloatPlugOperator)
    assert_type(shape.dlw, FloatPlugOperator)
    assert_type(shape.axisSwap, BoolPlugOperator)
    assert_type(shape.asw, BoolPlugOperator)
    assert_type(shape.wide, BoolPlugOperator)
    assert_type(shape.wd, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.ww, DoubleLinearPlugOperator)
    assert_type(shape.part, BoolPlugOperator)
    assert_type(shape.pt, BoolPlugOperator)
    assert_type(shape.psh, DeformableCubePartShapeEnumPlugOperator)
    assert_type(shape.ptp, DeformableCubePartTypeEnumPlugOperator)
    assert_type(shape.po, DoubleLinearPlugOperator)
    shape.psh.set(shape.partShape.CUBE)
    shape.ptp.set(shape.partType.ATAPEX)
    assert_type(shape.deformMatrix, DataMatrixPlugOperator)
    assert_type(shape.dm, DataMatrixPlugOperator)
    assert_type(shape.faceOffset1P, DoubleLinearPlugOperator)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.gl, BoolPlugOperator)
    assert_type(shape.guideLine.get(), bool)
    shape.gl.set(True)
    assert_type(shape.offsetLine, BoolPlugOperator)
    assert_type(shape.ol, BoolPlugOperator)
    shape.ol.set(True)
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.fn, BoolPlugOperator)
    assert_type(shape.finType, DeformableCubeFinTypeEnumPlugOperator)
    assert_type(shape.fnt, DeformableCubeFinTypeEnumPlugOperator)
    assert_type(shape.finHeight, DoubleLinearPlugOperator)
    assert_type(shape.fnh, DoubleLinearPlugOperator)
    assert_type(shape.finWidthScale, DoublePlugOperator)
    assert_type(shape.fnws, DoublePlugOperator)
    assert_type(shape.fin.get(), bool)
    assert_type(shape.finHeight.get(), float)
    assert_type(shape.finWidthScale.get(), float)
    shape.fn.set(True)
    shape.fnt.set(DeformableCubeFinTypeEnumPlugOperator.TAPERED)
    shape.fnh.set(0.75)
    shape.fnws.set(-1.5)
    assert_type(shape.faceScale3N.get(), bdu.Double2)
    assert_type(shape.fs3n.fs3n2, DoublePlugOperator)
    assert_type(shape.faceScale3N2, DoublePlugOperator)
    assert_type(shape.rootSize, DoublePlugOperator)
    assert_type(shape.shapeTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.shapeRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.shapeScale.get(), bdu.Double3)
    assert_type(shape.axisTranslate.get(), bdu.DoubleLinear3)
    assert_type(shape.axisRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.axisScale.get(), bdu.Double3)
    assert_type(shape.shapeScale.shapeScaleX, DoublePlugOperator)
    assert_type(shape.axisRotateY, DoubleAnglePlugOperator)
    shape.size.set(0.8)
    shape.axis1.set(shape.a1.PLUS_X)
    shape.axis2.set(shape.a2.PLUS_Y)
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
    assert_type(shape.axis1, SimpleCubeAxis1EnumPlugOperator)
    assert_type(shape.a1, SimpleCubeAxis1EnumPlugOperator)
    assert_type(shape.axis2, SimpleCubeAxis2EnumPlugOperator)
    assert_type(shape.a2, SimpleCubeAxis2EnumPlugOperator)
    shape.axis1.set(shape.a1.MINUS_Z)
    shape.axis2.set(shape.a2.PLUS_Y)
    assert_type(shape.faceOffset1P, DoubleLinearPlugOperator)
    assert_type(shape.fo1p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset1N, DoubleLinearPlugOperator)
    assert_type(shape.fo1n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2P, DoubleLinearPlugOperator)
    assert_type(shape.fo2p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2N, DoubleLinearPlugOperator)
    assert_type(shape.fo2n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3P, DoubleLinearPlugOperator)
    assert_type(shape.fo3p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3N, DoubleLinearPlugOperator)
    assert_type(shape.fo3n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset1P.get(), float)
    shape.faceOffset1P.set(2.0)
    shape.fo1n.set(-1.0)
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
    assert_type(shape.axis1, SimpleDeformableCubeAxis1EnumPlugOperator)
    assert_type(shape.a1, SimpleDeformableCubeAxis1EnumPlugOperator)
    assert_type(shape.axis2, SimpleDeformableCubeAxis2EnumPlugOperator)
    assert_type(shape.a2, SimpleDeformableCubeAxis2EnumPlugOperator)
    shape.axis1.set(shape.a1.MINUS_Z)
    shape.axis2.set(shape.a2.PLUS_Y)
    assert_type(shape.deformMatrix, DataMatrixPlugOperator)
    assert_type(shape.dm, DataMatrixPlugOperator)
    assert_type(shape.faceOffset1P, DoubleLinearPlugOperator)
    assert_type(shape.fo1p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset1N, DoubleLinearPlugOperator)
    assert_type(shape.fo1n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2P, DoubleLinearPlugOperator)
    assert_type(shape.fo2p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2N, DoubleLinearPlugOperator)
    assert_type(shape.fo2n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3P, DoubleLinearPlugOperator)
    assert_type(shape.fo3p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3N, DoubleLinearPlugOperator)
    assert_type(shape.fo3n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset1P.get(), float)
    shape.faceOffset1P.set(2.0)
    shape.fo1n.set(-1.0)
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
    assert_type(shape.axis1, FocusAxis1EnumPlugOperator)
    assert_type(shape.a1, FocusAxis1EnumPlugOperator)
    assert_type(shape.axis2, FocusAxis2EnumPlugOperator)
    assert_type(shape.a2, FocusAxis2EnumPlugOperator)
    shape.axis1.set(shape.a1.MINUS_Z)
    shape.axis2.set(shape.a2.PLUS_Y)
    assert_type(shape.faceOffset1P, DoubleLinearPlugOperator)
    assert_type(shape.fo1p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset1N, DoubleLinearPlugOperator)
    assert_type(shape.fo1n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2P, DoubleLinearPlugOperator)
    assert_type(shape.fo2p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2N, DoubleLinearPlugOperator)
    assert_type(shape.fo2n, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3P, DoubleLinearPlugOperator)
    assert_type(shape.fo3p, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3N, DoubleLinearPlugOperator)
    assert_type(shape.fo3n, DoubleLinearPlugOperator)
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
        shape.faceScale1P,
        FaceScale1PPlugOperator,
    )
    assert_type(shape.fs1p, FaceScale1PPlugOperator)
    assert_type(shape.faceScale1P.get(), bdu.Double2)
    shape.faceScale1P.set(0.5, 1.5)
    shape.fs1p.set((1.0, 1.0))
    assert_type(
        shape.faceScale1P.faceScale1P2,
        DoublePlugOperator,
    )
    assert_type(shape.fs1p.fs1p2, DoublePlugOperator)
    shape.faceScale1P.faceScale1P2.set(1.25)
    assert_type(
        shape.faceScale1P.faceScale1P3,
        DoublePlugOperator,
    )
    assert_type(shape.fs1p.fs1p3, DoublePlugOperator)
    shape.faceScale1P.faceScale1P3.set(1.25)
    assert_type(
        shape.faceScale1N,
        FaceScale1NPlugOperator,
    )
    assert_type(shape.fs1n, FaceScale1NPlugOperator)
    assert_type(shape.faceScale1N.get(), bdu.Double2)
    shape.faceScale1N.set(0.5, 1.5)
    shape.fs1n.set((1.0, 1.0))
    assert_type(
        shape.faceScale1N.faceScale1N2,
        DoublePlugOperator,
    )
    assert_type(shape.fs1n.fs1n2, DoublePlugOperator)
    shape.faceScale1N.faceScale1N2.set(1.25)
    assert_type(
        shape.faceScale1N.faceScale1N3,
        DoublePlugOperator,
    )
    assert_type(shape.fs1n.fs1n3, DoublePlugOperator)
    shape.faceScale1N.faceScale1N3.set(1.25)
    assert_type(
        shape.faceScale2P,
        FaceScale2PPlugOperator,
    )
    assert_type(shape.fs2p, FaceScale2PPlugOperator)
    assert_type(shape.faceScale2P.get(), bdu.Double2)
    shape.faceScale2P.set(0.5, 1.5)
    shape.fs2p.set((1.0, 1.0))
    assert_type(
        shape.faceScale2P.faceScale2P1,
        DoublePlugOperator,
    )
    assert_type(shape.fs2p.fs2p1, DoublePlugOperator)
    shape.faceScale2P.faceScale2P1.set(1.25)
    assert_type(
        shape.faceScale2P.faceScale2P3,
        DoublePlugOperator,
    )
    assert_type(shape.fs2p.fs2p3, DoublePlugOperator)
    shape.faceScale2P.faceScale2P3.set(1.25)
    assert_type(
        shape.faceScale2N,
        FaceScale2NPlugOperator,
    )
    assert_type(shape.fs2n, FaceScale2NPlugOperator)
    assert_type(shape.faceScale2N.get(), bdu.Double2)
    shape.faceScale2N.set(0.5, 1.5)
    shape.fs2n.set((1.0, 1.0))
    assert_type(
        shape.faceScale2N.faceScale2N1,
        DoublePlugOperator,
    )
    assert_type(shape.fs2n.fs2n1, DoublePlugOperator)
    shape.faceScale2N.faceScale2N1.set(1.25)
    assert_type(
        shape.faceScale2N.faceScale2N3,
        DoublePlugOperator,
    )
    assert_type(shape.fs2n.fs2n3, DoublePlugOperator)
    shape.faceScale2N.faceScale2N3.set(1.25)
    assert_type(
        shape.faceScale3P,
        FaceScale3PPlugOperator,
    )
    assert_type(shape.fs3p, FaceScale3PPlugOperator)
    assert_type(shape.faceScale3P.get(), bdu.Double2)
    shape.faceScale3P.set(0.5, 1.5)
    shape.fs3p.set((1.0, 1.0))
    assert_type(
        shape.faceScale3P.faceScale3P1,
        DoublePlugOperator,
    )
    assert_type(shape.fs3p.fs3p1, DoublePlugOperator)
    shape.faceScale3P.faceScale3P1.set(1.25)
    assert_type(
        shape.faceScale3P.faceScale3P2,
        DoublePlugOperator,
    )
    assert_type(shape.fs3p.fs3p2, DoublePlugOperator)
    shape.faceScale3P.faceScale3P2.set(1.25)
    assert_type(
        shape.faceScale3N,
        FaceScale3NPlugOperator,
    )
    assert_type(shape.fs3n, FaceScale3NPlugOperator)
    assert_type(shape.faceScale3N.get(), bdu.Double2)
    shape.faceScale3N.set(0.5, 1.5)
    shape.fs3n.set((1.0, 1.0))
    assert_type(
        shape.faceScale3N.faceScale3N1,
        DoublePlugOperator,
    )
    assert_type(shape.fs3n.fs3n1, DoublePlugOperator)
    shape.faceScale3N.faceScale3N1.set(1.25)
    assert_type(
        shape.faceScale3N.faceScale3N2,
        DoublePlugOperator,
    )
    assert_type(shape.fs3n.fs3n2, DoublePlugOperator)
    shape.faceScale3N.faceScale3N2.set(1.25)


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
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.axisSwap, BoolPlugOperator)
    assert_type(shape.asw, BoolPlugOperator)
    assert_type(shape.wide, BoolPlugOperator)
    assert_type(shape.wd, BoolPlugOperator)
    assert_type(shape.templateLine, BoolPlugOperator)
    assert_type(shape.tl, BoolPlugOperator)
    assert_type(shape.templateLineRate, DoublePlugOperator)
    assert_type(shape.tlr, DoublePlugOperator)
    assert_type(shape.templateFill, BoolPlugOperator)
    assert_type(shape.tf, BoolPlugOperator)
    assert_type(shape.templateLineInvert, BoolPlugOperator)
    assert_type(shape.tli, BoolPlugOperator)
    assert_type(shape.partTemplate, BoolPlugOperator)
    assert_type(shape.ptpl, BoolPlugOperator)
    assert_type(shape.finTemplate, BoolPlugOperator)
    assert_type(shape.ft, BoolPlugOperator)
    shape.templateLineInvert.set(True)
    shape.tli.set(False)
    shape.partTemplate.set(True)
    shape.ptpl.set(False)
    shape.finTemplate.set(True)
    shape.ft.set(False)
    shape.axisSwap.set(True)
    shape.asw.set(False)
    shape.wide.set(True)
    shape.wd.set(False)
    shape.templateLine.set(True)
    shape.tl.set(False)
    shape.templateLineRate.set(0.35)
    shape.tlr.set(0.7)
    shape.templateFill.set(True)
    shape.tf.set(False)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.gl, BoolPlugOperator)
    assert_type(shape.guideLineTemplate, BoolPlugOperator)
    assert_type(shape.glt, BoolPlugOperator)
    shape.guideLine.set(True)
    shape.gl.set(False)
    shape.guideLineTemplate.set(True)
    shape.glt.set(False)
    assert_type(shape.fn, BoolPlugOperator)
    assert_type(shape.finType, FinTypeEnumPlugOperator)
    assert_type(shape.fnt, FinTypeEnumPlugOperator)
    shape.fin.set(True)
    shape.finType.set(FinTypeEnumPlugOperator.TAPERED)
    shape.fnt.set(FinTypeEnumPlugOperator.STANDARD)
    assert_type(shape.axis1, Axis1EnumPlugOperator)
    assert_type(shape.axis2, Axis2EnumPlugOperator)
    assert_type(shape.transformMatrix, DataMatrixPlugOperator)
    assert_type(shape.tm, DataMatrixPlugOperator)
    assert_type(shape.faceOffset1N, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset1P, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2N, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset2P, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3N, DoubleLinearPlugOperator)
    assert_type(shape.faceOffset3P, DoubleLinearPlugOperator)
    assert_type(shape.faceScale1P2, DoublePlugOperator)
    assert_type(shape.fs1p2, DoublePlugOperator)
    assert_type(shape.faceScale1P3, DoublePlugOperator)
    assert_type(shape.fs1p3, DoublePlugOperator)
    assert_type(shape.faceScale1N2, DoublePlugOperator)
    assert_type(shape.fs1n2, DoublePlugOperator)
    assert_type(shape.faceScale1N3, DoublePlugOperator)
    assert_type(shape.fs1n3, DoublePlugOperator)
    assert_type(shape.faceScale2P1, DoublePlugOperator)
    assert_type(shape.fs2p1, DoublePlugOperator)
    assert_type(shape.faceScale2P3, DoublePlugOperator)
    assert_type(shape.fs2p3, DoublePlugOperator)
    assert_type(shape.faceScale2N1, DoublePlugOperator)
    assert_type(shape.fs2n1, DoublePlugOperator)
    assert_type(shape.faceScale2N3, DoublePlugOperator)
    assert_type(shape.fs2n3, DoublePlugOperator)
    assert_type(shape.faceScale3P1, DoublePlugOperator)
    assert_type(shape.fs3p1, DoublePlugOperator)
    assert_type(shape.faceScale3P2, DoublePlugOperator)
    assert_type(shape.fs3p2, DoublePlugOperator)
    assert_type(shape.faceScale3N1, DoublePlugOperator)
    assert_type(shape.fs3n1, DoublePlugOperator)
    assert_type(shape.faceScale3N2, DoublePlugOperator)
    assert_type(shape.fs3n2, DoublePlugOperator)
    shape.faceOffset1N.set(-1.0)
    shape.faceOffset1P.set(2.0)
    shape.faceOffset2N.set(0.75)
    shape.faceOffset2P.set(0.75)
    shape.faceOffset3N.set(1.0)
    shape.faceOffset3P.set(1.0)
    shape.faceScale1P2.set(0.75)
    shape.fs1p2.set(1.0)
    shape.faceScale1P3.set(0.75)
    shape.fs1p3.set(1.0)
    shape.faceScale1N2.set(0.75)
    shape.fs1n2.set(1.0)
    shape.faceScale1N3.set(0.75)
    shape.fs1n3.set(1.0)
    shape.faceScale2P1.set(0.75)
    shape.fs2p1.set(1.0)
    shape.faceScale2P3.set(0.75)
    shape.fs2p3.set(1.0)
    shape.faceScale2N1.set(0.75)
    shape.fs2n1.set(1.0)
    shape.faceScale2N3.set(0.75)
    shape.fs2n3.set(1.0)
    shape.faceScale3P1.set(0.75)
    shape.fs3p1.set(1.0)
    shape.faceScale3P2.set(0.75)
    shape.fs3p2.set(1.0)
    shape.faceScale3N1.set(0.75)
    shape.fs3n1.set(1.0)
    shape.faceScale3N2.set(0.75)
    shape.fs3n2.set(1.0)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.ww, DoubleLinearPlugOperator)
    assert_type(shape.part, BoolPlugOperator)
    assert_type(shape.pt, BoolPlugOperator)
    assert_type(shape.partShape, PartShapeEnumPlugOperator)
    assert_type(shape.psh, PartShapeEnumPlugOperator)
    assert_type(shape.partType, PartTypeEnumPlugOperator)
    assert_type(shape.ptp, PartTypeEnumPlugOperator)
    shape.part.set(True)
    shape.pt.set(False)
    for part_shape in (
        PartShapeEnumPlugOperator.ARROW2D,
        PartShapeEnumPlugOperator.ARROW3D,
        PartShapeEnumPlugOperator.TRIANGLE,
        PartShapeEnumPlugOperator.SQUARE,
        PartShapeEnumPlugOperator.DIAMOND,
        PartShapeEnumPlugOperator.CIRCLE,
        PartShapeEnumPlugOperator.CUBE,
        PartShapeEnumPlugOperator.OCTAHEDRON,
        PartShapeEnumPlugOperator.SPHERE,
        PartShapeEnumPlugOperator.PYRAMID,
        PartShapeEnumPlugOperator.CONE,
    ):
        shape.partShape.set(part_shape)
    shape.psh.set(shape.psh.CUBE)
    for part_type in (
        PartTypeEnumPlugOperator.ATEND,
        PartTypeEnumPlugOperator.ATENDS,
        PartTypeEnumPlugOperator.ATAPEX,
    ):
        shape.partType.set(part_type)
    shape.ptp.set(shape.ptp.ATENDS)
    shape.wideWidth.set(0.075)
    assert_type(shape.partOffset, DoubleLinearPlugOperator)
    assert_type(shape.arcAngle, DoubleAnglePlugOperator)
    assert_type(shape.aa, DoubleAnglePlugOperator)
    assert_type(shape.finHeight, DoubleLinearPlugOperator)
    assert_type(shape.fnh, DoubleLinearPlugOperator)
    assert_type(shape.finWidthScale, DoublePlugOperator)
    assert_type(shape.fnws, DoublePlugOperator)
    shape.fnh.set(1.25)
    shape.fnws.set(0.75)
    shape.finWidthScale.set(0.75)
    assert_type(shape.partSize, DoublePlugOperator)
    assert_type(shape.partPrimarySize, DoublePlugOperator)
    assert_type(shape.partOtherSize, DoublePlugOperator)
    assert_type(shape.partLengthScale, DoublePlugOperator)
    assert_type(shape.partWidthScale, DoublePlugOperator)
    assert_type(shape.partHeightScale, DoublePlugOperator)
    assert_type(shape.phs, DoublePlugOperator)
    assert_type(shape.ps, DoublePlugOperator)
    assert_type(shape.pps, DoublePlugOperator)
    assert_type(shape.pos, DoublePlugOperator)
    shape.partOffset.set(0.1)
    shape.arcAngle.set(240)
    shape.aa.set(180)
    shape.finHeight.set(0.75)
    shape.partSize.set(2.0)
    shape.partPrimarySize.set(1.5)
    shape.partOtherSize.set(0.75)
    shape.pps.set(1.0)
    shape.pos.set(0.5)
    shape.partLengthScale.set(2.0)
    shape.partWidthScale.set(3.0)
    shape.partHeightScale.set(0.5)
    shape.phs.set(1.0)
    assert_type(shape.axisTranslate, AxisTranslatePlugOperator)
    assert_type(shape.axisRotate, AxisRotatePlugOperator)
    assert_type(shape.axisScale, AxisScalePlugOperator)
    shape.axis1.set(Axis1EnumPlugOperator.PLUS_X)
    shape.axis2.set(Axis2EnumPlugOperator.PLUS_Y)
    shape.transformMatrix.set(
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
    shape.axisTranslate.set(1.0, 2.0, 3.0)
    shape.axisRotate.set(0.0, 0.0, 90.0)
    shape.axisScale.set(2.0, 1.0, 1.0)
    assert_type(shape.offsetLine, BoolPlugOperator)
    assert_type(shape.ol, BoolPlugOperator)
    assert_type(shape.offsetLineTemplate, BoolPlugOperator)
    shape.offsetLine.set(True)
    shape.offsetLineTemplate.set(False)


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
    assert_type(shape.lineWidth, FloatPlugOperator)
    assert_type(shape.lineTransparency, FloatPlugOperator)
    assert_type(shape.lt, FloatPlugOperator)
    assert_type(shape.fill, BoolPlugOperator)
    assert_type(shape.fl, BoolPlugOperator)
    shape.fill.set(True)
    assert_type(shape.fillTransparency, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    shape.lineWidth.set(2.5)
    shape.lineTransparency.set(0.375)
    shape.fillTransparency.set(0.25)
    shape.drawOnTop.set(True)
