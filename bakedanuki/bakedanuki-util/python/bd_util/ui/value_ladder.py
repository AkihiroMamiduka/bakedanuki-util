# coding: utf-8
"""ドラッグ中の刻み幅・感度を名前欄の左に固定し、現在値・変化量を別の小窓に表示する。"""

from __future__ import annotations

from collections.abc import Callable
from math import ceil
from typing import TypeAlias, cast

from ..py.value_ladder import AdditiveDrag, MultiplicativeDrag
from . import qt
from ._drag import DragAxis
from ._ladder_text import candidate_texts, result_text

__all__ = ["ValueDragInfo", "ValueLadder"]

_Drag: TypeAlias = AdditiveDrag[int] | AdditiveDrag[float] | MultiplicativeDrag
_CURSOR_GAP = 14
_POPUP_GAP = 6
_BACKGROUND_OPACITY = 0.75
_DIRECTION_COLOR = (112, 202, 255)
_DIRECTION_WIDTH = 2
_PADDING = 8
_MIN_ROW_HEIGHT = 24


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


def _set_font(painter: qt.QPainter, font: qt.QFont) -> None:
    """Qtの版で異なる `setFont` の引数型を `QFont` に絞る。"""
    cast(Callable[[qt.QFont], None], getattr(painter, "setFont"))(font)


def _fill_background(
    painter: qt.QPainter, rect: qt.QRect, color: qt.QColor
) -> None:
    """枠の上に色を重ねても背景の不透明度が増さないように置き換える。"""
    mode = qt.QPainter.CompositionMode
    color.setAlphaF(_BACKGROUND_OPACITY)
    painter.setCompositionMode(mode.CompositionMode_Source)
    painter.fillRect(rect, color)
    painter.setCompositionMode(mode.CompositionMode_SourceOver)


