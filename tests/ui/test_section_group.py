# coding: utf-8
"""常時展開する区画の見出し、親の開閉、メニューの独立性を検証する。"""

from collections.abc import Callable, Iterator
from typing import cast

import pytest

from bd_util.ui import CollapsibleGroup, SectionGroup, qt


@pytest.fixture
def owner(qt_application: qt.QApplication) -> Iterator[qt.QWidget]:
    """各テストで見出しと内容領域をまとめて破棄する。"""
    parent = qt.QWidget()
    yield parent
    parent.close()
    parent.deleteLater()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_fixed_header(owner: qt.QWidget) -> None:
    """開閉ボタンを作らず、隣の開閉見出しと高さや配色を揃える。"""
    layout = qt.QVBoxLayout(owner)
    group = SectionGroup("Color", owner)
    other = CollapsibleGroup("Draw", owner)
    layout.addWidget(group)
    layout.addWidget(other)
    owner.resize(300, 120)
    owner.show()
    header = group.findChild(qt.QLabel)
    button = other.findChild(qt.QToolButton)
    assert isinstance(header, qt.QLabel) and header.text() == "Color"
    assert isinstance(button, qt.QToolButton)
    assert header.focusPolicy() == qt.Qt.FocusPolicy.NoFocus
    assert group.findChild(qt.QToolButton) is None
    assert not hasattr(group, "toggle_action")
    assert header.height() == button.height()

    # テーマ変更後も、見出しの背景は左右の端まで同色になる
    for base in (qt.QColor("#444444"), qt.QColor("#dddddd")):
        palette = owner.palette()
        palette.setColor(qt.QPalette.ColorRole.Window, base)
        owner.setPalette(palette)
        fixed = header.grab().toImage()
        expanded = button.grab().toImage()
        color = expanded.pixelColor(expanded.width() - 1, 0)
        assert color.lightness() < base.lightness()
        assert fixed.pixelColor(0, 0) == color
        assert fixed.pixelColor(fixed.width() - 1, fixed.height() - 1) == color
        assert any(
            fixed.pixelColor(x, y) != color
            for x in range(fixed.width() // 2)
            for y in range(fixed.height())
        )


def test_only_parent_collapses(owner: qt.QWidget) -> None:
    """隣の一括開閉に影響されず、親の再展開後も入力状態を保つ。"""
    parent = CollapsibleGroup("Draw Override", owner)
    layout = qt.QVBoxLayout(parent.content_widget)
    section = SectionGroup("Color", parent.content_widget)
    sibling = CollapsibleGroup("Other", parent.content_widget)
    layout.addWidget(section)
    layout.addWidget(sibling)
    field = qt.QLineEdit("RGB")
    qt.QVBoxLayout(section.content_widget).addWidget(field)
    owner.show()
    sibling.collapse_all()
    assert not sibling.is_expanded() and field.isVisible()
    parent.set_expanded(False)
    assert not field.isVisible()
    parent.set_expanded(True)
    assert field.isVisible() and field.text() == "RGB"
    assert not sibling.is_expanded()


def _request_menu(widget: qt.QWidget) -> None:
    """対象の中央で右クリックメニューを要求する。"""
    point = widget.rect().center()
    event = qt.QtGui.QContextMenuEvent(
        qt.QtGui.QContextMenuEvent.Reason.Mouse,
        point,
        widget.mapToGlobal(point),
    )
    qt.QApplication.sendEvent(widget, event)


def test_empty_menu(owner: qt.QWidget) -> None:
    """操作を追加していない見出しでは空のメニューを表示せず破棄する。"""
    group = SectionGroup("Display", owner, header_height=24)
    owner.show()
    header = group.findChild(qt.QLabel)
    assert isinstance(header, qt.QLabel) and header.height() == 24
    _request_menu(header)
    menu = group.findChild(qt.QMenu)
    assert isinstance(menu, qt.QMenu) and not menu.isVisible()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    assert group.findChild(qt.QMenu) is None


def test_header_and_field_menus(owner: qt.QWidget) -> None:
    """見出しへの項目追加と閉じた後の破棄を確認し、入力欄の操作を保つ。"""

    class ColorGroup(SectionGroup):
        """見出しに初期化だけを追加する。"""

        def create_context_menu(self) -> qt.QMenu:
            """共通のメニューを拡張する。"""
            menu = super().create_context_menu()
            add_action = cast(
                Callable[[str], qt.QAction], getattr(menu, "addAction")
            )
            add_action("初期化")
            return menu

    group = ColorGroup("Color", owner)
    field = qt.QLineEdit(group.content_widget)
    positions: list[qt.QPoint] = []
    field.setContextMenuPolicy(qt.Qt.ContextMenuPolicy.CustomContextMenu)
    field.customContextMenuRequested.connect(positions.append)
    owner.show()
    header = group.findChild(qt.QLabel)
    assert isinstance(header, qt.QLabel)
    _request_menu(header)
    menu = group.findChild(qt.QMenu)
    assert isinstance(menu, qt.QMenu) and menu.isVisible()
    assert [action.text() for action in menu.actions()] == ["初期化"]
    menu.close()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    assert group.findChild(qt.QMenu) is None

    # 子の入力欄からは見出しのメニューを開かない
    _request_menu(field)
    assert positions == [field.rect().center()]
    assert group.findChild(qt.QMenu) is None
    assert field.isVisible()
