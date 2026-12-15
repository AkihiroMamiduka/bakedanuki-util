# coding: utf-8
"""中ボタンによるツリー移動要求と通常選択・再帰開閉の両立を確認する。"""

from collections.abc import Iterator

import pytest

from bd_util.ui import MiddleDragReorderTreeWidget, TreeReorderRequest, qt


class _Tree(MiddleDragReorderTreeWidget):
    """空グループも受け入れ、可否判定と移動要求の回数を記録する。"""

    def __init__(self) -> None:
        """移動前後の項目を比較できるように要求のみ記録する。"""
        super().__init__()
        self.checks: list[TreeReorderRequest] = []
        self.moves: list[TreeReorderRequest] = []
        self.allowed = True
        self.reorder_requested.connect(self.moves.append)

    def can_drop_into(self, item: qt.QTreeWidgetItem) -> bool:
        """空グループにも追加を許可する。"""
        return item.text(0) == "empty" or super().can_drop_into(item)

    def can_reorder(self, request: TreeReorderRequest) -> bool:
        """解放までに移動可否が変わる場合も再現する。"""
        self.checks.append(request)
        return self.allowed


@pytest.fixture
def tree(qt_application: qt.QApplication) -> Iterator[_Tree]:
    """選択中の先頭行と、空・展開中・閉じた枝を含むツリーを作る。"""
    view = _Tree()
    view.setHeaderHidden(True)
    first = qt.QTreeWidgetItem(view, ["first"])
    qt.QTreeWidgetItem(view, ["empty"])
    for name in ("open", "closed"):
        group = qt.QTreeWidgetItem(view, [name])
        qt.QTreeWidgetItem(group, ["sibling"])
        nested = qt.QTreeWidgetItem(group, ["nested"])
        qt.QTreeWidgetItem(nested, ["leaf"])
    view.setCurrentItem(first)
    view.topLevelItem(2).setExpanded(True)
    view.topLevelItem(2).child(1).setExpanded(True)
    view.resize(300, 300)
    view.show()
    qt_application.processEvents()
    try:
        yield view
    finally:
        view.cancel_reorder()
        view.close()
        view.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _mouse(
    tree: _Tree,
    kind: qt.QEvent.Type,
    position: qt.QPoint,
    button: qt.Qt.MouseButton = qt.Qt.MouseButton.MiddleButton,
    modifiers: qt.Qt.KeyboardModifier = qt.Qt.KeyboardModifier.NoModifier,
) -> None:
    """画面上とツリー内の座標を揃えて押下・移動・解放を送る。"""
    viewport = tree.viewport()
    none = qt.Qt.MouseButton.NoButton
    event = qt.QtGui.QMouseEvent(
        kind,
        qt.QPointF(position),
        qt.QPointF(viewport.mapToGlobal(position)),
        none if kind == qt.QEvent.Type.MouseMove else button,
        none if kind == qt.QEvent.Type.MouseButtonRelease else button,
        modifiers,
    )
    qt.QApplication.sendEvent(viewport, event)


def _drag(tree: _Tree, item: qt.QTreeWidgetItem, dest: qt.QPoint) -> None:
    """中ボタンで指定した行をドラッグし、表示を更新してから離す。"""
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(item).center(),
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    tree.viewport().repaint()
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)


def test_tree_order_selected_ancestor_and_collapsed_child(tree: _Tree) -> None:
    """選択順によらず、親子の重複を除き、閉じた枝の選択も含める。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    hidden = closed.child(0)
    hidden.setSelected(True)
    opened.setSelected(True)
    opened.child(0).setSelected(True)
    _drag(tree, opened.child(0), tree.visualItemRect(empty).center())
    assert tree.moves == [
        TreeReorderRequest((first, opened, hidden), empty, 0)
    ]
    assert opened.isSelected() and opened.child(0).isSelected()
    assert not opened.child(1).isSelected()
    assert opened.isExpanded() and not closed.isExpanded()
    assert tree.currentItem() is first and first.isSelected()
    assert hidden.isSelected() and hidden.parent() is closed
    assert tree.topLevelItemCount() == 4 and empty.childCount() == 0


def test_unselected_child_moves_alone_without_selection_changes(
    tree: _Tree,
) -> None:
    """選択した親から外した子だけを閉じたグループへ移す要求を出す。"""
    opened, closed = tree.topLevelItem(2), tree.topLevelItem(3)
    tree.setCurrentItem(opened)
    child = opened.child(0)
    _drag(tree, child, tree.visualItemRect(closed).center())
    assert tree.moves == [TreeReorderRequest((child,), closed, 2)]
    assert tree.currentItem() is opened and tree.selectedItems() == [opened]
    assert not closed.isExpanded() and child.parent() is opened


def test_group_edges_leaf_halves_and_root_end(tree: _Tree) -> None:
    """子孫のある枝の前後、末端の前後、空白を除去後の添字で通知する。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    rect = tree.visualItemRect(opened)
    _drag(tree, first, rect.topLeft() + qt.QPoint(16, 1))
    _drag(tree, first, rect.bottomLeft() + qt.QPoint(16, -1))
    leaf = tree.visualItemRect(opened.child(0))
    _drag(tree, first, leaf.center() - qt.QPoint(0, 2))
    _drag(tree, first, leaf.center() + qt.QPoint(0, 2))
    closed.setExpanded(True)
    empty.setSelected(True)
    _drag(tree, first, tree.viewport().rect().bottomLeft() + qt.QPoint(20, -4))
    assert tree.moves == [
        TreeReorderRequest((first,), None, 1),
        TreeReorderRequest((first,), None, 2),
        TreeReorderRequest((first,), opened, 0),
        TreeReorderRequest((first,), opened, 1),
        TreeReorderRequest((first, empty), None, 2),
    ]


