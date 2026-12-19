# coding: utf-8
"""異なる属性群への明示入力を事前検証し、一つのUndoで適用する。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Literal, TypeAlias

from ....py.arithmetic import ArithmeticOperator
from ._enum_validation import require_enum_validation
from ._plugs_store import PlugWrite
from ._plugs_value_transaction import PlugEditRequest, apply_edit_requests
from .edit_session import MayaEditSession
from .plugs_binding import (
    MayaBoolPlugsBinding,
    MayaEnumPlugsBinding,
    MayaFloatPlugsBinding,
    MayaIntPlugsBinding,
    MayaStringPlugsBinding,
)

__all__ = [
    "MayaArithmeticEdit",
    "MayaBoolValueEdit",
    "MayaFloatValueEdit",
    "MayaIntValueEdit",
    "MayaIntOffsetEdit",
    "MayaFloatOffsetEdit",
    "MayaFloatRoundEdit",
    "MayaEnumValueEdit",
    "MayaStringValueEdit",
    "MayaPlugsValueEdit",
    "apply_plugs_values",
]


def _require_binding(value: object, *expected: type[object]) -> None:
    """動的呼出しから受け取ったBindingの型を確認する。"""
    if not isinstance(value, expected):
        names = "または".join(cls.__name__ for cls in expected)
        raise TypeError(f"bindingには{names}を指定します")


@dataclass(frozen=True)
class MayaArithmeticEdit:
    """各数値属性の評価済みの実値に同じ演算を適用する要求。

    `apply_plugs_values` で全対象の結果を検証してから書き込む。
    整数の乗除は最も近い整数に丸め、ちょうど中間は0から遠い方を選ぶ。

    Attributes:
        binding: 編集先の小数または整数の属性群。
        operator: `+=`、`-=`、`*=`、`/=` のいずれか。
        operand: 加減算では公開単位の増減量。整数属性の加減算は整数で
            指定する。乗除算では単位を持たない倍率または0以外の除数。
    """

    binding: MayaFloatPlugsBinding | MayaIntPlugsBinding
    operator: ArithmeticOperator
    operand: int | float

    def __post_init__(self) -> None:
        """数値属性の `Binding` だけを受け付ける。"""
        _require_binding(
            self.binding, MayaFloatPlugsBinding, MayaIntPlugsBinding
        )


@dataclass(frozen=True)
class MayaBoolValueEdit:
    """一つのbool属性群へ適用する入力を保持する。

    Attributes:
        binding: 編集先のbool Binding。
        value: 設定する真偽値。
    """

    binding: MayaBoolPlugsBinding
    value: bool

    def __post_init__(self) -> None:
        """値の検証は実行前にまとめ、Bindingの型を先に確認する。"""
        _require_binding(self.binding, MayaBoolPlugsBinding)


@dataclass(frozen=True)
class MayaFloatValueEdit:
    """一つの数値属性群へ適用する入力を保持する。

    Attributes:
        binding: 編集先のfloat Binding。
        value: Bindingの公開単位で設定する値。
    """

    binding: MayaFloatPlugsBinding
    value: float

    def __post_init__(self) -> None:
        """値の検証は実行前にまとめ、Bindingの型を先に確認する。"""
        _require_binding(self.binding, MayaFloatPlugsBinding)


@dataclass(frozen=True)
class MayaIntValueEdit:
    """一つの整数属性群へ適用する未変換の整数値を保持する。"""

    binding: MayaIntPlugsBinding
    value: int

    def __post_init__(self) -> None:
        """Bindingの型を確認し、値は一括実行前に検証する。"""
        _require_binding(self.binding, MayaIntPlugsBinding)


@dataclass(frozen=True)
class MayaIntOffsetEdit:
    """整数属性群の各現在値へ同じ整数差分を加える。"""

    binding: MayaIntPlugsBinding
    offset: int

    def __post_init__(self) -> None:
        """Bindingの型を確認し、差分は一括実行前に検証する。"""
        _require_binding(self.binding, MayaIntPlugsBinding)


@dataclass(frozen=True)
class MayaFloatOffsetEdit:
    """数値属性群の各現在値へ同じ増減量を加える。

    Attributes:
        binding: 編集先のfloat Binding。
        offset: Bindingの公開単位で加算する値。
    """

    binding: MayaFloatPlugsBinding
    offset: float

    def __post_init__(self) -> None:
        """値の検証は実行前にまとめ、Bindingの型を先に確認する。"""
        _require_binding(self.binding, MayaFloatPlugsBinding)


@dataclass(frozen=True)
class MayaFloatRoundEdit:
    """各数値属性の現在値を表示単位で個別に四捨五入する。

    Attributes:
        binding: 編集先のfloat Binding。
        decimals: 残す小数桁数。0は整数へ丸める。
    """

    binding: MayaFloatPlugsBinding
    decimals: int

    def __post_init__(self) -> None:
        """値の検証は実行前にまとめ、Bindingの型を先に確認する。"""
        _require_binding(self.binding, MayaFloatPlugsBinding)


@dataclass(frozen=True)
class MayaEnumValueEdit:
    """一つのenum属性群へ適用する整数値を保持する。

    Attributes:
        binding: 編集先のenum Binding。
        value: 設定する選択肢の整数値。
    """

    binding: MayaEnumPlugsBinding
    value: int

    def __post_init__(self) -> None:
        """値の検証は実行前にまとめ、Bindingの型を先に確認する。"""
        _require_binding(self.binding, MayaEnumPlugsBinding)


@dataclass(frozen=True)
class MayaStringValueEdit:
    """一つのstring属性群へ適用する文字列を保持する。"""

    binding: MayaStringPlugsBinding
    value: str

    def __post_init__(self) -> None:
        """Bindingの型を確認し、値は一括実行前に検証する。"""
        _require_binding(self.binding, MayaStringPlugsBinding)


MayaPlugsValueEdit: TypeAlias = (
    MayaArithmeticEdit
    | MayaBoolValueEdit
    | MayaIntValueEdit
    | MayaIntOffsetEdit
    | MayaFloatValueEdit
    | MayaFloatOffsetEdit
    | MayaFloatRoundEdit
    | MayaEnumValueEdit
    | MayaStringValueEdit
)


def _require_edit(value: object) -> MayaPlugsValueEdit:
    """動的呼出しも対応する値入力だけに限定する。"""
    if not isinstance(
        value,
        (
            MayaArithmeticEdit,
            MayaBoolValueEdit,
            MayaIntValueEdit,
            MayaIntOffsetEdit,
            MayaFloatValueEdit,
            MayaFloatOffsetEdit,
            MayaFloatRoundEdit,
            MayaEnumValueEdit,
            MayaStringValueEdit,
        ),
    ):
        raise TypeError("editsにはMayaの属性値入力を指定してください")
    return value


def _prepare_edit(edit: MayaPlugsValueEdit) -> list[PlugWrite]:
    """入力の型対応を保持したまま、既存Storeの事前検証を共用する。"""
    if isinstance(edit, MayaArithmeticEdit):
        return edit.binding.store.prepare_arithmetic(
            edit.operator, edit.operand
        )
    if isinstance(edit, MayaBoolValueEdit):
        return edit.binding.store.prepare_write(edit.value)
    if isinstance(edit, MayaIntValueEdit):
        return edit.binding.store.prepare_write(edit.value)
    if isinstance(edit, MayaIntOffsetEdit):
        return edit.binding.store.prepare_offset(edit.offset)
    if isinstance(edit, MayaFloatValueEdit):
        return edit.binding.store.prepare_write(edit.value)
    if isinstance(edit, MayaFloatOffsetEdit):
        return edit.binding.store.prepare_offset(edit.offset)
    if isinstance(edit, MayaFloatRoundEdit):
        return edit.binding.store.prepare_round(edit.decimals)
    if isinstance(edit, MayaEnumValueEdit):
        return edit.binding.store.prepare_write(edit.value)
    return edit.binding.store.prepare_write(edit.value)


def binding_edit_request(
    binding: (
        MayaBoolPlugsBinding
        | MayaIntPlugsBinding
        | MayaFloatPlugsBinding
        | MayaEnumPlugsBinding
        | MayaStringPlugsBinding
    ),
    prepare: Callable[[], list[PlugWrite]],
) -> PlugEditRequest:
    """直接入力とプレビュー確定を、共通の一括処理契約へ接続する。"""
    store = binding.store
    enum_store = (
        binding.store if isinstance(binding, MayaEnumPlugsBinding) else None
    )

    def notify_failure(message: str) -> None:
        """終了していない表示用Storeだけへ編集失敗を通知する。"""
        if not store.is_disposed:
            store.edit_failed.emit(message)

    return PlugEditRequest(
        store_identity=store,
        target_plugs=store.target_plugs,
        prepare=prepare,
        write_guard=store.write_guard,
        refresh=store.refresh,
        notify_failure=notify_failure,
        enum_context=(
            enum_store.operation_validation if enum_store is not None else None
        ),
        validate_enum=(
            enum_store.validate_operation_definition
            if enum_store is not None
            else None
        ),
        validate_after=store.lifetime_validation,
    )


def apply_plugs_values(
    edits: Sequence[MayaPlugsValueEdit],
    *,
    edit_session: MayaEditSession | None = None,
    enum_validation: Literal["per_write", "operation"] = "per_write",
) -> bool:
    """全要求を事前検証し、差分を一回のUndoで適用する。

    代表属性が編集不可なら要求を拒否し、編集不可の後続属性は除外する。
    適用途中に失敗した場合は変更を復旧し、各Storeを再同期する。

    Args:
        edits: 適用する編集要求。数値は各Bindingの公開単位で指定する。
        edit_session: Mayaへの書き込み中に使う編集セッション。
        enum_validation: `per_write`は各書込み前に全enum定義を照合する。
            `operation`は開始時の定義を固定し、直前に基準と書込み先、終了時に
            全要求の対象を再確認する。異常検出が遅れる場合があり、外部処理の
            副作用と定義変更自体は復旧しない。復旧不能時はエラーを通知する。

    Returns:
        差分を適用した場合は`True`。空入力・全対象が同値なら`False`。

    Raises:
        TypeError: 対応していない編集要求や演算量の型を渡した場合。
        ValueError: 同じBindingまたは属性を複数回指定した場合、値や演算結果が
            属性の範囲外の場合、または`enum_validation`が不正な場合。
        ZeroDivisionError: `MayaArithmeticEdit` で0による除算を指定した場合。

    """
    enum_validation = require_enum_validation(enum_validation)
    requests = tuple(_require_edit(edit) for edit in edits)
    return apply_edit_requests(
        tuple(
            binding_edit_request(edit.binding, partial(_prepare_edit, edit))
            for edit in requests
        ),
        edit_session=edit_session,
        enum_validation=enum_validation,
    )
