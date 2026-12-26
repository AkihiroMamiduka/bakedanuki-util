# coding: utf-8
"""VP2 が変形版の追加・削除を処理する前に逆の操作を行う場合だけ同期する。"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from maya import cmds
from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui

from ..._dev.reload import register_reload_owner
from .definition import definition_for_node_type

_Handles = tuple[om.MObjectHandle, ...]
_pending: set[om.MObjectHandle] = set()
_callbacks: list[int] = []
_frame = object()
_refreshing = False


def _interactive() -> bool:
    """ビューのない standalone と batch では描画履歴を作らない。"""
    return om.MGlobal.mayaState() == om.MGlobal.kInteractive


def _clear(*_: object) -> None:
    """描画完了で待機を終え、次の作成まで監視を外す。"""
    global _frame
    _frame = object()
    _pending.clear()
    while _callbacks:
        try:
            om.MMessage.removeCallback(_callbacks.pop())
        except RuntimeError as error:
            # 先に破棄されたビューの通知があっても残りを解除する
            om.MGlobal.displayWarning(f"描画監視を解除できません。{error}")


class _Monitor:
    """モジュールの再読み込み時に一時的なビュー監視を解除する。"""

    def dispose(self) -> None:
        """未描画のまま再読み込みした場合も通知を残さない。"""
        _clear()


_monitor = _Monitor()
register_reload_owner(_monitor)


def _watch() -> bool:
    """いずれかの描画完了まで監視し、ビューやシーンの破棄でも解除する。"""
    for panel in cmds.getPanel(type="modelPanel") or ():
        try:
            view = omui.M3dView.getM3dViewFromModelPanel(panel)
        except RuntimeError:
            # レイアウトの切り替え中に消えたパネルは使わない
            continue
        if not view.isVisible():
            continue
        _callbacks.append(
            omui.MUiMessage.add3dViewPostRenderMsgCallback(panel, _clear)
        )
        _callbacks.append(
            omui.MUiMessage.add3dViewDestroyMsgCallback(panel, _clear)
        )
    if _callbacks:
        for event in (
            om.MSceneMessage.kBeforeNew,
            om.MSceneMessage.kBeforeOpen,
            om.MSceneMessage.kMayaExiting,
        ):
            _callbacks.append(om.MSceneMessage.addCallback(event, _clear))
    return bool(_callbacks)


def _refresh() -> None:
    """更新停止を解除せず、現在表示できるビューを1つだけ同期更新する。"""
    count = omui.M3dView.numberOf3dViews()
    if not count:
        return
    view = omui.M3dView.active3dView()
    if view.isVisible():
        view.refresh(False, False)
        return
    for index in range(count):
        view = omui.M3dView.get3dView(index)
        if view.isVisible():
            view.refresh(False, False)
            return


def before_removal(
    handles: _Handles, removal_frame: object | None = None
) -> None:
    """初回更新前の削除、または削除反映前の復帰を一度の描画で保護する。"""
    global _refreshing
    if _refreshing or (
        removal_frame is not _frame and _pending.isdisjoint(handles)
    ):
        return

    # 更新中の通知から同じ処理を呼んでも再描画を再帰させない
    _refreshing = True
    try:
        _refresh()
    except RuntimeError as error:
        # ビューが失われても Undo／Redo 自体を中断しない
        om.MGlobal.displayWarning(f"ビューを同期できません。{error}")
    finally:
        _refreshing = False
        # 更新停止中は描画完了通知が来ない。削除する実体を蓄積しない
        if _pending:
            _pending.difference_update(handles)


@dataclass(slots=True)
class DrawHistory:
    """1回の置換で消える側と現れる側を Undo／Redo 用に記録する。"""

    removed: _Handles = ()
    created: _Handles = ()
    removal_frame: object | None = None


def track(history: DrawHistory, *, undo: bool = False) -> None:
    """作成側は実体、削除側は同じ履歴を描画前に戻す場合だけを追跡する。"""
    removed, visible = history.removed, history.created
    if undo:
        removed, visible = visible, removed
    if not removed and not visible:
        return
    try:
        if not _callbacks and not _watch():
            return
    except RuntimeError as error:
        # 本体の処理は成功済み。途中まで登録した描画監視だけを取り消す
        _clear()
        om.MGlobal.displayWarning(f"描画を監視できません。{error}")
        return
    _pending.update(visible)
    # 削除済みの実体をキーにせず、次の描画で全履歴の印をまとめて失効させる
    history.removal_frame = _frame if removed else None


_current: ContextVar[DrawHistory | None] = ContextVar(
    "ctrl_shp_draw_history", default=None
)


@contextmanager
def capture() -> Generator[DrawHistory, None, None]:
    """入れ子のコマンドと区別し、正常に確定したものだけを監視する。"""
    history = DrawHistory()
    token = _current.set(history)
    try:
        yield history
    finally:
        _current.reset(token)
    track(history)


def removing(shapes: tuple[om.MObject, ...]) -> None:
    """検証済みの削除対象から変形版だけを取得し、切断前に同期する。"""
    if not _interactive():
        return
    removed: list[om.MObjectHandle] = []
    for obj in shapes:
        kind = om.MFnDependencyNode(obj).typeName
        definition = definition_for_node_type(kind, include_focus=True)
        if definition and kind == definition.deformable_node_type:
            removed.append(om.MObjectHandle(obj))
    handles = tuple(removed)
    if history := _current.get():
        history.removed = handles
    before_removal(handles)


def created(shapes: list[om.MObject]) -> None:
    """作成した変形版の本体と同時復元したフォーカスを同じ履歴に残す。"""
    if shapes and _interactive():
        handles = tuple(om.MObjectHandle(obj) for obj in shapes)
        if history := _current.get():
            history.created = handles
        else:
            track(DrawHistory(created=handles))
