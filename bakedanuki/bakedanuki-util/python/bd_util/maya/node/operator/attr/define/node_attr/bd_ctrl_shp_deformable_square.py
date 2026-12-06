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


class Scale2PNPlugOperator(
    Double2CompoundBasePlugOperator["Scale2PNAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale2PN1", "s2pn1"),
        ("scale2PN3", "s2pn3"),
    )

    scale2PN1 = DoubleField(default_value=1.0)
    s2pn1 = scale2PN1

    scale2PN3 = DoubleField(default_value=1.0)
    s2pn3 = scale2PN3


class Scale2PNAttrOperator(
    Double2CompoundBaseAttrOperator[Scale2PNPlugOperator]
):
    __slots__ = ()

    scale2PN1 = DoubleField(default_value=1.0)
    s2pn1 = scale2PN1

    scale2PN3 = DoubleField(default_value=1.0)
    s2pn3 = scale2PN3


class Scale2PNField(
    Double2CompoundBaseField[Scale2PNAttrOperator, Scale2PNPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale2PNAttrOperator
    PLUG_CLS = Scale2PNPlugOperator

    scale2PN1 = DoubleField(default_value=1.0)
    s2pn1 = scale2PN1

    scale2PN3 = DoubleField(default_value=1.0)
    s2pn3 = scale2PN3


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
        ("axisOffset1", "ao1"),
        ("axisOffset2", "ao2"),
        ("axisOffset3", "ao3"),
    )

    axisOffset1 = DoubleLinearField(default_value=0.0)
    ao1 = axisOffset1

    axisOffset2 = DoubleLinearField(default_value=0.0)
    ao2 = axisOffset2

    axisOffset3 = DoubleLinearField(default_value=0.0)
    ao3 = axisOffset3


class AxisOffsetAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[AxisOffsetPlugOperator]
):
    __slots__ = ()

    axisOffset1 = DoubleLinearField(default_value=0.0)
    ao1 = axisOffset1

    axisOffset2 = DoubleLinearField(default_value=0.0)
    ao2 = axisOffset2

    axisOffset3 = DoubleLinearField(default_value=0.0)
    ao3 = axisOffset3


class AxisOffsetField(
    DoubleLinear3CompoundBaseField[
        AxisOffsetAttrOperator, AxisOffsetPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = AxisOffsetAttrOperator
    PLUG_CLS = AxisOffsetPlugOperator

    axisOffset1 = DoubleLinearField(default_value=0.0)
    ao1 = axisOffset1

    axisOffset2 = DoubleLinearField(default_value=0.0)
    ao2 = axisOffset2

    axisOffset3 = DoubleLinearField(default_value=0.0)
    ao3 = axisOffset3


class AxisRotatePlugOperator(
    DoubleAngle3CompoundBasePlugOperator["AxisRotateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisRotate1", "ar1"),
        ("axisRotate2", "ar2"),
        ("axisRotate3", "ar3"),
    )

    axisRotate1 = DoubleAngleField(default_value=0.0)
    ar1 = axisRotate1

    axisRotate2 = DoubleAngleField(default_value=0.0)
    ar2 = axisRotate2

    axisRotate3 = DoubleAngleField(default_value=0.0)
    ar3 = axisRotate3


class AxisRotateAttrOperator(
    DoubleAngle3CompoundBaseAttrOperator[AxisRotatePlugOperator]
):
    __slots__ = ()

    axisRotate1 = DoubleAngleField(default_value=0.0)
    ar1 = axisRotate1

    axisRotate2 = DoubleAngleField(default_value=0.0)
    ar2 = axisRotate2

    axisRotate3 = DoubleAngleField(default_value=0.0)
    ar3 = axisRotate3


class AxisRotateField(
    DoubleAngle3CompoundBaseField[
        AxisRotateAttrOperator, AxisRotatePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = AxisRotateAttrOperator
    PLUG_CLS = AxisRotatePlugOperator

    axisRotate1 = DoubleAngleField(default_value=0.0)
    ar1 = axisRotate1

    axisRotate2 = DoubleAngleField(default_value=0.0)
    ar2 = axisRotate2

    axisRotate3 = DoubleAngleField(default_value=0.0)
    ar3 = axisRotate3


class AxisScalePlugOperator(
    Double3CompoundBasePlugOperator["AxisScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisScale1", "asc1"),
        ("axisScale2", "asc2"),
        ("axisScale3", "asc3"),
    )

    axisScale1 = DoubleField(default_value=1.0)
    asc1 = axisScale1

    axisScale2 = DoubleField(default_value=1.0)
    asc2 = axisScale2

    axisScale3 = DoubleField(default_value=1.0)
    asc3 = axisScale3


class AxisScaleAttrOperator(
    Double3CompoundBaseAttrOperator[AxisScalePlugOperator]
):
    __slots__ = ()

    axisScale1 = DoubleField(default_value=1.0)
    asc1 = axisScale1

    axisScale2 = DoubleField(default_value=1.0)
    asc2 = axisScale2

    axisScale3 = DoubleField(default_value=1.0)
    asc3 = axisScale3


class AxisScaleField(
    Double3CompoundBaseField[AxisScaleAttrOperator, AxisScalePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = AxisScaleAttrOperator
    PLUG_CLS = AxisScalePlugOperator

    axisScale1 = DoubleField(default_value=1.0)
    asc1 = axisScale1

    axisScale2 = DoubleField(default_value=1.0)
    asc2 = axisScale2

    axisScale3 = DoubleField(default_value=1.0)
    asc3 = axisScale3
