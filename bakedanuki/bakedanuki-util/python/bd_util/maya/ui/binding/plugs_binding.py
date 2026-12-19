# coding: utf-8
"""同じ値を複数のMaya属性へ明示入力するMVVMの公開入口。"""

from __future__ import annotations

from collections.abc import Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from functools import partial
from typing import Generic, Protocol, TypeVar, cast

from maya import cmds
from maya.api import OpenMaya as om

from ....py.arithmetic import ArithmeticOperator, calculate_arithmetic
from ....ui import (
    BoolBinding,
    BoolViewModel,
    EnumBinding,
    EnumDefinition,
    EnumViewModel,
    FloatBinding,
    FloatPresentation,
    FloatViewModel,
    IntBinding,
    IntPresentation,
    IntViewModel,
    StringBinding,
    StringViewModel,
    qt,
)
from ....ui.binding.enum._connection import connect_queued_qt_signal
from ....ui.binding.enum.definition import require_enum_value
from ....ui.binding.float._validation import require_float
from ....ui.binding.string._validation import require_string
from ..._identity import ObjectIdentityIndex
from ...node.operator.attr.define.std.at.scalar.numeric.bool import (
    BoolPlugOperator,
)
from ...rounding import round_decimal_half_up
from ._float_plug_value import FloatPlugValue
from ._int_plug_value import IntPlugValue
from ._enum_plug_value import EnumPlugValue
from ._enum_validation import EnumOperationSnapshot, enum_operation_validation
from ._plugs_store import PlugsStore, PlugTarget, PlugWrite, PlugWriteValidator
from .float_plug_resolver import MayaFloatPlug, require_float_plug
from .int_plug_resolver import MayaIntPlug
from .enum_plug_resolver import MayaEnumPlug, require_enum_plug
from .plugs_state import MayaPlugTargetState
from .string_plug_resolver import MayaStringPlug, require_string_plug

__all__ = [
    "MayaBoolPlugsBinding",
    "MayaFloatPlugsBinding",
    "MayaIntPlugBinding",
    "MayaIntPlugsBinding",
    "MayaEnumPlugsBinding",
    "MayaStringPlugsBinding",
]

_ValueT = TypeVar("_ValueT", bool, float, int, str)


class _SetStringAttr(Protocol):
    """Mayaへのstring書込みに必要な型指定を固定する。"""

    def __call__(self, name: str, value: str, *, type: str) -> None:
        """typed string属性へ値を書き込む。"""
        raise NotImplementedError


class _StringCodec:
    """Mayaの単一typed stringを一括編集の公開値へ変換する。"""

    def __init__(self, plug: MayaStringPlug) -> None:
        """配列外のstring属性だけを受け付ける。"""
        self.plug = require_string_plug(plug).plug

    def read(self) -> str:
        """未設定値を空文字として読み取る。"""
        return cast(str, self.plug.asString())

    def to_ui(self, value: str) -> str:
        """復旧値を暗黙変換せず検証する。"""
        return require_string(value)

    def validate(self, value: str) -> str:
        """Mayaが受け付けないNULを変更前に拒否する。"""
        value = self.to_ui(value)
        if "\x00" in value:
            raise ValueError("Maya string属性へNUL文字は書き込めません")
        return value


@dataclass(frozen=True)
class _PreparedStringWrite:
    """string属性一件の値と復旧値を型付き書込みへ渡す。"""

    store: PlugWriteValidator[str]
    target: PlugTarget[str]
    before: str
    value: str

    def validate(self) -> None:
        """直前の対象状態と入力文字列を再検証する。"""
        self.store.validate_write_target(self.target, self.value)
        self.target.codec.validate(self.value)

    def apply(self) -> None:
        """型を明示して変更値をMaya Undoへ積む。"""
        cast(_SetStringAttr, cmds.setAttr)(
            self.target.name(), self.value, type="string"
        )

    def restore(self) -> None:
        """今回の入力で変わった値を元の文字列へ戻す。"""
        before = self.target.codec.to_ui(self.before)
        if self.target.codec.read() != before:
            cast(_SetStringAttr, cmds.setAttr)(
                self.target.name(), before, type="string"
            )


def prepare_string_values(
    store: PlugWriteValidator[str],
    targets: Sequence[PlugTarget[str]],
    value: str,
) -> list[PlugWrite]:
    """stringの差分と型付き書込みを表示用と一時Storeで共有する。"""
    value = require_string(value)
    if "\x00" in value:
        raise ValueError("Maya string属性へNUL文字は書き込めません")
    plan: list[PlugWrite] = []
    for target in targets:
        if not target.state().is_writable:
            continue
        target.codec.validate(value)
        before = target.codec.read()
        if before != value:
            plan.append(_PreparedStringWrite(store, target, before, value))
    return plan


