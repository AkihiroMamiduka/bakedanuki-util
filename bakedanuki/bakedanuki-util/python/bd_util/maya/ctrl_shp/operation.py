# coding: utf-8
"""コントローラーごとに必要な変更を判定し、実行できる場合だけ本体を作成する。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from maya.api import OpenMaya as om

from ..node.nodes import Nodes
from ..node.operator.node.dag.transform._core import Transform
from .definition import shape_definition
from .inspection import ControllerInput, ShapeState, unique_controller_states

__all__ = [
    "ShapeChange",
    "ShapePreview",
    "preview_shape",
    "apply_create_cubes",
]

_Action = Literal["create", "replace", "delete", "unchanged"]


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


def _change(
    path: om.MDagPath, state: ShapeState, shape_type: str | None
) -> ShapeChange:
    """既存の本体を優先し、変更する親だけの編集可否を調べる。"""
    name, full_path = state.controller_name, state.controller_path
    if len(state.main_shapes) > 1:
        return ShapeChange(
            name,
            full_path,
            "delete" if shape_type is None else "replace",
            "本体が複数あります。",
        )
    if shape_type is None:
        if not state.main_shapes and not state.has_focus_bounding_box:
            return ShapeChange(name, full_path, "unchanged")
        return ShapeChange(name, full_path, "delete", "削除は未対応です。")

    # 同型の再指定では独自の名前、属性、接続をそのまま残す
    main = state.main_shape
    if main is not None:
        if state.shape_type == shape_type and not state.deformable:
            return ShapeChange(name, full_path, "unchanged")
        return ShapeChange(
            name,
            full_path,
            "replace",
            f"{main.NODE_TYPE} の置換は未対応です。",
        )

    parent = om.MFnDagNode(path)
    reason = None
    if shape_type != "Cube":
        reason = f"{shape_type} の作成は未対応です。"
    elif parent.isFromReferencedFile:
        reason = "リファレンスされた親には追加できません。"
    elif parent.isLocked:
        reason = "親がロックされています。"
    elif path.isInstanced():
        reason = "複数の DAG パスを持つ親には追加できません。"
    return ShapeChange(name, full_path, "create", reason)


def preview_shape(
    *controllers: ControllerInput, shape_type: str | None
) -> ShapePreview:
    """プラグインをロードせず、シーン、選択、Undo 履歴を変えずに事前確認する。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        shape_type: 形状名。`None` は削除の事前確認。現在は通常版 Cube の
            新規作成に対応し、置換や削除が必要な場合は理由を返す。

    Returns:
        最初に指定された親の順序で、必要な操作と実行できない理由をまとめた結果。

    Raises:
        ValueError: 形状名が未定義、または親を一意に解決できない場合。
        TypeError: 親が transform 系以外の場合。
    """
    if shape_type is not None:
        shape_definition(shape_type)
    return ShapePreview(
        tuple(
            _change(path, state, shape_type)
            for path, state in unique_controller_states(controllers)
        )
    )


def apply_create_cubes(bd_nodes: Nodes, paths: tuple[str, ...]) -> None:
    """コマンド実行時に全件を再検証し、必要な Cube を1回の DAG 操作で作る。"""
    preview = preview_shape(*paths, shape_type="Cube")
    preview.raise_for_errors()
    if not preview.would_change:
        return

    # joint や派生型も共通の親として包み、既存ノードに属性を追加しない
    for change in preview.changes:
        if change.action != "create":
            continue
        parent = Transform(
            bd_nodes.modifier_manager,
            name=change.controller_path,
            auto_add_attr=False,
        )
        # 絶対名で親と同じ名前空間に置き、兄弟との衝突時は Maya に採番させる
        bd_nodes.create.bdCtrlShp_Cube(
            parent=parent, name=f":{change.controller_name}BDMainShape"
        )
    bd_nodes.modifier_manager.do_it_dag()
