# coding: utf-8
from __future__ import annotations

from collections.abc import Callable
from math import isfinite
from typing import ClassVar

from .... import qt
from ..._view_source import ViewSourceConnections
from .._validation import require_slider_range, require_slider_steps
from ..binding import FloatBinding
from ..store import FloatValueStore
from ..view_model import FloatViewModel
from ._source import resolve_float_view_source


class FloatSlider(qt.QSlider):
    """公開単位の有限範囲を整数位置へ写像し、確定値を連続編集するView。"""

    floatRangeChanged = qt.Signal(float, float)
    editStarted = qt.Signal()
    editFinished = qt.Signal()

    _EDIT_KEYS: ClassVar[frozenset[qt.Qt.Key]] = frozenset(
        (
            qt.Qt.Key.Key_Left,
            qt.Qt.Key.Key_Right,
            qt.Qt.Key.Key_Up,
            qt.Qt.Key.Key_Down,
            qt.Qt.Key.Key_PageUp,
            qt.Qt.Key.Key_PageDown,
            qt.Qt.Key.Key_Home,
            qt.Qt.Key.Key_End,
        )
    )

    def __init__(
        self,
        view_model: FloatViewModel | FloatBinding[FloatValueStore],
        parent: qt.QWidget | None = None,
        *,
        minimum: float,
        maximum: float,
        steps: int = 1000,
        orientation: qt.Qt.Orientation = qt.Qt.Orientation.Horizontal,
    ) -> None:
        """公開値を整数位置へ写像するスライダーを生成する。

        Args:
            view_model: 操作する ViewModel またはその Binding。
            parent: Qt の親 Widget。
            minimum: 操作範囲の下限。正本の hard limit は変更しない。
            maximum: 操作範囲の上限。正本の hard limit は変更しない。
            steps: 操作範囲を分割する整数位置の数。
            orientation: スライダーの水平・垂直方向。

        Raises:
            ValueError: 範囲・分割数・方向が不正な場合。
            RuntimeError: ViewModel が終了済みの場合。
        """
        view_model, binding = resolve_float_view_source(view_model)
        float_range = require_slider_range(minimum, maximum)
        steps = require_slider_steps(steps)
        if orientation not in (
            qt.Qt.Orientation.Horizontal,
            qt.Qt.Orientation.Vertical,
        ):
            raise ValueError(
                "orientationにはHorizontalまたはVerticalを指定してください"
            )
        if view_model.is_disposed:
            raise RuntimeError("編集対象のFloatViewModelは終了しています")

        # 初期化中のQt eventを避け、Viewだけを保持する構成でも正本を存続させる。
        self._ready = False
        super().__init__(orientation, parent)
        self._view_model = view_model
        self._binding = binding
        self._float_range = float_range
        self._steps = steps
        self._effective_range: tuple[float, float] | None = None
        self._editing = False
        self._wheel_editing = False
        self._interrupted = False
        self._value_request_handler: Callable[[float], bool] | None = None
        self._delegate_input_enabled = False
        self.setRange(0, steps)
        self.setSingleStep(1)
        self.setPageStep(max(1, steps // 10))
        self.setTracking(True)
        self.setFocusPolicy(qt.Qt.FocusPolicy.StrongFocus)
        self._ready = True
        self._render()

        # 確定値の表示と入力を分離し、整数位置への丸めを正本へ戻さない。
        self.valueChanged.connect(self._request_value)
        self.sliderPressed.connect(self._begin_edit)
        self.sliderReleased.connect(self._finish_edit)
        self._source_connections = ViewSourceConnections(self)
        self._connect_source()

    def _connect_source(self) -> None:
        """現在世代の値・範囲・編集終了だけを監視する。"""
        connections = self._source_connections
        view_model = self._view_model
        connections.connect(view_model.value.changed, self._update_value)
        connections.connect(
            view_model.presentation_changed, self._update_presentation
        )
        connections.connect(
            view_model.set_value_command.can_execute_changed,
            self._update_enabled,
        )
        connections.connect(view_model.edit_finished, self._on_edit_finished)
        connections.connect(view_model.disposed, self._stop_binding)
        connections.connect(
            view_model.destroyed,
            self._stop_binding,
            queued=True,
            discard_args=True,
        )

    def set_source(
        self, source: FloatViewModel | FloatBinding[FloatValueStore]
    ) -> None:
        """旧ドラッグを終了し、新しい入力元へ書き込まず付け替える。

        操作範囲・分割数・入力handlerは維持し、旧Bindingは破棄しない。
        読み取り専用時の委譲入力は、新しい編集対象に合わせて再設定する。
        終了済みの入力元は受け付けない。
        """
        view_model, binding = resolve_float_view_source(source)
        if view_model.is_disposed or not qt.isValid(self):
            raise RuntimeError("生存中のViewとFloatViewModelが必要です")
        generation = self._source_connections.generation
        self._finish_edit()
        if (
            generation != self._source_connections.generation
            or not qt.isValid(self)
        ):
            return
        # 終了通知から新しい入力元が破棄されても、旧接続は変更しない
        if not qt.isValid(view_model) or view_model.is_disposed:
            raise RuntimeError("接続先のFloatViewModelが終了しました")
        self._source_connections.clear()
        self._interrupted = True
        self._wheel_editing = False
        self.setRepeatAction(qt.QSlider.SliderAction.SliderNoAction)
        self.setSliderDown(False)
        self._binding = binding
        self._view_model = view_model
        self._delegate_input_enabled = False
        self._connect_source()
        self._render()

    @property
    def view_model(self) -> FloatViewModel:
        """生存中のViewModelを返し、終了後は例外を送出する。"""
        if self._view_model.is_disposed:
            raise RuntimeError("編集対象のFloatViewModelは終了しています")
        return self._view_model

    @property
    def is_wheel_editing(self) -> bool:
        """wheel処理中だけTrueとなり、編集開始・終了通知内でも参照できる。"""
        return self._wheel_editing

    def floatRange(self) -> tuple[float, float]:
        """生成時またはsetFloatRangeで指定した公開単位の操作範囲を返す。"""
        return self._float_range

    def setFloatRange(self, minimum: float, maximum: float) -> None:
        """操作範囲を変更し、変更時に ``floatRangeChanged`` を通知する。

        操作中の編集を終了する。正本の値と hard limit は変更しない。

        Args:
            minimum: 公開単位での新しい下限。
            maximum: 公開単位での新しい上限。

        Raises:
            ValueError: 範囲が無効な場合。
        """
        float_range = require_slider_range(minimum, maximum)
        if float_range != self._float_range:
            self._finish_edit()
            self._float_range = float_range
            self._render()
            self.floatRangeChanged.emit(*float_range)

    def setValueRequestHandler(
        self, handler: Callable[[float], bool] | None
    ) -> None:
        """スライダー入力を受け取る `handler` を設定する。

        変更時は進行中の連続編集を終了する。

        Args:
            handler: 公開値を処理したら ``True`` を返す関数。``False`` または
                ``None`` の場合は ViewModel の Command が値を設定する。

        Raises:
            TypeError: ``handler`` が呼び出し可能でも ``None`` でもない場合。
        """
        if handler is not None and not callable(handler):
            raise TypeError(
                "handlerには呼出し可能な関数またはNoneを指定してください"
            )
        if self._editing:
            self._finish_edit()
        self._value_request_handler = handler
        if self._delegate_input_enabled:
            self._update_enabled(
                self._view_model.set_value_command.can_execute
            )

    def set_delegate_input_enabled(self, enabled: bool) -> None:
        """表示値が読み取り専用でも、委譲先へのスライダー入力を許可する。

        委譲先で他の編集対象へ値を渡す場合に使う。表示元の書き込み権限は
        変えず、操作範囲が空の場合や表示元の終了後は入力を受け付けない。
        `set_source()`で入力元を付け替えると既定の`False`に戻る。

        Args:
            enabled: `True`で`setValueRequestHandler()`の委譲先があるときに
                入力を許可する。`False`で表示元の編集可否に従う。

        Raises:
            TypeError: `enabled`がboolでない場合。
        """
        if type(enabled) is not bool:
            raise TypeError("enabledにはboolを指定してください")
        if self._delegate_input_enabled != enabled:
            self._delegate_input_enabled = enabled
            self._update_enabled(
                self._view_model.set_value_command.can_execute
            )

    def finish_edit(self) -> None:
        """最後の確定値を維持して、外部処理から連続入力を終了する。

        独自の入力 handler 使用時も終了通知を送り、残りのドラッグや
        キーリピートから届く古い入力を無視する。
        """
        self._finish_edit()

    def effectiveFloatRange(self) -> tuple[float, float] | None:
        """操作範囲と hard limit の共通部分を返す。

        Returns:
            公開単位での有効範囲。操作不能な場合は ``None``。
        """
        return self._effective_range

    def _render(self) -> None:
        """表示位置だけを範囲内へ制限し、量子化による書き戻しを防ぐ。"""
        if self._view_model.is_disposed:
            self._stop_binding()
            return
        presentation = self._view_model.presentation
        lower, upper = self._float_range
        if presentation.minimum is not None:
            lower = max(lower, presentation.minimum)
        if presentation.maximum is not None:
            upper = min(upper, presentation.maximum)
        self._effective_range = (lower, upper) if lower < upper else None
        value = self._view_model.value.value
        position = 0
        if self._effective_range is not None:
            value = min(upper, max(lower, value))
            span = upper - lower
            ratio = (
                (value - lower) / span
                if isfinite(span)
                else (value / 2 - lower / 2) / (upper / 2 - lower / 2)
            )
            position = round(ratio * self._steps)
        blocker = qt.QtCore.QSignalBlocker(self)
        try:
            self.setValue(position)
        finally:
            del blocker
        self._update_enabled(self._view_model.set_value_command.can_execute)

    @qt.Slot(int)
    def _request_value(self, position: int) -> None:
        """ユーザーの整数位置を公開値へ変換し、正本の確定値を再表示する。"""
        if self._view_model.is_disposed or self._effective_range is None:
            self._render()
            return
        lower, upper = self._effective_range
        ratio = min(1.0, max(0.0, position / self._steps))
        # 異符号の最大有限値どうしでも、差のoverflowを避けて補間する。
        value = (
            (1 - ratio) * lower + ratio * upper
            if lower < 0 < upper
            else lower + (upper - lower) * ratio
        )
        value = min(upper, max(lower, value))
        generation = self._source_connections.generation
        try:
            handler = self._value_request_handler
            handled = handler is not None and handler(value)
            if (
                not handled
                and generation == self._source_connections.generation
            ):
                self._view_model.set_value_command.execute(value)
        except Exception:
            self._finish_edit()
            raise
        finally:
            if qt.isValid(self):
                self._render()

    @qt.Slot(float)
    def _update_value(self, _value: float) -> None:
        """丸めやsetter補正後も、最新の確定値を表示する。"""
        self._render()

    @qt.Slot(object)
    def _update_presentation(self, _presentation: object) -> None:
        """単位やhard limitの変更時は編集を終了して再表示する。"""
        self._finish_edit()
        self._render()

    @qt.Slot(bool)
    def _update_enabled(self, can_execute: bool) -> None:
        """表示元と委譲先の両方が入力不可、または操作範囲が空なら終了する。"""
        delegated = (
            self._delegate_input_enabled
            and self._value_request_handler is not None
        )
        enabled = (
            not self._view_model.is_disposed
            and self._effective_range is not None
            and (can_execute or delegated)
        )
        if not enabled:
            self._finish_edit()
        if qt.isValid(self):
            self.setEnabled(enabled)

    @qt.Slot()
    def _begin_edit(self) -> None:
        """入力Viewをownerとして1つの連続編集を開始する。"""
        if (
            not self._editing
            and self.isEnabled()
            and not self._view_model.is_disposed
        ):
            handler = self._value_request_handler
            self._editing = (
                True
                if handler is not None
                else self._view_model.begin_edit(self)
            )
            if self._editing:
                self.editStarted.emit()

    @qt.Slot()
    def _finish_edit(self) -> None:
        """最後に確定した値を維持し、入力とUndoのまとまりを終了する。"""
        if not self._editing:
            return
        self._editing = False
        self._interrupted = True
        if qt.isValid(self):
            self.setRepeatAction(qt.QSlider.SliderAction.SliderNoAction)
            self.setSliderDown(False)
        if self._value_request_handler is None:
            self._view_model.end_edit(self)
        if qt.isValid(self):
            self.editFinished.emit()

    @qt.Slot()
    def _on_edit_finished(self) -> None:
        """外部からの編集終了要求にも入力状態を揃える。"""
        self._finish_edit()

    @qt.Slot()
    def _stop_binding(self) -> None:
        """ViewModelの明示終了・Qt破棄後の入力を無効にする。"""
        self._finish_edit()
        if qt.isValid(self):
            self.setEnabled(False)

    def mousePressEvent(self, ev: qt.QtGui.QMouseEvent) -> None:
        """つまみと溝の操作を、最初の値変更より前に開始する。"""
        self._interrupted = False
        if ev.button() in (
            qt.Qt.MouseButton.LeftButton,
            qt.Qt.MouseButton.MiddleButton,
        ):
            self._begin_edit()
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev: qt.QtGui.QMouseEvent) -> None:
        """途中終了したドラッグからの古い位置入力を無視する。"""
        if not self._interrupted:
            super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev: qt.QtGui.QMouseEvent) -> None:
        """マウスを離した時点で溝のリピートを含む連続編集を終了する。"""
        try:
            super().mouseReleaseEvent(ev)
        finally:
            self._finish_edit()
            self._interrupted = False

    def keyPressEvent(self, ev: qt.QtGui.QKeyEvent) -> None:
        """矢印・Page・Home・Endのリピートを押下中の1操作にまとめる。"""
        if ev.key() == qt.Qt.Key.Key_Escape:
            self._finish_edit()
            ev.accept()
            return
        if ev.key() in self._EDIT_KEYS:
            if self._interrupted and ev.isAutoRepeat():
                return
            self._interrupted = False
            self._begin_edit()
        super().keyPressEvent(ev)

    def keyReleaseEvent(self, event: qt.QtGui.QKeyEvent) -> None:
        """キーを実際に離した時点で連続編集を確定する。"""
        super().keyReleaseEvent(event)
        if event.key() in self._EDIT_KEYS and not event.isAutoRepeat():
            self._finish_edit()
            self._interrupted = False

    def wheelEvent(self, e: qt.QtGui.QWheelEvent) -> None:
        """フォーカス中のホイールイベントを1回の編集として適用する。"""
        if not self.hasFocus():
            e.ignore()
            return
        previous = self._wheel_editing
        self._wheel_editing = True
        try:
            self._begin_edit()
            try:
                super().wheelEvent(e)
            finally:
                self._finish_edit()
        finally:
            self._wheel_editing = previous

    def event(self, event: qt.QEvent) -> bool:
        """非表示・フォーカス喪失・無効化時も、Undoを開いたまま残さない。"""
        if self._ready and event.type() in (
            qt.QEvent.Type.Hide,
            qt.QEvent.Type.HideToParent,
            qt.QEvent.Type.Close,
            qt.QEvent.Type.FocusOut,
            qt.QEvent.Type.WindowDeactivate,
            qt.QEvent.Type.UngrabMouse,
            qt.QEvent.Type.EnabledChange,
        ):
            if (
                event.type() != qt.QEvent.Type.EnabledChange
                or not self.isEnabled()
            ):
                self._finish_edit()
        return super().event(event)
