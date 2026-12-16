# coding: utf-8
"""中ボタンで選択を変えず、ツリーの枝の移動を要求する。"""

from dataclasses import dataclass
from typing import cast

from . import qt
from .tree import TreeWidget

__all__ = ["MiddleDragReorderTreeWidget", "TreeReorderRequest"]


@dataclass(frozen=True, slots=True)
class TreeReorderRequest:
    """移動する枝と、対象を取り除いた後の挿入位置を保持する。

    Attributes:
        items: 非表示の枝と選択中の親に含まれる子孫を除いた移動前のツリー順の項目。
        parent: 移動先の親。最上位では`None`。
        index: `items`を外した後の移動先の直下で、非表示行も数えた挿入位置。先頭は0。
    """

    items: tuple[qt.QTreeWidgetItem, ...]
    parent: qt.QTreeWidgetItem | None
    index: int


def _last_visible_child(
    parent: qt.QTreeWidgetItem,
) -> qt.QTreeWidgetItem | None:
    """親の開閉を問わず、非表示にしていない最後の子を返す。"""
    for index in reversed(range(parent.childCount())):
        child = parent.child(index)
        if not child.isHidden():
            return child
    return None


def _last_visible(item: qt.QTreeWidgetItem) -> qt.QTreeWidgetItem:
    """展開された枝の直後に線を出すため、表示中の最後の子孫までたどる。"""
    while item.isExpanded():
        child = _last_visible_child(item)
        if child is None:
            break
        item = child
    return item


