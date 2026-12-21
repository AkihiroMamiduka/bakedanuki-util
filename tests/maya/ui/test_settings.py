# coding: utf-8
from pathlib import Path

import pytest

from bd_util.maya.ui import (
    create_ui_state_manager,
    create_unfocused_wheel_settings,
    get_ui_settings_file,
    get_ui_settings_root,
)
from bd_util.maya.ui import settings as maya_ui_settings
from bd_util.ui import SettingsPath, qt


def test_ui_settings_root_uses_maya_user_preferences(maya_cmds) -> None:
    # Mayaが返すversion別user preferences directoryを取得する。
    user_pref_dir = Path(maya_cmds.internalVar(userPrefDir=True))

    # bakedanukiのtool settings rootが配下に構成されることを確認する。
    assert get_ui_settings_root() == user_pref_dir / "bakedanuki" / "tools"


@pytest.mark.parametrize("tool", ["bd_ctrl_shp_editor", "bd_channel_box"])
def test_wheel_settings_ignore_old_action_and_survive_ui_reset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, tool: str
) -> None:
    """旧アクションを引き継がず、UI配置の初期化後も個別指定を残す。"""
    monkeypatch.setattr(
        maya_ui_settings, "get_ui_settings_root", lambda: tmp_path
    )
    path = SettingsPath(f"{tool}/preferences/main")
    file = get_ui_settings_file(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    ini = qt.QtCore.QSettings(str(file), qt.QtCore.QSettings.Format.IniFormat)

    # 従来のホイール編集をONにしていたツールの保存状態を再現する
    old = "preferences/main/ui_state/widgets/wheel_editing_without_focus"
    ini.setValue("preferences/main/ui_state/schema_version", 1)
    ini.setValue(f"{old}/type", "checkable_action")
    ini.setValue(f"{old}/state", 1)
    ini.sync()
    old_keys = set(ini.allKeys())
    wheel = create_unfocused_wheel_settings(path)
    assert wheel.override is None
    assert not wheel.common_enabled and not wheel.enabled

    # 共通設定は別ファイルへ、個別指定だけをツールのINIへ書き込む
    assert wheel.set_common_enabled(True)
    ini.sync()
    assert set(ini.allKeys()) == old_keys
    assert wheel.set_override(False)
    ini.sync()
    assert ini.value(f"{old}/state", 0, int) == 1
    override_keys = set(ini.allKeys()) - old_keys
    assert override_keys
    assert create_ui_state_manager(path).clear()
    ini.sync()
    assert set(ini.allKeys()) == override_keys


def test_wheel_settings_share_only_within_maya_preferences(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """同じ保存先のツール間で設定を共有し、別の環境への通知を防ぐ。"""
    monkeypatch.setattr(
        maya_ui_settings, "get_ui_settings_root", lambda: tmp_path / "first"
    )
    path = "bd_ctrl_shp_editor/preferences/main"
    editor = create_unfocused_wheel_settings(path)
    same = create_unfocused_wheel_settings(SettingsPath(path))
    channel_box = create_unfocused_wheel_settings(
        "bd_channel_box/preferences/main"
    )
    assert channel_box.set_common_enabled(True)
    assert editor.enabled and same.enabled
    assert same.set_override(False)
    assert editor.override is False and not editor.enabled
    assert channel_box.override is None and channel_box.enabled

    # 元の設定を使用中に、別の環境で同じツールを開く
    monkeypatch.setattr(
        maya_ui_settings, "get_ui_settings_root", lambda: tmp_path / "second"
    )
    other = create_unfocused_wheel_settings(path)
    assert other.override is None and not other.common_enabled
    changes: list[None] = []
    other.changed.connect(lambda: changes.append(None))
    assert editor.set_common_enabled(False)
    assert editor.set_override(None)
    assert not changes
