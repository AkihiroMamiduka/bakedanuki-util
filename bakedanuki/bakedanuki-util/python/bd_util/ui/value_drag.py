# coding: utf-8
"""属性名のドラッグ方向を判定し、値編集の操作量を通知する。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TypeVar

from . import qt
from ._drag import DragController, DragState, ValueDragField, ValueDragMode
from .binding.bool.view.combo_box import BoolComboBox
from .binding.float._validation import require_float

__all__ = ["ValueDrag", "ValueDragField", "ValueDragMode"]

_Key = TypeVar("_Key")
_LEFT = qt.Qt.MouseButton.LeftButton


def _positive(value: float, name: str) -> float:
    """操作の判定と感度には有限の正数だけを使う。"""
    number = require_float(value, name)
    if number <= 0:
        raise ValueError(f"{name}には正の値を指定してください")
    return number


class ValueDrag(DragController):
    """属性名での左ドラッグを選択と値編集に振り分け、中ドラッグで倍率を通知する。

    `started(key, mode)` の後、`step` と `enum` は `steps_changed` で
    開始時からの段数、`bool` は `bool_changed` で真偽値または開始値に
    戻す `None`、`multiply` は `factor_changed` で正の倍率を渡す。
    解放時の `finished` または中断時の `cancelled` で編集を終了する。

    値の反映と復元は利用側で行う。クリックと縦ドラッグでは通知を送らず、
    押下を元の名前欄へ渡す。値欄には入力の監視を取り付けない。
    """

    started = qt.Signal(object, str)
    steps_changed = qt.Signal(int)
    bool_changed = qt.Signal(object)

    def __init__(
        self,
        parent: qt.QWidget,
        *,
        threshold: float = 6,
        horizontal_ratio: float = 1.5,
        pixels_per_step: float = 10,
        fine_pixels_per_step: float = 100,
        bool_threshold: float = 10,
        pixels_per_doubling: float = 150,
        fine_pixels_per_doubling: float = 1500,
    ) -> None:
        """方向を決める条件と、各操作の感度を論理ピクセル単位で設定する。

        Args:
            parent: 登録する行を含むウィジェット。
            threshold: 左押下から方向を判定するまでの距離。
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
        self._threshold = _positive(threshold, "threshold")
        self._ratio = _positive(horizontal_ratio, "horizontal_ratio")
        self._step = _positive(pixels_per_step, "pixels_per_step")
        self._fine_step = _positive(
            fine_pixels_per_step, "fine_pixels_per_step"
        )
        self._bool_threshold = _positive(bool_threshold, "bool_threshold")
        self._replaying = False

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
        self.started.emit(key, "multiply")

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
        self.started.emit(drag.row.key, drag.mode)

    def _update(self, drag: DragState, event: qt.QtGui.QMouseEvent) -> bool:
        """左押下の方向を一度だけ判定し、解放まで同じ操作を続ける。"""
        if drag.mode == "multiply":
            return super()._update(drag, event)
        point = event.globalPosition().toPoint()
        dx = point.x() - drag.origin.x()
        if drag.mode is None:
            dy = point.y() - drag.origin.y()
            pending = dx * dx + dy * dy < self._threshold * self._threshold
            if pending and event.type() == qt.QEvent.Type.MouseMove:
                return True
            if pending or abs(dx) < self._ratio * abs(dy):
                self._pass_to_selection(drag)
                return False
            self._start_horizontal(drag)
            if self._drag is not drag:
                return True

        if drag.mode == "bool":
            self._update_bool(drag, point, dx)
        else:
            drag.advance(
                point,
                bool(event.modifiers() & qt.Qt.KeyboardModifier.ShiftModifier),
            )
            self._update_steps(drag, point)
        return True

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
