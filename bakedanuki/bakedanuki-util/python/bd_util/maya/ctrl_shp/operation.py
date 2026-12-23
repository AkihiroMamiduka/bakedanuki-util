# coding: utf-8
"""コントローラーごとに必要な変更を判定し、本体とフォーカスを安全に削除する。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Literal

from maya.api import OpenMaya as om

from ..node.nodes import Nodes
from ..node.operator.node.dag.shape.bd_ctrl_shp_cube import BdCtrlShpCube
from ..node.operator.node.dag.transform._core import Transform
from ._connections import (
    ShapeConnection,
    disconnect_error,
    disconnect_shapes,
    shape_connections,
)
from ._user_attributes import user_attributes
from .definition import ShapeDefinition, shape_definition
from .inspection import (
    ControllerInput,
    ShapeState,
    ShapeSummary,
    make_shape_state,
    unique_controller_summaries,
)
from .settings import CubeSettings, queue_cube_settings

__all__ = [
    "ShapeChange",
    "ShapePreview",
    "ShapeQuery",
    "preview_shape",
    "preview_delete_shapes",
    "apply_create_cubes",
    "apply_delete_shapes",
]

_Action = Literal["create", "replace", "delete", "unchanged"]
_Target = tuple[om.MDagPath, ControllerInput, ShapeSummary]
DeleteScope = Literal["all", "focus"]
_Scope = Literal["cube", "all", "focus"]
_CUBE = shape_definition("Cube")


@dataclass(frozen=True, slots=True)
class ShapeChange:
    """1つの親に必要な操作と、実行できない場合の理由。

    Attributes:
        controller_name: ネームスペース付きの短名。
        controller_path: 事前確認時の DAG フルパス。
        action: 作成、置換、削除、変更不要のいずれか。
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


def _protection_reason(shapes: tuple[om.MFnDagNode, ...]) -> str | None:
    """実際に削除する子の追加属性を、シェイプ名と合わせて列挙する。"""
    protected = [
        f"{shape.fullPathName()} ({'、'.join(names)})"
        for shape in shapes
        if (names := user_attributes(shape))
    ]
    if protected:
        return "追加属性を保護します。" + "、".join(protected)
    return None


def _shape_error(shape: om.MFnDagNode) -> str | None:
    """親がローカルでも削除できないシェイプを検出する。"""
    if shape.isFromReferencedFile:
        return f"リファレンスされた {shape.name()} は削除できません。"
    if shape.isLocked:
        return f"{shape.name()} がロックされています。"
    if shape.isInstanced(True):
        return f"複数の親で共有する {shape.name()} は削除できません。"
    return None


