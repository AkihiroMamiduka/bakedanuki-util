# coding: utf-8
"""複合入力欄でTabとShift＋Tabが各行の主入力欄だけを辿ることを確認する。"""

from dataclasses import dataclass

import pytest

from bd_util.ui import (
    BoolBinding,
    BoolCheckBox,
    EnumBinding,
    EnumComboBox,
    EnumDefinition,
    Float3Binding,
    Float3RangeSliderSpinBox,
    Float3SliderSpinBox,
    FloatBinding,
    FloatRangeSliderSpinBox,
    FloatSlider,
    FloatSliderSpinBox,
    FloatStepSpinBox,
    FloatValueStepSpinBox,
    IntBinding,
    IntRangeSliderSpinBox,
    IntSlider,
    IntSliderSpinBox,
    IntStepSpinBox,
    IntValueStepSpinBox,
    StringBinding,
    StringLineEdit,
    qt,
)


@dataclass
class Data:
    """異なる種類の属性を同じフォームに表示するための正本。"""

    number: float = 1.5
    count: int = 3
    enabled: bool = True
    mode: int = 0
    name: str = "Arm"
    vector: tuple[float, float, float] = (1.0, 2.0, 3.0)


@pytest.fixture
def owner(qt_application):
    """各テストの入力欄とBindingをまとめて破棄する。"""
    widget = qt.QWidget()
    yield widget
    widget.close()
    widget.deleteLater()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def show_rows(owner, *rows):
    """入力欄を並べて先頭の行へフォーカスを移す。"""
    layout = qt.QVBoxLayout(owner)
    for row in rows:
        layout.addWidget(row)
    owner.show()
    owner.activateWindow()
    rows[0].setFocus()
    qt.QApplication.processEvents()


def press_tab(current, target, *, backward=False):
    """TabまたはShift＋Tabの一回の操作で移動先を確かめる。"""
    assert current.hasFocus()
    modifiers = qt.Qt.KeyboardModifier
    event = qt.QtGui.QKeyEvent(
        qt.QEvent.Type.KeyPress,
        qt.Qt.Key.Key_Backtab if backward else qt.Qt.Key.Key_Tab,
        modifiers.ShiftModifier if backward else modifiers.NoModifier,
    )
    qt.QApplication.sendEvent(current, event)
    qt.QApplication.processEvents()
    assert target.hasFocus(), qt.QApplication.focusWidget()


def check_round_trip(*fields):
    """実際のキーイベントで先頭から末尾まで往復する。"""
    for order, backward in ((fields, False), (fields[::-1], True)):
        for current, target in zip(order, order[1:]):
            press_tab(current, target, backward=backward)


def test_tab_commits_consecutive_values_without_changing_steps(owner):
    """数値を続けて入力し、行を移るたびに現在値だけを確定する。"""
    data = Data()
    number = FloatBinding.from_attribute(data, "number", parent=owner)
    count = IntBinding.from_attribute(data, "count", parent=owner)
    decimal = FloatValueStepSpinBox(number, owner, single_step=0.25)
    integer = IntValueStepSpinBox(count, owner, single_step=5)
    show_rows(owner, decimal, integer)

    decimal.spin_box.lineEdit().setText("2.5")
    press_tab(decimal.spin_box, integer.spin_box)
    assert data.number == 2.5
    integer.spin_box.lineEdit().setText("17")
    press_tab(integer.spin_box, decimal.spin_box, backward=True)
    assert data.count == 17
    assert decimal.singleStep() == 0.25
    assert integer.singleStep() == 5


@pytest.mark.parametrize("wheel_requires_focus", [False, True])
def test_tab_visits_main_fields_of_mixed_rows(owner, wheel_requires_focus):
    """ホイール設定によらず数値とBool・Enum・Stringの主入力欄を辿る。"""
    data = Data()
    number = FloatBinding.from_attribute(data, "number", parent=owner)
    count = IntBinding.from_attribute(data, "count", parent=owner)
    decimal = FloatValueStepSpinBox(number, owner)
    hidden = FloatValueStepSpinBox(number, owner)
    hidden.hide()
    toggle = BoolCheckBox(
        BoolBinding.from_attribute(data, "enabled", parent=owner), owner
    )
    mode = EnumComboBox(
        EnumBinding.from_attribute(
            data,
            "mode",
            definition=EnumDefinition.from_mapping({0: "A", 1: "B"}),
            parent=owner,
        ),
        owner,
    )
    disabled = IntValueStepSpinBox(count, owner)
    disabled.setEnabled(False)
    integer = IntValueStepSpinBox(count, owner)
    name = StringLineEdit(
        StringBinding.from_attribute(data, "name", parent=owner), owner
    )

    # ホイール設定を変えても非表示・無効な行やStep欄を経由しない
    for row in (decimal, integer):
        row.spin_box.set_wheel_requires_focus(wheel_requires_focus)
        row.step_spin_box.set_wheel_requires_focus(wheel_requires_focus)
    show_rows(owner, decimal, hidden, toggle, mode, disabled, integer, name)
    check_round_trip(decimal.spin_box, toggle, mode, integer.spin_box, name)