class _BoolCodec:
    """scalar boolと、配列配下ではないcompound子を読み書きする。"""

    def __init__(self, plug: object) -> None:
        """実体の型と祖先を検証し、単一boolの参照を保持する。"""
        if not isinstance(plug, BoolPlugOperator):
            raise TypeError("plugsにはbool用PlugOperatorを指定してください")
        self.plug = plug.plug
        attribute = self.plug.attribute()
        if self.plug.isCompound or not attribute.hasFn(
            om.MFn.kNumericAttribute
        ):
            raise TypeError("単一bool属性を指定してください")
        if (
            om.MFnNumericAttribute(attribute).numericType()
            != om.MFnNumericData.kBoolean
        ):
            raise TypeError("単一bool属性を指定してください")
        ancestor = self.plug
        while True:
            if ancestor.isArray or ancestor.isElement:
                raise TypeError("配列配下の属性には対応していません")
            if not ancestor.isChild:
                break
            ancestor = ancestor.parent()

    def read(self) -> bool:
        """正本のboolを読み取る。"""
        return self.plug.asBool()

    def to_ui(self, value: bool) -> bool:
        """暗黙のtruthiness変換を使わずboolだけを受け付ける。"""
        if type(value) is not bool:
            raise TypeError("valueにはboolを指定してください")
        return value

    def validate(self, value: bool) -> bool:
        """bool入力を検証する。"""
        return self.to_ui(value)


class _FloatCodec:
    """既存のfloat単位変換に一括入力前のhard limit検証を加える。"""

    def __init__(self, plug: MayaFloatPlug) -> None:
        """scalar floatの型と単位種別を検証する。"""
        self.value = FloatPlugValue(require_float_plug(plug).plug)

    def read(self) -> float:
        """公開単位で正本を読み取る。"""
        return self.value.read()

    def to_ui(self, value: float) -> float:
        """復旧値を含め、公開値をMayaの現在単位へ変換する。"""
        return self.value.to_ui(value)

    def validate(self, value: float) -> float:
        """hard limitと格納精度を変更前に検証する。"""
        result = self.to_ui(value)
        minimum, maximum = self.value.hard_limits
        if minimum is not None and value < minimum:
            raise ValueError("入力値は対象属性の下限未満です")
        if maximum is not None and value > maximum:
            raise ValueError("入力値は対象属性の上限を超えています")
        return result


class _EnumCodec:
    """読み取り・復旧は未定義値も保持し、新規入力だけを定義内に制限する。"""

    def __init__(self, plug: MayaEnumPlug) -> None:
        """単一 enum `plug` の値と定義を読み取る codec を作る。"""
        self.value = EnumPlugValue(require_enum_plug(plug).plug)
        self.operation_definition: EnumDefinition | None = None

    def read(self) -> int:
        """未定義値も保持してMayaの実値を返す。"""
        return self.value.read()

    def to_ui(self, value: int) -> int:
        """整数型だけを検証し、未定義値も維持する。"""
        return require_enum_value(value)

    def validate(self, value: int) -> int:
        """操作中の定義変更と、新規入力値が定義内にあるかを検証する。"""
        value = self.to_ui(value)
        expected = self.operation_definition
        definition = (
            self.value.definition
            if expected is None
            else self.value.read_definition(refresh=True)
        )
        if expected is not None and not expected.matches(definition):
            raise ValueError("入力中に対象のenum定義が変わりました")
        definition.require_value(value)
        return value


def _group_enum_attributes(
    plugs: Sequence[MayaEnumPlug],
) -> tuple[tuple[int, ...], ...]:
    """同じ属性実体を共有する対象を初出順にまとめる。"""
    identities = ObjectIdentityIndex()
    groups: list[list[int]] = []
    for index, plug in enumerate(plugs):
        group_index = identities.index(plug.plug.attribute())
        if group_index == len(groups):
            groups.append([])
        groups[group_index].append(index)
    return tuple(tuple(group) for group in groups)


