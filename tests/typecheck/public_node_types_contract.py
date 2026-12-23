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
    DeformRotateOrderEnumPlugOperator,
    DeformTypeEnumPlugOperator,
    FinTypeEnumPlugOperator as DeformableCubeFinTypeEnumPlugOperator,
    PartShapeEnumPlugOperator as DeformableCubePartShapeEnumPlugOperator,
    PartTypeEnumPlugOperator as DeformableCubePartTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_deformable_line import (
    DeformRotateOrderEnumPlugOperator as LineDeformRotateOrderEnumPlugOperator,
    DeformTypeEnumPlugOperator as LineDeformTypeEnumPlugOperator,
)
from bd_util.maya.node.operator.node.dag.shape._generated.bd_ctrl_shp_deformable_square import (
    DeformRotateOrderEnumPlugOperator as SquareDeformRotateOrderEnumPlugOperator,
    DeformTypeEnumPlugOperator as SquareDeformTypeEnumPlugOperator,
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
    shape.drawStyle.set(shape.drawStyle.FILL)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape.axisSwap, BoolPlugOperator)
    assert_type(shape.wide, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.part, BoolPlugOperator)
    assert_type(shape.partShape, CubePartShapeEnumPlugOperator)
    assert_type(shape.partType, CubePartTypeEnumPlugOperator)
    assert_type(shape.partOffset, DoubleLinearPlugOperator)
    assert_type(shape.partSize, DoublePlugOperator)
    assert_type(shape.partMainSize, DoublePlugOperator)
    assert_type(shape.partSubSize, DoublePlugOperator)
    assert_type(shape.partScaleL, DoublePlugOperator)
    assert_type(shape.partScaleW, DoublePlugOperator)
    assert_type(shape.partScaleH, DoublePlugOperator)
    shape.partShape.set(shape.partShape.ARROW2D)
    shape.partType.set(shape.partType.ATENDS)
    assert_type(paired_shape.visibility, BoolPlugOperator)
    assert_type(paired_shape.overrideEnabled, BoolPlugOperator)
    assert_type(shape.axis1, CubeAxis1EnumPlugOperator)
    assert_type(shape.axis2, CubeAxis2EnumPlugOperator)
    shape.axis1.set(shape.axis1.PLUS_X)
    shape.axis2.set(shape.axis2.PLUS_Y)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.offset1N, DoubleLinearPlugOperator)
    assert_type(shape.offset2P, DoubleLinearPlugOperator)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.guideLine.get(), bool)
    shape.guideLine.set(True)
    assert_type(shape.offsetLine, BoolPlugOperator)
    shape.offsetLine.set(True)
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.finType, CubeFinTypeEnumPlugOperator)
    assert_type(shape.finOffsetH, DoubleLinearPlugOperator)
    assert_type(shape.finScaleW, DoublePlugOperator)
    assert_type(shape.fin.get(), bool)
    assert_type(shape.finOffsetH.get(), float)
    assert_type(shape.finScaleW.get(), float)
    shape.fin.set(True)
    shape.finType.set(CubeFinTypeEnumPlugOperator.TAPERED)
    shape.finOffsetH.set(0.75)
    shape.finScaleW.set(-1.5)
    assert_type(shape.scale1P.get(), bdu.Double2)
    assert_type(
        shape.scale1P.scale1P2,
        DoublePlugOperator,
    )
    assert_type(shape.scale1P2, DoublePlugOperator)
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
    shape.offset1N.set(0.25)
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
    shape.drawStyle.set(shape.drawStyle.FILL)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape.axisSwap, BoolPlugOperator)
    assert_type(shape.wide, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.part, BoolPlugOperator)
    assert_type(shape.partShape, DeformableCubePartShapeEnumPlugOperator)
    assert_type(shape.partType, DeformableCubePartTypeEnumPlugOperator)
    assert_type(shape.partOffset, DoubleLinearPlugOperator)
    shape.partShape.set(shape.partShape.CUBE)
    shape.partType.set(shape.partType.ATEND)
    assert_type(shape.deformMatrix, DataMatrixPlugOperator)
    assert_type(shape.deformType, DeformTypeEnumPlugOperator)
    assert_type(shape.deformType.get(), int)
    shape.deformType.set(shape.deformType.MATRIX)
    shape.deformType.set(shape.deformType.SCALE)
    shape.deformType.set(shape.deformType.QUAT)
    shape.deformType.set(shape.deformType.ROTATE)
    assert_type(shape.deformScale.get(), bdu.Double3)
    assert_type(shape.deformScaleX, DoublePlugOperator)
    assert_type(shape.deformScale.deformScaleY, DoublePlugOperator)
    assert_type(shape.deformScale.deformScaleZ, DoublePlugOperator)
    shape.deformScale.set(bdu.Double3(-2.0, 0.0, 0.5))
    assert_type(shape.deformQuat.get(), bdu.Quat)
    assert_type(shape.deformQuatX, DoublePlugOperator)
    assert_type(shape.deformQuat.deformQuatW, DoublePlugOperator)
    shape.deformQuat.set(bdu.Quat(0.0, 0.0, 1.0, 1.0))
    assert_type(shape.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.deformRotateX, DoubleAnglePlugOperator)
    assert_type(shape.deformRotate.deformRotateZ, DoubleAnglePlugOperator)
    shape.deformRotate.set(bdu.DoubleAngle3(0.0, 0.0, 90.0))
    assert_type(shape.deformRotateOrder, DeformRotateOrderEnumPlugOperator)
    shape.deformRotateOrder.set(shape.deformRotateOrder.ZYX)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.guideLine.get(), bool)
    shape.guideLine.set(True)
    assert_type(shape.offsetLine, BoolPlugOperator)
    shape.offsetLine.set(True)
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.finType, DeformableCubeFinTypeEnumPlugOperator)
    assert_type(shape.finOffsetH, DoubleLinearPlugOperator)
    assert_type(shape.finScaleW, DoublePlugOperator)
    assert_type(shape.fin.get(), bool)
    assert_type(shape.finOffsetH.get(), float)
    assert_type(shape.finScaleW.get(), float)
    shape.fin.set(True)
    shape.finType.set(DeformableCubeFinTypeEnumPlugOperator.TAPERED)
    shape.finOffsetH.set(0.75)
    shape.finScaleW.set(-1.5)
    assert_type(shape.scale3N.get(), bdu.Double2)
    assert_type(shape.scale3N.scale3N2, DoublePlugOperator)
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
    shape.axis1.set(shape.axis1.PLUS_X)
    shape.axis2.set(shape.axis2.PLUS_Y)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCube("deformableCubeShape"),
        bdu.node_types.BdCtrlShpDeformableCube,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpDeformableCube)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpDeformableCube)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpDeformableCube)
    assert_type(shape, bdu.node_types.maya2025_plus.BdCtrlShpDeformableCube)