@pytest.mark.parametrize("layout_order", ["value_slider", "slider_value"])
def test_tab_skips_slider_and_range_settings(owner, layout_order):
    """Sliderの位置や範囲設定欄の有無によらず現在値だけを辿る。"""
    data = Data()
    number = FloatBinding.from_attribute(data, "number", parent=owner)
    count = IntBinding.from_attribute(data, "count", parent=owner)
    first = qt.QLineEdit(owner)
    options = dict(minimum=0, maximum=10, layout_order=layout_order)
    rows = (
        FloatSliderSpinBox(number, owner, **options),
        IntSliderSpinBox(count, owner, **options),
        FloatRangeSliderSpinBox(number, owner, minimum=0, maximum=10),
        IntRangeSliderSpinBox(count, owner, minimum=0, maximum=10),
    )
    disabled = IntRangeSliderSpinBox(
        count, owner, minimum=0, maximum=10, value_enabled=False
    )
    last = qt.QLineEdit(owner)
    show_rows(owner, first, *rows, disabled, last)
    check_round_trip(first, *(row.spin_box for row in rows), last)


@pytest.mark.parametrize(
    "editor", [Float3SliderSpinBox, Float3RangeSliderSpinBox]
)
def test_tab_visits_each_axis_value_only(owner, editor):
    """軸ごとの補助欄を飛ばしてXYZの値を順番に編集できる。"""
    binding = Float3Binding.from_attribute(Data(), "vector", parent=owner)
    first = qt.QLineEdit(owner)
    view = editor(binding, owner, minimum=0, maximum=10)
    last = qt.QLineEdit(owner)
    show_rows(owner, first, view, last)
    check_round_trip(
        first, view.x_spin_box, view.y_spin_box, view.z_spin_box, last
    )


@pytest.mark.parametrize(
    "binding_type, attribute, editor",
    [
        (FloatBinding, "number", FloatRangeSliderSpinBox),
        (IntBinding, "count", IntRangeSliderSpinBox),
    ],
)
def test_auxiliary_fields_keep_mouse_focus(
    owner, binding_type, attribute, editor
):
    """Tabで飛ばす部品にもマウスでフォーカスを移して入力できる。"""
    binding = binding_type.from_attribute(Data(), attribute, parent=owner)
    row = editor(binding, owner, minimum=0, maximum=10)
    show_rows(owner, row)
    for field in (
        row.minimum_spin_box,
        row.slider,
        row.maximum_spin_box,
        row.step_spin_box,
    ):
        assert field.focusPolicy() == qt.Qt.FocusPolicy.ClickFocus
        field.setFocus(qt.Qt.FocusReason.MouseFocusReason)
        qt.QApplication.processEvents()
        assert field.hasFocus()

    # クリックで選んだStepの入力はフォーカス移動時に確定する
    row.step_spin_box.lineEdit().setText("2")
    row.spin_box.setFocus()
    qt.QApplication.processEvents()
    assert row.singleStep() == 2


def test_standalone_steps_and_sliders_stay_in_tab_order(owner):
    """Step欄やSliderを単体で置いた場合は従来どおりTabで移動する。"""
    data = Data()
    number = FloatBinding.from_attribute(data, "number", parent=owner)
    count = IntBinding.from_attribute(data, "count", parent=owner)
    fields = (
        qt.QLineEdit(owner),
        FloatStepSpinBox(owner),
        FloatSlider(number, owner, minimum=0, maximum=10),
        IntStepSpinBox(owner),
        IntSlider(count, owner, minimum=0, maximum=10),
        qt.QLineEdit(owner),
    )
    show_rows(owner, *fields)
    check_round_trip(*fields)
