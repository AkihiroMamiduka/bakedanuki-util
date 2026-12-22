# coding: utf-8
"""Mayaの属性名・入力状態と編集Viewを一行にまとめる。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from math import radians
from typing import Literal, TypeAlias, cast

from ...py.value_ladder import StepLadder, angle_steps, float_steps, int_steps
from ...ui import (
    AttributeNameLabel,
    BoolCheckBox,
    BoolComboBox,
    EnumComboBox,
    FloatPresentation,
    FloatSliderSpinBox,
    FloatStepMode,
    FloatValueStepSpinBox,
    IntSliderSpinBox,
    IntValueStepSpinBox,
    StringLineEdit,
    ValueDrag,
    apply_standard_control_style,
    qt,
)
from .binding import (
    MayaBoolPlugsBinding,
    MayaEnumPlugsBinding,
    MayaFloatOffsetEdit,
    MayaFloatPlugsBinding,
    MayaIntOffsetEdit,
    MayaIntPlugsBinding,
    MayaPlugInputState,
    MayaScalarValue,
    MayaStringPlugsBinding,
    apply_plugs_values,
)
from .channel_box import get_channel_box_precision
from .compact_control import maya_standard_control_height

__all__ = ["MayaAttributeBinding", "MayaAttributeEdit", "MayaAttributeRow"]

MayaAttributeBinding: TypeAlias = (
    MayaBoolPlugsBinding
    | MayaEnumPlugsBinding
    | MayaFloatPlugsBinding
    | MayaIntPlugsBinding
    | MayaStringPlugsBinding
)
_Editor: TypeAlias = (
    BoolCheckBox
    | BoolComboBox
    | EnumComboBox
    | FloatSliderSpinBox
    | FloatValueStepSpinBox
    | IntSliderSpinBox
    | IntValueStepSpinBox
    | StringLineEdit
)

# 小数点を含む20文字程度の値を、上下ボタンと併せて表示する
_VALUE_FIELD_WIDTH = 156
_AUXILIARY_FIELD_WIDTH = 60
_FIELD_SPACING = 6
_EDITOR_WIDTH = _VALUE_FIELD_WIDTH + _FIELD_SPACING + _AUXILIARY_FIELD_WIDTH
_INPUT_STATE_WIDTH = 6
_INPUT_STATE_VERTICAL_INSET = 1
_IndicatorState = MayaPlugInputState | Literal["locked"]
_INPUT_STATE_COLORS: dict[_IndicatorState, str] = {
    "nonkeyable": "#949494",
    "keyed": "#CD2729",
    "animated": "#DD727A",
    "key_altered": "#FDCBC4",
    "driven_key": "#5099DA",
    "expression": "#CBA5F1",
    "animation_layer": "#4DB6AC",
    "animation_clip": "#FFCC80",
    "muted": "#BFA182",
    "pair_blend": "#ACF1AC",
    "constraint": "#A3CBF0",
    "connected": "#F1F1A5",
    "locked": "#5C6874",
}


@dataclass(frozen=True, slots=True)
class MayaAttributeEdit:
    """明示的な入力をツールへ渡す。表示の同期では生成しない。

    Attributes:
        kind: 値の確定は`value`、上下操作は`step`、Sliderは`slider`。
        value: Bindingの公開単位での値。距離はcm、角度はdegree。
        display_value: 現在の表示単位での値。複数行で表示値を揃える場合に使う。
            どちらの値も`step`のときだけ、現在値へ加える差分を表す。
    """

    kind: Literal["value", "step", "slider"]
    value: MayaScalarValue
    display_value: MayaScalarValue

    @property
    def relative(self) -> bool:
        """対象ごとの現在値に差分を加える操作かどうかを返す。"""
        return self.kind == "step"


class _InputStateIndicator(qt.QWidget):
    """属性名と値欄の間に接続種類とロックを示す細い帯。"""

    def __init__(self, parent: qt.QWidget) -> None:
        """入力部品や選択paletteに依存しない描画領域を作る。"""
        super().__init__(parent)
        self._state: _IndicatorState = "unconnected"
        self.setFixedWidth(_INPUT_STATE_WIDTH)
        self.setSizePolicy(
            qt.QSizePolicy.Policy.Fixed, qt.QSizePolicy.Policy.Expanding
        )

    @property
    def input_state(self) -> _IndicatorState:
        """最後に描画した接続・ロックの表示状態を返す。"""
        return self._state

    def set_input_state(self, state: _IndicatorState) -> None:
        """表示状態が変わった場合だけ帯を再描画する。"""
        if state == self._state:
            return
        self._state = state
        self.update()

    def paintEvent(self, event: qt.QtGui.QPaintEvent) -> None:
        """通常背景を塗り、状態色だけを上下1px内側に描く。"""
        del event
        painter = qt.QPainter(self)
        painter.fillRect(
            self.rect(), self.palette().color(qt.QPalette.ColorRole.Window)
        )
        if self._state != "unconnected":
            painter.fillRect(
                self.rect().adjusted(
                    0,
                    _INPUT_STATE_VERTICAL_INSET,
                    0,
                    -_INPUT_STATE_VERTICAL_INSET,
                ),
                qt.QColor(_INPUT_STATE_COLORS[self._state]),
            )
        painter.end()


def _editor_structure(
    binding: MayaAttributeBinding, precision: int
) -> tuple[object, ...]:
    """旧Bindingが終了した後も比較できる入力形式と固定範囲を返す。"""
    if isinstance(binding, MayaFloatPlugsBinding):
        presentation = binding.view_model.presentation
        return (
            type(binding),
            presentation.unit_kind,
            presentation.minimum,
            presentation.maximum,
            precision,
        )
    if isinstance(binding, MayaIntPlugsBinding):
        return (type(binding), *binding.hard_limits)
    return (type(binding),)


def _float_ladder(
    editor: _Editor, source: FloatPresentation
) -> StepLadder[float]:
    """表示単位ごとに開始段を決め、Slider行はホイールの刻みに固定する。"""
    if not isinstance(editor, (FloatValueStepSpinBox, FloatSliderSpinBox)):
        raise TypeError("加算する行は同じ数値型に揃えてください")
    unit = editor.spin_box.view_model.presentation
    if unit.unit_kind != source.unit_kind or unit.scale != source.scale:
        raise TypeError("加算する行は同じ表示単位に揃えてください")
    step = editor.spin_box.singleStep()
    if isinstance(editor, FloatSliderSpinBox):
        return StepLadder((step,), 0)
    if unit.unit_kind == "angle":
        return angle_steps(step, radians=unit.scale == radians(1.0))
    return float_steps(step)


def _int_ladder(editor: _Editor) -> StepLadder[int]:
    """整数は1を最小の刻みとし、Slider行では段を変えない。"""
    if isinstance(editor, IntValueStepSpinBox):
        return int_steps(editor.singleStep())
    if isinstance(editor, IntSliderSpinBox):
        return StepLadder((editor.spin_box.singleStep(),), 0)
    raise TypeError("加算する行は同じ数値型に揃えてください")


class MayaAttributeRow(qt.QWidget):
    """既存のMaya属性群Bindingと入力部品を組み合わせる一行。

    Bindingは呼び出し側が所有し、使い終わったら`dispose()`する。
    `step_changed`はStepの変更時と、同じ値を明示的に再入力した確定時に通知する。
    """

    step_changed = qt.Signal(object)

    def __init__(
        self,
        label: str,
        binding: MayaAttributeBinding,
        parent: qt.QWidget | None = None,
        *,
        single_step: int | float | None = None,
        step_mode: FloatStepMode | None = None,
        slider_range: tuple[float, float] | None = None,
        bool_labels: tuple[str, str] | None = None,
        wheel_editing_without_focus: bool = False,
        edit_handler: Callable[[MayaAttributeEdit], None] | None = None,
    ) -> None:
        """属性の種類と上下限に合う入力欄を作り、代表値を表示する。

        Args:
            label: 右揃えで表示する属性名。
            binding: 代表属性を先頭にした属性群。状態帯の表示には
                `track_input_state=True`を指定する。
            parent: 行を所有する親ウィジェット。
            single_step: Step欄の初期値。表示単位で指定する。
            step_mode: Step欄の増減方式。既定では角度を加算、それ以外を
                10倍方式にする。Slider付きの行はStep欄を持たない。
            slider_range: 浮動小数属性のSliderの下限・上限を公開単位で指定する。
                値欄の上下限は変えない。`None`なら属性の両端に異なる上下限が
                ある場合だけ、その範囲でSliderを表示する。
            bool_labels: bool属性の`False`と`True`の表示名を順に指定すると
                プルダウンで選択できる。`None`ならチェックボックスを使う。
            wheel_editing_without_focus: 未フォーカス時のホイール編集を許可する。
            edit_handler: 指定時は書き込みを全て委譲する。未指定時は
                Bindingへ書き込み、上下操作だけ各対象の現在値へ加算する。

        Raises:
            TypeError: `slider_range`や`bool_labels`の対象と属性の型が異なる場合。
            ValueError: Sliderの範囲が有限でないか、下限が上限以上の場合。
        """
        if slider_range is not None and not isinstance(
            binding, MayaFloatPlugsBinding
        ):
            raise TypeError("slider_rangeは浮動小数属性に指定してください")
        if bool_labels is not None and not isinstance(
            binding, MayaBoolPlugsBinding
        ):
            raise TypeError("bool_labelsはbool属性に指定してください")
        if type(wheel_editing_without_focus) is not bool:
            raise TypeError(
                "wheel_editing_without_focusにはboolを指定してください"
            )
        super().__init__(parent)
        self._binding = binding
        self._retyped_step = False
        self._precision = (
            get_channel_box_precision()
            if isinstance(binding, MayaFloatPlugsBinding)
            else 0
        )
        self._structure = _editor_structure(binding, self._precision)
        self.name_label = AttributeNameLabel(label, self)
        self.input_indicator = _InputStateIndicator(self)
        self.editor = self._create_editor(
            single_step,
            step_mode,
            slider_range,
            bool_labels,
            wheel_editing_without_focus,
        )
        self._fit_editor()
        self.set_edit_handler(edit_handler)

        # 入力列の左端を揃え、余剰幅を属性名に割り当てる
        layout = qt.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.name_label, 1)
        layout.addWidget(self.input_indicator)
        layout.addWidget(self.editor)
        self._connect_state()

    @property
    def binding(self) -> MayaAttributeBinding:
        """現在の表示と入力に使うBindingを返す。"""
        return self._binding

    @staticmethod
    def focus_adjacent(
        rows: Iterable[MayaAttributeRow], *, forward: bool
    ) -> qt.QWidget | None:
        """表示順に並んだ属性行の主入力欄をTabで移動する。

        親のfocusNextPrevChildから呼び出す。移動先を返し、主入力欄以外からの
        操作や一覧の端ではNoneを返して親の標準動作に委ねる。
        """
        # 生成順と表示順が異なる場合も、移動時点の有効な値欄だけを辿る
        previous: qt.QWidget | None = None
        found = False
        for row in rows:
            field = row.editor.focusProxy() or row.editor
            if not field.isVisible() or not field.isEnabled():
                continue
            if found:
                field.setFocus(qt.Qt.FocusReason.TabFocusReason)
                return field
            if field.hasFocus():
                if not forward:
                    if previous is not None:
                        previous.setFocus(qt.Qt.FocusReason.BacktabFocusReason)
                    return previous
                found = True
            previous = field
        return None

    def can_reuse_binding(self, binding: MayaAttributeBinding) -> bool:
        """入力形式・単位種別・範囲・精度を保って再接続できるか返す。"""
        if binding.is_disposed or type(binding) is not type(self._binding):
            return False
        precision = get_channel_box_precision() if self._precision else 0
        return self._structure == _editor_structure(binding, precision)

    def set_binding(self, binding: MayaAttributeBinding) -> None:
        """未確定入力を破棄し、確定済みStepと入力先の指定を保って接続する。

        Raises:
            ValueError: 入力形式が異なるか、新しいBindingが終了している場合。
        """
        if not self.try_set_binding(binding):
            raise ValueError("指定されたBindingには属性行を再利用できません")

    def try_set_binding(self, binding: MayaAttributeBinding) -> bool:
        """入力形式を一度だけ確認し、再利用できる行を付け替える。

        形式が異なる場合や新しいBindingが終了済みの場合は、旧接続を保って
        Falseを返す。終了通知への再入でさらに付け替えた場合もTrueを返し、
        最後の接続を優先する。接続処理中の例外は呼び出し元へ伝える。
        """
        if not self.can_reuse_binding(binding):
            return False
        self._retyped_step = False
        connection = self._state_connection
        editor = self.editor
        if isinstance(editor, (BoolCheckBox, BoolComboBox)) and isinstance(
            binding, MayaBoolPlugsBinding
        ):
            editor.set_source(binding)
        elif isinstance(editor, EnumComboBox) and isinstance(
            binding, MayaEnumPlugsBinding
        ):
            editor.set_source(binding)
        elif isinstance(editor, StringLineEdit) and isinstance(
            binding, MayaStringPlugsBinding
        ):
            editor.set_source(binding)
        elif isinstance(
            editor, (FloatValueStepSpinBox, FloatSliderSpinBox)
        ) and isinstance(binding, MayaFloatPlugsBinding):
            editor.set_source(binding)
        elif isinstance(
            editor, (IntValueStepSpinBox, IntSliderSpinBox)
        ) and isinstance(binding, MayaIntPlugsBinding):
            editor.set_source(binding)
        else:
            raise ValueError("属性の型と入力部品が一致しません")

        # Sliderの終了通知でさらに付け替えた場合、最後の接続を優先する
        if self._state_connection is not connection or not qt.isValid(self):
            return True

        # 派生行でもこの行が確保した接続だけを解除する
        disconnect = cast(
            Callable[[qt.QtCore.QMetaObject.Connection], bool],
            getattr(qt.QObject, "disconnect"),
        )
        disconnect(connection)
        self._binding = binding
        self._connect_state()
        return True

    def discard_pending_input(self) -> None:
        """同じ `Binding` を監視したまま、選択変更前の未確定入力を破棄する。

        値と演算、Step、文字列の下書きを捨て、候補表示や押下中の操作を
        終了する。Sliderの連続編集は最後の確定値を保って終了通知を送る。
        入力の委譲先、確定済みのStepと入力可否は変更しない。
        """
        self._retyped_step = False
        if self._binding.is_disposed:
            return
        editor = self.editor
        if isinstance(editor, (BoolComboBox, EnumComboBox)):
            with qt.QtCore.QSignalBlocker(editor):
                editor.hidePopup()
        elif isinstance(editor, BoolCheckBox):
            editor.setDown(False)
        elif isinstance(editor, (FloatSliderSpinBox, IntSliderSpinBox)):
            editor.spin_box.discard_pending_input()
            editor.slider.finish_edit()
        else:
            editor.discard_pending_input()

    def _connect_state(self) -> None:
        """Qtの型定義で戻り値が省かれる版でも接続を保持する。"""
        connect = cast(
            Callable[[Callable[[], None]], qt.QtCore.QMetaObject.Connection],
            getattr(self._binding.state_changed, "connect"),
        )
        self._state_connection = connect(self._sync_input_state)
        self._sync_input_state()

    @qt.Slot()
    def _sync_input_state(self) -> None:
        """先頭の有効な属性だけを参照し、ロックを接続色より優先する。"""
        for target in self._binding.target_states:
            if target.is_available and target.input_state is not None:
                self.input_indicator.set_input_state(
                    "locked" if target.is_locked else target.input_state
                )
                return
        self.input_indicator.set_input_state("unconnected")

    def _fit_editor(self) -> None:
        """入力欄を標準高にし、数値の値欄と補助欄を同じ位置に揃える。"""
        height = maya_standard_control_height(self)
        editor = self.editor
        editor.setFixedWidth(_EDITOR_WIDTH)
        if isinstance(
            editor, (BoolCheckBox, BoolComboBox, EnumComboBox, StringLineEdit)
        ):
            apply_standard_control_style(editor, height=height)
            return

        # 複合入力欄でも位置と高さを単独の入力欄に合わせる
        layout = editor.layout()
        if isinstance(layout, qt.QHBoxLayout):
            layout.setSpacing(_FIELD_SPACING)
        apply_standard_control_style(editor.spin_box, height=height)
        if isinstance(editor, (FloatValueStepSpinBox, IntValueStepSpinBox)):
            apply_standard_control_style(editor.step_spin_box, height=height)
            editor.step_spin_box.setToolTip("")
            editor.settingsChanged.connect(self._notify_step_changed)
            editor.step_spin_box.lineEdit().textEdited.connect(
                self._track_step_input
            )
            editor.step_spin_box.editingFinished.connect(
                self._finish_step_input
            )
        else:
            apply_standard_control_style(editor.slider, height=height)
            editor.spin_box.setFixedWidth(_VALUE_FIELD_WIDTH)
            editor.slider.setFixedWidth(_AUXILIARY_FIELD_WIDTH)

    def _create_editor(
        self,
        single_step: int | float | None,
        step_mode: FloatStepMode | None,
        slider_range: tuple[float, float] | None,
        bool_labels: tuple[str, str] | None,
        wheel_editing_without_focus: bool,
    ) -> _Editor:
        """属性の種類と上下限、行ごとの表示指定から入力Viewを選ぶ。"""
        binding = self._binding
        if isinstance(binding, MayaBoolPlugsBinding):
            if bool_labels is not None:
                false_text, true_text = bool_labels
                return BoolComboBox(
                    binding,
                    false_text,
                    true_text,
                    parent=self,
                    wheel_requires_focus=not wheel_editing_without_focus,
                )
            # ラベルを重複させず、入力列の左端にチェックを表示する
            return BoolCheckBox(binding, parent=self)
        if isinstance(binding, MayaEnumPlugsBinding):
            return EnumComboBox(
                binding,
                parent=self,
                wheel_requires_focus=not wheel_editing_without_focus,
            )
        if isinstance(binding, MayaStringPlugsBinding):
            return StringLineEdit(
                binding, parent=self, follow_source_during_edit=True
            )
        if isinstance(binding, MayaIntPlugsBinding):
            minimum, maximum = binding.hard_limits
            if (
                minimum is not None
                and maximum is not None
                and minimum < maximum
            ):
                integer_editor = IntSliderSpinBox(
                    binding,
                    self,
                    minimum=minimum,
                    maximum=maximum,
                    layout_order="value_slider",
                    value_select_all_on_mouse_focus=True,
                )
                integer_editor.spin_box.set_wheel_requires_focus(
                    not wheel_editing_without_focus
                )
                return integer_editor
            if isinstance(single_step, float):
                if not single_step.is_integer():
                    raise ValueError(
                        "整数属性のStepには整数を指定してください"
                    )
                single_step = int(single_step)
            return IntValueStepSpinBox(
                binding,
                self,
                single_step=1 if single_step is None else single_step,
                step_mode="multiplicative" if step_mode is None else step_mode,
                value_wheel_requires_focus=not wheel_editing_without_focus,
                step_wheel_requires_focus=not wheel_editing_without_focus,
                value_select_all_on_mouse_focus=True,
                step_select_all_on_mouse_focus=True,
                value_width=_VALUE_FIELD_WIDTH,
                step_width=_AUXILIARY_FIELD_WIDTH,
            )
        presentation = binding.view_model.presentation
        if slider_range is None:
            minimum, maximum = presentation.minimum, presentation.maximum
            if (
                minimum is not None
                and maximum is not None
                and minimum < maximum
            ):
                slider_range = minimum, maximum
        if slider_range is not None:
            # Sliderだけに表示範囲を渡し、値欄では属性の範囲外入力を防ぐ
            minimum, maximum = slider_range
            editor = FloatSliderSpinBox(
                binding,
                self,
                minimum=minimum,
                maximum=maximum,
                decimals=self._precision,
                layout_order="value_slider",
                value_select_all_on_mouse_focus=True,
            )
            editor.spin_box.setUnitVisible(False)
            editor.spin_box.set_wheel_requires_focus(
                not wheel_editing_without_focus
            )
            return editor
        # 角度の既定は15ずつの加算。属性ごとの指定があれば優先する
        angle = presentation.unit_kind == "angle"
        default = 15.0 if angle else 1.0
        if step_mode is None:
            step_mode = "additive" if angle else "multiplicative"
        value_editor = FloatValueStepSpinBox(
            binding,
            self,
            decimals=self._precision,
            single_step=default if single_step is None else single_step,
            step_mode=step_mode,
            step_increment=default,
            step_show_unit=False,
            value_wheel_requires_focus=not wheel_editing_without_focus,
            step_wheel_requires_focus=not wheel_editing_without_focus,
            value_select_all_on_mouse_focus=True,
            step_select_all_on_mouse_focus=True,
            value_width=_VALUE_FIELD_WIDTH,
            step_width=_AUXILIARY_FIELD_WIDTH,
        )
        value_editor.spin_box.setUnitVisible(False)
        return value_editor

    def begin_step_ladder(
        self, drag: ValueDrag, *others: MayaAttributeRow
    ) -> bool:
        """操作元の行にStep欄があれば、この加算ドラッグだけラダーを使う。

        Args:
            drag: `started` で `step` の開始を通知している操作部品。
            *others: 操作元を除く同じ型・表示単位の対象行。Slider行の刻みは
                ホイールと同じまま、ほかの行は各自のStepから同じ段数だけ動く。

        Returns:
            有効化すると `True`。`deltas_changed` は操作元、`others` の順に
            表示単位での累積増減量を渡す。操作元にStep欄がなければ `False`。

        Raises:
            TypeError: 対象の数値型または表示単位が異なる場合。
            RuntimeError: 加算の開始通知中以外にラダーを有効化した場合。
        """
        editor = self.editor
        if isinstance(editor, FloatValueStepSpinBox):
            unit = editor.spin_box.view_model.presentation
            drag.set_step_ladders(
                _float_ladder(editor, unit),
                *(_float_ladder(row.editor, unit) for row in others),
            )
        elif isinstance(editor, IntValueStepSpinBox):
            drag.set_step_ladders(
                _int_ladder(editor),
                *(_int_ladder(row.editor) for row in others),
            )
        else:
            return False
        return True

    def begin_multiplier_ladder(self, drag: ValueDrag) -> bool:
        """操作元にStep欄があれば、今回の乗算で感度を切り替えられるようにする。

        Args:
            drag: `started` で `multiply` の開始を通知している操作部品。
                共通の倍率範囲は `set_factor_range` で別途指定できる。

        Returns:
            ラダーを有効にした場合は `True`。Step欄のない行では `False` を返し、
            従来の感度を保つ。どちらも倍率の通知には `factor_changed` を使う。

        Raises:
            RuntimeError: Step欄があり、乗算の開始通知中でないか設定済みの場合。
        """
        if not isinstance(
            self.editor, (FloatValueStepSpinBox, IntValueStepSpinBox)
        ):
            return False
        drag.enable_multiplier_ladder()
        return True

    def set_wheel_editing_without_focus(self, enabled: bool) -> None:
        """値欄・Step欄・プルダウンへ未フォーカス時のホイール方針を反映する。"""
        if type(enabled) is not bool:
            raise TypeError("enabledにはboolを指定してください")
        requires_focus = not enabled
        editor = self.editor
        if isinstance(editor, (BoolComboBox, EnumComboBox)):
            editor.set_wheel_requires_focus(requires_focus)
        elif isinstance(editor, (FloatValueStepSpinBox, IntValueStepSpinBox)):
            editor.spin_box.set_wheel_requires_focus(requires_focus)
            editor.step_spin_box.set_wheel_requires_focus(requires_focus)
        elif isinstance(editor, (FloatSliderSpinBox, IntSliderSpinBox)):
            editor.spin_box.set_wheel_requires_focus(requires_focus)

    def _track_step_input(self, text: str) -> None:
        """開始行のStepと同じ数値を入力した場合だけ、確定まで記録する。"""
        editor = self.editor
        if isinstance(editor, (FloatValueStepSpinBox, IntValueStepSpinBox)):
            step = editor.step_spin_box
            self._retyped_step = (
                step.hasAcceptableInput()
                and step.valueFromText(text) == step.value()
            )

    def _finish_step_input(self) -> None:
        """同値の明示入力も選択範囲に共有し、フォーカス移動だけでは通知しない。"""
        if self._retyped_step and not self._binding.is_disposed:
            self._notify_step_changed()

    def _notify_step_changed(self) -> None:
        """現在のstepを通知し、Window側で属性ごとの設定を保持する。"""
        self._retyped_step = False
        if isinstance(
            self.editor, (FloatValueStepSpinBox, IntValueStepSpinBox)
        ):
            self.step_changed.emit(self.editor.singleStep())

    def set_edit_handler(
        self, handler: Callable[[MayaAttributeEdit], None] | None
    ) -> None:
        """明示的な入力の委譲先を設定し、NoneならBindingへ戻す。

        委譲時は変更の適用、拒否、連続操作のUndoを呼び出し側で扱う。
        Sliderの操作区間は`editor.slider.editStarted`と`editFinished`で
        取得できる。Bindingの付け替えで委譲先は変わらない。
        """
        if handler is not None and not callable(handler):
            raise TypeError("handlerには関数またはNoneを指定してください")
        self._edit_handler = handler
        editor = self.editor
        request = self._request_value if handler is not None else None
        if isinstance(
            editor, (BoolCheckBox, BoolComboBox, EnumComboBox, StringLineEdit)
        ):
            editor.setValueRequestHandler(request)
            return
        editor.spin_box.setValueRequestHandler(request)
        editor.spin_box.setStepRequestHandler(self._request_step)
        if isinstance(editor, (FloatSliderSpinBox, IntSliderSpinBox)):
            editor.slider.setValueRequestHandler(
                self._request_slider if handler is not None else None
            )

    def _request_value(self, value: MayaScalarValue) -> bool:
        """値欄の明示入力だけを受け取る。"""
        return self._request_absolute("value", value)

    def _request_slider(self, value: float | int) -> bool:
        """Sliderの入力を値欄と区別して渡す。"""
        return self._request_absolute("slider", value)

    def _request_absolute(
        self, kind: Literal["value", "slider"], value: MayaScalarValue
    ) -> bool:
        """入力部品が渡す公開値に現在の表示単位での値を添える。"""
        if self._edit_handler is None:
            return False
        display_value = value
        if isinstance(self._binding, MayaFloatPlugsBinding):
            assert isinstance(value, float)
            display_value = self._binding.view_model.presentation.to_display(
                value
            )
        self._edit_handler(MayaAttributeEdit(kind, value, display_value))
        return True

    def _request_step(self, steps: int) -> bool:
        """段数を表示単位の差分にしてから、公開単位へ一度だけ変換する。"""
        editor = self.editor
        binding = self._binding
        if isinstance(
            editor, (IntValueStepSpinBox, IntSliderSpinBox)
        ) and isinstance(binding, MayaIntPlugsBinding):
            delta = editor.spin_box.singleStep() * steps
            if self._edit_handler is not None:
                self._edit_handler(MayaAttributeEdit("step", delta, delta))
                return True
            edit = MayaIntOffsetEdit(binding, delta)
        elif isinstance(
            editor, (FloatValueStepSpinBox, FloatSliderSpinBox)
        ) and isinstance(binding, MayaFloatPlugsBinding):
            offset = editor.spin_box.singleStep() * steps
            value = binding.view_model.presentation.from_display(offset)
            if self._edit_handler is not None:
                self._edit_handler(MayaAttributeEdit("step", value, offset))
                return True
            edit = MayaFloatOffsetEdit(binding, value)
        else:
            raise TypeError("数値属性だけがStep操作に対応しています")

        # 代表値を全対象へ代入せず、各対象の現在値から増減する
        try:
            apply_plugs_values([edit])
        except (ValueError, RuntimeError):
            # Bindingのedit_failedで通知済みの拒否を既定入力へ再送しない
            return True
        return True
