# coding: utf-8
"""個別形状の定義、役割別の取得結果、変形状態の型を固定する。"""

from typing import assert_type

import bd_util as bdu
from bd_util.maya import ctrl_shp


def check_ctrl_shp(bd_nodes: bdu.Nodes) -> None:
    """リグ構築で使う名前と既存ノードから具体型を辿れることを確認する。"""
    assert_type(ctrl_shp.shape_names(), tuple[str, ...])
    cube = assert_type(
        ctrl_shp.shape_definition("Cube"), ctrl_shp.ShapeDefinition
    )
    assert_type(
        ctrl_shp.definition_for_node_type(cube.deformable_node_type),
        ctrl_shp.ShapeDefinition | None,
    )
    joint = bd_nodes.existing.joint("joint")
    state = assert_type(ctrl_shp.shape_state(joint), ctrl_shp.ShapeState)
    assert_type(
        ctrl_shp.shape_states("ctrl", joint, joint.m_obj),
        tuple[ctrl_shp.ShapeState, ...],
    )
    assert_type(state.controller_name, str)
    assert_type(state.controller_path, str)
    assert_type(state.definition, ctrl_shp.ShapeDefinition | None)
    assert_type(state.shape_type, str | None)
    assert_type(state.deformable, bool | None)
    assert_type(state.has_focus_bounding_box, bool)
    assert_type(state.main_shapes, tuple[bdu.node_types.Shape, ...])
    assert_type(
        state.focus_bounding_boxes,
        tuple[bdu.node_types.BdCtrlShpFocusBoundingBox, ...],
    )
    assert_type(state.main_shape, bdu.node_types.Shape | None)
    assert_type(
        state.focus_bounding_box,
        bdu.node_types.BdCtrlShpFocusBoundingBox | None,
    )
    main = ctrl_shp.main_shape("ctrl")
    assert_type(main, bdu.node_types.Shape | None)
    if isinstance(main, bdu.node_types.BdCtrlShpCube):
        assert_type(main.full_path, str)
        assert_type(main.geoScaleX.get(), float)
    focus = assert_type(
        ctrl_shp.focus_bounding_box(joint),
        bdu.node_types.BdCtrlShpFocusBoundingBox | None,
    )
    if focus is not None:
        assert_type(focus.showShape.get(), bool)
