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
    encode_settings,
)
from .operation import (
    DeleteScope,
    ShapePreview,
    ShapeRole,
    preview_deformable,
    preview_delete_shapes,
    preview_shape,
)
from .settings import CubeSettings, FocusSettings

__all__ = [
    "set_shape",
    "set_deformable",
    "delete_shapes",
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
    deformable: bool | None = None,
    cube_settings: Mapping[str, CubeSettings] | None = None,
) -> None:
    """既存の親を残し、本体の作成・置換・通常版の削除を1回の履歴にまとめる。

    同じ版の本体は作り直さない。追加属性付きの置換・削除対象は親単位で
    警告して除外する。接続を含めて削除する場合は `delete_shapes` を使う。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は除き、空なら何もしない。
        shape_type: `"Cube"` で作成・置換、`None` で通常版 Cube を削除する。
        deformable: `True` は変形版、`False` は通常版。省略時は既存の版を
            保ち、新規なら保持した版または通常版を使う。削除時は指定しない。
        cube_settings: 親のフルパスごとの設定。置換元にない情報だけ補う。

    Raises:
        ValueError: 形状や親が不正、または変更できない対象がある場合。
        TypeError: 親、設定、変形状態の型が不正な場合。
        RuntimeError: プラグインのロードや編集に失敗した場合。
    """
    preview = preview_shape(
        *controllers, shape_type=shape_type, deformable=deformable
    )
    if shape_type is None:
        _delete(preview, None)
        return
    _build(preview, None, deformable, cube_settings)


def set_deformable(
    *controllers: ControllerInput,
    deformable: bool,
    role: ShapeRole = "main",
    settings: Mapping[str, CubeSettings | FocusSettings] | None = None,
) -> None:
    """既存の本体またはフォーカスだけを通常版・変形版に切り替える。

    指定した役割がない親と同型の親は変更しない。追加属性付きの置換対象は
    警告して除外する。互換性のある入出力を戻し、元の名前と子の位置を保つ。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は除く。
        deformable: `True` は変形版、`False` は通常版。
        role: `"main"` は本体、`"focus"` はフォーカス範囲。
        settings: 親フルパスごとの同じ役割の設定。変形版に戻す場合は
            通常版へ切り替える前に取得した変形タイプと変形入力を復元できる。

    Raises:
        ValueError: 役割や親が不正、または変更できない対象がある場合。
        TypeError: 親、設定、変形状態の型が不正な場合。
        RuntimeError: プラグインのロードや置換・復元に失敗した場合。
    """
    preview = preview_deformable(
        *controllers, deformable=deformable, role=role
    )
    _build(preview, role, deformable, settings)


def _build(
    preview: ShapePreview,
    role: ShapeRole | None,
    deformable: bool | None,
    settings: Mapping[str, CubeSettings | FocusSettings] | None,
) -> None:
    """変更する親だけに絞って、同じ役割の一時保持情報をコマンドに渡す。"""
    preview.warn_skipped()
    preview.raise_for_errors()
    if not preview.would_change:
        return
    paths = tuple(
        change.controller_path
        for change in preview.changes
        if change.action in ("create", "replace") and not change.skipped
    )
    flags: dict[str, str | bool] = {}
    if role is not None:
        flags["existingRole"] = role
    if deformable is not None:
        flags["deformable"] = deformable
    if settings:
        records = {path: settings[path] for path in paths if path in settings}
        expected = FocusSettings if role == "focus" else CubeSettings
        if any(type(setting) is not expected for setting in records.values()):
            raise TypeError(f"{expected.__name__} の設定を指定してください")
        if records:
            flags["cubeSettings"] = encode_settings(records)
    command = _shape_command(preview, CreateCtrlShpCubesCommand)
    command(*paths, **flags)


def delete_shapes(*controllers: ControllerInput, scope: DeleteScope) -> None:
    """指定した役割の全入出力を切断し、親を残してシェイプを削除する。

    追加属性のある削除対象は親単位で警告して除外する。他の中止理由があれば
    全件を変更しない。接続を含む復旧は Maya の Undo で行う。再作成用の
    一時情報は保存しない。変更した全件を1回で Undo／Redo できる。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は最初の指定だけを使う。
        scope: `"all"` は Cube とフォーカスの両方、`"focus"` はフォーカスのみ。
            通常版と変形版を区別せず対象にする。

    Raises:
        ValueError: 範囲、親、削除対象または切断する接続に問題がある場合。
        TypeError: 親が transform 系以外の場合。
        RuntimeError: プラグインのロードや切断・削除に失敗した場合。
    """
    _delete(preview_delete_shapes(*controllers, scope=scope), scope)


def _delete(preview: ShapePreview, scope: DeleteScope | None) -> None:
    """保護した親は一度だけ警告し、変更対象だけをコマンド内で再検証する。"""
    preview.warn_skipped()
    preview.raise_for_errors()
    if not preview.would_change:
        return
    paths = tuple(
        change.controller_path
        for change in preview.changes
        if change.action == "delete" and not change.skipped
    )
    command = _shape_command(preview, DeleteCtrlShpCubesCommand)
    if scope is None:
        command(*paths)
    else:
        command(*paths, deleteScope=scope)


def _shape_command(
    preview: ShapePreview,
    command_type: (
        type[CreateCtrlShpCubesCommand] | type[DeleteCtrlShpCubesCommand]
    ),
) -> Callable[..., object]:
    """作成時だけノードをロードし、使用する Undo 対応コマンドを返す。"""
    try:
        if command_type is CreateCtrlShpCubesCommand and not cmds.pluginInfo(
            "bdUtilNodes", query=True, loaded=True
        ):
            cmds.loadPlugin("bdUtilNodes.mll", quiet=True)
        ensure_util_commands_plugin_loaded()
        return cast(
            Callable[..., object], getattr(cmds, command_type.COMMAND_NAME)
        )
    except (RuntimeError, AttributeError) as error:
        names = ", ".join(
            c.controller_name
            for c in preview.changes
            if c.action != "unchanged" and not c.skipped
        )
        raise RuntimeError(
            f"{names} のシェイプ編集に必要なプラグインを準備できません。{error}"
        ) from error


def set_values(
    *controllers: ControllerInput,
    values: Mapping[str, AttributeValue],
    linked_values: Mapping[str, AttributeValue] | None = None,
) -> AttributeEditResult:
    """通常版・変形版 Cube の共通属性に、親ごとに一度ずつ絶対値を設定する。

    ロックや入力接続はそのまま残し、編集できる対象の値をすべて検証して
    から変更する。全件同値または除外なら履歴を追加しない。`deformType`
    と変形入力の操作には `DeformInputs` を使用する。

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
    """通常版・変形版 Cube の各本体の現在値に属性ごとの指定量を加算する。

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
    """通常版・変形版 Cube の各本体の現在値に属性ごとの倍率を掛ける。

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
    """通常版・変形版 Cube の各本体の現在値を属性ごとの除数で割る。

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
    """通常版・変形版 Cube の数値の正負を反転し、範囲外になる項目だけを除外する。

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
    """通常版・変形版 Cube に共通の属性とグループを既定値に戻す。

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
