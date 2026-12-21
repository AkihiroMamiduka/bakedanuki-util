# coding: utf-8
"""ラダーの候補と累積変化量の数値表記を検証する。"""

import math

from bd_util.py.value_ladder import angle_steps, float_steps
from bd_util.ui._ladder_text import candidate_texts, current_text, result_text


def test_step_labels() -> None:
    """刻み幅の係数と整数の桁を保ち、短い小数を指数表記にしない。"""
    values = float_steps(0.06).values
    assert candidate_texts(values, multiply=False) == (
        "60",
        "6",
        "0.6",
        "0.06",
        "0.006",
        "0.0006",
        "0.00006",
    )
    assert candidate_texts((2**31 - 1, 25, 1), multiply=False) == (
        "2147483647",
        "25",
        "1",
    )


def test_small_steps() -> None:
    """通常表記が長くなる極小値は、指数で桁の違いを明示する。"""
    values = float_steps(1e-323).values
    texts = candidate_texts(values, multiply=False)
    assert all("e" in text for text in texts)
    assert tuple(map(float, texts)) == values


def test_close_angles() -> None:
    """丸めると同じ表示になる角度も、ほかの段を長くせずに区別する。"""
    step = math.nextafter(math.pi, math.inf)
    values = angle_steps(step, radians=True).values
    labels = candidate_texts(values, multiply=False)
    assert len(set(labels)) == len(values) == 10
    assert tuple(map(float, labels[1:3])) == (step, math.pi)
    assert labels[0] == "6.28319"


def test_current_value() -> None:
    """現在値は細かい刻みを残し、余分なゼロや計算誤差を見せない。"""
    assert current_text(45.0) == "45"
    assert current_text(-0.0) == "0"
    assert current_text(0.1 + 0.2) == "0.3"
    assert current_text(-0.00006) == "-0.00006"
    assert current_text(1234.000006) == "1234.000006"


def test_additive_results() -> None:
    """増減の符号を示し、浮動小数点の余分な桁と負のゼロを除く。"""
    assert result_text(0.186, multiply=False) == "+0.186"
    assert result_text(-0.06, multiply=False) == "-0.06"
    assert result_text(0.1 + 0.2, multiply=False) == "+0.3"
    assert result_text(-0.0, multiply=False) == "0"


def test_multiplicative_labels() -> None:
    """候補の感度と現在の適用倍率を区別し、極小倍率もゼロと区別する。"""
    labels = candidate_texts((100, 10, 2), multiply=True)
    assert labels == ("×100", "×10", "×2")
    assert result_text(1.0, multiply=True) == "×1.000"
    assert result_text(20, multiply=True) == "×20.000"
    assert result_text(1e-12, multiply=True) == "×1e-12"
