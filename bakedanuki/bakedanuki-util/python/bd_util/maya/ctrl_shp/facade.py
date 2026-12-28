# coding: utf-8
"""シェイプの変更に必要なプラグインを準備し、Maya コマンドを呼び出す。"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from typing import Literal, cast

from maya import cmds
from maya.api import OpenMaya as om

from ..mpx_cmd.round_transform._plugin import (
    ensure_util_commands_plugin_loaded,
)
from ._build import (
    BuildRequest,
    RetainedInputs,
    apply_build,
    apply_move_focus_first,
)
from ._edit_command import DEFORM_COMMAND, FOCUS_COMMAND, commit_edit
from .attribute_edit import (
    AttributeEditResult,
    AttributeRole,
    EditOperation,
    Edits,
    apply_edits,
    prepare_edits,
    unique_names,
)
from .attributes import AttributeValue
from .definition import FOCUS_DEFINITION, ShapeDefinition, shape_definition
from .deformation import DeformationSettings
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
    apply_delete_shapes,
    preview_deformable,
    preview_delete_shapes,
    preview_focus,
    preview_move_focus_first,
    preview_shape,
)
from .settings import FocusSettings, MainSettings, MainValueMemory

__all__ = [
    "set_shape",
    "set_deformable",
    "set_focus",
    "move_focus_first",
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
    main_settings: Mapping[str, MainSettings] | None = None,
    focus_settings: Mapping[str, FocusSettings] | None = None,
    originals: Mapping[str, om.MObjectHandle] | None = None,
    focus_originals: Mapping[str, om.MObjectHandle] | None = None,
    on_deleted: Callable[[bool], None] | None = None,
    retained_inputs: RetainedInputs | None = None,
    value_memory: dict[str, MainValueMemory] | None = None,
) -> None:
    """既存の親を残し、本体の作成・置換または両役の削除を1回の履歴にまとめる。

    同じ形状・版の本体は作り直さない。追加属性付きの置換・削除対象は親単位で
    警告して除外する。`None` では全接続を切断し、変形入力以外は警告する。
    設定は自動保存しない。復元には削除前に取得した設定を渡す。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は除き、空なら何もしない。
        shape_type: `editable_shape_names()` 内の形状名で作成・置換、`None` で本体とフォーカスを削除する。
        deformable: `True` は変形版、`False` は通常版。省略時は既存の版を
            保ち、新規なら保持した版または通常版を使う。削除時は指定しない。
        main_settings: 親のフルパスごとの作成先と同じ形状の設定。
            置換元にない値を補い、変形版同士では現在の接続を優先する。
            軸カラーの変形版から戻すときは Scale の接続・切断を維持し、
            退避した変形タイプと Scale 以外の入力を復元する。退避がなければ
            Scale を変形タイプとして引き継ぐ。
        value_memory: 異なる本体間で移せない値を退避する親フルパスごとの辞書。
            置換成功後だけ更新する。履歴や親の改名への追従は呼び出し側で行う。
        focus_settings: 本体を新規作成する親のフルパスごとのフォーカス設定。
            指定のない親や既存フォーカスは変更しない。
        originals: 削除済みの本体の実体を現在の親フルパスごとに指定する。
        focus_originals: 同時復元するフォーカスの旧実体。両役の変形入力の
            接続元を、新しいシェイプへまとめて対応付ける。
        on_deleted: 削除と Redo 後に `True`、Undo 後に `False` で呼び出す
            一時情報の更新関数。シーンは変更しないこと。
        retained_inputs: 通常版または軸カラーへの置換前に呼び出し側が退避した変形設定。
            置換元の本体の `MObjectHandle` ごとに指定する。置換先にない
            入力のうち退避済みの配線だけ警告を省く。省略時は全て警告する。

    Raises:
        ValueError: 形状や親が不正、または変更できない対象がある場合。
        TypeError: 親、設定、変形状態の型が不正な場合。
        RuntimeError: プラグインのロードや編集に失敗した場合。
    """
    preview = preview_shape(
        *controllers, shape_type=shape_type, deformable=deformable
    )
    if shape_type is None:
        if any(
            arg is not None
            for arg in (
                main_settings,
                focus_settings,
                originals,
                focus_originals,
                retained_inputs,
                value_memory,
            )
        ):
            raise ValueError("削除時に復元用の設定は指定できません。")
        _delete_with_memory(preview, "controller", on_deleted)
        return
    if on_deleted is not None:
        raise ValueError("作成時に on_deleted は指定できません。")
    _build(
        preview,
        shape_definition(shape_type),
        deformable,
        main_settings,
        retained_inputs,
        originals=originals,
        focus_settings=focus_settings,
        focus_originals=focus_originals,
        value_memory=value_memory,
    )


def _originals(
    paths: Iterable[str], handles: Mapping[str, om.MObjectHandle] | None
) -> dict[str, om.MObjectHandle]:
    """変更対象だけに限定し、名前から別のシェイプを引き直さない。"""
    saved = {p: handles[p] for p in paths if handles and p in handles}
    if any(type(handle) is not om.MObjectHandle for handle in saved.values()):
        raise TypeError("削除したシェイプの MObjectHandle を指定してください")
    return saved


def _change_paths(preview: ShapePreview) -> tuple[str, ...]:
    """保護対象を警告し、再確認する親を変更が必要なものに絞る。"""
    preview.warn_skipped()
    preview.raise_for_errors()
    return tuple(
        c.controller_path
        for c in preview.changes
        if not c.skipped and c.action != "unchanged"
    )


def _delete_with_memory(
    preview: ShapePreview,
    scope: Literal["controller", "focus"],
    on_deleted: Callable[[bool], None] | None,
) -> None:
    """None とフォーカス OFF で、削除と呼び出し側の退避情報を同じ履歴にする。"""
    if on_deleted is not None and not callable(on_deleted):
        raise TypeError("on_deleted には関数を指定してください。")
    paths = _change_paths(preview)
    if paths:
        commit_edit(
            FOCUS_COMMAND,
            lambda bd_nodes: apply_delete_shapes(
                bd_nodes, paths, scope, warn_unmanaged=True
            ),
            on_deleted,
        )


def set_deformable(
    *controllers: ControllerInput,
    deformable: bool,
    role: ShapeRole = "main",
    settings: Mapping[str, MainSettings | FocusSettings] | None = None,
    retained_inputs: RetainedInputs | None = None,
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
        retained_inputs: `deformable=False` で呼び出し側が退避した変形設定。
            置換元のシェイプの `MObjectHandle` ごとに指定する。通常版にない
            入力のうち退避済みの配線だけ警告を省く。省略時は全て警告する。

    Raises:
        ValueError: 役割や親が不正、または変更できない対象がある場合。
        TypeError: 親、設定、変形状態の型が不正な場合。
        RuntimeError: プラグインのロードや置換・復元に失敗した場合。
    """
    preview = preview_deformable(
        *controllers, deformable=deformable, role=role
    )
    _build(
        preview,
        FOCUS_DEFINITION if role == "focus" else None,
        deformable,
        settings,
        retained_inputs,
    )


