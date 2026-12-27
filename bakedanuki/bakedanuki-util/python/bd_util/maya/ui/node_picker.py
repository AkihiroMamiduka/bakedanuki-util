# coding: utf-8
"""Maya のノードを入力、選択、ドロップから1つ指定する。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import cast
from weakref import ref

from maya.api import OpenMaya as om

from ..._dev.reload import register_reload_owner
from ...ui import apply_standard_control_style, qt
from ..node.inspection import inspect_node_selection
from ._node_picker_name import display_name, resolve_node
from .callback import MayaCallbackRegistry
from .compact_control import maya_standard_control_height

__all__ = ["NodePicker"]

_waiting: ref[NodePicker] | None = None


class NodePicker(qt.QWidget):
    """ノードの指定と実体の追跡を行う。シーンや Maya の選択は変更しない。

    `changed` は確定名、実体、エラーのいずれかの変更を通知する。
    `committed` は空欄・無効な名前も含め、ユーザーの指定が確定したときだけ
    通知する。次の選択を取得するときは `picking_changed(True)` から
    `picking_changed(False)` までの間に確定を通知する。
    `node_resolver` を使って入力を拒否した場合は直前の指定を保ち、
    `committed` の代わりに `rejected` で理由を通知する。
    """

    changed = qt.Signal()
    committed = qt.Signal()
    rejected = qt.Signal(str)
    picking_changed = qt.Signal(bool)

    def __init__(
        self,
        parent: qt.QWidget | None = None,
        *,
        allow_pick_next: bool = False,
        node_types: Iterable[str] = (),
        node_resolver: Callable[[om.MObject], om.MObject] | None = None,
    ) -> None:
        """取得ボタンと名前欄を横に並べる。

        Args:
            parent: 親ウィジェット。省略時は単独で表示できる。
            allow_pick_next: 右クリックから次の選択を取得する機能を有効にする。
            node_types: 許可する Maya のノード型名。完全一致で判定し、空なら
                全ての型を許可する。型名を1つだけ文字列で指定してもよい。
            node_resolver: 入力したノードから実際に追跡するノードを返す関数。
                指定できない場合は `ValueError` を送出する。空欄では呼ばない。
        """
        super().__init__(parent)
        self._types = (
            (node_types,) if isinstance(node_types, str) else tuple(node_types)
        )
        self._allow_pick_next = allow_pick_next
        self._node_resolver = node_resolver
        self._handle: om.MObjectHandle | None = None
        self._name = ""
        self._error = ""
        self._tracking: list[int] = []
        self._picking: list[int] = []
        self._callbacks = MayaCallbackRegistry(
            self, on_maya_exiting=self.dispose
        )
        self._refresh_timer = qt.QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.timeout.connect(self._refresh)
        self._pick_timer = qt.QTimer(self)
        self._pick_timer.setSingleShot(True)
        self._pick_timer.timeout.connect(self._take_selection)

        # 入力欄の通常のテキスト挿入は使わず、全体で1ノードを受け取る
        self.setAcceptDrops(True)
        self.button = qt.QPushButton(">", self)
        self.button.setFocusPolicy(qt.Qt.FocusPolicy.NoFocus)
        self.line_edit = qt.QLineEdit(self)
        self.line_edit.setAcceptDrops(False)
        self.line_edit.setAccessibleName("ノード名")
        self.line_edit.setPlaceholderText("ノード名")
        self.setFocusProxy(self.line_edit)
        self._height = maya_standard_control_height(self.line_edit)
        apply_standard_control_style(self.line_edit, height=self._height)
        self.button.setFixedHeight(self._height)
        self._update_button()
        layout = qt.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.button)
        layout.addWidget(self.line_edit, 1)

        self.line_edit.installEventFilter(self)
        self.line_edit.editingFinished.connect(self._finish_text)
        self.button.clicked.connect(self._button_clicked)
        if allow_pick_next:
            self.button.setContextMenuPolicy(
                qt.Qt.ContextMenuPolicy.CustomContextMenu
            )
            self.button.customContextMenuRequested.connect(self._menu)
        register_reload_owner(self)

    @property
    def node_name(self) -> str:
        """確定した名前を返す。未指定なら空文字列、消失時は最後の表示名。"""
        return self._name

    @property
    def node(self) -> om.MObject | None:
        """確定済みの有効なノードを返す。未指定、消失、型不一致なら `None`。"""
        if self._error or self._handle is None or not self._handle.isValid():
            return None
        return cast(om.MObject, self._handle.object())

    @property
    def error(self) -> str:
        """確定した指定を使用できない理由を返す。未指定と正常時は空文字列。"""
        return self._error

    @property
    def is_picking(self) -> bool:
        """次の選択の取得を待機しているか返す。"""
        return bool(self._picking)

    def set_node(self, value: str | om.MObject | None) -> None:
        """表示を同期する。待機を取り消し、`committed` は通知しない。

        Args:
            value: ノードの名前または実体。`None` と空文字列で指定を解除する。
                既定では一意に解決できない文字列を無効な指定として表示する。

        Raises:
            ValueError: `node_resolver` を指定し、名前の解決や変換に失敗した場合。
                直前の指定を維持し、`rejected` は通知しない。
        """
        self.cancel_pick()
        self._assign(value)

    def set_missing(self, name: str, reason: str) -> None:
        """退避中に失われた指定を、同名の別ノードに解決せず表示する。

        Args:
            name: 元の接続元などの最後に分かっている名前。
            reason: 指定を利用できない理由。ツールチップに表示する。

        `set_node()` と同様、表示だけを同期し、確定は通知しない。
        """
        if not name or not reason:
            raise ValueError("元の名前と利用できない理由を指定してください")
        self.cancel_pick()
        self._assign(None, missing=(name, reason))

    def _assign(
        self,
        value: str | om.MObject | None,
        *,
        missing: tuple[str, str] | None = None,
    ) -> None:
        """明示的に指定されたときだけ名前を解決し、以後は実体に追従する。"""
        if self._callbacks.is_disposed:
            return
        name, error = missing or ("", "")
        if isinstance(value, str):
            name = value.strip()
            try:
                node = resolve_node(name) if name else None
            except ValueError as exc:
                if self._node_resolver is not None:
                    raise
                node, error = None, str(exc)
        else:
            node = value

        # 元の監視を外す前に、親から子への変換などを完了する
        if node is not None and self._node_resolver is not None:
            node = self._node_resolver(node)
        handle = om.MObjectHandle(node) if node is not None else None
        if handle is not None and (
            not handle.isValid()
            or not handle.object().hasFn(om.MFn.kDependencyNode)
        ):
            raise ValueError("有効なノードを指定してください")
        # MObjectHandle は None と等値比較できない
        replaced = (
            handle is not self._handle
            if handle is None or self._handle is None
            else handle != self._handle
        )
        if replaced:
            self._refresh_timer.stop()
            self._callbacks.remove_many(self._tracking)
            self._tracking.clear()
            self._handle = handle
            if node is not None:
                self._watch_node(node)
        self._render(name, error, replaced, keep_draft=False)

    def _watch_node(self, node: om.MObject) -> None:
        """削除前に値を読まず、操作後に同じ実体の名前と生存を確認する。"""

        def watch(callback_id: int) -> None:
            """指定を変更した時点で外せるよう、対象の監視をまとめる。"""
            self._tracking.append(self._callbacks.register(callback_id))

        watch(om.MNodeMessage.addNodePreRemovalCallback(node, self._schedule))
        watch(om.MNodeMessage.addNameChangedCallback(node, self._schedule))
        for event in ("Undo", "Redo"):
            watch(om.MEventMessage.addEventCallback(event, self._schedule))
        # シーン全体の入れ替えでは個別の削除通知が届かない場合がある
        for scene in (om.MSceneMessage.kAfterNew, om.MSceneMessage.kAfterOpen):
            watch(om.MSceneMessage.addCallback(scene, self._schedule))
        if node.hasFn(om.MFn.kDagNode):
            # 同名の兄弟候補や親が変化すると、本体の改名なしでも表示パスが変わる
            watch(
                om.MEventMessage.addEventCallback(
                    "NameChanged", self._schedule
                )
            )
            watch(om.MDagMessage.addChildAddedCallback(self._schedule))
            watch(om.MDagMessage.addChildRemovedCallback(self._schedule))

    def _schedule(self, *_args: object) -> None:
        """同じ操作で発生する複数の通知をまとめる。"""
        if not self._refresh_timer.isActive():
            self._refresh_timer.start(0)

    def _refresh(self) -> None:
        """削除後や Undo 後にも名前では再検索せず、指定した実体だけを調べる。"""
        if self._handle is not None and not self._callbacks.is_disposed:
            if not self._handle.isAlive():
                self._callbacks.remove_many(self._tracking)
                self._tracking.clear()
            self._render(self._name, "", False, keep_draft=True)

    def _render(
        self, name: str, error: str, replaced: bool, *, keep_draft: bool
    ) -> None:
        """確定情報を更新し、外部の変更では入力途中の下書きを保つ。"""
        handle = self._handle
        if handle is not None:
            if not handle.isValid():
                error = "指定したノードは削除されました"
            else:
                node = handle.object()
                name = display_name(node)
                kind = om.MFnDependencyNode(node).typeName
                if self._types and kind not in self._types:
                    error = f"{kind} は対象外です。指定可能な型は {', '.join(self._types)} です"
        changed = replaced or (name, error) != (self._name, self._error)
        self._name, self._error = name, error
        if not keep_draft or (changed and not self.line_edit.isModified()):
            self._show_name()
        if changed:
            self.changed.emit()

    def _show_name(self) -> None:
        """確定名を表示し、空欄と無効な指定を区別する。"""
        line = self.line_edit
        line.setText(self._name)
        line.setToolTip(self._error or self._name)
        palette = qt.QtGui.QPalette()
        if self._error:
            palette.setColor(
                qt.QtGui.QPalette.ColorRole.Text, qt.QColor("#ef7777")
            )
        line.setPalette(palette)

    def _finish_text(self) -> None:
        """Enter とフォーカス移動が続いても、変更した内容だけを1回通知する。"""
        if self.is_picking or self._callbacks.is_disposed:
            return
        if self.line_edit.isModified() or self.line_edit.text() != self._name:
            self._commit(self.line_edit.text())

    def _commit(self, value: str | om.MObject) -> None:
        """利用側が編集対象を固定したまま確定を処理できる順で通知する。"""
        try:
            self._assign(value)
        except ValueError as error:
            # ダイアログでフォーカスを移す前に下書きを戻し、二重確定を防ぐ
            self._show_name()
            self.rejected.emit(str(error))
        else:
            self.committed.emit()
        finally:
            self.cancel_pick()

    def _take_selection(self) -> None:
        """コンポーネントとプラグを除いた最後の選択を受け取る。"""
        selected = inspect_node_selection()
        if selected.handles:
            self._commit(selected.handles[-1].object())

    def _button_clicked(self) -> None:
        """通常は現在の選択を取得し、待機中は取得を取り消す。"""
        if self.is_picking:
            self.cancel_pick()
        else:
            self._take_selection()

    def _drop_name(self, event: qt.QtGui.QDropEvent) -> str:
        """外部からコピーされる単一のノード名だけを取り出す。"""
        mime = event.mimeData()
        if (
            self.is_picking
            or self._callbacks.is_disposed
            or event.source() is self.line_edit
            or not (event.possibleActions() & qt.Qt.DropAction.CopyAction)
            or mime.hasUrls()
            or not mime.hasText()
        ):
            return ""
        name = mime.text().strip()
        if any(c.isspace() or c in "/\\,;" for c in name):
            return ""
        return name

    def dragEnterEvent(self, event: qt.QtGui.QDragEnterEvent) -> None:
        """欄を通過しただけでは確定せず、コピーできる形式か調べる。"""
        if self._drop_name(event):
            event.setDropAction(qt.Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event: qt.QtGui.QDropEvent) -> None:
        """選択状態に依存せずドロップした名前をその場で確定する。"""
        name = self._drop_name(event)
        if not name:
            event.ignore()
            return
        event.setDropAction(qt.Qt.DropAction.CopyAction)
        event.accept()
        self._commit(name)

    def _update_button(self) -> None:
        """待機中の取消操作をボタン上に明示する。"""
        text = "取消" if self.is_picking else ">"
        tip = (
            "次の選択の取得を取り消す（Esc）"
            if self.is_picking
            else "選択したノードを取得"
        )
        if self._allow_pick_next and not self.is_picking:
            tip += "\n右クリックで次の選択を待ちます"
        self.button.setText(text)
        self.button.setToolTip(tip)
        self.button.setAccessibleName(tip.splitlines()[0])
        self.button.setFixedWidth(
            max(
                self._height,
                self.button.fontMetrics().horizontalAdvance(text) + 10,
            )
        )

    def _menu(self, pos: qt.QPoint) -> None:
        """取得ボタンの右クリックから待機を開始または取り消す。"""
        menu = qt.QMenu(self)
        action = qt.QAction(
            "取消" if self.is_picking else "次に選択したノードを取得", menu
        )
        action.triggered.connect(
            self.cancel_pick if self.is_picking else self.start_pick
        )
        menu.addActions([action])
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(self.button.mapToGlobal(pos))

    def start_pick(self) -> None:
        """次のノード選択を待つ。機能が無効、または待機中なら何もしない。

        同時に待機する欄は1つ。他の欄の待機は先に取り消す。
        """
        global _waiting
        if (
            not self._allow_pick_next
            or self.is_picking
            or self._callbacks.is_disposed
        ):
            return
        previous = _waiting() if _waiting is not None else None
        if previous is not None and qt.isValid(previous):
            previous.cancel_pick()
        self._finish_text()
        _waiting = ref(self)
        self._picking.append(
            self._callbacks.register(
                om.MEventMessage.addEventCallback(
                    "SelectionChanged", self._selected
                )
            )
        )
        for event in (
            om.MSceneMessage.kBeforeNew,
            om.MSceneMessage.kBeforeOpen,
        ):
            self._picking.append(
                self._callbacks.register(
                    om.MSceneMessage.addCallback(event, self.cancel_pick)
                )
            )
        app = qt.QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        self.line_edit.setReadOnly(True)
        self._update_button()
        self.picking_changed.emit(True)

    def _selected(self, *_args: object) -> None:
        """Maya の選択変更処理が完了してから取得する。"""
        self._pick_timer.start(0)

    def cancel_pick(self, *_args: object) -> None:
        """選択の待機と保留中の取得を取り消す。待機中だけ終了を通知する。"""
        global _waiting
        if not self.is_picking:
            return
        _waiting = None
        self._pick_timer.stop()
        self._callbacks.remove_many(self._picking)
        self._picking.clear()
        app = qt.QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        self.line_edit.setReadOnly(False)
        self._update_button()
        self.picking_changed.emit(False)

    def eventFilter(self, watched: qt.QObject, event: qt.QEvent) -> bool:
        """Esc で待機を取り消す。文字入力中は下書きだけを取り消す。"""
        if (
            event.type()
            in (qt.QEvent.Type.ShortcutOverride, qt.QEvent.Type.KeyPress)
            and isinstance(event, qt.QtGui.QKeyEvent)
            and event.key() == qt.Qt.Key.Key_Escape
            and (
                self.is_picking
                or (watched is self.line_edit and self.line_edit.isModified())
            )
        ):
            event.accept()
            if event.type() == qt.QEvent.Type.KeyPress:
                if self.is_picking:
                    self.cancel_pick()
                else:
                    self._show_name()
            return True
        return super().eventFilter(watched, event)

    def hideEvent(self, event: qt.QtGui.QHideEvent) -> None:
        """タブの切り替えやウィンドウを閉じたときに待機を終了する。"""
        self.cancel_pick()
        super().hideEvent(event)

    def dispose(self) -> None:
        """再読み込みや利用終了時に全ての監視を外す。複数回呼び出せる。"""
        if not qt.isValid(self) or self._callbacks.is_disposed:
            return
        self.cancel_pick()
        self._refresh_timer.stop()
        self._callbacks.dispose()
        self.setEnabled(False)
