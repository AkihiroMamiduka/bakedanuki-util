# coding: utf-8
"""通常版 Cube の色、形状、描画設定をノードから切り離して保持する。"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Protocol, cast

from maya.api import OpenMaya as om

from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.shape.bd_ctrl_shp_cube import BdCtrlShpCube
from .attributes import (
    RGB_COMPONENTS,
    AttributeDefinition,
    AttributeValue,
    attribute_definition,
    attribute_groups,
)

__all__ = [
    "CubeSettings",
    "get_values",
    "capture_cube_settings",
    "queue_cube_settings",
]

# 既存の設定と同じ色、形状、描画の順で保持する
_NAMES = tuple(
    attr.name
    for category in ("color", "shape", "draw")
    for group in attribute_groups("Cube")
    if group.category == category
    for attr in group.attributes
)


class ScalarPlug(Protocol):
    """対象の子プラグに共通する値の取得・予約操作。"""

    @property
    def plug(self) -> om.MPlug:
        """ロックと入力の確認に使用する実際のプラグ。"""
        ...

    def get(self) -> AttributeValue:
        """現在の設定値を読み取る。"""
        ...

    def set(self, value: AttributeValue) -> None:
        """シェイプと同じ変更履歴に値の設定を予約する。"""
        ...


def cube_plug(shape: BdCtrlShpCube, name: str) -> ScalarPlug:
    """色の子属性も含め、検証済みのロングネームからプラグを取得する。"""
    owner = shape.overrideColorRGB if name in RGB_COMPONENTS else shape
    return cast(ScalarPlug, getattr(owner, name))


def in_range(attr: AttributeDefinition, value: AttributeValue) -> bool:
    """定義された数値範囲に両端を含めて収まるかを返す。"""
    return (attr.min_value is None or value >= attr.min_value) and (
        attr.max_value is None or value <= attr.max_value
    )


def validate_cube_value(
    attr: AttributeDefinition, value: AttributeValue
) -> None:
    """取得済みの Cube の属性定義に照らし、値の型と範囲を確認する。"""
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
class CubeSettings:
    """シーンのノード参照を持たない通常版 Cube の設定。

    Attributes:
        name: ネームスペースを除いたシェイプの短名。
        values: 属性のロングネームと値の組。距離は cm、角度は度で保持する。
    """

    name: str
    values: tuple[tuple[str, AttributeValue], ...]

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
            validate_cube_value(attribute_definition("Cube", name), value)
            seen.add(name)


def _checked_cube(shape: Shape) -> BdCtrlShpCube:
    """削除や置換で無効になった本体から値を取得しない。"""
    if not isinstance(shape, BdCtrlShpCube):
        raise TypeError("通常版 Cube の本体を指定してください")
    if not om.MObjectHandle(shape.m_obj).isValid():
        raise ValueError("シーン内の有効な本体を指定してください")
    return shape


def get_values(shape: Shape, *names: str) -> dict[str, AttributeValue]:
    """指定した本体から、必要な末端属性の現在値だけを読み取る。

    読み取り時にシーン、選択、Undo 履歴を変更しない。

    Args:
        shape: `main_shape()` などで取得した既存の通常版 Cube。
        *names: 末端属性のロングネーム。省略すると `CubeSettings` と同じ
            順序ですべての設定値を取得する。

    Returns:
        最初の指定順で重複を除いた属性名と値の辞書。距離は cm、角度は度。

    Raises:
        TypeError: 通常版 Cube 以外を指定した場合。
        ValueError: 本体が無効、または対象外の属性を指定した場合。
    """
    cube = _checked_cube(shape)
    if names:
        # 任意のプラグを解決する前に対象を設定項目に限定する
        names = tuple(dict.fromkeys(names))
        for name in names:
            attribute_definition("Cube", name)
    return {name: cube_plug(cube, name).get() for name in names or _NAMES}


def capture_cube_settings(shape: BdCtrlShpCube) -> CubeSettings:
    """通常版 Cube の名前と現在の設定値を読み取り、変更履歴に影響させない。

    Args:
        shape: 既存の通常版 Cube の本体。

    Returns:
        現在の Maya の表示単位や名前空間に依存しない設定。

    Raises:
        TypeError: `shape` が通常版 Cube 以外の場合。
        ValueError: `shape` が削除済みなどで無効な場合。
    """
    _checked_cube(shape)
    return CubeSettings(
        name=shape.name.rpartition(":")[2],
        values=tuple((name, cube_plug(shape, name).get()) for name in _NAMES),
    )


def queue_cube_settings(shape: BdCtrlShpCube, settings: CubeSettings) -> None:
    """作成済みの通常版 Cube に属性値の復元を予約する。

    名前は作成時に確定する。属性値は `shape.modifier_manager.do_it_dg()`
    の実行時にまとめて反映する。
    """
    for name, value in settings.values:
        cube_plug(shape, name).set(value)
