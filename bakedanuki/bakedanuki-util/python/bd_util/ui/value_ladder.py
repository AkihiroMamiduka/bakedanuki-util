# coding: utf-8
"""ドラッグ中の刻み幅と感度、開始値からの変化を表示する。"""

from __future__ import annotations

from math import ceil
from typing import TypeAlias, cast

from ..py.value_ladder import AdditiveDrag, MultiplicativeDrag
from . import qt
from ._ladder_text import candidate_texts, result_text

__all__ = ["ValueLadder"]

_Drag: TypeAlias = AdditiveDrag[int] | AdditiveDrag[float] | MultiplicativeDrag
_CURSOR_GAP = 14
_PADDING = 8


def _available_area(point: qt.QPoint, owner: qt.QWidget) -> qt.QRect:
    """画面間の隙間では親と同じ画面の作業領域を使う。"""
    screen = cast(
        qt.QtGui.QScreen | None, qt.QtGui.QGuiApplication.screenAt(point)
    )
    return (screen or owner.screen()).availableGeometry()


def _units_center(metrics: qt.QtGui.QFontMetricsF, text: str) -> float:
    """符号と整数部を実測し、文字列の左端から1の位の中心までの距離を返す。"""
    integer = text.partition("e")[0].partition(".")[0]
    return (
        metrics.horizontalAdvance(integer[:-1])
        + metrics.horizontalAdvance(integer[-1]) / 2
    )


