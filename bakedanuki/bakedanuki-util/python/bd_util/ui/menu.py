# coding: utf-8
"""Qtのスタイルにかかわらず文字列を表示するメニュー見出し。"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from . import qt
from ._heading import heading_color

__all__ = ["add_menu_section"]


def add_menu_section(menu: qt.QMenu, text: str) -> qt.QtWidgets.QWidgetAction:
    """メニューの末尾に見出しと区切り線を追加する。

    `QMenu.addSection()`で文字が省略されるMayaのスタイルでも、
    操作できない見出しとして表示します。

    Args:
        menu: 見出しを所有するメニュー。
        text: 見出しにそのまま表示する文字列。

    Returns:
        追加した見出し。必要に応じて`setObjectName()`で識別できます。
    """
    section = qt.QtWidgets.QWidgetAction(menu)
    section.setText(text)
    section.setEnabled(False)
    header = qt.QWidget(menu)
    cast(Callable[[qt.QFont], None], getattr(header, "setFont"))(menu.font())
    layout = qt.QHBoxLayout(header)
    layout.setContentsMargins(8, 3, 8, 3)
    layout.setSpacing(6)

    # 背景色を固定せず、見出しだけを実際のメニュー背景になじませる
    label = qt.QLabel(text, header)
    label.setTextFormat(qt.Qt.TextFormat.PlainText)
    color = menu.palette().color(
        qt.QtGui.QPalette.ColorGroup.Active, qt.QtGui.QPalette.ColorRole.Text
    )
    palette = label.palette()
    palette.setColor(
        qt.QtGui.QPalette.ColorGroup.Disabled,
        qt.QtGui.QPalette.ColorRole.WindowText,
        heading_color(color),
    )
    label.setPalette(palette)
    layout.addWidget(label)
    line = qt.QtWidgets.QFrame(header)
    line.setFrameShape(qt.QtWidgets.QFrame.Shape.HLine)
    layout.addWidget(line, 1)
    section.setDefaultWidget(header)
    cast(Callable[[qt.QAction], None], getattr(menu, "addAction"))(section)
    return section
