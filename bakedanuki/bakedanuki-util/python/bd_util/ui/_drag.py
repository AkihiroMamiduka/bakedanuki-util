# coding: utf-8
"""属性名と入力欄のドラッグの方向判定、および値編集の監視・計算・表示。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from sys import float_info
from typing import Literal, TypeAlias, TypeVar, cast

from . import qt
from .binding.float._validation import require_float

__all__ = [
    "DragAxis",
    "DragAxisLock",
    "DragController",
    "DragDirection",
    "DragState",
    "ValueDragField",
    "ValueDragMode",
    "positive_distance",
]

_Key = TypeVar("_Key")
_SPINS = (qt.QSpinBox, qt.QDoubleSpinBox)
DragAxis: TypeAlias = Literal["horizontal", "vertical"]
ValueDragField: TypeAlias = (
    qt.QSpinBox | qt.QDoubleSpinBox | qt.QCheckBox | qt.QtWidgets.QComboBox
)
ValueDragMode: TypeAlias = Literal["step", "bool", "enum", "multiply"]
_MIDDLE = qt.Qt.MouseButton.MiddleButton


def positive_distance(value: float, name: str) -> float:
    """操作の判定と感度には有限の正数だけを使う。"""
    number = require_float(value, name)
    if number <= 0:
        raise ValueError(f"{name}には正の値を指定してください")
    return number


class DragDirection:
    """押下からの距離と縦横比で、属性名と入力欄の左ドラッグを判定する。"""

    THRESHOLD = 6
    HORIZONTAL_RATIO = 1.5

    def __init__(self, threshold: float, horizontal_ratio: float) -> None:
        """方向を決める最小距離と、横とみなす最小比率を保持する。"""
        self._threshold = positive_distance(threshold, "threshold")
        self._ratio = positive_distance(horizontal_ratio, "horizontal_ratio")

    def resolve(self, dx: int, dy: int) -> DragAxis | None:
        """移動量がしきい値に届くまでは方向を決めない。"""
        if dx * dx + dy * dy < self._threshold * self._threshold:
            return None
        return "horizontal" if abs(dx) >= self._ratio * abs(dy) else "vertical"


class DragAxisLock(qt.QObject):
    """ドラッグの方向を一つに固定し、静止後は次の移動から判定し直す。"""

    IDLE_MS = 200
    STILL_RADIUS = 3
    unlocked = qt.Signal()

    def __init__(self, parent: qt.QObject, direction: DragDirection) -> None:
        """方向の判定条件と、ロック中だけ使う単発タイマーを用意する。"""
        super().__init__(parent)
        self._direction = direction
        self._axis: DragAxis | None = None
        self._last = qt.QPoint()
        self._anchor = qt.QPoint()
        self._timer = qt.QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setTimerType(qt.Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._unlock)

    @property
    def axis(self) -> DragAxis | None:
        """ロックしている方向を返す。再判定待ちなら `None`。"""
        return self._axis

    def begin(self, origin: qt.QPoint) -> None:
        """押下位置を基準に最初の方向を判定する。"""
        self.finish()
        self._last = origin

    def move(self, point: qt.QPoint) -> int:
        """方向を更新し、横に決まったときだけ判定前の距離を含めて返す。"""
        # 描画などで解除通知より先に次の入力が届いた場合も、期限切れの方向を引き継がない
        if self._axis is not None and self._timer.remainingTime() == 0:
            self.finish()
        dx = point.x() - self._last.x()
        if self._axis is None:
            self._axis = self._direction.resolve(
                dx, point.y() - self._last.y()
            )
            if self._axis is None:
                return 0
            self._anchor = point
            self._timer.start(self.IDLE_MS)
        else:
            # 直前の点ではなく、静止判定を始めた点からの距離で手ブレを区別する
            x = point.x() - self._anchor.x()
            y = point.y() - self._anchor.y()
            if x * x + y * y > self.STILL_RADIUS**2:
                self._anchor = point
                self._timer.start(self.IDLE_MS)

        # 縦移動中も基準を更新し、無視した横ずれを次の移動に持ち越さない
        self._last = point
        return dx if self._axis == "horizontal" else 0

    def _unlock(self) -> None:
        """最終位置を保ったまま待機に戻り、表示の更新だけを促す。"""
        self._axis = None
        self.unlocked.emit()

    def finish(self) -> None:
        """確定・中断時は次の操作に解除通知を残さない。"""
        self._timer.stop()
        self._axis = None


@dataclass(frozen=True, slots=True)
class _Row:
    """操作元と、編集可否や項目名を参照する値欄を保持する。"""

    key: object
    label: qt.QWidget
    field: ValueDragField

    def available(self) -> bool:
        """行の入れ替えや、名前欄だけ有効な読み取り専用の行を除く。"""
        field = self.field
        return (
            qt.isValid(self.label)
            and qt.isValid(field)
            and self.label.isEnabled()
            and field.isEnabled()
            and self.label.isVisible()
            and field.isVisible()
            and not (isinstance(field, _SPINS) and field.isReadOnly())
            and not (
                isinstance(field, qt.QtWidgets.QComboBox)
                and field.currentIndex() < 0
            )
        )


@dataclass(slots=True)
class DragState:
    """現在の操作に限り、感度ごとの移動距離と倍率の制限を保持する。"""

    row: _Row
    button: qt.Qt.MouseButton
    origin: qt.QPoint
    last_x: int
    mode: ValueDragMode | None = None
    steps: int = 0
    enum_index: int = -1
    normal_dx: int = 0
    fine_dx: int = 0
    factor: float = 1.0
    minimum: float = float_info.min
    maximum: float = float_info.max

    def advance(self, point: qt.QPoint, fine: bool) -> None:
        """Shift 切り替え前の変化量を維持し、新たな移動分だけを加える。"""
        dx = point.x() - self.last_x
        self.last_x = point.x()
        if fine:
            self.fine_dx += dx
        else:
            self.normal_dx += dx


class _Indicator(qt.QLabel):
    """フォーカスやマウス入力を奪わずに操作量を示す。"""

    def __init__(self, parent: qt.QWidget, name: str) -> None:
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
        self.setObjectName(name)
        self.setTextFormat(qt.Qt.TextFormat.PlainText)
        self.setBackgroundRole(qt.QPalette.ColorRole.ToolTipBase)
        self.setForegroundRole(qt.QPalette.ColorRole.ToolTipText)
        self.setAutoFillBackground(True)
        self.setContentsMargins(6, 3, 6, 3)

    def display(self, point: qt.QPoint, text: str) -> None:
        """画面端ではカーソルの反対側へ回す。"""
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


class DragController(qt.QObject):
    """登録した部品と、押下中だけ有効なアプリケーション全体の監視を管理する。"""

    factor_changed = qt.Signal(float)
    finished = qt.Signal()
    cancelled = qt.Signal()

    def __init__(
        self,
        parent: qt.QWidget,
        *,
        pixels_per_doubling: float,
        fine_pixels_per_doubling: float,
        indicator_name: str,
    ) -> None:
        """倍率の感度を検証し、対象の登録を待つ。"""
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
        self._drag: DragState | None = None
        self._indicator_name = indicator_name
        self._indicator: _Indicator | None = None
        parent.destroyed.connect(self.cancel)

    @property
    def is_active(self) -> bool:
        """操作が値編集に決まってから終了するまでの間だけ `True` を返す。"""
        return self._drag is not None and self._drag.mode is not None

    def _register(
        self,
        rows: Mapping[_Key, tuple[qt.QWidget, qt.QWidget]],
        *,
        include_spin: bool,
    ) -> None:
        """全部の行を検証してから、必要な部品だけ監視を付け替える。"""
        targets: dict[qt.QWidget, _Row] = {}
        used: set[qt.QWidget] = set()
        for key, (label, field) in rows.items():
            if not isinstance(field, ValueDragField):
                raise TypeError("数値、真偽値、列挙の値欄を指定してください")
            row = _Row(key, label, field)
            widgets: tuple[qt.QWidget, ...] = (label, field)
            if include_spin:
                if not isinstance(field, _SPINS):
                    raise TypeError("倍率編集には数値欄を指定してください")
                widgets += (field.lineEdit(),)
            for widget in widgets:
                if not self._parent.isAncestorOf(widget) or widget in used:
                    raise ValueError(
                        "親の配下で行ごとに異なる部品を指定してください"
                    )
                used.add(widget)
                if include_spin or widget is label:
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
            RuntimeError: 倍率編集の操作中でない場合。
            TypeError: 数値以外を指定した場合。
            ValueError: 範囲が有限の正数でないか、1を含まない場合。
        """
        drag = self._drag
        if drag is None or drag.mode != "multiply":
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
        drag = self._drag
        if drag is None:
            return
        self._drag = None
        application = qt.QApplication.instance()
        if application is not None:
            application.removeEventFilter(self)
        self._hide_indicator()
        if drag.mode is None:
            return
        if cancel:
            self.cancelled.emit()
        else:
            self.finished.emit()

    def _hide_indicator(self) -> None:
        """監視を解除した後、終了の通知前に操作量の表示を閉じる。"""
        if self._indicator is not None and qt.isValid(self._indicator):
            self._indicator.hide()

    def _display(self, point: qt.QPoint, text: str) -> None:
        """最初の編集時にだけ表示ラベルを生成する。"""
        if self._indicator is None:
            self._indicator = _Indicator(self._parent, self._indicator_name)
            self.destroyed.connect(self._indicator.deleteLater)
        self._indicator.display(point, text)

    def _accept_left(self, event: qt.QtGui.QMouseEvent) -> bool:
        """倍率だけを扱う場合は左ボタンを既存の操作に渡す。"""
        return False

    def _begin(self, widget: qt.QWidget, event: qt.QtGui.QMouseEvent) -> bool:
        """入力中の文字を先に確定し、同じ行が残っている場合だけ開始する。"""
        row = self._rows[widget]
        button = event.button()
        if button == _MIDDLE:
            if not isinstance(row.field, _SPINS):
                return False
        elif button != qt.Qt.MouseButton.LeftButton or not self._accept_left(
            event
        ):
            return False
        if not row.available():
            return False

        # フォーカス移動で行が更新され、操作元が消える場合がある
        event.accept()
        row.label.setFocus(qt.Qt.FocusReason.MouseFocusReason)
        if (
            not qt.isValid(self)
            or self._rows.get(widget) is not row
            or not row.available()
        ):
            return True

        # 操作中だけ、押下元の外での解放や他の部品に届く Esc も監視する
        application = qt.QApplication.instance()
        if application is None:
            return True
        point = event.globalPosition().toPoint()
        drag = DragState(row, button, point, point.x())
        self._drag = drag
        application.installEventFilter(self)
        if button == _MIDDLE:
            drag.mode = "multiply"
            self._start_multiplier(row.key)
            if self._drag is drag:
                # 開始通知で決まった表示方式で、移動量0の初期状態を描画する
                self._update(drag, event)
        return True

    def _start_multiplier(self, key: object) -> None:
        """利用側が開始値を保存できるよう、各部品の開始通知を送る。"""
        raise NotImplementedError

    def _update(self, drag: DragState, event: qt.QtGui.QMouseEvent) -> bool:
        """開始位置からの正の倍率を計算し、通知と表示を同じ範囲に制限する。"""
        point = event.globalPosition().toPoint()
        drag.advance(
            point,
            bool(event.modifiers() & qt.Qt.KeyboardModifier.ShiftModifier),
        )

        # 増分を倍率に掛け続けず、元の位置で正確に1倍へ戻せるようにする
        exponent = drag.normal_dx / self._normal + drag.fine_dx / self._fine
        if exponent >= float_info.max_exp:
            factor = drag.maximum
        else:
            factor = max(drag.minimum, min(drag.maximum, 2.0**exponent))
        text = f"×{factor:.3f}" if 0.001 <= factor < 1e6 else f"×{factor:.3g}"
        self._display(point, text)
        if factor != drag.factor:
            drag.factor = factor
            self.factor_changed.emit(factor)
        return True

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """登録した押下元を調べ、判定待ちから解放・取消までの入力を扱う。"""
        kind = event.type()
        types = qt.QEvent.Type
        drag = self._drag
        if drag is None:
            if (
                kind in (types.MouseButtonPress, types.MouseButtonDblClick)
                and isinstance(event, qt.QtGui.QMouseEvent)
                and event.buttons() == event.button()
                and isinstance(watched, qt.QWidget)
                and watched in self._rows
            ):
                return self._begin(watched, event)
            return False

        if isinstance(event, qt.QtGui.QMouseEvent):
            if not drag.row.available():
                self.cancel()
                return False
            if kind == types.MouseMove:
                if not event.buttons() & drag.button:
                    self.cancel()
                    return False
                event.accept()
                return self._update(drag, event)
            if (
                kind == types.MouseButtonRelease
                and event.button() == drag.button
            ):
                # 解放時の座標も含め、最後の更新で中断された場合は確定しない
                event.accept()
                consumed = self._update(drag, event)
                if self._drag is drag:
                    self._end(cancel=False)
                return consumed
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
                not qt.isValid(row.label)
                or not qt.isValid(row.field)
                or self._rows.get(watched) is row
                or watched is row.field
                or watched.isAncestorOf(row.field)
                or watched.isAncestorOf(row.label)
            ) and (
                kind not in (types.EnabledChange, types.ReadOnlyChange)
                or not row.available()
            ):
                self.cancel()
        return False
