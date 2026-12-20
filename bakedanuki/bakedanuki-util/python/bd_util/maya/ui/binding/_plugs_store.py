# coding: utf-8
"""複数plugの監視と、事前検証・Undo・失敗復旧の共通境界。"""

from __future__ import annotations

from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from typing import Generic, Protocol, TypeVar, cast

from maya import cmds
from maya.api import OpenMaya as om
from maya.api import OpenMayaAnim as oma

from ....ui import FloatViewModel, IntViewModel, qt
from ....ui.binding._initial_snapshot import (
    InitialSnapshotSource,
    InitialStoreSnapshot,
)
from ..._identity import ObjectIdentityIndex, PlugIdentitySet
from ...node.operator.node._core import NodeOperator
from ..callback import MayaCallbackRegistry
from ._animated_plug_write import (
    AnimatedPlugWrite,
    animation_edit_reason,
    prepare_animated_plug_write,
)
from ._connected_plug_write import (
    ConnectedPlugWrite,
    connected_plug_watch_nodes,
    inspect_connected_plug,
    prepare_connected_plug_write,
)
from ._float_edit import FloatEditUndo
from ._float_plug_endpoint import run_later
from ._plug_lifetime import LifetimeWrite, PlugLifetime
from ._plugs_events import PlugsEventsSubscription, subscribe_plugs_events

# 型付き公開入口の下で、検証済みMPlug用の共通内部処理を共有する
from .plug_input_state import (
    _inspect_plug_input,  # pyright: ignore[reportPrivateUsage]
)
from .plugs_state import MayaPlugTargetState

_ValueT = TypeVar("_ValueT", bool, float, int, str)


class PlugValueCodec(Protocol[_ValueT]):
    """公開値とMayaへの入力値を相互変換する内部契約。"""

    def read(self) -> _ValueT:
        """正本の公開値を取得する。"""
        raise NotImplementedError

    def to_ui(self, value: _ValueT) -> _ValueT:
        """入力を検証し、setAttrの現在単位へ変換する。"""
        raise NotImplementedError

    def validate(self, value: _ValueT) -> _ValueT:
        """新規入力の制限を検証し、現在単位へ変換する。"""
        raise NotImplementedError


@dataclass
class PlugTarget(Generic[_ValueT]):
    """一つの属性の実体、単位変換と削除後の無効状態を保持する。"""

    node: NodeOperator
    plug: om.MPlug
    codec: PlugValueCodec[_ValueT]
    removed: bool = False
    key_animated: bool = False
    track_input_state: bool = False
    edit_connected: bool = False

    def __post_init__(self) -> None:
        """同名再作成に追従しない実体参照と監視対象を記録する。"""
        if type(self.key_animated) is not bool:
            raise TypeError("key_animatedにはboolを指定してください")
        if type(self.edit_connected) is not bool:
            raise TypeError("edit_connectedにはboolを指定してください")
        if self.key_animated and self.edit_connected:
            raise ValueError("key_animatedとedit_connectedは併用できません")
        if type(self.track_input_state) is not bool:
            raise TypeError("track_input_stateにはboolを指定してください")
        self.node_handle = om.MObjectHandle(self.plug.node())
        self.attribute_handle = om.MObjectHandle(self.plug.attribute())
        self.source_curve: om.MObjectHandle | None = None
        self.source_nodes: tuple[om.MObjectHandle, ...] = ()
        self.connected_curves: tuple[om.MObjectHandle, ...] = ()
        self.watched = [self.plug]
        while self.watched[-1].isChild:
            self.watched.append(self.watched[-1].parent())
        self.last_name = self.name()

    @property
    def is_available(self) -> bool:
        """削除後はUndoや同名再作成でも再接続しない。"""
        return (
            not self.removed
            and self.node_handle.isValid()
            and self.attribute_handle.isValid()
        )

    def name(self) -> str:
        """同名DAGも区別できる、現在の完全な属性名を取得する。"""
        # API検索用の先頭dotはcmds名へ含めず、完全pathで子を区別する
        path = self.plug.partialName(
            includeNodeName=False,
            useAlias=False,
            useFullAttributePath=True,
            useLongNames=True,
        )
        return f"{self.node.cmd_access_name}.{path}"

    def _unconnected_write_reason(self, *, is_locked: bool) -> str | None:
        """未接続属性の現在の制約を、表示状態を組み立てずに確認する。"""
        if is_locked:
            return "ロックされています"
        if not om.MFnAttribute(self.plug.attribute()).writable:
            return "書き込み不可の属性です"
        if self.plug.isFreeToChange(True, False) != om.MPlug.kFreeToChange:
            return "Mayaが値の変更を許可していません"
        return None

    def can_write(self) -> bool:
        """検証のたびに実体と制約を調べ、必要な場合だけ詳細状態を取得する。"""
        if not self.is_available:
            return False
        # 接続編集と入力状態の追跡は、従来の経路照合・監視情報更新を保つ
        if self.track_input_state or any(
            plug.isDestination for plug in self.watched
        ):
            return self.state().is_writable
        return (
            self._unconnected_write_reason(
                is_locked=any(plug.isLocked for plug in self.watched)
            )
            is None
        )

    def state(self) -> MayaPlugTargetState:
        """自身と祖先の入力可否、接続種類と実効ロックを取得する。"""
        self.source_curve = None
        self.source_nodes = ()
        self.connected_curves = ()
        if not self.is_available:
            return MayaPlugTargetState(
                self.last_name,
                False,
                False,
                "ノードまたは属性が削除されました",
            )
        self.last_name = self.name()
        input_state = None
        if self.track_input_state:
            input_state, curve = _inspect_plug_input(
                self.plug, oma.MAnimControl.currentTime()
            )
            self.source_curve = (
                None if curve is None else om.MObjectHandle(curve)
            )
        is_locked = any(plug.isLocked for plug in self.watched)
        has_input = any(plug.isDestination for plug in self.watched)
        description: str | None = None
        if self.edit_connected and has_input:
            self.source_nodes = tuple(
                om.MObjectHandle(node)
                for node in connected_plug_watch_nodes(self.plug)
            )
        reason: str | None = None
        if is_locked or not has_input:
            reason = self._unconnected_write_reason(is_locked=is_locked)
        elif self.edit_connected and has_input:
            try:
                info = inspect_connected_plug(self.plug)
                description = info.description
                self.source_nodes = tuple(
                    om.MObjectHandle(node) for node in info.watched_nodes
                )
                self.connected_curves = tuple(
                    om.MObjectHandle(curve) for curve in info.curves
                )
            except RuntimeError as error:
                reason = str(error)
        elif any(plug.isDestination for plug in self.watched[1:]):
            reason = "入力接続があります（アニメーションを含む）"
        elif not om.MFnAttribute(self.plug.attribute()).writable:
            reason = "書き込み不可の属性です"
        elif self.plug.isDestination:
            reason = (
                animation_edit_reason(self.plug)
                if self.key_animated
                else "入力接続があります（アニメーションを含む）"
            )
        elif self.plug.isFreeToChange(True, False) != om.MPlug.kFreeToChange:
            reason = "Mayaが値の変更を許可していません"
        return MayaPlugTargetState(
            self.last_name,
            True,
            reason is None,
            reason,
            input_state,
            is_locked,
            description,
        )


