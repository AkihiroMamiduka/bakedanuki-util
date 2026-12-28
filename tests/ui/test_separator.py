# coding: utf-8
"""共通の仕切り線の向き、外観と親への追従を検証する。"""

import pytest

from bd_util.ui import HorizontalSeparator, VerticalSeparator, qt


@pytest.mark.parametrize(
    ("separator", "shape"),
    (
        (HorizontalSeparator, qt.QFrame.Shape.HLine),
        (VerticalSeparator, qt.QFrame.Shape.VLine),
    ),
)
def test_separator_matches_standard_frame(
    qt_application: qt.QApplication,
    separator: type[HorizontalSeparator] | type[VerticalSeparator],
    shape: qt.QFrame.Shape,
) -> None:
    """標準の線と同じ外観を保ち、親の表示切り替えに追従する。"""
    parent = qt.QWidget()
    try:
        standard = qt.QFrame(parent)
        standard.setFrameShape(shape)
        line = separator(parent)
        assert line.parentWidget() is parent
        assert line.frameShape() == shape
        assert line.frameShadow() == standard.frameShadow()
        assert line.palette() == standard.palette()
        assert line.sizeHint() == standard.sizeHint()
        assert line.sizePolicy() == standard.sizePolicy()

        layout = qt.QVBoxLayout(parent)
        other = separator()
        layout.addWidget(other)
        assert other.parentWidget() is parent
        parent.show()
        assert line.isVisible() and other.isVisible()
        parent.hide()
        assert not line.isVisible() and not other.isVisible()
    finally:
        parent.deleteLater()
