# coding: utf-8
"""ツリーの公開名とQt標準APIの型を確認する。"""

from typing import assert_type

from bd_util.ui import (
    MiddleDragReorderTreeWidget,
    TreeReorderRequest,
    TreeWidget,
    qt,
)

widget = TreeWidget(qt.QWidget())
assert_type(widget, TreeWidget)
assert_type(widget.topLevelItemCount(), int)
assert_type(widget.selectedItems(), list[qt.QTreeWidgetItem])
assert_type(widget.itemExpanded, qt.QtCore.SignalInstance)

drag_tree = MiddleDragReorderTreeWidget(qt.QWidget())
item = qt.QTreeWidgetItem(drag_tree, ["item"])
request = TreeReorderRequest(items=(item,), parent=None, index=0)
assert_type(request.items, tuple[qt.QTreeWidgetItem, ...])
assert_type(request.parent, qt.QTreeWidgetItem | None)
assert_type(request.index, int)
assert_type(drag_tree.can_reorder(request), bool)
assert_type(drag_tree.can_drop_into(item), bool)
assert_type(drag_tree.cancel_reorder(), None)
assert_type(drag_tree.setAutoExpandBlinkCount(2), None)
assert_type(drag_tree.autoExpandBlinkCount(), int)
assert_type(drag_tree.setAutoExpandBlinkInterval(100), None)
assert_type(drag_tree.autoExpandBlinkInterval(), int)
assert_type(drag_tree.reorder_requested, qt.QtCore.SignalInstance)
