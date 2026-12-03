# coding: utf-8

from ..std.at.compound import (
    CompoundAttrOperator,
    CompoundPlugOperator,
    CompoundField,
)
from ..std.at.scalar.numeric.range.double import DoubleField
from ..std.at.scalar.numeric.range.long import LongField
from ..std.at.scalar.unit.range.double_angle import DoubleAngleField
from ..std.at.scalar.unit.range.double_linear import DoubleLinearField
from ..std.at.typed import TypedField
from ..std.dt.string import DataStringField
from ..custom import (
    DoubleLinear3CompoundBaseAttrOperator,
    DoubleLinear3CompoundBasePlugOperator,
    DoubleLinear3CompoundBaseField,
    Double2CompoundBaseAttrOperator,
    Double2CompoundBasePlugOperator,
    Double2CompoundBaseField,
    DoubleAngle3CompoundBaseAttrOperator,
    DoubleAngle3CompoundBasePlugOperator,
    DoubleAngle3CompoundBaseField,
    Double3CompoundBaseAttrOperator,
    Double3CompoundBasePlugOperator,
    Double3CompoundBaseField,
)


class CompInstObjGroups_compObjectGroupsPlugOperator(
    CompoundPlugOperator["CompInstObjGroups_compObjectGroupsAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("compObjectGrpCompList", "cgcl"),
        ("compObjectGroupId", "cgid"),
    )

    compObjectGrpCompList = TypedField()
    cgcl = compObjectGrpCompList

    compObjectGroupId = LongField(default_value=0)
    cgid = compObjectGroupId


class CompInstObjGroups_compObjectGroupsAttrOperator(
    CompoundAttrOperator[CompInstObjGroups_compObjectGroupsPlugOperator]
):
    __slots__ = ()

    compObjectGrpCompList = TypedField()
    cgcl = compObjectGrpCompList

    compObjectGroupId = LongField(default_value=0)
    cgid = compObjectGroupId


class CompInstObjGroups_compObjectGroupsField(
    CompoundField[
        CompInstObjGroups_compObjectGroupsAttrOperator,
        CompInstObjGroups_compObjectGroupsPlugOperator,
    ]
):
    __slots__ = ()

    ATTR_CLS = CompInstObjGroups_compObjectGroupsAttrOperator
    PLUG_CLS = CompInstObjGroups_compObjectGroupsPlugOperator


class CompInstObjGroupsPlugOperator(
    CompoundPlugOperator["CompInstObjGroupsAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (("compObjectGroups", "cog"),)

    compObjectGroups = CompInstObjGroups_compObjectGroupsField(multi=True)
    cog = compObjectGroups


class CompInstObjGroupsAttrOperator(
    CompoundAttrOperator[CompInstObjGroupsPlugOperator]
):
    __slots__ = ()

    compObjectGroups = CompInstObjGroups_compObjectGroupsField(multi=True)
    cog = compObjectGroups


class CompInstObjGroupsField(
    CompoundField[CompInstObjGroupsAttrOperator, CompInstObjGroupsPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = CompInstObjGroupsAttrOperator
    PLUG_CLS = CompInstObjGroupsPlugOperator


class ComponentTagsPlugOperator(
    CompoundPlugOperator["ComponentTagsAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("componentTagName", "gtagnm"),
        ("componentTagContents", "gtagcmp"),
    )

    componentTagName = DataStringField()
    gtagnm = componentTagName

    componentTagContents = TypedField()
    gtagcmp = componentTagContents


class ComponentTagsAttrOperator(
    CompoundAttrOperator[ComponentTagsPlugOperator]
):
    __slots__ = ()

    componentTagName = DataStringField()
    gtagnm = componentTagName

    componentTagContents = TypedField()
    gtagcmp = componentTagContents


class ComponentTagsField(
    CompoundField[ComponentTagsAttrOperator, ComponentTagsPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = ComponentTagsAttrOperator
    PLUG_CLS = ComponentTagsPlugOperator


class LocalPositionPlugOperator(
    DoubleLinear3CompoundBasePlugOperator["LocalPositionAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("localPositionX", "lpx"),
        ("localPositionY", "lpy"),
        ("localPositionZ", "lpz"),
    )

    localPositionX = DoubleLinearField(default_value=0.0)
    lpx = localPositionX

    localPositionY = DoubleLinearField(default_value=0.0)
    lpy = localPositionY

    localPositionZ = DoubleLinearField(default_value=0.0)
    lpz = localPositionZ


class LocalPositionAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[LocalPositionPlugOperator]
):
    __slots__ = ()

    localPositionX = DoubleLinearField(default_value=0.0)
    lpx = localPositionX

    localPositionY = DoubleLinearField(default_value=0.0)
    lpy = localPositionY

    localPositionZ = DoubleLinearField(default_value=0.0)
    lpz = localPositionZ


class LocalPositionField(
    DoubleLinear3CompoundBaseField[
        LocalPositionAttrOperator, LocalPositionPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = LocalPositionAttrOperator
    PLUG_CLS = LocalPositionPlugOperator

    localPositionX = DoubleLinearField(default_value=0.0)
    lpx = localPositionX

    localPositionY = DoubleLinearField(default_value=0.0)
    lpy = localPositionY

    localPositionZ = DoubleLinearField(default_value=0.0)
    lpz = localPositionZ


class WorldPositionPlugOperator(
    DoubleLinear3CompoundBasePlugOperator["WorldPositionAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("worldPositionX", "wpx"),
        ("worldPositionY", "wpy"),
        ("worldPositionZ", "wpz"),
    )

    worldPositionX = DoubleLinearField(default_value=0.0, writable=False)
    wpx = worldPositionX

    worldPositionY = DoubleLinearField(default_value=0.0, writable=False)
    wpy = worldPositionY

    worldPositionZ = DoubleLinearField(default_value=0.0, writable=False)
    wpz = worldPositionZ


class WorldPositionAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[WorldPositionPlugOperator]
):
    __slots__ = ()

    worldPositionX = DoubleLinearField(default_value=0.0, writable=False)
    wpx = worldPositionX

    worldPositionY = DoubleLinearField(default_value=0.0, writable=False)
    wpy = worldPositionY

    worldPositionZ = DoubleLinearField(default_value=0.0, writable=False)
    wpz = worldPositionZ


class WorldPositionField(
    DoubleLinear3CompoundBaseField[
        WorldPositionAttrOperator, WorldPositionPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = WorldPositionAttrOperator
    PLUG_CLS = WorldPositionPlugOperator


class LocalScalePlugOperator(
    DoubleLinear3CompoundBasePlugOperator["LocalScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("localScaleX", "lsx"),
        ("localScaleY", "lsy"),
        ("localScaleZ", "lsz"),
    )

    localScaleX = DoubleLinearField(default_value=1.0)
    lsx = localScaleX

    localScaleY = DoubleLinearField(default_value=1.0)
    lsy = localScaleY

    localScaleZ = DoubleLinearField(default_value=1.0)
    lsz = localScaleZ


class LocalScaleAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[LocalScalePlugOperator]
):
    __slots__ = ()

    localScaleX = DoubleLinearField(default_value=1.0)
    lsx = localScaleX

    localScaleY = DoubleLinearField(default_value=1.0)
    lsy = localScaleY

    localScaleZ = DoubleLinearField(default_value=1.0)
    lsz = localScaleZ


class LocalScaleField(
    DoubleLinear3CompoundBaseField[
        LocalScaleAttrOperator, LocalScalePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = LocalScaleAttrOperator
    PLUG_CLS = LocalScalePlugOperator

    localScaleX = DoubleLinearField(default_value=1.0)
    lsx = localScaleX

    localScaleY = DoubleLinearField(default_value=1.0)
    lsy = localScaleY

    localScaleZ = DoubleLinearField(default_value=1.0)
    lsz = localScaleZ


class FaceScale1PPlugOperator(
    Double2CompoundBasePlugOperator["FaceScale1PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("faceScale1P2", "fs1p2"),
        ("faceScale1P3", "fs1p3"),
    )

    faceScale1P2 = DoubleField(default_value=1.0)
    fs1p2 = faceScale1P2

    faceScale1P3 = DoubleField(default_value=1.0)
    fs1p3 = faceScale1P3


class FaceScale1PAttrOperator(
    Double2CompoundBaseAttrOperator[FaceScale1PPlugOperator]
):
    __slots__ = ()

    faceScale1P2 = DoubleField(default_value=1.0)
    fs1p2 = faceScale1P2

    faceScale1P3 = DoubleField(default_value=1.0)
    fs1p3 = faceScale1P3


class FaceScale1PField(
    Double2CompoundBaseField[FaceScale1PAttrOperator, FaceScale1PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = FaceScale1PAttrOperator
    PLUG_CLS = FaceScale1PPlugOperator

    faceScale1P2 = DoubleField(default_value=1.0)
    fs1p2 = faceScale1P2

    faceScale1P3 = DoubleField(default_value=1.0)
    fs1p3 = faceScale1P3


class FaceScale1NPlugOperator(
    Double2CompoundBasePlugOperator["FaceScale1NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("faceScale1N2", "fs1n2"),
        ("faceScale1N3", "fs1n3"),
    )

    faceScale1N2 = DoubleField(default_value=1.0)
    fs1n2 = faceScale1N2

    faceScale1N3 = DoubleField(default_value=1.0)
    fs1n3 = faceScale1N3


class FaceScale1NAttrOperator(
    Double2CompoundBaseAttrOperator[FaceScale1NPlugOperator]
):
    __slots__ = ()

    faceScale1N2 = DoubleField(default_value=1.0)
    fs1n2 = faceScale1N2

    faceScale1N3 = DoubleField(default_value=1.0)
    fs1n3 = faceScale1N3


class FaceScale1NField(
    Double2CompoundBaseField[FaceScale1NAttrOperator, FaceScale1NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = FaceScale1NAttrOperator
    PLUG_CLS = FaceScale1NPlugOperator

    faceScale1N2 = DoubleField(default_value=1.0)
    fs1n2 = faceScale1N2

    faceScale1N3 = DoubleField(default_value=1.0)
    fs1n3 = faceScale1N3


class FaceScale2PPlugOperator(
    Double2CompoundBasePlugOperator["FaceScale2PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("faceScale2P1", "fs2p1"),
        ("faceScale2P3", "fs2p3"),
    )

    faceScale2P1 = DoubleField(default_value=1.0)
    fs2p1 = faceScale2P1

    faceScale2P3 = DoubleField(default_value=1.0)
    fs2p3 = faceScale2P3


class FaceScale2PAttrOperator(
    Double2CompoundBaseAttrOperator[FaceScale2PPlugOperator]
):
    __slots__ = ()

    faceScale2P1 = DoubleField(default_value=1.0)
    fs2p1 = faceScale2P1

    faceScale2P3 = DoubleField(default_value=1.0)
    fs2p3 = faceScale2P3


class FaceScale2PField(
    Double2CompoundBaseField[FaceScale2PAttrOperator, FaceScale2PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = FaceScale2PAttrOperator
    PLUG_CLS = FaceScale2PPlugOperator

    faceScale2P1 = DoubleField(default_value=1.0)
    fs2p1 = faceScale2P1

    faceScale2P3 = DoubleField(default_value=1.0)
    fs2p3 = faceScale2P3


class FaceScale2NPlugOperator(
    Double2CompoundBasePlugOperator["FaceScale2NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("faceScale2N1", "fs2n1"),
        ("faceScale2N3", "fs2n3"),
    )

    faceScale2N1 = DoubleField(default_value=1.0)
    fs2n1 = faceScale2N1

    faceScale2N3 = DoubleField(default_value=1.0)
    fs2n3 = faceScale2N3


class FaceScale2NAttrOperator(
    Double2CompoundBaseAttrOperator[FaceScale2NPlugOperator]
):
    __slots__ = ()

    faceScale2N1 = DoubleField(default_value=1.0)
    fs2n1 = faceScale2N1

    faceScale2N3 = DoubleField(default_value=1.0)
    fs2n3 = faceScale2N3


class FaceScale2NField(
    Double2CompoundBaseField[FaceScale2NAttrOperator, FaceScale2NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = FaceScale2NAttrOperator
    PLUG_CLS = FaceScale2NPlugOperator

    faceScale2N1 = DoubleField(default_value=1.0)
    fs2n1 = faceScale2N1

    faceScale2N3 = DoubleField(default_value=1.0)
    fs2n3 = faceScale2N3


class FaceScale3PPlugOperator(
    Double2CompoundBasePlugOperator["FaceScale3PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("faceScale3P1", "fs3p1"),
        ("faceScale3P2", "fs3p2"),
    )

    faceScale3P1 = DoubleField(default_value=1.0)
    fs3p1 = faceScale3P1

    faceScale3P2 = DoubleField(default_value=1.0)
    fs3p2 = faceScale3P2


class FaceScale3PAttrOperator(
    Double2CompoundBaseAttrOperator[FaceScale3PPlugOperator]
):
    __slots__ = ()

    faceScale3P1 = DoubleField(default_value=1.0)
    fs3p1 = faceScale3P1

    faceScale3P2 = DoubleField(default_value=1.0)
    fs3p2 = faceScale3P2


class FaceScale3PField(
    Double2CompoundBaseField[FaceScale3PAttrOperator, FaceScale3PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = FaceScale3PAttrOperator
    PLUG_CLS = FaceScale3PPlugOperator

    faceScale3P1 = DoubleField(default_value=1.0)
    fs3p1 = faceScale3P1

    faceScale3P2 = DoubleField(default_value=1.0)
    fs3p2 = faceScale3P2


class FaceScale3NPlugOperator(
    Double2CompoundBasePlugOperator["FaceScale3NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("faceScale3N1", "fs3n1"),
        ("faceScale3N2", "fs3n2"),
    )

    faceScale3N1 = DoubleField(default_value=1.0)
    fs3n1 = faceScale3N1

    faceScale3N2 = DoubleField(default_value=1.0)
    fs3n2 = faceScale3N2


class FaceScale3NAttrOperator(
    Double2CompoundBaseAttrOperator[FaceScale3NPlugOperator]
):
    __slots__ = ()

    faceScale3N1 = DoubleField(default_value=1.0)
    fs3n1 = faceScale3N1

    faceScale3N2 = DoubleField(default_value=1.0)
    fs3n2 = faceScale3N2


class FaceScale3NField(
    Double2CompoundBaseField[FaceScale3NAttrOperator, FaceScale3NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = FaceScale3NAttrOperator
    PLUG_CLS = FaceScale3NPlugOperator

    faceScale3N1 = DoubleField(default_value=1.0)
    fs3n1 = faceScale3N1

    faceScale3N2 = DoubleField(default_value=1.0)
    fs3n2 = faceScale3N2


class ShapeTranslatePlugOperator(
    DoubleLinear3CompoundBasePlugOperator["ShapeTranslateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("shapeTranslateX", "stx"),
        ("shapeTranslateY", "sty"),
        ("shapeTranslateZ", "stz"),
    )

    shapeTranslateX = DoubleLinearField(default_value=0.0)
    stx = shapeTranslateX

    shapeTranslateY = DoubleLinearField(default_value=0.0)
    sty = shapeTranslateY

    shapeTranslateZ = DoubleLinearField(default_value=0.0)
    stz = shapeTranslateZ


class ShapeTranslateAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[ShapeTranslatePlugOperator]
):
    __slots__ = ()

    shapeTranslateX = DoubleLinearField(default_value=0.0)
    stx = shapeTranslateX

    shapeTranslateY = DoubleLinearField(default_value=0.0)
    sty = shapeTranslateY

    shapeTranslateZ = DoubleLinearField(default_value=0.0)
    stz = shapeTranslateZ


class ShapeTranslateField(
    DoubleLinear3CompoundBaseField[
        ShapeTranslateAttrOperator, ShapeTranslatePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = ShapeTranslateAttrOperator
    PLUG_CLS = ShapeTranslatePlugOperator

    shapeTranslateX = DoubleLinearField(default_value=0.0)
    stx = shapeTranslateX

    shapeTranslateY = DoubleLinearField(default_value=0.0)
    sty = shapeTranslateY

    shapeTranslateZ = DoubleLinearField(default_value=0.0)
    stz = shapeTranslateZ


class ShapeRotatePlugOperator(
    DoubleAngle3CompoundBasePlugOperator["ShapeRotateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("shapeRotateX", "srx"),
        ("shapeRotateY", "sry"),
        ("shapeRotateZ", "srz"),
    )

    shapeRotateX = DoubleAngleField(default_value=0.0)
    srx = shapeRotateX

    shapeRotateY = DoubleAngleField(default_value=0.0)
    sry = shapeRotateY

    shapeRotateZ = DoubleAngleField(default_value=0.0)
    srz = shapeRotateZ


class ShapeRotateAttrOperator(
    DoubleAngle3CompoundBaseAttrOperator[ShapeRotatePlugOperator]
):
    __slots__ = ()

    shapeRotateX = DoubleAngleField(default_value=0.0)
    srx = shapeRotateX

    shapeRotateY = DoubleAngleField(default_value=0.0)
    sry = shapeRotateY

    shapeRotateZ = DoubleAngleField(default_value=0.0)
    srz = shapeRotateZ


class ShapeRotateField(
    DoubleAngle3CompoundBaseField[
        ShapeRotateAttrOperator, ShapeRotatePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = ShapeRotateAttrOperator
    PLUG_CLS = ShapeRotatePlugOperator

    shapeRotateX = DoubleAngleField(default_value=0.0)
    srx = shapeRotateX

    shapeRotateY = DoubleAngleField(default_value=0.0)
    sry = shapeRotateY

    shapeRotateZ = DoubleAngleField(default_value=0.0)
    srz = shapeRotateZ


class ShapeScalePlugOperator(
    Double3CompoundBasePlugOperator["ShapeScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("shapeScaleX", "sscx"),
        ("shapeScaleY", "sscy"),
        ("shapeScaleZ", "sscz"),
    )

    shapeScaleX = DoubleField(default_value=1.0)
    sscx = shapeScaleX

    shapeScaleY = DoubleField(default_value=1.0)
    sscy = shapeScaleY

    shapeScaleZ = DoubleField(default_value=1.0)
    sscz = shapeScaleZ


class ShapeScaleAttrOperator(
    Double3CompoundBaseAttrOperator[ShapeScalePlugOperator]
):
    __slots__ = ()

    shapeScaleX = DoubleField(default_value=1.0)
    sscx = shapeScaleX

    shapeScaleY = DoubleField(default_value=1.0)
    sscy = shapeScaleY

    shapeScaleZ = DoubleField(default_value=1.0)
    sscz = shapeScaleZ


class ShapeScaleField(
    Double3CompoundBaseField[ShapeScaleAttrOperator, ShapeScalePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = ShapeScaleAttrOperator
    PLUG_CLS = ShapeScalePlugOperator

    shapeScaleX = DoubleField(default_value=1.0)
    sscx = shapeScaleX

    shapeScaleY = DoubleField(default_value=1.0)
    sscy = shapeScaleY

    shapeScaleZ = DoubleField(default_value=1.0)
    sscz = shapeScaleZ


class AxisTranslatePlugOperator(
    DoubleLinear3CompoundBasePlugOperator["AxisTranslateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisTranslateX", "atx"),
        ("axisTranslateY", "aty"),
        ("axisTranslateZ", "atz"),
    )

    axisTranslateX = DoubleLinearField(default_value=0.0)
    atx = axisTranslateX

    axisTranslateY = DoubleLinearField(default_value=0.0)
    aty = axisTranslateY

    axisTranslateZ = DoubleLinearField(default_value=0.0)
    atz = axisTranslateZ


class AxisTranslateAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[AxisTranslatePlugOperator]
):
    __slots__ = ()

    axisTranslateX = DoubleLinearField(default_value=0.0)
    atx = axisTranslateX

    axisTranslateY = DoubleLinearField(default_value=0.0)
    aty = axisTranslateY

    axisTranslateZ = DoubleLinearField(default_value=0.0)
    atz = axisTranslateZ


class AxisTranslateField(
    DoubleLinear3CompoundBaseField[
        AxisTranslateAttrOperator, AxisTranslatePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = AxisTranslateAttrOperator
    PLUG_CLS = AxisTranslatePlugOperator

    axisTranslateX = DoubleLinearField(default_value=0.0)
    atx = axisTranslateX

    axisTranslateY = DoubleLinearField(default_value=0.0)
    aty = axisTranslateY

    axisTranslateZ = DoubleLinearField(default_value=0.0)
    atz = axisTranslateZ


class AxisRotatePlugOperator(
    DoubleAngle3CompoundBasePlugOperator["AxisRotateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisRotateX", "arx"),
        ("axisRotateY", "ary"),
        ("axisRotateZ", "arz"),
    )

    axisRotateX = DoubleAngleField(default_value=0.0)
    arx = axisRotateX

    axisRotateY = DoubleAngleField(default_value=0.0)
    ary = axisRotateY

    axisRotateZ = DoubleAngleField(default_value=0.0)
    arz = axisRotateZ


class AxisRotateAttrOperator(
    DoubleAngle3CompoundBaseAttrOperator[AxisRotatePlugOperator]
):
    __slots__ = ()

    axisRotateX = DoubleAngleField(default_value=0.0)
    arx = axisRotateX

    axisRotateY = DoubleAngleField(default_value=0.0)
    ary = axisRotateY

    axisRotateZ = DoubleAngleField(default_value=0.0)
    arz = axisRotateZ


class AxisRotateField(
    DoubleAngle3CompoundBaseField[
        AxisRotateAttrOperator, AxisRotatePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = AxisRotateAttrOperator
    PLUG_CLS = AxisRotatePlugOperator

    axisRotateX = DoubleAngleField(default_value=0.0)
    arx = axisRotateX

    axisRotateY = DoubleAngleField(default_value=0.0)
    ary = axisRotateY

    axisRotateZ = DoubleAngleField(default_value=0.0)
    arz = axisRotateZ


class AxisScalePlugOperator(
    Double3CompoundBasePlugOperator["AxisScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisScaleX", "ascx"),
        ("axisScaleY", "ascy"),
        ("axisScaleZ", "ascz"),
    )

    axisScaleX = DoubleField(default_value=1.0)
    ascx = axisScaleX

    axisScaleY = DoubleField(default_value=1.0)
    ascy = axisScaleY

    axisScaleZ = DoubleField(default_value=1.0)
    ascz = axisScaleZ


class AxisScaleAttrOperator(
    Double3CompoundBaseAttrOperator[AxisScalePlugOperator]
):
    __slots__ = ()

    axisScaleX = DoubleField(default_value=1.0)
    ascx = axisScaleX

    axisScaleY = DoubleField(default_value=1.0)
    ascy = axisScaleY

    axisScaleZ = DoubleField(default_value=1.0)
    ascz = axisScaleZ


class AxisScaleField(
    Double3CompoundBaseField[AxisScaleAttrOperator, AxisScalePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = AxisScaleAttrOperator
    PLUG_CLS = AxisScalePlugOperator

    axisScaleX = DoubleField(default_value=1.0)
    ascx = axisScaleX

    axisScaleY = DoubleField(default_value=1.0)
    ascy = axisScaleY

    axisScaleZ = DoubleField(default_value=1.0)
    ascz = axisScaleZ
