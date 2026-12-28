# coding: utf-8
"""レイアウト内の項目を区切る横線と縦線。"""

from __future__ import annotations

from . import qt

__all__ = ["HorizontalSeparator", "VerticalSeparator"]


class HorizontalSeparator(qt.QFrame):
    """上下の項目を区切る横線を表示する。"""

    def __init__(self, parent: qt.QWidget | None = None) -> None:
        """親を省略した場合はレイアウトへの追加時に親が決まる。"""
        super().__init__(parent)
        self.setFrameShape(qt.QFrame.Shape.HLine)


class VerticalSeparator(qt.QFrame):
    """左右の項目を区切る縦線を表示する。"""

    def __init__(self, parent: qt.QWidget | None = None) -> None:
        """親を省略した場合はレイアウトへの追加時に親が決まる。"""
        super().__init__(parent)
        self.setFrameShape(qt.QFrame.Shape.VLine)
