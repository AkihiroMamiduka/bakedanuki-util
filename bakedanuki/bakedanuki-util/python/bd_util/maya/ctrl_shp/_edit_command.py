# coding: utf-8
"""シェイプの編集と呼び出し側の一時情報を一つの履歴にまとめる。"""

from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import cast

from maya import cmds

from ..mpx_cmd.round_transform._plugin import (
    ensure_util_commands_plugin_loaded,
)
from ..node.nodes import Nodes

DEFORM_COMMAND = "bdEditCtrlShpDeformation"
FOCUS_COMMAND = "bdEditCtrlShpFocus"
ICON_COMMAND = "bdApplyCtrlShpIconSettings"


@dataclass(frozen=True, slots=True)
class EditRequest:
    """呼び出し側の実体を使う初回編集と、履歴に合わせて一時情報を更新する操作。"""

    apply: Callable[[Nodes], None]
    update: Callable[[bool], None] | None


# ノードを名前で引き直さず、呼び出し元と同じ実体を同期呼び出しの間だけ渡す
_pending: ContextVar[EditRequest | None] = ContextVar(
    "ctrl_shp_edit_request", default=None
)


def take_request(key: str) -> EditRequest:
    """実行中の同期呼び出しと一致する要求だけを一度渡す。"""
    request = _pending.get()
    if request is None or key != str(id(request)):
        raise RuntimeError("ctrl_shp の編集 API から操作を実行してください。")
    _pending.set(None)
    return request


def commit_edit(
    command_name: str,
    apply: Callable[[Nodes], None],
    update: Callable[[bool], None] | None = None,
) -> None:
    """対象の実体と更新関数を渡し、一度の Maya コマンドとして確定する。"""
    ensure_util_commands_plugin_loaded()
    if not hasattr(cmds, command_name):
        raise RuntimeError(
            f"{command_name} が未登録です。bdUtilCommands.py を更新し、"
            "シーンを保存してから Maya を再起動してください。"
        )
    command = cast(
        Callable[[str], object],
        getattr(cmds, command_name),
    )
    request = EditRequest(apply, update)
    token = _pending.set(request)
    try:
        command(str(id(request)))
    finally:
        _pending.reset(token)
