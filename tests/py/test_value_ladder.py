# coding: utf-8
"""一時的なStepと感度の選択、開始値に対する累積変化量を検証する。"""

import math
from sys import float_info

import pytest

from bd_util.py.value_ladder import (
    AdditiveDrag,
    MultiplicativeDrag,
    angle_steps,
    float_steps,
    int_steps,
)


def test_float_steps() -> None:
    """Stepの係数を保った上下3段を作り、範囲外の段を除く。"""
    ladder = float_steps(0.06)
    assert ladder.values == (60, 6, 0.6, 0.06, 0.006, 0.0006, 0.00006)
    assert ladder.start_index == 3
    assert ladder.at(-100) == 60
    assert ladder.at(100) == 0.00006
    assert float_steps(1e-323).values == (1e-320, 1e-321, 1e-322, 1e-323)
    assert float_steps(1e308).values == (1e308, 1e307, 1e306, 1e305)


def test_int_steps() -> None:
    """下限1で止め、上限を超える10倍の候補は加えない。"""
    ladder = int_steps(25)
    assert ladder.values == (25000, 2500, 250, 25, 2, 1)
    assert all(type(step) is int for step in ladder.values)
    assert int_steps(1).values == (1000, 100, 10, 1)
    assert int_steps(300_000_000).start_index == 0


def test_angle_steps() -> None:
    """既定の角度と現在値を重複なく並べ、範囲外の角度も保持する。"""
    presets = (360, 180, 90, 60, 45, 30, 15, 5, 1)
    assert angle_steps(15).values == presets
    assert angle_steps(20).values == (*presets[:6], 20, *presets[6:])
    assert angle_steps(0.1).values == (*presets, 0.1)
    assert angle_steps(720).values == (720, *presets)

    radians = angle_steps(math.pi / 2, radians=True)
    assert radians.values == pytest.approx(tuple(map(math.radians, presets)))
    assert radians.at(0) == math.pi / 2


def test_invalid_steps() -> None:
    """非有限値、下限未満や整数上限を超えるStepを拒否する。"""
    for step in (0.0, -1.0, math.inf, math.nan):
        with pytest.raises(ValueError):
            float_steps(step)
        with pytest.raises(ValueError):
            angle_steps(step)
    for integer in (0, 2**31):
        with pytest.raises(ValueError):
            int_steps(integer)
    with pytest.raises(TypeError):
        int_steps(True)


@pytest.mark.parametrize(
    "multiply,direction", [(False, -1), (False, 1), (True, -1)]
)
def test_selection_hysteresis(multiply: bool, direction: int) -> None:
    """上下とも36pxで切り替え、各境界から6px戻るまでは同じ段に留まる。"""
    drag = MultiplicativeDrag() if multiply else AdditiveDrag(float_steps(1))
    assert drag.row_height == 72
    center = drag.index
    assert drag.select(direction * 35) == center
    assert drag.select(direction * 36) == center + direction
    assert drag.select(direction * 107) == center + direction
    assert drag.select(direction * 108) == center + 2 * direction
    assert drag.select(direction * 103) == center + 2 * direction
    assert drag.select(direction * 102) == center + direction
    assert drag.select(direction * 31) == center + direction
    assert drag.select(direction * 30) == center

    # 縦方向の移動だけでは増減量や倍率が変わらない
    if isinstance(drag, MultiplicativeDrag):
        assert drag.factor == 1.0
    else:
        assert drag.deltas == (0.0,)


def test_selection_skips_and_clamps_rows() -> None:
    """段高と遊びを変更しても、両端を直接行き来できる。"""
    drag = AdditiveDrag(float_steps(1), row_height=30, hysteresis=5)
    assert drag.select(15) == 4
    assert drag.select(11) == 4
    assert drag.select(10) == 3
    assert drag.select(999) == 6
    assert drag.select(-999) == 0
    assert drag.select(0) == 3


def test_invalid_drag_settings() -> None:
    """段を選べない設定や等倍に戻れない範囲を拒否する。"""
    with pytest.raises(ValueError):
        AdditiveDrag(int_steps(1), row_height=6, hysteresis=3)
    with pytest.raises(ValueError):
        AdditiveDrag(float_steps(1), pixels_per_step=0)
    with pytest.raises(ValueError):
        MultiplicativeDrag(minimum=1.1)
    with pytest.raises(ValueError):
        MultiplicativeDrag(maximum=math.inf)


