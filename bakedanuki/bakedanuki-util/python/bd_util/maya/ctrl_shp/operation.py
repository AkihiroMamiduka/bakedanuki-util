# coding: utf-8
"""本体とフォーカスの変更を判定し、置換・削除に共通の切断と削除を行う。"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from typing import Literal

from maya.api import OpenMaya as om

from ..node.nodes import Nodes
from . import names
from ._connections import (
    ConnectionQuery,
    DirectConnection,
    ShapeConnection,
    disconnect_error,
    disconnect_shapes,
    shape_connections,
)
from ._user_attributes import user_attributes
from .definition import (
    FOCUS_DEFINITION,
    ShapeDefinition,
    definition_for_node_type,
    shape_definition,
)
from .deformation import INPUTS, DeformationSettings, settings_from_query
from .inspection import (
    ControllerInput,
    ShapeState,
    ShapeSummary,
    make_shape_state,
    unique_controller_summaries,
)
from .names import ShapeName

__all__ = [
    "ShapeChange",
    "ShapePreview",
    "ShapeQuery",
    "ShapeRole",
    "editable_shape_names",
    "preview_shape",
    "preview_deformable",
    "preview_focus",
    "preview_move_focus_first",
    "preview_delete_shapes",
    "apply_delete_shapes",
]

_Action = Literal["create", "replace", "delete", "reorder", "unchanged"]
_Target = tuple[om.MDagPath, ControllerInput, ShapeSummary]
DeleteScope = Literal["all", "focus"]
ShapeRole = Literal["main", "focus"]
_Scope = Literal["cube", "controller", "all", "focus", "main"]
# 型 ID 順の shape_names() とは別に、形状タイプ欄とアイコンの表示順を揃える
EDITABLE_MAINS: tuple[ShapeName, ...] = (
    names.CUBE,
    names.SPHERE,
    names.OCTAHEDRON,
    names.CYLINDER,
    names.CAPSULE,
    names.SQUARE,
    names.CIRCLE,
    names.DIAMOND,
    names.TRIANGLE,
    names.LINE,
    names.CROSS_LINE,
    names.CROSS_LINE3_AXIS,
    names.COLOR_CUBE,
    names.COLOR_CORNER_CUBE,
    names.COLOR_CROSS_LINE3_AXIS,
    names.COLOR_SPHERE,
    names.ARC_RADIAL,
    names.ARC_AXIAL,
    names.CROSS_ARC_RADIAL,
    names.CROSS_ARC_AXIAL,
    names.ARROW_PLANAR,
    names.SQUARE_ARROW_PLANAR,
    names.DIAMOND_ARROW_PLANAR,
    names.CIRCLE_ARROW_PLANAR,
    names.SQUARE_ARROW_AXIAL,
    names.DIAMOND_ARROW_AXIAL,
    names.CIRCLE_ARROW_AXIAL,
    names.ARROW_SPATIAL,
    names.SQUARE_ARROW_SPATIAL,
    names.DIAMOND_ARROW_SPATIAL,
    names.CIRCLE_ARROW_SPATIAL,
    names.GEAR,
)
_CUBE = shape_definition(names.CUBE)
_EDITABLE_TYPES: dict[str, ShapeName] = {
    shape_definition(name).node_type_for(deformable=deformable): name
    for name in EDITABLE_MAINS
    for deformable in (False, True)
}


def editable_shape_names() -> tuple[ShapeName, ...]:
    """作成・置換できる本体の形状名を、通常版と変形版で共通の表示順に返す。"""
    return EDITABLE_MAINS


@dataclass(frozen=True, slots=True)
class ShapeChange:
    """1つの親に必要な操作と、実行できない場合の理由。

    Attributes:
        controller_name: ネームスペース付きの短名。
        controller_path: 事前確認時の DAG フルパス。
        action: 作成、置換、削除、先頭移動、変更不要のいずれか。
        reason: 中止または除外の理由。問題がなければ `None`。
        skipped: 追加属性を保護するため、この親だけを除外する場合に `True`。
    """

    controller_name: str
    controller_path: str
    action: _Action
    reason: str | None = None
    skipped: bool = False


@dataclass(frozen=True, slots=True)
class ShapePreview:
    """一括操作の事前確認結果。`changes` は重複を除いた指定順で並ぶ。"""

    changes: tuple[ShapeChange, ...]

    @property
    def errors(self) -> tuple[ShapeChange, ...]:
        """一括操作全体を中止する対象と理由を指定順で返す。"""
        return tuple(
            c for c in self.changes if c.reason is not None and not c.skipped
        )

    @property
    def skipped(self) -> tuple[ShapeChange, ...]:
        """追加属性の保護で今回の操作から除外する親を指定順で返す。"""
        return tuple(c for c in self.changes if c.skipped)

    def warn_skipped(self) -> None:
        """操作時に除外する親と、保護するシェイプ・属性名を Maya に警告する。"""
        for change in self.skipped:
            om.MGlobal.displayWarning(
                f"{change.controller_path} を除外しました。{change.reason}"
            )

    @property
    def can_apply(self) -> bool:
        """中止理由がなく、変更対象の全件が除外されていなければ `True`。"""
        return not self.errors and (not self.skipped or self._has_changes())

    def _has_changes(self) -> bool:
        """保護されていない親に変更が必要かを調べる。"""
        return any(
            c.action != "unchanged" and not c.skipped for c in self.changes
        )

    @property
    def would_change(self) -> bool:
        """全体を実行でき、実際に変更する対象があれば `True` を返す。"""
        return not self.errors and self._has_changes()

    def raise_for_errors(self) -> None:
        """実行できない対象があれば親パスと理由をまとめて `ValueError` にする。"""
        errors = self.errors
        if errors:
            details = "\n".join(
                f"{c.controller_path} ({c.controller_name})  {c.reason}"
                for c in errors
            )
            raise ValueError(f"シェイプを変更できません。\n{details}")


def deformable_main_definition(
    node_type: str | None,
) -> ShapeDefinition | None:
    """照会と編集の両方で、置換に対応した変形版本体の定義だけを返す。"""
    if node_type is None or node_type not in _EDITABLE_TYPES:
        return None
    definition = definition_for_node_type(node_type)
    if definition is None or node_type != definition.deformable_node_type:
        return None
    return definition


def _parent_error(path: om.MDagPath) -> str | None:
    """子を追加・削除できない親の理由を返す。"""
    parent = om.MFnDagNode(path)
    if parent.isFromReferencedFile:
        return "リファレンスされた親は編集できません。"
    if parent.isLocked:
        return "親がロックされています。"
    if path.isInstanced():
        return "複数の DAG パスを持つ親は編集できません。"
    return None


def _protection_reason(
    shapes: tuple[om.MFnDagNode, ...],
    type_counts: dict[str, int] | None = None,
    previous: str | None = None,
) -> str | None:
    """実際に削除する子の追加属性を、シェイプ名と合わせて列挙する。"""
    protected = [
        f"{shape.fullPathName()} ({'、'.join(names)})"
        for shape in shapes
        if (names := user_attributes(shape, type_counts))
    ]
    if not protected:
        return previous
    prefix = previous + "、" if previous else "追加属性を保護します。"
    return prefix + "、".join(protected)


def _shape_error(shape: om.MFnDagNode) -> str | None:
    """親がローカルでも削除や並べ替えができないシェイプを検出する。"""
    if shape.isFromReferencedFile:
        return f"リファレンスされた {shape.name()} は変更できません。"
    if shape.isLocked:
        return f"{shape.name()} がロックされています。"
    if shape.isInstanced(True):
        return f"複数の親で共有する {shape.name()} は変更できません。"
    return None


def _include_focus(
    main: ShapeChange, box: om.MObject, type_counts: dict[str, int]
) -> ShapeChange:
    """本体の判定に枠を加える。追加属性による除外をロックより優先する。"""
    node = om.MFnDagNode(box)
    protection = _protection_reason(
        (node,), type_counts, main.reason if main.skipped else None
    )
    if protection:
        return replace(main, reason=protection, skipped=True)
    if not main.reason and (error := _shape_error(node)):
        return replace(main, reason=error)
    return main


def _delete_change(
    path: om.MDagPath,
    state: ShapeSummary,
    shapes: tuple[om.MObject, ...],
    scope: _Scope,
    type_counts: dict[str, int],
) -> ShapeChange:
    """親単位の保護と操作全体の中止を区別し、残す子の属性は調べない。"""
    name, full_path = state.controller_name, state.controller_path
    if not shapes:
        return ShapeChange(name, full_path, "unchanged")
    if len(state.main_shapes) > 1:
        return ShapeChange(name, full_path, "delete", "本体が複数あります。")
    if len(state.focus_bounding_boxes) > 1:
        return ShapeChange(
            name, full_path, "delete", "FocusBoundingBox が複数あります。"
        )
    if scope != "focus" and state.main_shapes:
        kind = state.main_shapes[0].node_type
        if kind not in _EDITABLE_TYPES:
            return ShapeChange(
                name, full_path, "delete", f"{kind} の削除は未対応です。"
            )

    # 片方でも保護対象なら親ごと残し、他の親の処理を続ける
    nodes = tuple(om.MFnDagNode(obj) for obj in shapes)
    protection = _protection_reason(nodes, type_counts)
    if protection:
        return ShapeChange(name, full_path, "delete", protection, skipped=True)
    error = _parent_error(path)
    for node in nodes:
        error = error or _shape_error(node)

    # 本体のない既存フォーカスは、補助シェイプを明示して削除する
    if not error and scope == "controller" and not state.main_shapes:
        error = "本体のない FocusBoundingBox は単独で削除してください。"

    # 旧コマンドを直接実行する場合は、削除範囲の省略で対象を広げない
    if not error and scope == "cube":
        if state.focus_bounding_boxes:
            error = "FocusBoundingBox を含む構成の削除は未対応です。"
        elif nodes[0].typeName != _CUBE.node_type:
            error = f"{nodes[0].typeName} の削除は未対応です。"
        elif connected := nodes[0].getConnections():
            plugs = "、".join(plug.name() for plug in connected)
            error = f"本体の接続を復元できません。対象は {plugs} です。"
    return ShapeChange(name, full_path, "delete", error)


@dataclass(frozen=True, slots=True)
class ShapePlan:
    """変更可否と、実行時に限り退避する削除対象・復元用の配線。"""

    preview: ShapePreview
    shapes: tuple[om.MObject, ...]
    connections: tuple[ShapeConnection, ...]


def _plan_deletion(
    targets: Iterable[_Target],
    scope: _Scope,
    connections_query: ConnectionQuery | None = None,
) -> ShapePlan:
    """対象の確定後に配線を一括照会し、保護した親との直接接続も検証する。"""
    changes: list[ShapeChange] = []
    deleting: list[om.MObject] = []
    protected: set[om.MObjectHandle] = set()
    owners: dict[om.MObjectHandle, int] = {}
    # 切断や削除の通知で拡張属性も変わり得るため、実行時の再確認には渡さない
    type_counts: dict[str, int] = {}
    for path, _, state in targets:
        mains = tuple(main.m_obj for main in state.main_shapes)
        boxes = state.focus_bounding_boxes
        if scope == "focus":
            shapes = boxes
        elif scope == "main":
            shapes = mains
        else:
            shapes = mains + boxes
        change = _delete_change(path, state, shapes, scope, type_counts)
        if change.skipped:
            protected.update(om.MObjectHandle(obj) for obj in mains + boxes)
        elif change.reason is None and shapes:
            if connections_query is None:
                deleting.extend(shapes)
            if scope != "cube":
                for obj in shapes:
                    owners[om.MObjectHandle(obj)] = len(changes)
        changes.append(change)

    # 表示用のプラグは操作に渡さず、実行時だけ切断と復元に必要な情報を残す
    links: Iterable[ShapeConnection | DirectConnection]
    connections = shape_connections(deleting) if deleting and owners else ()
    if connections_query is None:
        links = connections
    else:
        links = connections_query.for_shapes(owners)
    _check_links(changes, owners, protected, links)
    return ShapePlan(
        ShapePreview(tuple(changes)), tuple(deleting), connections
    )


def _check_links(
    changes: list[ShapeChange],
    owners: dict[om.MObjectHandle, int],
    protected: set[om.MObjectHandle],
    links: Iterable[ShapeConnection | DirectConnection],
) -> None:
    """操作ごとの切断対象と保護対象を照合し、該当する親へ中止理由を記録する。"""
    for link in links:
        ends = (link.source_node, link.destination_node)
        error = disconnect_error(link)
        if protected and any(node in protected for node in ends):
            error = (
                "保護対象の接続を切断できません。"
                f"{link.source.name()} → {link.destination.name()}"
            )
        if error:
            for node in ends:
                if node in owners:
                    index = owners[node]
                    changes[index] = replace(changes[index], reason=error)


def _build_change(
    path: om.MDagPath,
    state: ShapeSummary,
    definition: ShapeDefinition | None,
    deformable: bool | None,
    existing_only: bool,
) -> ShapeChange:
    """同型の再指定では独自の名前、追加属性や接続を含めそのまま残す。"""
    name, full_path = state.controller_name, state.controller_path
    if len(state.main_shapes) > 1:
        return ShapeChange(name, full_path, "replace", "本体が複数あります。")
    if definition is None:
        # 版だけの変更では親ごとに元の形状を使い、本体のない親を除く
        if not state.main_shapes:
            return ShapeChange(name, full_path, "unchanged")
        current = state.main_shapes[0].node_type
        definition = definition_for_node_type(current)
        if definition is None or current not in _EDITABLE_TYPES:
            return ShapeChange(
                name, full_path, "replace", f"{current} の置換は未対応です。"
            )
    elif definition.role == "focus":
        boxes = state.focus_bounding_boxes
        if len(boxes) > 1:
            return ShapeChange(
                name, full_path, "replace", "FocusBoundingBox が複数あります。"
            )
        current = om.MFnDagNode(boxes[0]).typeName if boxes else None
    else:
        current = state.main_shapes[0].node_type if state.main_shapes else None

    if current is None:
        if existing_only or (
            definition.role == "focus" and not state.main_shapes
        ):
            return ShapeChange(name, full_path, "unchanged")
        reason = (
            _parent_error(path)
            if definition.role == "focus" or definition.name in EDITABLE_MAINS
            else f"{definition.name} の作成は未対応です。"
        )
        return ShapeChange(name, full_path, "create", reason)

    # 形状名だけで指定された場合、親ごとに通常版と変形版の区別を維持する
    if current in (definition.node_type, definition.deformable_node_type):
        if deformable is None or current == definition.node_type_for(
            deformable=deformable
        ):
            return ShapeChange(name, full_path, "unchanged")
    if definition.role == "main" and (
        definition.name not in EDITABLE_MAINS or current not in _EDITABLE_TYPES
    ):
        return ShapeChange(
            name,
            full_path,
            "replace",
            f"{current} から {definition.name} への置換は未対応です。",
        )
    return ShapeChange(name, full_path, "replace")


def plan_build(
    targets: Iterable[_Target],
    definition: ShapeDefinition | None,
    deformable: bool | None,
    *,
    existing_only: bool,
    connections_query: ConnectionQuery | None = None,
) -> ShapePlan:
    """置換する役割だけ削除可否と接続を調べる。定義なしは本体の版だけ変える。"""
    if (existing_only or deformable is not None) and type(
        deformable
    ) is not bool:
        raise TypeError("deformable には bool を指定してください")
    changes: list[ShapeChange] = []
    replacing: list[_Target] = []
    indices: list[int] = []
    for target in targets:
        path, _, state = target
        change = _build_change(
            path, state, definition, deformable, existing_only
        )
        if change.action == "replace" and not change.reason:
            replacing.append(target)
            indices.append(len(changes))
        changes.append(change)

    if not replacing:
        return ShapePlan(ShapePreview(tuple(changes)), (), ())

    # 追加属性で除外した親と全体を中止する親を、元の指定順へ戻す
    role = definition.role if definition is not None else "main"
    plan = _plan_deletion(replacing, role, connections_query)
    for index, change in zip(indices, plan.preview.changes, strict=True):
        changes[index] = replace(change, action="replace")
    return replace(plan, preview=ShapePreview(tuple(changes)))


def _preview(
    targets: Iterable[_Target],
    shape_type: str | None,
    deformable: bool | None,
    connections_query: ConnectionQuery | None = None,
) -> ShapePreview:
    """単独照会、表示中の各候補、実行直前の検証で同じ基準を使う。"""
    if shape_type is None:
        if deformable is not None:
            raise ValueError("削除時に deformable は指定できません")
        return _plan_deletion(targets, "controller", connections_query).preview
    return plan_build(
        targets,
        shape_definition(shape_type),
        deformable,
        existing_only=False,
        connections_query=connections_query,
    ).preview


def _preview_shapes(
    targets: tuple[_Target, ...], connections: ConnectionQuery
) -> dict[ShapeName | None, ShapePreview]:
    """削除と別形状への変更を親ごとに調べ、同じ形状を残す候補だけ差し替える。"""
    deletions: list[ShapeChange] = []
    builds: list[ShapeChange] = []
    unchanged: dict[ShapeName, dict[int, ShapeChange]] = {}
    unsupported: list[int] = []
    type_counts: dict[str, int] = {}
    first = shape_definition(EDITABLE_MAINS[0])
    # ロックまたは保護対象がある場合だけ、候補ごとに配線の両端を照合し直す
    linked: list[tuple[int, om.MObjectHandle, bool]] = []
    check_links = False
    for index, (path, _, state) in enumerate(targets):
        mains = state.main_shapes
        boxes = state.focus_bounding_boxes
        current = (
            _EDITABLE_TYPES.get(mains[0].node_type)
            if len(mains) == 1
            else None
        )
        if current is not None:
            main = mains[0].m_obj
            check = _delete_change(path, state, (main,), "main", type_counts)
            builds.append(
                ShapeChange(
                    check.controller_name,
                    check.controller_path,
                    "replace",
                    check.reason,
                    check.skipped,
                )
            )
            unchanged.setdefault(current, {})[index] = ShapeChange(
                check.controller_name, check.controller_path, "unchanged"
            )
            # 枠を消すのは None だけ。複数の枠は本体の判定で既に中止している
            deletion = (
                _include_focus(check, boxes[0], type_counts)
                if len(boxes) == 1
                else check
            )
            shapes = (main,) + boxes
        else:
            shapes = tuple(m.m_obj for m in mains) + boxes
            deletion = _delete_change(
                path, state, shapes, "controller", type_counts
            )
            # 空の親は作成先によらず同じ判定。未対応型の理由には候補名が入る
            builds.append(_build_change(path, state, first, None, False))
            if len(mains) == 1:
                unsupported.append(index)
        deletions.append(deletion)
        for pos, obj in enumerate(shapes):
            focus = pos >= len(mains)
            # 枠だけがロック中でも、本体のみの置換には配線の確認が必要
            if (
                deletion.reason
                and not deletion.skipped
                and (focus or builds[-1].reason)
            ):
                continue
            handle = om.MObjectHandle(obj)
            if deletion.skipped:
                check_links = True
                linked.append((index, handle, focus))
            elif links := connections.links(handle):
                if not check_links:
                    check_links = any(link.destination_error for link in links)
                linked.append((index, handle, focus))

    def checked(changes: list[ShapeChange], *, deleting: bool) -> ShapePreview:
        """同型を残す親や枠だけを保護する親が異なるため、両端を照合し直す。"""
        if check_links:
            owners: dict[om.MObjectHandle, int] = {}
            protected: set[om.MObjectHandle] = set()
            for index, handle, focus in linked:
                change = changes[index]
                if change.skipped:
                    protected.add(handle)
                elif not change.reason and (
                    deleting or (not focus and change.action == "replace")
                ):
                    owners[handle] = index
            _check_links(
                changes, owners, protected, connections.for_shapes(owners)
            )
        return ShapePreview(tuple(changes))

    result: dict[ShapeName | None, ShapePreview] = {
        None: checked(deletions, deleting=True)
    }
    # 選択に含まれない形状は全て同じ親を書き換えるため、結果を共有できる
    common: ShapePreview | None = None
    for name in EDITABLE_MAINS:
        if name not in unchanged and common is not None:
            result[name] = common
            continue
        changes = builds.copy()
        for index, same in unchanged.get(name, {}).items():
            changes[index] = same
        for index in unsupported:
            path, _, state = targets[index]
            changes[index] = _build_change(
                path, state, shape_definition(name), None, False
            )
        result[name] = checked(changes, deleting=False)
        if name not in unchanged and not unsupported:
            common = result[name]
    return result


def _preview_deformable(
    targets: Iterable[_Target],
    deformable: bool,
    role: ShapeRole,
    connections_query: ConnectionQuery | None = None,
    *,
    all_removable: bool = False,
) -> ShapePreview:
    """単独照会と表示用の照会で、既存の役割だけを切り替える条件を共有する。"""
    if role not in ("main", "focus"):
        raise ValueError(f"未定義の役割です: {role!r}")
    definition = None if role == "main" else FOCUS_DEFINITION
    # 全件を削除できる場合、片方の版だけを替えても保護対象との配線は生じない
    if all_removable and type(deformable) is bool:
        return ShapePreview(
            tuple(
                _build_change(path, state, definition, deformable, True)
                for path, _, state in targets
            )
        )
    return plan_build(
        targets,
        definition,
        deformable,
        existing_only=True,
        connections_query=connections_query,
    ).preview


def _preview_focus(
    targets: Iterable[_Target],
    enabled: bool,
    connections_query: ConnectionQuery | None = None,
) -> ShapePreview:
    """既存の版を保つ作成と、フォーカス単独の安全な削除を使い分ける。"""
    if type(enabled) is not bool:
        raise TypeError("enabled には bool を指定してください")
    if not enabled:
        return _plan_deletion(targets, "focus", connections_query).preview
    return plan_build(
        targets, FOCUS_DEFINITION, None, existing_only=False
    ).preview


def _move_change(path: om.MDagPath, state: ShapeSummary) -> ShapeChange:
    """既存の子を移動するため、追加属性や接続を切断対象に含めない。"""
    name, full_path = state.controller_name, state.controller_path
    count = len(state.focus_bounding_boxes)
    if count == 0:
        return ShapeChange(name, full_path, "unchanged")
    if count > 1:
        reason = "FocusBoundingBox が複数あります。"
    elif len(state.main_shapes) > 1:
        reason = "本体が複数あります。"
    elif state.focus_is_first:
        return ShapeChange(name, full_path, "unchanged")
    else:
        reason = _parent_error(path) or _shape_error(
            om.MFnDagNode(state.focus_bounding_boxes[0])
        )
    return ShapeChange(name, full_path, "reorder", reason)


def preview_order(targets: Iterable[_Target]) -> ShapePreview:
    """全親の移動可否を、照会時と実行直前に同じ条件で検証する。"""
    return ShapePreview(
        tuple(_move_change(path, state) for path, _, state in targets)
    )


class ShapeQuery:
    """1回の表示更新で、親直下の形状と複数の変更候補を照会する。

    親の実体ごとに最初の指定を採用し、生成時に子を一度だけ調べる。
    直接接続は必要になったシェイプから順に取得し、各候補の判定と
    `DeformInputs.states_for_query()` で共有する。
    `preview_shapes()` で全親の本体と枠を削除可能と確認できた場合に限り、
    同じ照会での版変更と枠削除の判定にもその結果を使う。
    選択や Undo 履歴は変更せず、プラグインもロードしない。
    シーンの変更をまたいで保持せず、次の更新では新しく作り直す。
    """

    __slots__ = ("_targets", "_states", "_connections", "_verified_deletion")

    def __init__(
        self,
        *controllers: ControllerInput,
        share_connections_with: ShapeQuery | None = None,
    ) -> None:
        """親を指定順に照会する。

        Args:
            *controllers: `shape_state` と同じ形式の親。省略時は対象なし。
            share_connections_with: 同じ表示更新内で対象を絞る場合の元の照会。
                直接接続だけを共有し、削除する範囲や保護の判定は共有しない。
        """
        self._targets = tuple(unique_controller_summaries(controllers))
        self._states: tuple[ShapeState, ...] | None = None
        self._verified_deletion: ShapePreview | None = None
        self._connections = (
            ConnectionQuery()
            if share_connections_with is None
            else share_connections_with._connections
        )

    @property
    def summaries(self) -> tuple[ShapeSummary, ...]:
        """`preview_shape` と同じ順で、操作オブジェクトを作らず形状を返す。"""
        return tuple(summary for _, _, summary in self._targets)

    @property
    def states(self) -> tuple[ShapeState, ...]:
        """初回に各親の操作オブジェクトを作り、`summaries` と同じ順で返す。"""
        if self._states is None:
            self._states = tuple(
                make_shape_state(summary, controller)
                for _, controller, summary in self._targets
            )
        return self._states

    def iter_deformations(
        self, *, role: ShapeRole = "main"
    ) -> Iterator[tuple[om.MObject, om.MObject, DeformationSettings]]:
        """指定した役割の変形版だけを、操作オブジェクトを作らずに調べる。

        Args:
            role: 本体は `"main"`、フォーカス範囲は `"focus"`。

        Yields:
            親の実体、シェイプの実体、直接接続を含む変形設定を親の指定順に返す。

        Raises:
            ValueError: 未定義の役割や同じ役割の複数シェイプがある場合。
        """
        if role not in ("main", "focus"):
            raise ValueError(f"未定義の役割です: {role!r}")
        for _, _, summary in self._targets:
            if role == "focus":
                boxes = summary.focus_bounding_boxes
                if not boxes:
                    continue
                if len(boxes) != 1:
                    raise ValueError(
                        f"{summary.controller_path} にFocusBoundingBoxが複数あります"
                    )
                shape = boxes[0]
                definition = FOCUS_DEFINITION
                node = om.MFnDependencyNode(shape)
                if node.typeName != definition.deformable_node_type:
                    continue
            else:
                mains = summary.main_shapes
                if not mains:
                    continue
                if len(mains) != 1:
                    raise ValueError(
                        f"{summary.controller_path} に本体が複数あります"
                    )
                definition = deformable_main_definition(mains[0].node_type)
                if definition is None:
                    continue
                shape = mains[0].m_obj
                node = om.MFnDependencyNode(shape)
            yield (
                summary.controller,
                shape,
                settings_from_query(node, definition, self._connections),
            )

    def preview_shape(
        self, *, shape_type: str | None, deformable: bool | None = None
    ) -> ShapePreview:
        """親直下を再走査せず、形状・変形版の変更に必要な確認を行う。

        Args:
            shape_type: 形状名。`None` は本体と同じ親のフォーカスも削除する。
            deformable: `None` では既存の変形状態を維持する。

        Raises:
            ValueError: 形状名が未定義、または削除時に変形状態を指定した場合。
        """
        return _preview(
            self._targets, shape_type, deformable, self._connections
        )

    def preview_shapes(self) -> dict[ShapeName | None, ShapePreview]:
        """形状選択用に削除と全ての作成・置換候補をまとめて調べる。

        `None`、`editable_shape_names()` の順に、各親の変形状態を維持する
        `preview_shape` と同じ結果を返す。実行直前の再確認には使用しない。
        """
        previews = _preview_shapes(self._targets, self._connections)
        # 除外・中止があると、役割ごとに保護する親や切断する配線が異なる
        deletion = previews[None]
        self._verified_deletion = (
            deletion
            if all(
                c.action == "delete" and c.reason is None and not c.skipped
                for c in deletion.changes
            )
            else None
        )
        return previews

    def preview_deformable(
        self, *, deformable: bool, role: ShapeRole = "main"
    ) -> ShapePreview:
        """親直下を再走査せず、指定した役割の切り替え可否を返す。

        Args:
            deformable: `True` は変形版、`False` は通常版。
            role: `"main"` は本体、`"focus"` はフォーカス範囲。

        Returns:
            指定した役割がない親と同型の親は `unchanged` になる。
        """
        return _preview_deformable(
            self._targets,
            deformable,
            role,
            self._connections,
            all_removable=self._verified_deletion is not None,
        )

    def preview_focus(self, *, enabled: bool) -> ShapePreview:
        """照会済みの親について、フォーカスの作成または単独削除を確認する。"""
        # 全親に枠があるときだけ、親ごとの操作も全削除と同じになる
        if (
            enabled is False
            and self._verified_deletion is not None
            and all(s.focus_bounding_boxes for _, _, s in self._targets)
        ):
            return self._verified_deletion
        return _preview_focus(self._targets, enabled, self._connections)

    def preview_move_focus_first(self) -> ShapePreview:
        """照会時の子の順序を使い、先頭への移動が必要な親と変更可否を返す。"""
        return preview_order(self._targets)


def preview_focus(
    *controllers: ControllerInput, enabled: bool
) -> ShapePreview:
    """シーンを変更せずフォーカスの作成・削除を確認する。

    Args:
        *controllers: 対象の親。重複は最初の指定だけを使う。
        enabled: `True` なら本体がありフォーカスがない場合だけ作成する。
            `False` なら既存のフォーカスだけを削除する。
    """
    return _preview_focus(unique_controller_summaries(controllers), enabled)


def preview_move_focus_first(*controllers: ControllerInput) -> ShapePreview:
    """既存のフォーカスを最初のシェイプにできるか調べる。

    対象のない親と、既に最初のシェイプである親は `unchanged` とする。
    """
    return preview_order(unique_controller_summaries(controllers))


def preview_shape(
    *controllers: ControllerInput,
    shape_type: str | None,
    deformable: bool | None = None,
) -> ShapePreview:
    """プラグインをロードせず、シーン、選択、Undo 履歴を変えずに事前確認する。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        shape_type: `editable_shape_names()` 内の形状名は作成・置換、`None` は本体とフォーカスの削除。
        deformable: `True` は変形版、`False` は通常版。省略時は既存の型を保つ。

    Returns:
        親の指定順で、必要な操作、除外や中止の理由をまとめた結果。

    Raises:
        ValueError: 形状や引数の組が不正、または親を一意に解決できない場合。
        TypeError: 親が transform 系以外、または変形状態の型が不正な場合。
    """
    return _preview(
        unique_controller_summaries(controllers), shape_type, deformable
    )


def preview_deformable(
    *controllers: ControllerInput,
    deformable: bool,
    role: ShapeRole = "main",
) -> ShapePreview:
    """存在する本体またはフォーカスだけの通常版・変形版の切り替えを確認する。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は除く。
        deformable: `True` は変形版、`False` は通常版。
        role: `"main"` は本体、`"focus"` はフォーカス範囲。

    Returns:
        指定した役割がない親と同型の親は `unchanged` になる。

    Raises:
        ValueError: 役割が未定義、または親を一意に解決できない場合。
        TypeError: 親または変形状態の型が不正な場合。
    """
    return _preview_deformable(
        unique_controller_summaries(controllers), deformable, role
    )


def preview_delete_shapes(
    *controllers: ControllerInput, scope: DeleteScope
) -> ShapePreview:
    """配線の切断を伴う明示的な削除を、シーンを変更せずに確認する。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は最初の指定だけを使う。
        scope: `"all"` は本体とフォーカスの両方、`"focus"` はフォーカスのみ。

    Returns:
        追加属性による除外と全体を中止する理由を分けた事前確認結果。

    Raises:
        ValueError: 削除範囲が未定義、または親を特定できない場合。
        TypeError: 親が transform 系以外の場合。
    """
    if scope not in ("all", "focus"):
        raise ValueError(f"未定義の削除範囲です: {scope!r}")
    return _plan_deletion(
        unique_controller_summaries(controllers), scope
    ).preview


def apply_delete_shapes(
    bd_nodes: Nodes,
    paths: tuple[str, ...],
    scope: _Scope,
    *,
    warn_unmanaged: bool = False,
) -> None:
    """コマンド内で全件を再確認し、切断と削除を同じ履歴に順に確定する。"""
    if scope not in ("cube", "controller", "all", "focus"):
        raise ValueError(f"未定義の削除範囲です: {scope!r}")
    plan = _plan_deletion(unique_controller_summaries(paths), scope)
    plan.preview.warn_skipped()
    plan.preview.raise_for_errors()
    # None とフォーカスの OFF では設定に含まれない配線を削除前に区別する
    omitted: list[str] = []
    if warn_unmanaged:
        removed = {om.MObjectHandle(obj) for obj in plan.shapes}
        for link in plan.connections:
            if (
                link.destination_node in removed
                and om.MFnAttribute(link.destination_attr).name in INPUTS
            ):
                continue
            omitted.append(f"{link.source_name} → {link.destination_name}")
    delete_planned_shapes(bd_nodes, plan)
    label = "フォーカス" if scope == "focus" else "シェイプ"
    for endpoints in omitted:
        om.MGlobal.displayWarning(
            f"{endpoints} は変形入力以外の接続のため、{label}の再作成では"
            "復元されません。接続を戻すには削除を Undo してください。"
        )


def delete_planned_shapes(bd_nodes: Nodes, plan: ShapePlan) -> None:
    """削除と置換に共通の、検証済みシェイプの切断・削除を確定する。"""
    if not plan.shapes:
        return

    # 接続や値を変更する前のシェイプを描画対象として確定させる
    from . import _pending_draw

    _pending_draw.removing(plan.shapes)

    # 全対象の切断を Maya に反映するまで削除を予約しない
    manager = bd_nodes.modifier_manager
    disconnect_shapes(manager, plan.shapes, plan.connections)
    for obj in plan.shapes:
        # 切断や他の子の削除に伴う通知で新しい属性や接続が増えた場合も中止する
        node = om.MFnDagNode(obj)
        reason = _shape_error(node) or _protection_reason((node,))
        if reason:
            raise RuntimeError(reason)
        if node.getConnections():
            raise RuntimeError(f"{node.name()} に接続が残っています。")

        # 予約時点で DAG から外れるため、親を残して1件ずつ履歴に確定する
        manager.dag_mod.deleteNode(obj, False)
        manager.do_it_dag()
