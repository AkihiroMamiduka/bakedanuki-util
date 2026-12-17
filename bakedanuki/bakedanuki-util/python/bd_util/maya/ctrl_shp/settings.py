# coding: utf-8
"""通常版 Cube の色、形状、描画設定をノードから切り離して保持する。"""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Protocol, cast

from maya.api import OpenMaya as om

from ..node.operator.attr.define.std.at.scalar.enum import EnumAttrOperator
from ..node.operator.node.dag.shape.bd_ctrl_shp_cube import BdCtrlShpCube

__all__ = ["CubeSettings", "capture_cube_settings", "queue_cube_settings"]

_Value = bool | int | float
_RGB = ("overrideColorR", "overrideColorG", "overrideColorB")

# 親の属性、locator 共通の属性、区切り用の enum、ユーザー追加属性は対象外
_NAMES = (
    "overrideEnabled",
    "overrideRGBColors",
    "overrideColor",
    *_RGB,
    "overrideColorA",
    "axis1",
    "axis2",
    "axisSwap",
    *(f"offset{i}{sign}" for i in "123" for sign in "PN"),
    *(
        f"scale{i}{sign}{j}"
        for i in "123"
        for sign in "PN"
        for j in "123"
        if i != j
    ),
    "fin",
    "finType",
    "finOffsetH",
    "finScaleW",
    "part",
    "partShape",
    "partType",
    "partOffset",
    "partSize",
    "partMainSize",
    "partSubSize",
    "partScaleL",
    "partScaleW",
    "partScaleH",
    "wide",
    "wideWidth",
    "guideLine",
    "offsetLine",
    "rootSize",
    *(
        f"{space}{kind}{axis}"
        for space, axes in (("geo", "XYZ"), ("axis", "123"))
        for kind in ("Offset", "Rotate", "Scale")
        for axis in axes
    ),
    "size",
    "bodyTmp",
    "rateTmp",
    "invertTmp",
    "partTmp",
    "finTmp",
    "guideTmp",
    "offsetTmp",
    "drawOnTop",
    "transparency",
    "drawStyle",
    "drawWidth",
)

# 生成済みの属性定義から型、範囲、enum 項目を参照し、プラグイン未ロードでも検証する
_ATTRIBUTES = {
    name: (
        BdCtrlShpCube.overrideColorRGB[name]
        if name in _RGB
        else BdCtrlShpCube.get_attr_operator(name)
    )
    for name in _NAMES
}


class _ScalarPlug(Protocol):
    """対象の子プラグに共通する値の取得・予約操作。"""

    def get(self) -> _Value:
        """現在の設定値を読み取る。"""
        ...

    def set(self, value: _Value) -> None:
        """シェイプと同じ変更履歴に値の設定を予約する。"""
        ...


def _plug(shape: BdCtrlShpCube, name: str) -> _ScalarPlug:
    """色の子属性も含め、検証済みのロングネームからプラグを取得する。"""
    owner = shape.overrideColorRGB if name in _RGB else shape
    return cast(_ScalarPlug, getattr(owner, name))


def _validate_value(name: str, value: _Value) -> None:
    """Cube 固有の設定と色に限り、実際の属性定義に合う値だけを受け付ける。"""
    attr = _ATTRIBUTES.get(name)
    if attr is None:
        raise ValueError(f"Cube 設定の対象外の属性です: {name}")
    if type(value) is not type(attr.default_value):
        raise TypeError(f"属性の値の型が一致しません: {name}")
    if (
        (isinstance(value, float) and not isfinite(value))
        or (attr.min_value is not None and value < attr.min_value)
        or (attr.max_value is not None and value > attr.max_value)
        or (
            isinstance(attr, EnumAttrOperator)
            and attr.NAME_MAP is not None
            and value not in attr.NAME_MAP
        )
    ):
        raise ValueError(f"属性の値が範囲外です: {name} = {value}")


@dataclass(frozen=True, slots=True)
class CubeSettings:
    """シーンのノード参照を持たない通常版 Cube の設定。

    Attributes:
        name: ネームスペースを除いたシェイプの短名。
        values: 属性のロングネームと値の組。距離は cm、角度は度で保持する。
    """

    name: str
    values: tuple[tuple[str, _Value], ...]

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
            _validate_value(name, value)
            seen.add(name)


def capture_cube_settings(shape: BdCtrlShpCube) -> CubeSettings:
    """通常版 Cube の名前と現在の設定値を読み取り、変更履歴に影響させない。

    Args:
        shape: 既存の通常版 Cube の本体。

    Returns:
        現在の Maya の表示単位や名前空間に依存しない設定。

    Raises:
        TypeError: `shape` が通常版 Cube 以外の場合。
    """
    if not isinstance(cast(object, shape), BdCtrlShpCube):
        raise TypeError("通常版 Cube の本体を指定してください")
    return CubeSettings(
        name=shape.name.rpartition(":")[2],
        values=tuple((name, _plug(shape, name).get()) for name in _NAMES),
    )


def queue_cube_settings(shape: BdCtrlShpCube, settings: CubeSettings) -> None:
    """作成済みの通常版 Cube に属性値の復元を予約する。

    名前は作成時に確定する。属性値は `shape.modifier_manager.do_it_dg()`
    の実行時にまとめて反映する。
    """
    for name, value in settings.values:
        _plug(shape, name).set(value)
