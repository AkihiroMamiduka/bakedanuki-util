# coding: utf-8
from .._core import Shape
from .....attr.define.node_attr.bd_controller_shape import (
    AxisOffsetField,
    AxisRotateField,
    AxisScaleField,
    CompInstObjGroupsField,
    ComponentTagsField,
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
from .....attr.define.std.at.scalar.unit.range.double_angle import (
    DoubleAngleField,
)
from .....attr.define.std.at.scalar.unit.range.double_linear import (
    DoubleLinearField,
)
from .....attr.define.std.dt.matrix import DataMatrixField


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


class ShapeEnumPlugOperator(EnumPlugOperator["ShapeEnumAttrOperator"]):
    __slots__ = ()

    GEAR = 0
    COLORCROSSLINE3AXIS = 1
    COLORCUBE = 2
    COLORCORNERCUBE = 3
    COLORSPHERE = 4
    LINE = 5
    CROSSLINE = 6
    TRIANGLE = 7
    SQUARE = 8
    DIAMOND = 9
    CIRCLE = 10
    ARCRADIAL = 11
    ARCAXIAL = 12
    CROSSARCRADIAL = 13
    CROSSARCAXIAL = 14
    CROSSLINE3AXIS = 15
    CUBE = 16
    OCTAHEDRON = 17
    SPHERE = 18
    CYLINDER = 19
    CAPSULE = 20
    ARROWPLANAR = 21
    SQUAREARROWPLANAR = 22
    DIAMONDARROWPLANAR = 23
    CIRCLEARROWPLANAR = 24
    SQUAREARROWAXIAL = 25
    DIAMONDARROWAXIAL = 26
    CIRCLEARROWAXIAL = 27
    ARROWSPATIAL = 28
    SQUAREARROWSPATIAL = 29
    DIAMONDARROWSPATIAL = 30
    CIRCLEARROWSPATIAL = 31


class ShapeEnumAttrOperator(EnumAttrOperator[ShapeEnumPlugOperator]):
    __slots__ = ()

    GEAR = 0
    COLORCROSSLINE3AXIS = 1
    COLORCUBE = 2
    COLORCORNERCUBE = 3
    COLORSPHERE = 4
    LINE = 5
    CROSSLINE = 6
    TRIANGLE = 7
    SQUARE = 8
    DIAMOND = 9
    CIRCLE = 10
    ARCRADIAL = 11
    ARCAXIAL = 12
    CROSSARCRADIAL = 13
    CROSSARCAXIAL = 14
    CROSSLINE3AXIS = 15
    CUBE = 16
    OCTAHEDRON = 17
    SPHERE = 18
    CYLINDER = 19
    CAPSULE = 20
    ARROWPLANAR = 21
    SQUAREARROWPLANAR = 22
    DIAMONDARROWPLANAR = 23
    CIRCLEARROWPLANAR = 24
    SQUAREARROWAXIAL = 25
    DIAMONDARROWAXIAL = 26
    CIRCLEARROWAXIAL = 27
    ARROWSPATIAL = 28
    SQUAREARROWSPATIAL = 29
    DIAMONDARROWSPATIAL = 30
    CIRCLEARROWSPATIAL = 31

    NAME_MAP = {
        GEAR: "Gear",
        COLORCROSSLINE3AXIS: "ColorCrossLine3Axis",
        COLORCUBE: "ColorCube",
        COLORCORNERCUBE: "ColorCornerCube",
        COLORSPHERE: "ColorSphere",
        LINE: "Line",
        CROSSLINE: "CrossLine",
        TRIANGLE: "Triangle",
        SQUARE: "Square",
        DIAMOND: "Diamond",
        CIRCLE: "Circle",
        ARCRADIAL: "ArcRadial",
        ARCAXIAL: "ArcAxial",
        CROSSARCRADIAL: "CrossArcRadial",
        CROSSARCAXIAL: "CrossArcAxial",
        CROSSLINE3AXIS: "CrossLine3Axis",
        CUBE: "Cube",
        OCTAHEDRON: "Octahedron",
        SPHERE: "Sphere",
        CYLINDER: "Cylinder",
        CAPSULE: "Capsule",
        ARROWPLANAR: "ArrowPlanar",
        SQUAREARROWPLANAR: "SquareArrowPlanar",
        DIAMONDARROWPLANAR: "DiamondArrowPlanar",
        CIRCLEARROWPLANAR: "CircleArrowPlanar",
        SQUAREARROWAXIAL: "SquareArrowAxial",
        DIAMONDARROWAXIAL: "DiamondArrowAxial",
        CIRCLEARROWAXIAL: "CircleArrowAxial",
        ARROWSPATIAL: "ArrowSpatial",
        SQUAREARROWSPATIAL: "SquareArrowSpatial",
        DIAMONDARROWSPATIAL: "DiamondArrowSpatial",
        CIRCLEARROWSPATIAL: "CircleArrowSpatial",
    }


class ShapeEnumField(EnumField[ShapeEnumAttrOperator, ShapeEnumPlugOperator]):
    __slots__ = ()

    ATTR_CLS = ShapeEnumAttrOperator
    PLUG_CLS = ShapeEnumPlugOperator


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
    ATAPEX = 2


class PartTypeEnumAttrOperator(EnumAttrOperator[PartTypeEnumPlugOperator]):
    __slots__ = ()

    ATEND = 0
    ATENDS = 1
    ATAPEX = 2

    NAME_MAP = {
        ATEND: "AtEnd",
        ATENDS: "AtEnds",
        ATAPEX: "AtApex",
    }


class PartTypeEnumField(
    EnumField[PartTypeEnumAttrOperator, PartTypeEnumPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = PartTypeEnumAttrOperator
    PLUG_CLS = PartTypeEnumPlugOperator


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


class BoundsModeEnumPlugOperator(
    EnumPlugOperator["BoundsModeEnumAttrOperator"]
):
    __slots__ = ()

    SHAPE = 0
    SHAPECENTERED = 1
    CUSTOM = 2


class BoundsModeEnumAttrOperator(EnumAttrOperator[BoundsModeEnumPlugOperator]):
    __slots__ = ()

    SHAPE = 0
    SHAPECENTERED = 1
    CUSTOM = 2

    NAME_MAP = {
        SHAPE: "Shape",
        SHAPECENTERED: "ShapeCentered",
        CUSTOM: "Custom",
    }


class BoundsModeEnumField(
    EnumField[BoundsModeEnumAttrOperator, BoundsModeEnumPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = BoundsModeEnumAttrOperator
    PLUG_CLS = BoundsModeEnumPlugOperator


class GeneratedBdControllerShape(Shape):
    __slots__ = ()

    NODE_TYPE = "bdControllerShape"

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

    transformMatrix = DataMatrixField()
    tm = transformMatrix

    axis1 = Axis1EnumField(default_value=0)
    a1 = axis1

    axis2 = Axis2EnumField(default_value=2)
    a2 = axis2

    axisSwap = BoolField(default_value=False)
    asw = axisSwap

    shape = ShapeEnumField(default_value=16)
    sh = shape

    offset1P = DoubleLinearField(default_value=0.5)
    o1p = offset1P

    offset1N = DoubleLinearField(default_value=0.5)
    o1n = offset1N

    offset2P = DoubleLinearField(default_value=0.5)
    o2p = offset2P

    offset2N = DoubleLinearField(default_value=0.5)
    o2n = offset2N

    offset3P = DoubleLinearField(default_value=0.5)
    o3p = offset3P

    offset3N = DoubleLinearField(default_value=0.5)
    o3n = offset3N

    scale1P = Scale1PField(default_value=(1.0, 1.0))
    s1p = scale1P
    scale1P2 = scale1P.scale1P2
    s1p2 = scale1P2
    scale1P3 = scale1P.scale1P3
    s1p3 = scale1P3

    scale1N = Scale1NField(default_value=(1.0, 1.0))
    s1n = scale1N
    scale1N2 = scale1N.scale1N2
    s1n2 = scale1N2
    scale1N3 = scale1N.scale1N3
    s1n3 = scale1N3

    scale2P = Scale2PField(default_value=(1.0, 1.0))
    s2p = scale2P
    scale2P1 = scale2P.scale2P1
    s2p1 = scale2P1
    scale2P3 = scale2P.scale2P3
    s2p3 = scale2P3

    scale2N = Scale2NField(default_value=(1.0, 1.0))
    s2n = scale2N
    scale2N1 = scale2N.scale2N1
    s2n1 = scale2N1
    scale2N3 = scale2N.scale2N3
    s2n3 = scale2N3

    scale3P = Scale3PField(default_value=(1.0, 1.0))
    s3p = scale3P
    scale3P1 = scale3P.scale3P1
    s3p1 = scale3P1
    scale3P2 = scale3P.scale3P2
    s3p2 = scale3P2

    scale3N = Scale3NField(default_value=(1.0, 1.0))
    s3n = scale3N
    scale3N1 = scale3N.scale3N1
    s3n1 = scale3N1
    scale3N2 = scale3N.scale3N2
    s3n2 = scale3N2

    drawOnTop = BoolField(default_value=False)
    dot = drawOnTop

    drawWidth = FloatField(default_value=1.0, min_value=1.0)
    dw = drawWidth

    lineTransparency = FloatField(
        default_value=0.0, min_value=0.0, max_value=1.0
    )
    lt = lineTransparency

    fill = BoolField(default_value=False)
    fl = fill

    fillTransparency = FloatField(
        default_value=0.0, min_value=0.0, max_value=1.0
    )
    ftp = fillTransparency

    wide = BoolField(default_value=False)
    wd = wide

    wideWidth = DoubleLinearField(default_value=0.05, min_value=0.0)
    ww = wideWidth

    arcAngle = DoubleAngleField(
        default_value=180.0, min_value=0.0, max_value=360.0
    )
    aa = arcAngle

    templateLine = BoolField(default_value=False)
    tl = templateLine

    templateLineRate = DoubleField(
        default_value=0.7, min_value=0.0, max_value=1.0
    )
    tlr = templateLineRate

    templateLineInvert = BoolField(default_value=False)
    tli = templateLineInvert

    templateFill = BoolField(default_value=False)
    tf = templateFill

    partTemplate = BoolField(default_value=False)
    ptpl = partTemplate

    finTemplate = BoolField(default_value=False)
    ft = finTemplate

    guideLineTemplate = BoolField(default_value=False)
    glt = guideLineTemplate

    offsetLineTemplate = BoolField(default_value=False)
    olt = offsetLineTemplate

    part = BoolField(default_value=False)
    pt = part

    partShape = PartShapeEnumField(default_value=0)
    psh = partShape

    partType = PartTypeEnumField(default_value=0)
    ptp = partType

    partOffset = DoubleLinearField(default_value=0.0)
    po = partOffset

    partSize = DoubleField(default_value=1.0)
    ps = partSize

    partMainSize = DoubleField(default_value=1.0)
    pms = partMainSize

    partSubSize = DoubleField(default_value=0.5)
    pss = partSubSize

    partScaleL = DoubleField(default_value=1.0)
    pscl = partScaleL

    partScaleW = DoubleField(default_value=1.0)
    pscw = partScaleW

    partScaleH = DoubleField(default_value=1.0)
    psch = partScaleH

    fin = BoolField(default_value=False)
    fn = fin

    finType = FinTypeEnumField(default_value=0)
    fnt = finType

    finHeight = DoubleLinearField(default_value=0.5)
    fnh = finHeight

    finWidthScale = DoubleField(default_value=1.0)
    fnws = finWidthScale

    guideLine = BoolField(default_value=False)
    gl = guideLine

    offsetLine = BoolField(default_value=False)
    ol = offsetLine

    rootSize = DoubleField(default_value=1.0)
    rs = rootSize

    geoOffset = GeoOffsetField(default_value=(0.0, 0.0, 0.0))
    go = geoOffset
    geoOffsetX = geoOffset.geoOffsetX
    gox = geoOffsetX
    geoOffsetY = geoOffset.geoOffsetY
    goy = geoOffsetY
    geoOffsetZ = geoOffset.geoOffsetZ
    goz = geoOffsetZ

    geoRotate = GeoRotateField(default_value=(0.0, 0.0, 0.0))
    gr = geoRotate
    geoRotateX = geoRotate.geoRotateX
    grx = geoRotateX
    geoRotateY = geoRotate.geoRotateY
    gry = geoRotateY
    geoRotateZ = geoRotate.geoRotateZ
    grz = geoRotateZ

    geoScale = GeoScaleField(default_value=(1.0, 1.0, 1.0))
    gs = geoScale
    geoScaleX = geoScale.geoScaleX
    gsx = geoScaleX
    geoScaleY = geoScale.geoScaleY
    gsy = geoScaleY
    geoScaleZ = geoScale.geoScaleZ
    gsz = geoScaleZ

    axisOffset = AxisOffsetField(default_value=(0.0, 0.0, 0.0))
    ao = axisOffset
    axisOffsetX = axisOffset.axisOffsetX
    aox = axisOffsetX
    axisOffsetY = axisOffset.axisOffsetY
    aoy = axisOffsetY
    axisOffsetZ = axisOffset.axisOffsetZ
    aoz = axisOffsetZ

    axisRotate = AxisRotateField(default_value=(0.0, 0.0, 0.0))
    ar = axisRotate
    axisRotateX = axisRotate.axisRotateX
    arx = axisRotateX
    axisRotateY = axisRotate.axisRotateY
    ary = axisRotateY
    axisRotateZ = axisRotate.axisRotateZ
    arz = axisRotateZ

    axisScale = AxisScaleField(default_value=(1.0, 1.0, 1.0))
    asc = axisScale
    axisScaleX = axisScale.axisScaleX
    ascx = axisScaleX
    axisScaleY = axisScale.axisScaleY
    ascy = axisScaleY
    axisScaleZ = axisScale.axisScaleZ
    ascz = axisScaleZ

    size = DoubleField(default_value=1.0)
    s = size

    boundsMode = BoundsModeEnumField(default_value=0)
    bdm = boundsMode

    showBoundsPreview = BoolField(default_value=False)
    sbp = showBoundsPreview

    customBoundsBaseSpaceXPlus = DoubleLinearField(default_value=0.5)
    cbbsxp = customBoundsBaseSpaceXPlus

    customBoundsBaseSpaceXMinus = DoubleLinearField(default_value=0.5)
    cbbsxm = customBoundsBaseSpaceXMinus

    customBoundsBaseSpaceYPlus = DoubleLinearField(default_value=0.5)
    cbbsyp = customBoundsBaseSpaceYPlus

    customBoundsBaseSpaceYMinus = DoubleLinearField(default_value=0.5)
    cbbsym = customBoundsBaseSpaceYMinus

    customBoundsBaseSpaceZPlus = DoubleLinearField(default_value=0.5)
    cbbszp = customBoundsBaseSpaceZPlus

    customBoundsBaseSpaceZMinus = DoubleLinearField(default_value=0.5)
    cbbszm = customBoundsBaseSpaceZMinus
