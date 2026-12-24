# coding: utf-8
"""確定済みの選択を保ったままプルダウン内の候補を絞り込む。"""

from __future__ import annotations

from typing import cast

from . import qt
from .compact_control import apply_standard_control_style

__all__ = ["SearchableComboBox"]

_KEY = qt.Qt.Key
_ENTER = (_KEY.Key_Return, _KEY.Key_Enter)
_MOVE = (_KEY.Key_Up, _KEY.Key_Down, _KEY.Key_PageUp, _KEY.Key_PageDown)
_OPEN = (*_ENTER, *_MOVE, _KEY.Key_Space, _KEY.Key_F4)
_NAVIGATE = (_KEY.Key_Left, _KEY.Key_Right, _KEY.Key_Home, _KEY.Key_End)
_MOD = qt.Qt.KeyboardModifier


def _selectable(index: qt.QModelIndex) -> bool:
    """無効な行と見出し・区切りを選択対象から外す。"""
    flags = index.flags()
    return index.isValid() and bool(
        flags & qt.Qt.ItemFlag.ItemIsEnabled
        and flags & qt.Qt.ItemFlag.ItemIsSelectable
    )


class SearchableComboBox(qt.QComboBox):
    """候補を部分一致で絞り込み、クリックか Enter で確定するコンボボックス。

    `addItem()`、`setCurrentIndex()`、`currentData()` などは通常の
    `QComboBox` と同じ。検索中は `currentIndex()` を変更しない。
    同じ候補の再選択を含め、ユーザーが確定したときだけ `activated` で
    絞り込み前の行番号を通知する。空欄を選べるようにするには空の項目を追加する。
    """

    def __init__(self, parent: qt.QWidget | None = None) -> None:
        """検索欄と候補一覧を持つプルダウンを用意する。

        Args:
            parent: 親ウィジェット。省略すると単独で表示できる。
        """
        super().__init__(parent)
        apply_standard_control_style(self)
        self.setFocusPolicy(qt.Qt.FocusPolicy.StrongFocus)
        self._popup = qt.QFrame(self, qt.Qt.WindowType.Popup)
        self._popup.setFrameShape(qt.QFrame.Shape.StyledPanel)
        self.search_edit = qt.QLineEdit(self._popup)
        self.search_edit.setPlaceholderText("検索")
        self.search_edit.setAccessibleName("候補を検索")
        self.search_edit.setClearButtonEnabled(True)
        apply_standard_control_style(self.search_edit)

        # 絞り込みと仮選択は一覧側だけで行い、元のモデルと項目データを保つ
        self._proxy = qt.QSortFilterProxyModel(self)
        self._proxy.setFilterCaseSensitivity(
            qt.Qt.CaseSensitivity.CaseInsensitive
        )
        self.results_view = qt.QListView(self._popup)
        view = self.results_view
        view.setModel(self._proxy)
        view.setEditTriggers(qt.QAbstractItemView.EditTrigger.NoEditTriggers)
        view.setFocusPolicy(qt.Qt.FocusPolicy.NoFocus)
        view.setHorizontalScrollBarPolicy(
            qt.Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        view.setUniformItemSizes(True)
        view.setMinimumSize(0, 0)
        view.setSizePolicy(
            qt.QSizePolicy.Policy.Ignored, qt.QSizePolicy.Policy.Ignored
        )
        self._empty = qt.QLabel("該当する候補がありません", self._popup)
        self._empty.setAlignment(qt.Qt.AlignmentFlag.AlignCenter)
        self._empty.hide()
        self._layout = qt.QVBoxLayout(self._popup)
        self._layout.setContentsMargins(4, 4, 4, 4)
        self._layout.setSpacing(4)
        self._layout.addWidget(self.search_edit)
        self._layout.addWidget(view, 1)
        self._layout.addWidget(self._empty, 1)

        self.search_edit.textChanged.connect(self._filter)
        view.clicked.connect(self._commit)
        self.search_edit.installEventFilter(self)
        self._popup.installEventFilter(self)
        self.installEventFilter(self)
        self.currentIndexChanged.connect(self._cancel_if_open)

    def showPopup(self) -> None:
        """検索条件をクリアし、現在の選択を起点に全候補を表示する。"""
        if not self.isEnabled() or not self.count() or self._popup.isVisible():
            return
        self._proxy.setSourceModel(self.model())
        self._proxy.setFilterKeyColumn(self.modelColumn())
        self.results_view.setModelColumn(self.modelColumn())
        if self.search_edit.text():
            self.search_edit.clear()
        else:
            self._filter("")
        self._place_popup()
        self._popup.show()
        self.search_edit.setFocus(qt.Qt.FocusReason.PopupFocusReason)
        self.results_view.scrollTo(self.results_view.currentIndex())

    def hidePopup(self) -> None:
        """確定値を変えずに一覧を閉じ、Qt の押下状態を戻す。"""
        self._popup.hide()

    def _cancel_if_open(self) -> None:
        """表示元が変わったとき、以前の候補を残さない。"""
        if self._popup.isVisible():
            self.hidePopup()

    def _place_popup(self) -> None:
        """検索中に入力欄が動かないよう、開いた時点の候補から配置を決める。"""
        anchor = self.mapToGlobal(qt.QPoint(0, 0))
        screen = cast(
            qt.QtGui.QScreen | None, qt.QtGui.QGuiApplication.screenAt(anchor)
        )
        area = (screen or self.screen()).availableGeometry()
        below = anchor.y() + self.height()
        bottom_space = area.bottom() + 1 - below
        top_space = anchor.y() - area.top()

        # 指定された表示件数と画面の空きに合わせ、残りは縦スクロールで選ぶ
        view = self.results_view
        margins = self._layout.contentsMargins()
        frame = 2 * (self._popup.frameWidth() + view.frameWidth())
        row_height = max(view.sizeHintForRow(0), view.fontMetrics().height())
        header = (
            self.search_edit.height()
            + self._layout.spacing()
            + margins.top()
            + margins.bottom()
            + frame
        )
        height = (
            header + min(self.maxVisibleItems(), self.count()) * row_height
        )
        down = height <= bottom_space or bottom_space >= top_space
        height = min(
            height,
            max(header + row_height, bottom_space if down else top_space),
        )
        width = max(
            self.width(),
            margins.left()
            + margins.right()
            + frame
            + max(
                self._empty.sizeHint().width(),
                view.sizeHintForColumn(self.modelColumn())
                + view.verticalScrollBar().sizeHint().width(),
            ),
        )
        width = min(area.width(), width)
        x = max(area.left(), min(anchor.x(), area.right() + 1 - width))
        y = below if down else anchor.y() - height
        self._popup.setGeometry(x, y, width, height)

    def _filter(self, text: str) -> None:
        """入力を文字どおりに検索し、候補の順序を保って先頭を仮選択する。"""
        self._proxy.setFilterFixedString(text)
        empty = not self._proxy.rowCount()
        self._empty.setVisible(empty)
        self.results_view.setVisible(not empty)
        row = 0 if text else self.currentIndex()
        index = self._proxy.index(row, self.modelColumn())
        if not _selectable(index):
            index = self._candidate(0, 1)
        self.results_view.setCurrentIndex(index)
        self.results_view.scrollTo(index)

    def _candidate(self, start: int, step: int) -> qt.QModelIndex:
        """指定方向で最初に選べる候補を返す。"""
        row = start
        while 0 <= row < self._proxy.rowCount():
            index = self._proxy.index(row, self.modelColumn())
            if _selectable(index):
                return index
            row += step
        return qt.QModelIndex()

    def _move(self, key: int) -> None:
        """検索欄にフォーカスを残したまま候補を移動する。"""
        view = self.results_view
        step = -1 if key in (_KEY.Key_Up, _KEY.Key_PageUp) else 1
        count = 1
        if key in (_KEY.Key_PageUp, _KEY.Key_PageDown):
            count = max(
                1, view.viewport().height() // max(1, view.sizeHintForRow(0))
            )
        for _ in range(count):
            index = self._candidate(view.currentIndex().row() + step, step)
            if not index.isValid():
                break
            view.setCurrentIndex(index)

    def _commit(self, index: qt.QModelIndex) -> None:
        """選択可能な候補だけを元の行へ戻し、一覧を閉じてから通知する。"""
        if (
            not self.isEnabled()
            or not self._popup.isVisible()
            or not _selectable(index)
        ):
            return
        source = self._proxy.mapToSource(index)
        if not source.isValid() or source.model() is not self.model():
            return
        row = source.row()
        text = self.itemText(row)
        self.hidePopup()
        self.setCurrentIndex(row)
        if qt.isValid(self):
            self.activated.emit(row)
        if qt.isValid(self):
            self.textActivated.emit(text)

    def wheelEvent(self, e: qt.QtGui.QWheelEvent) -> None:
        """親のスクロール操作で確定値を切り替えない。"""
        e.ignore()

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """検索と確定に使うキーを Maya のショートカットより先に扱う。"""
        if watched is self._popup:
            # 枠外のクリックで Qt が直接閉じた場合もコンボの押下状態を戻す
            if event.type() == qt.QEvent.Type.Hide:
                super().hidePopup()
            return False
        if watched is self and event.type() in (
            qt.QEvent.Type.Hide,
            qt.QEvent.Type.EnabledChange,
        ):
            self._cancel_if_open()
        if event.type() not in (
            qt.QEvent.Type.ShortcutOverride,
            qt.QEvent.Type.KeyPress,
        ) or not isinstance(event, qt.QtGui.QKeyEvent):
            return False
        key = event.key()
        if watched is self.search_edit:
            if key not in (
                *_MOVE,
                *_ENTER,
                _KEY.Key_Escape,
                _KEY.Key_Tab,
                _KEY.Key_Backtab,
            ):
                return False
        elif key in _NAVIGATE:
            # 閉じたまま Qt 標準のキー移動で項目が確定するのを防ぐ
            event.accept()
            return True
        elif key not in _OPEN and not (
            event.text().isprintable()
            and event.text()
            and not event.modifiers()
            & (_MOD.ControlModifier | _MOD.AltModifier | _MOD.MetaModifier)
        ):
            return False
        event.accept()
        if event.type() == qt.QEvent.Type.ShortcutOverride:
            return True
        if watched is self:
            self.showPopup()
            if key not in _OPEN and self._popup.isVisible():
                self.search_edit.insert(event.text())
        elif key in _MOVE:
            self._move(key)
        elif key in _ENTER:
            self._commit(self.results_view.currentIndex())
        else:
            self.hidePopup()
            if key != _KEY.Key_Escape:
                self.focusNextPrevChild(key == _KEY.Key_Tab)
        return True
