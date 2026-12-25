# coding: utf-8
"""本体とフォーカス範囲の設定を取得し、同じ役割のシェイプに引き継ぐ。"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import ClassVar, Self

from maya.api import OpenMaya as om

from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.shape.bd_ctrl_shp_cube import BdCtrlShpCube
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
    definition_for_node_type,
    shape_definition,
)
from .deformation import DeformationSettings, capture_deformation_settings
from .inspection import ControllerInput, shape_state

__all__ = [
    "CubeSettings",
    "FocusSettings",
    "ControllerSettings",
    "get_values",
    "capture_cube_settings",
    "capture_focus_settings",
    "capture_settings",
    "queue_shape_settings",
    "queue_cube_settings",
]

_CUBE = shape_definition("Cube")

# 設定の順序を両版で揃え、変形タイプと接続は別に保持する
_STATIC_ATTRIBUTES = {
    definition.name: tuple(
        attr
        for category in ("color", "shape", "draw", "focus")
        for group in attribute_groups(definition.name)
        if group.category == category
        for attr in group.attributes
    )
    for definition in (_CUBE, FOCUS_DEFINITION)
}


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
class _ShapeSettings:
    """役割別の設定値と、変形版でのみ使用する変形設定。

    Attributes:
        name: ネームスペースを除いたシェイプの短名。
        values: 属性のロングネームと値の組。距離は cm、角度は度で保持する。
        deformation: 変形タイプと接続。通常版は `None`。
        original_uuid: 同時復元する配線の照合用に取得した旧実体の UUID。未取得なら空文字。
    """

    _definition: ClassVar[ShapeDefinition]
    name: str
    values: tuple[tuple[str, AttributeValue], ...]
    deformation: DeformationSettings | None = None
    original_uuid: str = field(
        default="", compare=False, repr=False, kw_only=True
    )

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
                self._definition.name, name, deformable=self.deformable
            )
            if name == "deformType":
                raise ValueError("deformType は変形設定で指定してください")
            validate_setting_value(attr, value)
            seen.add(name)

    @classmethod
    def capture(cls, shape: Shape) -> Self:
        """対象の役割を検証し、名前と設定をノードから読み取る。"""
        definition, deformable = _checked_shape(shape)
        if definition is not cls._definition:
            raise TypeError(f"{cls._definition.name} を指定してください")
        node = om.MFnDependencyNode(shape.m_obj)
        return cls(
            name=shape.name.rpartition(":")[2],
            original_uuid=node.uuid().asString(),
            values=_read_values(node, _STATIC_ATTRIBUTES[definition.name]),
            deformation=(
                capture_deformation_settings(shape) if deformable else None
            ),
        )


@dataclass(frozen=True, slots=True)
class CubeSettings(_ShapeSettings):
    """Cube の短名、色・形状・描画の設定値と、変形版の場合は変形設定。"""

    _definition = _CUBE


@dataclass(frozen=True, slots=True)
class FocusSettings(_ShapeSettings):
    """フォーカス範囲の短名、調整枠の表示・軸・面の距離と変形版の変形設定。"""

    _definition = FOCUS_DEFINITION


@dataclass(frozen=True, slots=True)
class ControllerSettings:
    """親ごとに本体とフォーカス範囲を分けた読み取り時点の設定。

    Attributes:
        controller_path: 照会時の親の DAG フルパス。
        main: 本体の設定。本体がなければ `None`。
        focus: フォーカス範囲の設定。なければ `None`。
    """

    controller_path: str
    main: CubeSettings | None
    focus: FocusSettings | None


def _checked_shape(shape: object) -> tuple[ShapeDefinition, bool]:
    """未対応の形状と、削除や置換で無効になったノードの読み取りを防ぐ。"""
    if not isinstance(shape, Shape) or shape.NODE_TYPE is None:
        raise TypeError("本体またはフォーカス範囲を指定してください")
    definition = definition_for_node_type(shape.NODE_TYPE, include_focus=True)
    if definition is None or definition.name not in _STATIC_ATTRIBUTES:
        raise TypeError(f"{shape.NODE_TYPE} の設定取得は未対応です")
    if not om.MObjectHandle(shape.m_obj).isValid():
        raise ValueError("シーン内の有効なシェイプを指定してください")
    return definition, shape.NODE_TYPE == definition.deformable_node_type


def get_values(shape: Shape, *names: str) -> dict[str, AttributeValue]:
    """本体またはフォーカス範囲から、指定した設定項目の現在値を読み取る。

    読み取り時にシーン、選択、Undo 履歴を変更しない。

    Args:
        shape: 通常版・変形版の Cube またはフォーカス範囲。
        *names: 末端属性のロングネーム。省略すると全設定値を取得する。
            変形版では静的な設定値の後に `deformType` を含める。
            接続用の変形入力は対象外。

    Returns:
        最初の指定順で重複を除いた属性名と値の辞書。距離は cm、角度は度。

    Raises:
        TypeError: 未対応の型を指定した場合。
        ValueError: シェイプが無効、または対象外の属性を指定した場合。
    """
    definition, deformable = _checked_shape(shape)
    if names:
        # 任意のプラグを解決する前に対象を設定項目に限定する
        attributes = tuple(
            attribute_definition(definition.name, name, deformable=deformable)
            for name in dict.fromkeys(names)
        )
    else:
        attributes = _STATIC_ATTRIBUTES[definition.name]
        if deformable:
            attributes += (
                attribute_definition(
                    definition.name, "deformType", deformable=True
                ),
            )
    return dict(_read_values(om.MFnDependencyNode(shape.m_obj), attributes))


def capture_cube_settings(shape: Shape) -> CubeSettings:
    """通常版・変形版 Cube の設定を取得する。選択や Undo 履歴は変更しない。

    Args:
        shape: `main_shape()` などで取得した Cube の本体。

    Raises:
        TypeError: `shape` が Cube 以外の場合。
        ValueError: `shape` が削除済みなどで無効な場合。
    """
    return CubeSettings.capture(shape)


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
                capture_cube_settings(main) if main is not None else None,
                capture_focus_settings(focus) if focus is not None else None,
            )
        )
    return tuple(result)


def queue_shape_settings(
    shape: Shape,
    current: CubeSettings | FocusSettings | None,
    saved: CubeSettings | FocusSettings | None = None,
) -> None:
    """新しいシェイプに、同じ役割の静的な値と変形タイプの引き継ぎを予約する。

    Args:
        shape: 作成済みの通常版・変形版の Cube またはフォーカス範囲。
        current: 置換元の現在の設定。新規作成時は `None`。
        saved: 現在の設定にない項目だけを補う一時保持値。

    両方にない属性は作成時の初期値のままにする。変形入力の値は扱わず、
    名前と接続の復元は呼び出し側で行う。
    """
    definition, deformable = _checked_shape(shape)
    expected = CubeSettings if definition is _CUBE else FocusSettings
    values: dict[str, tuple[str, AttributeValue]] = {}
    for settings in (current, saved):
        if settings is None:
            continue
        if type(settings) is not expected:
            raise TypeError(f"{definition.name} の設定を指定してください")

        # 変形版へ戻す際は一時保持した変形タイプも候補に含める
        candidates = settings.values
        if deformable and settings.deformation is not None:
            candidates += (("deformType", settings.deformation.deform_type),)

        # 現在の値を優先し、子属性の親、単位を含む Maya 型、列挙項目を照合する
        for name, value in candidates:
            if name in values:
                continue
            source = attribute_definition(
                definition.name, name, deformable=settings.deformable
            )
            target = attribute_definition(
                definition.name, name, deformable=deformable
            )
            if (
                source.attr_path != target.attr_path
                or source.attr_type != target.attr_type
                or source.enum_items != target.enum_items
            ):
                raise ValueError(f"属性の定義が一致しません: {name}")
            validate_setting_value(target, value)
            values[name] = (target.attr_type, value)

    # 同じ modifier の先行予約を上書きできるよう、現在と同値でも省略しない
    node = om.MFnDependencyNode(shape.m_obj)
    modifier = shape.modifier_manager.dg_mod
    for name, (kind, value) in values.items():
        queue_value(modifier, node.findPlug(name, False), kind, value)


def queue_cube_settings(shape: BdCtrlShpCube, settings: CubeSettings) -> None:
    """作成済みの通常版 Cube に属性値の復元を予約する。

    名前は作成時に確定する。属性値は `shape.modifier_manager.do_it_dg()`
    の実行時にまとめて反映する。
    """
    if settings.deformable:
        raise ValueError("変形版の設定は通常版 Cube に復元できません")
    queue_shape_settings(shape, settings)
