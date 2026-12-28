# coding: utf-8
"""形状別の配布ファイルと撮影設定の共有に使う JSON の読み書き。"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from math import isfinite
from types import MappingProxyType
from typing import Self, cast

from ..attributes import AttributeDefinition, AttributeValue, attribute_groups
from ..definition import shape_definition, shape_names
from ..names import ShapeName
from ..settings import validate_setting_value

__all__ = ["IconCaptureSettings", "icon_capture_settings"]


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """同名のキーで先に指定した値が失われる JSON を拒否する。"""
    data: dict[str, object] = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"撮影設定のキーが重複しています: {key}")
        data[key] = value
    return data


def _record(value: object, name: str, *keys: str) -> Mapping[str, object]:
    """JSON オブジェクトの構造と必須項目を確認する。"""
    if not isinstance(value, Mapping):
        raise ValueError(f"{name} にはオブジェクトを指定してください")
    data = cast(Mapping[str, object], value)
    if keys and set(data) != set(keys):
        raise ValueError(f"{name} の項目が一致しません: {', '.join(keys)}")
    return data


def _number(value: object, name: str) -> float:
    """角度と実数属性には真偽値を除く有限の数値だけを受け付ける。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} には数値を指定してください")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} の値が大きすぎます") from exc
    if not isfinite(number):
        raise ValueError(f"{name} には有限の数値を指定してください")
    return number


def capture_attribute_definitions(
    shape_type: ShapeName,
) -> dict[str, AttributeDefinition]:
    """取得・検証・復元で形状タブの末端属性と描画スタイルを共有する。"""
    return {
        attr.name: attr
        for group in attribute_groups(shape_type)
        for attr in group.attributes
        if group.category == "shape" or attr.name == "drawStyle"
    }


def _capture_attributes(
    shape_type: ShapeName, raw: object
) -> Mapping[str, AttributeValue]:
    """撮影に使う属性を検証し、初期値からの差分を保持する。"""
    values = _record(raw, "attributes")
    if not values:
        return MappingProxyType({})

    definitions = capture_attribute_definitions(shape_type)
    changes: dict[str, AttributeValue] = {}
    for name, value in values.items():
        attr = definitions.get(name)
        if attr is None:
            raise ValueError(f"{shape_type} の撮影対象外の属性です: {name}")
        if isinstance(attr.default_value, float):
            value = _number(value, name)
        elif not isinstance(value, (bool, int)):
            raise ValueError(f"属性の値の型が一致しません: {name}")
        validate_setting_value(attr, value)
        if value != attr.default_value:
            changes[name] = value
    return MappingProxyType(changes)


@dataclass(frozen=True, slots=True)
class IconCaptureSettings:
    """通常版・変形版で共有する変形前のアイコン撮影条件。

    Attributes:
        shape_type: 本体の形状名。
        azimuth: ローカル空間での方位角（度）。
        elevation: ローカル空間での仰角（度）。
        roll: カメラのローカル Z 軸回りの回転角（度）。
        attributes: 形状属性と `drawStyle` の初期値からの差分。距離は cm、角度は度。
            `drawStyle` は Line（0）で省略し、Fill（1）のときだけ保存する。
    """

    shape_type: ShapeName
    azimuth: float
    elevation: float
    roll: float = 0.0
    attributes: Mapping[str, AttributeValue] = field(
        default_factory=dict[str, AttributeValue]
    )

    def __post_init__(self) -> None:
        """直接指定と JSON からの復元に同じ検証を適用する。"""
        if self.shape_type not in shape_names():
            raise ValueError(f"未定義の形状名です: {self.shape_type!r}")
        object.__setattr__(self, "azimuth", _number(self.azimuth, "azimuth"))
        object.__setattr__(
            self, "elevation", _number(self.elevation, "elevation")
        )
        object.__setattr__(self, "roll", _number(self.roll, "roll"))
        changes = _capture_attributes(self.shape_type, self.attributes)
        object.__setattr__(self, "attributes", changes)

    def to_dict(self) -> dict[str, object]:
        """撮影設定の保存とクリップボードで共用する辞書を返す。"""
        return {
            "shapeType": self.shape_type,
            "camera": {
                "azimuth": self.azimuth,
                "elevation": self.elevation,
                "roll": self.roll,
            },
            "attributes": dict(self.attributes),
        }

    def to_json(self) -> str:
        """配布ファイルとクリップボードで共用する JSON 文字列を返す。"""
        return json.dumps(
            self.to_dict(), indent=2, ensure_ascii=False, allow_nan=False
        )

    @classmethod
    def from_json(cls, text: str) -> Self:
        """JSON 文字列から撮影条件を復元する。

        Raises:
            ValueError: JSON の構造、形状名、撮影方向、属性や値が不正な場合。
        """
        data = _record(
            json.loads(text, object_pairs_hook=_unique_fields),
            "撮影設定",
            "shapeType",
            "camera",
            "attributes",
        )
        camera = _record(
            data["camera"], "camera", "azimuth", "elevation", "roll"
        )
        # JSON の各値の型と範囲はコンストラクタで検証する
        try:
            return cls(
                shape_type=cast(ShapeName, data["shapeType"]),
                azimuth=cast(float, camera["azimuth"]),
                elevation=cast(float, camera["elevation"]),
                roll=cast(float, camera["roll"]),
                attributes=cast(
                    Mapping[str, AttributeValue], data["attributes"]
                ),
            )
        except TypeError as exc:
            raise ValueError(str(exc)) from exc


def icon_capture_settings(shape_type: ShapeName) -> IconCaptureSettings:
    """指定した本体の撮影設定だけをファイルから読み込む。

    Args:
        shape_type: 通常版・変形版で共通の形状名。

    Raises:
        OSError: 配布ファイルが見つからない、または読み取れない場合。
        ValueError: 未定義の形状、設定内容の不正、形状名の不一致がある場合。
    """
    path = shape_definition(shape_type).icon_capture_settings_path
    try:
        settings = IconCaptureSettings.from_json(
            path.read_text(encoding="utf-8")
        )
    except ValueError as exc:
        raise ValueError(f"撮影設定が不正です: {path} ({exc})") from exc
    if settings.shape_type != shape_type:
        raise ValueError(
            f"撮影設定の形状名が一致しません: {path} "
            f"({settings.shape_type!r}, 期待値 {shape_type!r})"
        )
    return settings
