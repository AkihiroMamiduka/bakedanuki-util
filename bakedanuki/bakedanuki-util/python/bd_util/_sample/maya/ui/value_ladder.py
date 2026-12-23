# coding: utf-8
"""Mayaのシーンに触れずに属性名からのラダー操作を試す。"""

from ....maya.ui import MayaWindowController
from ....py._factor_limits import FactorLimits
from ....py.value_ladder import angle_steps, float_steps, int_steps
from ....ui import (
    AttributeNameLabel,
    FloatPresentation,
    FloatValueStepSpinBox,
    FloatViewModel,
    IntValueStepSpinBox,
    IntViewModel,
    ValueDrag,
    ValueDragMode,
    calculate_arithmetic,
    qt,
)

__all__ = ["SampleWindow", "dispose", "show"]


class SampleWindow(qt.QDialog):
    """小数・整数・角度の各行で一時的な刻み幅と倍率を試す。"""

    def __init__(self, parent: qt.QWidget | None = None) -> None:
        """値とStepをメモリ上に持ち、属性名だけをドラッグの対象にする。"""
        super().__init__(parent)
        self.setObjectName("bdUtilValueLadderSample")
        self.setWindowTitle("ラダー操作の確認")
        self.resize(380, 160)
        layout = qt.QtWidgets.QGridLayout(self)
        layout.addWidget(
            qt.QLabel(
                "属性名を左ドラッグで加減算、中ドラッグで倍率変更\n"
                "横で値を変更、縦で段を変更　方向転換は0.2秒静止\n"
                "Shiftで微調整　Escで取消"
            ),
            0,
            0,
            1,
            2,
        )
        layout.setColumnStretch(1, 1)

        # 値欄とStep欄には各行の初期値を与え、シーンや個人設定には保存しない
        degrees = FloatPresentation(unit_kind="angle", suffix="°")
        angle = FloatValueStepSpinBox(
            FloatViewModel(45.0, self, presentation=degrees),
            self,
            single_step=20.0,
            step_show_unit=True,
        )
        angle.spin_box.setUnitVisible(True)
        self.editors: dict[
            str, FloatValueStepSpinBox | IntValueStepSpinBox
        ] = {
            "float": FloatValueStepSpinBox(
                FloatViewModel(1.0, self), self, single_step=0.06
            ),
            "int": IntValueStepSpinBox(
                IntViewModel(100, self), self, single_step=25
            ),
            "angle": angle,
        }
        self.labels = {
            "float": AttributeNameLabel("小数", self),
            "int": AttributeNameLabel("整数", self),
            "angle": AttributeNameLabel("角度", self),
        }
        for index, (key, editor) in enumerate(self.editors.items(), 1):
            layout.addWidget(self.labels[key], index, 0)
            layout.addWidget(editor, index, 1)

        self._key = ""
        self._initial: int | float = 0
        self.drag = ValueDrag(self)
        self.drag.set_rows(
            {
                key: (self.labels[key], editor.spin_box)
                for key, editor in self.editors.items()
            }
        )
        self.drag.started.connect(self._start)
        self.drag.deltas_changed.connect(self._add)
        self.drag.factor_changed.connect(self._multiply)
        self.drag.cancelled.connect(self._restore)

    def _start(self, key: str, mode: ValueDragMode) -> None:
        """開始時の実値を保存し、この操作だけの候補を準備する。"""
        editor = self.editors[key]
        self._key = key
        self._initial = editor.view_model.value.value
        if mode == "multiply":
            field = editor.spin_box
            limits = FactorLimits()
            limits.include(self._initial, field.minimum(), field.maximum())
            self.drag.set_factor_range(
                minimum=limits.minimum, maximum=limits.maximum
            )
            self.drag.enable_multiplier_ladder()
        elif isinstance(editor, IntValueStepSpinBox):
            self.drag.set_step_ladders(int_steps(editor.singleStep()))
        elif key == "angle":
            self.drag.set_step_ladders(angle_steps(editor.singleStep()))
        else:
            self.drag.set_step_ladders(float_steps(editor.singleStep()))

    def _apply(self, value: int | float) -> None:
        """入力できる範囲に収め、操作元の値だけを更新する。"""
        editor = self.editors[self._key]
        field = editor.spin_box
        result = max(field.minimum(), min(field.maximum(), value))
        if isinstance(editor, IntValueStepSpinBox):
            editor.view_model.set_value_command.execute(int(result))
        else:
            editor.view_model.set_value_command.execute(result)

    def _add(self, deltas: tuple[int | float, ...]) -> None:
        """操作元の開始値へ各段の累積増減量を加える。"""
        self._apply(self._initial + deltas[0])
        applied = self.editors[self._key].view_model.value.value
        self.drag.set_applied_delta(applied - self._initial)

    def _multiply(self, factor: float) -> None:
        """毎回開始値から計算し、整数の丸めが累積するのを防ぐ。"""
        self._apply(calculate_arithmetic(self._initial, "*=", factor))

    def _restore(self) -> None:
        """中断した行の値を開始時に戻す。"""
        self._apply(self._initial)


_controller = MayaWindowController(SampleWindow)


def show() -> SampleWindow:
    """ラダーの操作確認用ウィンドウを開き、表示中なら再利用する。"""
    return _controller.show()


def dispose() -> None:
    """操作確認用ウィンドウと操作中のラダーを閉じて破棄する。"""
    _controller.dispose()