class PlugWrite(Protocol):
    """値型が異なる入力も同じ適用・復旧順序で処理する内部契約。"""

    def validate(self) -> None:
        """書込み直前の状態を再検証する。"""
        raise NotImplementedError

    def apply(self) -> None:
        """検証済みの一つの差分を適用する。"""
        raise NotImplementedError

    def restore(self) -> None:
        """差分が残っている場合だけ入力前の値を復旧する。"""
        raise NotImplementedError


class PlugWriteValidator(Protocol[_ValueT]):
    """UIの有無によらず、入力直前の対象検証を提供する。"""

    def validate_write_target(
        self, target: PlugTarget[_ValueT], requested: _ValueT
    ) -> None:
        """代表と書込み先が入力条件を保っているか確認する。"""
        raise NotImplementedError


class _TargetWrite(PlugWrite, Protocol[_ValueT]):
    """通常値と文字列の差分が保持する、値型付きの入力対象。"""

    @property
    def target(self) -> PlugTarget[_ValueT]:
        """差分の生存確認に使う対象を返す。"""
        raise NotImplementedError


@dataclass(frozen=True)
class _PreparedPlugWrite(Generic[_ValueT]):
    """事前検証した入力と公開単位の復旧値を保持する。"""

    store: PlugWriteValidator[_ValueT]
    target: PlugTarget[_ValueT]
    before: _ValueT
    value: _ValueT
    requested: _ValueT
    animated: AnimatedPlugWrite | None = None
    connected: ConnectedPlugWrite | None = None

    def validate(self) -> None:
        """状態・範囲・単位が変わっていないことを確認する。"""
        self._validate_target()
        if self.animated is not None:
            self.animated.validate()
        if self.connected is not None:
            self.connected.validate()

    def _validate_target(self) -> None:
        """先行する別属性への入力を許容し、接続と入力条件を再確認する。"""
        self.store.validate_write_target(self.target, self.requested)
        has_input = any(plug.isDestination for plug in self.target.watched)
        if has_input != (
            self.animated is not None or self.connected is not None
        ):
            raise RuntimeError("入力中に対象属性の接続が変わりました")
        if self.target.codec.validate(self.value) != self.requested:
            raise RuntimeError("入力中に対象属性の単位が変わりました")

    def apply(self) -> None:
        """事前検証した現在単位の値をMayaへ書き込む。"""
        self._validate_target()
        if self.animated is not None:
            self.animated.apply()
            return
        if self.connected is not None:
            self.connected.apply(prevalidated=True)
            return
        set_attr = cast(Callable[[str, _ValueT], None], cmds.setAttr)
        set_attr(self.target.name(), self.requested)

    def restore(self) -> None:
        """公開単位の復旧値を現在単位へ変換して元に戻す。"""
        if self.animated is not None:
            self.animated.restore()
            return
        if self.connected is not None:
            self.connected.restore()
            return
        before = self.target.codec.to_ui(self.before)
        if self.target.codec.to_ui(self.target.codec.read()) != before:
            set_attr = cast(Callable[[str, _ValueT], None], cmds.setAttr)
            set_attr(self.target.name(), before)


