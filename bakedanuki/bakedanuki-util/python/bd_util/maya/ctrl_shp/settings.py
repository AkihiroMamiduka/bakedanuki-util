# coding: utf-8
"""本体とフォーカス範囲の設定を取得し、同じ役割のシェイプに引き継ぐ。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import lru_cache
from math import isfinite
from typing import Self, cast

from maya.api import OpenMaya as om

from ..node.operator.node.dag.shape._core import Shape
from ._edit_plug import queue_value, read_value
from .attributes import (
    AttributeDefinition,
    AttributeValue,
    attribute_definition,
    attribute_groups,
)
from .definition import (
    FOCUS_DEFINITION,
    ShapeDefinition,
    shape_definition,
    shape_names,
)
from .deformation import (
    SCALE_INPUTS,
    SCALE_TYPE,
    DeformationSettings,
    read_deformation,
)
from .inspection import ControllerInput, checked_shape, shape_state
from .names import CUBE, ShapeName

__all__ = [
    "MainSettings",
    "MainValueMemory",
    "FocusSettings",
    "ControllerSettings",
    "get_values",
    "capture_main_settings",
    "capture_focus_settings",
    "capture_settings",
    "queue_shape_settings",
]


@lru_cache(maxsize=len(shape_names()) + 1)
def _static_attributes(shape_type: str) -> tuple[AttributeDefinition, ...]:
    """両版の静的設定をカラーから始まる同じ順序で初回だけ組み立てる。"""
    groups = attribute_groups(shape_type)
    return tuple(
        attr
        for category in ("color", "shape", "draw", "focus")
        for group in groups
        if group.category == category
        for attr in group.attributes
    )


def _read_values(
    node: om.MFnDependencyNode, attributes: tuple[AttributeDefinition, ...]
) -> tuple[tuple[str, AttributeValue], ...]:
    """一括編集と同じ型別の読み取りで、設定に含める末端属性だけを取得する。"""
    return tuple(
        (
            attr.name,
            read_value(node.findPlug(attr.name, False), attr.attr_type),
        )
        for attr in attributes
    )


def in_range(attr: AttributeDefinition, value: AttributeValue) -> bool:
    """定義された数値範囲に両端を含めて収まるかを返す。"""
    return (attr.min_value is None or value >= attr.min_value) and (
        attr.max_value is None or value <= attr.max_value
    )


def validate_setting_value(
    attr: AttributeDefinition, value: AttributeValue
) -> None:
    """取得済みの属性定義に照らし、値の型と範囲を確認する。"""
    if type(value) is not type(attr.default_value):
        raise TypeError(f"属性の値の型が一致しません: {attr.name}")
    if (
        (isinstance(value, float) and not isfinite(value))
        or not in_range(attr, value)
        or (
            attr.enum_items
            and all(value != index for index, _ in attr.enum_items)
        )
    ):
        raise ValueError(f"属性の値が範囲外です: {attr.name} = {value}")


@dataclass(frozen=True, slots=True)
class _ShapeSettings(ABC):
    """役割別の設定値と、変形版でのみ使用する変形設定。

    Attributes:
        name: ネームスペースを除いたシェイプの短名。
        values: 属性のロングネームと値の組。距離は cm、角度は度で保持する。
        deformation: 変形タイプと接続。通常版は `None`。
        original_uuid: 同時復元する配線の照合用に取得した旧実体の UUID。未取得なら空文字。
    """

    name: str
    values: tuple[tuple[str, AttributeValue], ...]
    deformation: DeformationSettings | None = None
    original_uuid: str = field(
        default="", compare=False, repr=False, kw_only=True
    )

    @property
    @abstractmethod
    def _definition(self) -> ShapeDefinition:
        """短名と独立した形状定義を返す。"""
        raise NotImplementedError

    @property
    def deformable(self) -> bool:
        """接続の有無によらず変形版なら `True` を返す。"""
        return self.deformation is not None

    @property
    def node_type(self) -> str:
        """役割と変形設定に対応する Maya ノード型名を返す。"""
        return self._definition.node_type_for(deformable=self.deformable)

    def __post_init__(self) -> None:
        """復元先の親の名前空間に安全に配置できる名前と設定値を検証する。"""
        definition = self._definition
        if (
            type(self.name) is not str
            or not self.name
            or om.MNamespace.validateName(self.name) != self.name
        ):
            raise ValueError(
                f"シェイプの短名を指定してください: {self.name!r}"
            )
        if (
            self.deformation is not None
            and type(self.deformation) is not DeformationSettings
        ):
            raise TypeError(
                "変形設定には DeformationSettings を指定してください"
            )
        if type(self.values) is not tuple:
            raise TypeError("設定値はタプルで指定してください")
        if definition.scale_only and self.deformation is not None:
            if self.deformation.deform_type != SCALE_TYPE or any(
                link.destination not in SCALE_INPUTS
                for link in self.deformation.connections
            ):
                raise ValueError(
                    f"{definition.name} の変形入力は Scale 専用です"
                )
        seen: set[str] = set()
        for pair in self.values:
            if type(pair) is not tuple or len(pair) != 2:
                raise ValueError("属性名と値の組を指定してください")
            name, value = pair
            if type(name) is not str:
                raise TypeError("属性名は文字列で指定してください")
            if name in seen:
                raise ValueError(f"設定値の重複があります: {name}")
            attr = attribute_definition(
                definition.name, name, deformable=self.deformable
            )
            if name == "deformType":
                raise ValueError("deformType は変形設定で指定してください")
            validate_setting_value(attr, value)
            seen.add(name)


@dataclass(frozen=True, slots=True)
class MainSettings(_ShapeSettings):
    """本体の形状名と短名、カラー・形状・描画の値、変形入力の設定。

    Attributes:
        shape_type: 通常版と変形版で共通の形状名。`names.CUBE` などを指定する。
        name: 名前空間を除いたシェイプの短名。
        values: 静的な末端属性と値の組。距離は cm、角度は度。
        deformation: 通常版は `None`。軸カラーの変形版は Scale のみ。
        original_uuid: 取得時の実体の UUID。未取得なら空文字。
    """

    shape_type: ShapeName = field(kw_only=True)

    @property
    def _definition(self) -> ShapeDefinition:
        """指定した本体名を検証し、通常版と変形版の定義を返す。"""
        return shape_definition(self.shape_type)

    @classmethod
    def capture(cls, shape: Shape) -> Self:
        """本体から形状名、静的な値と、変形版の場合は入力接続を取得する。"""
        definition, deformable = checked_shape(shape)
        if definition.role != "main":
            raise TypeError("本体を指定してください")
        node = om.MFnDependencyNode(shape.m_obj)
        return cls(
            shape_type=cast(ShapeName, definition.name),
            name=shape.name.rpartition(":")[2],
            original_uuid=node.uuid().asString(),
            values=_read_values(node, _static_attributes(definition.name)),
            deformation=(
                read_deformation(node, definition) if deformable else None
            ),
        )


def _compatible_value(
    source: AttributeDefinition,
    target: AttributeDefinition | None,
    value: AttributeValue,
) -> AttributeValue | None:
    """末端名で対応付けた属性の型・単位を照合し、列挙値は項目名で移す。"""
    if target is None or source.attr_type != target.attr_type:
        return None
    if source.enum_items != target.enum_items:
        label = next(
            (text for index, text in source.enum_items if index == value), None
        )
        return next(
            (index for index, text in target.enum_items if text == label), None
        )
    return value if in_range(target, value) else None


@dataclass(frozen=True, slots=True)
class MainValueMemory:
    """本体を置換する間だけ呼び出し側が持つ、移せなかった値と列挙値の補完記録。

    空の状態から始め、置換ごとに返される新しい記録を使う。ノードの実体や
    名前は保持せず、元の記録は Undo で置換前に戻ったときにも再利用できる。
    """

    _held: tuple[tuple[AttributeDefinition, AttributeValue], ...] = ()
    _automatic: tuple[tuple[str, AttributeValue], ...] = ()
    _alternates: tuple[tuple[AttributeDefinition, AttributeValue], ...] = ()

    def transfer_values(
        self, current: MainSettings, *, shape_type: ShapeName
    ) -> tuple[dict[str, AttributeValue], MainValueMemory]:
        """本体の静的な値を新しい形状に振り分け、適用する値と次の記録を返す。

        Args:
            current: 置換前または削除時に取得した本体の設定。
            shape_type: 作成先の本体の形状名。

        Returns:
            現在値、退避値の順に選んだ属性名と値の辞書と、次の置換用の記録。
            両方にない属性は辞書に含めず、作成先の初期値に任せる。
        """
        definition = shape_definition(shape_type)
        targets = {a.name: a for a in _static_attributes(definition.name)}
        pending = {a.name: (a, v) for a, v in self._held}
        automatic = dict(self._automatic)
        alternates = {a.name: (a, v) for a, v in self._alternates}
        # 代わりに表示した値がそのままなら、元の項目を最新の指定として扱う
        for name, value in current.values:
            if automatic.get(name) == value:
                continue
            source = attribute_definition(
                current.shape_type, name, deformable=current.deformable
            )
            pending[name] = source, value

        values: dict[str, AttributeValue] = {}
        held: list[tuple[AttributeDefinition, AttributeValue]] = []
        fallback: list[tuple[str, AttributeValue]] = []
        for name, (source, value) in pending.items():
            target = targets.get(name)
            compatible = _compatible_value(source, target, value)
            if target is not None and compatible is not None:
                values[name] = compatible
                # 項目の多い形状で固有の項目を選んでも、元の共通項目を補えるようにする
                if len(source.enum_items) < len(target.enum_items):
                    alternates[name] = source, value
                continue
            held.append((source, value))
            if target is None:
                continue
            previous = alternates.get(name)
            alternative = (
                _compatible_value(previous[0], target, previous[1])
                if previous is not None
                else None
            )
            if alternative is not None:
                values[name] = alternative
            fallback.append((name, values.get(name, target.default_value)))
        return values, MainValueMemory(
            tuple(held), tuple(fallback), tuple(alternates.values())
        )


@dataclass(frozen=True, slots=True)
class FocusSettings(_ShapeSettings):
    """フォーカス範囲の短名、調整枠の表示・軸・面の距離と変形版の変形設定。"""

    @property
    def _definition(self) -> ShapeDefinition:
        """本体の形状に依存しないフォーカス範囲の定義を返す。"""
        return FOCUS_DEFINITION

    @classmethod
    def capture(cls, shape: Shape) -> Self:
        """フォーカス範囲から静的な値と、変形版の場合は入力接続を取得する。"""
        definition, deformable = checked_shape(shape)
        if definition is not FOCUS_DEFINITION:
            raise TypeError("FocusBoundingBox を指定してください")
        node = om.MFnDependencyNode(shape.m_obj)
        return cls(
            name=shape.name.rpartition(":")[2],
            original_uuid=node.uuid().asString(),
            values=_read_values(node, _static_attributes(definition.name)),
            deformation=(
                read_deformation(node, definition) if deformable else None
            ),
        )


@dataclass(frozen=True, slots=True)
class ControllerSettings:
    """親ごとに本体とフォーカス範囲を分けた読み取り時点の設定。

    Attributes:
        controller_path: 照会時の親の DAG フルパス。
        main: 本体の設定。本体がなければ `None`。
        focus: フォーカス範囲の設定。なければ `None`。
    """

    controller_path: str
    main: MainSettings | None
    focus: FocusSettings | None


def get_values(shape: Shape, *names: str) -> dict[str, AttributeValue]:
    """本体またはフォーカス範囲から、指定した設定項目の現在値を読み取る。

    読み取り時にシーン、選択、Undo 履歴を変更しない。

    Args:
        shape: 本体32形状またはフォーカス範囲の通常版・変形版。
        *names: 末端属性のロングネーム。省略すると全設定値を取得する。
            `deformType` を持つ変形版では静的な設定値の後に加える。
            接続用の変形入力は対象外。

    Returns:
        最初の指定順で重複を除いた属性名と値の辞書。距離は cm、角度は度。

    Raises:
        TypeError: 未対応の型を指定した場合。
        ValueError: シェイプが無効、または対象外の属性を指定した場合。
    """
    definition, deformable = checked_shape(shape)
    if names:
        # 任意のプラグを解決する前に対象を設定項目に限定する
        attributes = tuple(
            attribute_definition(definition.name, name, deformable=deformable)
            for name in dict.fromkeys(names)
        )
    else:
        attributes = _static_attributes(definition.name)
        if deformable and definition.has_deform_type:
            attributes += (
                attribute_definition(
                    definition.name, "deformType", deformable=True
                ),
            )
    return dict(_read_values(om.MFnDependencyNode(shape.m_obj), attributes))


def capture_main_settings(shape: Shape) -> MainSettings:
    """通常版・変形版の本体の設定を取得する。選択や Undo 履歴は変更しない。

    Args:
        shape: `main_shape()` などで取得した本体。

    Raises:
        TypeError: `shape` が本体以外の場合。
        ValueError: `shape` が削除済みなどで無効な場合。
    """
    return MainSettings.capture(shape)


def capture_focus_settings(shape: Shape) -> FocusSettings:
    """通常版・変形版のフォーカス範囲を取得する。シーンは変更しない。

    Args:
        shape: `focus_bounding_box()` などで取得した補助シェイプ。

    Raises:
        TypeError: `shape` がフォーカス範囲以外の場合。
        ValueError: `shape` が削除済みなどで無効な場合。
    """
    return FocusSettings.capture(shape)


def capture_settings(
    *controllers: ControllerInput,
) -> tuple[ControllerSettings, ...]:
    """親ごとに本体とフォーカス範囲の設定を一度の子の照会で取得する。

    Args:
        *controllers: `shape_state()` と同じ親の指定。順序と重複を保持する。

    Returns:
        親の指定順の設定。引数なしでは空のタプル。

    Raises:
        TypeError: 親の型や本体の形状が未対応の場合。
        ValueError: 親を特定できない場合、または同じ役割の候補が複数ある場合。
    """
    result: list[ControllerSettings] = []
    for controller in controllers:
        state = shape_state(controller)
        main, focus = state.main_shape, state.focus_bounding_box
        result.append(
            ControllerSettings(
                state.controller_path,
                capture_main_settings(main) if main is not None else None,
                capture_focus_settings(focus) if focus is not None else None,
            )
        )
    return tuple(result)


def queue_shape_settings(
    shape: Shape,
    current: MainSettings | FocusSettings | None,
    saved: MainSettings | FocusSettings | None = None,
    *,
    memory: MainValueMemory | None = None,
) -> MainValueMemory | None:
    """新しいシェイプに、同じ役割の静的な値と変形タイプの引き継ぎを予約する。

    Args:
        shape: 作成済みの本体またはフォーカス範囲。
        current: 置換元の現在の設定。異なる本体間は同名の末端だけを使う。
            新規作成時は `None`。
        saved: 作成先と同じ形状の設定。現在の設定にない項目だけを補う。
        memory: 異なる本体間の置換に使う退避情報。省略時は空から始める。

    Returns:
        異なる本体間では次の置換用の記録。それ以外は受け取った記録。

    両方にない属性は作成時の初期値のままにする。変形入力の値は扱わず、
    名前と接続の復元は呼び出し側で行う。
    """
    # 公開 API では同じ modifier の先行予約を同値でも上書きする
    return _queue_shape_settings(
        shape, current, saved, memory=memory, fresh_modifier=None
    )


def _queue_shape_settings(
    shape: Shape,
    current: MainSettings | FocusSettings | None,
    saved: MainSettings | FocusSettings | None,
    *,
    memory: MainValueMemory | None,
    fresh_modifier: om.MDGModifier | None,
) -> MainValueMemory | None:
    """設定の優先順位と型を検証し、作成直後の専用履歴でだけ初期値を省く。"""
    definition, deformable = checked_shape(shape)
    expected = MainSettings if definition.role == "main" else FocusSettings
    values: dict[str, tuple[AttributeDefinition, AttributeValue]] = {}
    for settings in (current, saved):
        if settings is None:
            continue
        if type(settings) is not expected:
            raise TypeError(f"{definition.name} の設定を指定してください")
        # 形状間では末端のロングネームを使い、両版間の切り替えでは親も照合する
        source_definition = (
            shape_definition(settings.shape_type)
            if isinstance(settings, MainSettings)
            else FOCUS_DEFINITION
        )
        same_shape = source_definition is definition
        candidates = settings.values
        if not same_shape:
            if settings is saved or not isinstance(settings, MainSettings):
                raise ValueError(
                    f"{definition.name} の本体設定を指定してください"
                )
            transferred, memory = (
                memory or MainValueMemory()
            ).transfer_values(
                settings, shape_type=cast(ShapeName, definition.name)
            )
            candidates = tuple(transferred.items())

        # 軸カラーの暗黙の Scale は、退避した変形タイプがない場合だけ使う
        if (
            deformable
            and definition.has_deform_type
            and settings.deformation is not None
            and (
                source_definition.has_deform_type
                or saved is None
                or saved.deformation is None
            )
        ):
            candidates += (("deformType", settings.deformation.deform_type),)

        # 現在の値を優先し、単位を含む Maya 型と列挙項目を照合する
        for name, value in candidates:
            if name in values:
                continue
            target = attribute_definition(
                definition.name, name, deformable=deformable
            )
            if same_shape or (
                name == "deformType" and source_definition.has_deform_type
            ):
                source = attribute_definition(
                    source_definition.name,
                    name,
                    deformable=settings.deformable,
                )
                if (
                    source.attr_path != target.attr_path
                    or source.attr_type != target.attr_type
                    or source.enum_items != target.enum_items
                ):
                    raise ValueError(f"属性の定義が一致しません: {name}")
            validate_setting_value(target, value)
            values[name] = (target, value)

    # 現在値が初期値でも退避値より優先し、復元する値が確定してから比較する
    check_defaults = (
        fresh_modifier is not None
        and isinstance(current, MainSettings)
        and current.shape_type == definition.name == CUBE
        and current.deformable != deformable
    )
    node = om.MFnDependencyNode(shape.m_obj)
    modifier = (
        shape.modifier_manager.dg_mod
        if fresh_modifier is None
        else fresh_modifier
    )
    for name, (target, value) in values.items():
        plug = node.findPlug(name, False)
        if (
            check_defaults
            and value == target.default_value
            and read_value(plug, target.attr_type) == value
        ):
            continue
        queue_value(modifier, plug, target.attr_type, value)
    return memory
