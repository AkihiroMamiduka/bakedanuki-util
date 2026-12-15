# coding: utf-8
"""ツリーの再帰的な開閉とQt標準の選択操作の両立を検証する。"""

from collections.abc import Iterator

import pytest

from bd_util.ui import TreeWidget, qt


@pytest.fixture
def tree(qt_application: qt.QApplication) -> Iterator[TreeWidget]:
    """先頭の行を選択し、入れ子の枝と別の枝を持つツリーを表示する。"""
    view = TreeWidget()
    view.setSelectionMode(qt.QAbstractItemView.SelectionMode.ExtendedSelection)
    view.setHeaderHidden(True)
    view.setIndentation(28)
    first = qt.QTreeWidgetItem(view, ["first"])
    for name in ("A", "B"):
        root = qt.QTreeWidgetItem(view, [name])
        branch = qt.QTreeWidgetItem(root, ["branch"])
        nested = qt.QTreeWidgetItem(branch, ["nested"])
        qt.QTreeWidgetItem(nested, ["leaf"])
    view.setCurrentItem(first)
    view.resize(320, 280)
    view.show()
    qt_application.processEvents()
    try:
        yield view
    finally:
        view.close()
        view.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _click(
    tree: TreeWidget,
    item: qt.QTreeWidgetItem,
    *,
    arrow: bool = True,
    shift: bool = True,
) -> None:
    """表示中の矢印または項目名を左クリックする。"""
    rect = tree.visualItemRect(item)
    point = rect.center()
    if arrow:
        point.setX(rect.left() - tree.indentation() // 2)
    viewport = tree.viewport()
    left = qt.Qt.MouseButton.LeftButton
    modifiers = (
        qt.Qt.KeyboardModifier.ShiftModifier
        if shift
        else qt.Qt.KeyboardModifier.NoModifier
    )
    for kind, buttons in (
        (qt.QEvent.Type.MouseButtonPress, left),
        (qt.QEvent.Type.MouseButtonRelease, qt.Qt.MouseButton.NoButton),
    ):
        event = qt.QtGui.QMouseEvent(
            kind,
            qt.QPointF(point),
            qt.QPointF(viewport.mapToGlobal(point)),
            left,
            buttons,
            modifiers,
        )
        qt.QApplication.sendEvent(viewport, event)
    qt.QApplication.processEvents()


def test_shift_arrow_toggles_only_the_clicked_subtree(
    tree: TreeWidget,
) -> None:
    """Shiftクリックで枝を揃え、折りたたまれていた子孫や別の枝も確認する。"""
    first, root, other = (tree.topLevelItem(i) for i in range(3))
    child = root.child(0)
    nested = child.child(0)
    other.setExpanded(True)

    _click(tree, root)
    assert root.isExpanded() and child.isExpanded() and nested.isExpanded()
    assert not other.child(0).isExpanded()

    # 通常の開閉は孫の状態を残し、親のShiftクリックで孫まで閉じる
    _click(tree, child, shift=False)
    assert not child.isExpanded() and nested.isExpanded()
    _click(tree, root)
    assert not any(item.isExpanded() for item in (root, child, nested))
    assert other.isExpanded()
    assert tree.selectedItems() == [first]
    assert tree.currentItem() is first


def test_plain_arrow_and_shift_selection(tree: TreeWidget) -> None:
    """通常の矢印、入れ子の矢印、項目名のShift範囲選択を区別する。"""
    first, root, other = (tree.topLevelItem(i) for i in range(3))
    child = root.child(0)
    _click(tree, root, shift=False)
    assert root.isExpanded() and not child.isExpanded()
    _click(tree, child)
    assert child.isExpanded() and child.child(0).isExpanded()
    _click(tree, child)
    assert not child.isExpanded() and not child.child(0).isExpanded()

    _click(tree, other, arrow=False)
    assert other.isSelected() and tree.currentItem() is other
    assert not other.isExpanded() and not other.child(0).isExpanded()

    # Qt 6.8では合成マウスイベントのShiftだけで範囲が広がらないため、
    # 項目名への入力が標準の範囲選択を維持することはShift＋下キーで確認する
    _click(tree, first, arrow=False, shift=False)
    for kind in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
        qt.QApplication.sendEvent(
            tree,
            qt.QtGui.QKeyEvent(
                kind, qt.Qt.Key.Key_Down, qt.Qt.KeyboardModifier.ShiftModifier
            ),
        )
    assert first.isSelected() and root.isSelected()
    assert not child.isSelected() and not other.isSelected()


def test_expand_can_replace_the_tree(tree: TreeWidget) -> None:
    """展開通知中に利用側が項目を再構築しても古い枝を操作しない。"""
    root = tree.topLevelItem(1)
    tree.itemExpanded.connect(tree.clear)
    _click(tree, root)
    assert tree.topLevelItemCount() == 0
