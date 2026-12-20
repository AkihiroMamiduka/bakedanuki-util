# coding: utf-8
from __future__ import annotations

from collections.abc import Callable
from sys import float_info

from .....py.arithmetic import ArithmeticOperator, calculate_arithmetic
from .... import qt
from ..._spin_box_arithmetic import (
    ArithmeticHandler,
    ArithmeticInput,
)
from ..._view_source import ViewSourceConnections
from .._validation import require_decimals, require_float
from ..binding import FloatBinding
from ..store import FloatValueStore
from ..view_model import FloatViewModel
from ._connection import disconnect_qt_connection
from ._mouse_focus_spin_box import MouseFocusSelectAllDoubleSpinBox
from ._source import resolve_float_view_source


class FloatSpinBox(MouseFocusSelectAllDoubleSpinBox):
    """公開値を表示単位に変換して編集するQDoubleSpinBox。

    単位文字は既定で非表示。`setUnitVisible(True)`で表示できる。
    表示の丸めや単位変更は正本へ書き戻さない。
    """

    def __init__(
        self,
        view_model: FloatViewModel | FloatBinding[FloatValueStore],
        parent: qt.QWidget | None = None,
        *,
        decimals: int = 6,
        single_step: float = 0.1,
        wheel_requires_focus: bool = False,
        select_all_on_mouse_focus: bool = False,
        arithmetic_enabled: bool = False,
    ) -> None:
        """入力元と、表示・マウス・ホイールの操作設定を指定する。

        Args:
            view_model: 共有するViewModelまたはBinding。
            parent: このViewを所有するWidget。
            decimals: 表示・入力の小数桁数。
            single_step: 表示単位での刻み幅。正の値を指定する。
            wheel_requires_focus: フォーカス中だけホイール操作を許すか。
            select_all_on_mouse_focus: マウスフォーカス時に全文選択するか。
            arithmetic_enabled: `True` で表示単位による加減算と倍率の入力を許可する。
        """
        # Widgetを作る前に入力元と設定を検証し、生成途中のQt objectを残さない。
        view_model, binding = resolve_float_view_source(view_model)
        decimals = require_decimals(decimals)
        single_step = require_float(single_step, "single_step")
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

        # Viewだけを保持する構成でもBindingとViewModelを存続させる。
        super().__init__(
            parent, select_all_on_mouse_focus=select_all_on_mouse_focus
        )
        self._binding = binding
        self._view_model = view_model
        self._input_enabled = True
        self._unit_visible = False
        self._display_range: tuple[float, float] | None = None
        self.set_wheel_requires_focus(wheel_requires_focus)
        self._value_request_handler: Callable[[float], bool] | None = None
        self._step_request_handler: Callable[[int], bool] | None = None
        self._arithmetic: ArithmeticInput | None = None

        # 表示桁数・刻み幅を設定し、入力途中の逐次確定と値の循環を止める。
        self.setDecimals(decimals)
        self.setSingleStep(single_step)
        self.setKeyboardTracking(False)
        self.setWrapping(False)

        # 入力通知を接続する前に、確定値と編集可否を初期表示する。
        self._render()
        self._update_enabled()

        # ユーザー入力とViewModel側の値・表示情報・編集可否を接続する。
        self._input_connection: qt.QtCore.QMetaObject.Connection | None = (
            self.valueChanged.connect(self._request_value)
        )
        self._source_connections = ViewSourceConnections(self)
        self._connect_source()
        if arithmetic_enabled:
            self.setArithmeticEnabled(True)

    def _connect_source(self) -> None:
        """現在の入力元だけを監視し、旧世代の終了通知を受け付けない。"""
        connections = self._source_connections
        view_model = self._view_model
        connections.connect(
            view_model.value.changed, self._render, discard_args=True
        )
        connections.connect(
            view_model.presentation_changed,
            self._on_presentation_changed,
            discard_args=True,
        )
        connections.connect(
            view_model.set_value_command.can_execute_changed,
            self._update_enabled,
            discard_args=True,
        )
        connections.connect(
            view_model.disposed, self._disable_binding, discard_args=True
        )
        connections.connect(
            view_model.destroyed,
            self._on_view_model_destroyed,
            queued=True,
            discard_args=True,
        )

    def _on_presentation_changed(self) -> None:
        """単位や範囲の変更を、値だけが変わった場合と区別して表示に反映する。"""
        self._render()

    def set_source(
        self, source: FloatViewModel | FloatBinding[FloatValueStore]
    ) -> None:
        """旧下書きと通知を捨て、新しい入力元へ書き込まず付け替える。

        表示精度・Step・操作設定・入力handlerは維持する。
        旧Bindingの破棄は利用側が行う。終了済みの入力元は受け付けない。
        """
        view_model, binding = resolve_float_view_source(source)
        if view_model.is_disposed or not qt.isValid(self):
            raise RuntimeError("生存中のViewとFloatViewModelが必要です")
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
    def view_model(self) -> FloatViewModel:
        """表示・操作対象のViewModelを返し、破棄済みなら例外を送出する。"""
        view_model = self._valid_view_model()
        if view_model is None:
            raise RuntimeError("表示対象のFloatViewModelは破棄されています")
        return view_model

    def isUnitVisible(self) -> bool:
        """表示単位の文字を現在値の末尾へ表示する設定を返す。"""
        return self._unit_visible

    def setUnitVisible(self, visible: bool) -> None:
        """値の単位変換を維持し、単位文字の表示だけを切り替える。"""
        if type(visible) is not bool:
            raise TypeError("visibleにはboolを指定してください")
        if self.view_model.is_disposed:
            raise RuntimeError("表示対象のFloatViewModelは終了しています")
        self._unit_visible = visible
        # 未確定入力を破棄し、文字の切替を値変更として正本へ書き戻さない。
        self._render()

    def isInputEnabled(self) -> bool:
        """正本の編集可否とは独立した、この入力欄の操作設定を返す。"""
        return self._input_enabled

    def setInputEnabled(self, enabled: bool) -> None:
        """表示更新を継続しながら、この入力欄からの値変更を許可・禁止する。"""
        if type(enabled) is not bool:
            raise TypeError("enabledにはboolを指定してください")
        self._input_enabled = enabled
        self._update_enabled()

    def wheel_requires_focus(self) -> bool:
        """ホイール操作にフォーカスを必須とする設定を返す。"""
        return self._wheel_requires_focus

    def set_wheel_requires_focus(self, required: bool) -> None:
        """フォーカス必須時は、ホイールによる自動フォーカス移動も止める。"""
        if type(required) is not bool:
            raise TypeError("requiredにはboolを指定してください")
        self._wheel_requires_focus = required
        # QtがwheelEventより先にフォーカスを移すと、未フォーカス判定を通り抜ける
        self.setFocusPolicy(
            qt.Qt.FocusPolicy.StrongFocus
            if required
            else qt.Qt.FocusPolicy.WheelFocus
        )

    def setValueRequestHandler(
        self, handler: Callable[[float], bool] | None
    ) -> None:
        """表示値の入力を外側で処理する任意の関数を設定する。"""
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
                加減算は表示単位、乗除算は単位のない数値を渡す。
                登録すると演算入力が有効になり、計算と更新は委譲先で行う。
                `None` で解除すると標準入力の設定に戻る（既定は無効）。
        """
        self._arithmetic_input().set_handler(handler)

    def setStepRequestHandler(
        self, handler: Callable[[int], bool] | None
    ) -> None:
        """上下操作のstep数を外側で処理する任意の関数を設定する。"""
        if handler is not None and not callable(handler):
            raise TypeError(
                "handlerには呼出し可能な関数またはNoneを指定してください"
            )
        self._step_request_handler = handler

    def stepBy(self, steps: int) -> None:
        """外側が処理した上下操作は、既定の値入力へ重ねて渡さない。"""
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
        """設定に応じて、非フォーカス時のホイールを親へ渡す。"""
        if self._wheel_requires_focus and not self.hasFocus():
            event.ignore()
            return
        super().wheelEvent(event)

    @qt.Slot()
    def _update_enabled(self) -> None:
        """View固有の操作設定と正本の編集可否を組み合わせる。"""
        view_model = self._valid_view_model()
        self.setEnabled(
            self._input_enabled
            and view_model is not None
            and not view_model.is_disposed
            and view_model.set_value_command.can_execute
        )

    def _apply_arithmetic(
        self, operator: ArithmeticOperator, operand: int | float
    ) -> None:
        """加減算の入力だけを公開単位に戻し、表示前の精度で計算する。"""
        model = self._valid_view_model()
        if model is None or model.is_disposed or not self._input_enabled:
            return
        presentation = model.presentation
        current = model.value.value
        try:
            if operator in ("+=", "-="):
                operand = presentation.from_display(operand)
            result = calculate_arithmetic(current, operator, operand)
            display = presentation.to_display(result)
        except (ValueError, OverflowError, ZeroDivisionError):
            return

        # Qt が表示桁数に丸めた境界より、正本の厳密な上下限を優先する
        lower = presentation.minimum
        upper = presentation.maximum
        if lower is not None and result < lower:
            return
        if upper is not None and result > upper:
            return
        if lower is None and display < self.minimum():
            return
        if upper is None and display > self.maximum():
            return
        if result != current:
            self._request_public_value(model, result)

    def _request_value(self, value: float) -> None:
        """表示単位の入力をCommandへ渡し、実行後の確定値を再表示する。"""
        # 入力元が破棄済みなら、Commandを実行せず接続を終了する。
        view_model = self._valid_view_model()
        if view_model is None:
            self._disable_binding()
            return
        # 明示的に無効化した入力は、setValueによる通知も正本へ渡さない。
        if not self._input_enabled:
            self._render()
            return

        requested = view_model.presentation.from_display(value)
        self._request_public_value(view_model, requested)

    def _request_public_value(
        self, view_model: FloatViewModel, requested: float
    ) -> None:
        """絶対値と演算結果を公開単位で受け、委譲先または正本へ一度だけ渡す。"""
        generation = self._source_connections.generation
        try:
            handler = self._value_request_handler
            handled = handler is not None and handler(requested)
            if (
                not handled
                and generation == self._source_connections.generation
            ):
                view_model.set_value_command.execute(requested)
        finally:
            # 入力の補正・拒否・失敗時も、正本の確定値へ表示を戻す。
            if qt.isValid(self) and self._valid_view_model() is not None:
                self._render()

    def _render(self) -> None:
        """入力通知を抑止し、確定値・単位表記・範囲を表示へ反映する。"""
        # 確定値を現在の表示単位へ変換する。
        view_model = self.view_model
        presentation = view_model.presentation
        value = presentation.to_display(view_model.value.value)

        # 上下限を表示単位へ変換し、制限のない側にはdoubleの有限範囲を使う。
        minimum = (
            -float_info.max
            if presentation.minimum is None
            else presentation.to_display(presentation.minimum)
        )
        maximum = (
            float_info.max
            if presentation.maximum is None
            else presentation.to_display(presentation.maximum)
        )

        # 表示の丸めや範囲更新によるvalueChangedを正本へ書き戻さない。
        blocker = qt.QtCore.QSignalBlocker(self)
        try:
            suffix = presentation.suffix if self._unit_visible else ""
            if self.suffix() != suffix:
                self.setSuffix(suffix)
            # Qtの上下限は表示桁で丸められるため、桁数変更に備え元の値も比べる
            if (
                self._display_range != (minimum, maximum)
                or self.minimum() != minimum
                or self.maximum() != maximum
            ):
                self.setRange(minimum, maximum)
                self._display_range = (minimum, maximum)
            # 同じ確定値への切り替えでも未確定のテキストは捨てる
            self.setValue(value)
        finally:
            del blocker

    def _valid_view_model(self) -> FloatViewModel | None:
        """C++ objectも生存しているViewModelだけを返す。"""
        return self._view_model if qt.isValid(self._view_model) else None

    def _disable_binding(self) -> None:
        """入力接続を解除し、SpinBoxが生存していれば編集を無効にする。"""
        # 再度呼ばれた場合も入力接続の解除を安全に処理する。
        disconnect_qt_connection(self._input_connection)
        self._input_connection = None

        # 親と同時に破棄される場合は、破棄済みWidgetへアクセスしない。
        if qt.isValid(self):
            self.setEnabled(False)

    @qt.Slot()
    def _on_view_model_destroyed(self) -> None:
        """ViewModelの破棄通知を受け、UIからの入力を停止する。"""
        self._disable_binding()
