# coding: utf-8
"""内容を常に展開しておく、固定見出し付きのグループ。"""

from __future__ import annotations

from . import qt
from ._group import GroupBase, paint_header

__all__ = ["SectionGroup"]


class _HeaderLabel(qt.QLabel):
    """開閉の矢印を持たない見出し。"""

    def paintEvent(self, arg__1: qt.QtGui.QPaintEvent) -> None:
        """折りたたみグループと共通の背景色と文字色で描く。"""
        del arg__1
        paint_header(self)


class SectionGroup(GroupBase):
    """固定見出しの下に任意のレイアウトを置けるグループ。

    `content_widget` にレイアウトを設定する。見出しはフォーカスを受け取らず、
    同じ親にある `CollapsibleGroup` の一括開閉の対象にもならない。
    見出しの右クリック操作は `create_context_menu()` を上書きして追加する。
    """

    def __init__(
        self,
        title: str,
        parent: qt.QWidget | None = None,
        *,
        header_height: int | None = None,
    ) -> None:
        """見出しと空の内容領域を作成する。

        Args:
            title: 見出しに表示する文字列。
            parent: 配置先の親ウィジェット。
            header_height: 見出しの高さ（論理px）。省略時は標準高を使う。
        """
        super().__init__(parent)
        header = _HeaderLabel(title, self)
        header.setTextFormat(qt.Qt.TextFormat.PlainText)
        header.setFocusPolicy(qt.Qt.FocusPolicy.NoFocus)
        header.setContentsMargins(6, 0, 6, 0)
        self._setup_group(header, header_height)
