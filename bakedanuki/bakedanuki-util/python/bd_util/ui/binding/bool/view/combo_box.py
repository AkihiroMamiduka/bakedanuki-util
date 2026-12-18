# coding: utf-8
from __future__ import annotations

from collections.abc import Callable

from .... import qt
from ..._view_source import ViewSourceConnections
from ..binding import BoolBinding
from ..store import BoolValueStore
from ..view_model import BoolViewModel
from ._source import resolve_bool_view_source


class BoolComboBox(qt.QComboBox):
    """`BoolViewModel` を Off／On 項目で表示・操作するコンボボックス。"""

    def __init__(
        self,
        view_model: BoolViewModel | BoolBinding[BoolValueStore],
        false_text: str = "Off",
        true_text: str = "On",
        parent: qt.QWidget | None = None,
        *,
        wheel_requires_focus: bool = False,
    ) -> None:
        """bool値をFalse・Trueの二つの項目で表示する。

        Args:
            view_model: 操作するViewModelまたはそのBinding。
            false_text: ``False`` の表示文字列。
            true_text: ``True`` の表示文字列。
            parent: Qtの親Widget。
            wheel_requires_focus: ``True`` の場合はフォーカス時だけホイールで編集する。
        """
        if type(wheel_requires_focus) is not bool:
            raise TypeError("wheel_requires_focusにはboolを指定してください")
        view_model, binding = resolve_bool_view_source(view_model)
        super().__init__(parent)
        self._binding = binding
        self._view_model = view_model
        self._source_connections = ViewSourceConnections(self)
        self._value_request_handler: Callable[[bool], bool] | None = None
        self._index_change = qt.QTimer(self)
        self._index_change.setSingleShot(True)
        self.set_wheel_requires_focus(wheel_requires_focus)
        self.addItem(false_text, False)
        self.addItem(true_text, True)
        self.set_source(binding if binding is not None else view_model)
        self.currentIndexChanged.connect(self._index_changed)
        self.activated.connect(self._activate_index)

    def set_source(
        self, source: BoolViewModel | BoolBinding[BoolValueStore]
    ) -> None:
        """表示名と入力設定を保ち、値を書き込まずに表示先を交換する。

        開いた候補は閉じる。元の`Binding`は呼び出し側で破棄する。

        Args:
            source: 生存中の`BoolViewModel`または`BoolBinding`。
        """
        view_model, binding = resolve_bool_view_source(source)
        generation = self._source_connections.generation
        with qt.QtCore.QSignalBlocker(self):
            self.hidePopup()
            if (
                generation != self._source_connections.generation
                or not qt.isValid(self)
            ):
                return
            if view_model.is_disposed:
                raise RuntimeError("表示対象のBoolViewModelは終了しています")
            self._source_connections.clear()
            self._view_model = view_model
            self._binding = binding
            self._source_connections.connect(
                view_model.value.changed, self._update_current_value
            )
            self._source_connections.connect(
                view_model.set_value_command.can_execute_changed,
                self.setEnabled,
            )
            self._source_connections.connect(
                view_model.destroyed,
                self._on_view_model_destroyed,
                queued=True,
                discard_args=True,
            )
            self._update_current_value(view_model.value.value)
            self.setEnabled(view_model.set_value_command.can_execute)

    @property
    def view_model(self) -> BoolViewModel:
        """表示・操作対象のViewModelを返す。"""
        view_model = self._valid_view_model()
        if view_model is None:
            raise RuntimeError("表示対象のBoolViewModelは破棄されています")
        return view_model

    def wheel_requires_focus(self) -> bool:
        """ホイール入力にフォーカスを必須とする設定を返す。"""
        return self._wheel_requires_focus

    def set_wheel_requires_focus(self, required: bool) -> None:
        """必須時はフォーカスのないホイール入力を親へ渡す。"""
        if type(required) is not bool:
            raise TypeError("requiredにはboolを指定してください")
        self._wheel_requires_focus = required
        self.setFocusPolicy(
            qt.Qt.FocusPolicy.StrongFocus
            if required
            else qt.Qt.FocusPolicy.WheelFocus
        )

    def wheelEvent(self, e: qt.QtGui.QWheelEvent) -> None:
        """フォーカス設定に従い、選択項目を切り替える。"""
        if self._wheel_requires_focus and not self.hasFocus():
            e.ignore()
            return
        super().wheelEvent(e)

    def setValueRequestHandler(
        self, handler: Callable[[bool], bool] | None
    ) -> None:
        """同じ項目の再選択を含む明示入力の委譲先を設定する。

        Args:
            handler: 入力を処理したら`True`を返す関数。`False`を返した
                場合や委譲先が`None`の場合は表示元のCommandへ渡す。
        """
        if handler is not None and not callable(handler):
            raise TypeError(
                "handlerには呼出し可能な関数またはNoneを指定してください"
            )
        self._value_request_handler = handler

    def _index_changed(self, index: int) -> None:
        """同じ操作で続けて届く`activated`だけを次のイベントまで抑止する。"""
        self._index_change.start(0)
        self._request_index(index)

    def _activate_index(self, index: int) -> None:
        """値が変わらないときも、明示的な再選択を委譲先へ一度だけ伝える。"""
        if self._index_change.isActive():
            self._index_change.stop()
            return
        if self._value_request_handler is not None:
            self._request_index(index)

    def _request_index(self, index: int) -> None:
        """操作中に表示先が変わった場合は旧入力を引き継がない。"""
        view_model = self._valid_view_model()
        if view_model is None or view_model.is_disposed:
            self.setEnabled(False)
            return

        value = self.itemData(index)
        if not isinstance(value, bool):
            self._update_current_value(view_model.value.value)
            raise RuntimeError("BoolComboBoxの選択項目にはbool dataが必要です")

        generation = self._source_connections.generation
        try:
            handler = self._value_request_handler
            handled = handler is not None and handler(value)
            if (
                not handled
                and generation == self._source_connections.generation
            ):
                view_model.set_value_command.execute(value)
        finally:
            # 委譲先が他の対象だけを書き換えた場合も、代表の実値を表示する
            if (
                generation == self._source_connections.generation
                and qt.isValid(self)
                and not view_model.is_disposed
            ):
                self._update_current_value(view_model.value.value)

    def _update_current_value(self, value: bool) -> None:
        """Commandを再実行せずViewModelの実値を表示する。"""
        index = self.findData(value)
        if index < 0:
            raise RuntimeError("BoolComboBoxに表示対象のbool dataがありません")

        blocker = qt.QtCore.QSignalBlocker(self)
        try:
            self.setCurrentIndex(index)
        finally:
            del blocker

    def _valid_view_model(self) -> BoolViewModel | None:
        """C++ objectも生存しているViewModelだけを返す。"""
        view_model = self._view_model
        if not qt.isValid(view_model):
            return None
        return view_model

    @qt.Slot()
    def _on_view_model_destroyed(self) -> None:
        """次のevent loopでViewModel破棄後のUI入力を停止する。"""
        self.setEnabled(False)
