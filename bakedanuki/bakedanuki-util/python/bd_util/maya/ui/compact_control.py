# coding: utf-8
"""単行入力の基準高を Maya の UI 表示倍率へ換算する。"""

from maya import OpenMayaUI as omui

from ...ui import STANDARD_CONTROL_HEIGHT, qt, standard_control_height

__all__ = ["maya_standard_control_height"]


def maya_standard_control_height(widget: qt.QWidget) -> int:
    """Maya の表示倍率とフォントを反映した、単行部品の高さを返す。"""
    scaled_height = int(omui.MQtUtil.dpiScale(STANDARD_CONTROL_HEIGHT))
    return standard_control_height(widget, base_height=scaled_height)
