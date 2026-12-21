# coding: utf-8
"""属性編集エリアと単行ウィジェットの共通寸法とスタイルを確認する。"""

import pytest

from bd_util.ui import (
    STANDARD_ATTRIBUTE_EDITOR_WIDTH,
    STANDARD_CONTROL_HEIGHT,
    apply_standard_control_style,
    qt,
    standard_control_height,
)


def test_standard_attribute_editor_width() -> None:
    """属性編集エリアの固定幅と最小幅に共用する論理px数を確認する。"""
    assert STANDARD_ATTRIBUTE_EDITOR_WIDTH == 340


def test_standard_control_height_respects_base_height_and_font(
    qt_application: qt.QApplication,
) -> None:
    """既定の基準高、指定した基準高、文字に必要な高さを確認する。"""
    control = qt.QLineEdit()
    font = control.font()
    font.setPixelSize(10)
    control.setFont(font)
    assert STANDARD_CONTROL_HEIGHT == 16
    assert standard_control_height(control) == 16
    assert standard_control_height(control, base_height=24) == 24

    font.setPixelSize(32)
    control.setFont(font)
    assert (
        standard_control_height(control) == control.fontMetrics().height() + 1
    )
    apply_standard_control_style(control)
    assert control.minimumHeight() == control.maximumHeight()
    assert control.minimumHeight() == standard_control_height(control)


def test_standard_control_style_applies_to_single_line_inputs(
    qt_application: qt.QApplication,
) -> None:
    """共通スタイルを入力欄の種類に合わせ、他の部品のスタイルを保持する。"""
    for control, selector in (
        (qt.QDoubleSpinBox(), "QAbstractSpinBox"),
        (qt.QComboBox(), "QComboBox"),
        (qt.QLineEdit(), "QLineEdit"),
    ):
        apply_standard_control_style(control, height=24)
        assert control.minimumHeight() == control.maximumHeight() == 24
        assert f"{selector}:focus" in control.styleSheet()

    button = qt.QToolButton()
    original_style = "QToolButton { margin: 0; }"
    button.setStyleSheet(original_style)
    apply_standard_control_style(button, height=24)
    assert button.minimumHeight() == button.maximumHeight() == 24
    assert button.styleSheet() == original_style


def test_maya_standard_control_height_uses_maya_scaling(
    qt_application: qt.QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mayaの表示倍率から得た寸法をフォント補正と組み合わせる。"""
    from maya import OpenMayaUI

    from bd_util.maya.ui import maya_standard_control_height

    def scale_size(base_height: int) -> int:
        """Mayaの150%表示で返る基準高を再現する。"""
        assert base_height == STANDARD_CONTROL_HEIGHT
        return 24

    monkeypatch.setattr(OpenMayaUI.MQtUtil, "dpiScale", scale_size)
    control = qt.QLineEdit()
    font = control.font()
    font.setPixelSize(10)
    control.setFont(font)
    assert maya_standard_control_height(control) == 24

    font.setPixelSize(32)
    control.setFont(font)
    assert maya_standard_control_height(control) == (
        control.fontMetrics().height() + 1
    )