class ValueLadder(qt.QWidget):
    """操作元の横で候補と累積変化量を示す入力透過の小窓。

    親ごとに作って再利用し、開始時に `begin`、移動時に `display`、
    確定・取消時に `finish` を呼ぶ。入力の監視や値の変更は行わない。
    """

    def __init__(self, parent: qt.QWidget) -> None:
        """親とともに破棄され、キーボードとマウスの操作を奪わない小窓を作る。"""
        super().__init__(parent)
        flags = qt.Qt.WindowType
        self.setWindowFlags(
            flags.ToolTip
            | flags.FramelessWindowHint
            | flags.WindowDoesNotAcceptFocus
            | flags.WindowTransparentForInput
        )
        self.setAttribute(qt.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(qt.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(qt.Qt.WidgetAttribute.WA_WindowPropagation)
        self.setFocusPolicy(qt.Qt.FocusPolicy.NoFocus)
        self.setObjectName("bdValueLadder")
        self._drag: _Drag | None = None
        self._texts: tuple[str, ...] = ()
        self._offsets: tuple[float, ...] = ()
        self._index = -1
        self._result: int | float | None = None
        self._result_text = ""
        self._area = qt.QRect()
        self._origin_y = 0
        self._top = 0
        self._center_y = 0
        self._pending = False
        self._height = 0
        self._label_font = qt.QFont()
        self._result_font = qt.QFont()
        self._result_metrics = qt.QtGui.QFontMetricsF(self._result_font)

    @property
    def texts(self) -> tuple[str, ...]:
        """上から順に各段に表示する文字列を返す。"""
        return self._texts

    @property
    def result_text(self) -> str:
        """最下部に表示する累積増減量または倍率の文字列を返す。"""
        return self._result_text

    def row_rect(self, index: int) -> qt.QRect:
        """最上段を0として `index` 段目の表示範囲を小窓内の座標で返す。"""
        if not 0 <= index < len(self._texts):
            raise IndexError("段が候補の範囲外です")
        return qt.QRect(
            1, 1 + self._height * index, self.width() - 2, self._height
        )

    def begin(self, origin: qt.QPoint, drag: _Drag) -> None:
        """操作元の開始段を押下位置の高さに合わせ、候補を表示する。

        Args:
            origin: ドラッグ開始位置のグローバル座標。
            drag: 開始時の候補と現在の計算結果を持つ加算または乗算。
        """
        self.ensurePolished()
        self._drag = drag
        self._origin_y = origin.y()
        self._texts = candidate_texts(
            drag.ladder.values, multiply=isinstance(drag, MultiplicativeDrag)
        )
        self._index = -1
        self._result = None
        self._result_text = ""
        self._layout_rows(_available_area(origin, self), drag)
        self.display(origin)
        if not self.isVisible():
            self.show()

    def _layout_rows(self, area: qt.QRect, drag: _Drag) -> None:
        """各段と下部の1行を画面内に収め、1の位の左右に必要な幅を確保する。"""
        self._area = area
        count = len(self._texts) + 1
        self._label_font = self.font()
        self._height = min(
            max(drag.row_height, self.fontMetrics().height() + 4),
            max(1, (area.height() - 2) // count),
        )
        if self.fontMetrics().height() > self._height:
            self._label_font.setPixelSize(max(1, self._height * 3 // 4))
        self._result_font = qt.QFont(self._label_font)
        self._result_font.setBold(True)

        # 等幅フォントに限らず、乗算記号や小数点を含む各候補を中央で揃える
        metrics = qt.QtGui.QFontMetricsF(self._label_font)
        self._offsets = tuple(
            _units_center(metrics, text) for text in self._texts
        )
        half = max(
            max(offset, metrics.horizontalAdvance(text) - offset)
            for text, offset in zip(self._texts, self._offsets)
        )
        self._result_metrics = qt.QtGui.QFontMetricsF(self._result_font)
        width = ceil(
            max(
                half * 2,
                self._result_metrics.horizontalAdvance("×100.000"),
                self._result_metrics.horizontalAdvance(self._result_text),
            )
        )
        self.setFixedSize(width + 2 * _PADDING, count * self._height + 2)

        # 縦位置は画面ごとに固定し、画面端で補正した分を選択位置にも反映する
        center = 1 + drag.ladder.start_index * self._height + self._height // 2
        bottom = area.bottom() + 1 - self.height()
        self._top = max(area.top(), min(self._origin_y - center, bottom))
        self._center_y = self._top + center
        self._pending = self._index == -1 and self._center_y != self._origin_y
        if self.isVisible():
            self.update()

    def _active_drag(self, point: qt.QPoint) -> _Drag:
        """操作中の計算元を返し、別画面に入った場合だけ配置を見直す。"""
        drag = self._drag
        if drag is None:
            raise RuntimeError("先にbeginでラダーの表示を開始してください")
        if not self._area.contains(point):
            area = _available_area(point, self)
            if area != self._area:
                self._layout_rows(area, drag)
        return drag

    def selection_delta(self, point: qt.QPoint) -> int:
        """グローバル座標を計算部品の `select` に渡せる縦移動量に変換する。

        画面端で小窓を押下位置からずらした場合も、横移動だけで段を変えない。
        最初に半段分動かした後は、表示中の段の高さから選べる。
        """
        drag = self._active_drag(point)
        if self._pending:
            if abs(point.y() - self._origin_y) * 2 < self._height:
                return 0
            self._pending = False
        dy = point.y() - self._center_y
        return round(dy * drag.row_height / self._height)

    def display(
        self, point: qt.QPoint, *, result: int | float | None = None
    ) -> None:
        """カーソルの横へ追従し、変更のあった段と結果を更新する。

        Args:
            point: 現在のカーソルのグローバル座標。
            result: 制約適用後の増減量または倍率。省略時は操作元の計算結果。
        """
        drag = self._active_drag(point)
        multiply = isinstance(drag, MultiplicativeDrag)
        if result is None:
            result = drag.factor if multiply else drag.deltas[0]

        # 選択段が変わっても同じ結果を整形し直さない
        if self._index != drag.index:
            if self._index >= 0:
                self.update(self.row_rect(self._index))
            self._index = drag.index
            self.update(self.row_rect(self._index))
        if result != self._result:
            self._result = result
            text = result_text(result, multiply=multiply)
            if text != self._result_text:
                self._result_text = text
                width = self._result_metrics.horizontalAdvance(text)
                if width > self.width() - 2 * _PADDING:
                    self.setFixedWidth(ceil(width) + 2 * _PADDING)
                self.update(self._footer_rect())

        # 右端ではカーソルの左へ回し、縦移動だけのときは小窓を動かさない
        x = point.x() + _CURSOR_GAP
        right = self._area.right() + 1 - self.width()
        if x > right:
            x = point.x() - self.width() - _CURSOR_GAP
        x = max(self._area.left(), min(x, right))
        if self.x() != x or self.y() != self._top:
            self.move(x, self._top)

    def finish(self) -> None:
        """解放・取消のどちらでも小窓を隠し、今回の候補と計算元を手放す。"""
        self.hide()
        self._drag = None
        self._texts = ()
        self._offsets = ()
        self._result_text = ""
        self._result = None
        self._index = -1

    def _footer_rect(self) -> qt.QRect:
        """累積変化量の表示範囲を返す。"""
        return qt.QRect(
            1, self.height() - 1 - self._height, self.width() - 2, self._height
        )

    def paintEvent(self, event: qt.QtGui.QPaintEvent) -> None:
        """テーマの選択色で段を強調し、累積変化量を下部に分けて描画する。"""
        palette = self.palette()
        palette.setCurrentColorGroup(qt.QPalette.ColorGroup.Active)
        role = qt.QPalette.ColorRole
        divider = palette.color(role.Text)
        divider.setAlpha(28)
        painter = qt.QPainter(self)
        try:
            painter.fillRect(event.rect(), palette.color(role.Mid))
            painter.setFont(self._label_font)
            metrics = painter.fontMetrics()
            baseline = (
                self._height + metrics.ascent() - metrics.descent()
            ) / 2
            for i, text in enumerate(self._texts):
                row = self.row_rect(i)
                if not row.intersects(event.rect()):
                    continue
                selected = i == self._index
                bg = role.Highlight if selected else role.Base
                fg = role.HighlightedText if selected else role.Text
                painter.fillRect(row, palette.color(bg))
                if i and not selected:
                    painter.setPen(divider)
                    painter.drawLine(row.topLeft(), row.topRight())
                painter.setPen(palette.color(fg))
                x = self.width() / 2 - self._offsets[i]
                painter.drawText(qt.QPointF(x, row.y() + baseline), text)

            footer = self._footer_rect()
            if footer.intersects(event.rect()):
                painter.fillRect(footer, palette.color(role.Window))
                painter.setPen(palette.color(role.Mid))
                painter.drawLine(footer.topLeft(), footer.topRight())
                painter.setFont(self._result_font)
                painter.setPen(palette.color(role.WindowText))
                painter.drawText(
                    footer, qt.Qt.AlignmentFlag.AlignCenter, self._result_text
                )
        finally:
            painter.end()
