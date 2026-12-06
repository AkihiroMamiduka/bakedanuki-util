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
from bd_util.maya.node.operator.attr.define.node_attr.bd_ctrl_shp_gallery import (
    Scale1PPlugOperator,
    Scale1NPlugOperator,
    Scale2PPlugOperator,
    Scale2NPlugOperator,
    Scale3PPlugOperator,
    Scale3NPlugOperator,
    AxisRotatePlugOperator,
    AxisScalePlugOperator,
    AxisOffsetPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_gallery import (
    BoundsModeEnumPlugOperator,
    Axis1EnumPlugOperator,
    Axis2EnumPlugOperator,
    ShapeEnumPlugOperator,
    FinTypeEnumPlugOperator,
    PartShapeEnumPlugOperator,
    PartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_cube import (
    Axis1EnumPlugOperator as CubeAxis1EnumPlugOperator,
    Axis2EnumPlugOperator as CubeAxis2EnumPlugOperator,
    FinTypeEnumPlugOperator as CubeFinTypeEnumPlugOperator,
    PartShapeEnumPlugOperator as CubePartShapeEnumPlugOperator,
    PartTypeEnumPlugOperator as CubePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_deformable_cube import (
    FinTypeEnumPlugOperator as DeformableCubeFinTypeEnumPlugOperator,
    PartShapeEnumPlugOperator as DeformableCubePartShapeEnumPlugOperator,
    PartTypeEnumPlugOperator as DeformableCubePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_focus_bounding_box import (
    Axis1EnumPlugOperator as FocusAxis1EnumPlugOperator,
    Axis2EnumPlugOperator as FocusAxis2EnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.transform.joint import Joint


def cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = bd_nodes.create.with_transform.bdCtrlShp_Cube()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpCube)
    shape = bd_nodes.create.bdCtrlShp_Cube(parent=transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCube)
    assert_type(shape.drawStyle.get(), int)
    shape.dst.set(shape.drawStyle.FILL)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.tp, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.dot, BoolPlugOperator)
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape.dw, FloatPlugOperator)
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
    assert_type(shape.pms, DoublePlugOperator)
    assert_type(shape.pss, DoublePlugOperator)
    assert_type(shape.pscl, DoublePlugOperator)
    assert_type(shape.pscw, DoublePlugOperator)
    assert_type(shape.psch, DoublePlugOperator)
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
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.o1p, DoubleLinearPlugOperator)
    assert_type(shape.offset1N, DoubleLinearPlugOperator)
    assert_type(shape.o1n, DoubleLinearPlugOperator)
    assert_type(shape.offset2P, DoubleLinearPlugOperator)
    assert_type(shape.o2p, DoubleLinearPlugOperator)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.o2n, DoubleLinearPlugOperator)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.o3p, DoubleLinearPlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    assert_type(shape.o3n, DoubleLinearPlugOperator)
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
    assert_type(shape.finOffsetH, DoubleLinearPlugOperator)
    assert_type(shape.foh, DoubleLinearPlugOperator)
    assert_type(shape.finScaleW, DoublePlugOperator)
    assert_type(shape.fsw, DoublePlugOperator)
    assert_type(shape.fin.get(), bool)
    assert_type(shape.finOffsetH.get(), float)
    assert_type(shape.finScaleW.get(), float)
    shape.fn.set(True)
    shape.fnt.set(CubeFinTypeEnumPlugOperator.TAPERED)
    shape.foh.set(0.75)
    shape.fsw.set(-1.5)
    assert_type(shape.scale1P.get(), bdu.Double2)
    assert_type(
        shape.scale1P.scale1P2,
        DoublePlugOperator,
    )
    assert_type(shape.s1p2, DoublePlugOperator)
    assert_type(shape.rootSize, DoublePlugOperator)
    assert_type(shape.geoOffset.get(), bdu.DoubleLinear3)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.geoScale.get(), bdu.Double3)
    assert_type(shape.axisOffset.get(), bdu.DoubleLinear3)
    assert_type(shape.axisRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.axisScale.get(), bdu.Double3)
    assert_type(shape.axisOffset.axisOffset1, DoubleLinearPlugOperator)
    assert_type(shape.geoRotateZ, DoubleAnglePlugOperator)
    shape.size.set(0.8)
    assert_type(shape.offset1P.get(), float)
    shape.offset1P.set(1.0)
    shape.o1n.set(0.25)
    assert_type(
        bd_nodes.existing.bdCtrlShp_Cube("cubeShape"),
        bdu.node_types.BdCtrlShpCube,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpCube)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpCube)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpCube)
    assert_type(shape, bdu.node_types.maya2025_plus.BdCtrlShpCube)
    assert_type(shape, bdu.node_types.maya2026_plus.BdCtrlShpCube)
    assert_type(shape, bdu.node_types.maya2027_plus.BdCtrlShpCube)