def color_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_ColorCube()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpColorCube)
    assert_type(shape.bodyTmp, BoolPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape.drawStyle.get(), int)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.axisOffset.axisOffset1, DoubleLinearPlugOperator)
    assert_type(shape.axisScale.axisScale1, DoublePlugOperator)
    assert_type(shape.geoScale.geoScaleX, DoublePlugOperator)
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    shape.partType.set(shape.partType.ATENDS)
    shape.drawStyle.set(shape.drawStyle.FILL)
    deformable = bd_nodes.create.bdCtrlShp_DeformableColorCube(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableColorCube)
    assert_type(deformable.drawOnTop, BoolPlugOperator)
    assert_type(deformable.transparency, FloatPlugOperator)
    assert_type(deformable.drawWidth, FloatPlugOperator)
    assert_type(deformable.scale1P.scale1P2, DoublePlugOperator)
    assert_type(deformable.guideLine, BoolPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformScaleX, DoublePlugOperator)
    assert_type(deformable.deformScale.deformScaleY, DoublePlugOperator)
    assert_type(deformable.deformScale.deformScaleZ, DoublePlugOperator)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableColorCube("colorCubeShape"),
        bdu.node_types.BdCtrlShpDeformableColorCube,
    )


def color_corner_cube_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_ColorCornerCube()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpColorCornerCube)
    assert_type(shape.cornerWidth, DoubleLinearPlugOperator)
    deformable = bd_nodes.create.bdCtrlShp_DeformableColorCornerCube(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableColorCornerCube)
    assert_type(deformable.cornerWidth, DoubleLinearPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableColorCornerCube("cornerShape"),
        bdu.node_types.BdCtrlShpDeformableColorCornerCube,
    )


def color_cross_line_3axis_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_ColorCrossLine3Axis()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpColorCrossLine3Axis)
    assert_type(shape.offset2P, DoubleLinearPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.geoScale.get(), bdu.Double3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableColorCrossLine3Axis(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableColorCrossLine3Axis
    )
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableColorCrossLine3Axis(
            "colorCrossShape"
        ),
        bdu.node_types.BdCtrlShpDeformableColorCrossLine3Axis,
    )


def color_sphere_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_ColorSphere()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpColorSphere)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.geoScale.get(), bdu.Double3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableColorSphere(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableColorSphere)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableColorSphere("colorSphereShape"),
        bdu.node_types.BdCtrlShpDeformableColorSphere,
    )


