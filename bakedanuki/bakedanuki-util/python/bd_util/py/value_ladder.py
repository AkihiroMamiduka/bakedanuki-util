# coding: utf-8
"""ドラッグ中に一時的に選ぶ刻み幅と感度から、開始値に対する変化量を求める。"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from sys import float_info
from typing import Final, Generic, TypeVar

__all__ = [
    "AdditiveDrag",
    "DEFAULT_HYSTERESIS",
    "DEFAULT_ROW_HEIGHT",
    "MultiplicativeDrag",
    "StepLadder",
    "angle_steps",
    "float_steps",
    "int_steps",
]

DEFAULT_ROW_HEIGHT: Final[int] = 72
DEFAULT_HYSTERESIS: Final[int] = 6

_T = TypeVar("_T", int, float)
_MIN_STEP = 1e-323
_INT_MAX = 2**31 - 1
_DEGREES = (360.0, 180.0, 90.0, 60.0, 45.0, 30.0, 15.0, 5.0, 1.0)


def _positive(value: float, name: str) -> float:
    """真偽値を除き、正の有限値だけを受け付ける。"""
    if type(value) not in (int, float):
        raise TypeError(f"{name}には数値を指定してください")
    if not 0 < value <= float_info.max:
        raise ValueError(f"{name}には正の有限値を指定してください")
    return float(value)


def _step(value: float) -> float:
    """小数のStep欄で扱える最小値を守る。"""
    step = _positive(value, "step")
    if step < _MIN_STEP:
        raise ValueError(f"stepは{_MIN_STEP}以上にしてください")
    return step


@dataclass(frozen=True, slots=True)
class StepLadder(Generic[_T]):
    """ドラッグ開始時に決めた候補と開始位置を保持する。

    Attributes:
        values: 上から降順に並べた同じ型の正の刻み幅または感度。
        start_index: 開始時の段。最上段を0とする。
    """

    values: tuple[_T, ...]
    start_index: int

    def __post_init__(self) -> None:
        """開始位置と、重複のない降順の候補を検証する。"""
        if type(self.start_index) is not int:
            raise TypeError("開始段には整数を指定してください")
        if not 0 <= self.start_index < len(self.values):
            raise ValueError("開始段が候補の範囲外です")
        previous = math.inf
        for value in self.values:
            if type(value) is not type(self.values[0]):
                raise TypeError("各段の候補の型を揃えてください")
            if _positive(value, "候補") >= previous:
                raise ValueError("候補は降順に指定してください")
            previous = value

    def at(self, offset: int) -> _T:
        """開始段から下を正に `offset` 段移動し、両端で止めた候補を返す。"""
        index = max(0, min(len(self.values) - 1, self.start_index + offset))
        return self.values[index]


def float_steps(step: float) -> StepLadder[float]:
    """小数の `step` を基準に10倍・1/10倍ずつ上下最大3段を作る。

    Args:
        step: 表示単位での有限な刻み幅。最小値は `1e-323`。
    """
    # 十進の係数を保ち、上下限を超える段を端数の候補に置き換えない
    step = _step(step)
    value = Fraction(str(step)) * 1000
    values: list[float] = []
    for _ in range(7):
        if value <= float_info.max:
            candidate = float(value)
            if candidate >= _MIN_STEP:
                values.append(candidate)
        value /= 10
    return StepLadder(tuple(values), values.index(step))


def int_steps(step: int) -> StepLadder[int]:
    """整数の `step` から上下最大3段を作り、下方向は整数除算で1まで下げる。

    Args:
        step: 1以上、符号付き32ビット整数の最大値以下の刻み幅。
    """
    if type(step) is not int:
        raise TypeError("stepには整数を指定してください")
    if not 1 <= step <= _INT_MAX:
        raise ValueError(f"stepは1以上{_INT_MAX}以下にしてください")
    upper = tuple(
        step * scale for scale in (1000, 100, 10) if step * scale <= _INT_MAX
    )
    lower = [step]
    while len(lower) < 4 and lower[-1] > 1:
        lower.append(max(1, lower[-1] // 10))
    return StepLadder((*upper, *lower), len(upper))


def angle_steps(step: float, *, radians: bool = False) -> StepLadder[float]:
    """角度の既定候補に現在の `step` を重複なく挿入する。

    Args:
        step: 表示単位での有限な刻み幅。最小値は `1e-323`。
        radians: `True` なら既定候補を度からラジアンに換算する。
    """
    step = _step(step)
    presets = map(math.radians, _DEGREES) if radians else _DEGREES
    values = tuple(sorted({*presets, step}, reverse=True))
    return StepLadder(values, values.index(step))


class _LadderDrag(Generic[_T]):
    """操作元の段選択と通常・微調整の移動距離の換算を共通化する。"""

    def __init__(
        self,
        ladder: StepLadder[_T],
        row_height: int,
        hysteresis: int,
        pixels: float,
        fine_pixels: float,
    ) -> None:
        """初期位置を固定し、横移動を共通の整数単位で積算できるようにする。"""
        if type(row_height) is not int or type(hysteresis) is not int:
            raise TypeError("段の高さと遊びには整数を指定してください")
        if not 0 <= 2 * hysteresis < row_height:
            raise ValueError("遊びは0以上、段の高さの半分未満にしてください")
        self._height = row_height
        self._hysteresis = hysteresis
        self._ladder = ladder
        self._index = ladder.start_index

        # Shiftの押下・解放を繰り返しても1段未満の距離を失わないようにする
        normal = Fraction(str(_positive(pixels, "通常の移動距離")))
        fine = Fraction(str(_positive(fine_pixels, "微調整の移動距離")))
        self._normal = normal.denominator * fine.numerator
        self._fine = fine.denominator * normal.numerator
        self._unit = normal.numerator * fine.numerator

    def _travel(self, dx: int, fine: bool) -> int:
        """今回分の横移動を、通常・微調整で共通の単位に換算する。"""
        if type(dx) is not int:
            raise TypeError("横移動には整数を指定してください")
        return dx * (self._fine if fine else self._normal)

    @property
    def ladder(self) -> StepLadder[_T]:
        """操作元に表示する候補と開始段を返す。"""
        return self._ladder

    @property
    def index(self) -> int:
        """現在の選択段を最上段が0の位置で返す。"""
        return self._index

    @property
    def row_height(self) -> int:
        """段の選択に使う1段の高さを論理pxで返す。"""
        return self._height

    def select(self, dy: int) -> int:
        """開始位置からの縦移動で段を選び、横移動の結果は保つ。

        Args:
            dy: 開始位置から下を正とする論理pxの距離。

        Returns:
            操作元の新しい選択段。最上段を0とする。
        """
        if type(dy) is not int:
            raise TypeError("縦移動には整数を指定してください")

        # 開始段から離れるときは半段で切り替え、戻るときだけ境界に遊びを置く
        direction = -1 if dy < 0 else 1
        start = self.ladder.start_index
        rows = (abs(dy) + self._height // 2) // self._height
        boundary = (rows + 0.5) * self._height
        returning = (self.index - start) * direction > rows
        if returning and abs(dy) > boundary - self._hysteresis:
            rows += 1
        self._index = max(
            0, min(len(self.ladder.values) - 1, start + direction * rows)
        )
        return self._index


def _delta(step: _T, total: Fraction) -> _T:
    """整数は整数を保ち、小数の増減量が表現範囲を越えた場合は端で止める。"""
    if isinstance(step, int):
        return int(total)
    try:
        return float(total)
    except OverflowError:
        return float_info.max if total > 0 else -float_info.max


class AdditiveDrag(_LadderDrag[_T]):
    """各行の開始Stepを基準に、区間ごとの増減量を合算する。"""

    def __init__(
        self,
        primary: StepLadder[_T],
        *others: StepLadder[_T],
        row_height: int = DEFAULT_ROW_HEIGHT,
        hysteresis: int = DEFAULT_HYSTERESIS,
        pixels_per_step: float = 10,
        fine_pixels_per_step: float = 100,
    ) -> None:
        """操作元と同じ型・単位の行を、増減量0から動かす。

        Args:
            primary: 操作元の候補。
            *others: 同時に編集する各行の候補。開始段は行ごとに決める。
            row_height: 1段の高さ。正の論理px数で、既定は72。
            hysteresis: 境界を戻るときの遊び。0以上、半段未満の論理px数で、
                既定は6。
            pixels_per_step: 通常時に1 Step動かす正の論理px数。
            fine_pixels_per_step: 微調整時に1 Step動かす正の論理px数。
        """
        super().__init__(
            primary,
            row_height,
            hysteresis,
            pixels_per_step,
            fine_pixels_per_step,
        )
        self._rows: tuple[StepLadder[_T], ...] = (primary, *others)
        self._distance = 0
        self._count = 0
        self._increments: tuple[Fraction, ...] = ()
        self._totals = (Fraction(0),) * len(self._rows)
        self._deltas: tuple[_T, ...] = tuple(
            _delta(row.at(0), zero)
            for row, zero in zip(self._rows, self._totals)
        )

    @property
    def deltas(self) -> tuple[_T, ...]:
        """操作元、他の行の順で各行の開始値に加える累積増減量を返す。"""
        return self._deltas

    def select(self, dy: int) -> int:
        """開始位置から下を正に `dy` 論理px移動し、操作元の選択段を返す。

        実際に段が変わったときだけ、1 Step未満の横移動を破棄する。
        """
        previous = self.index
        index = super().select(dy)
        if index != previous:
            self._distance = 0
            self._count = 0
            self._increments = ()
        return index

    def move(self, dx: int, *, fine: bool = False) -> tuple[_T, ...]:
        """横移動を加え、各行の累積増減量を `deltas` と同じ順で返す。

        Args:
            dx: 前回からの横移動。右が正の論理px数。
            fine: `True` なら今回の移動に微調整用の感度を使う。
        """
        # 同じ段での往復は区間開始からの距離で判定し、0方向に切り捨てる
        self._distance += self._travel(dx, fine)
        count = abs(self._distance) // self._unit
        if self._distance < 0:
            count = -count
        change = count - self._count
        if not change:
            return self.deltas

        # 実際に動かした段だけ十進の係数を求め、同じ段の移動中は再利用する
        if not self._increments:
            offset = self.index - self.ladder.start_index
            self._increments = tuple(
                Fraction(str(row.at(offset))) for row in self._rows
            )
        self._count = count
        self._totals = tuple(
            total + change * step
            for total, step in zip(self._totals, self._increments)
        )
        self._deltas = tuple(
            _delta(row.values[0], total)
            for row, total in zip(self._rows, self._totals)
        )
        return self.deltas


class MultiplicativeDrag(_LadderDrag[int]):
    """2倍・10倍・100倍の感度を切り替え、全行に適用する倍率を求める。"""

    def __init__(
        self,
        *,
        minimum: float = float_info.min,
        maximum: float = float_info.max,
        row_height: int = DEFAULT_ROW_HEIGHT,
        hysteresis: int = DEFAULT_HYSTERESIS,
        pixels_per_doubling: float = 150,
        fine_pixels_per_doubling: float = 1500,
    ) -> None:
        """感度を最下段の2倍に合わせ、適用倍率1から始める。

        Args:
            minimum: 適用可能な倍率の下限。0より大きく1以下。
            maximum: 適用可能な倍率の上限。1以上の有限値。
            row_height: 1段の高さ。正の論理px数で、既定は72。
            hysteresis: 境界を戻るときの遊び。0以上、半段未満の論理px数で、
                既定は6。
            pixels_per_doubling: 通常時に選択段の倍率を掛ける正の論理px数。
            fine_pixels_per_doubling: 微調整時に同じ倍率を掛ける正の論理px数。
        """
        super().__init__(
            StepLadder((100, 10, 2), 2),
            row_height,
            hysteresis,
            pixels_per_doubling,
            fine_pixels_per_doubling,
        )
        self._minimum = _positive(minimum, "minimum")
        self._maximum = _positive(maximum, "maximum")
        if not self._minimum <= 1 <= self._maximum:
            raise ValueError("1を含む倍率の範囲を指定してください")
        self._twos = 0
        self._tens = 0
        self._factor = 1.0

    @property
    def factor(self) -> float:
        """共通の範囲に収めた、開始値に掛ける正の倍率を返す。"""
        return self._factor

    def move(self, dx: int, *, fine: bool = False) -> float:
        """横移動を加え、全行で使える累積倍率を返す。

        Args:
            dx: 前回からの横移動。右が正の論理px数。
            fine: `True` なら今回の移動に微調整用の感度を使う。
        """
        # 100倍は10倍の2回分。倍率を制限した後も元の距離から計算し直す
        distance = self._travel(dx, fine)
        base = self.ladder.values[self.index]
        if base == 2:
            self._twos += distance
        else:
            self._tens += distance * (2 if base == 100 else 1)

        self._factor = max(self._minimum, min(self._maximum, self._scale()))
        return self.factor

    def _scale(self) -> float:
        """感度ごとの距離から、途中の倍率を丸めずに積を求める。"""
        if (
            abs(self._twos) < (1 - float_info.min_exp) * self._unit
            and abs(self._tens) < float_info.max_10_exp * self._unit
        ):
            twos = self._twos / self._unit
            tens = self._tens / self._unit
            return 2.0**twos * 10.0**tens

        # 片方の累乗が表現範囲を超える場合は逆向きの移動を先に相殺する
        combined = self._twos + Fraction(math.log2(10)) * self._tens
        exponent = combined / self._unit
        if exponent < float_info.min_exp - float_info.mant_dig:
            return self._minimum
        power = float(min(exponent, float_info.max_exp))
        return self._maximum if power >= float_info.max_exp else 2.0**power
