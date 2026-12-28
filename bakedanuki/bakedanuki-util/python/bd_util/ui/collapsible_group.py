# coding: utf-8
"""見出しから個別に、または同じ親の下で一括して開閉できるグループ。"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from . import qt
from ._group import GroupBase, paint_header
from .menu import add_menu_section

__all__ = ["CollapsibleGroup"]


class _HeaderButton(qt.QToolButton):
    """開閉状態を矢印で示し、背景を一定に保つ見出しボタン。"""

    def paintEvent(self, arg__1: qt.QtGui.QPaintEvent) -> None:
        """固定見出しと共通の背景色と文字色で描く。"""
        del arg__1
        paint_header(self)


class CollapsibleGroup(GroupBase):
    """見出しの下に任意のレイアウトを置ける折りたたみグループ。

    `content_widget` にレイアウトを設定する。開閉時は中身の表示だけを
    切り替え、個々の入力部品の値や表示条件を維持する。展開状態の保存には
    `toggle_action` を `UiStateManager.register_checkable_action()` に渡す。
    """

    def __init__(
        self,
        title: str,
        parent: qt.QWidget | None = None,
        *,
        expanded: bool = True,
        header_height: int | None = None,
    ) -> None:
        """見出しと空の内容領域を作成する。

        Args:
            title: 見出しの文字列。
            parent: 一括操作の範囲となる親ウィジェット。
            expanded: 初期状態で展開する場合はTrue。
            header_height: 見出しの高さ（論理px）。省略時は標準高を使う。
        """
        super().__init__(parent)

        # 見出しの操作と個人設定からの復元に同じ状態を使う
        self.toggle_action = qt.QAction(title, self)
        self.toggle_action.setCheckable(True)
        self.toggle_action.setChecked(expanded)
        self._header = _HeaderButton(self)
        self._header.setDefaultAction(self.toggle_action)
        self._header.setToolButtonStyle(
            qt.Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        )
        self._header.setFocusPolicy(qt.Qt.FocusPolicy.StrongFocus)
        self._setup_group(self._header, header_height)
        self.toggle_action.toggled.connect(self._update_display)
        self._update_display(expanded)

    def is_expanded(self) -> bool:
        """親の表示状態にかかわらず、このグループの展開状態を返す。"""
        return self.toggle_action.isChecked()

    def set_expanded(self, expanded: bool) -> None:
        """このグループだけを展開または折りたたむ。"""
        self.toggle_action.setChecked(expanded)

    def expand_all(self) -> None:
        """自身を含む同じ親直下のグループを全て展開する。"""
        for group in self._siblings():
            group.set_expanded(True)

    def collapse_all(self) -> None:
        """自身を含む同じ親直下のグループを全て折りたたむ。"""
        for group in self._siblings():
            group.set_expanded(False)

    def create_context_menu(self) -> qt.QMenu:
        """見出しのメニューを作成する。派生クラスで項目を追加できる。"""
        groups = self._siblings()
        menu = super().create_context_menu()
        add_menu_section(menu, "展開")
        add_action = cast(
            Callable[[str], qt.QAction], getattr(menu, "addAction")
        )
        expand = add_action("全て展開")
        expand.setEnabled(any(not group.is_expanded() for group in groups))
        expand.triggered.connect(self.expand_all)
        collapse = add_action("全て折りたたむ")
        collapse.setEnabled(any(group.is_expanded() for group in groups))
        collapse.triggered.connect(self.collapse_all)
        return menu

    def _siblings(self) -> list[CollapsibleGroup]:
        """配置先の変更を反映し、親がない場合は自身だけを対象とする。"""
        parent = self.parentWidget()
        if not parent:
            return [self]
        return [
            child
            for child in parent.children()
            if isinstance(child, CollapsibleGroup)
        ]

    def _update_display(self, expanded: bool) -> None:
        """展開状態に矢印の向きと内容領域の表示を合わせる。"""
        arrow = qt.Qt.ArrowType
        self._header.setArrowType(
            arrow.DownArrow if expanded else arrow.RightArrow
        )
        self.content_widget.setVisible(expanded)
