# coding: utf-8
"""複数の数値・真偽値・列挙属性のドラッグ編集と、数値の正負反転。"""

from __future__ import annotations

from collections.abc import Callable, Generator, Iterator, Sequence
from contextlib import contextmanager
from math import isfinite
from typing import Generic, TypeAlias, TypeVar, cast

from maya.api import OpenMaya as om
from maya.api import OpenMayaAnim as oma

from ....py._factor_limits import FactorLimits
from ....py.arithmetic import calculate_arithmetic
from ....ui import EnumDefinition
from ..._identity import PlugIdentitySet
from ._connected_plug_write import inspect_connected_plug
from ._float_plug_value import FloatPlugValue
from ._int_plug_value import IntPlugValue
from ._plugs_store import PlugsStore, PlugTarget, PlugWrite
from ._plugs_value_transaction import PlugEditRequest, apply_edit_requests
from .plugs_binding import (
    MayaBoolPlugsBinding,
    MayaEnumPlugsBinding,
    MayaFloatPlugsBinding,
    MayaIntPlugsBinding,
)
from .plugs_value_edits import binding_edit_request

__all__ = [
    "MayaPlugsDragEdit",
    "can_negate_plugs_values",
    "negate_plugs_values",
]


_Numeric: TypeAlias = MayaFloatPlugsBinding | MayaIntPlugsBinding
_Binding: TypeAlias = _Numeric | MayaBoolPlugsBinding | MayaEnumPlugsBinding
_Number = TypeVar("_Number", int, float)
_T = TypeVar("_T", bool, int, float)


def _require_binding(binding: object, *, numeric: bool = False) -> None:
    """動的な呼出しでも数値と列挙を区別し、文字列の行は拒否する。"""
    if isinstance(binding, (MayaFloatPlugsBinding, MayaIntPlugsBinding)):
        return
    if numeric:
        raise TypeError("数値のBindingを指定してください")
    if not isinstance(binding, (MayaBoolPlugsBinding, MayaEnumPlugsBinding)):
        raise TypeError("数値・真偽値・列挙のBindingを指定してください")


def _negated(store: PlugsStore[_Number]) -> Iterator[tuple[int, _Number]]:
    """0以外で反転後の値を格納できる対象だけを列挙する。"""
    if not store.is_writable:
        return
    for index, target in enumerate(store.edit_targets):
        if not target.can_write():
            continue
        value = -target.codec.read()
        if not value:
            continue
        try:
            target.codec.validate(value)
        except ValueError:
            continue
        yield index, value


def can_negate_plugs_values(bindings: Sequence[_Numeric]) -> bool:
    """編集可能で反転後の値が範囲内の0以外の数値があれば `True` を返す。"""
    for binding in bindings:
        _require_binding(binding, numeric=True)
        values = _negated(binding.store)
        if next(values, None) is not None:
            return True
    return False


def _negation(
    store: PlugsStore[_Number],
) -> Callable[[], list[PlugWrite]]:
    """対象ごとの型を保ち、書込み計画を作る時点で実値を取得する。"""

    def prepare() -> list[PlugWrite]:
        """反転対象がなければ行全体をスキップする。"""
        values = dict(_negated(store))
        return store.prepare_indexed_values(values) if values else []

    return prepare


def negate_plugs_values(bindings: Sequence[_Numeric]) -> bool:
    """各数値の正負を反転し、変更を1回のUndoにまとめる。

    Args:
        bindings: 小数または整数の属性群。代表が編集不可ならその行を除く。
            後続の編集できない属性や反転後の値が範囲外の属性は個別に除く。

    Returns:
        実際に値を変更した場合は `True`。
    """
    requests: list[PlugEditRequest] = []
    for binding in bindings:
        _require_binding(binding, numeric=True)
        prepare = _negation(binding.store)
        if binding.store.is_writable:
            requests.append(binding_edit_request(binding, prepare))
    return apply_edit_requests(requests)


@contextmanager
def _without_auto_key(connected: bool) -> Generator[None, None, None]:
    """通常キーやレイヤーに一時値が記録されないよう同期的な書込み中だけ抑える。"""
    auto_key = connected and oma.MAnimControl.autoKeyMode()
    if auto_key:
        oma.MAnimControl.setAutoKeyMode(False)
    try:
        yield
    finally:
        if auto_key:
            oma.MAnimControl.setAutoKeyMode(True)


