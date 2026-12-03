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


class Scale1PPlugOperator(
    Double2CompoundBasePlugOperator["Scale1PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale1P2", "s1p2"),
        ("scale1P3", "s1p3"),
    )

    scale1P2 = DoubleField(default_value=1.0)
    s1p2 = scale1P2

    scale1P3 = DoubleField(default_value=1.0)
    s1p3 = scale1P3


class Scale1PAttrOperator(
    Double2CompoundBaseAttrOperator[Scale1PPlugOperator]
):
    __slots__ = ()

    scale1P2 = DoubleField(default_value=1.0)
    s1p2 = scale1P2

    scale1P3 = DoubleField(default_value=1.0)
    s1p3 = scale1P3


class Scale1PField(
    Double2CompoundBaseField[Scale1PAttrOperator, Scale1PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale1PAttrOperator
    PLUG_CLS = Scale1PPlugOperator

    scale1P2 = DoubleField(default_value=1.0)
    s1p2 = scale1P2

    scale1P3 = DoubleField(default_value=1.0)
    s1p3 = scale1P3


class Scale1NPlugOperator(
    Double2CompoundBasePlugOperator["Scale1NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale1N2", "s1n2"),
        ("scale1N3", "s1n3"),
    )

    scale1N2 = DoubleField(default_value=1.0)
    s1n2 = scale1N2

    scale1N3 = DoubleField(default_value=1.0)
    s1n3 = scale1N3


class Scale1NAttrOperator(
    Double2CompoundBaseAttrOperator[Scale1NPlugOperator]
):
    __slots__ = ()

    scale1N2 = DoubleField(default_value=1.0)
    s1n2 = scale1N2

    scale1N3 = DoubleField(default_value=1.0)
    s1n3 = scale1N3


class Scale1NField(
    Double2CompoundBaseField[Scale1NAttrOperator, Scale1NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale1NAttrOperator
    PLUG_CLS = Scale1NPlugOperator

    scale1N2 = DoubleField(default_value=1.0)
    s1n2 = scale1N2

    scale1N3 = DoubleField(default_value=1.0)
    s1n3 = scale1N3


class Scale2PPlugOperator(
    Double2CompoundBasePlugOperator["Scale2PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale2P1", "s2p1"),
        ("scale2P3", "s2p3"),
    )

    scale2P1 = DoubleField(default_value=1.0)
    s2p1 = scale2P1

    scale2P3 = DoubleField(default_value=1.0)
    s2p3 = scale2P3


class Scale2PAttrOperator(
    Double2CompoundBaseAttrOperator[Scale2PPlugOperator]
):
    __slots__ = ()

    scale2P1 = DoubleField(default_value=1.0)
    s2p1 = scale2P1

    scale2P3 = DoubleField(default_value=1.0)
    s2p3 = scale2P3


class Scale2PField(
    Double2CompoundBaseField[Scale2PAttrOperator, Scale2PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale2PAttrOperator
    PLUG_CLS = Scale2PPlugOperator

    scale2P1 = DoubleField(default_value=1.0)
    s2p1 = scale2P1

    scale2P3 = DoubleField(default_value=1.0)
    s2p3 = scale2P3


class Scale2NPlugOperator(
    Double2CompoundBasePlugOperator["Scale2NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale2N1", "s2n1"),
        ("scale2N3", "s2n3"),
    )

    scale2N1 = DoubleField(default_value=1.0)
    s2n1 = scale2N1

    scale2N3 = DoubleField(default_value=1.0)
    s2n3 = scale2N3


class Scale2NAttrOperator(
    Double2CompoundBaseAttrOperator[Scale2NPlugOperator]
):
    __slots__ = ()

    scale2N1 = DoubleField(default_value=1.0)
    s2n1 = scale2N1

    scale2N3 = DoubleField(default_value=1.0)
    s2n3 = scale2N3


class Scale2NField(
    Double2CompoundBaseField[Scale2NAttrOperator, Scale2NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale2NAttrOperator
    PLUG_CLS = Scale2NPlugOperator

    scale2N1 = DoubleField(default_value=1.0)
    s2n1 = scale2N1

    scale2N3 = DoubleField(default_value=1.0)
    s2n3 = scale2N3


class Scale3PPlugOperator(
    Double2CompoundBasePlugOperator["Scale3PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale3P1", "s3p1"),
        ("scale3P2", "s3p2"),
    )

    scale3P1 = DoubleField(default_value=1.0)
    s3p1 = scale3P1

    scale3P2 = DoubleField(default_value=1.0)
    s3p2 = scale3P2


class Scale3PAttrOperator(
    Double2CompoundBaseAttrOperator[Scale3PPlugOperator]
):
    __slots__ = ()

    scale3P1 = DoubleField(default_value=1.0)
    s3p1 = scale3P1

    scale3P2 = DoubleField(default_value=1.0)
    s3p2 = scale3P2


class Scale3PField(
    Double2CompoundBaseField[Scale3PAttrOperator, Scale3PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale3PAttrOperator
    PLUG_CLS = Scale3PPlugOperator

    scale3P1 = DoubleField(default_value=1.0)
    s3p1 = scale3P1

    scale3P2 = DoubleField(default_value=1.0)
    s3p2 = scale3P2


class Scale3NPlugOperator(
    Double2CompoundBasePlugOperator["Scale3NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale3N1", "s3n1"),
        ("scale3N2", "s3n2"),
    )

    scale3N1 = DoubleField(default_value=1.0)
    s3n1 = scale3N1

    scale3N2 = DoubleField(default_value=1.0)
    s3n2 = scale3N2


class Scale3NAttrOperator(
    Double2CompoundBaseAttrOperator[Scale3NPlugOperator]
):
    __slots__ = ()

    scale3N1 = DoubleField(default_value=1.0)
    s3n1 = scale3N1

    scale3N2 = DoubleField(default_value=1.0)
    s3n2 = scale3N2


class Scale3NField(
    Double2CompoundBaseField[Scale3NAttrOperator, Scale3NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale3NAttrOperator
    PLUG_CLS = Scale3NPlugOperator

    scale3N1 = DoubleField(default_value=1.0)
    s3n1 = scale3N1

    scale3N2 = DoubleField(default_value=1.0)
    s3n2 = scale3N2


class GeoOffsetPlugOperator(
    DoubleLinear3CompoundBasePlugOperator["GeoOffsetAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("geoOffsetX", "gox"),
        ("geoOffsetY", "goy"),
        ("geoOffsetZ", "goz"),
    )

    geoOffsetX = DoubleLinearField(default_value=0.0)
    gox = geoOffsetX

    geoOffsetY = DoubleLinearField(default_value=0.0)
    goy = geoOffsetY

    geoOffsetZ = DoubleLinearField(default_value=0.0)
    goz = geoOffsetZ


class GeoOffsetAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[GeoOffsetPlugOperator]
):
    __slots__ = ()

    geoOffsetX = DoubleLinearField(default_value=0.0)
    gox = geoOffsetX

    geoOffsetY = DoubleLinearField(default_value=0.0)
    goy = geoOffsetY

    geoOffsetZ = DoubleLinearField(default_value=0.0)
    goz = geoOffsetZ


class GeoOffsetField(
    DoubleLinear3CompoundBaseField[
        GeoOffsetAttrOperator, GeoOffsetPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = GeoOffsetAttrOperator
    PLUG_CLS = GeoOffsetPlugOperator

    geoOffsetX = DoubleLinearField(default_value=0.0)
    gox = geoOffsetX

    geoOffsetY = DoubleLinearField(default_value=0.0)
    goy = geoOffsetY

    geoOffsetZ = DoubleLinearField(default_value=0.0)
    goz = geoOffsetZ


class GeoRotatePlugOperator(
    DoubleAngle3CompoundBasePlugOperator["GeoRotateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("geoRotateX", "grx"),
        ("geoRotateY", "gry"),
        ("geoRotateZ", "grz"),
    )

    geoRotateX = DoubleAngleField(default_value=0.0)
    grx = geoRotateX

    geoRotateY = DoubleAngleField(default_value=0.0)
    gry = geoRotateY

    geoRotateZ = DoubleAngleField(default_value=0.0)
    grz = geoRotateZ


class GeoRotateAttrOperator(
    DoubleAngle3CompoundBaseAttrOperator[GeoRotatePlugOperator]
):
    __slots__ = ()

    geoRotateX = DoubleAngleField(default_value=0.0)
    grx = geoRotateX

    geoRotateY = DoubleAngleField(default_value=0.0)
    gry = geoRotateY

    geoRotateZ = DoubleAngleField(default_value=0.0)
    grz = geoRotateZ


class GeoRotateField(
    DoubleAngle3CompoundBaseField[GeoRotateAttrOperator, GeoRotatePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = GeoRotateAttrOperator
    PLUG_CLS = GeoRotatePlugOperator

    geoRotateX = DoubleAngleField(default_value=0.0)
    grx = geoRotateX

    geoRotateY = DoubleAngleField(default_value=0.0)
    gry = geoRotateY

    geoRotateZ = DoubleAngleField(default_value=0.0)
    grz = geoRotateZ


class GeoScalePlugOperator(
    Double3CompoundBasePlugOperator["GeoScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("geoScaleX", "gsx"),
        ("geoScaleY", "gsy"),
        ("geoScaleZ", "gsz"),
    )

    geoScaleX = DoubleField(default_value=1.0)
    gsx = geoScaleX

    geoScaleY = DoubleField(default_value=1.0)
    gsy = geoScaleY

    geoScaleZ = DoubleField(default_value=1.0)
    gsz = geoScaleZ


class GeoScaleAttrOperator(
    Double3CompoundBaseAttrOperator[GeoScalePlugOperator]
):
    __slots__ = ()

    geoScaleX = DoubleField(default_value=1.0)
    gsx = geoScaleX

    geoScaleY = DoubleField(default_value=1.0)
    gsy = geoScaleY

    geoScaleZ = DoubleField(default_value=1.0)
    gsz = geoScaleZ


class GeoScaleField(
    Double3CompoundBaseField[GeoScaleAttrOperator, GeoScalePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = GeoScaleAttrOperator
    PLUG_CLS = GeoScalePlugOperator

    geoScaleX = DoubleField(default_value=1.0)
    gsx = geoScaleX

    geoScaleY = DoubleField(default_value=1.0)
    gsy = geoScaleY

    geoScaleZ = DoubleField(default_value=1.0)
    gsz = geoScaleZ


class AxisOffsetPlugOperator(
    DoubleLinear3CompoundBasePlugOperator["AxisOffsetAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisOffsetX", "aox"),
        ("axisOffsetY", "aoy"),
        ("axisOffsetZ", "aoz"),
    )

    axisOffsetX = DoubleLinearField(default_value=0.0)
    aox = axisOffsetX

    axisOffsetY = DoubleLinearField(default_value=0.0)
    aoy = axisOffsetY

    axisOffsetZ = DoubleLinearField(default_value=0.0)
    aoz = axisOffsetZ


class AxisOffsetAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[AxisOffsetPlugOperator]
):
    __slots__ = ()

    axisOffsetX = DoubleLinearField(default_value=0.0)
    aox = axisOffsetX

    axisOffsetY = DoubleLinearField(default_value=0.0)
    aoy = axisOffsetY

    axisOffsetZ = DoubleLinearField(default_value=0.0)
    aoz = axisOffsetZ


class AxisOffsetField(
    DoubleLinear3CompoundBaseField[
        AxisOffsetAttrOperator, AxisOffsetPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = AxisOffsetAttrOperator
    PLUG_CLS = AxisOffsetPlugOperator

    axisOffsetX = DoubleLinearField(default_value=0.0)
    aox = axisOffsetX

    axisOffsetY = DoubleLinearField(default_value=0.0)
    aoy = axisOffsetY

    axisOffsetZ = DoubleLinearField(default_value=0.0)
    aoz = axisOffsetZ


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
