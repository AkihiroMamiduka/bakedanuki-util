# coding: utf-8
"""本体とフォーカスの通常版・変形版を同じ履歴で作成・置換する。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from maya.api import OpenMaya as om

from ..node.nodes import Nodes
from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.transform._core import Transform
from . import names
from ._order import restore_child_order
from ._reconnect import reconnect_shapes
from .definition import FOCUS_DEFINITION, shape_definition
from .deformation import DeformationSettings
from .inspection import (
    ShapeSummary,
    shape_summary,
    unique_controller_summaries,
)
from .operation import (
    ShapeRole,
    delete_planned_shapes,
    plan_build,
    preview_order,
)
from .settings import FocusSettings, MainSettings, queue_shape_settings

Settings = MainSettings | FocusSettings
RetainedInputs = Mapping[om.MObjectHandle, DeformationSettings]


@dataclass(frozen=True, slots=True)
class BuildRequest:
    """作成・置換する役割と、同時に復元する各親の設定・旧実体。"""

    paths: tuple[str, ...]
    role: ShapeRole
    existing_only: bool
    deformable: bool | None
    settings: Mapping[str, Settings]
    originals: Mapping[str, om.MObjectHandle] = field(
        default_factory=dict[str, om.MObjectHandle]
    )
    focus_settings: Mapping[str, FocusSettings] = field(
        default_factory=dict[str, FocusSettings]
    )
    focus_originals: Mapping[str, om.MObjectHandle] = field(
        default_factory=dict[str, om.MObjectHandle]
    )
    retained_inputs: RetainedInputs | None = None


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
        (FocusSettings if focus else MainSettings).capture(node),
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
        suffix = "BDFocusBBShape" if focus else "BDMainShape"
        name = f":{state.controller_name}{suffix}"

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


def _place_first(
    bd_nodes: Nodes, state: ShapeSummary, shape: om.MObject
) -> None:
    """先行する transform を動かさず、最初のシェイプの位置に移す。"""
    index = state.first_shape_index
    if index is None:
        raise RuntimeError(f"{state.controller_path} にシェイプがありません。")
    restore_child_order(bd_nodes.modifier_manager, shape, index)


def apply_move_focus_first(bd_nodes: Nodes, paths: tuple[str, ...]) -> None:
    """全件の再確認を済ませてから、位置の違うフォーカスだけを移動する。"""
    targets = tuple(unique_controller_summaries(paths))
    preview = preview_order(targets)
    preview.raise_for_errors()
    for (_, _, state), change in zip(targets, preview.changes, strict=True):
        if change.action == "reorder":
            _place_first(bd_nodes, state, state.focus_bounding_boxes[0])


def apply_build(bd_nodes: Nodes, request: BuildRequest) -> None:
    """全件の設定と接続を切断前に取得し、作成後に値、順序、接続を戻す。"""
    focus = request.role == "focus"
    definition = FOCUS_DEFINITION if focus else shape_definition(names.CUBE)
    # 異なる形状間の引き継ぎに対応するまでは、接続を切る前に対象を限定する
    for saved in request.settings.values():
        if (
            isinstance(saved, MainSettings)
            and saved.shape_type != definition.name
        ):
            raise ValueError(f"{definition.name} の本体設定を指定してください")
    targets = tuple(unique_controller_summaries(request.paths))
    plan = plan_build(
        targets,
        definition,
        request.deformable,
        existing_only=request.existing_only,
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
    created: list[
        tuple[Shape, ShapeSummary, _Original | None, Settings | None]
    ] = []
    saved_inputs: list[tuple[om.MObject, DeformationSettings]] = []
    for state, original, saved in records:
        deformable = request.deformable
        if deformable is None:
            deformable = saved is not None and saved.deformable
        shape = _create(bd_nodes, state, original, saved, focus, deformable)
        created.append((shape, state, original, saved))
        if deformable and saved is not None and saved.deformation is not None:
            saved_inputs.append((shape.m_obj, saved.deformation))

        # None から本体を再作成する親だけ、同じ履歴に補助シェイプも加える
        box = request.focus_settings.get(state.controller_path)
        if (
            box is not None
            and original is None
            and not state.focus_bounding_boxes
        ):
            companion = _create(
                bd_nodes, state, None, box, True, box.deformable
            )
            created.append((companion, state, None, box))
            if box.deformation is not None:
                saved_inputs.append((companion.m_obj, box.deformation))
    manager.do_it_dag()

    # 値を戻してから両端の新旧対応を使い、対象間の接続も一度だけ復元する
    replacements: dict[om.MObjectHandle, om.MObject] = {}
    expired: dict[str, om.MObject] = {}
    for shape, state, original, saved in created:
        if original is not None:
            restore_child_order(manager, shape.m_obj, original.index)
            replacements[original.handle] = shape.m_obj
        else:
            paired = not focus and isinstance(saved, FocusSettings)
            if focus or paired:
                # 作成前に子がなかった親では、本体を含む現在の子順を使う
                current = shape_summary(state.controller) if paired else state
                _place_first(bd_nodes, current, shape.m_obj)
            originals = (
                request.focus_originals if paired else request.originals
            )
            old = originals.get(state.controller_path)
            if old is not None and not old.isValid():
                if old.isAlive():
                    replacements[old] = shape.m_obj
                # 履歴破棄後は設定を戻す途中でも旧実体が消えるため、先に UUID も控える
                if saved is not None and saved.original_uuid:
                    if saved.original_uuid in expired:
                        raise ValueError(
                            "同じ旧シェイプが複数の復元先に指定されています。"
                        )
                    expired[saved.original_uuid] = shape.m_obj
        if original is not None or saved is not None:
            queue_shape_settings(
                shape, original.settings if original else None, saved
            )
    if replacements or request.settings or request.focus_settings:
        manager.do_it_dg()
    warnings = reconnect_shapes(
        manager,
        plan.connections,
        replacements,
        saved_inputs,
        expired,
        request.retained_inputs,
    )
    for warning in warnings:
        om.MGlobal.displayWarning(warning)
