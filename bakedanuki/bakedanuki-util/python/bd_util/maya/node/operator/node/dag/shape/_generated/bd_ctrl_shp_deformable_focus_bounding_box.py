# coding: utf-8
from .._core import Shape
from .....attr.define.node_attr.bd_ctrl_shp_deformable_focus_bounding_box import (
    CompInstObjGroupsField,
    ComponentTagsField,
    DeformQuatField,
    DeformRotateField,
    DeformScaleField,
    LocalPositionField,
    LocalScaleField,
    WorldPositionField,
)
from .....attr.define.std.at.scalar.enum import (
    EnumAttrOperator,
    EnumPlugOperator,
    EnumField,
)
from .....attr.define.std.at.message import MessageField
from .....attr.define.std.at.scalar.numeric.bool import BoolField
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


class GeneratedBdCtrlShpDeformableFocusBoundingBox(Shape):
    __slots__ = ()

    NODE_TYPE = "bdCtrlShp_DeformableFocusBoundingBox"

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

    showShape = BoolField(default_value=False)

    deformType = DeformTypeEnumField(default_value=0)

    axis1 = Axis1EnumField(default_value=0)

    axis2 = Axis2EnumField(default_value=2)

    offset1P = DoubleLinearField(default_value=0.5)

    offset1N = DoubleLinearField(default_value=0.5)

    offset2P = DoubleLinearField(default_value=0.5)

    offset2N = DoubleLinearField(default_value=0.5)

    offset3P = DoubleLinearField(default_value=0.5)

    offset3N = DoubleLinearField(default_value=0.5)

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
