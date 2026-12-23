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
from .attribute_edit import (
    AttributeEditResult,
    EditOperation,
    Edits,
    default_values,
    prepare_edits,
    unique_names,
)
from .attributes import AttributeValue
from .inspection import ControllerInput
from .mpx_command import (
    CreateCtrlShpCubesCommand,
    DeleteCtrlShpCubesCommand,
    EditCtrlShpAttributesCommand,
)
from .operation import preview_shape
from .settings import CubeSettings

__all__ = [
    "set_shape",
    "set_values",
    "add_values",
    "multiply_values",
    "divide_values",
    "negate_values",
    "reset_values",
]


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
        cube_settings: 親の `controller_path` をキーにした通常版 Cube の設定。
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

    # 変形設定を捨てて通常版を作らないよう、コマンドの準備前に対象を絞る
    deleting = shape_type is None
    records: dict[str, tuple[str, tuple[tuple[str, AttributeValue], ...]]] = {}
    if not deleting and cube_settings:
        for change in preview.changes:
            if change.action != "create":
                continue
            setting = cube_settings.get(change.controller_path)
            if setting is None:
                continue
            if type(setting) is not CubeSettings or setting.deformable:
                raise ValueError("通常版 Cube の設定を指定してください")
            records[change.controller_path] = (setting.name, setting.values)

    # 作成時だけノードをロードし、削除時も共通の Undo 用コマンドを使う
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
    if records:
        command(*paths, cubeSettings=json.dumps(records, allow_nan=False))
        return
    command(*paths)


def set_values(
    *controllers: ControllerInput,
    values: Mapping[str, AttributeValue],
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> AttributeEditResult:
    """通常版 Cube の指定属性に、親ごとに一度ずつ絶対値を設定する。

    ロックや入力接続はそのまま残し、編集できる対象の値をすべて検証して
    から変更する。全件同値または除外なら履歴を追加しない。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        values: 末端属性のロングネームと値の対応。距離は cm、角度は度。
            enum は整数の番号、bool は `True` または `False` を指定する。
        linked_values: 編集可能な主属性がある本体で同時に設定する別の属性と絶対値。
            連動属性を指定値にできない本体はまとめて除外する。

    Returns:
        変更、同値、除外ごとの対象と除外理由。変更分は1回で Undo できる。

    Raises:
        ValueError: 親が不明、属性が定義外、または変更後の値が範囲外の場合。
        TypeError: 親や値の型が不正な場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "set", linked_values)


def add_values(
    *controllers: ControllerInput,
    values: Mapping[str, int | float],
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> AttributeEditResult:
    """通常版 Cube の各本体の現在値に属性ごとの指定量を加算する。

    Args:
        *controllers: `set_values` と同じ親の指定。
        values: 末端属性名と加算量の対応。距離は cm、角度は度、整数属性は
            整数で指定する。減算する場合は負数を指定する。
        linked_values: 演算せずに同時に設定する属性と値。`set_values` と同じ。

    Returns:
        `set_values` と同じ結果。範囲外の結果があれば全件を変更しない。

    Raises:
        ValueError: 親や属性名が不正、または計算結果が範囲外の場合。
        TypeError: 親や加算量の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "add", linked_values)


def multiply_values(
    *controllers: ControllerInput,
    values: Mapping[str, int | float],
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> AttributeEditResult:
    """通常版 Cube の各本体の現在値に属性ごとの倍率を掛ける。

    Args:
        *controllers: `set_values` と同じ親の指定。
        values: 末端属性名と単位のない倍率の対応。0倍と負の倍率も指定できる。
            整数属性では積を四捨五入し、ちょうど中間なら 0 から遠い方を取る。
        linked_values: 演算せずに同時に設定する属性と値。`set_values` と同じ。

    Returns:
        `set_values` と同じ結果。範囲外の結果があれば全件を変更しない。

    Raises:
        ValueError: 親や属性名が不正、または計算結果が範囲外の場合。
        TypeError: 親や倍率の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "multiply", linked_values)


def divide_values(
    *controllers: ControllerInput,
    values: Mapping[str, int | float],
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> AttributeEditResult:
    """通常版 Cube の各本体の現在値を属性ごとの除数で割る。

    Args:
        *controllers: `set_values` と同じ親の指定。
        values: 末端属性名と単位のない除数の対応。負の除数も指定できる。
            整数属性では商を四捨五入し、ちょうど中間なら 0 から遠い方を取る。
        linked_values: 演算せずに同時に設定する属性と値。`set_values` と同じ。

    Returns:
        `set_values` と同じ結果。範囲外の結果があれば全件を変更しない。

    Raises:
        ValueError: 親や属性名が不正、または計算結果が範囲外の場合。
        ZeroDivisionError: 編集可能な属性に 0 を除数として指定した場合。
        TypeError: 親や除数の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "divide", linked_values)


def negate_values(
    *controllers: ControllerInput, names: Iterable[str]
) -> AttributeEditResult:
    """通常版 Cube の数値の正負を反転し、範囲外になる項目だけを除外する。

    Args:
        *controllers: `set_values` と同じ親の指定。
        names: 数値属性のロングネーム、またはその列。

    Returns:
        `set_values` と同じ結果。反転できない値の理由は `skipped` に含める。

    Raises:
        ValueError: 親や属性名が不正な場合。
        TypeError: 親の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(
        controllers, dict.fromkeys(unique_names(names), -1), "negate"
    )


def _edit_values(
    controllers: tuple[ControllerInput, ...],
    values: Mapping[str, AttributeValue],
    operation: EditOperation,
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> AttributeEditResult:
    """全件を検証してから、差分だけを1回の Undo にまとめて書き込む。"""
    result, edits = prepare_edits(
        controllers, values, operation, linked_values
    )
    commit_edits(edits)
    return result


def commit_edits(edits: Edits) -> None:
    """検証済みの変更前後の値を1件の Maya コマンドで確定する。"""
    if not edits:
        return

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


def reset_values(
    *controllers: ControllerInput,
    names: Iterable[str] = (),
    groups: Iterable[str] = (),
) -> AttributeEditResult:
    """通常版 Cube の指定した属性とグループを既定値に戻す。

    Args:
        *controllers: `set_values` と同じ親の指定。
        names: 末端属性のロングネーム、またはその列。
        groups: `Axis` などの属性グループ名、またはその列。

    Returns:
        `set_values` と同じ結果。指定の重複を除き、両方が空なら何もしない。

    Raises:
        ValueError: 親、属性名、グループ名が不正な場合。
        TypeError: 親が transform 系以外の場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return set_values(*controllers, values=default_values(names, groups))