class _EnumPlugsStore(PlugsStore[int]):
    """定義が揃ったenum属性群の代表値と一括入力を提供する。"""

    def __init__(
        self,
        view_model: EnumViewModel,
        plugs: Sequence[MayaEnumPlug],
        owner: qt.QObject,
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
    ) -> None:
        """同じ定義のenum属性群を検証して監視する。"""
        self._view_model = view_model
        self._codecs = tuple(_EnumCodec(plug) for plug in plugs)
        if not self._codecs:
            raise ValueError("plugsには一つ以上の属性を指定してください")
        # 内容やdynamicフラグではなく、定義を共有する属性実体でまとめる
        self._definition_groups = _group_enum_attributes(plugs)
        definition = self._codecs[0].value.definition
        if any(
            not definition.matches(self._codecs[group[0]].value.definition)
            for group in self._definition_groups[1:]
        ):
            raise ValueError(
                "全対象のenum定義（整数値と項目名）を揃えてください"
            )
        self._definitions: tuple[EnumDefinition | None, ...] = ()
        self._operation_definition: EnumDefinition | None = None
        self._operation_available: tuple[bool, ...] = ()
        targets = tuple(
            PlugTarget(
                plug.node,
                plug.plug,
                codec,
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
            )
            for plug, codec in zip(plugs, self._codecs)
        )
        super().__init__(
            targets, owner, monitor=monitor, monitor_lifetime=monitor_lifetime
        )
        view_model.disposed.connect(self.dispose)
        connect_queued_qt_signal(view_model.destroyed, self.dispose)

    @property
    def definition(self) -> EnumDefinition:
        """代表属性の現在のenum定義を返す。"""
        if not self.is_available:
            raise RuntimeError("代表属性は利用できません")
        return self._codecs[0].value.definition

    def _supports_initial_snapshot(self) -> bool:
        """未知の派生Storeでは初回読取りの省略を行わない。"""
        return type(self) is _EnumPlugsStore

    def _initial_snapshot_metadata(self) -> EnumDefinition:
        """状態解析と同時に取得した代表のenum定義を返す。"""
        definition = self._definitions[0]
        if definition is None:
            raise RuntimeError("代表属性は利用できません")
        return definition

    def _initial_snapshot_is_writable(self) -> bool:
        """初回取得済みの定義比較も含めて入力可否を返す。"""
        representative = self._definitions[0]
        return (
            super()._initial_snapshot_is_writable()
            and representative is not None
            and all(
                definition is None or representative.matches(definition)
                for definition in self._definitions[1:]
            )
        )

    def _current_group_definitions(
        self, *, refresh: bool = False
    ) -> tuple[EnumDefinition | None, ...]:
        """共有実体ごとに、利用可能な対象から現在の定義を読み直す。"""
        definitions: list[EnumDefinition | None] = []
        for group in self._definition_groups:
            definition = None
            for index in group:
                if self._targets[index].is_available:
                    value = self._codecs[index].value
                    definition = (
                        value.read_definition(refresh=True)
                        if refresh or self._operation_definition is not None
                        else value.definition
                    )
                    break
            definitions.append(definition)
        return tuple(definitions)

    def _current_definitions(self) -> tuple[EnumDefinition | None, ...]:
        """共有定義を状態同期用の対象順へ展開し、削除済み対象を除外する。"""
        definitions: list[EnumDefinition | None] = [None] * len(self._targets)
        for group, definition in zip(
            self._definition_groups, self._current_group_definitions()
        ):
            for index in group:
                if self._targets[index].is_available:
                    definitions[index] = definition
        return tuple(definitions)

    def _definitions_match(self) -> bool:
        """基準の生存を保ち、利用可能な共有実体同士の最新定義を比較する。"""
        if not self._targets[0].is_available:
            return False
        # 書込みごとの検証では対象順へ展開せず、共有実体だけを比較する
        definitions = self._current_group_definitions()
        representative = definitions[0]
        return representative is not None and all(
            definition is None or representative.matches(definition)
            for definition in definitions[1:]
        )

    @property
    def is_writable(self) -> bool:
        """代表を編集でき、利用可能な対象と定義が一致するか返す。"""
        return super().is_writable and self._definitions_match()

    def validate_write_target(
        self, target: PlugTarget[int], requested: int
    ) -> None:
        """可用性と定義比較の方針を検証し、対象値の検証は共通計画へ委ねる。"""
        super().validate_write_target(target, requested)
        expected = self._operation_definition
        if expected is None:
            if not self._definitions_match():
                raise ValueError("入力中に対象のenum定義が変わりました")
        elif not expected.matches(
            self._codecs[0].value.read_definition(refresh=True)
        ):
            raise ValueError("入力中に代表のenum定義が変わりました")

    @contextmanager
    def operation_validation(self) -> Generator[None, None, None]:
        """操作開始時の定義を固定し、操作の終了時に通常検証へ戻す。"""
        if not self.is_available:
            raise RuntimeError("代表のMaya属性は利用できません")
        with enum_operation_validation(
            self._targets,
            self._codecs,
            partial(self._current_group_definitions, refresh=True),
        ) as snapshot:
            self._operation_definition = snapshot.definition
            self._operation_available = snapshot.available
            try:
                yield
            finally:
                self._operation_available = ()
                self._operation_definition = None

    def validate_operation_definition(self) -> None:
        """未書込み対象も含め、開始時の実体と定義が維持されたか確認する。"""
        expected = self._operation_definition
        if expected is None:
            raise RuntimeError("enumの操作単位の検証は開始されていません")
        if not self.is_available:
            raise RuntimeError("入力中に対象属性が削除されました")
        EnumOperationSnapshot(expected, self._operation_available).validate(
            self._targets,
            partial(self._current_group_definitions, refresh=True),
        )

    def _read_state(self) -> bool:
        """現在の定義・入力状態・値を対象順に同期する。"""
        return self._read_enum_state()

    def _read_initial_state(self) -> None:
        """初回だけ値のDG評価後にenum定義と状態を取得する。"""
        self._read_enum_state(self._read_initial_values())

    def _read_enum_state(
        self, initial_values: tuple[int | None, ...] | None = None
    ) -> bool:
        """定義と状態を共通取得し、初回評価済みの値だけを再利用する。"""
        definitions = self._current_definitions()
        representative = definitions[0]
        states: list[MayaPlugTargetState] = []
        for target, definition in zip(self._targets, definitions):
            state = target.state()
            if (
                representative is not None
                and definition is not None
                and not representative.matches(definition)
            ):
                state = replace(
                    state,
                    is_writable=False,
                    reason="代表属性とenum定義（整数値と項目名）が一致しません",
                )
            states.append(state)
        values = (
            tuple(
                target.codec.read() if state.is_available else None
                for target, state in zip(self._targets, states)
            )
            if initial_values is None
            else tuple(
                value if state.is_available else None
                for value, state in zip(initial_values, states)
            )
        )
        changed = (
            definitions != self._definitions
            or tuple(states) != self._states
            or values != self._values
        )
        self._definitions = definitions
        self._states = tuple(states)
        self._values = values
        self._sync_input_callbacks()
        self._initial_snapshot_needs_resync = self._refresh_pending
        return changed

    def _refresh_view_model(self) -> bool:
        view_model = self._view_model
        if view_model.is_disposed:
            self.dispose()
            return False
        if view_model.store is not self:
            return False
        return view_model.refresh_from_store(self)

    def _validate_attached_view_model(self, view_model: EnumViewModel) -> None:
        if view_model is not self._view_model:
            raise ValueError("構築時のEnumViewModelへ接続してください")

    def dispose(self) -> None:
        """監視を終了し、接続中のViewModelの入力を停止する。"""
        super().dispose()
        view_model = self._view_model
        if not view_model.is_disposed and view_model.store is self:
            view_model.store_became_unavailable(self)


