# coding: utf-8
"""本体とフォーカスの変形入力を編集し、接続方式ごとの情報を一時保持する。"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from weakref import ref

from maya.api import OpenMaya as om

from ..node._selection import node_selection
from ..node.operator.node.dag.shape._core import Shape
from ._connections import same_plug
from ._deform_edit import (
    InputEdit,
    apply_input_edits,
    check_copy_dependencies,
    mixed_inputs,
    prepare_input_edit,
)
from ._deform_state import Draft, Memory, Mode, ModeState
from ._edit_command import DEFORM_COMMAND, commit_edit
from .deformation import (
    COMPONENTS,
    INPUTS,
    SCALE_INPUTS,
    SCALE_TYPE,
    DeformConnection,
    DeformationSettings,
    capture_deformation_settings,
    read_deformation,
)
from .inspection import (
    ControllerInput,
    ShapeState,
    ShapeSummary,
    make_shape_state,
    unique_controller_summaries,
)
from .operation import (
    ShapeQuery,
    ShapeRole,
    deformable_definition,
    deformable_main_definition,
)

__all__ = ["DeformInputs", "DeformInputState"]


def _destination(name: str) -> None:
    """変形入力以外の属性は変更させない。"""
    if name not in INPUTS:
        raise ValueError(f"変形入力を指定してください: {name!r}")


def _required_source(value: object) -> str | om.MPlug:
    """単独の connect に誤って渡された None を明示消去として扱わない。"""
    if not isinstance(value, (str, om.MPlug)):
        raise TypeError("接続元には属性名またはプラグを指定してください。")
    return value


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


@dataclass(frozen=True, slots=True)
class DeformInputState:
    """変形入力の配線と一時保持情報を、同じ照会時点でまとめた結果。

    `DeformInputs.states()` または `states_for_query()` から取得し、
    シーンや設定の変更後は取り直す。

    Attributes:
        shape: 対象の変形版シェイプの実体。
        settings: 変形タイプと全タイプの直接接続。
        scale_only: 変形タイプが Scale 固定で、他の入力を持たない場合は真。
    """

    shape: om.MObject
    settings: DeformationSettings
    _memory: Memory = field(repr=False)
    scale_only: bool = False

    def mode(self, group: str) -> ModeState:
        """複合入力の接続方式を返す。未接続なら前回の選択または一括。"""
        return self.settings.connection_mode(
            group
        ) or self._memory.selected.get(group, "compound")

    def candidate(self, destination: str) -> DeformConnection | None:
        """手動切断後などの候補を返す。直接接続中や候補なしなら `None`。"""
        _destination(destination)
        if self.scale_only and destination not in SCALE_INPUTS:
            return None
        if any(
            c.destination == destination for c in self.settings.connections
        ):
            return None
        link = self._memory.candidates.get(destination)
        return link.remap_source() if link is not None else None


@dataclass(frozen=True, slots=True)
class _Target:
    """親の実体と両シェイプの照会結果を、同じ編集の中で使い回す。"""

    parent: om.MObjectHandle
    state: ShapeState
    shape: Shape

    @property
    def scale_only(self) -> bool:
        """フォーカスは本体の種類によらず全ての入力を持つ。"""
        definition = deformable_main_definition(self.shape.NODE_TYPE)
        return definition is not None and definition.scale_only


def _deformable_shape(state: ShapeState, role: ShapeRole) -> Shape | None:
    """指定した役割で変形入力を編集できるシェイプだけを返す。"""
    if role == "focus":
        return state.focus_bounding_box if state.focus_deformable else None
    shape = state.main_shape
    if shape is None or deformable_main_definition(shape.NODE_TYPE) is None:
        return None
    return shape


class DeformInputs:
    """本体またはフォーカスの変形入力を親ごとに編集する。

    同じインスタンスを使うと、親の実体ごとに非アクティブな方式の配線、
    手動切断した候補、接続元が消失した指定を保持する。シーンには保存しない。
    各操作の親は可変長引数で指定し、同じ実体は最初の1件だけを使う。
    対象の変形版がない親は変更せず、選択からの自動補完も行わない。
    軸カラーの本体は Scale 入力だけを編集し、他の入力への操作は無視する。
    全件を検証してから操作単位で Undo／Redo できるようにする。
    """

    def __init__(self, *, role: ShapeRole = "main") -> None:
        """編集対象の役割を固定し、空の記録から開始する。

        Args:
            role: 本体は `"main"`、フォーカスは `"focus"`。
        """
        if role not in ("main", "focus"):
            raise ValueError(f"未定義の役割です: {role!r}")
        self._role: ShapeRole = role
        self._memory: dict[om.MObjectHandle, Memory] = {}

    def _targets(
        self, controllers: tuple[ControllerInput, ...]
    ) -> Iterator[_Target]:
        """役割が一致する変形版だけを、親の実体とフルパス付きで返す。"""
        for _, controller, summary in unique_controller_summaries(controllers):
            state = make_shape_state(summary, controller)
            shape = _deformable_shape(state, self._role)
            if shape is not None:
                yield _Target(
                    om.MObjectHandle(summary.controller), state, shape
                )

    def states(
        self, *controllers: ControllerInput
    ) -> tuple[DeformInputState, ...]:
        """変形版ごとに一度の配線照会で接続方式と再接続候補を取得する。

        Args:
            *controllers: 指定順に照会する親。重複時は先頭だけを使う。

        Returns:
            指定した役割の変形版がある親だけの結果。指定がなければ空。
        """
        # 編集では毎回作業用コピーと差し替えるため、取得時の記録を参照できる
        return tuple(
            DeformInputState(
                target.shape.m_obj,
                capture_deformation_settings(target.shape),
                self._memory.get(target.parent, Memory()),
                target.scale_only,
            )
            for target in self._targets(controllers)
        )

    def states_for_query(
        self, query: ShapeQuery
    ) -> tuple[DeformInputState, ...]:
        """形状の事前確認と同じ直接接続から、表示用の変形設定を取得する。

        Args:
            query: 今回の表示更新で作成した照会。シーン変更後は作り直す。

        Returns:
            `states()` と同じく、対象の変形版がある親だけの設定と一時保持情報。
            追加属性などで事前確認から除外したシェイプも表示対象に含める。

        Raises:
            ValueError: 同じ役割のシェイプが複数あり、一意に決まらない場合。
        """
        states: list[DeformInputState] = []
        for parent, shape, settings in query.iter_deformations(
            role=self._role
        ):
            # 他のタイプを選べる本体も Scale を使うため、型で区別する
            scale_only = False
            if self._role == "main" and settings.deform_type == SCALE_TYPE:
                definition = deformable_main_definition(
                    om.MFnDependencyNode(shape).typeName
                )
                scale_only = definition is not None and definition.scale_only
            states.append(
                DeformInputState(
                    shape,
                    settings,
                    self._memory.get(om.MObjectHandle(parent), Memory()),
                    scale_only,
                )
            )
        return tuple(states)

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
        states = self.states(controller)
        if not states or (states[0].scale_only and group not in SCALE_INPUTS):
            return None
        return states[0].mode(group)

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
        states = self.states(controller)
        return states[0].candidate(destination) if states else None

    def remap_sources(
        self, replacements: Mapping[om.MObjectHandle, om.MObjectHandle]
    ) -> None:
        """シェイプの置換後、退避中の配線と切断候補の接続元を更新する。

        Args:
            replacements: 置換に成功したシェイプの旧実体から新実体への対応。
                シーン上の接続や Undo 履歴は変更しない。
        """
        if not replacements:
            return
        for parent, old in self._memory.items():
            # 操作履歴が持つ記録と現在の記録を分離する
            memory = old.copy()
            for key, links in old.saved.items():
                memory.saved[key] = tuple(
                    link.remap_source(replacements) for link in links
                )
            for name, link in old.candidates.items():
                memory.candidates[name] = link.remap_source(replacements)
            self._memory[parent] = memory

    def remember_restored(
        self,
        *controllers: ControllerInput,
        settings: Mapping[str, DeformationSettings],
    ) -> None:
        """変形版への置換後、復元できなかった配線を未接続の候補として記憶する。

        置換が成功した直後に呼び出す。実際の直接接続を優先し、入力が
        全て失われた場合も退避時の一括・成分別の選択を保つ。他の方式の
        退避内容や手動で切断した候補を維持し、シーンや Undo 履歴を変えない。

        Args:
            *controllers: 変形版に戻した親。
            settings: 現在の親のフルパスと置換時に渡した変形設定の対応。
                指定のない親は記録を変更しない。
        """
        self.remember_restored_for_summaries(
            *(s for _, _, s in unique_controller_summaries(controllers)),
            settings=settings,
        )

    def remember_restored_for_summaries(
        self,
        *summaries: ShapeSummary,
        settings: Mapping[str, DeformationSettings],
    ) -> None:
        """置換直後の実体を使い、親を再走査せずに再接続候補を記憶する。

        Args:
            *summaries: 置換後に取得した一意な親ごとの照会結果。
                置換前の結果は同名でも使用しない。
            settings: 現在の親のフルパスと退避した変形設定の対応。
                指定した親の変形版だけ実際の入力を読み直す。

        Raises:
            ValueError: 対象が複数ある場合や、照会後に削除された場合。
        """
        updates: dict[om.MObjectHandle, Memory] = {}
        for summary in summaries:
            shape = summary.shape_for_role(self._role)
            saved = settings.get(summary.controller_path)
            if shape is None or saved is None:
                continue
            definition = deformable_definition(shape.node_type)
            if definition is None:
                continue
            if definition.scale_only:
                saved = saved.for_scale()
            current = read_deformation(
                om.MFnDependencyNode(shape.m_obj), definition
            )
            parent = om.MObjectHandle(summary.controller)
            memory = self._memory.get(parent, Memory()).copy()

            # 実際に接続された入力は以前の候補が再び現れないようにする
            for link in saved.connections:
                memory.candidates[link.destination] = link
            for link in current.connections:
                memory.candidates.pop(link.destination, None)
            for group in COMPONENTS:
                mode = current.connection_mode(group) or saved.connection_mode(
                    group
                )
                if mode in ("compound", "components"):
                    memory.selected[group] = mode
            updates[parent] = memory

        # 全件の照合に成功してから、操作履歴が参照する以前の記録と入れ替える
        self._memory.update(updates)

    def _apply(
        self,
        controllers: tuple[ControllerInput, ...],
        change: Callable[[Draft, _Target], None],
        *,
        check_dependencies: bool = False,
    ) -> None:
        """全件を検証し、成功した場合に限り一時記録も同じ履歴で更新する。"""
        edits: list[InputEdit] = []
        warnings: list[str] = []
        changes: dict[om.MObjectHandle, tuple[Memory, Memory]] = {}
        for target in self._targets(controllers):
            before = capture_deformation_settings(target.shape)
            original = self._memory.get(target.parent, Memory())
            draft = Draft(before, original, scale_only=target.scale_only)
            change(draft, target)
            edit = prepare_input_edit(
                target.shape,
                before,
                draft.settings(),
                draft.reset_names,
                draft.fresh,
            )
            if edit is not None:
                edits.append(edit)
            if draft.memory != original:
                changes[target.parent] = original, draft.memory
            warnings.extend(
                f"{target.state.controller_path}  {msg}"
                for msg in draft.warnings
            )

        # 履歴を残したまま Editor を閉じても呼び出し元を保持しない
        owner = ref(self)
        batch = tuple(edits)
        if check_dependencies:
            check_copy_dependencies(batch)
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

        if batch:
            commit_edit(
                DEFORM_COMMAND,
                lambda bd_nodes: apply_input_edits(
                    bd_nodes.modifier_manager, batch
                ),
                update,
            )
        else:
            update(True)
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

        def change(draft: Draft, target: _Target) -> None:
            """既存の設定のうちタイプだけを変更する。"""
            if not draft.scale_only:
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
            controllers, lambda draft, target: draft.switch(group, mode)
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
        self.set_sources(
            *controllers, sources={destination: _required_source(source)}
        )

    def set_sources(
        self,
        *controllers: ControllerInput,
        sources: Mapping[str, str | om.MPlug | None],
    ) -> None:
        """複数入力を同じ操作で接続または消去し、一度の Undo で戻せるようにする。

        Args:
            *controllers: 同じ指定を適用する親。
            sources: 入力のロングネームと `connect()` と同じ接続元の対応。
                `None` はその入力の接続と再接続候補を消し、値を初期化する。
                反対の方式の退避情報は維持する。未指定の入力は変更しないが、
                方式をまたぐ接続時は従来どおり反対の方式の接続を退避する。

        Raises:
            ValueError: 同じ親と子の同時指定、不正な属性や接続方式、ロック。
            RuntimeError: 接続の失敗。実行した変更は全件を戻す。
        """
        if not sources:
            return
        for group, children in COMPONENTS.items():
            if group in sources and any(name in sources for name in children):
                raise ValueError(
                    f"{group} の一括と成分別は同時に指定できません。"
                )

        # 全ての対象へ渡す前に、接続元の指定を一度だけ解決する
        resolved: dict[str, om.MPlug | None] = {}
        for destination, source in sources.items():
            _destination(destination)
            if (
                destination == "deformRotateOrder"
                and isinstance(source, str)
                and "." not in source
            ):
                source = f"{source}.rotateOrder"
            resolved[destination] = None if source is None else _source(source)

        def change(draft: Draft, target: _Target) -> None:
            """方式の切り替えと接続を先に済ませてから、明示された欄を消去する。"""
            node = om.MFnDependencyNode(target.shape.m_obj)
            for name, src in resolved.items():
                if src is None:
                    continue
                # 変換ノードを介した同じ入力の再指定は新しい変換を作らない
                if name in draft.links:
                    dst = node.findPlug(name, False)
                    if same_plug(dst.source(), src) or same_plug(
                        dst.sourceWithConversion(), src
                    ):
                        continue
                draft.connect(name, src)
            for name, src in resolved.items():
                if src is None:
                    draft.clear_input(name)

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
            lambda draft, target: draft.disconnect(destination),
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
            lambda draft, target: draft.reconnect(destination),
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
            controllers, lambda draft, target: draft.reset(destination)
        )

    def restore(
        self,
        *controllers: ControllerInput,
        settings: Mapping[str, DeformationSettings],
    ) -> None:
        """対応する入力と変形タイプを復元し、接続元がない入力は初期化する。

        Args:
            *controllers: 対象の親。
            settings: 現在の親のフルパスから退避した設定への対応。指定のない親は維持する。

        Raises:
            ValueError: 一括と成分別の混在を新たに作る設定を渡した場合。
        """

        def change(draft: Draft, target: _Target) -> None:
            """指定した親にだけ設定を復元する。"""
            path = target.state.controller_path
            if path in settings:
                draft.restore(settings[path])

        self._apply(controllers, change)

    def copy_from_main(
        self, *controllers: ControllerInput, source: DeformInputs
    ) -> None:
        """同じ親の本体からフォーカスへ、変形設定を一度だけコピーする。

        両方が変形版の親に対し、全タイプの直接接続を同じ接続元に結ぶ。
        軸カラーの本体は Scale とその配線・候補だけをコピーする。
        未接続の入力は初期化し、フォーカスの範囲と軸は維持する。接続方式、
        別方式の配線、手動切断後の候補は独立して保持する。シーンの変更と
        一時情報は一度の Undo で戻せる。一時情報だけの変更は履歴に残さない。

        Args:
            *controllers: コピー対象の親。重複した親は最初の指定を使う。
            source: 本体の編集に使用している `role="main"` のインスタンス。

        Raises:
            ValueError: コピーの向きが不正、接続方式の混在、循環またはロック。
            RuntimeError: 配線の変更に失敗した場合。全件を元に戻す。
        """
        if self._role != "focus" or source._role != "main":
            raise ValueError(
                "本体からフォーカスへのコピーを指定してください。"
            )

        def change(draft: Draft, target: _Target) -> None:
            """通常版の本体は飛ばし、同じ親で保持している情報だけを使う。"""
            main = _deformable_shape(target.state, "main")
            if main is None:
                return
            settings = capture_deformation_settings(main)
            for shape, inputs in (
                (main, settings),
                (target.shape, draft.before),
            ):
                for group in COMPONENTS:
                    if inputs.connection_mode(group) == "mixed":
                        raise ValueError(
                            f"{shape.name}.{group} の一括と成分別が混在しています。"
                        )
            memory = source._memory.get(target.parent)
            definition = target.state.definition
            if memory is not None and definition and definition.scale_only:
                memory = memory.for_scale()
            draft.restore(settings, memory=memory)

        self._apply(controllers, change, check_dependencies=True)