def deformable_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = (
        bd_nodes.create.with_transform.bdCtrlShp_DeformableCube()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpDeformableCube)
    shape = bd_nodes.create.bdCtrlShp_DeformableCube(parent=transform)
    assert_type(shape, bdu.node_types.BdCtrlShpDeformableCube)
    assert_type(shape.drawStyle.get(), int)
    shape.dst.set(shape.drawStyle.FILL)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.tp, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.dot, BoolPlugOperator)
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape.dw, FloatPlugOperator)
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
    shape.ptp.set(shape.partType.ATEND)
    assert_type(shape.deformMatrix, DataMatrixPlugOperator)
    assert_type(shape.dm, DataMatrixPlugOperator)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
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
    assert_type(shape.finOffsetH, DoubleLinearPlugOperator)
    assert_type(shape.foh, DoubleLinearPlugOperator)
    assert_type(shape.finScaleW, DoublePlugOperator)
    assert_type(shape.fsw, DoublePlugOperator)
    assert_type(shape.fin.get(), bool)
    assert_type(shape.finOffsetH.get(), float)
    assert_type(shape.finScaleW.get(), float)
    shape.fn.set(True)
    shape.fnt.set(DeformableCubeFinTypeEnumPlugOperator.TAPERED)
    shape.foh.set(0.75)
    shape.fsw.set(-1.5)
    assert_type(shape.scale3N.get(), bdu.Double2)
    assert_type(shape.s3n.s3n2, DoublePlugOperator)
    assert_type(shape.scale3N2, DoublePlugOperator)
    assert_type(shape.rootSize, DoublePlugOperator)
    assert_type(shape.geoOffset.get(), bdu.DoubleLinear3)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.geoScale.get(), bdu.Double3)
    assert_type(shape.axisOffset.get(), bdu.DoubleLinear3)
    assert_type(shape.axisRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.axisScale.get(), bdu.Double3)
    assert_type(shape.geoScale.geoScaleX, DoublePlugOperator)
    assert_type(shape.axisRotate2, DoubleAnglePlugOperator)
    shape.size.set(0.8)
    shape.axis1.set(shape.a1.PLUS_X)
    shape.axis2.set(shape.a2.PLUS_Y)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCube("deformableCubeShape"),
        bdu.node_types.BdCtrlShpDeformableCube,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpDeformableCube)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpDeformableCube)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpDeformableCube)
    assert_type(shape, bdu.node_types.maya2025_plus.BdCtrlShpDeformableCube)


def square_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Square()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpSquare)
    assert_type(shape.visibility, BoolPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.dot, BoolPlugOperator)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.tp, FloatPlugOperator)
    assert_type(shape.drawStyle.get(), int)
    shape.dst.set(shape.drawStyle.FILL)
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape.dw, FloatPlugOperator)
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpSquare)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpSquare)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpSquare)
    shape.axis1.set(shape.a1.PLUS_X)
    shape.axis2.set(shape.a2.PLUS_Y)
    assert_type(shape.offset2, DoubleLinearPlugOperator)
    assert_type(shape.o2, DoubleLinearPlugOperator)
    assert_type(shape.scale1P3, DoublePlugOperator)
    assert_type(shape.scale3N1, DoublePlugOperator)
    assert_type(shape.axisScale1, DoublePlugOperator)
    assert_type(shape.axisScale.axisScale3, DoublePlugOperator)
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.partSize, DoublePlugOperator)
    shape.partType.set(shape.ptp.ATEND)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.offsetLine, BoolPlugOperator)
    assert_type(shape.geoOffset.get(), bdu.DoubleLinear3)
    assert_type(shape.axisRotate.get(), bdu.DoubleAngle3)
    deformable_shape = bd_nodes.create.bdCtrlShp_DeformableSquare(
        parent=transform
    )
    assert_type(deformable_shape, bdu.node_types.BdCtrlShpDeformableSquare)
    assert_type(deformable_shape.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable_shape.dm, DataMatrixPlugOperator)
    assert_type(deformable_shape.drawOnTop, BoolPlugOperator)
    assert_type(deformable_shape.transparency, FloatPlugOperator)
    deformable_shape.drawStyle.set(deformable_shape.dst.LINE)
    assert_type(deformable_shape.drawWidth, FloatPlugOperator)
    assert_type(deformable_shape.offset2, DoubleLinearPlugOperator)
    assert_type(deformable_shape.axisScale.get(), bdu.Double3)
    deformable_shape.partType.set(deformable_shape.ptp.ATENDS)
    assert_type(
        bd_nodes.create.with_transform.bdCtrlShp_SimpleSquare(),
        tuple[bdu.node_types.Transform, bdu.node_types.BdCtrlShpSimpleSquare],
    )
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableSimpleSquare("squareShape"),
        bdu.node_types.BdCtrlShpDeformableSimpleSquare,
    )