def _build(
    preview: ShapePreview,
    definition: ShapeDefinition | None,
    deformable: bool | None,
    settings: Mapping[str, MainSettings | FocusSettings] | None,
    retained_inputs: RetainedInputs | None,
    *,
    originals: Mapping[str, om.MObjectHandle] | None = None,
    focus_settings: Mapping[str, FocusSettings] | None = None,
    focus_originals: Mapping[str, om.MObjectHandle] | None = None,
    value_memory: dict[str, MainValueMemory] | None = None,
) -> None:
    """変更する親だけに絞って、同じ役割の一時保持情報をコマンドに渡す。"""
    if retained_inputs:
        if deformable is not False and not (
            definition and definition.scale_only
        ):
            raise ValueError(
                "変形入力の退避は通常版または軸カラーへの置換時に指定します。"
            )
        if any(
            type(key) is not om.MObjectHandle
            or type(value) is not DeformationSettings
            for key, value in retained_inputs.items()
        ):
            raise TypeError("置換元の MObjectHandle と変形設定が必要です。")
    paths = _change_paths(preview)
    if not paths:
        return
    records = {p: settings[p] for p in paths if settings and p in settings}
    # 明示された本体の作成と、既存の役割の版だけを変える操作を区別する
    focus = definition is FOCUS_DEFINITION
    existing_only = definition is None or focus
    expected = FocusSettings if focus else MainSettings
    if any(type(setting) is not expected for setting in records.values()):
        raise TypeError(f"{expected.__name__} の設定を指定してください")

    # 退避した配線と削除済みの実体は、名前に変換せず同期コマンドへ渡す
    if (
        retained_inputs
        or focus_settings
        or originals
        or focus_originals
        or value_memory is not None
    ):
        # 実行中の退避情報は分離し、途中で失敗したときは呼び出し側に戻さない
        staged = None
        if value_memory is not None:
            if type(value_memory) is not dict:
                raise TypeError("本体の退避情報は辞書で指定してください")
            staged = {p: value_memory[p] for p in paths if p in value_memory}
            if any(
                type(item) is not MainValueMemory for item in staged.values()
            ):
                raise TypeError("MainValueMemory の退避情報を指定してください")
        boxes = {
            p: focus_settings[p]
            for p in paths
            if focus_settings and p in focus_settings
        }
        if any(type(item) is not FocusSettings for item in boxes.values()):
            raise TypeError("FocusSettings の設定を指定してください")
        request = BuildRequest(
            paths,
            definition,
            existing_only,
            deformable,
            records,
            originals=_originals(paths, originals),
            focus_settings=boxes,
            focus_originals=_originals(boxes, focus_originals),
            retained_inputs=dict(retained_inputs) if retained_inputs else None,
            value_memory=staged,
        )
        _ensure_nodes()
        commit_edit(
            DEFORM_COMMAND if retained_inputs else FOCUS_COMMAND,
            lambda bd_nodes: apply_build(bd_nodes, request),
        )
        if value_memory is not None and staged is not None:
            value_memory.update(staged)
        return

    # 実体の受け渡しが不要な作成・置換は従来のコマンド引数で実行する
    flags: dict[str, str | bool] = {}
    if definition is None or focus:
        flags["existingRole"] = "focus" if focus else "main"
    else:
        flags["shapeType"] = definition.name
    if deformable is not None:
        flags["deformable"] = deformable
    if records:
        flags["cubeSettings"] = encode_settings(records)
    command = _shape_command(preview, CreateCtrlShpCubesCommand)
    command(*paths, **flags)


