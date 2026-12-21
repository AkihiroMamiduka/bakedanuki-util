# coding: utf-8
"""ドラッグ中の現在値・変化量と、刻み幅・感度をカーソルの両側に表示する。"""

from __future__ import annotations

from collections.abc import Callable
from math import ceil
from typing import TypeAlias, cast

from ..py.value_ladder import AdditiveDrag, MultiplicativeDrag
from . import qt
from ._ladder_text import candidate_texts, result_text

__all__ = ["ValueDragInfo", "ValueLadder"]

_Drag: TypeAlias = AdditiveDrag[int] | AdditiveDrag[float] | MultiplicativeDrag
_CURSOR_GAP = 14
_POPUP_GAP = 6
_RETURN_MARGIN = 8
_MIN_INFO_WIDTH = 88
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


def _set_font(painter: qt.QPainter, font: qt.QFont) -> None:
    """Qtの版で異なる `setFont` の引数型を `QFont` に絞る。"""
    cast(Callable[[qt.QFont], None], getattr(painter, "setFont"))(font)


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
        self._bold = qt.QFont()
        self._metrics = self.fontMetrics()
        self._bold_metrics = self._metrics
        self._peak_width = 0
        self._line_height = 0
        self._side = 0

    @property
    def current_text(self) -> str:
        """操作元の表示値を返す。変化量だけを表示する場合は空文字列。"""
        return self._current

    @property
    def result_text(self) -> str:
        """表示中の増減量または倍率を返す。"""
        return self._result

    def display(
        self, point: qt.QPoint, result: str, *, current: str = ""
    ) -> None:
        """ラダーを使わずに、カーソルの左側で値を知らせる。

        Args:
            point: カーソルのグローバル座標。
            result: 符号や単位を含めた変化量の文字列。
            current: 上段に強調して表示する現在値。省略時は変化量だけを示す。
        """
        self.display_beside(
            point, result, current, _available_area(point, self), 0
        )

    def _measure(self, current: str, result: str) -> None:
        """桁数の境界を往復しても、操作中は一度確保した幅を保つ。"""
        if not self._peak_width:
            self.ensurePolished()
            self._bold = self.font()
            self._bold.setBold(True)
            self._metrics = self.fontMetrics()
            self._bold_metrics = qt.QtGui.QFontMetrics(self._bold)
            self._line_height = max(20, self._bold_metrics.height() + 2)
        self._current = current
        self._result = result
        self._peak_width = max(
            self._peak_width,
            _MIN_INFO_WIDTH,
            2 * _PADDING + self._bold_metrics.horizontalAdvance(current),
            2 * _PADDING + self._metrics.horizontalAdvance(result),
        )
        self.update()

    def _positions(
        self, x: int, area: qt.QRect, ladder_width: int
    ) -> tuple[int, int]:
        """情報窓とラダーの左端を求め、片側配置から戻す際だけ余裕を持つ。"""
        left, right = area.left(), area.right() + 1
        info = x - _CURSOR_GAP - self.width()
        ladder = x + _CURSOR_GAP
        gap = _POPUP_GAP if ladder_width else 0
        both = self.width() + gap + ladder_width

        # 端では普段と同じ小窓をカーソルのすぐ隣に保つ
        margin = _RETURN_MARGIN if self._side == 1 else 0
        if info < left + margin and ladder + both <= right:
            self._side = 1
            return ladder + ladder_width + gap, ladder
        margin = _RETURN_MARGIN if self._side == -1 else 0
        if (
            ladder + ladder_width > right - margin
            and info - gap - ladder_width >= left
        ):
            self._side = -1
            return info, info - gap - ladder_width

        # 狭い作業領域ではカーソルとの間隔よりも両方が収まることを優先する
        self._side = 0
        return (
            max(left, min(info, right - both)),
            min(right - ladder_width, max(ladder, left + self.width() + gap)),
        )

    def display_beside(
        self,
        point: qt.QPoint,
        result: str,
        current: str,
        area: qt.QRect,
        ladder_width: int,
    ) -> int:
        """情報窓を表示し、隣接するラダーのX座標を返す。

        Args:
            point: カーソルのグローバル座標。
            result: 符号や単位を含む変化量の文字列。
            current: 上段に表示する現在値。空文字列なら変化量だけを示す。
            area: 両方の小窓を収める画面の作業領域。
            ladder_width: カーソルの反対側に置くラダーの幅。単独表示は0。

        Returns:
            ラダーの左端のグローバルX座標。単独表示では使用しない。
        """
        if (
            not self._peak_width
            or current != self._current
            or result != self._result
        ):
            self._measure(current, result)
        gap = _POPUP_GAP if ladder_width else 0
        width = min(
            self._peak_width, max(1, area.width() - ladder_width - gap)
        )
        height = min(
            area.height(), self._line_height * (2 if current else 1) + 8
        )
        if self.width() != width or self.height() != height:
            self.setFixedSize(width, height)
        x, ladder_x = self._positions(point.x(), area, ladder_width)
        bottom = area.bottom() + 1 - height
        y = max(area.top(), min(point.y() - height // 2, bottom))
        if self.x() != x or self.y() != y:
            self.move(x, y)
        if not self.isVisible():
            self.show()
        return ladder_x

    def finish(self) -> None:
        """表示を閉じ、今回の最大幅と端での配置をリセットする。"""
        self.hide()
        self._current = ""
        self._result = ""
        self._peak_width = 0
        self._side = 0

    def paintEvent(self, event: qt.QtGui.QPaintEvent) -> None:
        """現在値を太字で強調し、変化量はテーマの文字色を抑えて表示する。"""
        palette = self.palette()
        palette.setCurrentColorGroup(qt.QPalette.ColorGroup.Active)
        role = qt.QPalette.ColorRole
        painter = qt.QPainter(self)
        try:
            painter.fillRect(event.rect(), palette.color(role.Mid))
            painter.fillRect(
                self.rect().adjusted(1, 1, -1, -1), palette.color(role.Window)
            )
            row = qt.QRect(1, 4, self.width() - 2, self._line_height)
            align = qt.Qt.AlignmentFlag.AlignCenter
            painter.setPen(palette.color(role.WindowText))
            if self._current:
                _set_font(painter, self._bold)
                painter.drawText(row, align, self._current)
                row.translate(0, self._line_height)
                _set_font(painter, self.font())
                painter.setOpacity(0.75)
            painter.drawText(row, align, self._result)
        finally:
            painter.end()


class ValueLadder(_DragPopup):
    """横に追従する候補一覧と、上下にも追従する操作元の情報窓。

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
        self._area = qt.QRect()
        self._origin_y = 0
        self._top = 0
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
        current: str = "",
        suffix: str = "",
    ) -> None:
        """操作元の開始段を押下位置の高さに合わせ、候補を表示する。

        Args:
            origin: ドラッグ開始位置のグローバル座標。
            drag: 開始時の候補と現在の計算結果を持つ加算または乗算。
            current: 単位を含めた操作元の現在値。省略時は変化量だけを表示する。
            suffix: 増減量に付ける単位。倍率には付けない。
        """
        self.ensurePolished()
        self._drag = drag
        self._origin_y = origin.y()
        self._texts = candidate_texts(
            drag.ladder.values, multiply=isinstance(drag, MultiplicativeDrag)
        )
        self._index = -1
        self._result = None
        self._suffix = suffix
        self._info.finish()
        self._layout_rows(_available_area(origin, self), drag)
        self._pending_y = origin.y() if self._center_y != origin.y() else None
        self.display(origin, current=current)
        if not self.isVisible():
            self.show()

    def _layout_rows(self, area: qt.QRect, drag: _Drag) -> None:
        """候補を画面内に収め、1の位の左右に必要な幅を確保する。"""
        self._area = area
        count = len(self._texts)
        self._label_font = self.font()
        self._height = min(
            max(drag.row_height, self.fontMetrics().height() + 4),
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
        self.setFixedSize(width, count * self._height + 2)

        # 縦位置は画面ごとに固定し、画面端で補正した分を選択位置にも反映する
        center = 1 + drag.ladder.start_index * self._height + self._height // 2
        bottom = area.bottom() + 1 - self.height()
        self._top = max(area.top(), min(self._origin_y - center, bottom))
        self._center_y = self._top + center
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
                # 横移動で画面をまたぎ、段の位置がずれても感度を保つ
                previous = self._top, self._height
                self._layout_rows(area, drag)
                if previous != (self._top, self._height):
                    self._pending_y = point.y()
        return drag

    def selection_delta(self, point: qt.QPoint) -> int:
        """グローバル座標を計算部品の `select` に渡せる縦移動量に変換する。

        画面端の補正や画面の切り替えで段の位置がずれても、横移動だけで段を
        変えない。半段分上下に動かした後は、表示中の段の高さから選べる。
        """
        drag = self._active_drag(point)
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
    ) -> None:
        """カーソルの横へ追従し、変更のあった段と結果を更新する。

        Args:
            point: 現在のカーソルのグローバル座標。
            result: 制約適用後の増減量または倍率。省略時は操作元の計算結果。
            current: 単位を含めた操作元の現在値。省略時は変化量だけを表示する。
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
        text = self._info.result_text
        if result != self._result:
            self._result = result
            text = result_text(result, multiply=multiply)
            if not multiply:
                text += self._suffix

        # 変化量の桁数が増えても候補一覧の幅や段の位置を動かさない
        x = self._info.display_beside(
            point, text, current, self._area, self.width()
        )
        if self.x() != x or self.y() != self._top:
            self.move(x, self._top)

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
        """テーマの選択色で段を強調し、候補の1の位を揃えて描画する。"""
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
                painter.fillRect(row, palette.color(bg))
                if i and not selected:
                    painter.setPen(divider)
                    painter.drawLine(row.topLeft(), row.topRight())
                painter.setPen(palette.color(fg))
                x = self.width() / 2 - self._offsets[i]
                painter.drawText(qt.QPointF(x, row.y() + baseline), text)
        finally:
            painter.end()
