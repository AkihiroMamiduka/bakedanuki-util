# coding: utf-8
"""未フォーカス時のホイール編集メニューの同期と通知を検証する。"""

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

import pytest

from bd_util.ui import (
    SettingsPath,
    UnfocusedWheelMenu,
    UnfocusedWheelSettings,
    qt,
)


@pytest.fixture
def menu(qt_application: qt.QApplication) -> Iterator[qt.QMenu]:
    """各テストで設定メニューと配下の部品をまとめて破棄する。"""
    settings_menu = qt.QMenu("設定")
    yield settings_menu
    settings_menu.deleteLater()
    qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _settings(root: Path, tool: str) -> UnfocusedWheelSettings:
    """共通の保存先を使い、個別設定だけをツールごとに分ける。"""
    return UnfocusedWheelSettings(
        root / "common.ini",
        root / f"{tool}.ini",
        SettingsPath(f"{tool}/preferences/main"),
    )


def _assert_override(wheel: UnfocusedWheelMenu, value: bool | None) -> None:
    """個別指定と一致する項目だけにチェックがあることを確認する。"""
    assert wheel.settings.override is value
    for key, action in wheel.override_actions.items():
        assert action.isChecked() is (key is value)


def test_menu_uses_restored_settings(menu: qt.QMenu, tmp_path: Path) -> None:
    """共通ON・個別OFFの状態をメニュー作成時から区別して表示する。"""
    settings = _settings(tmp_path, "a")
    settings.set_common_enabled(True)
    settings.set_override(False)
    wheel = UnfocusedWheelMenu(menu, settings)
    section, common, submenu = menu.actions()
    assert section.text() == "未フォーカス時のホイール編集"
    assert not section.isEnabled()
    assert common == wheel.common_action and common.text() == "共通設定"
    assert common.isCheckable() and common.isChecked()
    assert submenu == wheel.override_menu.menuAction()
    assert wheel.override_menu.title() == "ツール個別設定"
    actions = wheel.override_menu.actions()
    assert actions == [wheel.override_actions[v] for v in (None, False, True)]
    assert [a.text() for a in actions] == ["共通設定を使用", "OFF", "ON"]
    _assert_override(wheel, False)

    # 設定から直接変更してもチェックが追従し、実効値だけを通知する
    changes: list[bool] = []
    wheel.enabled_changed.connect(changes.append)
    settings.set_common_enabled(False)
    assert not common.isChecked()
    settings.set_override(True)
    _assert_override(wheel, True)
    assert changes == [True]


def test_menus_share_common_setting(menu: qt.QMenu, tmp_path: Path) -> None:
    """双方向に共通設定を反映し、固定中は入力欄への通知を抑える。"""
    first = UnfocusedWheelMenu(menu, _settings(tmp_path, "a"))
    second = UnfocusedWheelMenu(qt.QMenu(menu), _settings(tmp_path, "b"))
    changes: list[bool] = []
    first.enabled_changed.connect(changes.append)
    assert not first.common_action.isChecked()
    _assert_override(first, None)

    first.override_actions[False].trigger()
    second.common_action.trigger()
    assert first.common_action.isChecked() and second.settings.enabled
    _assert_override(first, False)
    assert not first.settings.enabled and not changes

    # 継承に戻し、同じ項目を再選択しても二重に通知しない
    first.override_actions[None].trigger()
    first.override_actions[None].trigger()
    _assert_override(first, None)
    assert first.settings.enabled and changes == [True]
    first.common_action.setChecked(False)
    assert not second.common_action.isChecked()
    assert not second.settings.enabled and changes == [True, False]


def test_dispose_stops_wheel_menu(menu: qt.QMenu, tmp_path: Path) -> None:
    """画面の終了後は通知もメニュー操作による書き込みも止める。"""
    wheel = UnfocusedWheelMenu(menu, _settings(tmp_path, "a"))
    changes: list[bool] = []
    wheel.enabled_changed.connect(changes.append)
    wheel.dispose()
    wheel.dispose()
    other = _settings(tmp_path, "b")
    other.set_common_enabled(True)
    assert not wheel.common_action.isChecked() and not changes
    other.set_common_enabled(False)
    wheel.common_action.trigger()
    wheel.override_actions[True].trigger()
    assert not wheel.settings.common_enabled
    assert wheel.settings.override is None
    assert not changes


def test_override_cannot_lose_its_check(
    menu: qt.QMenu, tmp_path: Path
) -> None:
    """Mayaで遅れてチェックが外れても設定を変更せず1項目を選択する。"""
    wheel = UnfocusedWheelMenu(menu, _settings(tmp_path, "a"))
    changes: list[bool] = []
    wheel.settings.changed.connect(lambda: changes.append(True))
    for value in (False, True, None):
        wheel.override_actions[value].trigger()
        changes.clear()
        wheel.override_actions[value].setChecked(False)
        _assert_override(wheel, value)
        assert not changes


def test_restore_checks_when_save_fails(
    menu: qt.QMenu, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """保存失敗時に共通・個別のチェックを復元し、実効値を通知しない。"""
    warning = Mock(return_value=qt.QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(
        "bd_util.ui.unfocused_wheel_menu.warning_near", warning
    )
    blocked = tmp_path / "file"
    blocked.touch()
    wheel = UnfocusedWheelMenu(menu, _settings(blocked, "a"))
    changes: list[bool] = []
    wheel.enabled_changed.connect(changes.append)
    wheel.common_action.trigger()
    assert not wheel.common_action.isChecked()
    wheel.override_actions[True].trigger()
    _assert_override(wheel, None)
    assert warning.call_count == 2 and not changes
