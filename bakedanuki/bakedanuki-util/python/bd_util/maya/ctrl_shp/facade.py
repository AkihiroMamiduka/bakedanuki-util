# coding: utf-8
"""シェイプの変更に必要なプラグインを準備し、Maya コマンドを呼び出す。"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import cast

from maya import cmds

from ..mpx_cmd.round_transform._plugin import (
    ensure_util_commands_plugin_loaded,
)
from .inspection import ControllerInput
from .mpx_command import CreateCtrlShpCubesCommand, DeleteCtrlShpCubesCommand
from .operation import preview_shape
from .settings import CubeSettings

__all__ = ["set_shape"]


def set_shape(
    *controllers: ControllerInput,
    shape_type: str | None,
    cube_settings: Mapping[str, CubeSettings] | None = None,
) -> None:
    """既存の親を維持して通常版 Cube を一括作成・削除する。

    変更時だけ必要なプラグインをロードし、親の選択を保って1回の Undo で
    戻せるようにする。途中で失敗した場合は全件を巻き戻す。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は除き、空なら何もしない。
        shape_type: `"Cube"` で新規作成、`None` で通常版 Cube を削除する。
        cube_settings: 親の `controller_path` をキーにした再作成時の設定。
            指定がない親は既定値を使う。既存の本体には適用しない。

    Raises:
        ValueError: 形状や親が不正、または変更できない対象がある場合。
        TypeError: 親が transform 系以外の場合。
        RuntimeError: プラグインのロードや編集に失敗した場合。
    """
    preview = preview_shape(*controllers, shape_type=shape_type)
    preview.raise_for_errors()
    if not preview.would_change:
        return

    # 作成時だけノードをロードし、削除時も共通の Undo 用コマンドを使う
    deleting = shape_type is None
    command_type = (
        DeleteCtrlShpCubesCommand if deleting else CreateCtrlShpCubesCommand
    )
    try:
        if not deleting and not cmds.pluginInfo(
            "bdUtilNodes", query=True, loaded=True
        ):
            cmds.loadPlugin("bdUtilNodes.mll", quiet=True)
        ensure_util_commands_plugin_loaded()
        command = cast(
            Callable[..., object], getattr(cmds, command_type.COMMAND_NAME)
        )
    except (RuntimeError, AttributeError) as error:
        names = ", ".join(
            c.controller_name
            for c in preview.changes
            if c.action != "unchanged"
        )
        raise RuntimeError(
            f"{names} の Cube 編集に必要なプラグインを準備できません。{error}"
        ) from error

    # Maya の引数では新規作成分の設定だけを文字列として渡す
    paths = tuple(change.controller_path for change in preview.changes)
    if not deleting and cube_settings:
        records = {
            c.controller_path: (setting.name, setting.values)
            for c in preview.changes
            if c.action == "create"
            and (setting := cube_settings.get(c.controller_path)) is not None
        }
        if records:
            command(*paths, cubeSettings=json.dumps(records, allow_nan=False))
            return
    command(*paths)
