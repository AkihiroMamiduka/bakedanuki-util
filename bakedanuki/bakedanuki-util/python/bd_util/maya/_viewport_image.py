# coding: utf-8
"""Maya ビューから Qt と NumPy で共有できる画素を読み取る。"""

import ctypes
from typing import cast

from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui


def read_rgba(view: omui.M3dView) -> tuple[int, int, bytes]:
    """指定ビューだけを再描画し、幅・高さと左下原点の RGBA 画素を返す。"""
    view.refresh(False, True)
    image = om.MImage()
    view.readColorBuffer(image, True)
    width, height = cast(tuple[int, int], image.getSize())
    address = cast(int, image.pixels())
    if not address or min(width, height) <= 0:
        raise RuntimeError("ビューの描画結果を取得できません。")

    # MImage の破棄後も使えるように Maya のバッファからコピーする
    return width, height, ctypes.string_at(address, width * height * 4)