def prepare_plug_values(
    store: PlugWriteValidator[_ValueT],
    targets: Sequence[PlugTarget[_ValueT]],
    values: Sequence[_ValueT] | Callable[[_ValueT], _ValueT],
) -> list[PlugWrite]:
    """値型の検証・接続入力・復旧値の準備を表示用と一時入力で共有する。"""
    if not callable(values) and len(values) != len(targets):
        raise ValueError("対象と入力値の数を揃えてください")
    plan: list[PlugWrite] = []
    for index, target in enumerate(targets):
        if not target.state().is_writable:
            continue
        # 接続やアニメーションを含む評価済みの値を計算と復旧で共有する
        before = target.codec.read()
        try:
            value = values(before) if callable(values) else values[index]
            requested = target.codec.validate(value)
        except ValueError as error:
            raise ValueError(f"{target.name()}: {error}") from error
        if target.codec.to_ui(before) != requested:
            animated = None
            connected = None
            if any(plug.isDestination for plug in target.watched):
                if isinstance(value, str):
                    raise TypeError("string属性の接続入力は編集できません")
                if target.edit_connected:
                    connected = prepare_connected_plug_write(
                        target.plug, cast(float | int | bool, requested)
                    )
                else:
                    animated = prepare_animated_plug_write(target.plug, value)
            plan.append(
                _PreparedPlugWrite(
                    store,
                    target,
                    before,
                    value,
                    requested,
                    animated,
                    connected,
                )
            )
    return plan


def validate_plug_write_target(
    representative: PlugTarget[_ValueT], target: PlugTarget[_ValueT]
) -> None:
    """代表と書込み先の実体・ロック・接続による入力可否を再確認する。"""
    if not representative.can_write() or (
        target is not representative and not target.can_write()
    ):
        raise RuntimeError("入力中に対象属性の状態が変わりました")


@contextmanager
def plugs_undo_chunk() -> Generator[None, None, None]:
    """値入力を一操作へまとめ、MayaのUndo設定を変えずに閉じる。"""
    enabled = bool(cmds.undoInfo(query=True, state=True))
    if enabled:
        cmds.undoInfo(openChunk=True, chunkName="EditAttributes")
    try:
        yield
    finally:
        if enabled:
            cmds.undoInfo(closeChunk=True)


def execute_plug_writes(
    plan: Sequence[PlugWrite],
    *,
    validate_after: Callable[[], None] | None = None,
) -> None:
    """全差分と終了検証を実行し、途中失敗では逆順に復旧する。"""
    applied: list[PlugWrite] = []
    try:
        for write in plan:
            write.validate()
        for write in plan:
            applied.append(write)
            write.apply()
        if validate_after is not None:
            validate_after()
    except Exception as error:
        failures: list[Exception] = [error]
        for write in reversed(applied):
            try:
                write.restore()
            except Exception as restore_error:
                failures.append(restore_error)
        if len(failures) > 1:
            raise ExceptionGroup("属性の入力と復旧に失敗しました", failures)
        raise


class _PlugsCallbackRegistry(MayaCallbackRegistry):
    """共通通知の購読を所有し、外部からの監視解除もStoreへ通知する。"""

    disposed = qt.Signal()

    def __init__(
        self,
        owner: qt.QObject,
        *,
        on_maya_exiting: Callable[[], object] | None = None,
    ) -> None:
        """基底の構築失敗による終了にも備え、購読と再入状態を先に用意する。"""
        self._shared_events: PlugsEventsSubscription | None = None
        self._disposing = False
        super().__init__(owner, on_maya_exiting=on_maya_exiting)

    def set_shared_events(self, subscription: PlugsEventsSubscription) -> None:
        """一つの購読を引き受け、終了中・終了後の受渡しは購読を閉じて拒否する。"""
        if self.is_disposed or self._disposing:
            subscription.close()
            raise RuntimeError("終了したRegistryへ共通通知を登録できません")
        if self._shared_events is not None:
            if subscription is not self._shared_events:
                subscription.close()
            raise RuntimeError("共通通知の購読は既に登録されています")
        self._shared_events = subscription

    def close_shared_events(self) -> None:
        """node監視を残したまま共通購読を外し、解除中の再入も無害にする。"""
        subscription, self._shared_events = self._shared_events, None
        if subscription is not None:
            subscription.close()

    def dispose(self, _object: qt.QObject | None = None) -> None:
        """購読解除が失敗してもMaya通知を外し、終了は再入させず一度だけ伝える。"""
        if self.is_disposed or self._disposing:
            return
        self._disposing = True
        try:
            try:
                self.close_shared_events()
            finally:
                try:
                    super().dispose(_object)
                finally:
                    self.disposed.emit()
        finally:
            self._disposing = False


