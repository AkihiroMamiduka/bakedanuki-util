# coding: utf-8
"""モデルパネルの作成、切り替え、画像取得の公開型を確認する。"""

from typing import assert_type

from bd_util.maya.ui import ModelEditorWidget
from bd_util.ui import qt

view = ModelEditorWidget(
    qt.QWidget(),
    camera="persp",
    grid=False,
    heads_up_display=False,
    selection_highlighting=False,
)
assert_type(view.panel, str)
assert_type(view.camera, str)
assert_type(view.set_camera("side"), None)
assert_type(view.set_objects("pCube1", "pSphere1"), None)
assert_type(view.set_objects(), None)
assert_type(view.set_display(grid=True, heads_up_display=True), None)
assert_type(view.set_display(selection_highlighting=True), None)
assert_type(view.capture(), qt.QImage)
assert_type(view.dispose(), None)
assert_type(view.is_disposed, bool)