class MiddleDragReorderTreeWidget(TreeWidget):
    """中ドラッグで枝の移動を要求し、選択と階層は利用側に委ねる。

    有効な移動先で中ボタンを離すと、`reorder_requested`が
    `TreeReorderRequest`を1回通知する。要求の項目はツリーの再構築前に
    利用側の識別子へ変換する。左ボタンの選択とShiftによる一括開閉は
    `TreeWidget`のまま利用できる。自動展開は`setAutoExpandDelay()`、
    展開前の枠の点滅は`setAutoExpandBlinkCount()`と`setAutoExpandBlinkInterval()`、
    上下端のスクロールは`setAutoScroll()`で指定する。
    """

    reorder_requested = qt.Signal(object)

    def __init__(self, parent: qt.QWidget | None = None) -> None:
        """複数選択を有効にし、Qtの左ドラッグによる項目移動を無効にする。"""
        super().__init__(parent)
        self._press_position: qt.QPoint | None = None
        self._moving: tuple[qt.QTreeWidgetItem, ...] = ()
        self._previous_cursor: qt.QCursor | None = None
        self._had_cursor = False
        self._indicator: qt.QRect | None = None
        self._candidate: TreeReorderRequest | None = None
        self._allowed = False
        self._last_position = qt.QPoint()
        self._watched: list[qt.QWidget] = []
        self._initial_scroll: int | None = None
        self._notifying = False
        self._auto_expanded: list[qt.QTreeWidgetItem] = []
        self._hover: qt.QTreeWidgetItem | None = None
        self._blink_count = 0
        self._blink_interval = 100
        self._blink_hidden = False
        self._hover_clock = qt.QtCore.QElapsedTimer()
        self._expand_timer = qt.QTimer(self)
        self._expand_timer.setSingleShot(True)
        self._expand_timer.setTimerType(qt.Qt.TimerType.PreciseTimer)
        self._expand_timer.timeout.connect(self._auto_expand)
        self._scroll_timer = qt.QTimer(self)
        self._scroll_timer.setInterval(50)
        self._scroll_timer.timeout.connect(self._auto_scroll)
        self.verticalScrollBar().valueChanged.connect(self._refresh_target)
        self.setSelectionMode(
            qt.QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.setDragEnabled(False)
        self.setAcceptDrops(False)

        # 移動元・移動先が変わった場合は、古い項目を解放時に使わない
        model = self.model()
        model.rowsAboutToBeInserted.connect(self._cancel_drag)
        model.rowsAboutToBeRemoved.connect(self._cancel_drag)
        model.rowsAboutToBeMoved.connect(self._cancel_drag)
        model.modelAboutToBeReset.connect(self._cancel_drag)
        model.layoutAboutToBeChanged.connect(self._cancel_drag)
        model.dataChanged.connect(self._cancel_drag)
        self.selectionModel().selectionChanged.connect(self._cancel_drag)
        self.itemCollapsed.connect(self._on_expansion_changed)
        self.itemExpanded.connect(self._on_expansion_changed)

    def autoExpandBlinkCount(self) -> int:
        """自動展開直前に枠を点滅させる設定回数を返す。既定は0回。"""
        return self._blink_count

    def setAutoExpandBlinkCount(self, count: int) -> None:
        """自動展開の待ち時間内に行う点滅の最大回数を設定する。

        Args:
            count: 非表示と表示を1組とした回数。0で無効にする。

        Raises:
            ValueError: `count`が負の場合。
        """
        if count < 0:
            raise ValueError("点滅回数には0以上を指定してください")
        self._blink_count = count

    def autoExpandBlinkInterval(self) -> int:
        """枠の非表示・表示それぞれの時間をミリ秒で返す。既定は100ミリ秒。"""
        return self._blink_interval

    def setAutoExpandBlinkInterval(self, milliseconds: int) -> None:
        """自動展開直前の枠の点滅間隔を設定する。

        Args:
            milliseconds: 枠の非表示・表示それぞれに使うミリ秒数。

        Raises:
            ValueError: `milliseconds`が1未満の場合。
        """
        if milliseconds < 1:
            raise ValueError("点滅間隔には1ミリ秒以上を指定してください")
        self._blink_interval = milliseconds

    def can_drop_into(self, item: qt.QTreeWidgetItem) -> bool:
        """中央へのドロップで子を追加できる行か返す。

        既定では子を持つ行を対象にする。空のグループを区別する場合は
        利用側で上書きし、`item`の種類から判定する。
        """
        return item.childCount() > 0

    def can_reorder(self, request: TreeReorderRequest) -> bool:
        """循環や同じ位置への移動を除いた`request`を許可するか返す。

        既定では許可する。利用側で上書きする場合、ドラッグ中と解放時に
        呼ばれるため、ツリーを変更せずに判定する。
        """
        return True

    def cancel_reorder(self) -> None:
        """中ドラッグを中止し、自動展開した枝とスクロール位置を元に戻す。

        `reorder_requested`の同期処理中に移動を取り消す場合も、
        ツリーを再構築する前に呼び出す。
        """
        scroll = self._initial_scroll
        if scroll is None:
            return
        self._initial_scroll = None
        if self._press_position is not None:
            self._stop_tracking()
        self._close_unused_branches(None)
        self._auto_expanded.clear()
        if qt.isValid(self):
            self.verticalScrollBar().setValue(scroll)

    def _cancel_drag(self) -> None:
        """復元中も構成の変更を検出し、移動通知を受けた側の更新だけは許可する。"""
        if not self._notifying:
            self.cancel_reorder()

    def _on_expansion_changed(self, item: qt.QTreeWidgetItem) -> None:
        """自動展開と復元を除き、ドラッグ中に開閉されたら中止する。"""
        if self._press_position is not None and not (
            item in self._auto_expanded and item.isExpanded()
        ):
            self.cancel_reorder()

    def _close_unused_branches(
        self, parent: qt.QTreeWidgetItem | None
    ) -> None:
        """移動先とその祖先を残し、深い側から途中で開いた枝を閉じる。"""
        keep: list[qt.QTreeWidgetItem] = []
        while parent is not None:
            keep.append(parent)
            parent = cast(qt.QTreeWidgetItem | None, parent.parent())
        for item in reversed(self._auto_expanded):
            if (
                qt.isValid(item)
                and item.treeWidget() is self
                and item not in keep
                and item.isExpanded()
            ):
                item.setExpanded(False)

    def _stop_tracking(self) -> None:
        """利用側の確認画面を開く前にタイマー・入力監視・強調表示を解除する。"""
        self._scroll_timer.stop()
        self._stop_hover()
        for widget in self._watched:
            if qt.isValid(widget):
                widget.removeEventFilter(self)
        self._watched.clear()
        self._press_position = None
        self._moving = ()
        self._candidate = None
        self._allowed = False
        self._indicator = None
        if self._previous_cursor is not None:
            if self._had_cursor:
                self.viewport().setCursor(self._previous_cursor)
            else:
                self.viewport().unsetCursor()
            self._previous_cursor = None
            self.viewport().update()

    def _drag_items(
        self, pressed: qt.QTreeWidgetItem
    ) -> tuple[qt.QTreeWidgetItem, ...]:
        """未選択ならその行だけ、選択済みなら最上位の選択行をツリー順に返す。"""
        if not pressed.isSelected():
            return (pressed,)

        # 折りたたまれた枝もたどり、非表示の枝と選択した親の子孫は除く
        items: list[qt.QTreeWidgetItem] = []
        stack = [self.invisibleRootItem()]
        while stack:
            branch = stack.pop()
            if branch.isHidden():
                continue
            if branch.isSelected() and not branch.isDisabled():
                items.append(branch)
                continue
            stack.extend(
                branch.child(i) for i in reversed(range(branch.childCount()))
            )
        return tuple(items)

    def mousePressEvent(self, event: qt.QtGui.QMouseEvent) -> None:
        """中押下では選択と現在行を変えずに対象を記録する。"""
        if event.button() != qt.Qt.MouseButton.MiddleButton:
            super().mousePressEvent(event)
            return
        event.accept()
        if self._notifying:
            return
        self.cancel_reorder()
        position = event.position().toPoint()
        item = cast(qt.QTreeWidgetItem | None, self.itemAt(position))
        if (
            item is None
            or item.isDisabled()
            or not item.flags() & qt.Qt.ItemFlag.ItemIsSelectable
            or self.isSortingEnabled()
        ):
            return
        self._moving = self._drag_items(item)
        self._press_position = position
        self._initial_scroll = self.verticalScrollBar().value()

        # 押下後のマウスは領域外でもviewportに届くため、アプリ全体を監視しない
        focus = qt.QApplication.focusWidget()
        for widget in (self.viewport(), self, self.window(), focus):
            if widget and widget not in self._watched:
                self._watched.append(widget)
                widget.installEventFilter(self)

    def eventFilter(self, object: qt.QObject, event: qt.QEvent) -> bool:
        """中押下中だけ、ツリー外の解放やフォーカス先のEscも捕捉する。"""
        if self._press_position is None:
            return super().eventFilter(object, event)
        kind = event.type()
        if isinstance(event, qt.QtGui.QMouseEvent):
            if kind == qt.QEvent.Type.MouseMove:
                if not event.buttons() & qt.Qt.MouseButton.MiddleButton:
                    self.cancel_reorder()
                    return False
                self._track(event, release=False)
                return True
            if (
                kind == qt.QEvent.Type.MouseButtonRelease
                and event.button() == qt.Qt.MouseButton.MiddleButton
            ):
                self._track(event, release=True)
                return True
            if kind == qt.QEvent.Type.MouseButtonPress:
                self.cancel_reorder()
        elif isinstance(event, qt.QtGui.QKeyEvent):
            if kind == qt.QEvent.Type.KeyPress:
                self.cancel_reorder()
                if event.key() == qt.Qt.Key.Key_Escape:
                    event.accept()
                    return True
        elif kind == qt.QEvent.Type.ApplicationDeactivate or (
            object in (self, self.viewport(), self.window())
            and kind
            in (
                qt.QEvent.Type.Hide,
                qt.QEvent.Type.WindowDeactivate,
                qt.QEvent.Type.UngrabMouse,
                qt.QEvent.Type.EnabledChange,
            )
        ):
            self.cancel_reorder()
        return super().eventFilter(object, event)

    def _track(self, event: qt.QtGui.QMouseEvent, *, release: bool) -> None:
        """開始距離を超えた後は移動先を表示し、解放時に再判定して通知する。"""
        event.accept()
        pressed = self._press_position
        if pressed is None:
            return
        viewport = self.viewport()
        point = viewport.mapFromGlobal(event.globalPosition().toPoint())
        if self._previous_cursor is None:
            if release:
                self.cancel_reorder()
                return
            if (
                point - pressed
            ).manhattanLength() < qt.QApplication.startDragDistance():
                return
            self._had_cursor = viewport.testAttribute(
                qt.Qt.WidgetAttribute.WA_SetCursor
            )
            self._previous_cursor = qt.QCursor(viewport.cursor())

        self._last_position = point
        if not release:
            self._refresh_target()
            return

        # 解放時は現在の行で判定し直し、確認中の取消用に開始時の情報を残す
        request, _ = self._drop_at(point)
        if request is None or not self.can_reorder(request):
            self.cancel_reorder()
            return
        if self._press_position is None:
            return
        self._stop_tracking()
        try:
            self._close_unused_branches(request.parent)
            if self._initial_scroll is not None and qt.isValid(self):
                self._notifying = True
                self.reorder_requested.emit(request)
        finally:
            self._notifying = False
            self._initial_scroll = None
            self._auto_expanded.clear()

    def _refresh_target(self) -> None:
        """スクロールや展開後も、カーソル直下の挿入先と補助動作を更新する。"""
        if self._previous_cursor is None:
            return
        viewport = self.viewport()
        request, rect = self._drop_at(self._last_position)
        # 同じ親・挿入位置でマウスが動く間、利用側の検証を繰り返さない
        if request != self._candidate:
            self._candidate = request
            self._allowed = request is not None and self.can_reorder(request)
        if self._press_position is None:
            return
        self._indicator = rect if self._allowed else None
        cursor = qt.Qt.CursorShape
        viewport.setCursor(
            cursor.ClosedHandCursor
            if self._allowed
            else cursor.ForbiddenCursor
        )
        viewport.update()

        # 行間の線には展開先がないため、枝の枠を表示した場合だけ親を渡す
        self._update_timers(
            request.parent
            if request is not None
            and self._indicator is not None
            and self._indicator.height() > 1
            else None
        )

    def _update_timers(self, hover: qt.QTreeWidgetItem | None) -> None:
        """スクロールと展開のどちらを待機するか判定する。"""
        # スクロールで通過する枝は展開せず、中央に留まった枝だけを予約する
        if self._scroll_direction():
            if not self._scroll_timer.isActive():
                self._scroll_timer.start()
            hover = None
        else:
            self._scroll_timer.stop()
        if hover is self._hover:
            return
        self._stop_hover()
        delay = self.autoExpandDelay()
        if (
            delay >= 0
            and hover is not None
            and not hover.isExpanded()
            and _last_visible_child(hover) is not None
        ):
            self._hover = hover
            self._hover_clock.start()
            self._schedule_expand(delay, delay)

    def _stop_hover(self) -> None:
        """展開待ちを解除し、次の枠や挿入線に点滅状態を残さない。"""
        self._expand_timer.stop()
        self._hover = None
        self._blink_hidden = False

    def _schedule_expand(self, delay: int, remaining: int) -> None:
        """展開時刻から逆算し、次に枠が切り替わる時刻か展開時刻まで待つ。"""
        interval = self._blink_interval
        # 待ち時間に収まる回数だけ点滅し、最後の区間は必ず表示する
        count = min(self._blink_count, delay // (2 * interval))
        steps = min(2 * count, max(0, remaining - 1) // interval)
        self._blink_hidden = steps % 2 == 1
        self._expand_timer.start(remaining - steps * interval)

    def _auto_expand(self) -> None:
        """待機開始からの経過時間で点滅を進め、期限に達したら一度だけ展開する。"""
        item = self._hover
        if item is None:
            return
        delay = self.autoExpandDelay()
        remaining = delay - self._hover_clock.elapsed()
        if remaining > 0:
            self._schedule_expand(delay, remaining)
            self.viewport().update()
            return

        self._stop_hover()
        if delay < 0:
            self.viewport().update()
            return
        self._auto_expanded.append(item)
        item.setExpanded(True)
        self._refresh_target()

    def _scroll_direction(self) -> int:
        """表示領域の上下端で、さらに送れる場合だけスクロール方向を返す。"""
        rect = self.viewport().rect()
        if not self.hasAutoScroll() or not rect.contains(self._last_position):
            return 0
        margin = min(self.autoScrollMargin(), rect.height() // 3)
        scroll = self.verticalScrollBar()
        y = self._last_position.y()
        if y < margin and scroll.value() > scroll.minimum():
            return -1
        if y >= rect.height() - margin and scroll.value() < scroll.maximum():
            return 1
        return 0

    def _auto_scroll(self) -> None:
        """一段送り、スクロールバーの通知で次の挿入先を取得する。"""
        direction = self._scroll_direction()
        if not direction or self._previous_cursor is None:
            self._scroll_timer.stop()
            return
        scroll = self.verticalScrollBar()
        scroll.setValue(
            scroll.value() + direction * max(1, scroll.singleStep())
        )

    def _drop_at(
        self, point: qt.QPoint
    ) -> tuple[TreeReorderRequest | None, qt.QRect | None]:
        """挿入先と表示領域を求める。高さ1の領域は行間の線を表す。"""
        viewport = self.viewport()
        if not viewport.rect().contains(point):
            return None, None
        item = cast(qt.QTreeWidgetItem | None, self.itemAt(point))
        if item is None:
            # 下部の空白は、最終行が深い階層にあっても最上位の末尾
            parent = None
            before = self.topLevelItemCount()
            item = _last_visible_child(self.invisibleRootItem())
            if item is None:
                return None, None
            after = True
        else:
            rect = self.visualItemRect(item)
            if self.can_drop_into(item):
                margin = max(1, rect.height() // 4)
                if rect.top() + margin <= point.y() <= rect.bottom() - margin:
                    if item.isDisabled():
                        return None, None
                    return self._request(item, item.childCount()), rect
            parent = cast(qt.QTreeWidgetItem | None, item.parent())
            owner = self.invisibleRootItem() if parent is None else parent
            after = point.y() > rect.center().y()
            before = owner.indexOfChild(item) + int(after)

        # 展開中の枝の下端では、その子孫の後ろに親と同じ深さの線を引く
        anchor = self.visualItemRect(item)
        y = (
            self.visualItemRect(_last_visible(item)).bottom() + 1
            if after
            else anchor.top()
        )
        line = qt.QRect(anchor.left(), max(1, y), anchor.width(), 1)
        return self._request(parent, before), line

    def _request(
        self, parent: qt.QTreeWidgetItem | None, before: int
    ) -> TreeReorderRequest | None:
        """循環と同じ位置を除外し、移動する枝を外した後の位置に換算する。"""
        ancestor = parent
        while ancestor is not None:
            if ancestor in self._moving:
                return None
            ancestor = cast(qt.QTreeWidgetItem | None, ancestor.parent())

        owner = self.invisibleRootItem() if parent is None else parent
        # 同じ挿入線を上下どちらから指しても、次の表示行の直前か末尾に揃える
        while before < owner.childCount() and owner.child(before).isHidden():
            before += 1
        rows = [
            owner.indexOfChild(item)
            for item in self._moving
            if item.parent() is parent
        ]
        # 同じ親の中で非表示行との位置関係しか変わらない移動は通知しない
        if rows and len(rows) == len(self._moving):
            start = min(before, rows[0])
            stop = max(before, rows[-1] + 1)
            moving = set(rows)
            if all(
                row in moving or owner.child(row).isHidden()
                for row in range(start, stop)
            ):
                return None
        index = before - sum(row < before for row in rows)
        return TreeReorderRequest(self._moving, parent, index)

    def paintEvent(self, event: qt.QtGui.QPaintEvent) -> None:
        """標準の選択表示に重ねて挿入位置の線または親になる行の枠を描く。"""
        super().paintEvent(event)
        rect = self._indicator
        if rect is None or self._blink_hidden:
            return
        painter = qt.QPainter(self.viewport())
        try:
            color = (
                self.palette()
                .color(qt.QPalette.ColorRole.Highlight)
                .lighter(155)
            )
            painter.setPen(qt.QtGui.QPen(color, 2))
            if rect.height() == 1:
                painter.drawLine(rect.topLeft(), rect.topRight())
            else:
                painter.drawRect(rect.adjusted(1, 1, -1, -1))
        finally:
            painter.end()
