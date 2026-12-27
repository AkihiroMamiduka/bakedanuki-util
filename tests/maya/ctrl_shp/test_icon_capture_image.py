# coding: utf-8
"""撮影時の背景差分、線幅、余白と削除後の描画検査を確認する。"""

from math import isclose

import numpy as np
import pytest

from bd_util.maya.ctrl_shp.icon_capture import _image

pytestmark = pytest.mark.maya


def test_icon_centers_foreground_with_transparent_padding_and_hole() -> None:
    """偏った位置の横長の枠を中央に収め、内側と外側の背景を透過する。"""
    background = np.full((128, 192, 3), 30, dtype=np.uint8)
    rgb = background.copy()
    # 最長辺を 108px にして、余白を含む 128px からちょうど半分に縮小する
    rgb[6:46, 82:190] = (220, 100, 60)
    rgb[14:38, 90:182] = background[14:38, 90:182]

    assert isclose(_image.draw_width(rgb, background), 5.8)
    image = _image.icon(rgb, background)
    assert image.width() == image.height() == 64
    assert image.hasAlphaChannel()
    assert image.pixelColor(5, 22).getRgb() == (220, 100, 60, 255)
    assert image.pixelColor(58, 41).getRgb() == (220, 100, 60, 255)
    for x, y in ((4, 22), (59, 41), (5, 21), (58, 42), (32, 32)):
        assert image.pixelColor(x, y).alpha() == 0


def test_draw_width_uses_the_longest_side_for_vertical_lines() -> None:
    """1色成分だけが異なる縦線でも長辺で線幅を決める。"""
    background = np.zeros((64, 32, 3), dtype=np.uint8)
    rgb = background.copy()
    rgb[2:29, 2, 1] = 1
    assert isclose(_image.draw_width(rgb, background), 1.45)


def test_invalid_capture_does_not_produce_an_icon() -> None:
    """未描画、画面端での欠け、撮影中のサイズ変更を検出する。"""
    background = np.zeros((32, 32, 3), dtype=np.uint8)
    with pytest.raises(RuntimeError, match="描画されていません"):
        _image.draw_width(background.copy(), background)
    with pytest.raises(RuntimeError, match="大きさ"):
        _image.icon(background[:-1], background)
    for x, y in ((1, 10), (30, 10), (10, 1), (10, 30)):
        rgb = background.copy()
        rgb[y, x] = 255
        with pytest.raises(RuntimeError, match="はみ出し"):
            _image.icon(rgb, background)


def test_background_check_detects_a_single_residual_pixel() -> None:
    """削除後に1画素でも残った場合は形状名とともに報告する。"""
    background = np.zeros((32, 32, 3), dtype=np.uint8)
    rgb = background.copy()
    _image.check_background(rgb, background, "Cube")
    rgb[5, 10, 0] = 1
    with pytest.raises(RuntimeError, match="Cube の削除後に描画"):
        _image.check_background(rgb, background, "Cube")
