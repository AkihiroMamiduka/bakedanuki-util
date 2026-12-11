# coding: utf-8
from .._core import Shape
from .....attr.define.node_attr.bd_ctrl_shp_deformable_diamond_arrow_spatial import (
    AxisOffsetField,
    AxisRotateField,
    AxisScaleField,
    CompInstObjGroupsField,
    ComponentTagsField,
    DeformQuatField,
    DeformRotateField,
    DeformScaleField,
    GeoOffsetField,
    GeoRotateField,
    GeoScaleField,
    LocalPositionField,
    LocalScaleField,
    Scale1NField,
    Scale1PField,
    Scale2NField,
    Scale2PField,
    Scale3NField,
    Scale3PField,
    WorldPositionField,
)
from .....attr.define.std.at.scalar.enum import (
    EnumAttrOperator,
    EnumPlugOperator,
    EnumField,
)
from .....attr.define.std.at.message import MessageField
from .....attr.define.std.at.scalar.numeric.bool import BoolField
from .....attr.define.std.at.scalar.numeric.range.double import DoubleField
from .....attr.define.std.at.scalar.numeric.range.float import FloatField
from .....attr.define.std.at.scalar.numeric.range.long import LongField
from .....attr.define.std.at.scalar.numeric.range.short import ShortField
from .....attr.define.std.at.scalar.unit.range.double_linear import (
    DoubleLinearField,
)
from .....attr.define.std.dt.matrix import DataMatrixField


class DeformTypeEnumPlugOperator(
    EnumPlugOperator["DeformTypeEnumAttrOperator"]
):
    __slots__ = ()

    MATRIX = 0
    SCALE = 1
    QUAT = 2
    ROTATE = 3


class DeformTypeEnumAttrOperator(EnumAttrOperator[DeformTypeEnumPlugOperator]):
    __slots__ = ()

    MATRIX = 0
    SCALE = 1
    QUAT = 2
    ROTATE = 3

    NAME_MAP = {
        MATRIX: "Matrix",
        SCALE: "Scale",
        QUAT: "Quat",
        ROTATE: "Rotate",
    }