def circle_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Circle()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCircle)
    assert_type(shape.offset2, DoubleLinearPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCircle(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCircle)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCircle("circleShape"),
        bdu.node_types.BdCtrlShpDeformableCircle,
    )


def sphere_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Sphere()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpSphere)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.scale1P2, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableSphere(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableSphere)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableSphere("sphereShape"),
        bdu.node_types.BdCtrlShpDeformableSphere,
    )


def octahedron_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Octahedron()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpOctahedron)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.scale1P2, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableOctahedron(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableOctahedron)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableOctahedron("octahedronShape"),
        bdu.node_types.BdCtrlShpDeformableOctahedron,
    )


def square_arrow_axial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_SquareArrowAxial()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpSquareArrowAxial)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.scale1P2, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableSquareArrowAxial(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableSquareArrowAxial)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableSquareArrowAxial(
            "squareArrowAxialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableSquareArrowAxial,
    )


def diamond_arrow_axial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_DiamondArrowAxial()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpDiamondArrowAxial)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableDiamondArrowAxial(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableDiamondArrowAxial
    )
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableDiamondArrowAxial(
            "diamondArrowAxialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableDiamondArrowAxial,
    )


def circle_arrow_axial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_CircleArrowAxial()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCircleArrowAxial)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCircleArrowAxial(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCircleArrowAxial)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCircleArrowAxial(
            "circleArrowAxialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableCircleArrowAxial,
    )


def arrow_spatial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_ArrowSpatial()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpArrowSpatial)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableArrowSpatial(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableArrowSpatial)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableArrowSpatial(
            "arrowSpatialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableArrowSpatial,
    )


def square_arrow_spatial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_SquareArrowSpatial()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpSquareArrowSpatial)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableSquareArrowSpatial(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableSquareArrowSpatial
    )
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableSquareArrowSpatial(
            "squareArrowSpatialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableSquareArrowSpatial,
    )


def diamond_arrow_spatial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_DiamondArrowSpatial()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpDiamondArrowSpatial)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableDiamondArrowSpatial(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableDiamondArrowSpatial
    )
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableDiamondArrowSpatial(
            "diamondArrowSpatialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableDiamondArrowSpatial,
    )


def circle_arrow_spatial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_CircleArrowSpatial()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCircleArrowSpatial)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCircleArrowSpatial(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableCircleArrowSpatial
    )
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCircleArrowSpatial(
            "circleArrowSpatialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableCircleArrowSpatial,
    )


def cylinder_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Cylinder()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCylinder)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.scale1P2, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCylinder(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCylinder)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCylinder("cylinderShape"),
        bdu.node_types.BdCtrlShpDeformableCylinder,
    )


def capsule_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Capsule()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCapsule)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.scale1P2, DoublePlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCapsule(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCapsule)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCapsule("capsuleShape"),
        bdu.node_types.BdCtrlShpDeformableCapsule,
    )


def cross_arc_radial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_CrossArcRadial()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCrossArcRadial)
    assert_type(shape.arcAngle, DoubleAnglePlugOperator)
    assert_type(shape.offset2, DoubleLinearPlugOperator)
    shape.partType.set(shape.partType.ATAPEX)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCrossArcRadial(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCrossArcRadial)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCrossArcRadial(
            "crossArcRadialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableCrossArcRadial,
    )


def cross_arc_axial_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_CrossArcAxial()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCrossArcAxial)
    assert_type(shape.arcAngle, DoubleAnglePlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    shape.partType.set(shape.partType.ATAPEX)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCrossArcAxial(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCrossArcAxial)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCrossArcAxial(
            "crossArcAxialShape"
        ),
        bdu.node_types.BdCtrlShpDeformableCrossArcAxial,
    )


def arrow_planar_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_ArrowPlanar()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpArrowPlanar)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    deformable = bd_nodes.create.bdCtrlShp_DeformableArrowPlanar(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableArrowPlanar)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableArrowPlanar("arrowPlanarShape"),
        bdu.node_types.BdCtrlShpDeformableArrowPlanar,
    )


def square_arrow_planar_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_SquareArrowPlanar()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpSquareArrowPlanar)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    deformable = bd_nodes.create.bdCtrlShp_DeformableSquareArrowPlanar(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableSquareArrowPlanar
    )
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableSquareArrowPlanar(
            "squareArrowPlanarShape"
        ),
        bdu.node_types.BdCtrlShpDeformableSquareArrowPlanar,
    )


