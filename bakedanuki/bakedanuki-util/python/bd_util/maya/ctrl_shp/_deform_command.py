# coding: utf-8
"""複数のシェイプの変形操作と呼び出し側の一時情報を一つの履歴にまとめる。"""

from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import cast

from maya import cmds

from ..mpx_cmd.round_transform._plugin import (
    ensure_util_commands_plugin_loaded,
)
from ..node.modifier import ModifierManager
from ._deform_edit import InputEdit, apply_input_edits

COMMAND_NAME = "bdEditCtrlShpDeformation"


@dataclass(frozen=True, slots=True)
class InputRequest:
    """同期コマンドに渡す接続元の実体と、履歴に合わせて一時情報を更新する操作。"""

    edits: tuple[InputEdit, ...]
    update: Callable[[bool], None]

    def apply(self, manager: ModifierManager) -> None:
        """呼び出し側と同じ版の型と関数で全対象を編集する。"""
        apply_input_edits(manager, self.edits)


# ノードを名前で引き直さず、呼び出し元と同じ実体を同期呼び出しの間だけ渡す
_pending: ContextVar[InputRequest | None] = ContextVar(
    "ctrl_shp_deform_request", default=None
)


def take_request(key: str) -> InputRequest:
    """実行中の同期呼び出しと一致する要求だけを一度渡す。"""
    request = _pending.get()
    if request is None or key != str(id(request)):
        raise RuntimeError("DeformInputs から操作を実行してください。")
    _pending.set(None)
    return request


def commit_inputs(
    edits: tuple[InputEdit, ...], update: Callable[[bool], None]
) -> None:
    """シーンに差分がある場合だけ一度の Maya コマンドとして確定する。"""
    if not edits:
        update(True)
        return
    ensure_util_commands_plugin_loaded()
    command = cast(
        Callable[[str], object],
        getattr(cmds, COMMAND_NAME),
    )
    request = InputRequest(edits, update)
    token = _pending.set(request)
    try:
        command(str(id(request)))
    finally:
        _pending.reset(token)
