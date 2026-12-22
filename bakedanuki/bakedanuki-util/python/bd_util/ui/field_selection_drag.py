# coding: utf-8
"""入力欄の縦ドラッグを行選択へ渡し、横ドラッグは文字選択に残す。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TypeAlias, TypeVar

from . import qt
from ._drag import DragDirection

__all__ = ["FieldSelectionDrag", "FieldSelectionTarget"]

FieldSelectionTarget: TypeAlias = (
    qt.QSpinBox | qt.QDoubleSpinBox | qt.QLineEdit
)
_Targets: TypeAlias = dict[FieldSelectionTarget, object]
_Key = TypeVar("_Key")
_LEFT = qt.Qt.MouseButton.LeftButton


@dataclass(slots=True)
class _Press:
    """開始欄と押下位置を保持し、縦に決まった後だけ通知済みの位置を記録する。"""

    key: object
    field: FieldSelectionTarget
    origin: qt.QPoint
    last: qt.QPoint | None = None

    def available(self) -> bool:
        """選択後に入力を続けられる欄か調べる。"""
        return (
            qt.isValid(self.field)
            and self.field.isVisible()
            and self.field.isEnabled()
            and not self.field.isReadOnly()
        )


class FieldSelectionDrag(qt.QObject):
    """数値・Step・文字入力欄で始めた左ドラッグのうち、縦の行選択を通知する。

    縦に決まると `started(key, origin)`、続いて `moved(position)` を送る。
    座標は全て画面上の論理ピクセル。範囲の決定は利用側に任せる。
    解放時に開始欄の文字を全選択して `finished`、中断時に `cancelled` を送る。
    クリック、横ドラッグ、修飾キー付きの押下では通知しない。
    """

    started = qt.Signal(object, qt.QPoint)
    moved = qt.Signal(qt.QPoint)
    finished = qt.Signal()
    cancelled = qt.Signal()

    def __init__(
        self,
        parent: qt.QWidget,
        *,
        threshold: float = DragDirection.THRESHOLD,
        horizontal_ratio: float = DragDirection.HORIZONTAL_RATIO,
    ) -> None:
        """名前欄の `ValueDrag` と同じ基準で方向を判定する。

        Args:
            parent: 登録する入力欄を含むウィジェット。
            threshold: 方向を決める最小距離。既定は6論理ピクセル。
            horizontal_ratio: 横とみなす縦移動に対する横移動の最小比率。
                既定は1.5。

        Raises:
            TypeError: 距離や比率が数値以外の場合。
            ValueError: 距離や比率が有限の正数でない場合。
        """
        super().__init__(parent)
        self._parent = parent
        self._direction = DragDirection(threshold, horizontal_ratio)
        self._fields: _Targets = {}
        self._press: _Press | None = None
        parent.destroyed.connect(self.cancel)

    @property
    def is_active(self) -> bool:
        """縦の行選択に決まってから解放・中断までの間だけ `True` を返す。"""
        return self._press is not None and self._press.last is not None

    def set_fields(self, fields: Mapping[_Key, FieldSelectionTarget]) -> None:
        """進行中の操作を中断し、行と列を識別できるキーで入力欄を登録する。

        Args:
            fields: 開始キーと数値欄または文字欄の対応。
                数値欄は内部の文字欄も同じキーで監視する。空なら全て解除する。

        Raises:
            TypeError: 対象外の部品を指定した場合。
            ValueError: 親の配下にない部品や同じ欄を重複して指定した場合。
        """
        targets: _Targets = {}
        seen: set[qt.QWidget] = set()
        for key, field in fields.items():
            if not isinstance(field, FieldSelectionTarget):
                raise TypeError("数値欄または文字入力欄を指定してください")
            parts = (
                (field,)
                if isinstance(field, qt.QLineEdit)
                else (field, field.lineEdit())
            )
            for part in parts:
                if part in seen or not self._parent.isAncestorOf(part):
                    raise ValueError(
                        "親の配下で異なる入力欄を指定してください"
                    )
                seen.add(part)
            targets[field] = key

        # 登録を検証してから付け替え、残った欄のイベント処理順を保つ
        self.cancel()
        for field in self._fields.keys() - targets.keys():
            if qt.isValid(field):
                field.removeEventFilter(self)
                if not isinstance(field, qt.QLineEdit):
                    field.lineEdit().removeEventFilter(self)
        for field in targets.keys() - self._fields.keys():
            field.installEventFilter(self)
            if not isinstance(field, qt.QLineEdit):
                field.lineEdit().installEventFilter(self)
        self._fields = targets

    def cancel(self) -> None:
        """判定待ちも含めて監視を終え、開始済みの行選択だけに中断を通知する。"""
        press = self._stop()
        if press is not None and press.last is not None:
            self.cancelled.emit()

    def _stop(self) -> _Press | None:
        """通知先で欄を再登録しても終了が重ならないように監視を先に外す。"""
        press, self._press = self._press, None
        if press is not None:
            app = qt.QApplication.instance()
            if app is not None:
                app.removeEventFilter(self)
        return press

    def _begin(self, watched: qt.QWidget, event: qt.QtGui.QMouseEvent) -> None:
        """文字部分の左押下だけを記録し、通常のクリックは入力欄に届ける。"""
        if (
            event.button() != _LEFT
            or event.buttons() != _LEFT
            or event.modifiers() != qt.Qt.KeyboardModifier.NoModifier
        ):
            return
        # Maya本体では内部文字欄のPythonラッパーが差し替わるため、親で照合する
        field = watched
        if isinstance(watched, qt.QLineEdit) and watched not in self._fields:
            field = watched.parentWidget()
        if (
            not isinstance(field, FieldSelectionTarget)
            or field not in self._fields
        ):
            return
        key = self._fields[field]
        if watched is field and not isinstance(field, qt.QLineEdit):
            # 矢印や枠の操作は数値欄の標準処理に任せる
            rect = field.lineEdit().geometry()
            if not rect.contains(event.position().toPoint()):
                return
        press = _Press(key, field, event.globalPosition().toPoint())
        app = qt.QApplication.instance()
        if app is not None and press.available():
            self._press = press
            app.installEventFilter(self)

    def _finish(self, press: _Press) -> None:
        """文字欄のクリック処理を閉じてから、開始欄での連続入力を準備する。"""
        self._stop()
        if not press.available():
            self.cancelled.emit()
            return

        # 欄外で離しても初回クリックの全選択予約を次の押下へ残さない
        field = press.field
        line = field if isinstance(field, qt.QLineEdit) else field.lineEdit()
        release = qt.QtGui.QMouseEvent(
            qt.QEvent.Type.MouseButtonRelease,
            qt.QPointF(line.mapFromGlobal(press.origin)),
            qt.QPointF(press.origin),
            _LEFT,
            qt.Qt.MouseButton.NoButton,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(line, release)
        if press.available():
            field.setFocus()
        if press.available() and field.hasFocus():
            field.selectAll()
            self.finished.emit()
        else:
            self.cancelled.emit()

    def _track(self, press: _Press, event: qt.QtGui.QMouseEvent) -> bool:
        """横なら文字選択に戻し、縦なら列をまたいでも押下元を維持する。"""
        point = event.globalPosition().toPoint()
        release = event.type() == qt.QEvent.Type.MouseButtonRelease
        if press.last is None:
            delta = point - press.origin
            direction = self._direction.resolve(delta.x(), delta.y())
            if direction is None and not release:
                # しきい値未満でも文字の境界をまたぐ短い選択は維持する
                return False
            if direction != "vertical":
                self._stop()
                return False
            press.last = press.origin
            self.started.emit(press.key, press.origin)

        # 受信側で操作を中断したり、欄を差し替えたりする場合がある
        if self._press is press and press.last != point:
            press.last = point
            self.moved.emit(point)
        if release and self._press is press:
            self._finish(press)
        return True

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """押下中だけ欄外での解放や操作元の非表示、Escによる中断も検出する。"""
        types = qt.QEvent.Type
        kind = event.type()
        press = self._press
        if press is None:
            if (
                kind == types.MouseButtonPress
                and isinstance(event, qt.QtGui.QMouseEvent)
                and isinstance(watched, qt.QWidget)
            ):
                self._begin(watched, event)
            return False

        if isinstance(event, qt.QtGui.QMouseEvent):
            if not press.available():
                self.cancel()
            elif kind == types.MouseMove:
                if event.buttons() & _LEFT:
                    return self._track(press, event)
                self.cancel()
            elif kind == types.MouseButtonRelease and event.button() == _LEFT:
                return self._track(press, event)
            elif kind in (types.MouseButtonPress, types.MouseButtonDblClick):
                # 数値欄の余白で親へ伝播した同じ押下は新しい操作に数えない
                if (
                    kind == types.MouseButtonPress
                    and event.button() == _LEFT
                    and event.globalPosition().toPoint() == press.origin
                ):
                    return False
                self.cancel()
        elif (
            kind in (types.ShortcutOverride, types.KeyPress)
            and isinstance(event, qt.QtGui.QKeyEvent)
            and event.key() == qt.Qt.Key.Key_Escape
        ):
            event.accept()
            if kind == types.KeyPress:
                self.cancel()
            return True
        elif kind == types.ApplicationDeactivate or (
            watched is self and kind == types.DeferredDelete
        ):
            self.cancel()
        elif kind == types.FocusOut and watched is press.field:
            self.cancel()
        elif kind in (
            types.WindowDeactivate,
            types.UngrabMouse,
            types.Hide,
            types.Close,
            types.DeferredDelete,
            types.EnabledChange,
            types.ReadOnlyChange,
        ) and isinstance(watched, qt.QWidget):
            if (
                not press.available()
                or watched is press.field
                or watched.isAncestorOf(press.field)
                or press.field.isAncestorOf(watched)
            ):
                self.cancel()
        return False
