# coding: utf-8
"""メニューとグループの見出しに使う共通の文字色。"""

from typing import Final

from . import qt

# 通常の文字色の不透明度に掛ける割合。1.0で元の文字色を保つ
_HEADING_TEXT_OPACITY: Final = 0.70


def heading_color(source: qt.QColor) -> qt.QColor:
    """テーマの文字色を複製し、見出し用に不透明度を下げる。"""
    color = qt.QColor(source)
    color.setAlphaF(color.alphaF() * _HEADING_TEXT_OPACITY)
    return color