class _BoolPlugsStore(PlugsStore[bool]):
    """bool属性群の代表値と一括入力を対応ViewModelへ提供する。"""

    def _supports_initial_snapshot(self) -> bool:
        """既知のbool Storeだけで初回読取りを再利用する。"""
        return type(self) is _BoolPlugsStore

    def __init__(
        self,
        view_model: BoolViewModel,
        plugs: Sequence[BoolPlugOperator],
        owner: qt.QObject,
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
    ) -> None:
        """全属性を検証してから監視を開始する。"""
        self._view_model = view_model
        targets = tuple(
            PlugTarget(
                plug.node,
                plug.plug,
                _BoolCodec(plug),
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
            )
            for plug in plugs
        )
        super().__init__(
            targets, owner, monitor=monitor, monitor_lifetime=monitor_lifetime
        )

    def _refresh_view_model(self) -> bool:
        """代表と編集可否を同期し、削除時は入力を停止する。"""
        view_model = self._view_model
        if not qt.isValid(view_model) or view_model.is_disposed:
            self.dispose()
            return False
        if view_model.store is not self:
            return False
        return view_model.refresh_from_store(self)


class _FloatPlugsStore(PlugsStore[float]):
    """同種単位の属性群を一つのfloat入力として提供する。"""

    def _supports_initial_snapshot(self) -> bool:
        """既知のfloat Storeだけで初回読取りを再利用する。"""
        return type(self) is _FloatPlugsStore

    def _initial_snapshot_metadata(self) -> FloatPresentation:
        """初回の表示範囲と単位を取得する。"""
        return self.presentation

    def __init__(
        self,
        view_model: FloatViewModel,
        plugs: Sequence[MayaFloatPlug],
        owner: qt.QObject,
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
    ) -> None:
        """単位種別を揃え、代表の表示情報を維持する。"""
        self._view_model = view_model
        codecs = tuple(_FloatCodec(plug) for plug in plugs)
        if not codecs:
            raise ValueError("plugsには一つ以上の属性を指定してください")
        if any(codec.value.kind != codecs[0].value.kind for codec in codecs):
            raise TypeError("属性の単位種別は全対象で揃えてください")
        self._representative_codec = codecs[0]
        self._codecs = codecs
        targets = tuple(
            PlugTarget(
                plug.node,
                plug.plug,
                codec,
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
            )
            for plug, codec in zip(plugs, codecs)
        )
        super().__init__(
            targets,
            owner,
            edit_view_model=view_model,
            monitor=monitor,
            monitor_lifetime=monitor_lifetime,
        )

    @property
    def presentation(self) -> FloatPresentation:
        """代表属性の範囲・表示単位を維持して実値の表示を保つ。"""
        if not self.is_available:
            raise RuntimeError("代表属性は利用できません")
        return self._representative_codec.value.presentation

    def prepare_offset(self, offset: float) -> list[PlugWrite]:
        """各対象の現在値へ公開単位の同じ増減量を加える計画を返す。"""
        offset = require_float(offset, "offset")
        return self._prepare_values(lambda current: current + offset)

    def prepare_arithmetic(
        self, operator: ArithmeticOperator, operand: int | float
    ) -> list[PlugWrite]:
        """公開単位の実値を演算し、各属性の範囲と格納精度で検証する。"""
        return self._prepare_values(
            lambda current: calculate_arithmetic(current, operator, operand)
        )

    def prepare_round(self, decimals: int) -> list[PlugWrite]:
        """各対象の表示単位の現在値を個別に四捨五入する計画を返す。"""
        if type(decimals) is not int:
            raise TypeError("decimalsにはintを指定してください")
        if not 0 <= decimals <= 323:
            raise ValueError("decimalsは0から323の範囲で指定してください")
        if not self.is_writable:
            raise RuntimeError("代表属性は編集できません")
        values: list[float] = []
        for target, codec in zip(self._targets, self._codecs, strict=True):
            if not target.state().is_writable:
                values.append(0.0)
                continue
            presentation = codec.value.presentation
            display = presentation.to_display(codec.read())
            rounded = round_decimal_half_up(display, decimals)
            values.append(presentation.from_display(rounded))
        return self._prepare_values(values)

    def _refresh_view_model(self) -> bool:
        """代表属性の単位、実値、入力可否を同期する。"""
        view_model = self._view_model
        if not qt.isValid(view_model) or view_model.is_disposed:
            self.dispose()
            return False
        if view_model.store is not self:
            return False
        if not self.is_available or not self.is_writable:
            view_model.end_edit()
        return view_model.refresh_from_store(self)