def diamond_arrow_planar_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_DiamondArrowPlanar()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpDiamondArrowPlanar)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    deformable = bd_nodes.create.bdCtrlShp_DeformableDiamondArrowPlanar(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableDiamondArrowPlanar
    )
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableDiamondArrowPlanar(
            "diamondArrowPlanarShape"
        ),
        bdu.node_types.BdCtrlShpDeformableDiamondArrowPlanar,
    )


def circle_arrow_planar_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_CircleArrowPlanar()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCircleArrowPlanar)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCircleArrowPlanar(
        parent=transform
    )
    assert_type(
        deformable, bdu.node_types.BdCtrlShpDeformableCircleArrowPlanar
    )
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCircleArrowPlanar(
            "circleArrowPlanarShape"
        ),
        bdu.node_types.BdCtrlShpDeformableCircleArrowPlanar,
    )


def diamond_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Diamond()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpDiamond)
    assert_type(shape.offset2, DoubleLinearPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableDiamond(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableDiamond)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableDiamond("diamondShape"),
        bdu.node_types.BdCtrlShpDeformableDiamond,
    )


def gear_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Gear()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpGear)
    assert_type(shape.offset2, DoubleLinearPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.finTmp, BoolPlugOperator)
    deformable = bd_nodes.create.bdCtrlShp_DeformableGear(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableGear)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableGear("gearShape"),
        bdu.node_types.BdCtrlShpDeformableGear,
    )


def triangle_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Triangle()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpTriangle)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.geoRotate.get(), bdu.DoubleAngle3)
    deformable = bd_nodes.create.bdCtrlShp_DeformableTriangle(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableTriangle)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableTriangle("triangleShape"),
        bdu.node_types.BdCtrlShpDeformableTriangle,
    )


def line_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, line = bd_nodes.create.with_transform.bdCtrlShp_Line()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(line, bdu.node_types.BdCtrlShpLine)
    assert_type(line.rateTmp, DoublePlugOperator)
    assert_type(line.visibility, BoolPlugOperator)
    assert_type(line.offset1P, DoubleLinearPlugOperator)
    assert_type(line.offset1N, DoubleLinearPlugOperator)
    assert_type(line.geoOffset.get(), bdu.DoubleLinear3)
    assert_type(line.axisRotate2, DoubleAnglePlugOperator)
    assert_type(line.fin, BoolPlugOperator)
    line.partType.set(line.partType.ATENDS)
    assert_type(line.drawOnTop, BoolPlugOperator)
    assert_type(line.drawStyle.get(), int)
    line.drawStyle.set(line.drawStyle.FILL)
    deformable = bd_nodes.create.bdCtrlShp_DeformableLine(parent=transform)
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableLine)
    assert_type(deformable.visibility, BoolPlugOperator)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable.deformType, LineDeformTypeEnumPlugOperator)
    deformable.deformType.set(deformable.deformType.QUAT)
    assert_type(deformable.deformScale.get(), bdu.Double3)
    assert_type(deformable.deformScaleY, DoublePlugOperator)
    assert_type(deformable.deformQuat.get(), bdu.Quat)
    assert_type(deformable.deformQuat.deformQuatW, DoublePlugOperator)
    assert_type(deformable.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(deformable.deformRotateZ, DoubleAnglePlugOperator)
    assert_type(
        deformable.deformRotateOrder, LineDeformRotateOrderEnumPlugOperator
    )
    deformable.deformRotateOrder.set(deformable.deformRotateOrder.ZYX)
    assert_type(deformable.wideWidth, DoubleLinearPlugOperator)
    assert_type(deformable.offsetLine, BoolPlugOperator)
    assert_type(deformable.transparency, FloatPlugOperator)
    assert_type(deformable.drawWidth, FloatPlugOperator)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableLine("lineShape"),
        bdu.node_types.BdCtrlShpDeformableLine,
    )


def cross_line_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_CrossLine()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCrossLine)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.rateTmp, DoublePlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    assert_type(shape.geoScaleX, DoublePlugOperator)
    assert_type(shape.axisScale3, DoublePlugOperator)
    shape.drawStyle.set(shape.drawStyle.FILL)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCrossLine(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCrossLine)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    deformable.deformType.set(deformable.deformType.ROTATE)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCrossLine("crossLineShape"),
        bdu.node_types.BdCtrlShpDeformableCrossLine,
    )


def cross_line3_axis_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = (
        bd_nodes.create.with_transform.bdCtrlShp_CrossLine3Axis()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpCrossLine3Axis)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.rateTmp, DoublePlugOperator)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.geoScaleX, DoublePlugOperator)
    assert_type(shape.axisScale3, DoublePlugOperator)
    shape.drawStyle.set(shape.drawStyle.FILL)
    deformable = bd_nodes.create.bdCtrlShp_DeformableCrossLine3Axis(
        parent=transform
    )
    assert_type(deformable, bdu.node_types.BdCtrlShpDeformableCrossLine3Axis)
    assert_type(deformable.deformMatrix, DataMatrixPlugOperator)
    deformable.deformType.set(deformable.deformType.ROTATE)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableCrossLine3Axis(
            "crossLine3AxisShape"
        ),
        bdu.node_types.BdCtrlShpDeformableCrossLine3Axis,
    )


