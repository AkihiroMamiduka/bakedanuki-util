# coding: utf-8
"""基準中心と有効な帯幅の判定を値の辞書と実際の本体で照合する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _defaults(shape_type: str) -> dict[str, ctrl_shp.AttributeValue]:
    """Offset Line の判定で監視する値だけを初期値から作る。"""
    fields = ctrl_shp.line_condition_attributes(shape_type, "OffsetLine")
    return {
        name: ctrl_shp.attribute_definition(shape_type, name).default_value
        for name in fields
    }


@pytest.mark.parametrize(
    "name,minimum",
    [
        ("Line", 1e-12),
        ("CrossLine", 1e-12),
        ("CrossLine3Axis", 2e-12),
        ("ColorCrossLine3Axis", 2e-12),
    ],
)
def test_wide_guide(name, minimum):
    """幅や半幅が描画処理の下限以下のときは補助線を無効とする。"""
    assert ctrl_shp.line_condition_attributes(name, "GuideLine") == (
        "wide",
        "wideWidth",
    )
    values = {"wide": False, "wideWidth": 1.0}
    assert not ctrl_shp.line_is_effective(name, "GuideLine", values)
    values["wide"] = True
    for width in (0.0, -1.0, minimum, float("nan"), float("inf")):
        values["wideWidth"] = width
        assert not ctrl_shp.line_is_effective(name, "GuideLine", values)
    values["wideWidth"] = minimum * 1.5
    assert ctrl_shp.line_is_effective(name, "GuideLine", values)


def test_offset_cancellation():
    """全形状で軸方向の移動・面の中点・親空間の移動を相殺する。"""
    for name in ctrl_shp.shape_names():
        values = _defaults(name)
        assert "axisSwap" not in values and "offsetLine" not in values
        assert not ctrl_shp.line_is_effective(name, "OffsetLine", values)
        values.update(offset1P=3.0, offset1N=1.0)
        assert ctrl_shp.line_is_effective(name, "OffsetLine", values)
        values.update(size=2.0, axisOffset1=-3.0, geoOffsetX=1.0)
        assert not ctrl_shp.line_is_effective(name, "OffsetLine", values)
        values["geoOffsetY"] = 2.0
        assert ctrl_shp.line_is_effective(name, "OffsetLine", values)
        values["rootSize"] = 0.0
        assert not ctrl_shp.line_is_effective(name, "OffsetLine", values)


def test_signed_axes_and_scale():
    """軸が重複したら直交する軸を補い、負の倍率も通常の本体では維持する。"""
    values = _defaults("Cube")
    values.update(
        axis1=3,
        axis2=2,
        offset1P=3.0,
        offset1N=1.0,
        axisScale1=-2.0,
        geoScaleY=3.0,
        geoOffsetY=-6.0,
        axisOffset2=0.25,
        geoOffsetZ=-0.25,
    )
    assert not ctrl_shp.line_is_effective("Cube", "OffsetLine", values)
    values["axis2"] = 0
    assert ctrl_shp.line_is_effective("Cube", "OffsetLine", values)


def test_axis_and_geo_rotation():
    """軸空間の回転後に移動し、XYZ 空間の倍率と回転で再び原点に戻す。"""
    values = _defaults("Circle")
    values.update(offset2=2.0, axisRotate1=90.0, geoScaleY=0.0, geoScaleZ=0.0)
    assert not ctrl_shp.line_is_effective("Circle", "OffsetLine", values)
    values["geoScaleZ"] = 1.0
    assert ctrl_shp.line_is_effective("Circle", "OffsetLine", values)
    values.update(axisRotate1=0.0, geoScaleY=1.0, geoRotateX=45.0)
    point = om.MVector(0, 2, 0).rotateBy(
        om.MEulerRotation(
            om.MAngle(45, om.MAngle.kDegrees).asRadians(), 0, 0
        ).asQuaternion()
    )
    values.update(geoOffsetY=-point.y, geoOffsetZ=-point.z)
    assert not ctrl_shp.line_is_effective("Circle", "OffsetLine", values)


@pytest.mark.parametrize(
    "name",
    ("ColorCube", "ColorCornerCube", "ColorCrossLine3Axis", "ColorSphere"),
)
def test_color_body_axes(name):
    """軸カラーでは軸の符号を移動にだけ適用し、本体の XYZ を保つ。"""
    values = _defaults(name)
    values.update(
        axis1=3,
        axis2=4,
        offset2P=3.0,
        offset2N=1.0,
        size=-2.0,
        axisScale1=-3.0,
        axisOffset1=1.0,
        geoScaleY=-2.0,
        geoOffsetY=-10.0,
    )
    assert not ctrl_shp.line_is_effective(name, "OffsetLine", values)
    values["axis1"] = 2
    assert ctrl_shp.line_is_effective(name, "OffsetLine", values)


@pytest.mark.parametrize("deformable", (False, True))
def test_live_conditions_all_shapes(bd_util_nodes, deformable):
    """通常版・変形版で親を再解決せず、監視対象だけで静的な判定を再現する。"""
    for name in ctrl_shp.shape_names():
        parent = cmds.createNode("transform")
        kind = ctrl_shp.shape_definition(name).node_type_for(
            deformable=deformable
        )
        path = cmds.createNode(kind, parent=parent)
        shape = ctrl_shp.main_shape(parent)
        assert shape is not None
        obj = shape.m_obj
        assert not ctrl_shp.line_is_effective(name, "OffsetLine", obj)
        if name in (
            "Line",
            "CrossLine",
            "CrossLine3Axis",
            "ColorCrossLine3Axis",
        ):
            assert not ctrl_shp.line_is_effective(name, "GuideLine", obj)
            cmds.setAttr(path + ".wide", True)
        else:
            assert not ctrl_shp.line_condition_attributes(name, "GuideLine")
        assert ctrl_shp.line_is_effective(name, "GuideLine", obj)

        # 本体を原点から離し、補助線を含めた実際の静的境界との一致を確かめる
        cmds.setAttr(path + ".geoOffsetX", 10.0)
        assert ctrl_shp.line_is_effective(name, "OffsetLine", obj)
        assert ctrl_shp.base_bounds(parent).min.x > 0.0
        cmds.setAttr(path + ".offsetLine", True)
        assert ctrl_shp.base_bounds(parent).min.x == pytest.approx(0.0)
        cmds.setAttr(path + ".axisOffset1", -10.0)
        fields = ctrl_shp.line_condition_attributes(name, "OffsetLine")
        cmds.flushUndo()
        assert not ctrl_shp.line_is_effective(name, "OffsetLine", obj)
        assert not ctrl_shp.line_is_effective(
            name, "OffsetLine", ctrl_shp.get_values(shape, *fields)
        )
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_live_rotation(bd_util_nodes):
    """平面の基準中心を回転し、ノードと度表記の辞書の両方で判定する。"""
    parent = cmds.createNode("transform")
    path = cmds.createNode("bdCtrlShp_Circle", parent=parent)
    shape = ctrl_shp.main_shape(parent)
    assert shape is not None
    fields = ctrl_shp.line_condition_attributes("Circle", "OffsetLine")
    cmds.setAttr(path + ".offset2", 2.0)
    cmds.setAttr(path + ".axisRotate1", 90.0)
    cmds.setAttr(path + ".geoScaleY", 0.0)
    for scale, expected in ((1.0, True), (0.0, False)):
        cmds.setAttr(path + ".geoScaleZ", scale)
        values = ctrl_shp.get_values(shape, *fields)
        for source in (shape.m_obj, values):
            assert (
                ctrl_shp.line_is_effective("Circle", "OffsetLine", source)
                is expected
            )
    with pytest.raises(ValueError):
        ctrl_shp.line_is_effective("Cube", "OffsetLine", shape.m_obj)


def test_reject_invalid_condition():
    """未知の名前や無効なシェイプを拒否し、不足した値は補完しない。"""
    with pytest.raises(ValueError):
        ctrl_shp.line_condition_attributes("Unknown", "OffsetLine")
    with pytest.raises(ValueError):
        ctrl_shp.line_condition_attributes("Cube", "Unknown")
    with pytest.raises(ValueError):
        ctrl_shp.line_is_effective("Cube", "OffsetLine", om.MObject())
    with pytest.raises(KeyError):
        ctrl_shp.line_is_effective("Cube", "OffsetLine", {})