def set_focus(
    *controllers: ControllerInput,
    enabled: bool,
    settings: Mapping[str, FocusSettings] | None = None,
    originals: Mapping[str, om.MObjectHandle] | None = None,
    on_deleted: Callable[[bool], None] | None = None,
) -> None:
    """フォーカスだけを作成または削除し、複数の親を一度に Undo できるようにする。

    初回は通常版を最初のシェイプとして作る。本体のない親には作らず、
    既存のフォーカスの版や位置は変えない。削除時は追加属性を持つ対象を
    親ごとに除外し、全ての接続を切ってから削除する。変形入力以外の
    接続は両端を警告し、削除の Undo でのみ復旧する。

    Args:
        *controllers: 対象の親。重複する指定は最初の1つにまとめる。
        enabled: 作成なら `True`、削除なら `False`。
        settings: 作成時に使う親のフルパスごとの設定。変形版の設定なら
            変形版を作り、変形入力の接続も復元する。
        originals: 現在の親のフルパスと削除したフォーカスの実体の対応。
            同時に復元するフォーカス同士の変形接続を新しい実体に結び直す。
        on_deleted: 削除時の一時記録を更新する関数。成功時と Redo 後は
            `True`、Undo 後は `False` を渡す。シーンは変更しないこと。

    Raises:
        ValueError: 操作に合わない引数を指定した場合や変更できない親がある場合。
        TypeError: 親、設定、引数の型が不正な場合。
        RuntimeError: 作成、配置、接続の復元または削除に失敗した場合。
    """
    preview = preview_focus(*controllers, enabled=enabled)
    if not enabled and (settings is not None or originals is not None):
        raise ValueError("削除時に復元用の設定は指定できません。")
    if not enabled:
        _delete_with_memory(preview, "focus", on_deleted)
        return
    if on_deleted is not None:
        raise ValueError("作成時に on_deleted は指定できません。")
    paths = _change_paths(preview)
    if not paths:
        return

    # 作成対象だけに情報を限定し、対になる実体は名前では照合しない
    saved = {p: settings[p] for p in paths if settings and p in settings}
    if any(type(item) is not FocusSettings for item in saved.values()):
        raise TypeError("FocusSettings の設定を指定してください")
    old = _originals(saved, originals)
    request = BuildRequest(paths, FOCUS_DEFINITION, False, None, saved, old)
    commit_edit(FOCUS_COMMAND, lambda bd_nodes: apply_build(bd_nodes, request))


def move_focus_first(*controllers: ControllerInput) -> None:
    """既存のフォーカスだけを最初のシェイプに移し、他の子の相対順を保つ。

    フォーカスのない親と移動不要の親は省き、変更全体を1回で Undo できる。
    対象の追加属性や接続、調整用の枠の表示状態は変更しない。

    Raises:
        ValueError: 同じ役割のシェイプが複数ある場合や、移動できない親がある場合。
        RuntimeError: シェイプの移動に失敗した場合。
    """
    preview = preview_move_focus_first(*controllers)
    preview.raise_for_errors()
    if not preview.would_change:
        return
    paths = tuple(
        c.controller_path for c in preview.changes if c.action == "reorder"
    )
    commit_edit(
        FOCUS_COMMAND,
        lambda bd_nodes: apply_move_focus_first(bd_nodes, paths),
    )


