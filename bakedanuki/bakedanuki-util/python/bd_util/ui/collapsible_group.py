# coding: utf-8
"""見出しから個別に、または同じ親の下で一括して開閉できるグループ。"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from . import qt
from ._heading import heading_color
from .compact_control import apply_standard_control_style
from .menu import add_menu_section

__all__ = ["CollapsibleGroup"]


class _HeaderButton(qt.QToolButton):
    """グループの見出しに共通の文字色を使う開閉ボタン。"""

    def initStyleOption(
        self, option: qt.QtWidgets.QStyleOptionToolButton
    ) -> None:
        """見出しの描画時だけ文字の不透明度を下げる。"""
        super().initStyleOption(option)
        palette = cast(qt.QPalette, getattr(option, "palette"))
        role = qt.QPalette.ColorRole.ButtonText
        palette.setColor(
            palette.currentColorGroup(),
            role,
            heading_color(palette.color(role)),
        )


class CollapsibleGroup(qt.QWidget):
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
        policy = qt.QSizePolicy.Policy
        self.setSizePolicy(policy.Expanding, policy.Maximum)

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
        self._header.setSizePolicy(policy.Expanding, policy.Fixed)
        apply_standard_control_style(self._header, height=header_height)

        # 子の入力部品が持つ右クリックメニューには干渉しない
        self._header.setContextMenuPolicy(
            qt.Qt.ContextMenuPolicy.CustomContextMenu
        )
        self._header.customContextMenuRequested.connect(
            self._show_context_menu
        )

        self.content_widget = qt.QWidget(self)
        layout = qt.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._header)
        layout.addWidget(self.content_widget)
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
        menu = qt.QMenu(self)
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

    def _show_context_menu(self, position: qt.QPoint) -> None:
        """見出しの右クリック位置に一括操作のメニューを表示する。"""
        menu = self.create_context_menu()
        menu.setAttribute(qt.Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.popup(self._header.mapToGlobal(position))
