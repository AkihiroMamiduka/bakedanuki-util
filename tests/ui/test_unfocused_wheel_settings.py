# coding: utf-8
"""未フォーカス時のホイール編集の継承、保存と画面間の通知を検証する。"""

from pathlib import Path
from shutil import copyfile

import pytest

from bd_util.ui import SettingsPath, UnfocusedWheelSettings, qt


def _ini(path: Path) -> qt.QtCore.QSettings:
    """テスト用ディレクトリで指定のINIを開く。"""
    return qt.QtCore.QSettings(str(path), qt.QtCore.QSettings.Format.IniFormat)


def _settings(
    root: Path, tool: str, parent: qt.QObject | None = None
) -> UnfocusedWheelSettings:
    """同じ保存先を使用する画面ごとに設定を生成する。"""
    return UnfocusedWheelSettings(
        root / "common.ini",
        root / f"{tool}.ini",
        SettingsPath(f"{tool}/preferences/main"),
        parent,
    )


@pytest.mark.parametrize("common", [False, True])
@pytest.mark.parametrize("override", [None, False, True])
def test_restore_wheel_settings(
    tmp_path: Path, common: bool, override: bool | None
) -> None:
    """個別のOFFと継承を区別し、保存したファイルだけから復元する。"""
    settings = _settings(tmp_path, "a")
    assert not settings.common_enabled and settings.override is None
    settings.set_common_enabled(True)
    settings.set_common_enabled(common)
    settings.set_override(False)
    settings.set_override(override)

    # Qtや設定オブジェクトのキャッシュがない別のファイルで読み直す
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    for ini in tmp_path.glob("*.ini"):
        copyfile(ini, fresh / ini.name)
    restored = _settings(fresh, "a")
    assert restored.common_enabled is common
    assert restored.override is override
    assert restored.enabled is (common if override is None else override)


def test_changed_includes_common_and_override(tmp_path: Path) -> None:
    """実効値が同じでもメニュー用に通知し、同じ値の再指定では通知しない。"""
    first = _settings(tmp_path, "a")
    second = _settings(tmp_path, "b")
    peer = _settings(tmp_path, "a")
    states: list[tuple[bool, bool | None, bool]] = []

    def record() -> None:
        """通知を受けた画面からその時点の設定を記録する。"""
        states.append((peer.common_enabled, peer.override, peer.enabled))

    peer.changed.connect(record)
    assert not first.set_override(None)
    assert first.set_override(False)
    assert not first.set_override(False)
    assert second.set_common_enabled(True)
    assert not first.set_common_enabled(True)
    assert first.set_override(None)
    assert second.set_override(True)
    assert first.set_common_enabled(False)
    assert second.enabled and not second.common_enabled
    assert states == [
        (False, False, False),
        (True, False, False),
        (True, None, True),
        (False, None, False),
    ]

    # 終了時に切断した画面には通知せず、後から開く画面に最新値を渡す
    peer.changed.disconnect(record)
    assert first.set_common_enabled(True)
    assert len(states) == 4
    assert _settings(tmp_path, "a").enabled


def test_parent_destruction_stops_wheel_notifications(
    tmp_path: Path, qt_application: qt.QApplication
) -> None:
    """親画面が破棄された後も、残る画面同士は変更を受け取る。"""
    parent = qt.QWidget()
    closed = _settings(tmp_path, "a", parent)
    active = _settings(tmp_path, "a")
    other = _settings(tmp_path, "b")
    updates: list[str] = []
    closed.changed.connect(lambda: updates.append("closed"))
    active.changed.connect(lambda: updates.append("active"))
    parent.deleteLater()
    qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    other.set_common_enabled(True)
    active.set_override(False)
    assert updates == ["active", "active"]


def test_invalid_values_do_not_enable_wheel_editing(tmp_path: Path) -> None:
    """不正な保存値は初期値に戻し、型の異なる指定は拒否する。"""
    common = _ini(tmp_path / "common.ini")
    tool = _ini(tmp_path / "a.ini")
    common.setValue("preferences/unfocused_wheel_enabled", "invalid")
    tool.setValue("preferences/main/unfocused_wheel_override", "invalid")
    settings = _settings(tmp_path, "a")
    assert not settings.common_enabled and settings.override is None
    with pytest.raises(TypeError):
        settings.set_common_enabled(None)
    with pytest.raises(TypeError):
        settings.set_override(1)


def test_write_failure_does_not_publish_changes(tmp_path: Path) -> None:
    """保存先を作成できない場合は以前の設定を維持し、通知しない。"""
    blocked = tmp_path / "file"
    blocked.touch()
    settings = _settings(blocked, "a")
    updates: list[bool] = []
    settings.changed.connect(lambda: updates.append(True))
    with pytest.raises(RuntimeError):
        settings.set_common_enabled(True)
    assert not settings.common_enabled
    assert not updates

    # 保存先が使えるようになれば同じ画面から再試行できる
    blocked.rename(tmp_path / "moved")
    blocked.mkdir()
    assert settings.set_common_enabled(True)
    assert settings.common_enabled and updates == [True]