class _IntPlugsStore(PlugsStore[int]):
    """byte・short・longの属性群を整数のまま一括編集する。"""

    def _supports_initial_snapshot(self) -> bool:
        """既知のint Storeだけで初回読取りを再利用する。"""
        return type(self) is _IntPlugsStore

    def _initial_snapshot_metadata(self) -> IntPresentation:
        """初回の表示範囲を取得する。"""
        return self.presentation

    def __init__(
        self,
        view_model: IntViewModel,
        plugs: Sequence[MayaIntPlug],
        owner: qt.QObject,
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
    ) -> None:
        """各属性の型と実体を検証し、代表値の監視を開始する。"""
        self._view_model = view_model
        codecs = tuple(IntPlugValue(plug) for plug in plugs)
        if not codecs:
            raise ValueError("plugsには一つ以上の属性を指定してください")
        self._representative_codec = codecs[0]
        targets = tuple(
            PlugTarget(
                plug.node,
                plug.plug,
                codec,
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
            )
            for plug, codec in zip(plugs, codecs)
        )
        super().__init__(
            targets,
            owner,
            edit_view_model=view_model,
            monitor=monitor,
            monitor_lifetime=monitor_lifetime,
        )

    @property
    def hard_limits(self) -> tuple[int | None, int | None]:
        """代表属性に明示された両側のhard limitを返す。"""
        if not self.is_available:
            raise RuntimeError("代表属性は利用できません")
        return self._representative_codec.hard_limits

    @property
    def presentation(self) -> IntPresentation:
        """代表属性の型固有範囲とhard limitを返す。"""
        if not self.is_available:
            raise RuntimeError("代表属性は利用できません")
        return self._representative_codec.presentation

    def _refresh_view_model(self) -> bool:
        """代表値、範囲と編集可否をViewModelへ同期する。"""
        view_model = self._view_model
        if not qt.isValid(view_model) or view_model.is_disposed:
            self.dispose()
            return False
        if view_model.store is not self:
            return False
        return view_model.refresh_from_store(self)

    def prepare_offset(self, offset: int) -> list[PlugWrite]:
        """編集可能な各属性の現在値へ整数差分を加える計画を作る。"""
        from ....ui.binding.int._validation import require_int

        offset = require_int(offset, "offset")
        return self._prepare_values(lambda current: current + offset)

    def prepare_arithmetic(
        self, operator: ArithmeticOperator, operand: int | float
    ) -> list[PlugWrite]:
        """各整数の現在値を演算し、乗除後の丸めも含めて検証する。"""
        return self._prepare_values(
            lambda current: calculate_arithmetic(current, operator, operand)
        )


class _StringPlugsStore(PlugsStore[str]):
    """複数のMaya string属性を監視して一括入力するStore。"""

    def _supports_initial_snapshot(self) -> bool:
        """既知のstring Storeだけで初回読取りを再利用する。"""
        return type(self) is _StringPlugsStore

    def __init__(
        self,
        view_model: StringViewModel,
        plugs: Sequence[MayaStringPlug],
        owner: qt.QObject,
        *,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
    ) -> None:
        """型付きstring属性を検証し、書込みなしで監視を始める。"""
        self._view_model = view_model
        targets = tuple(
            PlugTarget(
                plug.node,
                plug.plug,
                _StringCodec(plug),
                track_input_state=track_input_state,
            )
            for plug in plugs
        )
        super().__init__(
            targets, owner, monitor=monitor, monitor_lifetime=monitor_lifetime
        )
        self.values_changed.connect(view_model.source_values_changed.emit)
        self.state_changed.connect(view_model.source_changed.emit)
        view_model.disposed.connect(self.dispose)
        connect_queued_qt_signal(view_model.destroyed, self.dispose)

    def prepare_write(self, value: str) -> list[PlugWrite]:
        """全件を先に検証し、差分だけstring専用書込みへ渡す。"""
        value = require_string(value)
        if "\x00" in value:
            raise ValueError("Maya string属性へNUL文字は書き込めません")
        if self._write_depth:
            raise RuntimeError("一括書き込み中に別の入力は開始できません")
        if not self.is_writable:
            raise RuntimeError("代表のMaya属性は編集できません")
        return self._protect_lifetime_writes(
            prepare_string_values(self, self._targets, value)
        )

    def _refresh_view_model(self) -> bool:
        """代表値と入力可否を共有ViewModelへ反映する。"""
        view_model = self._view_model
        if not qt.isValid(view_model) or view_model.is_disposed:
            self.dispose()
            return False
        if view_model.store is not self:
            return False
        return view_model.refresh_from_store(self)

    def _validate_attached_view_model(
        self, view_model: StringViewModel
    ) -> None:
        """専用ViewModel以外への二重接続を拒否する。"""
        if view_model is not self._view_model:
            raise ValueError("構築時のStringViewModelへ接続してください")

    def dispose(self) -> None:
        """callbackを解除し、接続中のCommandを停止する。"""
        super().dispose()
        view_model = self._view_model
        if not view_model.is_disposed and view_model.store is self:
            view_model.store_became_unavailable(self)


class _BoolPlugsViewModel(BoolViewModel):
    """代表との同値判定を行わず、属性群が入力差分を判断する。"""

    def _request_value(self, value: bool) -> bool:
        """ユーザーCommandだけを一括入力へ渡す。"""
        store = self.store
        if self.is_disposed or not isinstance(store, _BoolPlugsStore):
            return False
        return store.request_value(value)


class _FloatPlugsViewModel(FloatViewModel):
    """代表と同値の明示入力も、他対象の差分があれば適用する。"""

    def _request_value(self, value: float) -> bool:
        """Viewの連続編集状態を維持して一括入力を実行する。"""
        store = self.store
        if self.is_disposed or not isinstance(store, _FloatPlugsStore):
            return False
        return store.request_value(value)


class _IntPlugsViewModel(IntViewModel):
    """代表と同値の明示入力も、後続属性の差分へ適用する。"""

    def _request_value(self, value: int) -> bool:
        """整数の変更要求を属性群の差分判定へ渡す。"""
        store = self.store
        if self.is_disposed or not isinstance(store, _IntPlugsStore):
            return False
        return store.request_value(value)


