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
    QuatCompoundBaseAttrOperator,
    QuatCompoundBasePlugOperator,
    QuatCompoundBaseField,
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
        ("scale1P2", "scale1P2"),
        ("scale1P3", "scale1P3"),
    )

    scale1P2 = DoubleField(default_value=1.0)

    scale1P3 = DoubleField(default_value=1.0)


class Scale1PAttrOperator(
    Double2CompoundBaseAttrOperator[Scale1PPlugOperator]
):
    __slots__ = ()

    scale1P2 = DoubleField(default_value=1.0)

    scale1P3 = DoubleField(default_value=1.0)


class Scale1PField(
    Double2CompoundBaseField[Scale1PAttrOperator, Scale1PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale1PAttrOperator
    PLUG_CLS = Scale1PPlugOperator

    scale1P2 = DoubleField(default_value=1.0)

    scale1P3 = DoubleField(default_value=1.0)


class Scale1NPlugOperator(
    Double2CompoundBasePlugOperator["Scale1NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale1N2", "scale1N2"),
        ("scale1N3", "scale1N3"),
    )

    scale1N2 = DoubleField(default_value=1.0)

    scale1N3 = DoubleField(default_value=1.0)


class Scale1NAttrOperator(
    Double2CompoundBaseAttrOperator[Scale1NPlugOperator]
):
    __slots__ = ()

    scale1N2 = DoubleField(default_value=1.0)

    scale1N3 = DoubleField(default_value=1.0)


class Scale1NField(
    Double2CompoundBaseField[Scale1NAttrOperator, Scale1NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale1NAttrOperator
    PLUG_CLS = Scale1NPlugOperator

    scale1N2 = DoubleField(default_value=1.0)

    scale1N3 = DoubleField(default_value=1.0)


class Scale2PPlugOperator(
    Double2CompoundBasePlugOperator["Scale2PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale2P1", "scale2P1"),
        ("scale2P3", "scale2P3"),
    )

    scale2P1 = DoubleField(default_value=1.0)

    scale2P3 = DoubleField(default_value=1.0)


class Scale2PAttrOperator(
    Double2CompoundBaseAttrOperator[Scale2PPlugOperator]
):
    __slots__ = ()

    scale2P1 = DoubleField(default_value=1.0)

    scale2P3 = DoubleField(default_value=1.0)


class Scale2PField(
    Double2CompoundBaseField[Scale2PAttrOperator, Scale2PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale2PAttrOperator
    PLUG_CLS = Scale2PPlugOperator

    scale2P1 = DoubleField(default_value=1.0)

    scale2P3 = DoubleField(default_value=1.0)


class Scale2NPlugOperator(
    Double2CompoundBasePlugOperator["Scale2NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale2N1", "scale2N1"),
        ("scale2N3", "scale2N3"),
    )

    scale2N1 = DoubleField(default_value=1.0)

    scale2N3 = DoubleField(default_value=1.0)


class Scale2NAttrOperator(
    Double2CompoundBaseAttrOperator[Scale2NPlugOperator]
):
    __slots__ = ()

    scale2N1 = DoubleField(default_value=1.0)

    scale2N3 = DoubleField(default_value=1.0)


class Scale2NField(
    Double2CompoundBaseField[Scale2NAttrOperator, Scale2NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale2NAttrOperator
    PLUG_CLS = Scale2NPlugOperator

    scale2N1 = DoubleField(default_value=1.0)

    scale2N3 = DoubleField(default_value=1.0)


class Scale3PPlugOperator(
    Double2CompoundBasePlugOperator["Scale3PAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale3P1", "scale3P1"),
        ("scale3P2", "scale3P2"),
    )

    scale3P1 = DoubleField(default_value=1.0)

    scale3P2 = DoubleField(default_value=1.0)


class Scale3PAttrOperator(
    Double2CompoundBaseAttrOperator[Scale3PPlugOperator]
):
    __slots__ = ()

    scale3P1 = DoubleField(default_value=1.0)

    scale3P2 = DoubleField(default_value=1.0)


class Scale3PField(
    Double2CompoundBaseField[Scale3PAttrOperator, Scale3PPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale3PAttrOperator
    PLUG_CLS = Scale3PPlugOperator

    scale3P1 = DoubleField(default_value=1.0)

    scale3P2 = DoubleField(default_value=1.0)


class Scale3NPlugOperator(
    Double2CompoundBasePlugOperator["Scale3NAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("scale3N1", "scale3N1"),
        ("scale3N2", "scale3N2"),
    )

    scale3N1 = DoubleField(default_value=1.0)

    scale3N2 = DoubleField(default_value=1.0)


class Scale3NAttrOperator(
    Double2CompoundBaseAttrOperator[Scale3NPlugOperator]
):
    __slots__ = ()

    scale3N1 = DoubleField(default_value=1.0)

    scale3N2 = DoubleField(default_value=1.0)


class Scale3NField(
    Double2CompoundBaseField[Scale3NAttrOperator, Scale3NPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = Scale3NAttrOperator
    PLUG_CLS = Scale3NPlugOperator

    scale3N1 = DoubleField(default_value=1.0)

    scale3N2 = DoubleField(default_value=1.0)


class GeoOffsetPlugOperator(
    DoubleLinear3CompoundBasePlugOperator["GeoOffsetAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("geoOffsetX", "geoOffsetX"),
        ("geoOffsetY", "geoOffsetY"),
        ("geoOffsetZ", "geoOffsetZ"),
    )

    geoOffsetX = DoubleLinearField(default_value=0.0)

    geoOffsetY = DoubleLinearField(default_value=0.0)

    geoOffsetZ = DoubleLinearField(default_value=0.0)


class GeoOffsetAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[GeoOffsetPlugOperator]
):
    __slots__ = ()

    geoOffsetX = DoubleLinearField(default_value=0.0)

    geoOffsetY = DoubleLinearField(default_value=0.0)

    geoOffsetZ = DoubleLinearField(default_value=0.0)


class GeoOffsetField(
    DoubleLinear3CompoundBaseField[
        GeoOffsetAttrOperator, GeoOffsetPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = GeoOffsetAttrOperator
    PLUG_CLS = GeoOffsetPlugOperator

    geoOffsetX = DoubleLinearField(default_value=0.0)

    geoOffsetY = DoubleLinearField(default_value=0.0)

    geoOffsetZ = DoubleLinearField(default_value=0.0)


class GeoRotatePlugOperator(
    DoubleAngle3CompoundBasePlugOperator["GeoRotateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("geoRotateX", "geoRotateX"),
        ("geoRotateY", "geoRotateY"),
        ("geoRotateZ", "geoRotateZ"),
    )

    geoRotateX = DoubleAngleField(default_value=0.0)

    geoRotateY = DoubleAngleField(default_value=0.0)

    geoRotateZ = DoubleAngleField(default_value=0.0)


class GeoRotateAttrOperator(
    DoubleAngle3CompoundBaseAttrOperator[GeoRotatePlugOperator]
):
    __slots__ = ()

    geoRotateX = DoubleAngleField(default_value=0.0)

    geoRotateY = DoubleAngleField(default_value=0.0)

    geoRotateZ = DoubleAngleField(default_value=0.0)


class GeoRotateField(
    DoubleAngle3CompoundBaseField[GeoRotateAttrOperator, GeoRotatePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = GeoRotateAttrOperator
    PLUG_CLS = GeoRotatePlugOperator

    geoRotateX = DoubleAngleField(default_value=0.0)

    geoRotateY = DoubleAngleField(default_value=0.0)

    geoRotateZ = DoubleAngleField(default_value=0.0)


class GeoScalePlugOperator(
    Double3CompoundBasePlugOperator["GeoScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("geoScaleX", "geoScaleX"),
        ("geoScaleY", "geoScaleY"),
        ("geoScaleZ", "geoScaleZ"),
    )

    geoScaleX = DoubleField(default_value=1.0)

    geoScaleY = DoubleField(default_value=1.0)

    geoScaleZ = DoubleField(default_value=1.0)


class GeoScaleAttrOperator(
    Double3CompoundBaseAttrOperator[GeoScalePlugOperator]
):
    __slots__ = ()

    geoScaleX = DoubleField(default_value=1.0)

    geoScaleY = DoubleField(default_value=1.0)

    geoScaleZ = DoubleField(default_value=1.0)


class GeoScaleField(
    Double3CompoundBaseField[GeoScaleAttrOperator, GeoScalePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = GeoScaleAttrOperator
    PLUG_CLS = GeoScalePlugOperator

    geoScaleX = DoubleField(default_value=1.0)

    geoScaleY = DoubleField(default_value=1.0)

    geoScaleZ = DoubleField(default_value=1.0)


class AxisOffsetPlugOperator(
    DoubleLinear3CompoundBasePlugOperator["AxisOffsetAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisOffset1", "axisOffset1"),
        ("axisOffset2", "axisOffset2"),
        ("axisOffset3", "axisOffset3"),
    )

    axisOffset1 = DoubleLinearField(default_value=0.0)

    axisOffset2 = DoubleLinearField(default_value=0.0)

    axisOffset3 = DoubleLinearField(default_value=0.0)


class AxisOffsetAttrOperator(
    DoubleLinear3CompoundBaseAttrOperator[AxisOffsetPlugOperator]
):
    __slots__ = ()

    axisOffset1 = DoubleLinearField(default_value=0.0)

    axisOffset2 = DoubleLinearField(default_value=0.0)

    axisOffset3 = DoubleLinearField(default_value=0.0)


class AxisOffsetField(
    DoubleLinear3CompoundBaseField[
        AxisOffsetAttrOperator, AxisOffsetPlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = AxisOffsetAttrOperator
    PLUG_CLS = AxisOffsetPlugOperator

    axisOffset1 = DoubleLinearField(default_value=0.0)

    axisOffset2 = DoubleLinearField(default_value=0.0)

    axisOffset3 = DoubleLinearField(default_value=0.0)


class AxisRotatePlugOperator(
    DoubleAngle3CompoundBasePlugOperator["AxisRotateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisRotate1", "axisRotate1"),
        ("axisRotate2", "axisRotate2"),
        ("axisRotate3", "axisRotate3"),
    )

    axisRotate1 = DoubleAngleField(default_value=0.0)

    axisRotate2 = DoubleAngleField(default_value=0.0)

    axisRotate3 = DoubleAngleField(default_value=0.0)


class AxisRotateAttrOperator(
    DoubleAngle3CompoundBaseAttrOperator[AxisRotatePlugOperator]
):
    __slots__ = ()

    axisRotate1 = DoubleAngleField(default_value=0.0)

    axisRotate2 = DoubleAngleField(default_value=0.0)

    axisRotate3 = DoubleAngleField(default_value=0.0)


class AxisRotateField(
    DoubleAngle3CompoundBaseField[
        AxisRotateAttrOperator, AxisRotatePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = AxisRotateAttrOperator
    PLUG_CLS = AxisRotatePlugOperator

    axisRotate1 = DoubleAngleField(default_value=0.0)

    axisRotate2 = DoubleAngleField(default_value=0.0)

    axisRotate3 = DoubleAngleField(default_value=0.0)


class AxisScalePlugOperator(
    Double3CompoundBasePlugOperator["AxisScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("axisScale1", "axisScale1"),
        ("axisScale2", "axisScale2"),
        ("axisScale3", "axisScale3"),
    )

    axisScale1 = DoubleField(default_value=1.0)

    axisScale2 = DoubleField(default_value=1.0)

    axisScale3 = DoubleField(default_value=1.0)


class AxisScaleAttrOperator(
    Double3CompoundBaseAttrOperator[AxisScalePlugOperator]
):
    __slots__ = ()

    axisScale1 = DoubleField(default_value=1.0)

    axisScale2 = DoubleField(default_value=1.0)

    axisScale3 = DoubleField(default_value=1.0)


class AxisScaleField(
    Double3CompoundBaseField[AxisScaleAttrOperator, AxisScalePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = AxisScaleAttrOperator
    PLUG_CLS = AxisScalePlugOperator

    axisScale1 = DoubleField(default_value=1.0)

    axisScale2 = DoubleField(default_value=1.0)

    axisScale3 = DoubleField(default_value=1.0)


class DeformScalePlugOperator(
    Double3CompoundBasePlugOperator["DeformScaleAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("deformScaleX", "deformScaleX"),
        ("deformScaleY", "deformScaleY"),
        ("deformScaleZ", "deformScaleZ"),
    )

    deformScaleX = DoubleField(default_value=1.0)

    deformScaleY = DoubleField(default_value=1.0)

    deformScaleZ = DoubleField(default_value=1.0)


class DeformScaleAttrOperator(
    Double3CompoundBaseAttrOperator[DeformScalePlugOperator]
):
    __slots__ = ()

    deformScaleX = DoubleField(default_value=1.0)

    deformScaleY = DoubleField(default_value=1.0)

    deformScaleZ = DoubleField(default_value=1.0)


class DeformScaleField(
    Double3CompoundBaseField[DeformScaleAttrOperator, DeformScalePlugOperator]
):
    __slots__ = ()

    ATTR_CLS = DeformScaleAttrOperator
    PLUG_CLS = DeformScalePlugOperator

    deformScaleX = DoubleField(default_value=1.0)

    deformScaleY = DoubleField(default_value=1.0)

    deformScaleZ = DoubleField(default_value=1.0)


class DeformQuatPlugOperator(
    QuatCompoundBasePlugOperator["DeformQuatAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("deformQuatX", "deformQuatX"),
        ("deformQuatY", "deformQuatY"),
        ("deformQuatZ", "deformQuatZ"),
        ("deformQuatW", "deformQuatW"),
    )

    deformQuatX = DoubleField(default_value=0.0)

    deformQuatY = DoubleField(default_value=0.0)

    deformQuatZ = DoubleField(default_value=0.0)

    deformQuatW = DoubleField(default_value=1.0)


class DeformQuatAttrOperator(
    QuatCompoundBaseAttrOperator[DeformQuatPlugOperator]
):
    __slots__ = ()

    deformQuatX = DoubleField(default_value=0.0)

    deformQuatY = DoubleField(default_value=0.0)

    deformQuatZ = DoubleField(default_value=0.0)

    deformQuatW = DoubleField(default_value=1.0)


class DeformQuatField(
    QuatCompoundBaseField[DeformQuatAttrOperator, DeformQuatPlugOperator]
):
    __slots__ = ()

    ATTR_CLS = DeformQuatAttrOperator
    PLUG_CLS = DeformQuatPlugOperator

    deformQuatX = DoubleField(default_value=0.0)

    deformQuatY = DoubleField(default_value=0.0)

    deformQuatZ = DoubleField(default_value=0.0)

    deformQuatW = DoubleField(default_value=1.0)


class DeformRotatePlugOperator(
    DoubleAngle3CompoundBasePlugOperator["DeformRotateAttrOperator"]
):
    __slots__ = ()
    CHILD_ATTR_NAMES = (
        ("deformRotateX", "deformRotateX"),
        ("deformRotateY", "deformRotateY"),
        ("deformRotateZ", "deformRotateZ"),
    )

    deformRotateX = DoubleAngleField(default_value=0.0)

    deformRotateY = DoubleAngleField(default_value=0.0)

    deformRotateZ = DoubleAngleField(default_value=0.0)


class DeformRotateAttrOperator(
    DoubleAngle3CompoundBaseAttrOperator[DeformRotatePlugOperator]
):
    __slots__ = ()

    deformRotateX = DoubleAngleField(default_value=0.0)

    deformRotateY = DoubleAngleField(default_value=0.0)

    deformRotateZ = DoubleAngleField(default_value=0.0)


class DeformRotateField(
    DoubleAngle3CompoundBaseField[
        DeformRotateAttrOperator, DeformRotatePlugOperator
    ]
):
    __slots__ = ()

    ATTR_CLS = DeformRotateAttrOperator
    PLUG_CLS = DeformRotatePlugOperator

    deformRotateX = DoubleAngleField(default_value=0.0)

    deformRotateY = DoubleAngleField(default_value=0.0)

    deformRotateZ = DoubleAngleField(default_value=0.0)
