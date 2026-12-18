# coding: utf-8
"""Mayaの色番号とパレットの表示、入力、同期を検証する。"""

from collections.abc import Iterator

import pytest
from maya import cmds

from bd_util.maya.ui import ColorIndexPalette, color_index_rgb
from bd_util.ui import qt


@pytest.fixture
def palette(
    qt_application: qt.QApplication, maya_standalone: None
) -> Iterator[ColorIndexPalette]:
    """パレットをテストごとに作り、終了時に子ボタンごと破棄する。"""
    widget = ColorIndexPalette()
    try:
        yield widget
    finally:
        widget.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_palette_refresh_uses_maya_indices(palette, monkeypatch):
    """0は色指定なし、1～31はMayaの現在の配色を表示する。"""
    indices = []
    rgb = [0.0, 0.0, 1.0]

    def read(index, *, query):
        """Mayaの色設定の変更を模擬する。"""
        assert query is True
        indices.append(index)
        return rgb

    monkeypatch.setattr(cmds, "colorIndex", read)
    assert color_index_rgb(0) is None
    palette.resize(250, 100)
    palette.show()
    assert indices == list(range(1, 32))
    assert color_index_rgb(6) == tuple(rgb)
    button = palette.button(6)
    assert button.grab().toImage().pixelColor(
        button.rect().center()
    ) == qt.QColor("blue")
    assert palette.button(7).y() == button.y() < palette.button(8).y()
    assert palette.button(0).x() == palette.button(8).x()
    assert palette.button(31).y() == palette.button(24).y()
    assert "31" in palette.button(31).toolTip()

    # 色の再取得は選択番号や編集先を変えない
    indices.clear()
    palette.set_current_index(6)
    requests = []
    palette.index_selected.connect(requests.append)
    rgb[:] = [1.0, 0.0, 0.0]
    palette.refresh_colors()
    assert indices == list(range(1, 32))
    assert button.grab().toImage().pixelColor(
        button.rect().center()
    ) == qt.QColor("red")
    assert requests == [] and button.isChecked()


def test_palette_requests_are_distinct_from_sync(palette):
    """再選択は通知し、入力が拒否された場合は現在色を変えない。"""
    requests = []
    palette.index_selected.connect(requests.append)
    assert palette.current_index() == 0 and palette.button(0).isChecked()
    palette.set_current_index(15)
    assert requests == [] and not palette.button(0).isChecked()
    palette.button(15).click()
    palette.button(31).click()
    assert requests == [15, 31]
    assert palette.current_index() == 15 and palette.button(15).isChecked()
    assert not palette.button(31).isChecked()

    # 編集成功時の同期がクリック通知から再入しても追加通知しない
    palette.index_selected.connect(palette.set_current_index)
    palette.button(0).click()
    assert requests == [15, 31, 0]
    assert palette.current_index() == 0 and palette.button(0).isChecked()


def test_palette_keyboard_without_rgb(palette, monkeypatch):
    """色の取得ができなくても矢印で候補を移動し、明示的に選択できる。"""
    monkeypatch.setattr(cmds, "colorIndex", lambda *args, **kwargs: None)
    palette.show()
    palette.activateWindow()
    palette.button(1).setFocus()
    qt.QApplication.processEvents()
    requests = []
    palette.index_selected.connect(requests.append)

    def press(button, key):
        """ボタンにキーの押下と解放を送る。"""
        for kind in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
            qt.QApplication.sendEvent(
                button,
                qt.QtGui.QKeyEvent(
                    kind, key, qt.Qt.KeyboardModifier.NoModifier
                ),
            )

    press(palette.button(1), qt.Qt.Key.Key_Down)
    assert palette.focusWidget() is palette.button(9)
    assert requests == []
    press(palette.button(9), qt.Qt.Key.Key_Return)
    press(palette.button(9), qt.Qt.Key.Key_Space)
    assert requests == [9, 9]


@pytest.mark.parametrize(
    "index, error", [(-1, ValueError), (32, ValueError), (True, TypeError)]
)
def test_palette_rejects_invalid_index(palette, index, error):
    """色照会、ボタン参照、表示同期に同じ範囲を使う。"""
    for operation in (
        color_index_rgb,
        palette.button,
        palette.set_current_index,
    ):
        with pytest.raises(error):
            operation(index)
    assert palette.current_index() == 0
