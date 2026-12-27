# coding: utf-8
"""各ツールの開発メニューと表示設定を管理するメニューバー。"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from ...ui import qt
from ...ui._bool_preference import read_bool, write_bool
from ...ui.dialog import warning_near
from .settings import get_ui_settings_file

__all__ = ["ToolMenuBar"]

_VISIBLE_KEY = "preferences/development_menu_visible"
_MODIFIERS = (
    qt.Qt.KeyboardModifier.ControlModifier
    | qt.Qt.KeyboardModifier.AltModifier
    | qt.Qt.KeyboardModifier.ShiftModifier
)


def _add_action(menu: qt.QMenu, text: str) -> qt.QAction:
    """メニューの破棄と同時に解放する項目を作る。"""
    action = qt.QAction(text, menu)
    cast(Callable[[qt.QAction], None], getattr(menu, "addAction"))(action)
    return action


class ToolMenuBar(qt.QMenuBar):
    """開発用アクションがあるツールでだけ「開発」を表示できるメニューバー。

    通常のメニューは `addMenu()` で追加する。右クリック時には
    `context_menu_requested` に空の `QMenu` を渡し、ツール固有の項目を
    追加した後、Ctrl＋Alt＋Shift＋右クリックのときだけ表示設定を末尾に置く。
    """

    context_menu_requested = qt.Signal(qt.QMenu)

    def __init__(self, parent: qt.QWidget | None = None) -> None:
        """ツールのウィンドウ内で使うメニューバーを作る。"""
        super().__init__(parent)
        self.setNativeMenuBar(False)
        self._development_menu: qt.QMenu | None = None

    def add_development_action(
        self, text: str, callback: Callable[[], object]
    ) -> qt.QAction:
        """「開発」に実行項目を登録する。通常のメニューを追加した後に呼ぶ。

        最初の登録時にMayaの年版ごとの共通設定を復元する。初期値は非表示。
        チェックの変更は操作したバーと、その後に作るバーに反映する。

        Args:
            text: 「開発」に表示する項目名。
            callback: 項目を選んだときに引数なしで実行する処理。

        Returns:
            有効状態やツールチップを設定できる登録済みの項目。
        """
        if self._development_menu is None:
            self._development_menu = self._create_development_menu()
        action = _add_action(self._development_menu, text)
        action.triggered.connect(lambda: callback())
        return action

    def _create_development_menu(self) -> qt.QMenu:
        """ヘルプがあればその左、なければ末尾に開発メニューを配置する。"""
        file = get_ui_settings_file("_common/preferences")
        menu = qt.QMenu("開発", self)
        visible = read_bool(file, _VISIBLE_KEY, False)
        menu.menuAction().setVisible(visible is True)
        for action in self.actions():
            if action.text().replace("&", "") in ("ヘルプ", "Help"):
                self.insertMenu(action, menu)
                break
        else:
            self.addMenu(menu)
        return menu

    def contextMenuEvent(self, event: qt.QtGui.QContextMenuEvent) -> None:
        """通常の項目を優先し、項目がなければ親の右クリック操作を維持する。"""
        menu = qt.QMenu(self)
        self.context_menu_requested.emit(menu)

        # キーボードからのメニュー要求や、修飾キーが異なる操作は対象外
        if (
            self._development_menu is not None
            and event.reason() == qt.QtGui.QContextMenuEvent.Reason.Mouse
            and event.modifiers() == _MODIFIERS
        ):
            toggle = _add_action(menu, "開発メニューを表示")
            toggle.setCheckable(True)
            toggle.setChecked(self._development_menu.menuAction().isVisible())
            toggle.triggered.connect(self._set_development_visible)

        if menu.isEmpty():
            menu.deleteLater()
            super().contextMenuEvent(event)
            return
        event.accept()
        # 項目の実行やキャンセルで非表示になった一時メニューも解放する
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(event.globalPos())

    def _set_development_visible(self, visible: bool) -> None:
        """保存に成功した場合だけ、操作したバーの表示を切り替える。"""
        if self._development_menu is None:
            return
        file = get_ui_settings_file("_common/preferences")
        try:
            write_bool(file, _VISIBLE_KEY, visible, "開発メニューの表示設定")
        except RuntimeError as error:
            warning_near(self, "開発メニュー", str(error), qt.QCursor.pos())
            return
        self._development_menu.menuAction().setVisible(visible)