def focus_bounding_box_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, paired_shape = (
        bd_nodes.create.with_transform.bdCtrlShp_FocusBoundingBox()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpFocusBoundingBox)
    shape = bd_nodes.create.bdCtrlShp_FocusBoundingBox(parent=transform)
    assert_type(shape.showShape, BoolPlugOperator)
    assert_type(shape.ss, BoolPlugOperator)
    assert_type(shape.axis1, FocusAxis1EnumPlugOperator)
    assert_type(shape.a1, FocusAxis1EnumPlugOperator)
    assert_type(shape.axis2, FocusAxis2EnumPlugOperator)
    assert_type(shape.a2, FocusAxis2EnumPlugOperator)
    shape.axis1.set(shape.a1.MINUS_Z)
    shape.axis2.set(shape.a2.PLUS_Y)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.o1p, DoubleLinearPlugOperator)
    assert_type(shape.offset1N, DoubleLinearPlugOperator)
    assert_type(shape.o1n, DoubleLinearPlugOperator)
    assert_type(shape.offset2P, DoubleLinearPlugOperator)
    assert_type(shape.o2p, DoubleLinearPlugOperator)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.o2n, DoubleLinearPlugOperator)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.o3p, DoubleLinearPlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    assert_type(shape.o3n, DoubleLinearPlugOperator)
    assert_type(
        bd_nodes.existing.bdCtrlShp_FocusBoundingBox("focusShape"),
        bdu.node_types.BdCtrlShpFocusBoundingBox,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpFocusBoundingBox)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpFocusBoundingBox)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpFocusBoundingBox)


