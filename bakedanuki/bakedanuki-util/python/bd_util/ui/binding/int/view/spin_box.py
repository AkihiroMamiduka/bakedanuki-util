# coding: utf-8
from __future__ import annotations

from collections.abc import Callable

from .....py.arithmetic import ArithmeticOperator, calculate_arithmetic
from .... import qt
from ..._spin_box_arithmetic import (
    ArithmeticHandler,
    ArithmeticInput,
)
from ..._view_source import ViewSourceConnections
from ..._spin_box_mouse_selection import SpinBoxMouseFocusSelection
from .._connection import disconnect
from .._validation import INT32_MAX, INT32_MIN, require_int
from ..binding import IntBinding
from ..store import IntValueStore
from ..view_model import IntViewModel
from ._source import resolve_int_view_source


class IntSpinBox(qt.QSpinBox):
    """符号付き32-bit整数を、精度を落とさず編集する入力欄。"""

    def __init__(
        self,
        view_model: IntViewModel | IntBinding[IntValueStore],
        parent: qt.QWidget | None = None,
        *,
        single_step: int = 1,
        wheel_requires_focus: bool = False,
        select_all_on_mouse_focus: bool = False,
        arithmetic_enabled: bool = False,
    ) -> None:
        """共有対象と整数欄の操作設定を指定する。

        Args:
            view_model: 共有するViewModelまたはBinding。
            parent: このViewを所有するWidget。
            single_step: 上下操作の刻み幅。正の整数を指定する。
            wheel_requires_focus: フォーカス中だけホイール操作を許すか。
            select_all_on_mouse_focus: マウスフォーカス時に全文選択するか。
            arithmetic_enabled: `True` で整数の加減算と小数を含む倍率の入力を許可する。
        """
        view_model, binding = resolve_int_view_source(view_model)
        single_step = require_int(single_step, "single_step")
        if single_step <= 0:
            raise ValueError("single_stepには正の値を指定してください")
        if type(wheel_requires_focus) is not bool:
            raise TypeError("wheel_requires_focusにはboolを指定してください")
        if type(arithmetic_enabled) is not bool:
            raise TypeError("arithmetic_enabledにはboolを指定してください")
        if type(select_all_on_mouse_focus) is not bool:
            raise TypeError(
                "select_all_on_mouse_focusにはboolを指定してください"
            )
        super().__init__(parent)
        self._mouse_selection = SpinBoxMouseFocusSelection(
            self, select_all_on_mouse_focus
        )
        self._binding = binding
        self._view_model = view_model
        self._input_enabled = True
        self._wheel_requires_focus = wheel_requires_focus
        self._value_request_handler: Callable[[int], bool] | None = None
        self._step_request_handler: Callable[[int], bool] | None = None
        self._arithmetic: ArithmeticInput | None = None
        self.setSingleStep(single_step)
        self.setKeyboardTracking(False)
        self.setWrapping(False)
        self.set_wheel_requires_focus(wheel_requires_focus)
        self._render()
        self._update_enabled()
        self._input_connection: qt.QtCore.QMetaObject.Connection | None = (
            self.valueChanged.connect(self._request_value)
        )
        self._source_connections = ViewSourceConnections(self)
        self._connect_source()
        if arithmetic_enabled:
            self.setArithmeticEnabled(True)

    def _connect_source(self) -> None:
        """現在世代の整数値・範囲・入力可否だけを監視する。"""
        connections = self._source_connections
        view_model = self._view_model
        connections.connect(view_model.value.changed, self._update_value)
        connections.connect(
            view_model.presentation_changed, self._update_presentation
        )
        connections.connect(
            view_model.set_value_command.can_execute_changed,
            self._update_enabled,
            discard_args=True,
        )
        connections.connect(view_model.disposed, self._disable_binding)
        connections.connect(
            view_model.destroyed,
            self._disable_binding,
            queued=True,
            discard_args=True,
        )

    def set_source(
        self, source: IntViewModel | IntBinding[IntValueStore]
    ) -> None:
        """旧下書きと通知を捨て、新しい整数入力元へ無書込みで付け替える。

        Step・操作設定・入力handlerは維持する。旧Bindingは破棄しない。
        終了済みの入力元は受け付けない。
        """
        view_model, binding = resolve_int_view_source(source)
        if view_model.is_disposed or not qt.isValid(self):
            raise RuntimeError("生存中のViewとIntViewModelが必要です")
        self._source_connections.clear()
        self._binding = binding
        self._view_model = view_model
        if self._input_connection is None:
            self._input_connection = self.valueChanged.connect(
                self._request_value
            )
        self._connect_source()
        self.discard_pending_input()
        self._update_enabled()

    def discard_pending_input(self) -> None:
        """接続を維持し、通常入力と演算の下書きを捨てて確定値に戻す。"""
        self._mouse_selection.reset()
        self._render()

    @property
    def view_model(self) -> IntViewModel:
        """生存中の表示対象を返す。"""
        view_model = self._valid_view_model()
        if view_model is None:
            raise RuntimeError("表示対象のIntViewModelは終了しています")
        return view_model

    def isInputEnabled(self) -> bool:
        """この入力欄固有の操作可否を返す。"""
        return self._input_enabled

    def setInputEnabled(self, enabled: bool) -> None:
        """表示更新を続けながら、この入力欄の操作を切り替える。"""
        if type(enabled) is not bool:
            raise TypeError("enabledにはboolを指定してください")
        self._input_enabled = enabled
        self._update_enabled()

    def wheel_requires_focus(self) -> bool:
        """ホイール操作にフォーカスを要求するか返す。"""
        return self._wheel_requires_focus

    def set_wheel_requires_focus(self, required: bool) -> None:
        """未フォーカス時のホイール操作を切り替える。"""
        if type(required) is not bool:
            raise TypeError("requiredにはboolを指定してください")
        self._wheel_requires_focus = required
        self.setFocusPolicy(
            qt.Qt.FocusPolicy.StrongFocus
            if required
            else qt.Qt.FocusPolicy.WheelFocus
        )

    def setValueRequestHandler(
        self, handler: Callable[[int], bool] | None
    ) -> None:
        """整数の入力を外側で処理する関数を設定する。"""
        if handler is not None and not callable(handler):
            raise TypeError(
                "handlerには呼出し可能な関数またはNoneを指定してください"
            )
        self._value_request_handler = handler

    def validate(self, input: str, pos: int) -> object:
        """Qt の標準検証器を維持し、演算の下書きだけを保留する。"""
        if self._arithmetic is not None and self._arithmetic.is_draft(input):
            return qt.QValidator.State.Intermediate, input, pos
        return super().validate(input, pos)

    def _arithmetic_input(self) -> ArithmeticInput:
        """演算入力を利用する値欄だけに操作の監視を用意する。"""
        if self._arithmetic is None:
            self._arithmetic = ArithmeticInput(
                self,
                self._apply_arithmetic,
                lambda: self.setValue(self.value()),
            )
        return self._arithmetic

    def isArithmeticEnabled(self) -> bool:
        """標準処理または委譲先で演算入力を受け付ける設定かを返す。"""
        return self._arithmetic is not None and self._arithmetic.enabled

    def setArithmeticEnabled(self, enabled: bool) -> None:
        """四則演算入力を切り替える。無効にすると下書きを破棄する。

        `True` では独自の委譲先を優先し、委譲先がなければ実値から計算して
        通常の値入力と同じ経路で更新する。`False` でも委譲先の登録は維持する。
        """
        self._arithmetic_input().set_enabled(enabled)

    def setArithmeticRequestHandler(
        self, handler: ArithmeticHandler | None
    ) -> None:
        """演算入力の委譲先を設定し、確定時に演算子と入力値を一度だけ渡す。

        Args:
            handler: `+=`・`-=`・`*=`・`/=` と数値を受け取る関数。
                加減算は整数、乗除算は小数の倍率も受け付ける。
                登録すると演算入力が有効になり、計算と更新は委譲先で行う。
                `None` で解除すると標準入力の設定に戻る（既定は無効）。
        """
        self._arithmetic_input().set_handler(handler)

    def setStepRequestHandler(
        self, handler: Callable[[int], bool] | None
    ) -> None:
        """上下操作のstep数を外側で処理する関数を設定する。"""
        if handler is not None and not callable(handler):
            raise TypeError(
                "handlerには呼出し可能な関数またはNoneを指定してください"
            )
        self._step_request_handler = handler

    def stepBy(self, steps: int) -> None:
        """外側で処理済みの上下操作を重ねて適用しない。"""
        if steps and self._arithmetic is not None and self._arithmetic.enabled:
            self._arithmetic.discard()
        handler = self._step_request_handler
        if (
            handler is None
            or not steps
            or not self.isEnabled()
            or self.isReadOnly()
        ):
            super().stepBy(steps)
            return
        generation = self._source_connections.generation
        try:
            handled = handler(steps)
        finally:
            if qt.isValid(self) and self._valid_view_model() is not None:
                self._render()
        if not handled and generation == self._source_connections.generation:
            super().stepBy(steps)

    def wheelEvent(self, event: qt.QtGui.QWheelEvent) -> None:
        """フォーカスが必要な場合は未フォーカスのホイールを親へ渡す。"""
        if self._wheel_requires_focus and not self.hasFocus():
            event.ignore()
            return
        super().wheelEvent(event)

    def event(self, event: qt.QEvent) -> bool:
        """Enterを整数入力欄で扱い、親Windowのshortcutへ渡さない。"""
        if (
            event.type() == qt.QEvent.Type.ShortcutOverride
            and isinstance(event, qt.QtGui.QKeyEvent)
            and event.key() in (qt.Qt.Key.Key_Return, qt.Qt.Key.Key_Enter)
        ):
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event: qt.QtGui.QKeyEvent) -> None:
        """Qtによる値確定後にEnterの押下を受理する。"""
        super().keyPressEvent(event)
        if event.key() in (qt.Qt.Key.Key_Return, qt.Qt.Key.Key_Enter):
            event.accept()

    def keyReleaseEvent(self, event: qt.QtGui.QKeyEvent) -> None:
        """Enterの解放通知も整数入力欄で受理する。"""
        super().keyReleaseEvent(event)
        if event.key() in (qt.Qt.Key.Key_Return, qt.Qt.Key.Key_Enter):
            event.accept()

    def select_all_on_mouse_focus(self) -> bool:
        """マウスで初回フォーカスしたときの全選択設定を返す。"""
        return self._mouse_selection.enabled

    def set_select_all_on_mouse_focus(self, enabled: bool) -> None:
        """マウスで初回フォーカスしたときの全選択を切り替える。"""
        self._mouse_selection.set_enabled(enabled)

    def focusInEvent(self, event: qt.QtGui.QFocusEvent) -> None:
        """マウスで得たフォーカスだけを全選択の候補にする。"""
        self._mouse_selection.focus_in(event)
        super().focusInEvent(event)

    def focusOutEvent(self, event: qt.QtGui.QFocusEvent) -> None:
        """フォーカスを失ったら全選択の予約を破棄する。"""
        self._mouse_selection.reset()
        super().focusOutEvent(event)

    def mousePressEvent(self, event: qt.QtGui.QMouseEvent) -> None:
        """矢印や枠のクリックでは入力文字を自動選択しない。"""
        self._mouse_selection.reset()
        super().mousePressEvent(event)

    @qt.Slot()
    def _update_enabled(self) -> None:
        """局所設定と正本の編集可否を合わせる。"""
        view_model = self._valid_view_model()
        self.setEnabled(
            self._input_enabled
            and view_model is not None
            and view_model.set_value_command.can_execute
        )

    def _apply_arithmetic(
        self, operator: ArithmeticOperator, operand: int | float
    ) -> None:
        """乗除算の丸め後に範囲を調べ、正本に渡せる結果だけを反映する。"""
        model = self._valid_view_model()
        if model is None or not self._input_enabled:
            return
        current = model.value.value
        result = calculate_arithmetic(current, operator, operand)
        if result == current or not self.minimum() <= result <= self.maximum():
            return
        # 外部変更の表示用に広げられた範囲を編集には使わない
        presentation = model.presentation
        if presentation.minimum is not None and result < presentation.minimum:
            return
        if presentation.maximum is not None and result > presentation.maximum:
            return
        self._request_value(result)

    def _request_value(self, value: int) -> None:
        """入力をCommandへ渡して確定後の値へ表示を戻す。"""
        view_model = self._valid_view_model()
        if view_model is None:
            self._disable_binding()
            return
        if not self._input_enabled:
            self._render()
            return
        generation = self._source_connections.generation
        try:
            handler = self._value_request_handler
            handled = handler is not None and handler(value)
            if (
                not handled
                and generation == self._source_connections.generation
            ):
                view_model.set_value_command.execute(value)
        finally:
            if qt.isValid(self) and self._valid_view_model() is not None:
                self._render()

    def _render(self) -> None:
        """範囲更新による入力signalを抑え、確定値を表示する。"""
        view_model = self.view_model
        value = view_model.value.value
        presentation = view_model.presentation
        minimum = presentation.minimum
        maximum = presentation.maximum
        # 外部変更で境界外になった実値も、Qt側の範囲に含めて表示する。
        lower = min(INT32_MIN if minimum is None else minimum, value)
        upper = max(INT32_MAX if maximum is None else maximum, value)
        blocker = qt.QtCore.QSignalBlocker(self)
        try:
            self.setRange(lower, upper)
            self.setValue(value)
        finally:
            del blocker

    def _update_value(self, _value: object) -> None:
        """最新の確定値を表示する。"""
        self._render()

    def _update_presentation(self, _presentation: object) -> None:
        """最新の入力範囲と確定値を表示する。"""
        self._render()

    def _valid_view_model(self) -> IntViewModel | None:
        """明示終了とC++ object破棄を確認する。"""
        view_model = self._view_model
        return view_model if not view_model.is_disposed else None

    @qt.Slot()
    def _disable_binding(self) -> None:
        """入力接続を解除し、表示欄を無効にする。"""
        disconnect(self._input_connection)
        self._input_connection = None
        if qt.isValid(self):
            self.setEnabled(False)