def delete_shapes(*controllers: ControllerInput, scope: DeleteScope) -> None:
    """指定した役割の全入出力を切断し、親を残してシェイプを削除する。

    追加属性のある削除対象は親単位で警告して除外する。他の中止理由があれば
    全件を変更しない。接続を含む復旧は Maya の Undo で行う。再作成用の
    一時情報は保存しない。変更した全件を1回で Undo／Redo できる。

    Args:
        *controllers: `shape_state` と同じ親の指定。重複は最初の指定だけを使う。
        scope: `"all"` は本体とフォーカスの両方、`"focus"` はフォーカスのみ。
            通常版と変形版を区別せず対象にする。

    Raises:
        ValueError: 範囲、親、削除対象または切断する接続に問題がある場合。
        TypeError: 親が transform 系以外の場合。
        RuntimeError: プラグインのロードや切断・削除に失敗した場合。
    """
    _delete(preview_delete_shapes(*controllers, scope=scope), scope)


def _delete(preview: ShapePreview, scope: DeleteScope) -> None:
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
    command(*paths, deleteScope=scope)


def _ensure_nodes() -> None:
    """シェイプの作成が必要な場合にだけノードをロードする。"""
    if not cmds.pluginInfo("bdUtilNodes", query=True, loaded=True):
        cmds.loadPlugin("bdUtilNodes.mll", quiet=True)


def _shape_command(
    preview: ShapePreview,
    command_type: (
        type[CreateCtrlShpCubesCommand] | type[DeleteCtrlShpCubesCommand]
    ),
) -> Callable[..., object]:
    """作成時だけノードをロードし、使用する Undo 対応コマンドを返す。"""
    try:
        if command_type is CreateCtrlShpCubesCommand:
            _ensure_nodes()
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
    role: AttributeRole = "main",
) -> AttributeEditResult:
    """本体、フォーカスまたは親 joint の対象属性に絶対値を設定する。

    ロックや入力接続はそのまま残し、編集できる対象の値をすべて検証して
    から変更する。全件同値または除外なら履歴を追加しない。`deformType`
    と変形入力の操作には `DeformInputs` を使用する。

    Args:
        *controllers: `shape_state` と同じ親の指定。省略時は対象なし。
        values: 末端属性のロングネームと値の対応。距離は cm、角度は度。
            enum は整数の番号、bool は `True` または `False` を指定する。
        linked_values: 編集可能な主属性があるシェイプで同時に設定する別の属性と絶対値。
            連動属性を指定値にできないシェイプはまとめて除外する。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス、
            `"joint"` は親 joint の `drawStyle` のみ。

    Returns:
        変更、同値、除外ごとの対象と除外理由。形状にない属性は `skipped` に
        `applies=False` で含める。変更分は1回で Undo できる。

    Raises:
        ValueError: 親が不明、属性が定義外、または変更後の値が範囲外の場合。
        TypeError: 親や値の型が不正な場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "set", linked_values, role)


def add_values(
    *controllers: ControllerInput,
    values: Mapping[str, int | float],
    linked_values: Mapping[str, AttributeValue] | None = None,
    role: ShapeRole = "main",
) -> AttributeEditResult:
    """本体またはフォーカスの現在値に属性ごとの指定量を加算する。

    Args:
        *controllers: `set_values` と同じ親の指定。
        values: 末端属性名と加算量の対応。距離は cm、角度は度、整数属性は
            整数で指定する。減算する場合は負数を指定する。
        linked_values: 演算せずに同時に設定する属性と値。`set_values` と同じ。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス。

    Returns:
        `set_values` と同じ結果。範囲外の結果があれば全件を変更しない。

    Raises:
        ValueError: 親や属性名が不正、または計算結果が範囲外の場合。
        TypeError: 親や加算量の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "add", linked_values, role)