def gallery_face_scale_compound_contract() -> None:
    _, shape = bdu.Nodes().create.with_transform.bdCtrlShp_Gallery()
    assert_type(
        shape.scale1P,
        Scale1PPlugOperator,
    )
    assert_type(shape.s1p, Scale1PPlugOperator)
    assert_type(shape.scale1P.get(), bdu.Double2)
    shape.scale1P.set(0.5, 1.5)
    shape.s1p.set((1.0, 1.0))
    assert_type(
        shape.scale1P.scale1P2,
        DoublePlugOperator,
    )
    assert_type(shape.s1p.s1p2, DoublePlugOperator)
    shape.scale1P.scale1P2.set(1.25)
    assert_type(
        shape.scale1P.scale1P3,
        DoublePlugOperator,
    )
    assert_type(shape.s1p.s1p3, DoublePlugOperator)
    shape.scale1P.scale1P3.set(1.25)
    assert_type(
        shape.scale1N,
        Scale1NPlugOperator,
    )
    assert_type(shape.s1n, Scale1NPlugOperator)
    assert_type(shape.scale1N.get(), bdu.Double2)
    shape.scale1N.set(0.5, 1.5)
    shape.s1n.set((1.0, 1.0))
    assert_type(
        shape.scale1N.scale1N2,
        DoublePlugOperator,
    )
    assert_type(shape.s1n.s1n2, DoublePlugOperator)
    shape.scale1N.scale1N2.set(1.25)
    assert_type(
        shape.scale1N.scale1N3,
        DoublePlugOperator,
    )
    assert_type(shape.s1n.s1n3, DoublePlugOperator)
    shape.scale1N.scale1N3.set(1.25)
    assert_type(
        shape.scale2P,
        Scale2PPlugOperator,
    )
    assert_type(shape.s2p, Scale2PPlugOperator)
    assert_type(shape.scale2P.get(), bdu.Double2)
    shape.scale2P.set(0.5, 1.5)
    shape.s2p.set((1.0, 1.0))
    assert_type(
        shape.scale2P.scale2P1,
        DoublePlugOperator,
    )
    assert_type(shape.s2p.s2p1, DoublePlugOperator)
    shape.scale2P.scale2P1.set(1.25)
    assert_type(
        shape.scale2P.scale2P3,
        DoublePlugOperator,
    )
    assert_type(shape.s2p.s2p3, DoublePlugOperator)
    shape.scale2P.scale2P3.set(1.25)
    assert_type(
        shape.scale2N,
        Scale2NPlugOperator,
    )
    assert_type(shape.s2n, Scale2NPlugOperator)
    assert_type(shape.scale2N.get(), bdu.Double2)
    shape.scale2N.set(0.5, 1.5)
    shape.s2n.set((1.0, 1.0))
    assert_type(
        shape.scale2N.scale2N1,
        DoublePlugOperator,
    )
    assert_type(shape.s2n.s2n1, DoublePlugOperator)
    shape.scale2N.scale2N1.set(1.25)
    assert_type(
        shape.scale2N.scale2N3,
        DoublePlugOperator,
    )
    assert_type(shape.s2n.s2n3, DoublePlugOperator)
    shape.scale2N.scale2N3.set(1.25)
    assert_type(
        shape.scale3P,
        Scale3PPlugOperator,
    )
    assert_type(shape.s3p, Scale3PPlugOperator)
    assert_type(shape.scale3P.get(), bdu.Double2)
    shape.scale3P.set(0.5, 1.5)
    shape.s3p.set((1.0, 1.0))
    assert_type(
        shape.scale3P.scale3P1,
        DoublePlugOperator,
    )
    assert_type(shape.s3p.s3p1, DoublePlugOperator)
    shape.scale3P.scale3P1.set(1.25)
    assert_type(
        shape.scale3P.scale3P2,
        DoublePlugOperator,
    )
    assert_type(shape.s3p.s3p2, DoublePlugOperator)
    shape.scale3P.scale3P2.set(1.25)
    assert_type(
        shape.scale3N,
        Scale3NPlugOperator,
    )
    assert_type(shape.s3n, Scale3NPlugOperator)
    assert_type(shape.scale3N.get(), bdu.Double2)
    shape.scale3N.set(0.5, 1.5)
    shape.s3n.set((1.0, 1.0))
    assert_type(
        shape.scale3N.scale3N1,
        DoublePlugOperator,
    )
    assert_type(shape.s3n.s3n1, DoublePlugOperator)
    shape.scale3N.scale3N1.set(1.25)
    assert_type(
        shape.scale3N.scale3N2,
        DoublePlugOperator,
    )
    assert_type(shape.s3n.s3n2, DoublePlugOperator)
    shape.scale3N.scale3N2.set(1.25)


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


