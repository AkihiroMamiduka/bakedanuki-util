# coding: utf-8
"""同時に構築する属性群のMaya通知を、明示範囲内で共有する。"""

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from weakref import WeakMethod

from maya.api import OpenMaya as om

from ....ui import qt
from ..._identity import ObjectIdentityIndex
from ..callback import MayaCallbackRegistry

__all__ = ["shared_plugs_events"]

_VALUE_EVENTS = ("linearUnitChanged", "angularUnitChanged", "Undo", "Redo")
_CONNECTED_EVENTS = (
    "autoKeyframeState",
    "animLayerRefresh",
    "animLayerRebuild",
)


@dataclass
class _EventReceivers:
    """一つのMaya通知IDと、登録順を保つ有効な購読を持つ。"""

    callback_id: int
    subscriptions: dict[int, PlugsEventsSubscription] = field(
        default_factory=dict[int, "PlugsEventsSubscription"]
    )


_NodeNotification = Callable[[om.MPlug | None, int | None], None]


class _NodeReceivers:
    """同じノードの通知を一度だけ受け、変更された属性とその子に振り分ける。"""

    def __init__(
        self, node: om.MObject, registry: MayaCallbackRegistry
    ) -> None:
        """三つの監視をまとめて登録し、失敗時は今回の登録だけを取り消す。"""
        self.callbacks: dict[
            int, tuple[tuple[int, ...], WeakMethod[_NodeNotification]]
        ] = {}
        self.callback_ids: list[int] = []
        self.retired = False
        try:
            for add, callback in (
                (om.MNodeMessage.addAttributeChangedCallback, self._changed),
                (om.MNodeMessage.addNodeDirtyPlugCallback, self._dirty),
                (om.MNodeMessage.addNodePreRemovalCallback, self._removed),
            ):
                identifier = int(add(node, callback))
                try:
                    self.callback_ids.append(registry.register(identifier))
                except Exception:
                    om.MMessage.removeCallback(identifier)
                    raise
        except Exception:
            registry.remove_many(self.callback_ids)
            raise

    def _changed(
        self, message: int, plug: om.MPlug, _other: om.MPlug, _data: object
    ) -> None:
        """値・接続・削除の種別を保持して配信する。"""
        self._notify(plug, message)

    def _dirty(self, _node: om.MObject, plug: om.MPlug, _data: object) -> None:
        """dirtyは値を評価せず遅延同期へ渡す。"""
        self._notify(plug, None)

    def _removed(self, _node: om.MObject, _data: object) -> None:
        """Undo後の新規購読を混ぜず、現世代だけを無効にする。"""
        self.retired = True
        self._notify(None, None)

    def _notify(self, plug: om.MPlug | None, message: int | None) -> None:
        """属性のhashは候補の絞り込みに使い、Storeで実体を照合する。"""
        if plug is not None and plug.isNull:
            return
        # 削除中の属性は実体が無効になるため、hashで絞らず各行で照合する
        key = None
        if plug is not None and not (
            message is not None and message & om.MNodeMessage.kAttributeRemoved
        ):
            handle = om.MObjectHandle(plug.attribute())
            if handle.isValid():
                key = handle.hashCode()
        failures: list[Exception] = []
        for identity, entry in tuple(self.callbacks.items()):
            keys, reference = entry
            if key is not None and key not in keys:
                continue
            callback = reference()
            if callback is None or self.callbacks.get(identity) is not entry:
                continue
            try:
                callback(plug, message)
            except Exception as error:
                failures.append(error)
        if failures:
            raise ExceptionGroup(
                "共有ノード通知の配信に失敗しました", failures
            )