class _EnumPlugsViewModel(EnumViewModel):
    """代表と同値の入力でも、後続対象の差分を適用する。"""

    def _request_value(self, value: int) -> bool:
        """代表と同じ値の入力も、属性群の一括変更へ渡す。"""
        store = self.store
        if self.is_disposed or not isinstance(store, _EnumPlugsStore):
            return False
        return store.request_value(value)


class _StringPlugsViewModel(StringViewModel):
    """代表と同じ明示入力も全属性へ送るViewModel。"""

    def _request_value(self, value: str) -> bool:
        """対象群の差分判定へ文字列をそのまま渡す。"""
        store = self.store
        if self.is_disposed or not isinstance(store, _StringPlugsStore):
            return False
        return store.request_value(value)


class _PlugsBindingState(Generic[_ValueT]):
    """複数プラグの公開集約状態を同じ名前で提供する。"""

    _owned_group: PlugsStore[_ValueT] | None

    @property
    def _group(self) -> PlugsStore[_ValueT]:
        """構築済みの集約Storeを取得する。"""
        if self._owned_group is None:
            raise RuntimeError("属性群のBindingはまだ構築されていません")
        return self._owned_group

    @property
    def is_mixed(self) -> bool:
        """利用可能な対象の確定値が異なるか返す。"""
        return self._group.is_mixed

    @property
    def target_count(self) -> int:
        """入力対象として登録した属性数を返す。"""
        return self._group.target_count

    @property
    def writable_count(self) -> int:
        """個別に書込み可能な対象数を返す。"""
        return self._group.writable_count

    @property
    def target_states(self) -> tuple[MayaPlugTargetState, ...]:
        """代表を先頭とした全対象の状態と除外理由を返す。"""
        return self._group.target_states

    @property
    def state_changed(self) -> qt.QtCore.SignalInstance:
        """混在状態・対象値・編集可否の変更を引数なしで通知する。"""
        return self._group.state_changed

    @property
    def edit_failed(self) -> qt.QtCore.SignalInstance:
        """入力拒否・適用失敗の理由を文字列で通知する。"""
        return self._group.edit_failed


class MayaBoolPlugsBinding(
    _PlugsBindingState[bool], BoolBinding[_BoolPlugsStore]
):
    """複数のMaya bool属性を一つのBool Viewへ接続する。"""

    def __init__(
        self,
        plugs: Sequence[BoolPlugOperator],
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
        parent: qt.QObject | None = None,
    ) -> None:
        """対象を登録し、先頭の実値を書き込まずに初期表示する。

        Args:
            plugs: 代表を先頭にした一つ以上のbool属性。
            key_animated: `True` なら対応する既存の時間カーブを現在時刻で
                常にキー編集する。`edit_connected` とは併用できない。
            edit_connected: `True` なら通常の時間カーブ・SDK・Animation
                Layerへの標準値入力を許可し、Auto Keyに連動する。SDKは
                一時値のみ変更する。constraintや未対応接続は編集しない。
                既定値は `False` で、`key_animated` とは併用できない。
            track_input_state: `True` なら入力接続と現在キーの状態を追跡する。
            monitor: `False` なら外部変更を自動同期しない。一時利用では
                `finally` で `dispose()` を呼び、必要時は `refresh()` する。
            monitor_lifetime: `True` なら削除履歴を監視し、書込みと復旧時に
                同名再作成された別実体へ追従しない。既定は `False`。
                表示用の監視が解除されても、復旧までは削除監視を保持する。
            parent: この Binding を所有する `QObject`。

        Raises:
            ValueError: 対象が空・重複、または `key_animated` と
                `edit_connected` が両方 `True` の場合。

        """
        self._owned_group = None

        def create_store(view_model: BoolViewModel) -> _BoolPlugsStore:
            """専用ViewModelと同じ寿命の集約Storeを生成する。"""
            store = _BoolPlugsStore(
                view_model,
                plugs,
                self,
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
                monitor=monitor,
                monitor_lifetime=monitor_lifetime,
            )
            self._owned_group = store
            return store

        self._initialize(create_store, parent=parent)

    def _create_view_model(self) -> BoolViewModel:
        """属性群専用の入力判定を使用する。"""
        return _BoolPlugsViewModel(parent=self)

    def apply_representative_value(self) -> bool:
        """代表の現在値で、編集可能な後続属性を揃える。

        Returns:
            少なくとも一つの属性値が変わった場合は`True`。
        """
        return self.set_value(self.store.read())

    def refresh(self) -> bool:
        """全対象の状態と代表値を、書き込まず再取得する。

        Returns:
            公開値が変わった場合は`True`。
        """
        self._require_active()
        return self.store.refresh()

    def dispose(self) -> None:
        """所有する全callbackを解除して入力を停止する。"""
        try:
            if self._owned_group is not None:
                self._owned_group.dispose()
        finally:
            super().dispose()


