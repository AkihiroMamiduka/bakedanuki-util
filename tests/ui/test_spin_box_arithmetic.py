# coding: utf-8
"""整数・小数の値欄で演算入力の確定と取り消しを検証する。"""

from dataclasses import dataclass

import pytest

from bd_util.ui import (
    FloatBinding,
    FloatPresentation,
    FloatSpinBox,
    FloatViewModel,
    IntPresentation,
    IntSpinBox,
    IntViewModel,
    qt,
)


@pytest.fixture(params=["float", "int"])
def spin(qt_application, request):
    """数値欄にフォーカスを置き、実際のフォーカス移動も可能にする。"""
    owner = qt.QWidget()
    if request.param == "float":
        view = FloatSpinBox(FloatViewModel(4.0, owner), owner)
    else:
        view = IntSpinBox(IntViewModel(4, owner), owner)
    layout = qt.QVBoxLayout(owner)
    layout.addWidget(view)
    layout.addWidget(qt.QLineEdit(owner))
    owner.show()
    owner.activateWindow()
    view.setFocus()
    qt_application.processEvents()
    assert view.hasFocus()
    yield view
    owner.deleteLater()
    qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


@pytest.fixture
def requests(spin):
    """演算入力を有効にし、値の書き戻しをせずに通知を記録する。"""
    events = []
    spin.setArithmeticRequestHandler(
        lambda operator, operand: events.append((operator, operand))
    )
    return events


def _press(target, key, text=""):
    """指定の文字または操作キーを押して離す。"""
    for event_type in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
        event = qt.QtGui.QKeyEvent(
            event_type, key, qt.Qt.KeyboardModifier.NoModifier, text
        )
        qt.QApplication.sendEvent(target, event)


def _type(spin, text):
    """値だけを全選択して1文字ずつ入力する。"""
    spin.selectAll()
    for character in text:
        _press(spin, ord(character.upper()), character)


def test_arithmetic_is_opt_in(spin):
    """既定と委譲解除後は演算入力を受け付けず、保留中の演算も破棄する。"""
    assert not spin.isArithmeticEnabled()
    original = spin.text()
    _type(spin, "*=")
    assert spin.text() == original
    with pytest.raises(TypeError):
        spin.setArithmeticRequestHandler(True)
    with pytest.raises(TypeError):
        spin.setArithmeticEnabled(1)
    with pytest.raises(TypeError):
        type(spin)(spin.view_model, spin.parent(), arithmetic_enabled=1)
    events = []
    spin.setArithmeticRequestHandler(lambda *args: events.append(args))
    assert spin.isArithmeticEnabled()
    _type(spin, "*=2")
    spin.setArithmeticRequestHandler(None)
    assert not spin.isArithmeticEnabled()
    _press(spin, qt.Qt.Key.Key_Return)
    _type(spin, "*=")
    assert spin.text() == original
    assert not events


def test_arithmetic_keeps_native_validator(spin, qt_application):
    """演算の切替時も標準の検証器を使い、通常入力と外部更新を続けられる。"""
    original = spin.lineEdit().validator()
    assert original is not None
    spin.setArithmeticRequestHandler(lambda *args: pytest.fail(str(args)))
    qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    assert spin.lineEdit().validator() is original

    # 数値を直接入力し、フォーカス移動で確定してから表示を更新する
    _type(spin, "2")
    spin.clearFocus()
    assert spin.value() == spin.view_model.value.value == 2
    spin.view_model.set_value_command.execute(6)
    assert spin.value() == 6
    spin.stepUp()
    assert spin.value() == pytest.approx(6 + spin.singleStep())

    spin.setArithmeticRequestHandler(None)
    spin.setArithmeticEnabled(True)
    spin.setArithmeticEnabled(False)
    assert spin.lineEdit().validator() is original


