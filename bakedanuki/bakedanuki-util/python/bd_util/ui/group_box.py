# coding: utf-8
"""タイトルを共通の見出し色で描くグループボックス。"""

from typing import Protocol, cast

from . import qt
from ._heading import heading_color

__all__ = ["GroupBox"]


class _TitleColors(Protocol):
    """Qtの型定義にない `QStyleOptionGroupBox` の描画色を扱う。"""

    textColor: qt.QColor
    palette: qt.QPalette


class GroupBox(qt.QGroupBox):
    """タイトルだけにメニュー見出しと共通の不透明度を適用する。"""

    def initStyleOption(
        self, option: qt.QtWidgets.QStyleOptionGroupBox
    ) -> None:
        """子に継承されるパレットを保ち、描画時のタイトル色を調整する。"""
        super().initStyleOption(option)
        colors = cast(_TitleColors, option)

        # Mayaは `textColor`、Fusionは描画用パレットの `WindowText` を使う
        if colors.textColor.isValid():
            colors.textColor = heading_color(colors.textColor)
        palette = colors.palette
        role = qt.QPalette.ColorRole.WindowText
        color = heading_color(palette.color(role))
        palette.setColor(palette.currentColorGroup(), role, color)
