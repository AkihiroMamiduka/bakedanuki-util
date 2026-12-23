# coding: utf-8
"""本体とフォーカスの通常版・変形版を同じ履歴で作成・置換する。"""

from __future__ import annotations

from dataclasses import dataclass

from maya.api import OpenMaya as om

from ..node.nodes import Nodes
from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.transform._core import Transform
from ._order import restore_child_order
from ._reconnect import reconnect_shapes
from .definition import FOCUS_DEFINITION, shape_definition
from .deformation import DeformationSettings
from .inspection import ShapeSummary, unique_controller_summaries
from .operation import ShapeRole, delete_planned_shapes, plan_build
from .settings import CubeSettings, FocusSettings, queue_shape_settings

Settings = CubeSettings | FocusSettings


@dataclass(frozen=True, slots=True)
class BuildRequest:
    """既存の役割だけを切り替えるか、本体の新規作成も許可するかを指定する。"""

    paths: tuple[str, ...]
    existing_role: ShapeRole | None
    deformable: bool | None
    settings: dict[str, Settings]


@dataclass(frozen=True, slots=True)
class _Original:
    """切断・削除の前にだけ取得できる置換元の情報。"""

    handle: om.MObjectHandle
    name: str
    index: int
    settings: Settings


def _capture(bd_nodes: Nodes, state: ShapeSummary, focus: bool) -> _Original:
    """親以外の名前空間にあるシェイプも絶対名と全子内の位置で戻す。"""
    obj = (
        state.focus_bounding_boxes[0] if focus else state.main_shapes[0].m_obj
    )
    node = bd_nodes.existing(obj)
    if not isinstance(node, Shape):
        raise TypeError("置換元がシェイプではありません。")
    parent = om.MFnDagNode(state.controller)
    return _Original(
        om.MObjectHandle(obj),
        om.MFnDagNode(obj).absoluteName(),
        next(i for i in range(parent.childCount()) if parent.child(i) == obj),
        (FocusSettings if focus else CubeSettings).capture(node),
    )


def _create(
    bd_nodes: Nodes,
    state: ShapeSummary,
    original: _Original | None,
    saved: Settings | None,
    focus: bool,
    deformable: bool,
) -> Shape:
    """既存名を優先し、新規作成時だけ親の名前空間を使う。"""
    parent = Transform(
        bd_nodes.modifier_manager, m_obj=state.controller, auto_add_attr=False
    )
    if original is not None:
        name = original.name
    elif saved is not None:
        namespace, sep, _ = state.controller_name.rpartition(":")
        name = f":{namespace}{sep}{saved.name}"
    else:
        name = f":{state.controller_name}BDMainShape"

    create = bd_nodes.create
    if focus:
        if deformable:
            return create.bdCtrlShp_DeformableFocusBoundingBox(
                parent=parent, name=name
            )
        return create.bdCtrlShp_FocusBoundingBox(parent=parent, name=name)
    if deformable:
        return create.bdCtrlShp_DeformableCube(parent=parent, name=name)
    return create.bdCtrlShp_Cube(parent=parent, name=name)


def apply_build(bd_nodes: Nodes, request: BuildRequest) -> None:
    """全件の設定と接続を切断前に取得し、作成後に値、順序、接続を戻す。"""
    focus = request.existing_role == "focus"
    targets = tuple(unique_controller_summaries(request.paths))
    plan = plan_build(
        targets,
        FOCUS_DEFINITION if focus else shape_definition("Cube"),
        request.deformable,
        existing_only=request.existing_role is not None,
    )
    plan.preview.warn_skipped()
    plan.preview.raise_for_errors()
    if not plan.preview.would_change:
        return

    # 別の置換対象から値を受け取る場合も、全親の値を切断前に取得する
    records: list[tuple[ShapeSummary, _Original | None, Settings | None]] = []
    for (_, _, state), change in zip(
        targets, plan.preview.changes, strict=True
    ):
        if change.skipped or change.action == "unchanged":
            continue
        original = (
            _capture(bd_nodes, state, focus)
            if change.action == "replace"
            else None
        )
        records.append(
            (state, original, request.settings.get(state.controller_path))
        )

    delete_planned_shapes(bd_nodes, plan)
    manager = bd_nodes.modifier_manager
    created: list[tuple[Shape, _Original | None, Settings | None]] = []
    saved_inputs: list[tuple[om.MObject, DeformationSettings]] = []
    for state, original, saved in records:
        deformable = request.deformable
        if deformable is None:
            deformable = saved is not None and saved.deformable
        shape = _create(bd_nodes, state, original, saved, focus, deformable)
        created.append((shape, original, saved))
        if deformable and saved is not None and saved.deformation is not None:
            saved_inputs.append((shape.m_obj, saved.deformation))
    manager.do_it_dag()

    # 値を戻してから両端の新旧対応を使い、対象間の接続も一度だけ復元する
    replacements: dict[om.MObjectHandle, om.MObject] = {}
    for shape, original, saved in created:
        if original is not None:
            restore_child_order(manager, shape.m_obj, original.index)
            replacements[original.handle] = shape.m_obj
        if original is not None or saved is not None:
            queue_shape_settings(
                shape, original.settings if original else None, saved
            )
    if replacements or request.settings:
        manager.do_it_dg()
    warnings = reconnect_shapes(
        manager, plan.connections, replacements, saved_inputs
    )
    for warning in warnings:
        om.MGlobal.displayWarning(warning)