def _delete_change(
    path: om.MDagPath,
    state: ShapeSummary,
    shapes: tuple[om.MObject, ...],
    scope: _Scope,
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
        if kind not in (_CUBE.node_type, _CUBE.deformable_node_type):
            return ShapeChange(
                name, full_path, "delete", f"{kind} の削除は未対応です。"
            )

    # 片方でも保護対象なら親ごと残し、他の親の処理を続ける
    nodes = tuple(om.MFnDagNode(obj) for obj in shapes)
    protection = _protection_reason(nodes)
    if protection:
        return ShapeChange(name, full_path, "delete", protection, skipped=True)
    error = _parent_error(path)
    for node in nodes:
        error = error or _shape_error(node)

    # Editor の従来の一時保持で復元できない構成は明示的な削除だけに限定する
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
class _Deletion:
    """一度の事前確認で得た削除対象と、両端が対象の配線も一度だけ含む接続。"""

    preview: ShapePreview
    shapes: tuple[om.MObject, ...]
    connections: tuple[ShapeConnection, ...]


def _plan_deletion(targets: Iterable[_Target], scope: _Scope) -> _Deletion:
    """対象の確定後に配線を一括照会し、保護した親との直接接続も検証する。"""
    changes: list[ShapeChange] = []
    deleting: list[om.MObject] = []
    protected: set[om.MObjectHandle] = set()
    owners: dict[om.MObjectHandle, int] = {}
    for path, _, state in targets:
        mains = tuple(main.m_obj for main in state.main_shapes)
        boxes = state.focus_bounding_boxes
        shapes = boxes if scope == "focus" else mains + boxes
        change = _delete_change(path, state, shapes, scope)
        if change.skipped:
            protected.update(om.MObjectHandle(obj) for obj in mains + boxes)
        elif change.reason is None and shapes:
            deleting.extend(shapes)
            if scope != "cube":
                for obj in shapes:
                    owners[om.MObjectHandle(obj)] = len(changes)
        changes.append(change)

    # 通常版専用の経路では接続があるだけで中止するため再走査しない
    connections = shape_connections(deleting) if owners else ()
    for link in connections:
        ends = (link.source_node, link.destination_node)
        error = disconnect_error(link)
        if any(node in protected for node in ends):
            error = (
                "保護対象の接続を切断できません。"
                f"{link.source.name()} → {link.destination.name()}"
            )
        if error:
            for node in ends:
                if node in owners:
                    index = owners[node]
                    changes[index] = replace(changes[index], reason=error)
    return _Deletion(
        ShapePreview(tuple(changes)), tuple(deleting), connections
    )


def _change(
    path: om.MDagPath, state: ShapeSummary, definition: ShapeDefinition
) -> ShapeChange:
    """既存の本体を優先し、変更する親だけの編集可否を調べる。"""
    name, full_path = state.controller_name, state.controller_path
    if len(state.main_shapes) > 1:
        return ShapeChange(
            name,
            full_path,
            "replace",
            "本体が複数あります。",
        )

    # 同型の再指定では独自の名前、属性、接続をそのまま残す
    if state.main_shapes:
        main = state.main_shapes[0]
        if main.node_type == definition.node_type:
            return ShapeChange(name, full_path, "unchanged")
        return ShapeChange(
            name,
            full_path,
            "replace",
            f"{main.node_type} の置換は未対応です。",
        )

    reason = (
        _parent_error(path)
        if definition.name == "Cube"
        else f"{definition.name} の作成は未対応です。"
    )
    return ShapeChange(name, full_path, "create", reason)


def _preview(
    targets: Iterable[_Target], shape_type: str | None
) -> ShapePreview:
    """単独照会、表示中の各候補、実行直前の検証で同じ基準を使う。"""
    if shape_type is None:
        return _plan_deletion(targets, "cube").preview
    definition = shape_definition(shape_type)
    return ShapePreview(
        tuple(_change(path, state, definition) for path, _, state in targets)
    )


class ShapeQuery:
    """1回の表示更新で、親直下の形状と複数の変更候補を照会する。

    親の実体ごとに最初の指定を採用し、生成時に子を一度だけ調べる。
    選択や Undo 履歴は変更せず、プラグインもロードしない。
    シーンの変更をまたいで保持せず、次の更新では新しく作り直す。
    """

    __slots__ = ("_targets", "_states")

    def __init__(self, *controllers: ControllerInput) -> None:
        """`shape_state` と同じ形式の親を指定順に照会する。省略時は対象なし。"""
        self._targets = tuple(unique_controller_summaries(controllers))
        self._states: tuple[ShapeState, ...] | None = None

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

    def preview_shape(self, *, shape_type: str | None) -> ShapePreview:
        """親直下を再走査せず、候補ごとに必要なロックや接続の確認を行う。

        Args:
            shape_type: 形状名。`None` は削除の事前確認。

        Raises:
            ValueError: 形状名が未定義の場合。
        """
        return _preview(self._targets, shape_type)


def preview_shape(
    *controllers: ControllerInput, shape_type: str | None
) -> ShapePreview:
    """プラグインをロードせず、シーン、選択、Undo 履歴を変えずに事前確認する。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        shape_type: 形状名。`None` は削除の事前確認。通常版 Cube の
            作成・削除に対応し、未対応の変更には理由を返す。

    Returns:
        最初に指定された親の順序で、必要な操作と実行できない理由をまとめた結果。

    Raises:
        ValueError: 形状名が未定義、または親を一意に解決できない場合。
        TypeError: 親が transform 系以外の場合。
    """
    return _preview(unique_controller_summaries(controllers), shape_type)


def preview_delete_shapes(
    *controllers: ControllerInput, scope: DeleteScope
) -> ShapePreview:
    """配線の切断を伴う明示的な削除を、シーンを変更せずに確認する。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は最初の指定だけを使う。
        scope: `"all"` は Cube とフォーカスの両方、`"focus"` はフォーカスのみ。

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


def apply_create_cubes(
    bd_nodes: Nodes,
    paths: tuple[str, ...],
    cube_settings: Mapping[str, CubeSettings] | None = None,
) -> None:
    """全件を再検証し、新規作成した Cube にだけ保存済みの設定を反映する。"""
    targets = tuple(unique_controller_summaries(paths))
    preview = _preview(targets, "Cube")
    preview.raise_for_errors()
    if not preview.would_change:
        return

    # 親の改名を予約しないよう、joint や派生型も検証済みの実体で包む
    restore: list[tuple[BdCtrlShpCube, CubeSettings]] = []
    for (path, _, state), change in zip(targets, preview.changes, strict=True):
        if change.action != "create":
            continue
        parent = Transform(
            bd_nodes.modifier_manager,
            m_obj=path.node(),
            auto_add_attr=False,
        )
        settings = (
            cube_settings.get(state.controller_path) if cube_settings else None
        )
        if settings is None:
            name = f"{state.controller_name}BDMainShape"
        else:
            # 親の改名や名前空間の移動後も、本体の短名は保持する
            namespace, separator, _ = state.controller_name.rpartition(":")
            name = f"{namespace}{separator}{settings.name}"
        cube = bd_nodes.create.bdCtrlShp_Cube(parent=parent, name=f":{name}")
        if settings is not None:
            restore.append((cube, settings))
    bd_nodes.modifier_manager.do_it_dag()

    # 生成後にプラグを取得し、作成と同じ Undo 履歴に値の変更を積む
    if restore:
        for cube, settings in restore:
            queue_cube_settings(cube, settings)
        bd_nodes.modifier_manager.do_it_dg()


def apply_delete_shapes(
    bd_nodes: Nodes, paths: tuple[str, ...], scope: _Scope
) -> None:
    """コマンド内で全件を再確認し、切断と削除を同じ履歴に順に確定する。"""
    if scope not in ("cube", "all", "focus"):
        raise ValueError(f"未定義の削除範囲です: {scope!r}")
    plan = _plan_deletion(unique_controller_summaries(paths), scope)
    plan.preview.warn_skipped()
    plan.preview.raise_for_errors()
    if not plan.shapes:
        return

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
