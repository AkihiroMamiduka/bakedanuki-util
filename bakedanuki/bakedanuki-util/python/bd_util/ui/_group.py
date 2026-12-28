# coding: utf-8
"""固定見出しと折りたたみ見出しに共通の外観、内容領域、メニュー。"""

from __future__ import annotations

from typing import Final, cast

from . import qt
from ._heading import heading_color
from .compact_control import apply_standard_control_style

# QColor.darker() は100で元の明るさになり、値を大きくすると暗くなる
_HEADER_DARKER_FACTOR: Final = 110


def paint_header(header: qt.QLabel | qt.QToolButton) -> None:
    """親の背景より少し暗い帯に、開閉ボタンの矢印と文字または固定の文字を描く。"""
    painter = qt.QtWidgets.QStylePainter(header)
    try:
        role = qt.QPalette.ColorRole
        colors = header.palette()
        background = colors.color(role.Window)
        text = heading_color(colors.color(role.ButtonText))
        painter.fillRect(
            header.rect(), background.darker(_HEADER_DARKER_FACTOR)
        )

        # 固定見出しは矢印の余白を取らず、左端から文字を描く
        if isinstance(header, qt.QLabel):
            painter.setPen(text)
            painter.drawText(
                header.contentsRect(), header.alignment(), header.text()
            )
            return

        # 開閉ボタンの選択色やフォーカス枠を描かず、ラベルだけをQtに任せる
        option = qt.QtWidgets.QStyleOptionToolButton()
        header.initStyleOption(option)
        palette = cast(qt.QPalette, getattr(option, "palette"))
        palette.setColor(palette.currentColorGroup(), role.ButtonText, text)
        painter.drawControl(
            qt.QtWidgets.QStyle.ControlElement.CE_ToolButtonLabel, option
        )
    finally:
        painter.end()


class GroupBase(qt.QWidget):
    """見出しと任意の入力欄を縦に並べ、見出しの右クリックだけを扱う。"""

    def _setup_group(
        self, header: qt.QWidget, header_height: int | None
    ) -> None:
        """派生クラスで作成した見出しの下に空の内容領域を配置する。"""
        self._menu_target = header
        policy = qt.QSizePolicy.Policy
        self.setSizePolicy(policy.Expanding, policy.Maximum)
        header.setSizePolicy(policy.Expanding, policy.Fixed)
        apply_standard_control_style(header, height=header_height)
        header.setContextMenuPolicy(qt.Qt.ContextMenuPolicy.CustomContextMenu)
        header.customContextMenuRequested.connect(self._show_context_menu)

        self.content_widget = qt.QWidget(self)
        layout = qt.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(header)
        layout.addWidget(self.content_widget)

    def create_context_menu(self) -> qt.QMenu:
        """見出し用の空のメニューを作成する。派生クラスで項目を追加できる。"""
        return qt.QMenu(self)

    def _show_context_menu(self, position: qt.QPoint) -> None:
        """表示する項目がある場合だけ見出しの右クリック位置に開く。"""
        menu = self.create_context_menu()
        if menu.isEmpty():
            menu.deleteLater()
            return
        menu.setAttribute(qt.Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.popup(self._menu_target.mapToGlobal(position))
