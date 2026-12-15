# coding: utf-8
"""ツリーの公開名とQt標準APIの型を確認する。"""

from typing import assert_type

from bd_util.ui import TreeWidget, qt

widget = TreeWidget(qt.QWidget())
assert_type(widget, TreeWidget)
assert_type(widget.topLevelItemCount(), int)
assert_type(widget.selectedItems(), list[qt.QTreeWidgetItem])
assert_type(widget.itemExpanded, qt.QtCore.SignalInstance)
