# coding: utf-8
"""MayaのDraw Overrideで利用する色番号の照会と選択。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from typing import cast

from maya import cmds

from ...ui import qt
from .compact_control import maya_standard_control_height

__all__ = ["ColorIndexPalette", "color_index_rgb"]

_COUNT = 32
_COLUMNS = 8
_MOVES: dict[int, int] = {
    qt.Qt.Key.Key_Left: -1,
    qt.Qt.Key.Key_Right: 1,
    qt.Qt.Key.Key_Up: -_COLUMNS,
    qt.Qt.Key.Key_Down: _COLUMNS,
}


def _check_index(index: int) -> None:
    """負の添字や真偽値による別の色の指定を防ぐ。"""
    if type(index) is not int:
        raise TypeError("indexには整数を指定してください")
    if not 0 <= index < _COUNT:
        raise ValueError("indexには0～31を指定してください")


def color_index_rgb(index: int) -> tuple[float, float, float] | None:
    """Mayaの現在の色設定からDraw Overrideの色番号に対応するRGBを取得する。

    Args:
        index: `overrideColor`の色番号（0～31）。

    Returns:
        MayaのRGB値。色指定なしの0や、UIのない環境などで色を取得できない
        場合は`None`。

    Raises:
        TypeError: `index`が整数でない場合。
        ValueError: `index`が0～31の範囲外の場合。
    """
    _check_index(index)
    if index == 0:
        return None

    # Maya標準のレイヤーエディタと同じ1始まりの色番号で問い合わせる
    query = cast(Callable[..., Sequence[float] | None], cmds.colorIndex)
    try:
        rgb = query(index, query=True)
    except RuntimeError:
        return None
    if rgb is None or len(rgb) != 3:
        return None
    return rgb[0], rgb[1], rgb[2]


class _ColorButton(qt.QToolButton):
    """色見本と選択枠を描き、クリックは入力要求としてだけ通知する。"""

    def __init__(self, index: int, parent: ColorIndexPalette) -> None:
        """色番号を読み上げとツールチップの両方に設定する。"""
        super().__init__(parent)
        self._index = index
        self._color: qt.QColor | None = None
        label = f"インデックス {index}" if index else "0（色指定なし）"
        self.setAccessibleName(label)
        self.setToolTip(label)
        self.setCheckable(True)
        self.setFocusPolicy(qt.Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(
            qt.QSizePolicy.Policy.Ignored, qt.QSizePolicy.Policy.Fixed
        )
        self.setMinimumWidth(self.fontMetrics().horizontalAdvance("00") + 6)

    def refresh_color(self) -> None:
        """色を取得できなくても番号を選べるようにする。"""
        rgb = color_index_rgb(self._index)
        self._color = qt.QColor.fromRgbF(*rgb) if rgb is not None else None
        self.update()

    def nextCheckState(self) -> None:
        """操作が拒否された場合も、選択枠は呼び出し元が同期した実値を保つ。"""
        return

    def keyPressEvent(self, e: qt.QtGui.QKeyEvent) -> None:
        """矢印キーで候補を移動し、Enterでもマウスと同じ選択を要求する。"""
        if e.key() in (qt.Qt.Key.Key_Return, qt.Qt.Key.Key_Enter):
            self.click()
            return
        offset = _MOVES.get(e.key())
        owner = self.parentWidget()
        if offset is not None and isinstance(owner, ColorIndexPalette):
            target = self._index + offset
            if 0 <= target < _COUNT:
                owner.button(target).setFocus()
            return
        super().keyPressEvent(e)

    def paintEvent(self, arg__1: qt.QtGui.QPaintEvent) -> None:
        """黒や白の色見本でも現在色の枠を識別できるようにする。"""
        del arg__1
        painter = qt.QPainter(self)
        rect = self.rect()
        role = qt.QPalette.ColorRole
        if not self.isEnabled():
            painter.setOpacity(0.5)
        if self._color is not None:
            painter.fillRect(rect, self._color)
        else:
            painter.fillRect(rect, self.palette().color(role.Button))
            painter.setPen(self.palette().color(role.ButtonText))
            if self._index == 0:
                line = rect.adjusted(3, 3, -3, -3)
                painter.drawLine(line.bottomLeft(), line.topRight())
            else:
                painter.drawText(
                    rect, qt.Qt.AlignmentFlag.AlignCenter, str(self._index)
                )

        # 現在色は白黒の二重枠、キーボード操作中の候補は別の枠で示す
        frame = rect.adjusted(0, 0, -1, -1)
        if self.isChecked():
            painter.setPen(qt.QColor("black"))
            painter.drawRect(frame)
            frame.adjust(1, 1, -1, -1)
            painter.setPen(qt.QColor("white"))
            painter.drawRect(frame)
            frame.adjust(1, 1, -1, -1)
        if self.underMouse() or self.hasFocus():
            painter.setPen(self.palette().color(role.Highlight))
            painter.drawRect(frame)
        painter.end()


class ColorIndexPalette(qt.QWidget):
    """Mayaの色番号0～31を8列に並べて選択する。

    同じ番号の再選択も含め、明示操作時だけ`index_selected(int)`を送る。
    選択枠は`set_current_index()`で実際に反映された番号へ同期する。
    """

    index_selected = qt.Signal(int)

    def __init__(self, parent: qt.QWidget | None = None) -> None:
        """色指定なしの0を初期表示にし、横幅を親に合わせる。"""
        super().__init__(parent)
        self._current = 0
        self._buttons: list[_ColorButton] = []
        layout = qt.QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        height = maya_standard_control_height(self)
        for index in range(_COUNT):
            button = _ColorButton(index, self)
            button.setFixedHeight(height)
            button.clicked.connect(partial(self.index_selected.emit, index))
            layout.addWidget(button, *divmod(index, _COLUMNS))
            self._buttons.append(button)
        self._buttons[0].setChecked(True)

    def button(self, index: int) -> qt.QToolButton:
        """`index`（0～31）の色ボタンを返す。"""
        _check_index(index)
        return self._buttons[index]

    def current_index(self) -> int:
        """最後に同期した色番号を返す。"""
        return self._current

    def set_current_index(self, index: int) -> None:
        """`index`（0～31）の枠に切り替える。`index_selected`は送らない。"""
        _check_index(index)
        if self._current != index:
            self._buttons[self._current].setChecked(False)
            self._current = index
            self._buttons[index].setChecked(True)

    def refresh_colors(self) -> None:
        """選択枠を保ったままMayaの色設定を再取得する。"""
        for button in self._buttons:
            button.refresh_color()

    def showEvent(self, event: qt.QtGui.QShowEvent) -> None:
        """非表示中に変更されたMayaの色設定を表示時に読み直す。"""
        self.refresh_colors()
        super().showEvent(event)