def gallery_offset_line_contract() -> None:
    bd_nodes = bdu.Nodes()
    parent, paired_shape = bd_nodes.create.with_transform.bdCtrlShp_Gallery()
    assert_type(parent, bdu.node_types.Transform)
    shape = bd_nodes.create.bdCtrlShp_Gallery(parent=parent)
    assert_type(shape, bdu.node_types.BdCtrlShpGallery)
    assert_type(paired_shape, bdu.node_types.BdCtrlShpGallery)
    assert_type(
        bd_nodes.existing.bdCtrlShp_Gallery("galleryShape"),
        bdu.node_types.BdCtrlShpGallery,
    )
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
    assert_type(shape.offset1N, DoubleLinearPlugOperator)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.offset2P, DoubleLinearPlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1P2, DoublePlugOperator)
    assert_type(shape.s1p2, DoublePlugOperator)
    assert_type(shape.scale1P3, DoublePlugOperator)
    assert_type(shape.s1p3, DoublePlugOperator)
    assert_type(shape.scale1N2, DoublePlugOperator)
    assert_type(shape.s1n2, DoublePlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.s1n3, DoublePlugOperator)
    assert_type(shape.scale2P1, DoublePlugOperator)
    assert_type(shape.s2p1, DoublePlugOperator)
    assert_type(shape.scale2P3, DoublePlugOperator)
    assert_type(shape.s2p3, DoublePlugOperator)
    assert_type(shape.scale2N1, DoublePlugOperator)
    assert_type(shape.s2n1, DoublePlugOperator)
    assert_type(shape.scale2N3, DoublePlugOperator)
    assert_type(shape.s2n3, DoublePlugOperator)
    assert_type(shape.scale3P1, DoublePlugOperator)
    assert_type(shape.s3p1, DoublePlugOperator)
    assert_type(shape.scale3P2, DoublePlugOperator)
    assert_type(shape.s3p2, DoublePlugOperator)
    assert_type(shape.scale3N1, DoublePlugOperator)
    assert_type(shape.s3n1, DoublePlugOperator)
    assert_type(shape.scale3N2, DoublePlugOperator)
    assert_type(shape.s3n2, DoublePlugOperator)
    shape.offset1N.set(-1.0)
    shape.offset1P.set(2.0)
    shape.offset2N.set(0.75)
    shape.offset2P.set(0.75)
    shape.offset3N.set(1.0)
    shape.offset3P.set(1.0)
    shape.scale1P2.set(0.75)
    shape.s1p2.set(1.0)
    shape.scale1P3.set(0.75)
    shape.s1p3.set(1.0)
    shape.scale1N2.set(0.75)
    shape.s1n2.set(1.0)
    shape.scale1N3.set(0.75)
    shape.s1n3.set(1.0)
    shape.scale2P1.set(0.75)
    shape.s2p1.set(1.0)
    shape.scale2P3.set(0.75)
    shape.s2p3.set(1.0)
    shape.scale2N1.set(0.75)
    shape.s2n1.set(1.0)
    shape.scale2N3.set(0.75)
    shape.s2n3.set(1.0)
    shape.scale3P1.set(0.75)
    shape.s3p1.set(1.0)
    shape.scale3P2.set(0.75)
    shape.s3p2.set(1.0)
    shape.scale3N1.set(0.75)
    shape.s3n1.set(1.0)
    shape.scale3N2.set(0.75)
    shape.s3n2.set(1.0)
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
    assert_type(shape.finOffsetH, DoubleLinearPlugOperator)
    assert_type(shape.foh, DoubleLinearPlugOperator)
    assert_type(shape.finScaleW, DoublePlugOperator)
    assert_type(shape.fsw, DoublePlugOperator)
    shape.foh.set(1.25)
    shape.fsw.set(0.75)
    shape.finScaleW.set(0.75)
    assert_type(shape.partSize, DoublePlugOperator)
    assert_type(shape.partMainSize, DoublePlugOperator)
    assert_type(shape.partSubSize, DoublePlugOperator)
    assert_type(shape.partScaleL, DoublePlugOperator)
    assert_type(shape.partScaleW, DoublePlugOperator)
    assert_type(shape.partScaleH, DoublePlugOperator)
    assert_type(shape.psch, DoublePlugOperator)
    assert_type(shape.ps, DoublePlugOperator)
    assert_type(shape.pms, DoublePlugOperator)
    assert_type(shape.pss, DoublePlugOperator)
    shape.partOffset.set(0.1)
    shape.arcAngle.set(240)
    shape.aa.set(180)
    shape.finOffsetH.set(0.75)
    shape.partSize.set(2.0)
    shape.partMainSize.set(1.5)
    shape.partSubSize.set(0.75)
    shape.pms.set(1.0)
    shape.pss.set(0.5)
    shape.partScaleL.set(2.0)
    shape.partScaleW.set(3.0)
    shape.partScaleH.set(0.5)
    shape.psch.set(1.0)
    assert_type(shape.axisOffset, AxisOffsetPlugOperator)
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
    shape.axisOffset.set(1.0, 2.0, 3.0)
    shape.axisRotate.set(0.0, 0.0, 90.0)
    shape.axisScale.set(2.0, 1.0, 1.0)
    assert_type(shape.offsetLine, BoolPlugOperator)
    assert_type(shape.ol, BoolPlugOperator)
    assert_type(shape.offsetLineTemplate, BoolPlugOperator)
    shape.offsetLine.set(True)
    shape.offsetLineTemplate.set(False)


def gallery_bounds_contract() -> None:
    _, shape = bdu.Nodes().create.with_transform.bdCtrlShp_Gallery()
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


def gallery_draw_style_contract() -> None:
    _, shape = bdu.Nodes().create.with_transform.bdCtrlShp_Gallery()
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape.lineTransparency, FloatPlugOperator)
    assert_type(shape.lt, FloatPlugOperator)
    assert_type(shape.fill, BoolPlugOperator)
    assert_type(shape.fl, BoolPlugOperator)
    shape.fill.set(True)
    assert_type(shape.fillTransparency, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    shape.drawWidth.set(2.5)
    shape.lineTransparency.set(0.375)
    shape.fillTransparency.set(0.25)
    shape.drawOnTop.set(True)
