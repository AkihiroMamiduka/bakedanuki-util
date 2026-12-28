# coding: utf-8
"""排他ボタン群の配置、選択通知、親のメニューとの連携を検証する。"""

from collections.abc import Iterator

import pytest

from bd_util.ui import SegmentedButtonGroup, qt


@pytest.fixture
def owner(qt_application: qt.QApplication) -> Iterator[qt.QWidget]:
    """ボタン群と周囲の入力欄をまとめて破棄する。"""
    parent = qt.QWidget()
    yield parent
    parent.close()
    parent.deleteLater()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


@pytest.mark.parametrize("columns", [None, 4, 3])
def test_fixed_grid(owner: qt.QWidget, columns: int | None) -> None:
    """1行・4列2行・端数行で、表示名の長さや選択が列幅に影響しない。"""
    labels = (
        "1D",
        "2D",
        "3D",
        "円弧",
        "矢印2D",
        "矢印3D",
        "軸カラー",
        "その他",
    )
    group = SegmentedButtonGroup(labels, owner, columns=columns)
    layout = qt.QVBoxLayout(owner)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(group)
    owner.resize(312, 100)
    owner.show()
    qt.QApplication.processEvents()

    # 最終行に空きがあっても、指定列数で割った幅を維持する
    count = columns or len(labels)
    width = owner.width() // count
    buttons = [group.button(i) for i in range(len(labels))]
    assert [button.text() for button in buttons] == list(labels)
    assert group.height() == (1 + (len(labels) - 1) // count) * 16
    positions = [button.geometry() for button in buttons]
    for index, rect in enumerate(positions):
        row, column = divmod(index, count)
        assert rect == qt.QRect(column * width, row * 16, width, 16)

    # 選択表示だけが切り替わり、行の並べ替えや複数選択は起きない
    assert group.current_index() == 0 and buttons[0].isChecked()
    for index, button in enumerate(buttons):
        button.click()
        qt.QApplication.processEvents()
        assert group.current_index() == index
        assert [item for item in buttons if item.isChecked()] == [button]
        assert [item.geometry() for item in buttons] == positions


def test_activation(owner: qt.QWidget) -> None:
    """再クリックを含めて押した項目だけを通知し、コードからは同期できる。"""
    group = SegmentedButtonGroup(("A", "B"), owner, button_height=23)
    selected: list[int] = []
    group.activated.connect(selected.append)
    group.set_current_index(1)
    assert group.current_index() == 1
    assert group.button(1).height() == 23
    assert selected == []
    group.button(1).click()
    assert group.button(1).isChecked()
    group.button(0).click()
    group.set_current_index(1)
    assert selected == [1, 0]
    assert group.current_index() == 1


def test_highlight_follows_selection(owner: qt.QWidget) -> None:
    """選択を同期すると、強調色が新しいボタンだけに移る。"""
    group = SegmentedButtonGroup(("A", "B"), owner)
    group.resize(160, 16)
    owner.show()
    qt.QApplication.processEvents()
    highlight = group.palette().highlight().color()
    for index in (0, 1):
        group.set_current_index(index)
        for number in (0, 1):
            image = group.button(number).grab().toImage()
            assert (image.pixelColor(4, 4) == highlight) == (number == index)


def test_tab_and_context_menu(owner: qt.QWidget) -> None:
    """Tab移動はボタンを飛ばし、右クリックは選択を変えず親に渡す。"""
    layout = qt.QVBoxLayout(owner)
    first = qt.QLineEdit(owner)
    group = SegmentedButtonGroup(("A", "B"), owner)
    last = qt.QLineEdit(owner)
    for widget in (first, group, last):
        layout.addWidget(widget)
    owner.show()
    owner.activateWindow()
    first.setFocus()
    qt.QApplication.processEvents()
    button = group.button(1)
    assert button.focusPolicy() == qt.Qt.FocusPolicy.ClickFocus
    assert first.hasFocus()
    qt.QApplication.sendEvent(
        first,
        qt.QtGui.QKeyEvent(
            qt.QEvent.Type.KeyPress,
            qt.Qt.Key.Key_Tab,
            qt.Qt.KeyboardModifier.NoModifier,
        ),
    )
    assert last.hasFocus()

    # 子ボタンで発生したメニュー要求が親の座標に変換される
    positions: list[qt.QPoint] = []
    owner.setContextMenuPolicy(qt.Qt.ContextMenuPolicy.CustomContextMenu)
    owner.customContextMenuRequested.connect(positions.append)
    point = button.rect().center()
    qt.QApplication.sendEvent(
        button,
        qt.QtGui.QContextMenuEvent(
            qt.QtGui.QContextMenuEvent.Reason.Mouse,
            point,
            button.mapToGlobal(point),
        ),
    )
    assert positions == [button.mapTo(owner, point)]
    assert group.current_index() == 0


def test_invalid_arguments(owner: qt.QWidget) -> None:
    """空の候補と不正な寸法を拒み、範囲外の指定で既存の選択を崩さない。"""
    with pytest.raises(ValueError):
        SegmentedButtonGroup((), owner)
    for value in (True, 0, -1):
        with pytest.raises(ValueError):
            SegmentedButtonGroup(("A",), owner, columns=value)
        with pytest.raises(ValueError):
            SegmentedButtonGroup(("A",), owner, button_height=value)
    group = SegmentedButtonGroup(("A",), owner)
    for index in (-1, 1):
        with pytest.raises(IndexError):
            group.set_current_index(index)
        with pytest.raises(IndexError):
            group.button(index)
    assert group.current_index() == 0