class DeformTypeEnumField(
    EnumField[DeformTypeEnumAttrOperator, DeformTypeEnumPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = DeformTypeEnumAttrOperator
    PLUG_CLS = DeformTypeEnumPlugOperator


class Axis1EnumPlugOperator(EnumPlugOperator["Axis1EnumAttrOperator"]):
    __slots__ = ()

    PLUS_X = 0
    MINUS_X = 1
    PLUS_Y = 2
    MINUS_Y = 3
    PLUS_Z = 4
    MINUS_Z = 5


class Axis1EnumAttrOperator(EnumAttrOperator[Axis1EnumPlugOperator]):
    __slots__ = ()

    PLUS_X = 0
    MINUS_X = 1
    PLUS_Y = 2
    MINUS_Y = 3
    PLUS_Z = 4
    MINUS_Z = 5

    NAME_MAP = {
        PLUS_X: "+X",
        MINUS_X: "-X",
        PLUS_Y: "+Y",
        MINUS_Y: "-Y",
        PLUS_Z: "+Z",
        MINUS_Z: "-Z",
    }


class Axis1EnumField(EnumField[Axis1EnumAttrOperator, Axis1EnumPlugOperator]):
    __slots__ = ()

    ATTR_CLS = Axis1EnumAttrOperator
    PLUG_CLS = Axis1EnumPlugOperator


class Axis2EnumPlugOperator(EnumPlugOperator["Axis2EnumAttrOperator"]):
    __slots__ = ()

    PLUS_X = 0
    MINUS_X = 1
    PLUS_Y = 2
    MINUS_Y = 3
    PLUS_Z = 4
    MINUS_Z = 5


class Axis2EnumAttrOperator(EnumAttrOperator[Axis2EnumPlugOperator]):
    __slots__ = ()

    PLUS_X = 0
    MINUS_X = 1
    PLUS_Y = 2
    MINUS_Y = 3
    PLUS_Z = 4
    MINUS_Z = 5

    NAME_MAP = {
        PLUS_X: "+X",
        MINUS_X: "-X",
        PLUS_Y: "+Y",
        MINUS_Y: "-Y",
        PLUS_Z: "+Z",
        MINUS_Z: "-Z",
    }


class Axis2EnumField(EnumField[Axis2EnumAttrOperator, Axis2EnumPlugOperator]):
    __slots__ = ()

    ATTR_CLS = Axis2EnumAttrOperator
    PLUG_CLS = Axis2EnumPlugOperator


class FinTypeEnumPlugOperator(EnumPlugOperator["FinTypeEnumAttrOperator"]):
    __slots__ = ()

    STANDARD = 0
    TAPERED = 1


class FinTypeEnumAttrOperator(EnumAttrOperator[FinTypeEnumPlugOperator]):
    __slots__ = ()

    STANDARD = 0
    TAPERED = 1

    NAME_MAP = {
        STANDARD: "Standard",
        TAPERED: "Tapered",
    }


class FinTypeEnumField(
    EnumField[FinTypeEnumAttrOperator, FinTypeEnumPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = FinTypeEnumAttrOperator
    PLUG_CLS = FinTypeEnumPlugOperator


class PartShapeEnumPlugOperator(EnumPlugOperator["PartShapeEnumAttrOperator"]):
    __slots__ = ()

    ARROW2D = 0
    ARROW3D = 1
    TRIANGLE = 2
    SQUARE = 3
    DIAMOND = 4
    CIRCLE = 5
    CUBE = 6
    OCTAHEDRON = 7
    SPHERE = 8
    PYRAMID = 9
    CONE = 10


class PartShapeEnumAttrOperator(EnumAttrOperator[PartShapeEnumPlugOperator]):
    __slots__ = ()

    ARROW2D = 0
    ARROW3D = 1
    TRIANGLE = 2
    SQUARE = 3
    DIAMOND = 4
    CIRCLE = 5
    CUBE = 6
    OCTAHEDRON = 7
    SPHERE = 8
    PYRAMID = 9
    CONE = 10

    NAME_MAP = {
        ARROW2D: "Arrow2D",
        ARROW3D: "Arrow3D",
        TRIANGLE: "Triangle",
        SQUARE: "Square",
        DIAMOND: "Diamond",
        CIRCLE: "Circle",
        CUBE: "Cube",
        OCTAHEDRON: "Octahedron",
        SPHERE: "Sphere",
        PYRAMID: "Pyramid",
        CONE: "Cone",
    }


class PartShapeEnumField(
    EnumField[PartShapeEnumAttrOperator, PartShapeEnumPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = PartShapeEnumAttrOperator
    PLUG_CLS = PartShapeEnumPlugOperator


class PartTypeEnumPlugOperator(EnumPlugOperator["PartTypeEnumAttrOperator"]):
    __slots__ = ()

    ATEND = 0
    ATENDS = 1


class PartTypeEnumAttrOperator(EnumAttrOperator[PartTypeEnumPlugOperator]):
    __slots__ = ()

    ATEND = 0
    ATENDS = 1

    NAME_MAP = {
        ATEND: "AtEnd",
        ATENDS: "AtEnds",
    }


class PartTypeEnumField(
    EnumField[PartTypeEnumAttrOperator, PartTypeEnumPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = PartTypeEnumAttrOperator
    PLUG_CLS = PartTypeEnumPlugOperator


class DrawStyleEnumPlugOperator(EnumPlugOperator["DrawStyleEnumAttrOperator"]):
    __slots__ = ()

    LINE = 0
    FILL = 1


class DrawStyleEnumAttrOperator(EnumAttrOperator[DrawStyleEnumPlugOperator]):
    __slots__ = ()

    LINE = 0
    FILL = 1

    NAME_MAP = {
        LINE: "Line",
        FILL: "Fill",
    }


class DrawStyleEnumField(
    EnumField[DrawStyleEnumAttrOperator, DrawStyleEnumPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = DrawStyleEnumAttrOperator
    PLUG_CLS = DrawStyleEnumPlugOperator


class DeformRotateOrderEnumPlugOperator(
    EnumPlugOperator["DeformRotateOrderEnumAttrOperator"]
):
    __slots__ = ()

    XYZ = 0
    YZX = 1
    ZXY = 2
    XZY = 3
    YXZ = 4
    ZYX = 5


class DeformRotateOrderEnumAttrOperator(
    EnumAttrOperator[DeformRotateOrderEnumPlugOperator]
):
    __slots__ = ()

    XYZ = 0
    YZX = 1
    ZXY = 2
    XZY = 3
    YXZ = 4
    ZYX = 5

    NAME_MAP = {
        XYZ: "xyz",
        YZX: "yzx",
        ZXY: "zxy",
        XZY: "xzy",
        YXZ: "yxz",
        ZYX: "zyx",
    }


class DeformRotateOrderEnumField(
    EnumField[
        DeformRotateOrderEnumAttrOperator, DeformRotateOrderEnumPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = DeformRotateOrderEnumAttrOperator
    PLUG_CLS = DeformRotateOrderEnumPlugOperator


class GeneratedBdCtrlShpDeformableDiamondArrowSpatial(Shape):
    __slots__ = ()

    NODE_TYPE = "bdCtrlShp_DeformableDiamondArrowSpatial"

    renderType = ShortField(default_value=0)
    rt = renderType

    renderVolume = BoolField(default_value=False)
    rv = renderVolume

    visibleFraction = FloatField(default_value=1.0)
    vf = visibleFraction

    hardwareFogMultiplier = FloatField(
        default_value=1.0, min_value=0.0, max_value=1.0
    )
    hfm = hardwareFogMultiplier

    motionBlur = BoolField(default_value=True)
    mb = motionBlur

    visibleInReflections = BoolField(default_value=False)
    vir = visibleInReflections

    visibleInRefractions = BoolField(default_value=False)
    vif = visibleInRefractions

    castsShadows = BoolField(default_value=True)
    csh = castsShadows

    receiveShadows = BoolField(default_value=True)
    rcsh = receiveShadows

    asBackground = BoolField(default_value=False)
    asbg = asBackground

    maxVisibilitySamplesOverride = BoolField(default_value=False)
    vbo = maxVisibilitySamplesOverride

    maxVisibilitySamples = LongField(
        default_value=1, min_value=1, max_value=32, soft_max_value=20
    )
    mvs = maxVisibilitySamples

    geometryAntialiasingOverride = BoolField(default_value=False)
    gao = geometryAntialiasingOverride

    antialiasingLevel = LongField(
        default_value=1, min_value=1, max_value=5, soft_max_value=5
    )
    gal = antialiasingLevel

    shadingSamplesOverride = BoolField(default_value=False)
    sso = shadingSamplesOverride

    shadingSamples = LongField(default_value=1, min_value=1, max_value=32)
    ssa = shadingSamples

    maxShadingSamples = LongField(
        default_value=1, min_value=1, max_value=32, soft_max_value=20
    )
    msa = maxShadingSamples

    volumeSamplesOverride = BoolField(default_value=False)
    vso = volumeSamplesOverride

    volumeSamples = LongField(default_value=1, soft_max_value=20)
    vss = volumeSamples

    depthJitter = BoolField(default_value=False)
    dej = depthJitter

    ignoreSelfShadowing = BoolField(default_value=False)
    iss = ignoreSelfShadowing

    primaryVisibility = BoolField(default_value=True)
    vis = primaryVisibility

    referenceObject = MessageField()
    rob = referenceObject

    compInstObjGroups = CompInstObjGroupsField(multi=True)
    ciog = compInstObjGroups

    componentTags = ComponentTagsField(multi=True)
    gtag = componentTags

    instMaterialAssign = MessageField(multi=True)
    imtla = instMaterialAssign

    pickTexture = MessageField()
    pte = pickTexture

    underWorldObject = BoolField(default_value=False)
    uwo = underWorldObject

    localPosition = LocalPositionField(default_value=(0.0, 0.0, 0.0))
    lp = localPosition
    localPositionX = localPosition.localPositionX
    lpx = localPositionX
    localPositionY = localPosition.localPositionY
    lpy = localPositionY
    localPositionZ = localPosition.localPositionZ
    lpz = localPositionZ

    worldPosition = WorldPositionField(
        multi=True, default_value=(0.0, 0.0, 0.0), writable=False
    )
    wp = worldPosition

    localScale = LocalScaleField(default_value=(1.0, 1.0, 1.0))
    los = localScale
    localScaleX = localScale.localScaleX
    lsx = localScaleX
    localScaleY = localScale.localScaleY
    lsy = localScaleY
    localScaleZ = localScale.localScaleZ
    lsz = localScaleZ

    deformType = DeformTypeEnumField(default_value=0)

    axis1 = Axis1EnumField(default_value=0)

    axis2 = Axis2EnumField(default_value=2)

    axisSwap = BoolField(default_value=False)

    offset1P = DoubleLinearField(default_value=0.5)

    offset1N = DoubleLinearField(default_value=0.5)

    offset2P = DoubleLinearField(default_value=0.5)

    offset2N = DoubleLinearField(default_value=0.5)

    offset3P = DoubleLinearField(default_value=0.5)

    offset3N = DoubleLinearField(default_value=0.5)

    scale1P = Scale1PField(default_value=(1.0, 1.0))
    scale1P2 = scale1P.scale1P2
    scale1P3 = scale1P.scale1P3

    scale1N = Scale1NField(default_value=(1.0, 1.0))
    scale1N2 = scale1N.scale1N2
    scale1N3 = scale1N.scale1N3

    scale2P = Scale2PField(default_value=(1.0, 1.0))
    scale2P1 = scale2P.scale2P1
    scale2P3 = scale2P.scale2P3

    scale2N = Scale2NField(default_value=(1.0, 1.0))
    scale2N1 = scale2N.scale2N1
    scale2N3 = scale2N.scale2N3

    scale3P = Scale3PField(default_value=(1.0, 1.0))
    scale3P1 = scale3P.scale3P1
    scale3P2 = scale3P.scale3P2

    scale3N = Scale3NField(default_value=(1.0, 1.0))
    scale3N1 = scale3N.scale3N1
    scale3N2 = scale3N.scale3N2

    fin = BoolField(default_value=False)

    finType = FinTypeEnumField(default_value=0)

    finOffsetH = DoubleLinearField(default_value=0.5)

    finScaleW = DoubleField(default_value=1.0)

    part = BoolField(default_value=False)

    partShape = PartShapeEnumField(default_value=0)

    partType = PartTypeEnumField(default_value=0)

    partOffset = DoubleLinearField(default_value=0.0)

    partSize = DoubleField(default_value=1.0)

    partMainSize = DoubleField(default_value=1.0)

    partSubSize = DoubleField(default_value=0.5)

    partScaleL = DoubleField(default_value=1.0)

    partScaleW = DoubleField(default_value=1.0)

    partScaleH = DoubleField(default_value=1.0)

    wide = BoolField(default_value=False)

    wideWidth = DoubleLinearField(default_value=0.05, min_value=0.0)

    guideLine = BoolField(default_value=False)

    offsetLine = BoolField(default_value=False)

    rootSize = DoubleField(default_value=1.0)

    geoOffset = GeoOffsetField(default_value=(0.0, 0.0, 0.0))
    geoOffsetX = geoOffset.geoOffsetX
    geoOffsetY = geoOffset.geoOffsetY
    geoOffsetZ = geoOffset.geoOffsetZ

    geoRotate = GeoRotateField(default_value=(0.0, 0.0, 0.0))
    geoRotateX = geoRotate.geoRotateX
    geoRotateY = geoRotate.geoRotateY
    geoRotateZ = geoRotate.geoRotateZ

    geoScale = GeoScaleField(default_value=(1.0, 1.0, 1.0))
    geoScaleX = geoScale.geoScaleX
    geoScaleY = geoScale.geoScaleY
    geoScaleZ = geoScale.geoScaleZ

    axisOffset = AxisOffsetField(default_value=(0.0, 0.0, 0.0))
    axisOffset1 = axisOffset.axisOffset1
    axisOffset2 = axisOffset.axisOffset2
    axisOffset3 = axisOffset.axisOffset3

    axisRotate = AxisRotateField(default_value=(0.0, 0.0, 0.0))
    axisRotate1 = axisRotate.axisRotate1
    axisRotate2 = axisRotate.axisRotate2
    axisRotate3 = axisRotate.axisRotate3

    axisScale = AxisScaleField(default_value=(1.0, 1.0, 1.0))
    axisScale1 = axisScale.axisScale1
    axisScale2 = axisScale.axisScale2
    axisScale3 = axisScale.axisScale3

    size = DoubleField(default_value=1.0)

    bodyTmp = BoolField(default_value=False)

    rateTmp = DoubleField(default_value=0.7, min_value=0.0, max_value=1.0)

    invertTmp = BoolField(default_value=False)

    partTmp = BoolField(default_value=False)

    finTmp = BoolField(default_value=False)

    guideTmp = BoolField(default_value=False)

    offsetTmp = BoolField(default_value=False)

    drawOnTop = BoolField(default_value=False)

    transparency = FloatField(default_value=0.0, min_value=0.0, max_value=1.0)

    drawStyle = DrawStyleEnumField(default_value=0)

    drawWidth = FloatField(default_value=1.0, min_value=1.0)

    deformMatrix = DataMatrixField()

    deformScale = DeformScaleField(default_value=(1.0, 1.0, 1.0))
    deformScaleX = deformScale.deformScaleX
    deformScaleY = deformScale.deformScaleY
    deformScaleZ = deformScale.deformScaleZ

    deformQuat = DeformQuatField(default_value=(0.0, 0.0, 0.0, 1.0))
    deformQuatX = deformQuat.deformQuatX
    deformQuatY = deformQuat.deformQuatY
    deformQuatZ = deformQuat.deformQuatZ
    deformQuatW = deformQuat.deformQuatW

    deformRotate = DeformRotateField(default_value=(0.0, 0.0, 0.0))
    deformRotateX = deformRotate.deformRotateX
    deformRotateY = deformRotate.deformRotateY
    deformRotateZ = deformRotate.deformRotateZ

    deformRotateOrder = DeformRotateOrderEnumField(default_value=0)