class PlugsEventsSubscription:
    """共有受信の購読だけを所有し、旧Storeや別行の寿命を延ばさない。"""

    def __init__(
        self,
        pool: _EventsPool,
        callback: Callable[..., None],
        events: tuple[str, ...],
    ) -> None:
        """Storeのbound methodを弱参照で保持し、消失時も購読を解除する。"""
        self._pool: _EventsPool | None = pool
        self._events = events
        self.node: _NodeReceivers | None = None
        self._closed = False
        self._callback: WeakMethod[Callable[..., None]] | None = WeakMethod(
            callback, self._on_callback_lost
        )

    def watch_node(
        self, watched: list[om.MPlug], callback: _NodeNotification
    ) -> bool:
        """共有を指定した範囲内だけで、対象と祖先の属性通知を登録する。"""
        if self._pool is None:
            return False
        if self.node is not None:
            raise RuntimeError("ノード監視は既に登録されています")
        return self._pool.watch_node(self, watched, callback)

    def notify(self) -> None:
        """既に解除された行を拒否し、既存の同期予約だけを呼び出す。"""
        if self._closed or self._callback is None:
            return
        callback = self._callback()
        if callback is None:
            self.close()
        else:
            callback()

    def close(self) -> None:
        """自分の購読を即座に外し、他行の通知は維持する。"""
        if self._closed:
            return
        self._closed = True
        pool, self._pool = self._pool, None
        self._callback = None
        if pool is not None:
            pool.release(self, self._events)

    def _on_callback_lost(self, _reference: object) -> None:
        """Storeが破棄された場合に、空の共有監視を残さない。"""
        self.close()


class _EventsPool:
    """構築範囲を抜けた後も、固定通知とノード通知の既存購読を維持する。"""

    def __init__(self, share_node_callbacks: bool = False) -> None:
        """各Storeとは独立したownerを用意し、Maya終了時にも解除する。"""
        self._owner = qt.QObject()
        self._registry = MayaCallbackRegistry(
            self._owner, on_maya_exiting=self._close
        )
        self._receivers: dict[str, _EventReceivers] = {}
        self._indices = ObjectIdentityIndex() if share_node_callbacks else None
        self._nodes: dict[int, _NodeReceivers] = {}
        self._accepting = True
        self._closed = False

    def subscribe(
        self, callback: Callable[..., None], *, connected: bool
    ) -> PlugsEventsSubscription:
        """必要な固定通知へ参加し、途中失敗では追加した購読だけを解除する。"""
        if not self._accepting or self._closed:
            raise RuntimeError("終了した共通イベント監視へ登録できません")
        events = _VALUE_EVENTS + (_CONNECTED_EVENTS if connected else ())
        subscription = PlugsEventsSubscription(self, callback, events)
        try:
            for event in events:
                receivers = self._receivers.get(event)
                if receivers is None:
                    receivers = _EventReceivers(self._add_event(event))
                    self._receivers[event] = receivers
                receivers.subscriptions[id(subscription)] = subscription
        except Exception:
            subscription.close()
            raise
        return subscription

    def watch_node(
        self,
        subscription: PlugsEventsSubscription,
        watched: list[om.MPlug],
        callback: _NodeNotification,
    ) -> bool:
        """同じ実体の監視に参加し、行の寿命は引き延ばさない。"""
        if self._indices is None:
            return False
        keys = tuple(
            om.MObjectHandle(plug.attribute()).hashCode() for plug in watched
        )
        reference = WeakMethod(callback)
        node = watched[0].node()
        index = self._indices.index(node)
        receiver = self._nodes.get(index)
        if receiver is None or receiver.retired:
            receiver = _NodeReceivers(node, self._registry)
            self._nodes[index] = receiver
        receiver.callbacks[id(subscription)] = (keys, reference)
        subscription.node = receiver
        return True

    def _add_event(self, event: str) -> int:
        """同じ通知を一度だけ登録し、ID管理へ失敗した場合も解除する。"""
        if event == "autoKeyframeState":
            callback_id = int(
                om.MConditionMessage.addConditionCallback(
                    event, self._on_condition, event
                )
            )
        else:
            callback_id = int(
                om.MEventMessage.addEventCallback(event, self._on_event, event)
            )
        try:
            return self._registry.register(callback_id)
        except Exception:
            om.MMessage.removeCallback(callback_id)
            raise

    def _on_event(self, event: object) -> None:
        """通知されたeventに属する購読へ、値を読まず配信する。"""
        if not isinstance(event, str):
            raise TypeError("共通イベントの識別子はstrでなければなりません")
        self._notify(event)

    def _on_condition(self, _state: bool, event: object) -> None:
        """Auto Keyのcondition通知も、既存Storeの同期予約へまとめる。"""
        self._on_event(event)

    def _notify(self, event: str) -> None:
        """配信中の解除と追加を区別し、一行の失敗後も残る行へ通知する。"""
        receivers = self._receivers.get(event)
        if self._closed or receivers is None:
            return
        failures: list[Exception] = []
        for identity, subscription in tuple(receivers.subscriptions.items()):
            if receivers.subscriptions.get(identity) is not subscription:
                continue
            try:
                subscription.notify()
            except Exception as error:
                failures.append(error)
        if failures:
            raise ExceptionGroup("共有Maya通知の配信に失敗しました", failures)

    def release(
        self, subscription: PlugsEventsSubscription, events: tuple[str, ...]
    ) -> None:
        """最後の購読が去った通知を外し、封鎖済みの空poolを即解放する。"""
        try:
            node, subscription.node = subscription.node, None
            if node is not None:
                node.callbacks.pop(id(subscription), None)
                if not node.callbacks:
                    node.retired = True
                    self._registry.remove_many(node.callback_ids)
        finally:
            self._release_events(subscription, events)

    def _release_events(
        self, subscription: PlugsEventsSubscription, events: tuple[str, ...]
    ) -> None:
        """ノード監視の解除に失敗しても固定通知の購読を外す。"""
        if self._closed:
            return
        for event in events:
            receivers = self._receivers.get(event)
            if receivers is None:
                continue
            receivers.subscriptions.pop(id(subscription), None)
            if not receivers.subscriptions:
                self._receivers.pop(event)
                self._registry.remove(receivers.callback_id)
        if not self._accepting and not self._receivers:
            self._close()

    def seal(self) -> None:
        """構築後の追加だけを禁止し、既存Bindingの購読は維持する。"""
        self._accepting = False
        self._indices = None
        self._nodes.clear()
        if not self._receivers:
            self._close()

    def _close(self) -> None:
        """購読と全Maya通知を停止し、Qtの遅延削除を待たず解放する。"""
        if self._closed:
            return
        self._closed = True
        self._accepting = False
        subscriptions = {
            identity: subscription
            for receivers in self._receivers.values()
            for identity, subscription in receivers.subscriptions.items()
        }
        self._receivers.clear()
        try:
            for subscription in subscriptions.values():
                subscription.close()
        finally:
            self._registry.dispose()
            if qt.isValid(self._owner):
                self._owner.deleteLater()


