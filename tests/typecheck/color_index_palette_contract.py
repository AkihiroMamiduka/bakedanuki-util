# coding: utf-8
"""Draw Overrideの色番号照会とパレットの型・補完を固定する。"""

from typing import assert_type

from bd_util.maya.ui import ColorIndexPalette, color_index_rgb
from bd_util.ui import qt

palette = ColorIndexPalette(qt.QWidget())
assert_type(palette.index_selected, qt.QtCore.SignalInstance)
assert_type(palette.button(31), qt.QToolButton)
assert_type(palette.current_index(), int)
assert_type(palette.set_current_index(1), None)
assert_type(palette.refresh_colors(), None)
assert_type(color_index_rgb(1), tuple[float, float, float] | None)