def test_standard_float_uses_unrounded_binding_in_display_units(
    qt_application,
):
    """加減算の入力だけを表示単位から変換し、正本の精度で計算する。"""

    @dataclass
    class Data:
        """表示の丸めを超える桁まで保持する距離の正本。"""

        length: float = 125.123

    data = Data()
    binding = FloatBinding.from_attribute(
        data, "length", presentation=FloatPresentation(scale=0.01, suffix=" m")
    )
    view = FloatSpinBox(binding, decimals=2, arithmetic_enabled=True)
    view.setUnitVisible(True)
    changes = []
    binding.changed.connect(changes.append)
    try:
        assert view.isArithmeticEnabled() and view.value() == 1.25
        for expression, expected in (
            ("+=0.125", 137.623),
            ("-=0.125", 125.123),
            ("*=1.5", 187.6845),
            ("/=2", 93.84225),
        ):
            _type(view, expression)
            _press(view, qt.Qt.Key.Key_Return)
            assert binding.value == data.length == pytest.approx(expected)
        assert len(changes) == 4
    finally:
        view.deleteLater()
        binding.dispose()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_standard_integer_rounds_ties_away_from_zero(qt_application):
    """整数の乗除で正負の中間値を丸め、0倍も反映する。"""
    model = IntViewModel(13)
    view = IntSpinBox(model, arithmetic_enabled=True)
    try:
        for expression, expected in (
            ("*=1.5", 20),
            ("-=7", 13),
            ("/=-2", -7),
            ("*=0", 0),
        ):
            _type(view, expression)
            _press(view, qt.Qt.Key.Key_Return)
            assert view.value() == model.value.value == expected
            assert type(model.value.value) is int
    finally:
        view.deleteLater()
        model.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_standard_keeps_value_handler_and_prioritizes_arithmetic_handler(spin):
    """委譲を一時停止・再開でき、解除すると標準計算から既存の値処理へ戻る。"""
    values = []
    events = []
    spin.setValueRequestHandler(lambda value: values.append(value) is None)
    spin.setArithmeticEnabled(True)
    spin.setArithmeticRequestHandler(lambda *args: events.append(args))
    _type(spin, "*=3")
    spin.setArithmeticEnabled(False)
    assert not spin.isArithmeticEnabled()
    _press(spin, qt.Qt.Key.Key_Return)
    assert not events and not values

    spin.setArithmeticEnabled(True)
    _type(spin, "*=2")
    _press(spin, qt.Qt.Key.Key_Return)
    assert events == [("*=", 2)] and not values
    spin.setArithmeticRequestHandler(None)
    assert spin.isArithmeticEnabled()
    _type(spin, "+=3")
    spin.clearFocus()
    assert values == [7] and len(events) == 1
    assert spin.view_model.value.value == 4


def test_standard_switches_source_and_rejects_out_of_range_results(spin):
    """入力元の変更で下書きを捨て、新しい正本の範囲内だけで編集する。"""
    spin.setArithmeticEnabled(True)
    _type(spin, "*=2")
    if isinstance(spin, IntSpinBox):
        limits = IntPresentation(minimum=-5, maximum=5)
    else:
        limits = FloatPresentation(minimum=-5, maximum=5)
    model = type(spin.view_model)(2, spin.parent(), presentation=limits)
    spin.set_source(model)
    _press(spin, qt.Qt.Key.Key_Return)
    assert spin.isArithmeticEnabled() and spin.value() == 2
    changes = []
    model.value.changed.connect(changes.append)
    for expression in ("*=3", "-=8", "/=0"):
        _type(spin, expression)
        _press(spin, qt.Qt.Key.Key_Return)
        assert spin.value() == model.value.value == 2
    _type(spin, "+=3")
    _press(spin, qt.Qt.Key.Key_Return)
    assert changes == [5]


def test_standard_rejects_overflow_before_value_handler(spin):
    """整数の32ビット超過と浮動小数のオーバーフローを値処理へ渡さない。"""
    spin.setArithmeticEnabled(True)
    values = []
    spin.setValueRequestHandler(lambda value: values.append(value) is None)
    factor = str(2**29) if isinstance(spin, IntSpinBox) else "5" + "0" * 307
    spin.selectAll()
    spin.lineEdit().insert("*=" + factor)
    _press(spin, qt.Qt.Key.Key_Return)
    assert not values and spin.value() == 4


@pytest.mark.parametrize(
    "expression, operand",
    [
        ("+=-5", -5),
        ("-=2", 2),
        ("*=0", 0),
        ("*=-2", -2),
        ("*=1.5", 1.5),
        ("/=-2", -2),
        ("/=0.25", 0.25),
    ],
)
def test_enter_notifies_once_without_absolute_write(
    spin, requests, expression, operand
):
    """演算子と数値だけを確定時に渡し、続くフォーカス移動で重複させない。"""
    original = spin.text()
    values = []
    spin.valueChanged.connect(values.append)
    _type(spin, expression)
    assert spin.text() == expression
    assert not requests
    _press(spin, qt.Qt.Key.Key_Return)
    assert requests == [(expression[:2], operand)]
    if isinstance(spin, IntSpinBox) and expression[:2] in ("+=", "-="):
        assert type(requests[0][1]) is int
    assert spin.text() == original
    spin.clearFocus()
    assert len(requests) == 1
    assert not values
    assert spin.view_model.value.value == 4


def test_paste_and_focus_out(spin, requests, saved_clipboard):
    """貼り付け後のフォーカス移動でも一度だけ演算を通知する。"""
    saved_clipboard.setText("*=1.5")
    spin.selectAll()
    spin.lineEdit().paste()
    assert spin.text() == "*=1.5"
    assert not requests
    _press(spin, qt.Qt.Key.Key_Tab)
    assert not spin.hasFocus()
    assert requests == [("*=", 1.5)]


