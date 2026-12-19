# coding: utf-8
"""数値行での中ボタンドラッグを、開始時の値に対する倍率として通知する。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypeVar

from . import qt
from ._drag import DragController

__all__ = ["MultiplierDrag"]

_Key = TypeVar("_Key")
_SpinBox = qt.QSpinBox | qt.QDoubleSpinBox


class MultiplierDrag(DragController):
    """登録した属性名・数値欄の中ボタンドラッグで正の倍率を通知する。

    `set_rows()` で行を登録するまで操作は無効。中ボタン押下時に `started`
    が行のキーを渡し、1倍からの変化ごとに `factor_changed` が開始時に対する
    倍率を渡す。解放時には `finished`、Esc や中断時には `cancelled` を
    いずれか一度だけ送る。移動がなければ倍率の通知はない。

    利用側は開始時に対象と実値を控え、更新のたびに元の値から計算する。
    値の書き込み、Undo の管理とキャンセル時の復元も利用側が行う。
    """

    started = qt.Signal(object)

    def __init__(
        self,
        parent: qt.QWidget,
        *,
        pixels_per_doubling: float = 150.0,
        fine_pixels_per_doubling: float = 1500.0,
    ) -> None:
        """操作を受け付ける範囲と、右へ動かして2倍にする距離を設定する。

        Args:
            parent: 登録する行を含むウィジェット。
            pixels_per_doubling: 通常時の距離。正の論理ピクセル数で指定する。
            fine_pixels_per_doubling: Shift 押下中の距離。同じ単位で指定する。

        Raises:
            TypeError: 感度に数値以外を指定した場合。
            ValueError: 距離が有限の正数でない場合。
        """
        super().__init__(
            parent,
            pixels_per_doubling=pixels_per_doubling,
            fine_pixels_per_doubling=fine_pixels_per_doubling,
            indicator_name="bdMultiplierDragIndicator",
        )

    def set_rows(
        self, rows: Mapping[_Key, tuple[qt.QWidget, _SpinBox]]
    ) -> None:
        """操作中ならキャンセルし、倍率入力を受け付ける行を入れ替える。

        Args:
            rows: 行のキーから名前欄と値欄の組への対応。値欄は内部の
                `QLineEdit` も監視する。空の辞書で全ての監視を解除する。

        Raises:
            TypeError: 数値以外の値欄を指定した場合。
            ValueError: 親の範囲外、または重複したウィジェットを指定した場合。
        """
        self._register(rows, include_spin=True)

    def _start_multiplier(self, key: object) -> None:
        """従来の倍率編集の通知形式で操作元を渡す。"""
        self.started.emit(key)