class _DragPopup(qt.QWidget):
    """ドラッグ中の表示に共通する入力透過の小窓。"""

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
        self.setAttribute(qt.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(qt.Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(qt.Qt.WidgetAttribute.WA_WindowPropagation)
        self.setFocusPolicy(qt.Qt.FocusPolicy.NoFocus)


class ValueDragInfo(_DragPopup):
    """カーソルに沿って操作元の現在値と変化量を表示する。

    `display` で表示と更新を兼ね、解放・取消時に `finish` で閉じる。
    `ValueLadder` と組み合わせる場合はラダーが両方の配置を管理する。
    """

    def __init__(self, parent: qt.QWidget) -> None:
        """親とともに破棄する小窓を用意する。"""
        super().__init__(parent)
        self.setObjectName("bdValueDragInfo")
        self._current = ""
        self._result = ""
        self._direction: DragAxis | None = None
        self._bold = qt.QFont()
        self._metrics = self.fontMetrics()
        self._bold_metrics = self._metrics
        self._text_width = 0
        self._line_height = 0

    @property
    def current_text(self) -> str:
        """操作元の表示値を返す。変化量だけを表示する場合は空文字列。"""
        return self._current

    @property
    def result_text(self) -> str:
        """表示中の増減量または倍率を返す。"""
        return self._result

    @property
    def direction(self) -> DragAxis | None:
        """枠で示しているドラッグ方向を返す。判定待ちでは `None`。"""
        return self._direction

    def set_direction(self, direction: DragAxis | None) -> None:
        """値や位置を変えずに、ドラッグ方向を示す枠の強調を切り替える。

        Args:
            direction: `"horizontal"` は左右、`"vertical"` は上下の枠を強調する。
                `None` で通常の枠に戻す。
        """
        if self._direction != direction:
            self._direction = direction
            self.update()

    def display(
        self,
        point: qt.QPoint,
        result: str,
        *,
        current: str = "",
        area: qt.QRect | None = None,
        direction: DragAxis | None = None,
    ) -> None:
        """カーソルの下に現在値と変化量を表示し、画面からはみ出す分だけ戻す。

        Args:
            point: カーソルのグローバル座標。
            result: 符号や単位を含めた変化量の文字列。
            current: 上段に強調して表示する現在値。省略時は変化量だけを示す。
            area: カーソルがある画面の作業領域。省略時は座標から取得する。
            direction: 枠で強調する方向。省略時は通常の枠で表示する。
        """
        if area is None:
            area = _available_area(point, self)
        if not self._line_height:
            self.ensurePolished()
            self._bold = self.font()
            self._bold.setBold(True)
            self._metrics = self.fontMetrics()
            self._bold_metrics = qt.QtGui.QFontMetrics(self._bold)
            self._line_height = max(20, self._bold_metrics.height() + 2)

        # 数字の桁が減ったときも、その時点で幅が広い方の行に合わせる
        changed = current != self._current or result != self._result
        if changed:
            self._current = current
            self._result = result
            self._text_width = max(
                self._bold_metrics.horizontalAdvance(current),
                self._metrics.horizontalAdvance(result),
            )
        if changed or direction != self._direction:
            self._direction = direction
            self.update()
        width = min(area.width(), self._text_width + 2 * _PADDING)
        height = min(
            area.height(), self._line_height * (2 if current else 1) + 8
        )
        if self.width() != width or self.height() != height:
            self.setFixedSize(width, height)

        # ラダーと重なってもカーソルの真下を保ち、情報窓を手前に置く
        x = max(
            area.left(), min(point.x() - width // 2, area.right() + 1 - width)
        )
        y = max(
            area.top(),
            min(point.y() + _CURSOR_GAP, area.bottom() + 1 - height),
        )
        if self.x() != x or self.y() != y:
            self.move(x, y)
        if not self.isVisible():
            self.show()
            self.raise_()

    def finish(self) -> None:
        """表示を閉じ、次の操作ではフォントと文字幅を測り直す。"""
        self.hide()
        self._current = ""
        self._result = ""
        self._direction = None
        self._text_width = 0
        self._line_height = 0

    def paintEvent(self, event: qt.QtGui.QPaintEvent) -> None:
        """半透明の背景に現在値と変化量を描き、移動方向の両端を強調する。"""
        palette = self.palette()
        palette.setCurrentColorGroup(qt.QPalette.ColorGroup.Active)
        role = qt.QPalette.ColorRole
        painter = qt.QPainter(self)
        try:
            painter.fillRect(event.rect(), palette.color(role.Mid))
            _fill_background(
                painter,
                self.rect().adjusted(1, 1, -1, -1),
                palette.color(role.Window),
            )

            # 枠の強調は窓の内側に収め、方向が変わっても文字位置を保つ
            if self._direction is not None:
                color = qt.QColor(*_DIRECTION_COLOR)
                w, h, line = self.width(), self.height(), _DIRECTION_WIDTH
                if self._direction == "horizontal":
                    painter.fillRect(0, 0, line, h, color)
                    painter.fillRect(w - line, 0, line, h, color)
                else:
                    painter.fillRect(0, 0, w, line, color)
                    painter.fillRect(0, h - line, w, line, color)

            row = qt.QRect(1, 4, self.width() - 2, self._line_height)
            align = qt.Qt.AlignmentFlag.AlignCenter
            painter.setPen(palette.color(role.WindowText))
            if self._current:
                _set_font(painter, self._bold)
                painter.drawText(row, align, self._current)
                row.translate(0, self._line_height)
                _set_font(painter, self.font())
            painter.drawText(row, align, self._result)
        finally:
            painter.end()


class ValueLadder(_DragPopup):
    """名前欄の左に固定する候補一覧と、カーソルに追従する操作元の情報窓。

    親ごとに作って再利用し、開始時に `begin`、移動時に `display`、
    確定・取消時に `finish` を呼ぶ。入力の監視や値の変更は行わない。
    """

    def __init__(self, parent: qt.QWidget) -> None:
        """候補一覧の寿命に合わせて情報窓も破棄する。"""
        super().__init__(parent)
        self.setObjectName("bdValueLadder")
        self._info = ValueDragInfo(self)
        self._drag: _Drag | None = None
        self._texts: tuple[str, ...] = ()
        self._offsets: tuple[float, ...] = ()
        self._index = -1
        self._result: int | float | None = None
        self._suffix = ""
        self._info_area = qt.QRect()
        self._cursor_y = -1
        self._center_y = 0
        self._pending_y: int | None = None
        self._height = 0
        self._label_font = qt.QFont()

    @property
    def info(self) -> ValueDragInfo:
        """現在値と変化量を表示する、このラダー専用の情報窓を返す。"""
        return self._info

    @property
    def texts(self) -> tuple[str, ...]:
        """上から順に各段に表示する文字列を返す。"""
        return self._texts

    @property
    def result_text(self) -> str:
        """情報窓に表示する累積増減量または倍率の文字列を返す。"""
        return self._info.result_text

    def row_rect(self, index: int) -> qt.QRect:
        """最上段を0として `index` 段目の表示範囲を小窓内の座標で返す。"""
        if not 0 <= index < len(self._texts):
            raise IndexError("段が候補の範囲外です")
        return qt.QRect(
            1, 1 + self._height * index, self.width() - 2, self._height
        )

    def begin(
        self,
        origin: qt.QPoint,
        drag: _Drag,
        *,
        label_left: int | None = None,
        current: str = "",
        suffix: str = "",
    ) -> None:
        """名前欄の左に候補を固定し、開始段を押下位置の高さに合わせる。

        Args:
            origin: ドラッグ開始位置のグローバル座標。
            drag: 開始時の候補と現在の計算結果を持つ加算または乗算。
            label_left: 名前欄の左端のグローバルX座標。省略時は押下位置を使う。
            current: 単位を含めた操作元の現在値。省略時は変化量だけを表示する。
            suffix: 増減量に付ける単位。倍率には付けない。
        """
        self.ensurePolished()
        self._drag = drag
        self._cursor_y = -1
        self._texts = candidate_texts(
            drag.ladder.values, multiply=isinstance(drag, MultiplicativeDrag)
        )
        self._index = -1
        self._result = None
        self._suffix = suffix
        self._info.finish()
        self._info_area = _available_area(origin, self)
        self._layout_rows(
            self._info_area,
            drag,
            origin.x() if label_left is None else label_left,
            origin.y(),
        )
        if not self.isVisible():
            self.show()
        self.display(origin, current=current)

    def _layout_rows(
        self, area: qt.QRect, drag: _Drag, left: int, y: int
    ) -> None:
        """開始段の上下に必要な余白と1の位の左右の幅から、固定位置を決める。"""
        count = len(self._texts)
        start = drag.ladder.start_index
        self._label_font = self.font()
        # 枠を除く上下の余白を半段単位で割り、押下位置に中心を合わせる
        above = (2 * (y - area.top()) - 1) // (2 * start + 1)
        below = 2 * (area.bottom() - y) // (2 * (count - start) - 1)
        minimum = max(
            min(drag.row_height, _MIN_ROW_HEIGHT),
            self.fontMetrics().height() + 4,
        )
        self._height = min(
            max(minimum, min(drag.row_height, above, below)),
            max(1, (area.height() - 2) // count),
        )
        if self.fontMetrics().height() > self._height:
            self._label_font.setPixelSize(max(1, self._height * 3 // 4))

        # 等幅フォントに限らず、乗算記号や小数点を含む各候補を中央で揃える
        metrics = qt.QtGui.QFontMetricsF(self._label_font)
        self._offsets = tuple(
            _units_center(metrics, text) for text in self._texts
        )
        half = max(
            max(offset, metrics.horizontalAdvance(text) - offset)
            for text, offset in zip(self._texts, self._offsets)
        )
        width = max(56, ceil(half * 2) + 2 * _PADDING)
        self.setFixedSize(min(width, area.width()), count * self._height + 2)

        # 左端では名前欄との重なりを許し、上下端では段の読みやすさを保つ
        x = min(left - _POPUP_GAP, area.right() + 1) - self.width()
        center = 1 + start * self._height + self._height // 2
        bottom = area.bottom() + 1 - self.height()
        top = max(area.top(), min(y - center, bottom))
        self.move(max(area.left(), x), top)
        self._center_y = top + center
        self._pending_y = y if self._center_y != y else None
        if self.isVisible():
            self.update()

    def _active_drag(self) -> _Drag:
        """操作中の計算元を返す。"""
        drag = self._drag
        if drag is None:
            raise RuntimeError("先にbeginでラダーの表示を開始してください")
        return drag

    def selection_delta(self, point: qt.QPoint) -> int:
        """グローバル座標を計算部品の `select` に渡せる縦移動量に変換する。

        画面端で開始段の中心を補正した場合は、半段分上下に動かすまで開始段を
        保つ。別の画面に移っても、操作元に表示した段の高さで選べる。
        """
        drag = self._active_drag()
        if self._pending_y is not None:
            if abs(point.y() - self._pending_y) * 2 < self._height:
                return (drag.index - drag.ladder.start_index) * drag.row_height
            self._pending_y = None
        dy = point.y() - self._center_y
        return round(dy * drag.row_height / self._height)

    def display(
        self,
        point: qt.QPoint,
        *,
        result: int | float | None = None,
        current: str = "",
        direction: DragAxis | None = None,
    ) -> None:
        """ラダーの段とカーソルの高さを示す線を更新し、情報窓を追従させる。

        Args:
            point: 現在のカーソルのグローバル座標。
            result: 制約適用後の増減量または倍率。省略時は操作元の計算結果。
            current: 単位を含めた操作元の現在値。省略時は変化量だけを表示する。
            direction: 情報窓の枠で示すロック方向。判定待ちでは `None`。
        """
        drag = self._active_drag()
        multiply = isinstance(drag, MultiplicativeDrag)
        if result is None:
            result = drag.factor if multiply else drag.deltas[0]

        # 選択段が変わっても同じ結果を整形し直さない
        if self._index != drag.index:
            if self._index >= 0:
                self.update(self.row_rect(self._index))
            self._index = drag.index
            self.update(self.row_rect(self._index))
        # 水平移動では描き直さず、縦移動では新旧の線だけを更新する
        y = max(1, min(point.y() - self.y(), self.height() - 2))
        if y != self._cursor_y:
            if self._cursor_y >= 0:
                self.update(1, self._cursor_y, self.width() - 2, 1)
            self._cursor_y = y
            self.update(1, y, self.width() - 2, 1)
        text = self._info.result_text
        if result != self._result:
            self._result = result
            text = result_text(result, multiply=multiply)
            if not multiply:
                text += self._suffix

        # 情報窓だけがカーソルと一緒に別の画面に移る
        if not self._info_area.contains(point):
            self._info_area = _available_area(point, self)
        self._info.display(
            point,
            text,
            current=current,
            area=self._info_area,
            direction=direction,
        )

    def finish(self) -> None:
        """両方の小窓を隠し、今回の候補と計算元を手放す。"""
        self._info.finish()
        self.hide()
        self._drag = None
        self._texts = ()
        self._offsets = ()
        self._suffix = ""
        self._result = None
        self._index = -1

    def paintEvent(self, event: qt.QtGui.QPaintEvent) -> None:
        """段を強調し、赤い横線の手前に1の位を揃えた候補を描画する。"""
        palette = self.palette()
        palette.setCurrentColorGroup(qt.QPalette.ColorGroup.Active)
        role = qt.QPalette.ColorRole
        divider = palette.color(role.Text)
        divider.setAlpha(28)
        painter = qt.QPainter(self)
        try:
            painter.fillRect(event.rect(), palette.color(role.Mid))
            _set_font(painter, self._label_font)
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
                _fill_background(painter, row, palette.color(bg))
                if i and not selected:
                    painter.setPen(divider)
                    painter.drawLine(row.topLeft(), row.topRight())
                if row.top() <= self._cursor_y <= row.bottom():
                    painter.fillRect(
                        row.left(),
                        self._cursor_y,
                        row.width(),
                        1,
                        qt.QColor(255, 64, 64),
                    )
                painter.setPen(palette.color(fg))
                x = self.width() / 2 - self._offsets[i]
                painter.drawText(qt.QPointF(x, row.y() + baseline), text)
        finally:
            painter.end()