class _Value(Generic[_T]):
    """開始時の実体と実値を固定し、仮反映後の格納値で外部変更を判別する。"""

    def __init__(
        self,
        target: PlugTarget[_T],
        binding_index: int,
        step: int | float | None,
        items: tuple[int, ...],
        limits: FactorLimits,
    ) -> None:
        """各属性の範囲・単位と、再評価で値が戻る時間入力の有無を記録する。"""
        self.target = target
        self.binding_index = binding_index
        self.original: _T = target.codec.read()
        self.current: _T = self.original
        self.requested: _T = self.original
        self.step = step
        self.items = items
        plug = target.plug
        self.source = plug.sourceWithConversion()
        self.timed = not self.source.isNull and (
            not target.edit_connected
            or inspect_connected_plug(plug).mode != "driven"
        )
        self.low: int | float | None = None
        self.high: int | float | None = None
        self.angle: om.MAngle | None = None
        self.distance: om.MDistance | None = None
        if isinstance(target.codec, IntPlugValue):
            presentation = target.codec.presentation
            self.low, self.high = presentation.minimum, presentation.maximum
        elif isinstance(self.original, float):
            value = FloatPlugValue(plug)
            self.low, self.high = value.hard_limits
            if value.kind == "angle":
                self.angle = plug.asMAngle()
            elif value.kind == "distance":
                self.distance = plug.asMDistance()
        if not items and not isinstance(self.original, bool):
            limits.include(self.original, self.low, self.high)

    def available(self) -> bool:
        """外部からの値変更、削除・ロック・接続変更があった対象は上書きしない。"""
        if not self.target.can_write():
            return False
        # 未接続のMPlug同士は実体比較では一致しない
        source = self.target.plug.sourceWithConversion()
        same = source.isNull if self.source.isNull else source == self.source
        return same and self.target.codec.read() == self.current

    def move(self, count: int) -> float | int:
        """数値は個々の上下限、列挙は各自の定義の端で止める。"""
        if self.items:
            index = self.items.index(self.original)
            return self.items[max(0, min(len(self.items) - 1, index + count))]
        if self.step is None:
            raise ValueError("数値の段数移動には刻み幅が必要です")
        return self.add(self.step * count)

    def add(self, delta: float | int) -> float | int:
        """開始値に累積増減量を加え、この属性の上下限で止める。"""
        value = calculate_arithmetic(self.original, "+=", delta)
        if self.low is not None:
            value = max(value, self.low)
        if self.high is not None:
            value = min(value, self.high)
        return value

    def checked(self, value: float | int | bool) -> _T:
        """操作結果の型と格納可能範囲を全件の書込み前に検証する。"""
        if type(value) is not type(self.original):
            raise TypeError("操作結果の型が開始値と一致しません")
        typed = cast(_T, value)
        self.target.codec.validate(typed)
        return typed

    def write(
        self, value: float | int | bool, *, restoring: bool = False
    ) -> None:
        """Mayaの履歴を作らず、元へ戻す場合は単位変換前の精度を保つ。"""
        plug = self.target.plug
        if self.angle is not None:
            plug.setMAngle(
                self.angle
                if value == self.original
                else om.MAngle(value, om.MAngle.kDegrees)
            )
        elif self.distance is not None:
            plug.setMDistance(
                self.distance
                if value == self.original
                else om.MDistance(value, om.MDistance.kCentimeters)
            )
        elif isinstance(value, bool):
            plug.setBool(value)
        elif isinstance(value, int):
            plug.setInt(value)
        else:
            plug.setDouble(value)
        if not restoring:
            self.requested = cast(_T, value)
        self.current = self.target.codec.read()


_Item: TypeAlias = _Value[bool] | _Value[int] | _Value[float]


