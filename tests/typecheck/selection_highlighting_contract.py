# coding: utf-8
"""モデルパネルの照会、選択ハイライトの変更とメニュー追加の型を確認する。"""

from typing import assert_type

from bd_util.maya.ui import (
    add_selection_highlighting_menu,
    get_active_model_panel,
    get_model_panels,
    get_selection_highlighting,
    set_all_selection_highlighting,
    set_selection_highlighting,
)
from bd_util.ui import qt

assert_type(get_model_panels(), tuple[str, ...])
assert_type(get_active_model_panel(), str | None)
assert_type(get_selection_highlighting("modelPanel1"), bool)
assert_type(set_selection_highlighting("modelPanel1", False), None)
assert_type(set_all_selection_highlighting(True), None)
assert_type(add_selection_highlighting_menu(qt.QMenu()), None)
