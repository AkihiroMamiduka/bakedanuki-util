# coding: utf-8
"""本体とフォーカスの変形入力を編集し、接続方式ごとの情報を一時保持する。"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from weakref import ref

from maya.api import OpenMaya as om

from ..node._selection import node_selection
from ..node.operator.node.dag.shape._core import Shape
from ._deform_command import commit_inputs
from ._deform_edit import InputEdit, mixed_inputs, prepare_input_edit
from ._deform_state import Draft, Memory, Mode, ModeState
from .definition import FOCUS_DEFINITION, shape_definition
from .deformation import (
    COMPONENTS,
    INPUTS,
    DeformConnection,
    DeformationSettings,
    capture_deformation_settings,
)
from .inspection import (
    ControllerInput,
    make_shape_state,
    unique_controller_summaries,
)
from .operation import ShapeRole

__all__ = ["DeformInputs"]


def _destination(name: str) -> None:
    """変形入力以外の属性は変更させない。"""
    if name not in INPUTS:
        raise ValueError(f"変形入力を指定してください: {name!r}")


def _source(value: str | om.MPlug) -> om.MPlug:
    """単一の属性へ解決し、曖昧な名前やワイルドカードを拒否する。"""
    if isinstance(value, om.MPlug):
        if value.isNull or not om.MObjectHandle(value.node()).isValid():
            raise ValueError("有効な接続元を指定してください。")
        return value
    node, _, attr = value.partition(".")
    if not attr or "*" in attr or "?" in attr:
        raise ValueError(
            f"接続元のノード名と属性名を指定してください: {value}"
        )
    node_selection(node)
    selection = om.MSelectionList()
    try:
        selection.add(value)
        if selection.length() != 1:
            raise ValueError(f"接続元を一意に解決できません: {value}")
        return selection.getPlug(0)
    except (RuntimeError, TypeError) as error:
        raise ValueError(f"接続元を取得できません: {value}") from error


class DeformInputs:
    """本体またはフォーカスの変形入力を親ごとに編集する。

    同じインスタンスを使うと、親の実体ごとに非アクティブな方式の配線、
    手動切断した候補、接続元が消失した指定を保持する。シーンには保存しない。
    各操作の親は可変長引数で指定し、同じ実体は最初の1件だけを使う。
    対象の変形版がない親は変更せず、選択からの自動補完も行わない。
    全件を検証してから操作単位で Undo／Redo できるようにする。
    """

    def __init__(self, *, role: ShapeRole = "main") -> None:
        """編集対象の役割を固定し、空の記録から開始する。

        Args:
            role: 本体は `"main"`、フォーカスは `"focus"`。
        """
        if role not in ("main", "focus"):
            raise ValueError(f"未定義の役割です: {role!r}")
        self._role = role
        self._memory: dict[om.MObjectHandle, Memory] = {}

    def _targets(
        self, controllers: tuple[ControllerInput, ...]
    ) -> Iterator[tuple[om.MObjectHandle, str, Shape]]:
        """役割が一致する変形版だけを、親の実体とフルパス付きで返す。"""
        focus = self._role == "focus"
        definition = FOCUS_DEFINITION if focus else shape_definition("Cube")
        for _, controller, summary in unique_controller_summaries(controllers):
            state = make_shape_state(summary, controller)
            shape = state.focus_bounding_box if focus else state.main_shape
            if (
                shape is not None
                and shape.NODE_TYPE == definition.deformable_node_type
            ):
                yield om.MObjectHandle(
                    summary.controller
                ), state.controller_path, shape

    def mode(
        self, controller: ControllerInput, *, group: str
    ) -> ModeState | None:
        """接続方式を照会する。既存の混在はそのまま読み取る。

        Args:
            controller: 変形版を調べる親。
            group: `deformScale`、`deformQuat`、`deformRotate` のいずれか。

        Returns:
            一括は `"compound"`、成分別は `"components"`、両方に接続が
            あれば `"mixed"`。未接続なら前回の選択または一括、対象なしは `None`。
        """
        if group not in COMPONENTS:
            raise ValueError(f"複合の変形入力を指定してください: {group}")
        for handle, _, shape in self._targets((controller,)):
            current = capture_deformation_settings(shape).connection_mode(
                group
            )
            return current or self._memory.get(handle, Memory()).selected.get(
                group, "compound"
            )
        return None

    def candidate(
        self, controller: ControllerInput, *, destination: str
    ) -> DeformConnection | None:
        """手動切断後や接続元消失後の未接続の候補を返す。

        Args:
            controller: 記録を調べる親。
            destination: 入力属性のロングネーム。

        Returns:
            退避中の接続元の情報。直接接続中、未指定または対象なしは `None`。
        """
        _destination(destination)
        for handle, _, shape in self._targets((controller,)):
            current = capture_deformation_settings(shape)
            if not any(
                c.destination == destination for c in current.connections
            ):
                return self._memory.get(handle, Memory()).candidates.get(
                    destination
                )
        return None

    def _apply(
        self,
        controllers: tuple[ControllerInput, ...],
        change: Callable[[Draft, str, Shape], None],
    ) -> None:
        """全件を検証し、成功した場合に限り一時記録も同じ履歴で更新する。"""
        edits: list[InputEdit] = []
        warnings: list[str] = []
        changes: dict[om.MObjectHandle, tuple[Memory, Memory]] = {}
        for handle, path, shape in self._targets(controllers):
            before = capture_deformation_settings(shape)
            original = self._memory.get(handle, Memory())
            draft = Draft(before, original)
            change(draft, path, shape)
            edit = prepare_input_edit(
                shape, before, draft.settings(), draft.reset_names, draft.fresh
            )
            if edit is not None:
                edits.append(edit)
            if draft.memory != original:
                changes[handle] = original, draft.memory
            warnings.extend(f"{path}  {msg}" for msg in draft.warnings)

        # 履歴を残したまま Editor を閉じても呼び出し元を保持しない
        owner = ref(self)
        batch = tuple(edits)
        mixed = mixed_inputs(batch)

        def update(forward: bool) -> None:
            """対象の親だけを更新し、他の親の操作には影響させない。"""
            instance = owner()
            if instance is not None:
                for parent, (old, new) in changes.items():
                    instance._memory[parent] = new if forward else old
            if not forward:
                for item in mixed:
                    item.refresh()

        commit_inputs(batch, update)
        for warning in warnings:
            om.MGlobal.displayWarning(warning)

    def set_type(
        self, *controllers: ControllerInput, deform_type: int
    ) -> None:
        """他のタイプの配線と値を維持し、`deformType` だけを変更する。

        Args:
            *controllers: 対象の親。
            deform_type: Matrix、Scale、Quat、Rotate の順に 0～3。
        """
        DeformationSettings(deform_type)

        def change(draft: Draft, path: str, shape: Shape) -> None:
            """既存の設定のうちタイプだけを変更する。"""
            draft.kind = deform_type

        self._apply(controllers, change)

    def set_mode(
        self, *controllers: ControllerInput, group: str, mode: Mode
    ) -> None:
        """一括と成分別を切り替え、切り替え先を初めて使うときだけ自動変換する。

        混在の場合は選択した側を維持し、反対側だけを退避・切断する。
        配線に変更がない場合は方式だけを記憶し、Undo 履歴を増やさない。

        Args:
            *controllers: 対象の親。
            group: `deformScale`、`deformQuat`、`deformRotate` のいずれか。
            mode: 一括は `"compound"`、成分別は `"components"`。
        """
        if group not in COMPONENTS or mode not in ("compound", "components"):
            raise ValueError(
                f"未対応の変形入力または接続方式です: {group}, {mode}"
            )
        self._apply(
            controllers, lambda draft, path, shape: draft.switch(group, mode)
        )

    def connect(
        self,
        *controllers: ControllerInput,
        destination: str,
        source: str | om.MPlug,
    ) -> None:
        """指定した変形入力に接続し、既存の異なる接続元を置き換える。

        Args:
            *controllers: 対象の親。
            destination: 入力属性のロングネーム。例は `deformScaleX`。
            source: `driver.scaleX` などの属性名またはプラグ。`deformRotateOrder`
                にノード名だけを渡した場合は `rotateOrder` を使う。

        Raises:
            ValueError: 接続元や入力が不正、ロック中、または方式が混在している場合。
            RuntimeError: 接続に失敗した場合。実行済みの変更を戻す。
        """
        _destination(destination)
        if (
            destination == "deformRotateOrder"
            and isinstance(source, str)
            and "." not in source
        ):
            source = f"{source}.rotateOrder"
        src = _source(source)

        def change(draft: Draft, path: str, shape: Shape) -> None:
            """変換ノードを介した同じ入力の再指定は新しい変換を作らない。"""
            if destination in draft.links:
                dst = om.MFnDependencyNode(shape.m_obj).findPlug(
                    destination, False
                )
                if dst.source() == src or dst.sourceWithConversion() == src:
                    return
            draft.connect(destination, src)

        self._apply(controllers, change)

    def disconnect(
        self, *controllers: ControllerInput, destination: str
    ) -> None:
        """指定した直接接続だけを切り、初期化して候補を残す。

        Args:
            *controllers: 対象の親。
            destination: 一括または各成分などの入力名。未接続なら変更しない。
        """
        _destination(destination)
        self._apply(
            controllers,
            lambda draft, path, shape: draft.disconnect(destination),
        )

    def reconnect(
        self, *controllers: ControllerInput, destination: str
    ) -> None:
        """手動切断した入力を、元の変換経路を含めて再接続する。

        Args:
            *controllers: 対象の親。
            destination: 入力名。候補なし、または既に直接接続中なら変更しない。
        """
        _destination(destination)
        self._apply(
            controllers,
            lambda draft, path, shape: draft.reconnect(destination),
        )

    def reset(
        self, *controllers: ControllerInput, destination: str | None = None
    ) -> None:
        """接続、手入力値、候補を初期化する。変形タイプは維持する。

        Args:
            *controllers: 対象の親。
            destination: 入力名。複合親は各子を含み、`None` は全変形入力。
        """
        if destination is not None:
            _destination(destination)
        self._apply(
            controllers, lambda draft, path, shape: draft.reset(destination)
        )

    def restore(
        self,
        *controllers: ControllerInput,
        settings: Mapping[str, DeformationSettings],
    ) -> None:
        """全タイプの入力と変形タイプを復元し、接続元がない入力は初期化する。

        Args:
            *controllers: 対象の親。
            settings: 現在の親のフルパスから退避した設定への対応。指定のない親は維持する。

        Raises:
            ValueError: 一括と成分別の混在を新たに作る設定を渡した場合。
        """

        def change(draft: Draft, path: str, shape: Shape) -> None:
            """指定した親にだけ設定を復元する。"""
            if path in settings:
                draft.restore(settings[path])

        self._apply(controllers, change)
