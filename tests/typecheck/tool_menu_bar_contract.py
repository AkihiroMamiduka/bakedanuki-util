# coding: utf-8
"""各ツールから開発用アクションを登録する型を確認する。"""

from typing import assert_type

from bd_util.maya import ui
from bd_util.ui import qt


def open_editor() -> qt.QWidget:
    """ウィンドウを返す起動用関数も登録できる。"""
    return qt.QWidget()


def populate(menu: qt.QMenu) -> None:
    """ツール固有の右クリック項目を追加する。"""
    menu.addMenu("ツール設定")


bar = ui.ToolMenuBar(qt.QWidget())
bar.addMenu(qt.QMenu("設定", bar))
bar.context_menu_requested.connect(populate)
assert_type(bar.add_development_action("エディタ", open_editor), qt.QAction)
