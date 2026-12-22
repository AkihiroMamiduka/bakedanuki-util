# coding: utf-8
"""独立した属性行の名前欄と入力欄を使った単独選択と範囲選択。"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence

from . import qt
from .attribute_row import AttributeNameLabel
from .field_selection_drag import FieldSelectionDrag, FieldSelectionTarget
from .field_text_selection import FieldTextSelection

__all__ = ["AttributeRowSelection"]


class AttributeRowSelection(qt.QObject):
    """表示中の属性名だけを選択し、入力欄のマウス操作を維持する。

    `selected_names()`の結果が変わると`selection_changed`を一度送る。
    入力欄の縦ドラッグでは選択変更前に `field_drag_started(name)` で
    操作元を通知する。未確定の入力はこの時点で処理できる。
    選択状態はこのオブジェクトが保持し、シーンや個人設定には保存しない。
    """

    selection_changed = qt.Signal()
    field_drag_started = qt.Signal(str)

    def __init__(self, parent: qt.QWidget) -> None:
        """属性行の一覧と同じ寿命で選択を管理する。"""
        super().__init__(parent)
        self._names: dict[AttributeNameLabel, str] = {}
        self._colors: dict[AttributeNameLabel, tuple[qt.QPalette, bool]] = {}
        self._selected: tuple[str, ...] = ()
        self._anchor: str | None = None
        self._press: qt.QPoint | None = None
        self._dragging = False
        self._drag_base: set[str] = set()
        self._field_drag = FieldSelectionDrag(parent)
        self._text = FieldTextSelection(parent)
        self._text.committed.connect(self.refresh_field_selection)
        self._fields: dict[tuple[str, int], FieldSelectionTarget] = {}
        self._field_names: Callable[[str, int], Iterable[str]] | None = None
        self._column = 0
        self._field_end: str | None = None
        self._field_drag.started.connect(self._begin_field_drag)
        self._field_drag.moved.connect(self._select_nearest)
        self._field_drag.cancelled.connect(self._text.clear)

    def set_rows(
        self,
        rows: Mapping[str, AttributeNameLabel],
        *,
        fields: Mapping[str, Sequence[FieldSelectionTarget]] | None = None,
        field_names: Callable[[str, int], Iterable[str]] | None = None,
    ) -> None:
        """表示順に名前欄を登録し、残った属性だけを選択し直す。

        Args:
            rows: 属性の識別名と名前欄の対応。折りたたんだ行などは除く。
                空の辞書で全ての監視と選択色を解除する。
            fields: 縦ドラッグを受け付ける属性名と各入力欄の組。
                同じ位置の欄を同じ列として文字を全選択する。省略時は名前欄のみ。
            field_names: 開始行の識別名と0始まりの列番号から、文字選択の対象を
                返す関数。省略時は選択中の全行。同じ列のない行も行選択には含める。

        Raises:
            TypeError: 数値欄・文字欄以外の入力部品を指定した場合。
            ValueError: 同じ欄の重複、親の配下にない入力欄、
                `rows` にない属性の入力欄を指定した場合。
        """
        names = {label: name for name, label in rows.items()}
        if len(names) != len(rows):
            raise ValueError("属性ごとに異なる名前欄を指定してください")
        if fields is not None and not fields.keys() <= rows.keys():
            raise ValueError("入力欄は登録する属性に指定してください")
        targets = {
            (name, column): field
            for name, parts in (fields or {}).items()
            for column, field in enumerate(parts)
        }
        self._field_drag.set_fields(targets)
        self._text.clear()
        self._fields = targets
        self._field_names = field_names

        # 同じ属性を別の部品で表示するときも古い名前欄の配色を戻す
        self._press = None
        for label in self._names.keys() - names.keys():
            if qt.isValid(label):
                label.removeEventFilter(self)
            self._restore(label)
        for label in names.keys() - self._names.keys():
            label.installEventFilter(self)
        self._names = names
        if self._anchor not in rows:
            self._anchor = None
        self._select(set(self._selected))

    def selected_names(self) -> tuple[str, ...]:
        """選択中の属性の識別名を表示順で返す。"""
        return self._selected

    def refresh_field_selection(self) -> None:
        """演算子などで編集対象が変わった場合も、入力中の同じ列だけを選び直す。"""
        if self._text.source is None or self._anchor is None:
            return
        names = self._selected
        if self._field_names is not None:
            allowed = set(self._field_names(self._anchor, self._column))
            names = tuple(name for name in names if name in allowed)
        self._text.set_targets(
            self._fields[name, self._column]
            for name in names
            if (name, self._column) in self._fields
        )

    def clear(self) -> None:
        """選択と範囲選択の起点を解除する。"""
        self._field_drag.cancel()
        self._text.clear()
        self._press = None
        self._anchor = None
        self._select(set())

    def select_for_menu(self, name: str) -> None:
        """未選択の表示行からメニューを開くときだけ単独選択にする。"""
        self._press = None
        if name in self._names.values() and name not in self._selected:
            self._anchor = name
            self._select({name})

    def _highlight(self, label: AttributeNameLabel) -> None:
        """名前欄の現在の配色を控えてから選択色を重ねる。"""
        if label in self._colors:
            return
        palette = label.palette()
        self._colors[label] = qt.QPalette(palette), label.autoFillBackground()
        role = qt.QPalette.ColorRole
        palette.setColor(role.Window, palette.color(role.Highlight))
        palette.setColor(role.WindowText, palette.color(role.HighlightedText))
        label.setPalette(palette)
        label.setAutoFillBackground(True)

    def _restore(self, label: AttributeNameLabel) -> None:
        """再構築で既に破棄された部品にも配色の記録を残さない。"""
        saved = self._colors.pop(label, None)
        if saved is not None and qt.isValid(label):
            label.setPalette(saved[0])
            label.setAutoFillBackground(saved[1])

    def _select(self, names: set[str]) -> None:
        """選択対象を表示順に整え、再配置後も名前欄だけを強調する。"""
        selected: list[str] = []
        for label, name in self._names.items():
            if name in names and qt.isValid(label):
                selected.append(name)
                self._highlight(label)
            else:
                self._restore(label)
        result = tuple(selected)
        if self._selected != result:
            self._selected = result
            if not self._field_drag.is_active:
                self._text.clear()
            self.selection_changed.emit()

    def _select_range(self, name: str) -> None:
        """押下前の選択を基準に、ドラッグ中の範囲の伸縮を反映する。"""
        if self._anchor is None:
            return
        order = tuple(self._names.values())
        start, end = sorted((order.index(self._anchor), order.index(name)))
        self._select(self._drag_base.union(order[start : end + 1]))

    def _begin_field_drag(
        self, key: tuple[str, int], _origin: qt.QPoint
    ) -> None:
        """縦方向に決まった時点で押下元を新たな範囲の起点にする。"""
        self._press = None
        self._anchor, self._column = key
        self._field_end = None
        self._drag_base.clear()
        self.field_drag_started.emit(key[0])
        if self._field_drag.is_active:
            self._text.begin(self._fields[key])

    def _select_nearest(self, position: qt.QPoint) -> None:
        """列や親の異なる行を、画面上の縦位置から選択する。"""
        nearest = min(
            (label for label in self._names if qt.isValid(label)),
            key=lambda label: abs(
                label.mapFromGlobal(position).y() - label.rect().center().y()
            ),
            default=None,
        )
        if nearest is not None:
            name = self._names[nearest]
            if self._field_drag.is_active:
                if self._field_end == name:
                    return
                self._field_end = name
            self._select_range(name)
            if self._field_drag.is_active:
                self.refresh_field_selection()

    def _begin(self, name: str, event: qt.QtGui.QMouseEvent) -> None:
        """通常の左押下、Ctrlによる反転、Shiftによる範囲選択を処理する。"""
        self._text.clear()
        modifiers = event.modifiers()
        ctrl = modifiers & qt.Qt.KeyboardModifier.ControlModifier
        shift = modifiers & qt.Qt.KeyboardModifier.ShiftModifier
        self._press = event.globalPosition().toPoint()
        self._dragging = False
        self._drag_base = set(self._selected) if ctrl else set()
        if shift and self._anchor is not None:
            self._select_range(name)
        else:
            self._anchor = name
            self._select(self._drag_base ^ {name})

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """名前欄で始まった左ドラッグを追い、右クリックは行へ渡す。"""
        if not isinstance(event, qt.QtGui.QMouseEvent) or not isinstance(
            watched, AttributeNameLabel
        ):
            return False
        kind = event.type()
        left = qt.Qt.MouseButton.LeftButton
        if kind == qt.QEvent.Type.MouseButtonPress and event.button() == left:
            # 入力中の値を操作前の選択へ確定してから、属性選択を変更する
            watched.setFocus(qt.Qt.FocusReason.MouseFocusReason)
            if watched in self._names:
                self._begin(self._names[watched], event)
            return True
        if self._press is None:
            return False
        if not event.buttons() & left:
            self._press = None
            return event.button() == left
        if kind != qt.QEvent.Type.MouseMove:
            return False

        # マウスを捕捉した名前欄から、別のグループ内の行まで縦位置で辿る
        position = event.globalPosition().toPoint()
        if not self._dragging:
            distance = (position - self._press).manhattanLength()
            if distance < qt.QApplication.startDragDistance():
                return True
            self._dragging = True
        self._select_nearest(position)
        return True