class PlugsStore(qt.QObject, InitialSnapshotSource, Generic[_ValueT]):
    """先頭を代表値として読み、入力時だけ編集可能な対象へ一括適用する。"""

    state_changed = qt.Signal()
    values_changed = qt.Signal()
    edit_failed = qt.Signal(str)

    def __init__(
        self,
        targets: Sequence[PlugTarget[_ValueT]],
        owner: qt.QObject,
        *,
        edit_view_model: FloatViewModel | IntViewModel | None = None,
        monitor: bool = True,
        monitor_lifetime: bool = False,
    ) -> None:
        """対象を重複排除せず検証し、書込みなしで監視を開始する。"""
        if not targets:
            raise ValueError("plugsには一つ以上の属性を指定してください")
        if type(monitor) is not bool:
            raise TypeError("monitorにはboolを指定してください")
        if type(monitor_lifetime) is not bool:
            raise TypeError("monitor_lifetimeにはboolを指定してください")
        seen = PlugIdentitySet()
        for target in targets:
            if not seen.add(target.plug):
                raise ValueError("同じ属性を複数回指定できません")
        super().__init__(owner)
        self._targets = tuple(targets)
        self._disposed = False
        self._write_depth = 0
        self._monitor_lifetime = monitor_lifetime
        self._lifetime: PlugLifetime | None = None
        self._refreshing = False
        self._refresh_pending = False
        self._refresh_scheduled = False
        self._initial_snapshot: InitialStoreSnapshot | None = None
        self._initial_snapshot_revision = 0
        self._initial_snapshot_tracking = True
        self._initial_snapshot_needs_resync = False
        self._states: tuple[MayaPlugTargetState, ...] = ()
        self._values: tuple[_ValueT | None, ...] = ()
        self._input_curves: tuple[om.MObjectHandle, ...] = ()
        self._curve_callback_id: int | None = None
        self._time_callback_id: int | None = None
        self._input_node_callbacks: list[tuple[om.MObjectHandle, int]] = []
        self._input_lock_states: tuple[bool | None, ...] = ()
        self._input_lock_timer: qt.QTimer | None = None
        self._edit_view_model = edit_view_model
        self._edit_undo = (
            None if edit_view_model is None else FloatEditUndo(edit_view_model)
        )
        self._registry = (
            _PlugsCallbackRegistry(self, on_maya_exiting=self.dispose)
            if monitor
            else None
        )
        if self._registry is not None:
            self._registry.disposed.connect(self.dispose)
        self.destroyed.connect(self._on_destroyed)
        try:
            if monitor_lifetime:
                self._lifetime = PlugLifetime()
                for target in self._targets:
                    self._lifetime.add(target)
            self._register_callbacks()
            if (
                monitor
                and self._supports_initial_snapshot()
                and not om.MGlobal.isUndoing()
                and not om.MGlobal.isRedoing()
            ):
                self._prepare_initial_snapshot()
            else:
                self._initial_snapshot_tracking = False
                self._read_state()
        except Exception:
            self.dispose()
            raise

    @property
    def is_available(self) -> bool:
        """代表属性が存在する間だけ読取りを許可する。"""
        return not self.is_disposed and self._targets[0].is_available

    @property
    def is_disposed(self) -> bool:
        """監視終了とQt破棄の両方を確認する。"""
        return self._disposed or not qt.isValid(self)

    @property
    def is_writable(self) -> bool:
        """代表属性が書込み可能な場合だけ一括入力を許可する。"""
        return self.is_available and self._targets[0].state().is_writable

    @property
    def target_count(self) -> int:
        """構築時の対象数を返す。削除された対象も含む。"""
        return len(self._targets)

    @property
    def writable_count(self) -> int:
        """現在個別に書込みできる対象数を返す。"""
        return sum(state.is_writable for state in self._states)

    @property
    def target_states(self) -> tuple[MayaPlugTargetState, ...]:
        """最後に同期した対象順の状態と理由を返す。"""
        return self._states

    @property
    def target_plugs(self) -> tuple[om.MPlug, ...]:
        """複数入力間の重複を検証するため、対象実体を返す。"""
        return tuple(target.plug for target in self._targets)

    @property
    def edit_targets(self) -> tuple[PlugTarget[_ValueT], ...]:
        """操作開始時に対象別の実値と編集可否を取得する。"""
        return self._targets

    @property
    def is_mixed(self) -> bool:
        """利用可能な対象に代表値と異なる実値があるか返す。"""
        return bool(self._values) and any(
            value is not None and value != self._values[0]
            for value in self._values[1:]
        )

    def read(self) -> _ValueT:
        """代表属性の実値を読み、他の属性へ書き戻さない。"""
        if not self.is_available:
            raise RuntimeError("代表のMaya属性は利用できません")
        return self._targets[0].codec.read()

    def write(self, value: _ValueT) -> _ValueT:
        """一括入力後に代表属性の確定値を返す。"""
        self.request_value(value)
        return self.read()

    def request_value(self, value: _ValueT) -> bool:
        """全入力を先に検証し、差分だけをUndo可能な一操作として適用する。"""
        if self._write_depth:
            raise RuntimeError("一括書き込み中に別の入力は開始できません")
        if not self.is_writable:
            self.refresh()
            return False
        try:
            plan = self.prepare_write(value)
            if not plan:
                if self.lifetime_validation is not None:
                    self.lifetime_validation()
                self.refresh()
                return False
            self._execute_write(plan)
        except Exception as error:
            self.refresh()
            if not self.is_disposed:
                self.edit_failed.emit(str(error))
            raise
        self.refresh()
        return True

    def prepare_write(self, value: _ValueT) -> list[PlugWrite]:
        """編集可能な全対象を検証してから、変更対象と復旧値を返す。"""
        return self._prepare_values((value,) * len(self._targets))

    def prepare_indexed_values(
        self, values: Mapping[int, _ValueT]
    ) -> list[PlugWrite]:
        """操作開始時に選別した対象だけに、対応する公開値を入力する。"""
        return self._prepare_values(
            tuple(values.values()), tuple(self._targets[i] for i in values)
        )

    def _prepare_values(
        self,
        values: Sequence[_ValueT] | Callable[[_ValueT], _ValueT],
        targets: Sequence[PlugTarget[_ValueT]] | None = None,
    ) -> list[PlugWrite]:
        """対象ごとの指定値または現在値からの計算結果を検証する。"""
        if self._write_depth:
            raise RuntimeError("一括書き込み中に別の入力は開始できません")
        if not self.is_writable:
            raise RuntimeError("代表のMaya属性は編集できません")
        return self._protect_lifetime_writes(
            prepare_plug_values(
                self, self._targets if targets is None else targets, values
            )
        )

    @staticmethod
    def _require_target_available(target: PlugTarget[_ValueT]) -> None:
        """削除された対象へ値の読取りや復旧で触れないよう拒否する。"""
        if not target.is_available:
            raise RuntimeError("入力中に対象属性の状態が変わりました")

    def _protect_lifetime_writes(
        self, plan: list[PlugWrite]
    ) -> list[PlugWrite]:
        """削除監視時だけ、差分ごとの生存確認と未試行の復旧除外を加える。"""
        if not self._monitor_lifetime:
            return plan
        # 通常値と文字列の差分が保持する入力対象を生存確認へ渡す
        return [
            LifetimeWrite(
                write,
                partial(self._require_target_available, write.target),
            )
            for write in cast(Sequence[_TargetWrite[_ValueT]], plan)
        ]

    @property
    def lifetime_validation(self) -> Callable[[], None] | None:
        """削除監視時だけ、同値・readonlyを含む要求全体の終了検証を返す。"""
        return self._validate_lifetime if self._monitor_lifetime else None

    def _validate_lifetime(self) -> None:
        """書込みを省略した対象も、同じUndo・復旧範囲で消失を拒否する。"""
        if self.is_disposed:
            raise RuntimeError("入力中に対象属性の状態が変わりました")
        for target in self._targets:
            self._require_target_available(target)

    @contextmanager
    def write_guard(self) -> Generator[None, None, None]:
        """書込み中の再入力とcallbackからの表示同期をまとめて抑止する。"""
        if self._write_depth:
            raise RuntimeError("一括書き込み中に別の入力は開始できません")
        if not self.is_writable:
            raise RuntimeError("代表のMaya属性は編集できません")
        self._write_depth += 1
        try:
            yield
        finally:
            self._write_depth -= 1
            if not self._write_depth and self._disposed:
                self._close_lifetime_monitor()

    def _execute_write(self, plan: Sequence[PlugWrite]) -> None:
        """途中失敗では変更済み対象を同じchunk内で元へ戻す。"""
        view_model = self._edit_view_model
        if view_model is None or not view_model.is_editing:
            FloatEditUndo.finish_active()
        with self.write_guard():
            if self._edit_undo is None:
                with plugs_undo_chunk():
                    execute_plug_writes(
                        plan, validate_after=self.lifetime_validation
                    )
            else:
                with self._edit_undo.write(), plugs_undo_chunk():
                    execute_plug_writes(
                        plan, validate_after=self.lifetime_validation
                    )

    def validate_write_target(
        self, target: PlugTarget[_ValueT], requested: _ValueT
    ) -> None:
        """書込み直前に対象の利用可否を再確認する。"""
        if not self.is_available:
            raise RuntimeError("入力中に対象属性の状態が変わりました")
        validate_plug_write_target(self._targets[0], target)

    def _read_state(self) -> bool:
        """接続状態と実値を読み、監視する時間カーブも更新する。"""
        states = tuple(target.state() for target in self._targets)
        values = tuple(
            target.codec.read() if state.is_available else None
            for target, state in zip(self._targets, states)
        )
        changed = states != self._states or values != self._values
        self._states = states
        self._values = values
        self._sync_input_callbacks()
        self._initial_snapshot_needs_resync = self._refresh_pending
        return changed

    def _supports_initial_snapshot(self) -> bool:
        """既知の具象Storeだけが初回読取りの再利用を明示的に許可する。"""
        return False

    def _initial_snapshot_metadata(self) -> object:
        """初回接続に必要な表示情報を具象Storeから取得する。"""
        return None

    def _initial_snapshot_is_writable(self) -> bool:
        """初回評価後に取得した代表属性の入力可否を返す。"""
        return self.is_available and self._states[0].is_writable

    def _read_initial_values(self) -> tuple[_ValueT | None, ...]:
        """DG評価が状態を変える場合に備え、状態解析より先に値を読む。"""
        return tuple(
            target.codec.read() if target.is_available else None
            for target in self._targets
        )

    def _read_initial_state(self) -> None:
        """初回だけ値の評価後に状態を解析し、同じ結果を初期表示へ渡す。"""
        values = self._read_initial_values()
        self._states = tuple(target.state() for target in self._targets)
        self._values = tuple(
            value if state.is_available else None
            for value, state in zip(values, self._states)
        )
        self._sync_input_callbacks()

    def _prepare_initial_snapshot(self) -> None:
        """初回取得中の通知を検出し、安全な結果だけを一時保持する。"""
        revision = self._initial_snapshot_revision
        self._refreshing = True
        try:
            self._read_initial_state()
            available = self.is_available
            metadata = self._initial_snapshot_metadata() if available else None
        finally:
            self._refreshing = False
        self._initial_snapshot_needs_resync = (
            revision != self._initial_snapshot_revision
            or self._refresh_pending
            or self._refresh_scheduled
            or self.is_disposed
        )
        if not self._initial_snapshot_needs_resync:
            self._initial_snapshot = InitialStoreSnapshot(
                available,
                self._values[0],
                self._initial_snapshot_is_writable(),
                metadata,
            )

    def _invalidate_initial_snapshot(self) -> None:
        """構築から接続までの通知だけを数え、再利用を拒否する。"""
        self._initial_snapshot_needs_resync = True
        if self._initial_snapshot_tracking:
            self._initial_snapshot_revision += 1
            self._initial_snapshot = None
            self._initial_snapshot_needs_resync = True

    def _take_initial_snapshot(self) -> InitialStoreSnapshot | None:
        """初回状態を外部通知前に取り出し、以後は通常読取りへ戻す。"""
        snapshot, self._initial_snapshot = self._initial_snapshot, None
        tracking = self._initial_snapshot_tracking
        self._initial_snapshot_tracking = False
        if not tracking or self.is_disposed:
            return None
        if (
            self._initial_snapshot_needs_resync
            or om.MGlobal.isUndoing()
            or om.MGlobal.isRedoing()
        ):
            self._resync_initial_state()
            return None
        return snapshot

    def _resync_initial_state(self) -> None:
        """VMへ通知せず全対象を読み直し、再入による古い混在状態を残さない。"""
        if self.is_disposed or not self._initial_snapshot_needs_resync:
            return
        if self._refreshing:
            self._refresh_pending = True
            return
        self._refreshing = True
        try:
            while True:
                self._refresh_pending = False
                self._read_state()
                if self.is_disposed or not self._refresh_pending:
                    break
        finally:
            self._refreshing = False

    def _sync_input_callbacks(self) -> None:
        """入力元の曲線・レイヤ設定と時刻に必要な監視だけを保持する。"""
        if self._registry is None:
            return
        self._input_curves = tuple(
            curve
            for target in self._targets
            for curve in (
                (() if target.source_curve is None else (target.source_curve,))
                + target.connected_curves
            )
            if curve.isValid() and curve.isAlive()
        )
        if self._input_curves and self._curve_callback_id is None:
            self._curve_callback_id = self._registry.register(
                int(
                    oma.MAnimMessage.addAnimCurveEditedCallback(
                        self._on_anim_curves_edited
                    )
                )
            )
        elif not self._input_curves and self._curve_callback_id is not None:
            self._registry.remove(self._curve_callback_id)
            self._curve_callback_id = None
        needs_time = bool(self._input_curves) or any(
            target.edit_connected and target.source_nodes
            for target in self._targets
        )
        if needs_time and self._time_callback_id is None:
            self._time_callback_id = self._registry.register(
                int(
                    om.MEventMessage.addEventCallback(
                        "timeChanged", self._schedule_refresh
                    )
                )
            )
        elif not needs_time and self._time_callback_id is not None:
            self._registry.remove(self._time_callback_id)
            self._time_callback_id = None
        self._sync_input_node_callbacks()

    def _sync_input_node_callbacks(self) -> None:
        """接続元のロック解除やレイヤ設定変更にも動的に追従する。"""
        if self._registry is None:
            return
        nodes: list[om.MObjectHandle] = []
        for target in self._targets:
            for node in target.source_nodes:
                if (
                    node.isValid()
                    and node.isAlive()
                    and not any(
                        node.object() == previous.object()
                        for previous in nodes
                    )
                ):
                    nodes.append(node)
        retained: list[tuple[om.MObjectHandle, int]] = []
        for node, callback in self._input_node_callbacks:
            if (
                node.isValid()
                and node.isAlive()
                and any(node.object() == current.object() for current in nodes)
            ):
                retained.append((node, callback))
            else:
                self._registry.remove(callback)
        self._input_node_callbacks = retained
        for node in nodes:
            if not any(
                node.object() == previous.object()
                for previous, _callback in retained
            ):
                callback = self._registry.register(
                    int(
                        om.MNodeMessage.addAttributeChangedCallback(
                            node.object(), self._schedule_refresh
                        )
                    )
                )
                self._input_node_callbacks.append((node, callback))
        # node自体のlock変更にはMayaの属性通知がないためフラグだけを比較する
        self._input_lock_states = self._read_input_node_locks()
        timer = self._input_lock_timer
        if nodes:
            # 初めて監視対象ができたときだけ生成し、再接続時は再利用する
            if timer is None:
                timer = qt.QTimer(self)
                timer.setInterval(500)
                timer.timeout.connect(self._check_input_node_locks)
                self._input_lock_timer = timer
            if not timer.isActive():
                timer.start()
        elif timer is not None:
            timer.stop()

    def _read_input_node_locks(self) -> tuple[bool | None, ...]:
        """DG値を再評価せず、対象と入力元のnodeロックだけを読む。"""
        nodes = tuple(
            target.node_handle
            for target in self._targets
            if target.edit_connected and target.source_nodes
        ) + tuple(node for node, _callback in self._input_node_callbacks)
        return tuple(
            (
                om.MFnDependencyNode(node.object()).isLocked
                if node.isValid() and node.isAlive()
                else None
            )
            for node in nodes
        )

    def _check_input_node_locks(self) -> None:
        """接続nodeのlock変更時だけ、入力可否の再読取りを予約する。"""
        if self.is_disposed:
            return
        states = self._read_input_node_locks()
        if states != self._input_lock_states:
            self._input_lock_states = states
            self._schedule_refresh()

    def _on_anim_curves_edited(
        self, edited: om.MObjectArray, *_args: object
    ) -> None:
        """監視中のカーブだけキー追加・削除後の状態を再読取りする。"""
        if self.is_disposed:
            return
        for index in range(len(edited)):
            if any(
                curve.isValid()
                and curve.isAlive()
                and edited[index] == curve.object()
                for curve in self._input_curves
            ):
                self._schedule_refresh()
                return

    def refresh(self) -> bool:
        """表示だけを同期し、再入した通知は次の読取りへまとめる。"""
        self._invalidate_initial_snapshot()
        if self.is_disposed:
            return False
        if self._write_depth or self._refreshing:
            self._refresh_pending = True
            return False
        changed = False
        self._refreshing = True
        try:
            while True:
                self._refresh_pending = False
                previous_values = self._values
                state_changed = self._read_state()
                values_changed = self._values != previous_values
                changed = self._refresh_view_model() or changed
                if self.is_disposed:
                    break
                if values_changed:
                    self.values_changed.emit()
                if state_changed:
                    self.state_changed.emit()
                if self.is_disposed or not self._refresh_pending:
                    break
        finally:
            self._refreshing = False
        return changed

    def _refresh_view_model(self) -> bool:
        """具象Storeで対応するViewModelへ正本を通知する。"""
        raise NotImplementedError

    def _schedule_refresh(self, *_args: object) -> None:
        """関連するdirty・単位・Undo通知を一回の再読取りへまとめる。"""
        self._invalidate_initial_snapshot()
        if self.is_disposed or self._refresh_scheduled or self._write_depth:
            return
        self._refresh_scheduled = True
        run_later(self._refresh_later)

    def _refresh_later(self) -> None:
        """Undoの途中値は読まず、復元完了後の状態へ一度だけ同期する。"""
        self._refresh_scheduled = False
        if om.MGlobal.isUndoing() or om.MGlobal.isRedoing():
            self._schedule_refresh()
            return
        self.refresh()

    def _register_callbacks(self) -> None:
        """共通通知と、共有条件に応じたノード単位または行ごとの監視を登録する。"""
        if self._registry is None:
            return
        connected = any(target.edit_connected for target in self._targets)
        shared_events = subscribe_plugs_events(
            self._schedule_refresh, connected=connected
        )
        if shared_events is not None:
            self._registry.set_shared_events(shared_events)
            # 書込み中も削除を追跡する行や接続編集は、個別監視を維持する
            if (
                len(self._targets) == 1
                and not connected
                and not self._monitor_lifetime
                and shared_events.watch_node(
                    self._targets[0].watched, self._on_shared_node_event
                )
            ):
                return
        groups: list[tuple[om.MObject, list[PlugTarget[_ValueT]]]] = []
        identities = ObjectIdentityIndex()
        for target in self._targets:
            node = target.plug.node()
            index = identities.index(node)
            if index == len(groups):
                groups.append((node, [target]))
            else:
                groups[index][1].append(target)

        # 実体でまとめた対象だけを保持し、改名やhash値の衝突に依存しない
        for node, targets in groups:
            node_targets = tuple(targets)
            self._registry.register(
                int(
                    om.MNodeMessage.addAttributeChangedCallback(
                        node, self._on_attribute_changed, node_targets
                    )
                )
            )
            self._registry.register(
                int(
                    om.MNodeMessage.addNodeDirtyPlugCallback(
                        node, self._on_plug_dirty, node_targets
                    )
                )
            )
            self._registry.register(
                int(
                    om.MNodeMessage.addNodePreRemovalCallback(
                        node, self._on_node_removed, node_targets
                    )
                )
            )
        if shared_events is not None:
            return
        for event in (
            "linearUnitChanged",
            "angularUnitChanged",
            "Undo",
            "Redo",
        ):
            self._registry.register(
                int(
                    om.MEventMessage.addEventCallback(
                        event, self._schedule_refresh
                    )
                )
            )
        if connected:
            self._registry.register(
                int(
                    om.MConditionMessage.addConditionCallback(
                        "autoKeyframeState", self._schedule_refresh
                    )
                )
            )
            for event in ("animLayerRefresh", "animLayerRebuild"):
                self._registry.register(
                    int(
                        om.MEventMessage.addEventCallback(
                            event, self._schedule_refresh
                        )
                    )
                )

    def _on_shared_node_event(
        self, plug: om.MPlug | None, message: int | None
    ) -> None:
        """共有監視からの候補も通常の監視と同じ実体照合と同期へ渡す。"""
        if plug is None:
            self._on_node_removed(None, self._targets)
        elif message is None:
            self._on_plug_dirty(None, plug, self._targets)
        else:
            self._on_attribute_changed(message, plug, None, self._targets)

    def _on_attribute_changed(
        self,
        message: int,
        plug: om.MPlug,
        _other_plug: om.MPlug | None,
        client_data: object,
    ) -> None:
        """変更nodeの対象と祖先だけを照合し、値・状態・削除を同期する。"""
        if self.is_disposed and not (
            self._monitor_lifetime and self._write_depth
        ):
            return
        matched = False
        for target in cast(tuple[PlugTarget[_ValueT], ...], client_data):
            if not target.is_available:
                continue
            if any(plug == watched for watched in target.watched):
                matched = True
                if message & om.MNodeMessage.kAttributeRemoved:
                    target.removed = True
        if matched and not self.is_disposed and not self._write_depth:
            # 削除履歴は即座に記録し、Undo中の値と状態だけを後で読む
            if om.MGlobal.isUndoing() or om.MGlobal.isRedoing():
                self._schedule_refresh()
            else:
                self.refresh()

    def _on_plug_dirty(
        self, _node: om.MObject | None, plug: om.MPlug, client_data: object
    ) -> None:
        """対象または祖先がdirtyになった場合だけ、評価後の再読取りを予約する。"""
        if self.is_disposed or self._refresh_scheduled or self._write_depth:
            return
        for target in cast(tuple[PlugTarget[_ValueT], ...], client_data):
            if target.is_available and any(
                plug == watched for watched in target.watched
            ):
                self._schedule_refresh()
                return

    def _on_node_removed(
        self, _node: om.MObject | None, client_data: object
    ) -> None:
        """削除予定nodeの属性を恒久的に無効化する。"""
        self._invalidate_initial_snapshot()
        if self.is_disposed and not (
            self._monitor_lifetime and self._write_depth
        ):
            return
        for target in cast(tuple[PlugTarget[_ValueT], ...], client_data):
            target.removed = True
        if not self.is_disposed and not self._write_depth:
            if om.MGlobal.isUndoing() or om.MGlobal.isRedoing():
                self._schedule_refresh()
            else:
                self.refresh()

    def dispose(self) -> None:
        """callbackと開いているUndoを即座に解除する。"""
        self._invalidate_initial_snapshot()
        if self._disposed:
            return
        self._disposed = True
        self._refresh_scheduled = False
        try:
            if self._registry is not None:
                self._registry.close_shared_events()
        finally:
            # 共通購読の終了に失敗しても、入力と既存の外部監視は解放する
            view_model = self._edit_view_model
            if view_model is not None and not view_model.is_disposed:
                view_model.end_edit()
                self._refresh_view_model()
            timer = self._input_lock_timer
            if timer is not None and qt.isValid(timer):
                timer.stop()
            if self._edit_undo is not None:
                self._edit_undo.dispose()
            if self._registry is not None and not (
                self._monitor_lifetime and self._write_depth
            ):
                self._registry.dispose()
            if not self._write_depth:
                self._close_lifetime_monitor()

    def _close_lifetime_monitor(self) -> None:
        """復旧が終わってから削除監視を解除し、遅延破棄中も二重解除しない。"""
        lifetime, self._lifetime = self._lifetime, None
        if lifetime is not None:
            lifetime.close()
        if self._disposed and self._registry is not None:
            self._registry.dispose()

    def _on_destroyed(self, *_args: object) -> None:
        """`QObject` 破棄中は兄弟 View へ通知せず外部状態だけを解放する。"""
        self.dispose()
