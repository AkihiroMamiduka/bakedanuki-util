# coding: utf-8
"""整数・小数の値欄で演算入力を受け取り、確定した演算を利用側へ渡す。"""

from __future__ import annotations

import re
from collections.abc import Callable
from math import isfinite
from typing import TypeAlias

from ...py.arithmetic import ArithmeticOperator, is_arithmetic_operator
from .. import qt

__all__ = ["ArithmeticHandler", "ArithmeticValidator"]

ArithmeticHandler: TypeAlias = Callable[
    [ArithmeticOperator, int | float], None
]
_SpinBox: TypeAlias = qt.QSpinBox | qt.QDoubleSpinBox

_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


def _is_draft(text: str) -> bool:
    """演算の途中や未対応の式を、通常の符号付き数値と区別する。"""
    # 先頭の符号は下限が 0 でも保留し、後続の `=` を受け付ける
    if text in ("+", "-"):
        return True
    # `1+2` の記号だけが Qt に拒否されて `12` と確定するのを防ぐ
    return (
        any(c in text for c in "=*/()") or "+" in text[1:] or "-" in text[1:]
    )


def _parse(
    text: str, integer: bool
) -> tuple[ArithmeticOperator, int | float] | None:
    """演算子1つと有限の数値だけを採用し、整数欄でも小数の倍率を許す。"""
    operator, number = text[:2], text[2:].strip()
    if not is_arithmetic_operator(operator) or not _NUMBER.fullmatch(number):
        return None
    try:
        if integer and operator in ("+=", "-="):
            return operator, int(number)
        operand = float(number)
    except ValueError:
        return None
    if not isfinite(operand) or (operator == "/=" and operand == 0):
        return None
    return operator, operand


class ArithmeticValidator(qt.QValidator):
    """演算の下書きだけを保留し、通常の入力は元の数値検証へ渡す。"""

    def __init__(
        self,
        spin_box: _SpinBox,
        apply_standard: ArithmeticHandler,
        restore: Callable[[], None],
    ) -> None:
        """入力欄と同じ寿命で、Qt が数値を確定する前の操作を監視する。"""
        super().__init__(spin_box)
        self._spin_box = spin_box
        self._apply_standard = apply_standard
        self._handler: ArithmeticHandler | None = None
        self._standard_enabled = False
        self.enabled = False
        self._restore = restore
        self._original = spin_box.lineEdit().validator()

    def set_enabled(self, enabled: bool) -> None:
        """標準入力を切り替え、委譲先を残したまま演算全体を停止・再開する。"""
        if type(enabled) is not bool:
            raise TypeError("enabledにはboolを指定してください")
        self._standard_enabled = enabled
        self._activate(enabled)

    def set_handler(self, handler: ArithmeticHandler | None) -> None:
        """独自処理の登録時は自動で有効にし、解除時は標準入力の設定に戻す。"""
        if handler is not None and not callable(handler):
            raise TypeError(
                "handlerには呼出し可能な関数またはNoneを指定してください"
            )
        if self.enabled and self._handler is not handler:
            self.discard()
        self._handler = handler
        self._activate(handler is not None or self._standard_enabled)

    def _activate(self, enabled: bool) -> None:
        """有効な間だけ演算の下書きを受け付ける。"""
        if self.enabled == enabled:
            return
        box = self._spin_box
        self.enabled = enabled
        if enabled:
            box.lineEdit().setValidator(self)
            box.installEventFilter(self)
        else:
            box.removeEventFilter(self)
            box.lineEdit().setValidator(self._original)
            self.discard()

    def discard(self) -> None:
        """絶対値の通常入力には触れず、演算の下書きだけを取り消す。"""
        if _is_draft(self._spin_box.cleanText()):
            self._restore()

    def validate(self, arg__1: str, arg__2: int) -> object:
        """不正な式の一部だけが入力されないよう、確定まで全文を残す。"""
        box = self._spin_box
        text = arg__1.removeprefix(box.prefix()).removesuffix(box.suffix())
        if _is_draft(text.strip()):
            return qt.QValidator.State.Intermediate, arg__1, arg__2
        return self._original.validate(arg__1, arg__2)

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """Enter・フォーカス移動で一度だけ通知し、Esc では入力を取り消す。"""
        box = self._spin_box
        kind = event.type()
        if kind == qt.QEvent.Type.FocusOut:
            commit = True
        elif kind in (
            qt.QEvent.Type.ShortcutOverride,
            qt.QEvent.Type.KeyPress,
        ) and isinstance(event, qt.QtGui.QKeyEvent):
            commit = event.key() in (qt.Qt.Key.Key_Return, qt.Qt.Key.Key_Enter)
            if not commit and event.key() != qt.Qt.Key.Key_Escape:
                return False
        else:
            return False

        text = box.cleanText()
        if not _is_draft(text):
            return False
        if kind == qt.QEvent.Type.ShortcutOverride:
            event.accept()
            return True

        # Qt の補正による値変更と、通知中のフォーカス移動による再適用を防ぐ
        self._restore()
        if not commit:
            event.accept()
            return True
        if box.isEnabled() and not box.isReadOnly():
            text = text.replace(box.locale().decimalPoint(), ".")
            request = _parse(text, isinstance(box, qt.QSpinBox))
            if request is not None:
                handler = self._handler
                if handler is None:
                    self._apply_standard(*request)
                else:
                    handler(*request)

        # 通常の確定通知と Enter の受理は元の SpinBox に任せる
        return not qt.isValid(box)
