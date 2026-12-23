# coding: utf-8
"""属性名のドラッグ方向を判定し、値編集の操作量を通知する。"""

from __future__ import annotations

from collections.abc import Mapping
from math import floor, log10, ulp
from typing import TypeVar

from ..py.value_ladder import (
    DEFAULT_HYSTERESIS,
    DEFAULT_ROW_HEIGHT,
    AdditiveDrag,
    MultiplicativeDrag,
    StepLadder,
)
from . import qt
from ._drag import (
    DragAxisLock,
    DragController,
    DragDirection,
    DragState,
    ValueDragField,
    ValueDragMode,
    positive_distance,
)
from ._ladder_text import current_text
from .binding.bool.view.combo_box import BoolComboBox
from .binding.float._validation import require_float
from .binding.float.view.spin_box import FloatSpinBox
from .value_ladder import ValueLadder

__all__ = ["ValueDrag", "ValueDragField", "ValueDragMode"]

_Key = TypeVar("_Key")
_Number = TypeVar("_Number", int, float)
_LEFT = qt.Qt.MouseButton.LeftButton


class ValueDrag(DragController):
    """属性名での左ドラッグを選択と値編集に振り分け、中ドラッグで倍率を通知する。

    `started(key, mode)` の後、`step` と `enum` は `steps_changed` で
    開始時からの段数、`bool` は `bool_changed` で真偽値または開始値に
    戻す `None`、`multiply` は `factor_changed` で正の倍率を渡す。
    解放時の `finished` または中断時の `cancelled` で編集を終了する。

    Step欄のある数値行では `started` の受信中に `set_step_ladders` または
    `enable_multiplier_ladder` を呼ぶと、今回の操作だけ上下で段を選べる。
    ラダーでは横移動中は値だけ、縦移動中は段だけを変更し、静止後に方向を再判定する。
    加算ラダーは `steps_changed` に代えて `deltas_changed` で各行の
    累積増減量を渡す。乗算ラダーは `factor_changed` をそのまま使う。
    通知の受信中に操作元の値欄へ反映した値が情報窓の現在値になる。

    値の反映と復元は利用側で行う。クリックと縦ドラッグでは通知を送らず、
    押下を元の名前欄へ渡す。値欄には入力の監視を取り付けない。
    """

    started = qt.Signal(object, str)
    steps_changed = qt.Signal(int)
    deltas_changed = qt.Signal(object)
    bool_changed = qt.Signal(object)

    def __init__(
        self,
        parent: qt.QWidget,
        *,
        threshold: float = DragDirection.THRESHOLD,
        horizontal_ratio: float = DragDirection.HORIZONTAL_RATIO,
        pixels_per_step: float = 10,
        fine_pixels_per_step: float = 100,
        bool_threshold: float = 10,
        pixels_per_doubling: float = 150,
        fine_pixels_per_doubling: float = 1500,
    ) -> None:
        """方向を決める条件と、各操作の感度を論理ピクセル単位で設定する。

        Args:
            parent: 登録する行を含むウィジェット。
            threshold: 左押下時とラダーの方向判定に必要な移動距離。
            horizontal_ratio: 横判定に必要な縦移動に対する横移動の比率。
            pixels_per_step: 数値または列挙を1段動かす距離。
            fine_pixels_per_step: Shift 中に1段動かす距離。
            bool_threshold: 真偽値を指定する左右それぞれの距離。
            pixels_per_doubling: 数値を2倍にする距離。
            fine_pixels_per_doubling: Shift 中に2倍にする距離。

        Raises:
            TypeError: 数値以外を指定した場合。
            ValueError: 距離や比率が有限の正数でない場合。
        """
        super().__init__(
            parent,
            pixels_per_doubling=pixels_per_doubling,
            fine_pixels_per_doubling=fine_pixels_per_doubling,
            indicator_name="bdValueDragIndicator",
        )
        self._direction = DragDirection(threshold, horizontal_ratio)
        self._axis_lock = DragAxisLock(self, self._direction)
        self._axis_lock.unlocked.connect(self._clear_direction)
        self._step = positive_distance(pixels_per_step, "pixels_per_step")
        self._fine_step = positive_distance(
            fine_pixels_per_step, "fine_pixels_per_step"
        )
        self._bool_threshold = positive_distance(
            bool_threshold, "bool_threshold"
        )
        self._replaying = False
        self._starting: DragState | None = None
        self._ladder: (
            AdditiveDrag[int] | AdditiveDrag[float] | MultiplicativeDrag | None
        ) = None
        self._popup: ValueLadder | None = None
        self._show_current = True
        self._extra_decimals = 0
        self._notifying_deltas: DragState | None = None
        self._applied_delta: int | float | None = None

    @property
    def mode(self) -> ValueDragMode | None:
        """編集中の操作を返し、未操作や左押下の判定待ちでは `None` を返す。"""
        return self._drag.mode if self._drag is not None else None

    def set_rows(
        self, rows: Mapping[_Key, tuple[qt.QWidget, ValueDragField]]
    ) -> None:
        """操作中ならキャンセルし、値編集を受け付ける名前欄を入れ替える。

        `AttributeRowSelection` と併用するときは選択を先に登録する。
        `QCheckBox` と `BoolComboBox` は真偽値、他のコンボは列挙として扱う。

        Args:
            rows: 行のキーと、名前欄・値欄の組。空の辞書で監視を解除する。

        Raises:
            TypeError: 数値、真偽値、列挙以外の値欄を指定した場合。
            ValueError: 親の範囲外、または重複した部品を指定した場合。
        """
        self._register(rows, include_spin=False)

    def _require_start(self, mode: ValueDragMode) -> DragState:
        """入力を適用した後で開始時の候補や感度が入れ替わるのを防ぐ。"""
        drag = self._starting
        if drag is None or self._drag is not drag or drag.mode != mode:
            raise RuntimeError(f"{mode}の開始通知中に指定してください")
        if self._ladder is not None:
            raise RuntimeError("ラダーは操作ごとに一度だけ指定できます")
        return drag

    def set_step_ladders(
        self,
        primary: StepLadder[_Number],
        *others: StepLadder[_Number],
        row_height: int = DEFAULT_ROW_HEIGHT,
        hysteresis: int = DEFAULT_HYSTERESIS,
        show_current: bool = True,
    ) -> None:
        """`step` の開始通知中に今回の加算で使う候補を指定する。

        `deltas_changed` は操作元、他の行の順のタプルを通知する。
        対象の選別と単位換算は利用側で行い、Step欄の値は変更しない。

        Args:
            primary: 操作元の表示単位で作った候補。
            *others: 同じ型・単位で同時に動かす各行の候補。
            row_height: 1段の標準高。正の論理px数で、既定は24。
            hysteresis: 境界を戻るときの遊び。0以上、半段未満の論理px数で、
                既定は3。
            show_current: `False` で操作元の現在値を省き、増減量だけを表示する。

        Raises:
            RuntimeError: 開始通知中でない場合、または設定済みの場合。
            TypeError: 操作元と候補で整数・小数の型が異なる場合。
        """
        drag = self._require_start("step")
        kind = int if isinstance(drag.row.field, qt.QSpinBox) else float
        if any(type(row.at(0)) is not kind for row in (primary, *others)):
            raise TypeError("操作元と同じ型の刻み幅を指定してください")
        self._ladder = AdditiveDrag(
            primary,
            *others,
            row_height=row_height,
            hysteresis=hysteresis,
            pixels_per_step=self._step,
            fine_pixels_per_step=self._fine_step,
        )
        self._show_current = show_current

    def set_applied_delta(self, delta: int | float) -> None:
        """`deltas_changed` の受信中に、範囲制限後の増減量を表示に反映する。

        次の増減量を通知するまで表示を保つ。他の行の計算や累積値には影響しない。

        Args:
            delta: 操作元に適用した開始値からの増減量。表示単位で指定する。

        Raises:
            RuntimeError: 加算ラダーの増減量を通知している間でない場合。
        """
        if self._drag is None or self._notifying_deltas is not self._drag:
            raise RuntimeError("deltas_changedの受信中に指定してください")
        self._applied_delta = (
            delta if type(delta) is int else require_float(delta, "delta")
        )

    def enable_multiplier_ladder(
        self,
        *,
        row_height: int = DEFAULT_ROW_HEIGHT,
        hysteresis: int = DEFAULT_HYSTERESIS,
        show_current: bool = True,
    ) -> None:
        """`multiply` の開始通知中に、今回の倍率編集で感度3段を有効にする。

        `set_factor_range` はこのメソッドの前後どちらでも指定できる。

        Args:
            row_height: 1段の標準高。正の論理px数で、既定は24。
            hysteresis: 境界を戻るときの遊び。0以上、半段未満の論理px数で、
                既定は3。
            show_current: `False` で操作元の現在値を省き、倍率だけを表示する。

        Raises:
            RuntimeError: 開始通知中でない場合、または設定済みの場合。
        """
        self._require_start("multiply")
        # 計算側では正の最小値まで保持し、共通範囲は通知時に適用する
        self._ladder = MultiplicativeDrag(
            minimum=ulp(0.0),
            row_height=row_height,
            hysteresis=hysteresis,
            pixels_per_doubling=self._normal,
            fine_pixels_per_doubling=self._fine,
        )
        self._show_current = show_current

    def _current_text(self, field: ValueDragField) -> str:
        """通知先が反映した操作元の値を、シーンを照会せずに表示単位で読む。"""
        if not self._show_current:
            return ""
        if isinstance(field, FloatSpinBox):
            # 値欄の表示桁数では最小の段が消える場合に、反映後の値から桁を補う
            model = field.view_model
            presentation = model.presentation
            if self._extra_decimals:
                value = round(
                    presentation.to_display(model.value.value),
                    self._extra_decimals,
                )
            else:
                value = field.value()
                # 乗算で値欄の表示桁を下回っても、符号と大きさは残す
                if value == 0 and isinstance(self._ladder, MultiplicativeDrag):
                    raw = presentation.to_display(model.value.value)
                    return current_text(raw, precision=3) + presentation.suffix
            return current_text(value) + presentation.suffix
        if isinstance(field, (qt.QSpinBox, qt.QDoubleSpinBox)):
            return field.text()
        return ""

    def _notify_start(self, drag: DragState) -> None:
        """利用側が候補と編集対象を決め、開始を取り消さなかった場合だけ表示する。"""
        self._starting = drag
        try:
            self.started.emit(drag.row.key, drag.mode)
        finally:
            self._starting = None
        if self._drag is not drag or self._ladder is None:
            return
        if self._popup is None or not qt.isValid(self._popup):
            self._popup = ValueLadder(self._parent)
            self.destroyed.connect(self._popup.deleteLater)
        field = drag.row.field
        if (
            not qt.isValid(drag.row.label)
            or not qt.isValid(field)
            or not isinstance(field, (qt.QSpinBox, qt.QDoubleSpinBox))
        ):
            self.cancel()
            return
        suffix = (
            field.view_model.presentation.suffix
            if isinstance(field, FloatSpinBox)
            else field.suffix()
        )
        self._extra_decimals = 0
        if isinstance(field, FloatSpinBox) and isinstance(
            self._ladder, AdditiveDrag
        ):
            smallest = self._ladder.ladder.values[-1]
            if smallest < 10.0 ** -field.decimals():
                self._extra_decimals = 1 - floor(log10(smallest))
        self._axis_lock.begin(drag.origin)
        self._popup.begin(
            drag.origin,
            self._ladder,
            label_left=drag.row.label.mapToGlobal(qt.QPoint()).x(),
            current=self._current_text(field),
            suffix=suffix,
        )

    def _clear_direction(self) -> None:
        """静止時は値や選択段を再計算せず、情報窓の枠を通常表示に戻す。"""
        if (
            self._ladder is not None
            and self._popup is not None
            and qt.isValid(self._popup)
        ):
            self._popup.info.set_direction(None)

    def _hide_indicator(self) -> None:
        """次回は通常操作に戻し、小窓だけを再利用する。"""
        if self._ladder is not None:
            self._axis_lock.finish()
            self._ladder = None
            self._applied_delta = None
            if self._popup is not None and qt.isValid(self._popup):
                self._popup.finish()
        super()._hide_indicator()

    def _accept_left(self, event: qt.QtGui.QMouseEvent) -> bool:
        """押下時に Ctrl か Shift があれば、そのまま既存の選択処理に渡す。"""
        mods = qt.Qt.KeyboardModifier
        return (
            not self._replaying
            and event.type() == qt.QEvent.Type.MouseButtonPress
            and not event.modifiers()
            & (mods.ControlModifier | mods.ShiftModifier)
        )

    def _start_multiplier(self, key: object) -> None:
        """数値行の中押下を倍率編集として通知する。"""
        if self._drag is not None:
            self._notify_start(self._drag)

    def _pass_to_selection(self, drag: DragState) -> None:
        """保留した押下を元の位置で届け、以降の移動と解放は通常の選択に任せる。"""
        self._end(cancel=False)
        label = drag.row.label
        press = qt.QtGui.QMouseEvent(
            qt.QEvent.Type.MouseButtonPress,
            qt.QPointF(label.mapFromGlobal(drag.origin)),
            qt.QPointF(drag.origin),
            _LEFT,
            _LEFT,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        self._replaying = True
        try:
            qt.QApplication.sendEvent(label, press)
        finally:
            self._replaying = False

    def _start_horizontal(self, drag: DragState) -> None:
        """値欄から操作を決め、列挙の開始位置は利用側の反映前に控える。"""
        field = drag.row.field
        if isinstance(field, (qt.QCheckBox, BoolComboBox)):
            drag.mode = "bool"
        elif isinstance(field, qt.QtWidgets.QComboBox):
            drag.mode = "enum"
            drag.enum_index = field.currentIndex()
        else:
            drag.mode = "step"
        self._notify_start(drag)

    def _update(self, drag: DragState, event: qt.QtGui.QMouseEvent) -> bool:
        """左押下の方向を一度だけ判定し、解放まで同じ操作を続ける。"""
        if drag.mode == "multiply" and self._ladder is None:
            return super()._update(drag, event)
        point = event.globalPosition().toPoint()
        dx = point.x() - drag.origin.x()
        if drag.mode is None:
            dy = point.y() - drag.origin.y()
            direction = self._direction.resolve(dx, dy)
            if direction is None and event.type() == qt.QEvent.Type.MouseMove:
                return True
            if direction != "horizontal":
                self._pass_to_selection(drag)
                return False
            self._start_horizontal(drag)
            if self._drag is not drag:
                return True

        fine = bool(event.modifiers() & qt.Qt.KeyboardModifier.ShiftModifier)
        if self._ladder is not None:
            self._update_ladder(drag, point, fine)
        elif drag.mode == "bool":
            self._update_bool(drag, point, dx)
        else:
            drag.advance(point, fine)
            self._update_steps(drag, point)
        return True

    def _update_ladder(
        self, drag: DragState, point: qt.QPoint, fine: bool
    ) -> None:
        """横方向では現在の段で値を計算し、縦方向では選択段だけを変更する。"""
        ladder = self._ladder
        popup = self._popup
        if ladder is None or popup is None:
            return
        dx = self._axis_lock.move(point)
        notified = False

        # 横方向のロックがかかるまで値の計算と通知を行わない
        if dx:
            if isinstance(ladder, MultiplicativeDrag):
                raw = ladder.move(dx, fine=fine)
                factor = max(drag.minimum, min(drag.maximum, raw))
                if factor != drag.factor:
                    drag.factor = factor
                    notified = True
                    self.factor_changed.emit(factor)
            else:
                previous = ladder.deltas
                deltas = ladder.move(dx, fine=fine)
                if deltas != previous:
                    notified = True
                    self._applied_delta = None
                    self._notifying_deltas = drag
                    try:
                        self.deltas_changed.emit(deltas)
                    finally:
                        self._notifying_deltas = None

        # 通知先が行を差し替えたり編集を取り消した場合は再表示しない
        if self._drag is drag:
            if self._axis_lock.axis == "vertical":
                ladder.select(popup.selection_delta(point))
            result = (
                drag.factor if drag.mode == "multiply" else self._applied_delta
            )
            if notified and not qt.isValid(drag.row.field):
                self.cancel()
                return
            current = (
                self._current_text(drag.row.field)
                if notified
                else popup.info.current_text
            )
            popup.display(
                point,
                result=result,
                current=current,
                direction=self._axis_lock.axis,
            )

    def _update_bool(self, drag: DragState, point: qt.QPoint, dx: int) -> None:
        """中央へ戻ったら対象ごとの開始値を復元するよう通知する。"""
        side = 0 if abs(dx) < self._bool_threshold else (1 if dx > 0 else -1)
        self._display(point, {-1: "OFF", 0: "元の値", 1: "ON"}[side])
        if side != drag.steps:
            drag.steps = side
            self.bool_changed.emit(None if side == 0 else side > 0)

    def _update_steps(self, drag: DragState, point: qt.QPoint) -> None:
        """小数段を開始位置の方向へ切り捨て、列挙の表示だけを両端に制限する。"""
        # 感度別に除算すると、1.4段から0.4段戻した位置が1段を下回る
        distance = drag.normal_dx * self._fine_step + drag.fine_dx * self._step
        steps = int(distance / (self._step * self._fine_step))
        field = drag.row.field
        if isinstance(field, qt.QtWidgets.QComboBox):
            index = max(0, min(field.count() - 1, drag.enum_index + steps))
            text = field.itemText(index)
        else:
            text = f"{steps:+d} Step"
        self._display(point, text)
        if steps != drag.steps:
            drag.steps = steps
            self.steps_changed.emit(steps)
