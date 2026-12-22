# coding: utf-8
"""入力元を編集できる状態で保ちながら、一括編集する他の欄の文字を選択する。"""

from __future__ import annotations

from collections.abc import Iterable

from . import qt
from .field_selection_drag import FieldSelectionTarget

__all__ = ["FieldTextSelection"]


def _editable(field: FieldSelectionTarget) -> bool:
    """現在表示していて文字を編集できる欄だけを選ぶ。"""
    return (
        qt.isValid(field)
        and field.isVisible()
        and field.isEnabled()
        and not field.isReadOnly()
    )


class FieldTextSelection(qt.QObject):
    """縦の範囲選択から連続入力中も、対象欄の文字選択を保つ。

    直接入力と演算とで対象が異なる場合は、入力途中にも
    `set_targets()` で対象を更新できる。入力元の文字やカーソルは動かさない。
    Enterで確定すると `committed` で次の対象を更新してから全選択する。
    """

    committed = qt.Signal()

    def __init__(self, parent: qt.QWidget) -> None:
        """一覧ごとに一つの入力元と、文字を選択した欄を保持する。"""
        super().__init__(parent)
        self._source: FieldSelectionTarget | None = None
        self._others: set[FieldSelectionTarget] = set()

    @property
    def source(self) -> FieldSelectionTarget | None:
        """選択中の入力元を返す。取消やフォーカス移動後はNoneを返す。"""
        return self._source

    def _set_source(self, source: FieldSelectionTarget | None) -> None:
        """一時入力欄への切替時にも、現在の入力元だけで確定を受け取る。"""
        old, self._source = self._source, source
        if old is not None and qt.isValid(old):
            old.removeEventFilter(self)
            old.editingFinished.disconnect(self._reselect)
        if source is not None:
            source.installEventFilter(self)
            source.editingFinished.connect(self._reselect)

    @qt.Slot()
    def _reselect(self) -> None:
        """同じ欄で入力を続けるとき、確定後の表示文字を全選択し直す。"""
        source = self._source
        if source is None or not source.hasFocus():
            return
        # 演算中に増減した対象を通常入力の範囲に戻す
        self.committed.emit()
        if source is not self._source:
            return
        source.selectAll()
        for field in self._others:
            field.selectAll()

    def begin(self, source: FieldSelectionTarget) -> None:
        """縦方向の確定後、下書きを処理した開始欄の文字を一度だけ全選択する。"""
        self.clear()
        if _editable(source):
            self._set_source(source)
            source.selectAll()

    def transfer(
        self, source: FieldSelectionTarget, editor: qt.QLineEdit
    ) -> None:
        """同じ欄の上に一時入力欄を開く場合、フォーカス移動前に監視を移す。"""
        if source is self._source:
            self._set_source(editor)

    def set_targets(self, fields: Iterable[FieldSelectionTarget]) -> None:
        """選択対象のうち、増減した欄だけに文字選択や解除を行う。"""
        if self._source is None:
            return
        # 継続中の欄は表示・入力可否の変更を監視しており、再照会は不要
        targets = {
            field
            for field in fields
            if field is not self._source
            and (field in self._others or _editable(field))
        }
        for field in self._others - targets:
            self._release(field)
        for field in targets - self._others:
            field.installEventFilter(self)
            field.selectAll()
        self._others = targets

    def _release(self, field: FieldSelectionTarget) -> None:
        """内部文字欄を取り直し、行の再利用時に選択表示を残さない。"""
        if qt.isValid(field):
            field.removeEventFilter(self)
            line = (
                field if isinstance(field, qt.QLineEdit) else field.lineEdit()
            )
            line.deselect()

    def clear(self) -> None:
        """入力元の文字編集を維持し、他の欄の全選択と監視を解除する。"""
        self._set_source(None)
        others, self._others = self._others, set()
        for field in others:
            self._release(field)

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """入力欄の通常操作を保ち、取消やフォーカス移動、非表示時に解除する。"""
        kind = event.type()
        types = qt.QEvent.Type
        if kind in (
            types.Hide,
            types.DeferredDelete,
            types.EnabledChange,
            types.ReadOnlyChange,
        ):
            if watched is self._source:
                self.clear()
            elif (
                isinstance(watched, FieldSelectionTarget)
                and watched in self._others
            ):
                self._others.remove(watched)
                self._release(watched)
        elif watched is self._source:
            if kind in (types.FocusOut, types.WindowDeactivate):
                self.clear()
            elif isinstance(watched, (qt.QSpinBox, qt.QDoubleSpinBox)) and (
                kind == types.Wheel
                or (
                    kind == types.MouseButtonPress
                    and isinstance(event, qt.QtGui.QMouseEvent)
                    and not watched.lineEdit()
                    .geometry()
                    .contains(event.position().toPoint())
                )
            ):
                # 矢印ボタンやホイールは、文字の確定を待たずに値を変更する
                self.clear()
            elif kind == types.KeyPress and isinstance(
                event, qt.QtGui.QKeyEvent
            ):
                key = qt.Qt.Key
                if event.key() in (
                    key.Key_Escape,
                    key.Key_Tab,
                    key.Key_Backtab,
                ) or (
                    not isinstance(watched, qt.QLineEdit)
                    and event.key()
                    in (
                        key.Key_Up,
                        key.Key_Down,
                        key.Key_PageUp,
                        key.Key_PageDown,
                    )
                ):
                    self.clear()
        return False
