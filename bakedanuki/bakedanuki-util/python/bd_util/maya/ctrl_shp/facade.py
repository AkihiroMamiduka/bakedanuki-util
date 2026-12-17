# coding: utf-8
"""シェイプの変更に必要なプラグインを準備し、Maya コマンドを呼び出す。"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from maya import cmds

from ..mpx_cmd.round_transform._plugin import (
    ensure_util_commands_plugin_loaded,
)
from .inspection import ControllerInput
from .mpx_command import CreateCtrlShpCubesCommand
from .operation import preview_shape

__all__ = ["set_shape"]


def set_shape(*controllers: ControllerInput, shape_type: str | None) -> None:
    """本体のない親に通常版 Cube を一括作成し、既存の通常版 Cube を維持する。

    変更時だけプラグインをロードし、選択を保って1回の Undo で戻せるようにする。
    全件を検証し、途中で失敗した場合は作成したシェイプを巻き戻す。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は除き、空なら何もしない。
        shape_type: 作成する形状名。現在は `"Cube"` のみ作成できる。
            `None` による削除と既存の本体の置換は未対応。

    Raises:
        ValueError: 形状や親が不正、または変更できない対象がある場合。
        TypeError: 親が transform 系以外の場合。
        RuntimeError: プラグインのロードや作成に失敗した場合。
    """
    preview = preview_shape(*controllers, shape_type=shape_type)
    preview.raise_for_errors()
    if not preview.would_change:
        return

    # 全件の事前確認を通過してから、ノードと Undo 用コマンドを準備する
    try:
        if not cmds.pluginInfo("bdUtilNodes", query=True, loaded=True):
            cmds.loadPlugin("bdUtilNodes.mll", quiet=True)
        ensure_util_commands_plugin_loaded()
        command = cast(
            Callable[..., object],
            getattr(cmds, CreateCtrlShpCubesCommand.COMMAND_NAME),
        )
    except (RuntimeError, AttributeError) as error:
        names = ", ".join(
            c.controller_name for c in preview.changes if c.action == "create"
        )
        raise RuntimeError(
            f"{names} の Cube 作成に必要なプラグインを準備できません。{error}"
        ) from error

    command(*(change.controller_path for change in preview.changes))
