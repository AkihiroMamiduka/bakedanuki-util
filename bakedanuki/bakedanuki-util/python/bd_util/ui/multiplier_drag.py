# coding: utf-8
"""数値行での中ボタンドラッグを、開始時の値に対する倍率として通知する。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from sys import float_info
from typing import TypeVar, cast

from . import qt
from .binding.float._validation import require_float

__all__ = ["MultiplierDrag"]

_Key = TypeVar("_Key")
_SpinBox = qt.QSpinBox | qt.QDoubleSpinBox
_MIDDLE = qt.Qt.MouseButton.MiddleButton


@dataclass(frozen=True, slots=True)
class _Row:
    """同じ行の名前欄と数値欄を一つの操作元として扱う。"""

    key: object
    label: qt.QWidget
    spin: _SpinBox

    def available(self) -> bool:
        """行の入れ替えや、名前欄だけ有効な読み取り専用の行を除く。"""
        return (
            qt.isValid(self.label)
            and qt.isValid(self.spin)
            and self.label.isEnabled()
            and self.spin.isEnabled()
            and not self.spin.isReadOnly()
            and self.label.isVisible()
            and self.spin.isVisible()
        )


@dataclass(slots=True)
class _Drag:
    """現在の操作に限り、感度ごとの移動距離と倍率の制限を保持する。"""

    row: _Row
    last_x: int
    normal_dx: int = 0
    fine_dx: int = 0
    factor: float = 1.0
    minimum: float = float_info.min
    maximum: float = float_info.max


class _Indicator(qt.QLabel):
    """フォーカスやマウス入力を奪わずに倍率を示す。"""

    def __init__(self, parent: qt.QWidget) -> None:
        """ツールの表示領域を越えて移動できる小さなラベルを作る。"""
        super().__init__(parent)
        flags = qt.Qt.WindowType
        self.setWindowFlags(
            flags.ToolTip
            | flags.WindowDoesNotAcceptFocus
            | flags.WindowTransparentForInput
        )
        self.setAttribute(qt.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(qt.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setObjectName("bdMultiplierDragIndicator")
        self.setBackgroundRole(qt.QPalette.ColorRole.ToolTipBase)
        self.setForegroundRole(qt.QPalette.ColorRole.ToolTipText)
        self.setAutoFillBackground(True)
        self.setContentsMargins(6, 3, 6, 3)

    def display(self, point: qt.QPoint, factor: float) -> None:
        """画面端ではカーソルの反対側へ回し、小さな倍率も0と区別する。"""
        text = f"×{factor:.3f}" if 0.001 <= factor < 1e6 else f"×{factor:.3g}"
        if self.text() != text:
            self.setText(text)
            self.adjustSize()

        x, y = point.x() + 14, point.y() + 18
        screen = cast(
            qt.QtGui.QScreen | None, qt.QtGui.QGuiApplication.screenAt(point)
        )
        if screen is not None:
            area = screen.availableGeometry()
            if x + self.width() > area.right() + 1:
                x = max(area.left(), point.x() - self.width() - 14)
            if y + self.height() > area.bottom() + 1:
                y = max(area.top(), point.y() - self.height() - 18)
        self.move(x, y)
        if not self.isVisible():
            self.show()


class MultiplierDrag(qt.QObject):
    """登録した属性名・数値欄の中ボタンドラッグで正の倍率を通知する。

    `set_rows()` で行を登録するまで操作は無効。中ボタン押下時に `started`
    が行のキーを渡し、1倍からの変化ごとに `factor_changed` が開始時に対する
    倍率を渡す。解放時には `finished`、Esc や中断時には `cancelled` を
    いずれか一度だけ送る。移動がなければ倍率の通知はない。

    利用側は開始時に対象と実値を控え、更新のたびに元の値から計算する。
    値の書き込み、Undo の管理とキャンセル時の復元も利用側が行う。
    """

    started = qt.Signal(object)
    factor_changed = qt.Signal(float)
    finished = qt.Signal()
    cancelled = qt.Signal()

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
        super().__init__(parent)
        self._parent = parent
        self._normal = require_float(
            pixels_per_doubling, "pixels_per_doubling"
        )
        self._fine = require_float(
            fine_pixels_per_doubling, "fine_pixels_per_doubling"
        )
        if self._normal <= 0 or self._fine <= 0:
            raise ValueError("2倍にする距離には正の値を指定してください")
        self._rows: dict[qt.QWidget, _Row] = {}
        self._drag: _Drag | None = None
        self._indicator: _Indicator | None = None
        parent.destroyed.connect(self.cancel)

    @property
    def is_active(self) -> bool:
        """中ボタン押下から確定またはキャンセルまでの間だけ `True` を返す。"""
        return self._drag is not None

    def set_rows(
        self, rows: Mapping[_Key, tuple[qt.QWidget, _SpinBox]]
    ) -> None:
        """操作中ならキャンセルし、倍率入力を受け付ける行を入れ替える。

        Args:
            rows: 行のキーから名前欄と値欄の組への対応。値欄は内部の
                `QLineEdit` も監視する。空の辞書で全ての監視を解除する。

        Raises:
            ValueError: 親の範囲外、または重複したウィジェットを指定した場合。
        """
        targets: dict[qt.QWidget, _Row] = {}
        for key, (label, spin) in rows.items():
            row = _Row(key, label, spin)
            for widget in (label, spin, spin.lineEdit()):
                if not self._parent.isAncestorOf(widget) or widget in targets:
                    raise ValueError(
                        "親の配下で行ごとに異なる部品を指定してください"
                    )
                targets[widget] = row

        # 行を再利用した場合は、他のイベントフィルターとの順序を保つ
        self.cancel()
        for widget in self._rows.keys() - targets.keys():
            if qt.isValid(widget):
                widget.removeEventFilter(self)
        for widget in targets.keys() - self._rows.keys():
            widget.installEventFilter(self)
        self._rows = targets

    def set_factor_range(
        self, *, minimum: float | None = None, maximum: float | None = None
    ) -> None:
        """今回のドラッグだけに適用する共通倍率の範囲を指定する。

        `started` の受信時に各対象の許容範囲の共通部分を指定すると、
        カーソル付近の表示と `factor_changed` の通知を同じ範囲に制限する。

        Args:
            minimum: 1 以下の正の下限。`None` で指定を解除する。
            maximum: 1 以上の上限。`None` で指定を解除する。

        Raises:
            RuntimeError: ドラッグ中でない場合。
            TypeError: 数値以外を指定した場合。
            ValueError: 範囲が有限の正数でないか、1を含まない場合。
        """
        drag = self._drag
        if drag is None:
            raise RuntimeError("倍率の範囲はドラッグ開始時に指定してください")
        low = (
            float_info.min
            if minimum is None
            else require_float(minimum, "minimum")
        )
        high = (
            float_info.max
            if maximum is None
            else require_float(maximum, "maximum")
        )
        if not 0 < low <= 1 <= high:
            raise ValueError("1を含む正の倍率の範囲を指定してください")
        drag.minimum, drag.maximum = low, high

    def cancel(self) -> None:
        """操作中なら監視と表示を終了し、`cancelled` で復元を要求する。"""
        self._end(cancel=True)

    def _end(self, *, cancel: bool) -> None:
        """終了の通知先で行を差し替えても二重に終了しないよう先に解放する。"""
        if self._drag is None:
            return
        self._drag = None
        application = qt.QApplication.instance()
        if application is not None:
            application.removeEventFilter(self)
        if self._indicator is not None and qt.isValid(self._indicator):
            self._indicator.hide()
        if cancel:
            self.cancelled.emit()
        else:
            self.finished.emit()

    def _begin(self, widget: qt.QWidget, point: qt.QPoint) -> None:
        """入力中の文字を先に確定し、同じ行が残っている場合だけ開始する。"""
        row = self._rows[widget]
        if not row.available():
            return
        row.label.setFocus(qt.Qt.FocusReason.MouseFocusReason)
        if (
            not qt.isValid(self)
            or self._rows.get(widget) is not row
            or not row.available()
        ):
            return

        # 操作中だけ、押下元の外での解放や他の部品に届く Esc も監視する
        application = qt.QApplication.instance()
        if application is None:
            return
        if self._indicator is None:
            self._indicator = _Indicator(self._parent)
            self.destroyed.connect(self._indicator.deleteLater)
        drag = _Drag(row, point.x())
        self._drag = drag
        application.installEventFilter(self)
        self.started.emit(row.key)
        if self._drag is drag:
            self._indicator.display(point, drag.factor)

    def _update(self, drag: _Drag, event: qt.QtGui.QMouseEvent) -> None:
        """途中で Shift を切り替えても、新たな移動分だけ感度を変える。"""
        point = event.globalPosition().toPoint()
        dx = point.x() - drag.last_x
        drag.last_x = point.x()
        if event.modifiers() & qt.Qt.KeyboardModifier.ShiftModifier:
            drag.fine_dx += dx
        else:
            drag.normal_dx += dx

        # 増分を倍率に掛け続けず、元の位置で正確に1倍へ戻せるようにする
        exponent = drag.normal_dx / self._normal + drag.fine_dx / self._fine
        if exponent >= float_info.max_exp:
            factor = drag.maximum
        else:
            factor = max(drag.minimum, min(drag.maximum, 2.0**exponent))
        if self._indicator is not None:
            self._indicator.display(point, factor)
        if factor != drag.factor:
            drag.factor = factor
            self.factor_changed.emit(factor)

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """登録部品の中押下から解放までを扱い、通常の左ドラッグは維持する。"""
        kind = event.type()
        types = qt.QEvent.Type
        drag = self._drag
        if drag is None:
            if (
                kind in (types.MouseButtonPress, types.MouseButtonDblClick)
                and isinstance(event, qt.QtGui.QMouseEvent)
                and event.button() == _MIDDLE
                and event.buttons() == _MIDDLE
                and isinstance(watched, qt.QWidget)
                and watched in self._rows
            ):
                event.accept()
                self._begin(watched, event.globalPosition().toPoint())
                return True
            return False

        if isinstance(event, qt.QtGui.QMouseEvent):
            if kind == types.MouseMove:
                if not event.buttons() & _MIDDLE:
                    self.cancel()
                    return False
                event.accept()
                self._update(drag, event)
                return True
            if kind == types.MouseButtonRelease and event.button() == _MIDDLE:
                # 解放時の座標も含め、最後の更新で中断された場合は確定しない
                event.accept()
                self._update(drag, event)
                if self._drag is drag:
                    self._end(cancel=False)
                return True
            if kind == types.MouseButtonPress:
                self.cancel()
        elif isinstance(event, qt.QtGui.QKeyEvent):
            if (
                kind in (types.ShortcutOverride, types.KeyPress)
                and event.key() == qt.Qt.Key.Key_Escape
            ):
                event.accept()
                if kind == types.KeyPress:
                    self.cancel()
                return True
        elif kind in (types.Wheel, types.ToolTip):
            return True
        elif kind == types.ApplicationDeactivate or (
            watched is self and kind == types.DeferredDelete
        ):
            self.cancel()
        elif kind in (
            types.WindowDeactivate,
            types.UngrabMouse,
            types.Hide,
            types.Close,
            types.DeferredDelete,
            types.EnabledChange,
            types.ReadOnlyChange,
        ) and isinstance(watched, qt.QWidget):
            # 表示ラベルや無関係な行の開閉で編集を中断しない
            row = drag.row
            if (
                self._rows.get(watched) is row
                or watched.isAncestorOf(row.spin)
                or watched.isAncestorOf(row.label)
            ) and (
                kind not in (types.EnabledChange, types.ReadOnlyChange)
                or not row.available()
            ):
                self.cancel()
        return False