class MayaFloatPlugsBinding(
    _PlugsBindingState[float], FloatBinding[_FloatPlugsStore]
):
    """同種単位の複数Maya属性を一つのFloat Viewへ接続する。"""

    def __init__(
        self,
        plugs: Sequence[MayaFloatPlug],
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
        parent: qt.QObject | None = None,
    ) -> None:
        """対象を検証し、先頭の実値を書き込まずに初期表示する。

        Args:
            plugs: 代表を先頭にした一つ以上の同種単位のfloat属性。
            key_animated: `True` なら対応する既存の時間カーブを現在時刻で
                常にキー編集する。`edit_connected` とは併用できない。
            edit_connected: `True` なら通常の時間カーブ・SDK・Animation
                Layerへの標準値入力を許可し、Auto Keyに連動する。SDKは
                一時値のみ変更する。constraintや未対応接続は編集しない。
                既定値は `False` で、`key_animated` とは併用できない。
            track_input_state: `True` なら入力接続と現在キーの状態を追跡する。
            monitor: `False` なら外部変更を自動同期しない。一時利用では
                `finally` で `dispose()` を呼び、必要時は `refresh()` する。
            monitor_lifetime: `True` なら削除履歴を監視し、書込みと復旧時に
                同名再作成された別実体へ追従しない。既定は `False`。
                表示用の監視が解除されても、復旧までは削除監視を保持する。
            parent: この Binding を所有する `QObject`。

        Raises:
            TypeError: 対象の単位種別が揃っていない場合。
            ValueError: 対象が空・重複、または `key_animated` と
                `edit_connected` が両方 `True` の場合。

        """
        self._owned_group = None

        def create_store(view_model: FloatViewModel) -> _FloatPlugsStore:
            """連続編集と監視を共有する集約Storeを生成する。"""
            store = _FloatPlugsStore(
                view_model,
                plugs,
                self,
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
                monitor=monitor,
                monitor_lifetime=monitor_lifetime,
            )
            self._owned_group = store
            return store

        self._initialize(create_store, parent=parent)

    def _create_view_model(self) -> FloatViewModel:
        """属性群専用の同値判定を使用する。"""
        return _FloatPlugsViewModel(parent=self)

    def apply_representative_value(self) -> bool:
        """代表の未丸め実値で、編集可能な後続属性を揃える。

        Returns:
            少なくとも一つの属性値が変わった場合は`True`。
        """
        return self.set_value(self.store.read())

    def refresh(self) -> bool:
        """全対象の値と状態を、書き込まず再取得する。

        Returns:
            公開値が変わった場合は`True`。
        """
        self._require_active()
        return self.store.refresh()

    def dispose(self) -> None:
        """開いているUndoと全callbackを解除して入力を停止する。"""
        try:
            if self._owned_group is not None:
                self._owned_group.dispose()
        finally:
            super().dispose()


class MayaIntPlugsBinding(_PlugsBindingState[int], IntBinding[_IntPlugsStore]):
    """単一または複数のMaya整数属性を一つのInt Viewへ接続する。"""

    def __init__(
        self,
        plugs: Sequence[MayaIntPlug],
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
        parent: qt.QObject | None = None,
    ) -> None:
        """byte・short・long属性を初期書込みなしで監視する。

        Args:
            plugs: 代表を先頭にした一つ以上の整数PlugOperator。
            key_animated: 時間カーブへ常に現在時刻のキーを設定する場合はTrue。
            edit_connected: Maya標準のAuto Key・SDK・Layer入力を行う場合はTrue。
                `key_animated`との同時指定はできない。
            track_input_state: 入力接続と現在キーの状態を追跡する場合はTrue。
            monitor: `False`なら外部変更を自動同期しない。必要時は`refresh()`し、
                一時利用の終了時には`finally`で`dispose()`を呼ぶ。
            parent: このBindingを所有するQObject。
        """
        self._owned_group = None

        def create_store(view_model: IntViewModel) -> _IntPlugsStore:
            """専用ViewModelと同じ寿命の集約Storeを生成する。"""
            store = _IntPlugsStore(
                view_model,
                plugs,
                self,
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
                monitor=monitor,
                monitor_lifetime=monitor_lifetime,
            )
            self._owned_group = store
            return store

        self._initialize(create_store, parent=parent)

    def _create_view_model(self) -> IntViewModel:
        """同じ代表値への入力も一括編集へ渡すViewModelを作る。"""
        return _IntPlugsViewModel(parent=self)

    @property
    def hard_limits(self) -> tuple[int | None, int | None]:
        """代表属性に明示されたhard limitを、下限・上限の順で返す。

        未指定の側は`None`。型固有範囲とsoft limitは含めない。
        byteの両端が型既定範囲0～255に一致する場合だけ両側を未指定として返す。
        同じ全範囲を明示指定した場合も同様。0～31など狭い範囲の両端は保持する。
        複数対象でも代表の設定を返し、書込み時は全対象の制限を別途検証する。

        Raises:
            RuntimeError: Bindingが終了済みか代表属性が利用不能の場合。
        """
        self._require_active()
        return self.store.hard_limits

    def apply_representative_value(self) -> bool:
        """代表の整数実値で編集可能な後続属性を揃える。"""
        return self.set_value(self.store.read())

    def refresh(self) -> bool:
        """全対象の状態と代表値を、書込みなしで再取得する。"""
        self._require_active()
        return self.store.refresh()

    def dispose(self) -> None:
        """所有するMaya callbackを解除して入力を停止する。"""
        try:
            if self._owned_group is not None:
                self._owned_group.dispose()
        finally:
            super().dispose()


