# coding: utf-8
"""通常版 Cube の設定の保持範囲、単位、復元時の検証を確認する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp import (
    MainSettings,
    capture_main_settings,
    get_values,
)
from bd_util.maya.ctrl_shp.settings import queue_shape_settings

pytestmark = pytest.mark.maya


def test_all_cube_settings_and_draw_overrides(bd_util_nodes):
    """独自の保存可能な末端属性と表示設定だけを取得し、追加属性を含めない。"""
    cmds.namespace(add="rig")
    name = cmds.createNode("bdCtrlShp_Cube", name="rig:customBody")
    cmds.addAttr(name, longName="extra", attributeType="double")
    cube = bdu.Nodes().existing.bdCtrlShp_Cube(name)
    settings = capture_main_settings(cube)
    assert settings.name == "customBody"

    # 継承属性では描画オーバーライドの8項目だけを対象にする
    expected = {
        "overrideEnabled",
        "overrideRGBColors",
        "overrideColor",
        "overrideColorR",
        "overrideColorG",
        "overrideColorB",
        "overrideColorA",
        "overrideDisplayType",
    }
    locator = om.MNodeClass("locator")
    fn = om.MFnDependencyNode(cube.m_obj)
    for i in range(fn.attributeCount()):
        attr = fn.attribute(i)
        info = om.MFnAttribute(attr)
        if (
            not info.dynamic
            and info.writable
            and info.storable
            and not locator.hasAttribute(info.name)
            and not fn.findPlug(attr, False).isCompound
        ):
            expected.add(info.name)
    assert set(dict(settings.values)) == expected


def test_queue_settings_keeps_units_and_uses_shared_modifier(bd_util_nodes):
    """表示単位に依存せず、作成元と共通の modifier で変更を取り消せる。"""
    source = cmds.createNode("bdCtrlShp_Cube")
    target = cmds.createNode("bdCtrlShp_Cube")
    bd_nodes = bdu.Nodes()
    original = bd_nodes.existing.bdCtrlShp_Cube(source)
    restored = bd_nodes.existing.bdCtrlShp_Cube(target)
    values = {
        "overrideEnabled": True,
        "overrideRGBColors": True,
        "overrideColor": 15,
        "overrideColorR": 0.25,
        "overrideColorG": 0.5,
        "overrideColorB": 0.75,
        "overrideColorA": 0.5,
        "overrideDisplayType": 2,
        "axis1": 4,
        "offset3N": 11.5,
        "geoRotateZ": 35.0,
        "scale2P1": 2.5,
        "part": True,
        "guideLine": True,
        "transparency": 0.25,
        "drawStyle": 1,
    }
    linear = cmds.currentUnit(query=True, linear=True)
    angle = cmds.currentUnit(query=True, angle=True)
    try:
        # Maya の表示単位を変更した後にも cm、度で値を取り出せる
        cmds.currentUnit(linear="cm", angle="deg")
        for name, value in values.items():
            cmds.setAttr(f"{source}.{name}", value)
        cmds.currentUnit(linear="mm", angle="rad")
        settings = capture_main_settings(original)
        saved = dict(settings.values)
        assert {key: saved[key] for key in values} == pytest.approx(values)
        assert get_values(original, *values) == pytest.approx(values)

        # 予約だけでは実体を変更せず、実行・Undo・Redo を一括で行う
        before = capture_main_settings(restored)
        queue_shape_settings(restored, settings)
        assert capture_main_settings(restored) == before
        bd_nodes.modifier_manager.do_it_dg()
        cmds.currentUnit(linear="cm", angle="deg")
        assert {
            key: cmds.getAttr(f"{target}.{key}") for key in values
        } == pytest.approx(values)
        bd_nodes.modifier_manager.undo_it()
        assert capture_main_settings(restored) == before
        bd_nodes.modifier_manager.redo_it()
        assert capture_main_settings(restored).values == settings.values
    finally:
        cmds.currentUnit(linear=linear, angle=angle)


@pytest.mark.parametrize(
    "name", ["", "a|b", "a:b", "a.b", "a#", "a b", "3body"]
)
def test_invalid_shape_name_is_rejected(new_scene, name):
    """復元時に別の親や名前空間を指定し得る名前を拒否する。"""
    with pytest.raises(ValueError):
        MainSettings(name, (), shape_type="Cube")


@pytest.mark.parametrize(
    "values",
    [
        (("visibility", False),),
        (("localPositionX", 1.0),),
        (("overrideEnabled", 1),),
        (("overrideColor", 32),),
        (("drawStyle", 2),),
        (("size", float("nan")),),
        (("size", 1.0), ("size", 2.0)),
    ],
)
def test_invalid_settings_are_rejected(new_scene, values):
    """対象外の属性、不正な型・範囲、重複を設定の構築時に拒否する。"""
    with pytest.raises((ValueError, TypeError)):
        MainSettings("body", values, shape_type="Cube")
