# coding: utf-8
"""VP2 の撮影画像と背景の差から透過アイコンを作る。"""

from __future__ import annotations

import ctypes
from typing import Final, TypeAlias, cast

import numpy as np
from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui
from numpy.typing import NDArray

from ....ui import qt

__all__ = [
    "RGB",
    "SIZE",
    "PADDING",
    "capture",
    "draw_width",
    "icon",
    "check_background",
]

RGB: TypeAlias = NDArray[np.uint8]
SIZE: Final = 64
PADDING: Final = 5


def capture(view: omui.M3dView) -> RGB:
    """指定ビューを再描画し、左上原点の RGB 配列を取得する。"""
    view.refresh(False, True)
    image = om.MImage()
    view.readColorBuffer(image, True)
    w, h = cast(tuple[int, int], image.getSize())
    address = cast(int, image.pixels())
    if not address or min(w, h) < 256:
        raise RuntimeError(f"撮影領域が不足しています。{w}x{h}")

    # MImage の破棄前に画素をコピーし、上下を反転してアルファを除く
    data = ctypes.string_at(address, w * h * 4)
    return np.frombuffer(data, dtype=np.uint8).reshape(h, w, 4)[::-1, :, :3]


def _crop(rgb: RGB, background: RGB) -> NDArray[np.uint8]:
    """背景と異なる領域を切り出し、背景だけを透明にする。"""
    if rgb.shape != background.shape:
        raise RuntimeError("撮影中にビューの大きさが変わりました。")
    mask = np.any(rgb != background, axis=2)
    # 各方向で背景と異なる最初と最後の位置を調べる
    x = np.flatnonzero(mask.any(axis=0))
    if not x.size:
        raise RuntimeError("描画されていません。")
    y = np.flatnonzero(mask.any(axis=1))
    left, top = int(x[0]), int(y[0])
    right, bottom = int(x[-1]) + 1, int(y[-1]) + 1
    if min(left, top, mask.shape[1] - right, mask.shape[0] - bottom) < 2:
        raise RuntimeError("形状が画面からはみ出しています。")

    region = np.s_[top:bottom, left:right]
    return np.dstack((rgb[region], mask[region].astype(np.uint8) * 255))


def draw_width(rgb: RGB, background: RGB) -> float:
    """実測した最長辺から、32px 表示での線幅を揃える値を求める。"""
    measure = _crop(rgb, background)
    return max(measure.shape[:2]) * 1.45 / ((SIZE - 2 * PADDING) / 2)


def icon(rgb: RGB, background: RGB) -> qt.QImage:
    """本体を中央に収めた透過アイコンを配布サイズに縮小する。"""
    pixels = _crop(rgb, background)
    h, w = pixels.shape[:2]
    # 縮小前に余白を含めて正方形にし、線の端の被覆率を保つ
    side = round(max(w, h) * SIZE / (SIZE - 2 * PADDING))
    x, y = (side - w) // 2, (side - h) // 2
    square = np.zeros((side, side, 4), dtype=np.uint8)
    square[y : y + h, x : x + w] = pixels
    image = qt.QImage(
        square.tobytes(),
        side,
        side,
        side * 4,
        qt.QImage.Format.Format_RGBA8888,
    )
    return image.scaled(
        SIZE,
        SIZE,
        qt.Qt.AspectRatioMode.IgnoreAspectRatio,
        qt.Qt.TransformationMode.SmoothTransformation,
    )


def check_background(rgb: RGB, background: RGB, name: str) -> None:
    """本体の削除後に残像があれば、対象の形状名を添えて知らせる。"""
    if not np.array_equal(rgb, background):
        raise RuntimeError(f"{name} の削除後に描画が残っています。")
