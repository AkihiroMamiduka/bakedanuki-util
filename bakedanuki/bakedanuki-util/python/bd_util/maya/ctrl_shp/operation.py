# coding: utf-8
"""コントローラーごとに必要な変更を判定し、通常版 Cube を作成・削除する。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Literal

from maya.api import OpenMaya as om

from ..node.nodes import Nodes
from ..node.operator.node.dag.shape.bd_ctrl_shp_cube import BdCtrlShpCube
from ..node.operator.node.dag.transform._core import Transform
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
    "apply_create_cubes",
    "apply_delete_cubes",
]

_Action = Literal["create", "replace", "delete", "unchanged"]
_Target = tuple[om.MDagPath, ControllerInput, ShapeSummary]


@dataclass(frozen=True, slots=True)
class ShapeChange:
    """1つの親に必要な操作と、実行できない場合の理由。

    Attributes:
        controller_name: ネームスペース付きの短名。
        controller_path: 事前確認時の DAG フルパス。
        action: 作成、置換、削除、変更不要のいずれか。
        reason: 実行できない理由。問題がなければ `None`。
    """

    controller_name: str
    controller_path: str
    action: _Action
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class ShapePreview:
    """一括操作の事前確認結果。`changes` は重複を除いた指定順で並ぶ。"""

    changes: tuple[ShapeChange, ...]

    @property
    def errors(self) -> tuple[ShapeChange, ...]:
        """変更を妨げる対象と理由を指定順で返す。"""
        return tuple(c for c in self.changes if c.reason is not None)

    @property
    def can_apply(self) -> bool:
        """全対象に問題がなければ `True` を返す。"""
        return not self.errors

    @property
    def would_change(self) -> bool:
        """全体を実行でき、実際に変更する対象があれば `True` を返す。"""
        return self.can_apply and any(
            c.action != "unchanged" for c in self.changes
        )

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


def _delete_error(path: om.MDagPath, state: ShapeSummary) -> str | None:
    """削除により復元できない本体や接続が失われる場合は理由を返す。"""
    if state.focus_bounding_boxes:
        return "FocusBoundingBox を含む構成の削除は未対応です。"
    main = state.main_shapes[0]
    if main.node_type != BdCtrlShpCube.NODE_TYPE:
        return f"{main.node_type} の削除は未対応です。"
    parent_error = _parent_error(path)
    if parent_error:
        return parent_error

    # 親がローカルでも、本体が参照やインスタンスの場合は他の構成に影響する
    shape = om.MFnDagNode(main.m_obj)
    if shape.isFromReferencedFile:
        return "リファレンスされた本体は削除できません。"
    if shape.isLocked:
        return "本体がロックされています。"
    if shape.isInstanced(True):
        return "複数の親で共有する本体は削除できません。"
    connected = shape.getConnections()
    if connected:
        plugs = "、".join(plug.name() for plug in connected)
        return f"本体の接続を復元できません。対象は {plugs} です。"
    return None


def _change(
    path: om.MDagPath, state: ShapeSummary, definition: ShapeDefinition | None
) -> ShapeChange:
    """既存の本体を優先し、変更する親だけの編集可否を調べる。"""
    name, full_path = state.controller_name, state.controller_path
    if len(state.main_shapes) > 1:
        return ShapeChange(
            name,
            full_path,
            "delete" if definition is None else "replace",
            "本体が複数あります。",
        )
    if definition is None:
        if not state.main_shapes and not state.focus_bounding_boxes:
            return ShapeChange(name, full_path, "unchanged")
        return ShapeChange(
            name, full_path, "delete", _delete_error(path, state)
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
    definition = None if shape_type is None else shape_definition(shape_type)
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


def _checked_targets(
    paths: tuple[str, ...], shape_type: str | None
) -> tuple[_Target, ...]:
    """実行直前に全件を検証し、変更が必要な親の経路と状態を返す。"""
    targets = tuple(unique_controller_summaries(paths))
    preview = _preview(targets, shape_type)
    preview.raise_for_errors()
    return tuple(
        target
        for target, change in zip(targets, preview.changes, strict=True)
        if change.action != "unchanged"
    )


def apply_create_cubes(
    bd_nodes: Nodes,
    paths: tuple[str, ...],
    cube_settings: Mapping[str, CubeSettings] | None = None,
) -> None:
    """全件を再検証し、新規作成した Cube にだけ保存済みの設定を反映する。"""
    targets = _checked_targets(paths, "Cube")
    if not targets:
        return

    # 親の改名を予約しないよう、joint や派生型も検証済みの実体で包む
    restore: list[tuple[BdCtrlShpCube, CubeSettings]] = []
    for path, _, state in targets:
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


def apply_delete_cubes(bd_nodes: Nodes, paths: tuple[str, ...]) -> None:
    """全対象を検証してから、親を残して通常版 Cube だけを削除する。"""
    targets = _checked_targets(paths, None)

    # `deleteNode` の予約時点で DAG から外れるため、1件ずつ履歴に確定する
    manager = bd_nodes.modifier_manager
    for _, _, state in targets:
        (main,) = state.main_shapes
        manager.dag_mod.deleteNode(main.m_obj, False)
        manager.do_it_dag()