def test_no_cycle_no_op_disabled_and_minimum_distance(tree: _Tree) -> None:
    """禁止位置・無変更・無効行・微動を利用側の判定前に除外する。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    _drag(tree, opened, tree.visualItemRect(opened.child(1)).center())
    _drag(
        tree, opened, tree.visualItemRect(opened).center() + qt.QPoint(50, 0)
    )
    _drag(tree, first, tree.visualItemRect(empty).topLeft() + qt.QPoint(16, 1))
    _drag(tree, empty, tree.visualItemRect(empty).center() + qt.QPoint(1, 0))
    first.setDisabled(True)
    _drag(tree, first, tree.visualItemRect(closed).center())
    assert not tree.checks and not tree.moves


def test_cache_cursor_and_validation_on_release(tree: _Tree) -> None:
    """同じ行上の連続移動を一度だけ検証し、解放時の拒否を尊重する。"""
    first, closed = tree.topLevelItem(0), tree.topLevelItem(3)
    dest = tree.visualItemRect(closed).center()
    viewport = tree.viewport()
    cursor = qt.Qt.CursorShape
    viewport.setCursor(cursor.CrossCursor)
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(first).center(),
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    _mouse(tree, qt.QEvent.Type.MouseMove, dest + qt.QPoint(1, 0))
    assert viewport.cursor().shape() == cursor.ClosedHandCursor
    assert len(tree.checks) == 1
    tree.allowed = False
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert len(tree.checks) == 2 and not tree.moves
    assert viewport.cursor().shape() == cursor.CrossCursor

    # 開始時から無効な場合もカーソルを戻す
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(first).center(),
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    assert viewport.cursor().shape() == cursor.ForbiddenCursor
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert viewport.cursor().shape() == cursor.CrossCursor and not tree.moves


@pytest.mark.parametrize(
    "reason", ["escape", "outside", "clear", "remove", "close", "cancel"]
)
def test_cancellation(tree: _Tree, reason: str) -> None:
    """中断後に解放が届いても古い枝の要求を出さずカーソルを戻す。"""
    origin = tree.visualItemRect(tree.topLevelItem(0)).center()
    dest = tree.visualItemRect(tree.topLevelItem(3)).center()
    previous = tree.viewport().cursor().shape()
    _mouse(tree, qt.QEvent.Type.MouseButtonPress, origin)
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    assert len(tree.checks) == 1
    if reason == "escape":
        event = qt.QtGui.QKeyEvent(
            qt.QEvent.Type.KeyPress,
            qt.Qt.Key.Key_Escape,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(tree, event)
    elif reason == "outside":
        dest = qt.QPoint(-1, 100)
    elif reason == "clear":
        tree.clear()
    elif reason == "remove":
        tree.takeTopLevelItem(0)
    elif reason == "close":
        tree.close()
    else:
        tree.cancel_reorder()
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert tree.viewport().cursor().shape() == previous
    assert not tree.moves


def test_left_range_selection_and_shift_arrow(tree: _Tree) -> None:
    """左ドラッグで範囲を選び、Shiftで閉じた枝も一括展開する。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    left = qt.Qt.MouseButton.LeftButton
    target = tree.visualItemRect(opened).center()
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(first).center(),
        left,
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, target, left)
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, target, left)
    assert all(item.isSelected() for item in (first, empty, opened))
    rect = tree.visualItemRect(closed)
    arrow = qt.QPoint(rect.left() - tree.indentation() // 2, rect.center().y())
    for kind in (
        qt.QEvent.Type.MouseButtonPress,
        qt.QEvent.Type.MouseButtonRelease,
    ):
        _mouse(tree, kind, arrow, left, qt.Qt.KeyboardModifier.ShiftModifier)
    assert closed.isExpanded() and closed.child(1).isExpanded()
    assert not tree.moves
