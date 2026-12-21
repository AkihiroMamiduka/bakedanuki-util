# coding: utf-8
"""未フォーカス時のホイール編集を設定する共通メニュー。"""

from __future__ import annotations

from collections.abc import Callable
from typing import cast

from . import qt
from .dialog import warning_near
from .menu import add_menu_section
from .unfocused_wheel_settings import UnfocusedWheelSettings

__all__ = ["UnfocusedWheelMenu"]

_TITLE = "未フォーカス時のホイール編集"
_OPTIONS: tuple[tuple[bool | None, str], ...] = (
    (None, "共通設定を使用"),
    (False, "OFF"),
    (True, "ON"),
)


def _checkable_action(menu: qt.QMenu, text: str) -> qt.QAction:
    """Mayaのドック接続後も同じ項目を参照できるよう親を明示する。"""
    action = qt.QAction(text, menu)
    action.setCheckable(True)
    cast(Callable[[qt.QAction], None], getattr(menu, "addAction"))(action)
    return action


class UnfocusedWheelMenu(qt.QObject):
    """共通設定のチェックとツールごとの3択を同じメニューに追加する。

    初期表示には `settings.enabled` を使う。以降は入力欄に適用する値が
    変わった場合だけ `enabled_changed` から新しい真偽値を通知する。
    """

    enabled_changed = qt.Signal(bool)

    def __init__(
        self, menu: qt.QMenu, settings: UnfocusedWheelSettings
    ) -> None:
        """復元済みの設定を表示し、他の画面からの変更も受信する。

        Args:
            menu: 項目を末尾に追加する設定メニュー。
            settings: このツールが利用するホイール編集設定。
        """
        super().__init__(menu)
        self.settings = settings
        self._enabled = settings.enabled
        self._disposed = False

        add_menu_section(menu, _TITLE)
        self.common_action = _checkable_action(menu, "共通設定")
        self.common_action.setToolTip(
            "「共通設定を使用」中の全ツールで、フォーカスのない欄の"
            "ホイール編集を切り替えます。"
        )
        self.override_menu = qt.QMenu("ツール個別設定", menu)
        menu.addMenu(self.override_menu)
        self._group = qt.QActionGroup(self)
        self._group.setExclusive(True)
        self.override_actions: dict[bool | None, qt.QAction] = {}
        for value, label in _OPTIONS:
            action = _checkable_action(self.override_menu, label)
            self._group.addAction(action)
            self.override_actions[value] = action

        # 初期チェックは保存処理を接続する前に合わせる
        self._sync()
        self.common_action.toggled.connect(self._set_common)
        self._group.triggered.connect(self._set_override)
        for action in self.override_actions.values():
            action.toggled.connect(self._keep_override_checked)
        settings.changed.connect(self._sync)

    def dispose(self) -> None:
        """画面の終了時にメニュー操作と設定変更の購読を解除する。"""
        if self._disposed:
            return
        self._disposed = True
        self.settings.changed.disconnect(self._sync)
        self.common_action.toggled.disconnect(self._set_common)
        self._group.triggered.disconnect(self._set_override)
        for action in self.override_actions.values():
            action.toggled.disconnect(self._keep_override_checked)

    def _keep_override_checked(self, checked: bool) -> None:
        """Mayaの遅延処理で3択が全て外れた場合だけ表示を戻す。"""
        if not checked and not any(
            action.isChecked() for action in self.override_actions.values()
        ):
            self.override_actions[self.settings.override].setChecked(True)

    def _sync(self) -> None:
        """個別指定で固定中も共通のチェックを最新の状態にする。"""
        with qt.QtCore.QSignalBlocker(self.common_action):
            self.common_action.setChecked(self.settings.common_enabled)
        self.override_actions[self.settings.override].setChecked(True)

        # チェックだけの変更では全ての属性行を更新しない
        enabled = self.settings.enabled
        if self._enabled != enabled:
            self._enabled = enabled
            self.enabled_changed.emit(enabled)

    def _set_common(self, enabled: bool) -> None:
        """共通設定のチェックを保存する。"""
        try:
            self.settings.set_common_enabled(enabled)
        except RuntimeError as error:
            self._restore_after_error(error)

    def _set_override(self, selected: qt.QAction) -> None:
        """選択した項目に対応する継承または個別の真偽値を保存する。"""
        for value, action in self.override_actions.items():
            if action is selected:
                try:
                    self.settings.set_override(value)
                except RuntimeError as error:
                    self._restore_after_error(error)
                return

    def _restore_after_error(self, error: RuntimeError) -> None:
        """保存に失敗した操作を取り消し、入力欄とチェックの不一致を防ぐ。"""
        self._sync()
        warning_near(
            self.override_menu.parentWidget(),
            _TITLE,
            str(error),
            qt.QCursor.pos(),
        )
