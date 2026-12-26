# coding: utf-8
"""本体とフォーカスの通常版・変形版を同じ履歴で作成・置換する。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from maya.api import OpenMaya as om

from ..node.nodes import Nodes
from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.transform._core import Transform
from ._order import restore_child_order
from ._reconnect import reconnect_shapes
from .definition import FOCUS_DEFINITION, ShapeDefinition, shape_definition
from .deformation import SCALE_INPUTS, DeformationSettings
from .inspection import (
    ShapeSummary,
    shape_summary,
    unique_controller_summaries,
)
from .operation import delete_planned_shapes, plan_build, preview_order
from .settings import (
    FocusSettings,
    MainSettings,
    MainValueMemory,
    _queue_shape_settings as queue_shape_settings,
)

Settings = MainSettings | FocusSettings
RetainedInputs = Mapping[om.MObjectHandle, DeformationSettings]


@dataclass(frozen=True, slots=True)
class BuildRequest:
    """作成・置換する定義と復元情報。定義なしの場合は既存の本体の版だけを変える。"""

    paths: tuple[str, ...]
    definition: ShapeDefinition | None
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
    value_memory: dict[str, MainValueMemory] | None = None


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
    definition: ShapeDefinition,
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
        suffix = (
            "BDFocusBBShape" if definition.role == "focus" else "BDMainShape"
        )
        name = f":{state.controller_name}{suffix}"

    node_type = definition.node_type_for(deformable=deformable)
    shape = bd_nodes.create.create(node_type, parent=parent, name=name)
    if not isinstance(shape, Shape) or shape.NODE_TYPE != node_type:
        raise TypeError(f"作成したシェイプの型が一致しません: {node_type}")
    return shape


def _place_first(
    bd_nodes: Nodes, state: ShapeSummary, shape: om.MObject
) -> None:
    """先行する transform を動かさず、最初のシェイプの位置に移す。"""
    index = state.first_shape_index
    if index is None:
        raise RuntimeError(f"{state.controller_path} にシェイプがありません。")
    restore_child_order(bd_nodes.modifier_manager, shape, index)


def _inputs_to_restore(
    original: _Original | None,
    definition: ShapeDefinition,
    saved: DeformationSettings,
) -> DeformationSettings | None:
    """変形版同士では現在の切断状態も保ち、軸カラーにない入力だけを補う。"""
    if original is None or not original.settings.deformable:
        return saved
    if (
        definition.has_deform_type
        and isinstance(original.settings, MainSettings)
        and shape_definition(original.settings.shape_type).scale_only
    ):
        links = tuple(
            item
            for item in saved.connections
            if item.destination not in SCALE_INPUTS
        )
        if links:
            return DeformationSettings(saved.deform_type, links)
    return None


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
    focus = request.definition is FOCUS_DEFINITION
    targets = tuple(unique_controller_summaries(request.paths))
    plan = plan_build(
        targets,
        request.definition,
        request.deformable,
        existing_only=request.existing_only,
    )
    plan.preview.warn_skipped()
    plan.preview.raise_for_errors()
    if not plan.preview.would_change:
        return

    # 別の置換対象から値を受け取る場合も、全親の値を切断前に取得する
    records: list[
        tuple[ShapeSummary, _Original | None, Settings | None, ShapeDefinition]
    ] = []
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
        # 版だけを切り替える場合も、親ごとの作成先と退避設定を切断前に照合する
        definition = request.definition
        if definition is None:
            if original is None or not isinstance(
                original.settings, MainSettings
            ):
                raise ValueError("切り替える本体がありません")
            definition = shape_definition(original.settings.shape_type)
        saved = request.settings.get(state.controller_path)
        if (
            isinstance(saved, MainSettings)
            and saved.shape_type != definition.name
        ):
            raise ValueError(f"{definition.name} の本体設定を指定してください")
        records.append((state, original, saved, definition))

    delete_planned_shapes(bd_nodes, plan)
    manager = bd_nodes.modifier_manager
    created: list[
        tuple[Shape, ShapeSummary, _Original | None, Settings | None]
    ] = []
    saved_inputs: list[tuple[om.MObject, DeformationSettings]] = []
    deformable_shapes: list[om.MObject] = []
    for state, original, saved, definition in records:
        deformable = request.deformable
        if deformable is None:
            source = original.settings if original else saved
            deformable = source is not None and source.deformable
        shape = _create(
            bd_nodes, state, original, saved, definition, deformable
        )
        created.append((shape, state, original, saved))
        if deformable:
            deformable_shapes.append(shape.m_obj)
        if deformable and saved is not None and saved.deformation is not None:
            extra = _inputs_to_restore(original, definition, saved.deformation)
            if extra is not None:
                saved_inputs.append((shape.m_obj, extra))

        # None から本体を再作成する親だけ、同じ履歴に補助シェイプも加える
        box = request.focus_settings.get(state.controller_path)
        if (
            box is not None
            and original is None
            and not state.focus_bounding_boxes
        ):
            companion = _create(
                bd_nodes, state, None, box, FOCUS_DEFINITION, box.deformable
            )
            created.append((companion, state, None, box))
            if box.deformable:
                deformable_shapes.append(companion.m_obj)
            if box.deformation is not None:
                saved_inputs.append((companion.m_obj, box.deformation))
    manager.do_it_dag()

    # 全件の子順と、配線の両端に使う新旧対応を先に確定する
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

    def restore_settings(modifier: om.MDGModifier) -> None:
        """先行する DG 変更の反映後に、各シェイプの設定を一度だけ予約する。"""
        records_by_path = request.value_memory
        for shape, state, original, saved in created:
            if original is None and saved is None:
                continue
            path = state.controller_path
            memory = queue_shape_settings(
                shape,
                original.settings if original else None,
                saved,
                fresh_modifier=modifier,
                memory=(
                    records_by_path.get(path)
                    if records_by_path is not None
                    else None
                ),
            )
            if records_by_path is not None and memory is not None:
                records_by_path[path] = memory

    if replacements or request.settings or request.focus_settings:
        manager.queue_dg_modifier(restore_settings)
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
    if deformable_shapes:
        # 登録済みの Maya コマンドもリロード後の監視先へ渡す
        from . import _pending_draw

        _pending_draw.created(deformable_shapes)
