# coding: utf-8
"""シェイプの変更に必要なプラグインを準備し、Maya コマンドを呼び出す。"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from typing import cast

from maya import cmds

from ..mpx_cmd.round_transform._plugin import (
    ensure_util_commands_plugin_loaded,
)
from .attribute_edit import AttributeEditResult, prepare_edits, reset_values
from .attributes import AttributeValue
from .inspection import ControllerInput
from .mpx_command import (
    CreateCtrlShpCubesCommand,
    DeleteCtrlShpCubesCommand,
    EditCtrlShpAttributesCommand,
)
from .operation import preview_shape
from .settings import CubeSettings

__all__ = ["set_shape", "set_attributes", "reset_attributes"]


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


def set_attributes(
    *controllers: ControllerInput,
    values: Mapping[str, AttributeValue],
    relative: bool = False,
) -> AttributeEditResult:
    """通常版 Cube の指定属性を、親ごとに一度ずつまとめて編集する。

    ロックや入力接続はそのまま残し、編集できる対象の値をすべて検証して
    から変更する。全件同値または除外なら履歴を追加しない。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        values: 末端属性のロングネームと値の対応。距離は cm、角度は度。
            enum は整数の番号、bool は `True` または `False` を指定する。
        relative: `True` で数値を各本体の現在値に加算する。減算は負数で指定する。

    Returns:
        変更、同値、除外ごとの対象と除外理由。変更分は1回で Undo できる。

    Raises:
        ValueError: 親が不明、属性が定義外、または変更後の値が範囲外の場合。
        TypeError: 親や値の型が不正、または bool や enum に相対値を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    if type(relative) is not bool:
        raise TypeError("relative には bool を指定してください")
    result, edits = prepare_edits(controllers, values, relative)
    if not edits:
        return result

    # 照会や同値の再指定ではコマンドをロードしない
    try:
        ensure_util_commands_plugin_loaded()
        command = cast(
            Callable[[str], object],
            getattr(cmds, EditCtrlShpAttributesCommand.COMMAND_NAME),
        )
    except (RuntimeError, AttributeError) as error:
        raise RuntimeError(
            f"Cube の属性編集コマンドを準備できません。{error}"
        ) from error
    command(json.dumps(edits, allow_nan=False))
    return result


def reset_attributes(
    *controllers: ControllerInput,
    names: Iterable[str] = (),
    groups: Iterable[str] = (),
) -> AttributeEditResult:
    """通常版 Cube の指定した属性とグループを既定値に戻す。

    Args:
        *controllers: `set_attributes` と同じ親の指定。
        names: 末端属性のロングネーム、またはその列。
        groups: `Axis` などの属性グループ名、またはその列。

    Returns:
        `set_attributes` と同じ結果。指定の重複を除き、両方が空なら何もしない。

    Raises:
        ValueError: 親、属性名、グループ名が不正な場合。
        TypeError: 親が transform 系以外の場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return set_attributes(*controllers, values=reset_values(names, groups))
