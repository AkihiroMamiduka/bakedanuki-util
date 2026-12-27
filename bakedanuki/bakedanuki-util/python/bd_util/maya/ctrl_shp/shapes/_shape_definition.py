# coding: utf-8
"""形状定義の共通型と本体のノード型名の規則。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

__all__ = ["ShapeDefinition", "main_definition"]


@dataclass(frozen=True, slots=True)
class ShapeDefinition:
    """同じ役割と形状を持つ通常版と変形版の定義。

    Attributes:
        name: `Cube` などの両版で共通の形状名。
        node_type: 通常版の Maya ノード型名。
        deformable_node_type: 変形版の Maya ノード型名。
        role: 本体は `main`、フォーカス範囲は `focus`。
    """

    name: str
    node_type: str
    deformable_node_type: str
    role: Literal["main", "focus"] = "main"

    @property
    def icon_path(self) -> Path:
        """本体の通常版・変形版で共有する配布アイコンの絶対パスを返す。

        Raises:
            ValueError: フォーカス範囲または未定義の形状名の場合。
        """
        if self.role != "main" or self.name not in _MAIN_SETTINGS:
            raise ValueError(
                f"本体のアイコンが定義されていません: {self.name!r}"
            )
        return _MAIN_SETTINGS[self.name].icon_path

    @property
    def icon_capture_settings_path(self) -> Path:
        """配布画像と同じ場所にある撮影設定の絶対パスを返す。

        Raises:
            ValueError: フォーカス範囲または未定義の形状名の場合。
        """
        return self.icon_path.with_name("icon_capture_settings.json")

    @property
    def scale_only(self) -> bool:
        """変形版の入力が `deformScale` とその成分に限られる場合に真を返す。"""
        settings = _MAIN_SETTINGS.get(self.name)
        return settings is not None and settings.scale_only

    @property
    def has_deform_type(self) -> bool:
        """変形版で `deformType` を選択できる場合に真を返す。"""
        return not self.scale_only

    def node_type_for(self, *, deformable: bool) -> str:
        """`deformable` が真なら変形版、偽なら通常版のノード型名を返す。"""
        return self.deformable_node_type if deformable else self.node_type


@dataclass(frozen=True, slots=True)
class _MainSettings:
    """同名の定義を直接構築した場合にも共有する本体固有の設定。"""

    scale_only: bool
    icon_path: Path


_MAIN_SETTINGS: dict[str, _MainSettings] = {}


def main_definition(
    name: str, directory: Path, *, scale_only: bool = False
) -> ShapeDefinition:
    """形状別ディレクトリから配布パスを決め、両版の共通定義を作る。"""
    # 同名の定義を再作成しても既存の定義の設定を変更しない
    settings = _MainSettings(scale_only, directory.absolute() / "icon.png")
    if _MAIN_SETTINGS.setdefault(name, settings) != settings:
        raise ValueError(f"同名の形状に異なる設定があります: {name!r}")
    return ShapeDefinition(
        name, f"bdCtrlShp_{name}", f"bdCtrlShp_Deformable{name}"
    )
