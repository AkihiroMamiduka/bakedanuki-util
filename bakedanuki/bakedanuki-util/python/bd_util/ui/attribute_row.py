# coding: utf-8
"""属性行で共有する名前欄と右クリックの扱い。"""

from collections.abc import Callable
from typing import cast

from . import qt

__all__ = ["AttributeNameLabel", "use_row_context_menu"]

_NAME_FIELD_PREFERRED_WIDTH = 92
_NAME_FIELD_RIGHT_MARGIN = 4


def use_row_context_menu(editor: qt.QWidget) -> None:
    """入力部品の右クリックを属性行へ渡し、値編集は維持する。"""
    find_children = cast(
        Callable[[type[qt.QWidget]], list[qt.QWidget]],
        getattr(editor, "findChildren"),
    )
    for widget in (editor, *find_children(qt.QWidget)):
        if not widget.isWindow():
            widget.setContextMenuPolicy(qt.Qt.ContextMenuPolicy.NoContextMenu)


class AttributeNameLabel(qt.QLabel):
    """右揃えで長い名前の末尾を省略し、入力列の位置を保つ名前欄。"""

    def __init__(self, text: str, parent: qt.QWidget) -> None:
        """右端に選択色が見える余白を持つ名前欄を作成する。"""
        super().__init__(text, parent)
        self.setContentsMargins(0, 0, _NAME_FIELD_RIGHT_MARGIN, 0)
        self.setAlignment(
            qt.Qt.AlignmentFlag.AlignRight | qt.Qt.AlignmentFlag.AlignVCenter
        )

    def sizeHint(self) -> qt.QSize:
        """属性名の文字数に依存しない推奨幅を返す。"""
        return qt.QSize(
            _NAME_FIELD_PREFERRED_WIDTH, super().sizeHint().height()
        )

    def minimumSizeHint(self) -> qt.QSize:
        """狭いドックでは名前欄を縮めて入力欄を維持する。"""
        return qt.QSize(0, super().minimumSizeHint().height())

    def paintEvent(self, arg__1: qt.QtGui.QPaintEvent) -> None:
        """完全な名前を保持し、表示領域へ収まる文字列だけを描画する。"""
        del arg__1
        painter = qt.QPainter(self)
        painter.setPen(self.palette().color(qt.QPalette.ColorRole.WindowText))
        contents = self.contentsRect()
        painter.drawText(
            contents,
            self.alignment(),
            self.fontMetrics().elidedText(
                self.text(),
                qt.Qt.TextElideMode.ElideRight,
                contents.width(),
            ),
        )
        painter.end()