_CURRENT_POOL: ContextVar[_EventsPool | None] = ContextVar(
    "plugs_events_pool", default=None
)


@contextmanager
def shared_plugs_events(
    *, share_node_callbacks: bool = False
) -> Generator[None, None, None]:
    """範囲内で作る値BindingのMaya通知を共有する。

    `monitor=True`のscalar属性群Bindingが対象。単位変更・Undo・Redoと、
    接続編集用のAuto Key・Layer通知を各一度だけ受信する。
    動的な時刻・カーブ監視、書込み・検証・復旧は共有しない。
    範囲を抜けても購読は続き、各Bindingの`dispose()`で即解除する。
    入れ子の範囲は独立し、状態編集Bindingと範囲外の監視は変更しない。

    Args:
        share_node_callbacks: `True`なら対象が1属性で`edit_connected`と
            `monitor_lifetime`が無効の行の、属性・dirty・削除前の通知も
            ノードごとに共有する。既定値は`False`。

    Raises:
        TypeError: `share_node_callbacks`が`bool`以外の場合。
    """
    if type(share_node_callbacks) is not bool:
        raise TypeError("share_node_callbacksにはboolを指定してください")
    pool = _EventsPool(share_node_callbacks)
    current_pool = _CURRENT_POOL
    token = current_pool.set(pool)
    try:
        yield
    finally:
        try:
            current_pool.reset(token)
        finally:
            pool.seal()


def subscribe_plugs_events(
    callback: Callable[..., None], *, connected: bool
) -> PlugsEventsSubscription | None:
    """明示された構築範囲内だけで購読し、範囲外は従来の登録を使う。"""
    pool = _CURRENT_POOL.get()
    return (
        None if pool is None else pool.subscribe(callback, connected=connected)
    )
