# coding: utf-8
"""変形入力の変更差分を検証し、全親の切断、初期化、再接続を順に確定する。"""

from __future__ import annotations

from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter

from maya import cmds
from maya.api import OpenMaya as om

from ..node.modifier import ModifierManager
from ..node.operator.node.dag.shape._core import Shape
from ._connections import plug_path
from ._deform_defaults import is_default, reset_inputs
from ._deform_source import connect_sources, validate_source
from ._reconnect import reconnect_shapes
from .deformation import (
    COMPONENTS,
    INPUTS,
    DeformConnection,
    DeformationSettings,
    capture_deformation_settings,
)


@dataclass(frozen=True, slots=True)
class InputEdit:
    """同じシェイプ上の直接接続の変更と、入力が残らない末端だけの初期化。"""

    shape: Shape
    before: DeformationSettings
    after: DeformationSettings
    remove: tuple[DeformConnection, ...]
    add: tuple[DeformConnection, ...]
    reset: tuple[str, ...]
    fresh: frozenset[str]

    def check_editable(self) -> None:
        """事前確認と実行直前に同じ変更箇所のロックを検証する。"""
        names = {link.destination for link in (*self.remove, *self.add)}
        names.update(self.reset)
        if self.before.deform_type != self.after.deform_type:
            names.add("deformType")
        _check_editable(om.MFnDagNode(self.shape.m_obj), names)


@dataclass(frozen=True, slots=True)
class MixedInput:
    """混在解消の Undo で、競合していた成分だけの評価順を復元する。"""

    shape: om.MObjectHandle
    group: str
    values: dict[str, float]

    def refresh(self) -> None:
        """配線を戻しても優先側が変わった成分だけ、親、個別入力の順に再評価する。"""
        if not self.shape.isValid():
            return
        node = om.MFnDagNode(self.shape.object())
        children = {
            key: node.findPlug(key, False) for key in COMPONENTS[self.group]
        }
        values = {key: plug.asDouble() for key, plug in children.items()}
        if all(values[k] == value for k, value in self.values.items()):
            return

        # 親と子の両方に直接配線があると、最後に評価した側の値が残る
        cmds.dgdirty(f"{node.fullPathName()}.{self.group}")
        values = {key: plug.asDouble() for key, plug in children.items()}
        for key, value in self.values.items():
            if values[key] == value:
                continue
            src = children[key].sourceWithConversion()
            if src.isNull:
                continue
            path = (
                om.MFnDagNode(src.node()).fullPathName()
                if src.node().hasFn(om.MFn.kDagNode)
                else om.MFnDependencyNode(src.node()).absoluteName()
            )
            cmds.dgdirty(f"{path}.{plug_path(src)}")
            children[key].asDouble()


def mixed_inputs(edits: tuple[InputEdit, ...]) -> list[MixedInput]:
    """既存の混在に触れるときだけ、競合成分の操作直前の評価値を記録する。"""
    result: list[MixedInput] = []
    for edit in edits:
        removed = {c.destination for c in edit.remove}
        if not removed:
            continue
        connected = {c.destination for c in edit.before.connections}
        for group, children in COMPONENTS.items():
            if group not in connected or removed.isdisjoint(
                (group, *children)
            ):
                continue
            if not connected.isdisjoint(children):
                node = om.MFnDagNode(edit.shape.m_obj)
                values = {
                    k: node.findPlug(k, False).asDouble() for k in children
                }
                result.append(
                    MixedInput(
                        om.MObjectHandle(edit.shape.m_obj),
                        group,
                        {
                            k: value
                            for k, value in values.items()
                            if k in connected
                        },
                    )
                )
    return result


def _require_source(link: DeformConnection) -> om.MPlug:
    """退避中の消失と、操作の途中で失った接続元を区別する。"""
    plug = link.source_plug(skip_conversion=False)
    if plug is None:
        raise RuntimeError(
            f"処理中に接続元を失いました。{link.source_name}.{link.source_path}"
        )
    return plug


def check_copy_dependencies(edits: tuple[InputEdit, ...]) -> None:
    """上流にあるコピー先を調べ、複数の親を経由する循環も変更前に拒否する。"""
    targets = {om.MObjectHandle(e.shape.m_obj) for e in edits if e.add}
    graph: TopologicalSorter[om.MObjectHandle] = TopologicalSorter()
    for edit in edits:
        for link in edit.add:
            # 変換ノードや演算ノードの入力まで、実際の接続元プラグから辿る
            src = _require_source(link)
            upstream = om.MItDependencyGraph(
                src,
                om.MFn.kInvalid,
                om.MItDependencyGraph.kUpstream,
                om.MItDependencyGraph.kBreadthFirst,
                om.MItDependencyGraph.kPlugLevel,
                om.MItDependencyGraph.kDependsOn,
            )
            upstream.traversingOverWorldSpaceDependents = True
            while not upstream.isDone():
                node = om.MObjectHandle(upstream.currentPlug().node())
                if node in targets:
                    graph.add(om.MObjectHandle(edit.shape.m_obj), node)
                    upstream.prune()
                upstream.next()
    try:
        graph.prepare()
    except CycleError as error:
        raise ValueError(
            "コピー先を経由する循環接続は作成できません。"
        ) from error