def test_callback_result_is_kept(spin):
    """受け取り側が更新した確定値をテンキーEnterの後も表示する。"""
    events = []

    def update(operator, operand):
        """通知の処理中に代表値の更新が届く状況を再現する。"""
        events.append((operator, operand))
        spin.view_model.set_value_command.execute(9)

    spin.setArithmeticRequestHandler(update)
    _type(spin, "+=5")
    _press(spin.lineEdit(), qt.Qt.Key.Key_Enter)
    assert spin.value() == 9
    assert spin.text() == spin.textFromValue(9)
    assert events == [("+=", 5)]


@pytest.mark.parametrize(
    "expression",
    [
        "*",
        "*=",
        "/=-",
        "/=0",
        "/=-0.0",
        "*=2*3",
        "+=abs(2)",
        "*=nan",
        "1+2",
        "2*3",
        "(5)",
    ],
)
def test_invalid_input_restores_display(spin, requests, expression):
    """不完全な入力や不正な式の一部を数値として確定しない。"""
    original = spin.text()
    _type(spin, expression)
    if expression in ("*", "*=", "/=-"):
        assert spin.text() == expression
    _press(spin, qt.Qt.Key.Key_Return)
    assert spin.text() == original
    assert not requests
    assert spin.view_model.value.value == 4


def test_escape_cancels_before_focus_out(spin, requests):
    """有効な式でもEscで破棄し、後から確定しない。"""
    spin.setCorrectionMode(
        qt.QtWidgets.QAbstractSpinBox.CorrectionMode.CorrectToNearestValue
    )
    original = spin.text()
    _type(spin, "*=-2")
    _press(spin, qt.Qt.Key.Key_Escape)
    assert spin.text() == original
    spin.clearFocus()
    assert not requests


def test_subtraction_with_nonnegative_range(spin, requests):
    """負数を許さない欄でも先頭のマイナスを捨てず、減算を通知する。"""
    spin.setMinimum(0)
    _type(spin, "-=2")
    _press(spin, qt.Qt.Key.Key_Return)
    assert requests == [("-=", 2)]
    assert spin.value() == 4


def test_disabled_or_read_only_cancels_expression(spin, requests):
    """編集中に操作できなくなった欄から演算を通知しない。"""
    _type(spin, "*=2")
    spin.setInputEnabled(False)
    spin.setInputEnabled(True)
    spin.setFocus()
    _type(spin, "*=3")
    spin.setReadOnly(True)
    spin.clearFocus()
    assert not requests
    assert spin.value() == 4


def test_absolute_value_and_steps_keep_their_handlers(spin, requests):
    """負の絶対値と上下操作は従来の入力経路で処理する。"""
    values = []
    steps = []
    spin.setValueRequestHandler(lambda value: values.append(value) is None)
    spin.setStepRequestHandler(lambda count: steps.append(count) is None)
    _type(spin, "-2")
    _press(spin, qt.Qt.Key.Key_Return)
    spin.stepUp()
    assert values == [-2]
    assert steps == [1]
    assert not requests


def test_step_cancels_draft_and_uses_current_value(spin, requests):
    """下書き中の上下操作は演算を取り消し、確定値を基準に1段だけ変更する。"""
    _type(spin, "*=2")
    _press(spin, qt.Qt.Key.Key_Up)
    assert spin.value() == pytest.approx(4 + spin.singleStep())
    spin.clearFocus()
    assert not requests


def test_source_switch_drops_expression_but_keeps_handler(spin, requests):
    """同値の別の入力元へ付け替えると保留中の式だけを破棄する。"""
    original = spin.text()
    _type(spin, "*=2")
    model = type(spin.view_model)(4, spin.parent())
    spin.set_source(model)
    _press(spin, qt.Qt.Key.Key_Return)
    assert spin.text() == original
    assert not requests
    _type(spin, "-=1")
    _press(spin, qt.Qt.Key.Key_Return)
    assert requests == [("-=", 1)]


def test_addition_obeys_input_type(spin, requests):
    """小数の加算量を整数欄で部分的に確定しない。"""
    _type(spin, "+=1.5")
    _press(spin, qt.Qt.Key.Key_Return)
    assert requests == (
        [("+=", 1.5)] if isinstance(spin, FloatSpinBox) else []
    )


def test_float_arithmetic_uses_display_units(qt_application):
    """単位表示、表示桁数、絶対値の範囲で演算の入力値を変換しない。"""
    presentation = FloatPresentation(scale=0.01, suffix=" m", minimum=0.0)
    model = FloatViewModel(125.123, presentation=presentation)
    view = FloatSpinBox(model, decimals=2)
    view.setUnitVisible(True)
    events = []
    view.setArithmeticRequestHandler(lambda *args: events.append(args))
    try:
        original = view.text()
        _type(view, "+=-0.125")
        _press(view, qt.Qt.Key.Key_Return)
        assert events == [("+=", -0.125)]
        assert view.text() == original
        assert model.value.value == 125.123
    finally:
        view.deleteLater()
        model.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