def square_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, shape = bd_nodes.create.with_transform.bdCtrlShp_Square()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(shape, bdu.node_types.BdCtrlShpSquare)
    assert_type(shape.bodyTmp, BoolPlugOperator)
    assert_type(shape.rateTmp, DoublePlugOperator)
    assert_type(shape.invertTmp, BoolPlugOperator)
    assert_type(shape.partTmp, BoolPlugOperator)
    assert_type(shape.finTmp, BoolPlugOperator)
    assert_type(shape.guideTmp, BoolPlugOperator)
    assert_type(shape.offsetTmp, BoolPlugOperator)
    assert_type(shape.visibility, BoolPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    assert_type(shape.transparency, FloatPlugOperator)
    assert_type(shape.drawStyle.get(), int)
    shape.drawStyle.set(shape.drawStyle.FILL)
    assert_type(shape.drawWidth, FloatPlugOperator)
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpSquare)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpSquare)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpSquare)
    shape.axis1.set(shape.axis1.PLUS_X)
    shape.axis2.set(shape.axis2.PLUS_Y)
    assert_type(shape.offset2, DoubleLinearPlugOperator)
    assert_type(shape.scale1P3, DoublePlugOperator)
    assert_type(shape.scale3N1, DoublePlugOperator)
    assert_type(shape.axisScale1, DoublePlugOperator)
    assert_type(shape.axisScale.axisScale3, DoublePlugOperator)
    assert_type(shape.fin, BoolPlugOperator)
    assert_type(shape.partSize, DoublePlugOperator)
    shape.partType.set(shape.partType.ATEND)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.offsetLine, BoolPlugOperator)
    assert_type(shape.geoOffset.get(), bdu.DoubleLinear3)
    assert_type(shape.axisRotate.get(), bdu.DoubleAngle3)
    deformable_shape = bd_nodes.create.bdCtrlShp_DeformableSquare(
        parent=transform
    )
    assert_type(deformable_shape, bdu.node_types.BdCtrlShpDeformableSquare)
    assert_type(deformable_shape.bodyTmp, BoolPlugOperator)
    assert_type(deformable_shape.rateTmp, DoublePlugOperator)
    assert_type(deformable_shape.deformMatrix, DataMatrixPlugOperator)
    assert_type(deformable_shape.deformType, SquareDeformTypeEnumPlugOperator)
    deformable_shape.deformType.set(deformable_shape.deformType.ROTATE)
    assert_type(deformable_shape.deformScale.get(), bdu.Double3)
    assert_type(deformable_shape.deformScale.deformScaleY, DoublePlugOperator)
    assert_type(deformable_shape.deformQuat.get(), bdu.Quat)
    assert_type(deformable_shape.deformQuatW, DoublePlugOperator)
    assert_type(deformable_shape.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(
        deformable_shape.deformRotate.deformRotateZ, DoubleAnglePlugOperator
    )
    assert_type(
        deformable_shape.deformRotateOrder,
        SquareDeformRotateOrderEnumPlugOperator,
    )
    deformable_shape.deformRotateOrder.set(
        deformable_shape.deformRotateOrder.ZYX
    )
    assert_type(deformable_shape.drawOnTop, BoolPlugOperator)
    assert_type(deformable_shape.transparency, FloatPlugOperator)
    deformable_shape.drawStyle.set(deformable_shape.drawStyle.LINE)
    assert_type(deformable_shape.drawWidth, FloatPlugOperator)
    assert_type(deformable_shape.offset2, DoubleLinearPlugOperator)
    assert_type(deformable_shape.axisScale.get(), bdu.Double3)
    deformable_shape.partType.set(deformable_shape.partType.ATENDS)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableSquare("squareShape"),
        bdu.node_types.BdCtrlShpDeformableSquare,
    )


