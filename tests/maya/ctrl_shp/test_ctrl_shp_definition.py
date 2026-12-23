# coding: utf-8
"""個別形状の定義と配布プラグインの対応を確認する。"""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def test_shape_definitions_do_not_load_plugin(maya_cmds, monkeypatch):
    """定義の参照にはプラグインのロードが不要で、同じ定義を共有する。"""

    def reject_load(*args, **kwargs):
        """照会途中のプラグインロードを検出する。"""
        pytest.fail("形状定義の照会で loadPlugin が呼び出されました")

    monkeypatch.setattr(maya_cmds, "loadPlugin", reject_load)
    names = ctrl_shp.shape_names()
    assert isinstance(names, tuple)
    assert names[0] == "Cube"
    assert len(names) == len(set(names))
    cube = ctrl_shp.shape_definition("Cube")
    assert cube == ctrl_shp.ShapeDefinition(
        "Cube", "bdCtrlShp_Cube", "bdCtrlShp_DeformableCube"
    )
    assert ctrl_shp.definition_for_node_type(cube.node_type) is cube
    assert cube.role == "main"
    focus = ctrl_shp.FOCUS_DEFINITION
    assert focus.name == "FocusBoundingBox" and focus.role == "focus"
    assert focus.name not in names
    for deformable in (False, True):
        node_type = focus.node_type_for(deformable=deformable)
        assert ctrl_shp.definition_for_node_type(node_type) is None
        assert (
            ctrl_shp.definition_for_node_type(node_type, include_focus=True)
            is focus
        )
    assert (
        ctrl_shp.definition_for_node_type(
            "bdCtrlShp_Gallery", include_focus=True
        )
        is None
    )
    with pytest.raises(FrozenInstanceError):
        setattr(cube, "name", "Sphere")


def test_all_main_node_types_match_plugin(maya_cmds, bd_util_nodes):
    """配布中の本体型を通常版・変形版の両方から漏れなく逆引きできる。"""
    registered = maya_cmds.pluginInfo(
        bd_util_nodes, query=True, dependNode=True
    )
    expected = {
        node_type
        for node_type in registered
        if node_type.startswith("bdCtrlShp_")
    } - {
        "bdCtrlShp_Gallery",
        "bdCtrlShp_FocusBoundingBox",
        "bdCtrlShp_DeformableFocusBoundingBox",
    }

    actual = set()
    for name in ctrl_shp.shape_names():
        definition = ctrl_shp.shape_definition(name)
        assert definition.name == name
        assert definition.node_type == f"bdCtrlShp_{name}"
        assert definition.deformable_node_type == f"bdCtrlShp_Deformable{name}"
        for deformable in (False, True):
            node_type = definition.node_type_for(deformable=deformable)
            assert ctrl_shp.definition_for_node_type(node_type) is definition
            assert (
                ctrl_shp.definition_for_node_type(
                    node_type, include_focus=True
                )
                is definition
            )
            actual.add(node_type)
    assert actual == expected


@pytest.mark.parametrize(
    "name", ["", "cube", "bdCtrlShp_Cube", "Gallery", "FocusBoundingBox"]
)
def test_undefined_shape_name(name):
    """ノード型名や管理対象外の名前を本体の形状名として受理しない。"""
    with pytest.raises(ValueError):
        ctrl_shp.shape_definition(name)


@pytest.mark.parametrize(
    "node_type",
    [
        "Cube",
        "nurbsCurve",
        "bdCtrlShp_FocusBoundingBox",
        "bdCtrlShp_DeformableFocusBoundingBox",
        "bdCtrlShp_Gallery",
        "bdCtrlShp_Cube1",
        "bdCtrlShp_DeformableUnknown",
    ],
)
def test_non_main_node_type(node_type):
    """本体のノード型名に完全一致しない場合は `None` を返す。"""
    assert ctrl_shp.definition_for_node_type(node_type) is None