def _check_editable(node: om.MFnDagNode, names: set[str]) -> None:
    """関係しない入力を除き、複合属性の親と子のロックも確認する。"""
    if node.isFromReferencedFile or node.isLocked or node.isInstanced(True):
        raise ValueError(f"{node.fullPathName()} は編集できません。")
    for group, children in COMPONENTS.items():
        if group in names:
            names.update(children)
        elif not names.isdisjoint(children):
            names.add(group)
    for name in names:
        plug = node.findPlug(name, False)
        if plug.isLocked:
            raise ValueError(f"{plug.name()} がロックされています。")
        if name == "deformType" and plug.isDestination:
            raise ValueError(f"{plug.name()} に入力接続があります。")


def prepare_input_edit(
    shape: Shape,
    before: DeformationSettings,
    after: DeformationSettings,
    reset_names: set[str],
    fresh: set[str],
) -> InputEdit | None:
    """新規指定と元の直接接続の復元を区別し、操作全体の変更前に検証する。"""
    node = om.MFnDagNode(shape.m_obj)
    remove = tuple(c for c in before.connections if c not in after.connections)
    add = tuple(c for c in after.connections if c not in before.connections)
    for link in add:
        src = _require_source(link)
        if src.node() == shape.m_obj:
            raise ValueError("変形するシェイプ自身は接続元にできません。")
        if link.destination in fresh:
            validate_source(src, node.findPlug(link.destination, False))

    # 親を切った後は全成分を検討し、残す接続や復元予定の成分には書き込まない
    disconnected: set[str] = set()
    for link in remove:
        name = link.destination
        disconnected.update(COMPONENTS.get(name, (name,)))
    covered: set[str] = set()
    for link in after.connections:
        name = link.destination
        covered.update(COMPONENTS.get(name, (name,)))
    reset = tuple(
        name
        for name in INPUTS
        if name not in covered
        and (
            name in disconnected
            or (
                name in reset_names
                and not is_default(node.findPlug(name, False))
            )
        )
    )
    if (
        not (remove or add or reset)
        and before.deform_type == after.deform_type
    ):
        return None
    edit = InputEdit(
        shape, before, after, remove, add, reset, frozenset(fresh)
    )
    edit.check_editable()
    return edit


def apply_input_edits(
    manager: ModifierManager, edits: tuple[InputEdit, ...]
) -> None:
    """再照会後に全件を一つの履歴で実行し、規定した直接接続の復元を確認する。"""
    for edit in edits:
        if capture_deformation_settings(edit.shape) != edit.before:
            raise RuntimeError(
                "処理中に変形タイプまたは入力が変更されました。"
            )
        edit.check_editable()

    # 一括と成分別が共存する状態を新たに作らないよう、先に全ての切断を確定する
    if any(edit.remove for edit in edits):
        for edit in edits:
            node = om.MFnDependencyNode(edit.shape.m_obj)
            for link in edit.remove:
                dst = node.findPlug(link.destination, False)
                manager.dg_mod.disconnect(_require_source(link), dst)
        manager.do_it_dg()

    defaults: list[om.MPlug] = []
    fresh: list[tuple[om.MPlug, om.MPlug]] = []
    saved: list[tuple[om.MObject, DeformationSettings]] = []
    for edit in edits:
        node = om.MFnDependencyNode(edit.shape.m_obj)
        defaults.extend(node.findPlug(name, False) for name in edit.reset)
        direct: list[DeformConnection] = []
        for link in edit.add:
            if link.destination in edit.fresh:
                src = _require_source(link)
                fresh.append((src, node.findPlug(link.destination, False)))
            else:
                direct.append(link)
        if direct:
            saved.append(
                (
                    edit.shape.m_obj,
                    DeformationSettings(edit.after.deform_type, tuple(direct)),
                )
            )

    # タイプを変えるだけなら他の入力や手入力値には触れない
    if any(e.after.deform_type != e.before.deform_type for e in edits):
        for edit in edits:
            if edit.after.deform_type != edit.before.deform_type:
                node = om.MFnDependencyNode(edit.shape.m_obj)
                manager.dg_mod.newPlugValueInt(
                    node.findPlug("deformType", False), edit.after.deform_type
                )
        manager.do_it_dg()
    if defaults:
        reset_inputs(manager, defaults)

    # 既存経路は変換ノードを含む直接接続、新規指定は Maya の単位変換を使う
    if saved:
        warnings = reconnect_shapes(manager, (), {}, saved)
        if warnings:
            raise RuntimeError("\n".join(warnings))
    if fresh:
        connect_sources(manager, fresh)
    for edit in edits:
        actual = capture_deformation_settings(edit.shape)
        expected = {c.destination for c in edit.after.connections}
        if (
            actual.deform_type != edit.after.deform_type
            or {c.destination for c in actual.connections} != expected
            or any(
                c not in actual.connections
                for c in edit.after.connections
                if c.destination not in edit.fresh
            )
        ):
            raise RuntimeError(
                f"{edit.shape.name} の変形設定を反映できません。"
            )