def arc_public_node_contract() -> None:
    bd_nodes = bdu.Nodes()
    transform, radial = bd_nodes.create.with_transform.bdCtrlShp_ArcRadial()
    assert_type(transform, bdu.node_types.Transform)
    assert_type(radial, bdu.node_types.BdCtrlShpArcRadial)
    assert_type(radial.partTmp, BoolPlugOperator)
    assert_type(radial.arcAngle, DoubleAnglePlugOperator)
    assert_type(radial.scale1P3, DoublePlugOperator)
    radial.partType.set(radial.partType.ATAPEX)
    axial = bd_nodes.create.bdCtrlShp_DeformableArcAxial(parent=transform)
    assert_type(axial, bdu.node_types.BdCtrlShpDeformableArcAxial)
    assert_type(axial.offsetTmp, BoolPlugOperator)
    assert_type(axial.deformMatrix, DataMatrixPlugOperator)
    assert_type(axial.deformQuat.get(), bdu.Quat)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableArcRadial("radialShape"),
        bdu.node_types.BdCtrlShpDeformableArcRadial,
    )
    assert_type(
        bd_nodes.existing.bdCtrlShp_ArcAxial("axialShape"),
        bdu.node_types.BdCtrlShpArcAxial,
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
    assert_type(shape.axis1, FocusAxis1EnumPlugOperator)
    assert_type(shape.axis2, FocusAxis2EnumPlugOperator)
    shape.axis1.set(shape.axis1.MINUS_Z)
    shape.axis2.set(shape.axis2.PLUS_Y)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.offset1N, DoubleLinearPlugOperator)
    assert_type(shape.offset2P, DoubleLinearPlugOperator)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    assert_type(
        bd_nodes.existing.bdCtrlShp_FocusBoundingBox("focusShape"),
        bdu.node_types.BdCtrlShpFocusBoundingBox,
    )
    assert_type(shape, bdu.node_types.maya2025.BdCtrlShpFocusBoundingBox)
    assert_type(shape, bdu.node_types.maya2026.BdCtrlShpFocusBoundingBox)
    assert_type(shape, bdu.node_types.maya2027.BdCtrlShpFocusBoundingBox)


def deformable_focus_bounding_box_public_node_contract() -> None:
    """変形版フォーカスの生成、取得と変形入力の補完型を確認する。"""
    bd_nodes = bdu.Nodes()
    transform, paired_shape = (
        bd_nodes.create.with_transform.bdCtrlShp_DeformableFocusBoundingBox()
    )
    assert_type(transform, bdu.node_types.Transform)
    assert_type(
        paired_shape, bdu.node_types.BdCtrlShpDeformableFocusBoundingBox
    )
    shape = bd_nodes.create.bdCtrlShp_DeformableFocusBoundingBox(
        parent=transform
    )
    assert_type(shape, bdu.node_types.BdCtrlShpDeformableFocusBoundingBox)
    assert_type(
        bd_nodes.existing.bdCtrlShp_DeformableFocusBoundingBox("focusShape"),
        bdu.node_types.BdCtrlShpDeformableFocusBoundingBox,
    )
    assert_type(
        shape, bdu.node_types.maya2025.BdCtrlShpDeformableFocusBoundingBox
    )
    assert_type(
        shape, bdu.node_types.maya2026.BdCtrlShpDeformableFocusBoundingBox
    )
    assert_type(
        shape, bdu.node_types.maya2027.BdCtrlShpDeformableFocusBoundingBox
    )

    # 通常版と共通の範囲設定と、変形入力の親・子属性を確認する
    assert_type(shape.showShape, BoolPlugOperator)
    shape.axis1.set(shape.axis1.MINUS_Z)
    shape.axis2.set(shape.axis2.PLUS_Y)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    shape.deformType.set(shape.deformType.ROTATE)
    assert_type(shape.deformMatrix, DataMatrixPlugOperator)
    assert_type(shape.deformScale.get(), bdu.Double3)
    assert_type(shape.deformScale.deformScaleY, DoublePlugOperator)
    assert_type(shape.deformQuat.get(), bdu.Quat)
    assert_type(shape.deformQuatW, DoublePlugOperator)
    assert_type(shape.deformRotate.get(), bdu.DoubleAngle3)
    assert_type(shape.deformRotate.deformRotateZ, DoubleAnglePlugOperator)
    shape.deformRotateOrder.set(shape.deformRotateOrder.ZYX)


