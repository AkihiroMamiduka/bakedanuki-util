# coding: utf-8
"""属性編集エリアの標準幅と、1行の入力部品の基準高・余白を定める。"""

from typing import Final

from . import qt

__all__ = [
    "STANDARD_ATTRIBUTE_EDITOR_WIDTH",
    "STANDARD_CONTROL_HEIGHT",
    "apply_standard_control_style",
    "standard_control_height",
]

STANDARD_ATTRIBUTE_EDITOR_WIDTH: Final = 340
"""属性編集エリア全体の固定幅または最小幅に使う標準幅（論理px）。"""

STANDARD_CONTROL_HEIGHT: Final = 16
"""表示倍率100%で使う1行入力の基準高（論理px）。"""

_LINE_EDIT_STYLE = """
QLineEdit {
    border: none;
    border-bottom: 1px solid palette(window);
    padding: 0px 2px;
    background-color: palette(base);
}
QLineEdit:focus {
    border-left: 1px solid palette(highlight);
    padding-left: 1px;
}
"""

_SPIN_BOX_STYLE = """
QAbstractSpinBox {
    border: none;
    border-bottom: 1px solid palette(window);
    padding: 0px 2px;
    background-color: palette(base);
}
QAbstractSpinBox:focus {
    border-left: 1px solid palette(highlight);
    padding-left: 1px;
}
QAbstractSpinBox QLineEdit {
    border: none;
    padding: 0;
    background: transparent;
}
QAbstractSpinBox::up-arrow, QAbstractSpinBox::down-arrow {
    width: 7px;
    height: 5px;
}
"""

_COMBO_BOX_STYLE = """
QComboBox {
    border: none;
    border-bottom: 1px solid palette(window);
    padding: 0px 2px;
    background-color: palette(button);
}
QComboBox:focus {
    border-left: 1px solid palette(highlight);
    padding-left: 1px;
}
"""


def standard_control_height(
    widget: qt.QWidget, *, base_height: int = STANDARD_CONTROL_HEIGHT
) -> int:
    """基準高と、`widget` の文字が収まる高さのうち大きい方を返す。

    Args:
        widget: 現在のフォントを参照する入力部品またはその親。
        base_height: 表示倍率を反映した基準高（論理px）。既定値は16。

    Returns:
        フォントの高さに下端の1pxを足した値以上の高さ（論理px）。
    """
    return max(base_height, widget.fontMetrics().height() + 1)


def apply_standard_control_style(
    widget: qt.QWidget, *, height: int | None = None
) -> None:
    """指定した部品に、1行入力の高さと上下の余白を設定する。

    スピンボックス、コンボボックス、1行テキスト入力のローカルな
    `styleSheet` を差し替える。他の部品には高さだけを設定する。

    Args:
        widget: 行の高さを揃える部品。
        height: 設定する高さ（論理px）。`None` はフォントと16pxの基準を
            使い、値を指定するとその高さに揃える。
    """
    if isinstance(widget, qt.QtWidgets.QAbstractSpinBox):
        widget.setStyleSheet(_SPIN_BOX_STYLE)
    elif isinstance(widget, qt.QtWidgets.QComboBox):
        widget.setStyleSheet(_COMBO_BOX_STYLE)
    elif isinstance(widget, qt.QLineEdit):
        widget.setStyleSheet(_LINE_EDIT_STYLE)
    widget.setFixedHeight(
        standard_control_height(widget) if height is None else height
    )