def _capture(
    store: PlugsStore[_T],
    binding_index: int,
    items: tuple[int, ...],
    step: int | float | None,
    limits: FactorLimits,
    append: Callable[[_Value[_T]], None],
) -> Callable[[], list[PlugWrite]]:
    """行ごとに開始時の対象を控え、確定時の入力を同じ対象と型で準備する。"""
    if not store.is_writable:
        raise RuntimeError("代表のMaya属性は編集できません")
    selected: dict[int, _Value[_T]] = {}
    for i, target in enumerate(store.edit_targets):
        if not target.can_write():
            continue
        value = _Value(target, binding_index, step, items, limits)
        # 開始項目を決められない未定義の列挙値は維持する
        if items and value.original not in items:
            continue
        selected[i] = value
        append(value)

    def prepare() -> list[PlugWrite]:
        """最終入力だけを通常のUndo付きの編集経路で検証する。"""
        return store.prepare_indexed_values(
            {i: item.requested for i, item in selected.items()}
        )

    return prepare


class MayaPlugsDragEdit:
    """複数ノードの開始値からドラッグ結果を仮反映し、変更分だけを確定する。

    仮反映は Undo 履歴を増やさずにシーンを変更する。必ず `commit()` か
    `cancel()` で終了する。操作中に時刻や対象が変わった場合は取り消す。
    """

    def __init__(
        self,
        bindings: Sequence[_Binding],
        *,
        steps: Sequence[float | int] | None = None,
    ) -> None:
        """各行の開始値と対象別の範囲を取得する。

        Args:
            bindings: 数値、真偽値、列挙のいずれかに揃えた属性群。
                数値は小数・整数を混在でき、列挙は行ごとに定義が異なってよい。
            steps: 数値を段数で動かす場合に各行の正の刻み幅を順に指定する。
                距離はcm、角度は度、整数属性は整数。ほかは `None`。

        Raises:
            TypeError: 属性や刻み幅の型が不正な場合。
            ValueError: 対象が重複する場合や、刻み幅の数や範囲が不正な場合。
            RuntimeError: 代表属性が編集できない場合。
        """
        self._closed = False
        self._time = oma.MAnimControl.currentTime()
        self._limits = FactorLimits()
        self._values: list[_Item] = []
        self._requests: list[PlugEditRequest] = []
        self._definitions: list[
            tuple[MayaEnumPlugsBinding, EnumDefinition]
        ] = []
        self._bindings = tuple(bindings)
        self._kind = ""
        if steps is not None and len(steps) != len(self._bindings):
            raise ValueError("属性群ごとに刻み幅を指定してください")

        # 行をまたいで実体が重複すると、書込み順で結果が変わってしまう
        seen = PlugIdentitySet()
        for i, binding in enumerate(self._bindings):
            _require_binding(binding)
            for plug in binding.store.target_plugs:
                if not seen.add(plug):
                    raise ValueError("同じ属性を複数の入力へ指定できません")
            step = steps[i] if steps is not None else None
            if steps is not None:
                if type(step) not in (float, int) or (
                    isinstance(binding, MayaIntPlugsBinding)
                    and type(step) is not int
                ):
                    raise TypeError(
                        "数値属性の型に合う刻み幅を指定してください"
                    )
                if step is None or not isfinite(step) or step <= 0:
                    raise ValueError("刻み幅には正の有限数を指定してください")

            items: tuple[int, ...] = ()
            if isinstance(binding, MayaEnumPlugsBinding):
                kind = "enum"
                definition = binding.store.definition
                self._definitions.append((binding, definition))
                items = tuple(item.value for item in definition.items)
                if not items:
                    raise ValueError("選択可能な項目がありません")
            elif isinstance(binding, MayaBoolPlugsBinding):
                kind = "bool"
            else:
                kind = "number"
            if (self._kind and kind != self._kind) or (
                kind != "number" and steps is not None
            ):
                raise TypeError("操作する属性の種類を揃えてください")
            self._kind = kind
            prepare = _capture(
                binding.store,
                i,
                items,
                step,
                self._limits,
                self._values.append,
            )
            self._requests.append(binding_edit_request(binding, prepare))
        self._connected = any(not item.source.isNull for item in self._values)

    @property
    def minimum(self) -> float | None:
        """共通倍率の下限を返す。制限がなければ `None`。"""
        return self._limits.minimum

    @property
    def maximum(self) -> float | None:
        """共通倍率の上限を返す。制限がなければ `None`。"""
        return self._limits.maximum

    def _check(self) -> None:
        """書込みの前に時刻、属性の生存、値と接続を照合する。"""
        if self._closed:
            raise RuntimeError("ドラッグ編集は終了しています")
        if (
            self._time != oma.MAnimControl.currentTime()
            or any(not binding.store.is_writable for binding in self._bindings)
            or any(
                binding.store.definition != definition
                for binding, definition in self._definitions
            )
            or any(not item.available() for item in self._values)
        ):
            raise RuntimeError("ドラッグ編集中に時刻または対象が変わりました")

    def _refresh(self) -> None:
        """監視なしの一時Bindingにも確定した状態を反映する。"""
        for binding in self._bindings:
            if not binding.store.is_disposed:
                binding.store.refresh()

    def _preview(
        self, calculate: Callable[[_Item], float | int | bool]
    ) -> None:
        """全件を検証し、直前の入力と異なる対象だけを仮反映する。"""
        self._check()
        changes: list[tuple[_Item, float | int | bool]] = []
        for item in self._values:
            value = item.checked(calculate(item))
            if value != item.requested:
                changes.append((item, value))
        if not changes:
            return
        try:
            with _without_auto_key(self._connected):
                for item, value in changes:
                    item.write(value)
            self._refresh()
        except Exception:
            self.cancel()
            raise

    def preview_steps(self, steps: int) -> None:
        """各開始値から `steps` 段動かし、数値の上下限または列挙の両端で止める。"""
        if type(steps) is not int or self._kind not in ("number", "enum"):
            raise TypeError("数値または列挙の移動段数を整数で指定してください")
        self._preview(lambda item: item.move(steps))

    def preview_deltas(self, deltas: Sequence[float | int]) -> None:
        """行ごとの累積増減量を各ノードの開始値に加えて仮反映する。

        `steps` の指定は不要。各対象の上下限で止め、0で開始値に戻す。

        Args:
            deltas: 構築時の `bindings` と同じ順で指定する符号付き増減量。
                距離はcm、角度は度、整数属性には整数を指定する。

        Raises:
            TypeError: 数値以外の行や、属性と型の合わない増減量を指定した場合。
            ValueError: 行数と増減量の数が異なるか、入力や計算結果が不正な場合。
            RuntimeError: 操作が終了済み、または時刻や対象が変わった場合。
        """
        if self._kind != "number":
            raise TypeError("数値属性を指定してください")
        if len(deltas) != len(self._bindings):
            raise ValueError("属性群ごとに増減量を指定してください")
        self._preview(lambda item: item.add(deltas[item.binding_index]))

    def preview_bool(self, value: bool | None) -> None:
        """真偽値を一括で切り替え、`None` で混在していた開始値を復元する。"""
        if self._kind != "bool" or (
            value is not None and type(value) is not bool
        ):
            raise TypeError("真偽値属性に真偽値または None を指定してください")
        self._preview(lambda item: item.original if value is None else value)

    def preview_factor(self, factor: float) -> float:
        """開始値へ正の倍率を掛け、全対象の範囲で制限した共通倍率を返す。"""
        if self._kind != "number":
            raise TypeError("数値属性を指定してください")
        factor = self._limits.clamp(factor)
        self._preview(
            lambda item: calculate_arithmetic(item.original, "*=", factor)
        )
        return factor

    def _restore(self) -> None:
        """外部で変更された値と、時刻移動後に再評価されたアニメーションは保つ。"""
        moved = self._time != oma.MAnimControl.currentTime()
        failures: list[Exception] = []
        if all(item.current == item.original for item in self._values):
            return
        with _without_auto_key(self._connected):
            for item in reversed(self._values):
                if item.current == item.original or (moved and item.timed):
                    continue
                try:
                    if item.available():
                        item.write(item.original, restoring=True)
                except Exception as error:
                    failures.append(error)
        if failures:
            raise ExceptionGroup("ドラッグ編集の復旧に失敗しました", failures)

    def cancel(self) -> None:
        """仮反映だけを取り消す。終了後は何もしない。"""
        if self._closed:
            return
        self._closed = True
        try:
            self._restore()
        finally:
            self._refresh()

    def commit(self) -> bool:
        """開始値へ戻してから差分を1回のUndoにまとめ、変更の有無を返す。"""
        try:
            self._check()
        except Exception:
            self.cancel()
            raise
        self._closed = True
        try:
            self._restore()
        except Exception:
            self._refresh()
            raise
        return apply_edit_requests(self._requests, enum_validation="operation")