def gallery_face_scale_compound_contract() -> None:
    _, shape = bdu.Nodes().create.with_transform.bdCtrlShp_Gallery()
    assert_type(
        shape.scale1P,
        Scale1PPlugOperator,
    )
    assert_type(shape.scale1P.get(), bdu.Double2)
    shape.scale1P.set(0.5, 1.5)
    shape.scale1P.set((1.0, 1.0))
    assert_type(
        shape.scale1P.scale1P2,
        DoublePlugOperator,
    )
    shape.scale1P.scale1P2.set(1.25)
    assert_type(
        shape.scale1P.scale1P3,
        DoublePlugOperator,
    )
    shape.scale1P.scale1P3.set(1.25)
    assert_type(
        shape.scale1N,
        Scale1NPlugOperator,
    )
    assert_type(shape.scale1N.get(), bdu.Double2)
    shape.scale1N.set(0.5, 1.5)
    shape.scale1N.set((1.0, 1.0))
    assert_type(
        shape.scale1N.scale1N2,
        DoublePlugOperator,
    )
    shape.scale1N.scale1N2.set(1.25)
    assert_type(
        shape.scale1N.scale1N3,
        DoublePlugOperator,
    )
    shape.scale1N.scale1N3.set(1.25)
    assert_type(
        shape.scale2P,
        Scale2PPlugOperator,
    )
    assert_type(shape.scale2P.get(), bdu.Double2)
    shape.scale2P.set(0.5, 1.5)
    shape.scale2P.set((1.0, 1.0))
    assert_type(
        shape.scale2P.scale2P1,
        DoublePlugOperator,
    )
    shape.scale2P.scale2P1.set(1.25)
    assert_type(
        shape.scale2P.scale2P3,
        DoublePlugOperator,
    )
    shape.scale2P.scale2P3.set(1.25)
    assert_type(
        shape.scale2N,
        Scale2NPlugOperator,
    )
    assert_type(shape.scale2N.get(), bdu.Double2)
    shape.scale2N.set(0.5, 1.5)
    shape.scale2N.set((1.0, 1.0))
    assert_type(
        shape.scale2N.scale2N1,
        DoublePlugOperator,
    )
    shape.scale2N.scale2N1.set(1.25)
    assert_type(
        shape.scale2N.scale2N3,
        DoublePlugOperator,
    )
    shape.scale2N.scale2N3.set(1.25)
    assert_type(
        shape.scale3P,
        Scale3PPlugOperator,
    )
    assert_type(shape.scale3P.get(), bdu.Double2)
    shape.scale3P.set(0.5, 1.5)
    shape.scale3P.set((1.0, 1.0))
    assert_type(
        shape.scale3P.scale3P1,
        DoublePlugOperator,
    )
    shape.scale3P.scale3P1.set(1.25)
    assert_type(
        shape.scale3P.scale3P2,
        DoublePlugOperator,
    )
    shape.scale3P.scale3P2.set(1.25)
    assert_type(
        shape.scale3N,
        Scale3NPlugOperator,
    )
    assert_type(shape.scale3N.get(), bdu.Double2)
    shape.scale3N.set(0.5, 1.5)
    shape.scale3N.set((1.0, 1.0))
    assert_type(
        shape.scale3N.scale3N1,
        DoublePlugOperator,
    )
    shape.scale3N.scale3N1.set(1.25)
    assert_type(
        shape.scale3N.scale3N2,
        DoublePlugOperator,
    )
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
    assert_type(shape.wide, BoolPlugOperator)
    assert_type(shape.templateLine, BoolPlugOperator)
    assert_type(shape.templateLineRate, DoublePlugOperator)
    assert_type(shape.templateFill, BoolPlugOperator)
    assert_type(shape.templateLineInvert, BoolPlugOperator)
    assert_type(shape.partTemplate, BoolPlugOperator)
    assert_type(shape.finTemplate, BoolPlugOperator)
    shape.templateLineInvert.set(True)
    shape.templateLineInvert.set(False)
    shape.partTemplate.set(True)
    shape.partTemplate.set(False)
    shape.finTemplate.set(True)
    shape.finTemplate.set(False)
    shape.axisSwap.set(True)
    shape.axisSwap.set(False)
    shape.wide.set(True)
    shape.wide.set(False)
    shape.templateLine.set(True)
    shape.templateLine.set(False)
    shape.templateLineRate.set(0.35)
    shape.templateLineRate.set(0.7)
    shape.templateFill.set(True)
    shape.templateFill.set(False)
    assert_type(shape.guideLine, BoolPlugOperator)
    assert_type(shape.guideLineTemplate, BoolPlugOperator)
    shape.guideLine.set(True)
    shape.guideLine.set(False)
    shape.guideLineTemplate.set(True)
    shape.guideLineTemplate.set(False)
    assert_type(shape.finType, FinTypeEnumPlugOperator)
    shape.fin.set(True)
    shape.finType.set(FinTypeEnumPlugOperator.TAPERED)
    shape.finType.set(FinTypeEnumPlugOperator.STANDARD)
    assert_type(shape.axis1, Axis1EnumPlugOperator)
    assert_type(shape.axis2, Axis2EnumPlugOperator)
    assert_type(shape.transformMatrix, DataMatrixPlugOperator)
    assert_type(shape.offset1N, DoubleLinearPlugOperator)
    assert_type(shape.offset1P, DoubleLinearPlugOperator)
    assert_type(shape.offset2N, DoubleLinearPlugOperator)
    assert_type(shape.offset2P, DoubleLinearPlugOperator)
    assert_type(shape.offset3N, DoubleLinearPlugOperator)
    assert_type(shape.offset3P, DoubleLinearPlugOperator)
    assert_type(shape.scale1P2, DoublePlugOperator)
    assert_type(shape.scale1P3, DoublePlugOperator)
    assert_type(shape.scale1N2, DoublePlugOperator)
    assert_type(shape.scale1N3, DoublePlugOperator)
    assert_type(shape.scale2P1, DoublePlugOperator)
    assert_type(shape.scale2P3, DoublePlugOperator)
    assert_type(shape.scale2N1, DoublePlugOperator)
    assert_type(shape.scale2N3, DoublePlugOperator)
    assert_type(shape.scale3P1, DoublePlugOperator)
    assert_type(shape.scale3P2, DoublePlugOperator)
    assert_type(shape.scale3N1, DoublePlugOperator)
    assert_type(shape.scale3N2, DoublePlugOperator)
    shape.offset1N.set(-1.0)
    shape.offset1P.set(2.0)
    shape.offset2N.set(0.75)
    shape.offset2P.set(0.75)
    shape.offset3N.set(1.0)
    shape.offset3P.set(1.0)
    shape.scale1P2.set(0.75)
    shape.scale1P2.set(1.0)
    shape.scale1P3.set(0.75)
    shape.scale1P3.set(1.0)
    shape.scale1N2.set(0.75)
    shape.scale1N2.set(1.0)
    shape.scale1N3.set(0.75)
    shape.scale1N3.set(1.0)
    shape.scale2P1.set(0.75)
    shape.scale2P1.set(1.0)
    shape.scale2P3.set(0.75)
    shape.scale2P3.set(1.0)
    shape.scale2N1.set(0.75)
    shape.scale2N1.set(1.0)
    shape.scale2N3.set(0.75)
    shape.scale2N3.set(1.0)
    shape.scale3P1.set(0.75)
    shape.scale3P1.set(1.0)
    shape.scale3P2.set(0.75)
    shape.scale3P2.set(1.0)
    shape.scale3N1.set(0.75)
    shape.scale3N1.set(1.0)
    shape.scale3N2.set(0.75)
    shape.scale3N2.set(1.0)
    assert_type(shape.wideWidth, DoubleLinearPlugOperator)
    assert_type(shape.part, BoolPlugOperator)
    assert_type(shape.partShape, PartShapeEnumPlugOperator)
    assert_type(shape.partType, PartTypeEnumPlugOperator)
    shape.part.set(True)
    shape.part.set(False)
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
    shape.partShape.set(shape.partShape.CUBE)
    for part_type in (
        PartTypeEnumPlugOperator.ATEND,
        PartTypeEnumPlugOperator.ATENDS,
        PartTypeEnumPlugOperator.ATAPEX,
    ):
        shape.partType.set(part_type)
    shape.partType.set(shape.partType.ATENDS)
    shape.wideWidth.set(0.075)
    assert_type(shape.partOffset, DoubleLinearPlugOperator)
    assert_type(shape.arcAngle, DoubleAnglePlugOperator)
    assert_type(shape.finOffsetH, DoubleLinearPlugOperator)
    assert_type(shape.finScaleW, DoublePlugOperator)
    shape.finOffsetH.set(1.25)
    shape.finScaleW.set(0.75)
    assert_type(shape.partSize, DoublePlugOperator)
    assert_type(shape.partMainSize, DoublePlugOperator)
    assert_type(shape.partSubSize, DoublePlugOperator)
    assert_type(shape.partScaleL, DoublePlugOperator)
    assert_type(shape.partScaleW, DoublePlugOperator)
    assert_type(shape.partScaleH, DoublePlugOperator)
    shape.partOffset.set(0.1)
    shape.arcAngle.set(240)
    shape.arcAngle.set(180)
    shape.finOffsetH.set(0.75)
    shape.partSize.set(2.0)
    shape.partMainSize.set(1.5)
    shape.partSubSize.set(0.75)
    shape.partMainSize.set(1.0)
    shape.partSubSize.set(0.5)
    shape.partScaleL.set(2.0)
    shape.partScaleW.set(3.0)
    shape.partScaleH.set(0.5)
    shape.partScaleH.set(1.0)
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
    assert_type(shape.fill, BoolPlugOperator)
    shape.fill.set(True)
    assert_type(shape.fillTransparency, FloatPlugOperator)
    assert_type(shape.drawOnTop, BoolPlugOperator)
    shape.drawWidth.set(2.5)
    shape.lineTransparency.set(0.375)
    shape.fillTransparency.set(0.25)
    shape.drawOnTop.set(True)