class MayaIntPlugBinding(MayaIntPlugsBinding):
    """単一のMaya整数属性を一つのInt Viewへ接続する。"""

    def __init__(
        self,
        plug: MayaIntPlug,
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
        parent: qt.QObject | None = None,
    ) -> None:
        """整数plug一つを監視するBindingを作る。"""
        super().__init__(
            (plug,),
            key_animated=key_animated,
            edit_connected=edit_connected,
            track_input_state=track_input_state,
            monitor=monitor,
            monitor_lifetime=monitor_lifetime,
            parent=parent,
        )


class MayaEnumPlugsBinding(
    _PlugsBindingState[int], EnumBinding[_EnumPlugsStore]
):
    """同じ定義の複数Maya enum属性を一つのEnum Viewへ接続する。"""

    def __init__(
        self,
        plugs: Sequence[MayaEnumPlug],
        *,
        key_animated: bool = False,
        edit_connected: bool = False,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
        parent: qt.QObject | None = None,
    ) -> None:
        """対象を登録し、先頭の実値を書き込まずに初期表示する。

        Args:
            plugs: 代表を先頭にした一つ以上のenum属性。同じ定義が必要。
            key_animated: `True` なら対応する既存の時間カーブを現在時刻で
                常にキー編集する。`edit_connected` とは併用できない。
            edit_connected: `True` なら通常の時間カーブ・SDK・Animation
                Layerへの標準値入力を許可し、Auto Keyに連動する。SDKは
                一時値のみ変更する。constraintや未対応接続は編集しない。
                既定値は `False` で、`key_animated` とは併用できない。
            track_input_state: `True` なら入力接続と現在キーの状態を追跡する。
            monitor: `False` なら外部変更を自動同期しない。一時利用では
                `finally` で `dispose()` を呼び、必要時は `refresh()` する。
            monitor_lifetime: `True` なら削除履歴を監視し、書込みと復旧時に
                同名再作成された別実体へ追従しない。既定は `False`。
                表示用の監視が解除されても、復旧までは削除監視を保持する。
            parent: この Binding を所有する `QObject`。

        Raises:
            ValueError: 対象が空・重複しているか、enum定義が異なる場合。
                または `key_animated` と `edit_connected` が両方
                `True` の場合。

        """
        self._owned_group = None

        def create_store(view_model: EnumViewModel) -> _EnumPlugsStore:
            """enum属性群の監視をこのBindingの子として作る。"""
            store = _EnumPlugsStore(
                view_model,
                plugs,
                self,
                key_animated=key_animated,
                edit_connected=edit_connected,
                track_input_state=track_input_state,
                monitor=monitor,
                monitor_lifetime=monitor_lifetime,
            )
            self._owned_group = store
            return store

        self._initialize(create_store, parent=parent)

    def _create_view_model(self) -> EnumViewModel:
        return _EnumPlugsViewModel(parent=self)

    def apply_representative_value(self) -> bool:
        """代表の実値で後続属性を揃える。未定義値は拒否する。

        Returns:
            少なくとも一つの属性値が変わった場合は`True`。
        """
        return self.set_value(self.store.read())

    def refresh(self) -> bool:
        """全対象の定義・状態・代表値を、書き込まず再取得する。

        Returns:
            公開値が変わった場合は`True`。
        """
        self._require_active()
        return self.store.refresh()

    def dispose(self) -> None:
        """所有する全callbackを解除して入力を停止する。"""
        try:
            if self._owned_group is not None:
                self._owned_group.dispose()
        finally:
            super().dispose()


class MayaStringPlugsBinding(
    _PlugsBindingState[str], StringBinding[_StringPlugsStore]
):
    """複数のMaya string属性を一つの文字列Viewへ接続する。"""

    def __init__(
        self,
        plugs: Sequence[MayaStringPlug],
        *,
        track_input_state: bool = False,
        monitor: bool = True,
        monitor_lifetime: bool = False,
        parent: qt.QObject | None = None,
    ) -> None:
        """先頭の実値を代表とし、必要なら入力接続状態も追跡する。

        Args:
            plugs: 代表を先頭にした一つ以上の文字列属性。
            track_input_state: `True` なら入力接続状態を追跡する。
            monitor: `False` なら外部変更を自動同期しない。一時利用では
                `finally` で `dispose()` を呼び、必要時は `refresh()` する。
            monitor_lifetime: `True` なら削除履歴を監視し、書込みと復旧時に
                同名再作成された別実体へ追従しない。既定は `False`。
                表示用の監視が解除されても、復旧までは削除監視を保持する。
            parent: この Binding を所有する `QObject`。
        """
        self._owned_group = None

        def create_store(view_model: StringViewModel) -> _StringPlugsStore:
            """専用ViewModelと同じ寿命の一括Storeを作る。"""
            store = _StringPlugsStore(
                view_model,
                plugs,
                self,
                track_input_state=track_input_state,
                monitor=monitor,
                monitor_lifetime=monitor_lifetime,
            )
            self._owned_group = store
            return store

        self._initialize(create_store, parent=parent)

    def _create_view_model(self) -> StringViewModel:
        """代表との同値要求も一括適用するViewModelを作る。"""
        return _StringPlugsViewModel(parent=self)

    def apply_representative_value(self) -> bool:
        """代表の確定値へ編集可能な後続属性を揃える。"""
        return self.set_value(self.store.read())

    def refresh(self) -> bool:
        """全対象の状態と代表値を、書き込まず再取得する。"""
        self._require_active()
        return self.store.refresh()

    def dispose(self) -> None:
        """所有する全callbackを解除して入力を停止する。"""
        try:
            if self._owned_group is not None:
                self._owned_group.dispose()
        finally:
            super().dispose()