def test_additive_drag_uses_each_step() -> None:
    """各行の開始Stepに対する増減を区間ごとに足し合わせる。"""
    drag = AdditiveDrag(float_steps(1), float_steps(0.06))
    assert drag.move(30) == (3.0, 0.18)
    drag.select(drag.row_height)
    assert drag.deltas == (3.0, 0.18)
    assert drag.move(10) == (3.1, 0.186)
    assert drag.move(10) == (3.2, 0.192)
    drag.select(-drag.row_height)
    assert drag.deltas == (3.2, 0.192)
    assert drag.move(-10) == (-6.8, -0.408)


def test_angle_drag_uses_relative_rows() -> None:
    """各行の角度候補を同じ段数だけ移動し、行ごとに端で止める。"""
    drag = AdditiveDrag(angle_steps(20), angle_steps(15), angle_steps(360))
    drag.select(-drag.row_height)
    assert drag.move(10) == (30, 30, 360)
    drag.select(drag.row_height)
    assert drag.move(-10) == (15, 25, 180)
    drag.select(0)
    assert drag.move(10) == (35, 40, 540)


def test_decimal_drag_returns_to_zero() -> None:
    """異なる段での0.1を3回と0.01を30回の往復で、差を残さない。"""
    drag = AdditiveDrag(float_steps(0.1))
    for _ in range(3):
        drag.move(10)
    drag.select(drag.row_height)
    assert drag.move(-300) == (0.0,)


def test_integer_drag_restores_original_step() -> None:
    """他行が下端に達しても操作元に追従し、往復で25と1に戻る。"""
    drag = AdditiveDrag(int_steps(25), int_steps(1))
    drag.select(drag.row_height)
    assert drag.move(10) == (2, 1)
    drag.select(2 * drag.row_height)
    assert drag.move(10) == (3, 2)
    drag.select(drag.row_height)
    assert drag.ladder.values[drag.index] == 2
    drag.select(0)
    assert drag.move(10) == (28, 3)
    assert all(type(delta) is int for delta in drag.deltas)


def test_additive_drag_partial_distance() -> None:
    """同段の端数をShift切り替え時も引き継ぎ、段変更時に破棄する。"""
    drag = AdditiveDrag(int_steps(1))
    assert drag.move(-9) == (0,)
    assert drag.move(-10, fine=True) == (-1,)
    assert drag.move(1) == (0,)
    drag.select(-drag.row_height)
    assert drag.move(-9) == (0,)
    assert drag.move(-1) == (-10,)


def test_multiplicative_drag() -> None:
    """段の感度と実際の倍率を区別し、左方向では逆数を掛ける。"""
    drag = MultiplicativeDrag()
    assert drag.ladder.values == (100, 10, 2)
    assert drag.index == 2
    assert drag.factor == 1.0
    assert drag.move(150) == 2.0
    assert drag.select(-drag.row_height) == 1
    assert drag.factor == 2.0
    assert drag.move(150) == pytest.approx(20)
    assert drag.select(-2 * drag.row_height) == 0
    assert drag.factor == pytest.approx(20)
    assert drag.move(-1500, fine=True) == pytest.approx(0.2)
    assert drag.move(75) == pytest.approx(2)


def test_multiplicative_drag_fine_distance() -> None:
    """Shiftの切り替え後だけ移動距離を10分の1として計算する。"""
    drag = MultiplicativeDrag()
    assert drag.move(75) == pytest.approx(math.sqrt(2))
    assert drag.move(750, fine=True) == pytest.approx(2.0)
    assert drag.move(-150) == pytest.approx(1.0)


def test_extreme_distance() -> None:
    """表現範囲を超える移動でも有限値を返し、往復で開始位置に戻る。"""
    add = AdditiveDrag(float_steps(1e308))
    assert add.move(20) == (float_info.max,)
    assert add.move(-20) == (0.0,)
    scale = MultiplicativeDrag(pixels_per_doubling=1e-323)
    assert scale.move(1) == float_info.max
    assert scale.move(-2) == float_info.min
    assert scale.move(1) == 1.0


@pytest.mark.parametrize(
    "minimum, maximum", [(0.25, 3.0), (float_info.min, float_info.max)]
)
def test_multiplicative_drag_limits(minimum: float, maximum: float) -> None:
    """極端な移動でも共通範囲に収め、開始位置に戻れば等倍に戻す。"""
    drag = MultiplicativeDrag(minimum=minimum, maximum=maximum)
    drag.select(-2 * drag.row_height)
    assert drag.move(1_000_000) == maximum
    assert drag.move(-2_000_000) == minimum
    assert drag.move(1_000_000) == 1.0
