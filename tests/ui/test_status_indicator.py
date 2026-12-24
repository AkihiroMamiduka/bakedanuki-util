# coding: utf-8
"""状態を示す円の描画、サイズと色の切り替えを検証する。"""

import pytest

from bd_util.ui import StatusIndicator, qt


def test_indicator_paint(qt_application: qt.QApplication) -> None:
    """枠のない円を描き、同じ部品で色と説明を切り替えられる。"""
    parent = qt.QWidget()
    try:
        indicator = StatusIndicator(parent)
        assert indicator.color == "#00A496" and indicator.diameter == 8
        assert indicator.focusPolicy() == qt.Qt.FocusPolicy.NoFocus
        parent.show()
        for color, text in (
            ("#00a496", "接続中"),
            ("#d65c5c", "未接続"),
            ("#d99a47", "混在"),
        ):
            indicator.setToolTip(text)
            indicator.set_color(color)
            qt_application.processEvents()
            assert indicator.toolTip() == text
            assert indicator.color == color.upper()
            image = indicator.grab().toImage()
            x, y = image.width() // 2, image.height() // 2
            assert image.pixelColor(x, y) == qt.QColor(color)
            assert image.pixelColor(0, 0) != qt.QColor(color)
    finally:
        parent.close()
        parent.deleteLater()


def test_indicator_size(qt_application: qt.QApplication) -> None:
    """広い入力行でも、指定した直径と同じ縦横寸法を保つ。"""
    parent = qt.QWidget()
    try:
        layout = qt.QHBoxLayout(parent)
        indicator = StatusIndicator(parent, color="red", diameter=12)
        layout.addWidget(indicator)
        parent.resize(160, 40)
        parent.show()
        assert indicator.color == "#FF0000"
        assert indicator.diameter == 12
        for diameter in (12, 7, 16):
            indicator.set_diameter(diameter)
            qt_application.processEvents()
            assert indicator.diameter == diameter
            assert indicator.size() == qt.QSize(diameter, diameter)
    finally:
        parent.close()
        parent.deleteLater()


def test_invalid_values(qt_application: qt.QApplication) -> None:
    """無効な色と直径を拒否し、変更前の状態を保つ。"""
    indicator = StatusIndicator()
    try:
        for color in ("", "not-a-color", "transparent"):
            with pytest.raises(ValueError):
                indicator.set_color(color)
        for diameter in (True, 0, -1):
            with pytest.raises(ValueError):
                indicator.set_diameter(diameter)
        assert indicator.color == "#00A496" and indicator.diameter == 8
    finally:
        indicator.deleteLater()