def multiply_values(
    *controllers: ControllerInput,
    values: Mapping[str, int | float],
    linked_values: Mapping[str, AttributeValue] | None = None,
    role: ShapeRole = "main",
) -> AttributeEditResult:
    """本体またはフォーカスの現在値に属性ごとの倍率を掛ける。

    Args:
        *controllers: `set_values` と同じ親の指定。
        values: 末端属性名と単位のない倍率の対応。0倍と負の倍率も指定できる。
            整数属性では積を四捨五入し、ちょうど中間なら 0 から遠い方を取る。
        linked_values: 演算せずに同時に設定する属性と値。`set_values` と同じ。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス。

    Returns:
        `set_values` と同じ結果。範囲外の結果があれば全件を変更しない。

    Raises:
        ValueError: 親や属性名が不正、または計算結果が範囲外の場合。
        TypeError: 親や倍率の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "multiply", linked_values, role)


def divide_values(
    *controllers: ControllerInput,
    values: Mapping[str, int | float],
    linked_values: Mapping[str, AttributeValue] | None = None,
    role: ShapeRole = "main",
) -> AttributeEditResult:
    """本体またはフォーカスの現在値を属性ごとの除数で割る。

    Args:
        *controllers: `set_values` と同じ親の指定。
        values: 末端属性名と単位のない除数の対応。負の除数も指定できる。
            整数属性では商を四捨五入し、ちょうど中間なら 0 から遠い方を取る。
        linked_values: 演算せずに同時に設定する属性と値。`set_values` と同じ。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス。

    Returns:
        `set_values` と同じ結果。範囲外の結果があれば全件を変更しない。

    Raises:
        ValueError: 親や属性名が不正、または計算結果が範囲外の場合。
        ZeroDivisionError: 編集可能な属性に 0 を除数として指定した場合。
        TypeError: 親や除数の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(controllers, values, "divide", linked_values, role)


def negate_values(
    *controllers: ControllerInput,
    names: Iterable[str],
    role: ShapeRole = "main",
) -> AttributeEditResult:
    """本体またはフォーカスの数値の正負を反転し、範囲外になる項目だけを除外する。

    Args:
        *controllers: `set_values` と同じ親の指定。
        names: 数値属性のロングネーム、またはその列。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス。

    Returns:
        `set_values` と同じ結果。反転できない値の理由は `skipped` に含める。

    Raises:
        ValueError: 親や属性名が不正な場合。
        TypeError: 親の型が不正、または bool や enum を指定した場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    return _edit_values(
        controllers,
        dict.fromkeys(unique_names(names), -1),
        "negate",
        role=role,
    )


def _edit_values(
    controllers: tuple[ControllerInput, ...],
    values: Mapping[str, AttributeValue],
    operation: EditOperation,
    linked_values: Mapping[str, AttributeValue] | None = None,
    role: AttributeRole = "main",
) -> AttributeEditResult:
    """全件を検証してから、差分だけを1回の Undo にまとめて書き込む。"""
    result, edits = prepare_edits(
        controllers, values, operation, role, linked_values
    )
    commit_edits(edits, role)
    return result


def commit_edits(edits: Edits, role: AttributeRole) -> None:
    """検証済みの変更前後の値を1件の Maya コマンドで確定する。"""
    if not edits:
        return

    # 本体用の既存のコマンドにフォーカスの同名属性を渡さない
    if role == "focus":
        commit_edit(
            FOCUS_COMMAND,
            lambda bd_nodes: apply_edits(bd_nodes, edits, role=role),
        )
        return

    # 照会や同値の再指定ではコマンドをロードしない
    try:
        ensure_util_commands_plugin_loaded()
        command = cast(
            Callable[..., object],
            getattr(cmds, EditCtrlShpAttributesCommand.COMMAND_NAME),
        )
    except (RuntimeError, AttributeError) as error:
        raise RuntimeError(
            f"属性編集コマンドを準備できません。{error}"
        ) from error
    payload = json.dumps(edits, allow_nan=False)
    if role == "joint":
        command(payload, joint=True)
    else:
        command(payload)


def reset_values(
    *controllers: ControllerInput,
    names: Iterable[str] = (),
    groups: Iterable[str] = (),
    role: AttributeRole = "main",
) -> AttributeEditResult:
    """本体、フォーカスまたは親 joint の属性とグループを既定値に戻す。

    Args:
        *controllers: `set_values` と同じ親の指定。
        names: 末端属性のロングネーム、またはその列。
        groups: `Axis` などの属性グループ名、またはその列。各形状の順に展開する。
        role: 既定の `"main"` は本体、`"focus"` はフォーカス、
            `"joint"` は親 joint の `Joint` グループの `drawStyle` のみ。

    Returns:
        `set_values` と同じ結果。指定の重複を除き、両方が空なら何もしない。

    Raises:
        ValueError: 親、属性名、グループ名が不正な場合。
        TypeError: 親が transform 系以外の場合。
        RuntimeError: コマンドの準備や編集に失敗した場合。
    """
    result, edits = prepare_edits(
        controllers,
        {},
        "reset",
        role,
        reset_names=unique_names(names),
        groups=unique_names(groups),
    )
    commit_edits(edits, role)
    return result
