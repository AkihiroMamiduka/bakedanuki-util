# coding: utf-8
"""開発メニューの操作と、Maya年版ごとの個人設定を検証する。"""

from collections.abc import Iterator
from pathlib import Path

import pytest

from bd_util.maya import ui
from bd_util.maya.ui import settings, tool_menu_bar
from bd_util.ui import qt

_CONTROL = qt.Qt.KeyboardModifier.ControlModifier
_ALT = qt.Qt.KeyboardModifier.AltModifier
_SHIFT = qt.Qt.KeyboardModifier.ShiftModifier
_CHORD = _CONTROL | _ALT | _SHIFT
_PLAIN = qt.Qt.KeyboardModifier.NoModifier
_MOUSE = qt.QtGui.QContextMenuEvent.Reason.Mouse
_KEYBOARD = qt.QtGui.QContextMenuEvent.Reason.Keyboard


@pytest.fixture
def window(
    qt_application: qt.QApplication,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[qt.QWidget]:
    """実際の個人設定から分離し、メニューと子項目の破棄を確認する。"""
    monkeypatch.setattr(settings, "get_ui_settings_root", lambda: tmp_path)
    parent = qt.QWidget()
    parent.show()
    yield parent
    parent.deleteLater()
    qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    assert not qt.isValid(parent)


def _bar(parent: qt.QWidget) -> ui.ToolMenuBar:
    """通常のメニューを持つバーを用意する。"""
    bar = ui.ToolMenuBar(parent)
    bar.addMenu(qt.QMenu("設定", bar))
    bar.show()
    return bar


def _items(menu: qt.QMenu | qt.QMenuBar) -> list[str]:
    """画面に出る項目だけを並び順で取得する。"""
    return [a.text() for a in menu.actions() if a.isVisible()]


def _context(
    bar: ui.ToolMenuBar,
    modifiers: qt.Qt.KeyboardModifier = _CHORD,
    reason: qt.QtGui.QContextMenuEvent.Reason = _MOUSE,
) -> qt.QMenu | None:
    """メニューバーにイベントを送り、実際に表示したメニューを取得する。"""
    pos = qt.QPoint(3, 3)
    event = qt.QtGui.QContextMenuEvent(
        reason, pos, bar.mapToGlobal(pos), modifiers
    )
    qt.QApplication.sendEvent(bar, event)
    popup = qt.QApplication.activePopupWidget()
    return popup if isinstance(popup, qt.QMenu) else None


def _toggle(bar: ui.ToolMenuBar, checked: bool) -> None:
    """現在の画面のチェック状態を確認して項目を実行する。"""
    menu = _context(bar)
    assert menu is not None
    try:
        assert _items(menu) == ["開発メニューを表示"]
        action = menu.actions()[-1]
        assert action.isCheckable() and action.isChecked() is checked
        action.trigger()
    finally:
        menu.close()


def test_no_development_actions(window: qt.QWidget) -> None:
    """開発用項目のないバーにはメニューも切り替え項目も作らない。"""
    bar = _bar(window)
    assert not bar.isNativeMenuBar()
    assert [a.text() for a in bar.actions()] == ["設定"]
    assert _context(bar) is None
    assert not ui.get_ui_settings_file("_common/preferences").exists()


def test_parent_menu_and_popup_lifetime(window: qt.QWidget) -> None:
    """親の右クリック操作を妨げず、一時メニューをバーに残さない。"""
    points: list[qt.QPoint] = []
    window.setContextMenuPolicy(qt.Qt.ContextMenuPolicy.CustomContextMenu)
    window.customContextMenuRequested.connect(points.append)
    bar = _bar(window)
    bar.add_development_action("検証", window.show)
    assert _context(bar, _PLAIN) is None
    assert len(points) == 1
    popup = _context(bar)
    assert popup is not None
    assert len(points) == 1
    popup.hide()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    assert not qt.isValid(popup)


def test_only_modified_right_click_adds_last_item(window: qt.QWidget) -> None:
    """既存の右クリック項目を保ち、3つの修飾キーが揃う場合だけ追加する。"""
    bar = _bar(window)
    bar.add_development_action("検証", window.show)

    def populate(menu: qt.QMenu) -> None:
        """ツール側で用意する右クリック項目を再現する。"""
        menu.addMenu("通常の操作")

    bar.context_menu_requested.connect(populate)
    for modifiers in (
        _PLAIN,
        _CONTROL,
        _ALT,
        _SHIFT,
        _CONTROL | _ALT,
        _CONTROL | _SHIFT,
        _ALT | _SHIFT,
        _CHORD | qt.Qt.KeyboardModifier.MetaModifier,
        _CHORD,
    ):
        menu = _context(bar, modifiers)
        assert menu is not None
        expected = ["通常の操作"]
        if modifiers == _CHORD:
            expected.append("開発メニューを表示")
        assert _items(menu) == expected
        menu.close()

    keyboard = _context(bar, _CHORD, _KEYBOARD)
    assert keyboard is not None
    assert _items(keyboard) == ["通常の操作"]
    keyboard.close()
    assert not ui.get_ui_settings_file("_common/preferences").exists()


def test_help_order_and_callbacks(window: qt.QWidget) -> None:
    """表示を繰り返しても開発用の項目と実行処理を重複させない。"""
    bar = _bar(window)
    bar.addMenu(qt.QMenu("ヘルプ", bar))
    calls: list[str] = []
    first = bar.add_development_action("撮影", lambda: calls.append("撮影"))
    second = bar.add_development_action("確認", lambda: calls.append("確認"))
    assert _items(bar) == ["設定", "ヘルプ"]
    assert _context(bar, _PLAIN) is None

    for _ in range(2):
        _toggle(bar, False)
        assert _items(bar) == ["設定", "開発", "ヘルプ"]
        menu = bar.actions()[1].menu()
        assert isinstance(menu, qt.QMenu)
        assert menu.actions() == [first, second]
        first.trigger()
        second.trigger()
        _toggle(bar, True)
        assert _items(bar) == ["設定", "ヘルプ"]
    assert calls == ["撮影", "確認"] * 2


def test_share_only_at_startup_and_within_version(
    window: qt.QWidget, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """既存画面の表示は保ち、同じ年版の新規画面だけに設定を反映する。"""
    wheel = ui.create_unfocused_wheel_settings("sample/preferences")
    wheel.set_common_enabled(True)
    first, peer = _bar(window), _bar(window)
    for bar in (first, peer):
        bar.add_development_action("検証", window.show)
    _toggle(first, False)
    assert _items(first) == ["設定", "開発"]
    assert _items(peer) == ["設定"]
    empty = _bar(window)
    assert _context(empty) is None
    assert _items(empty) == ["設定"]

    # 後から起動したツールでOFFにしても、起動済みのツールは表示を保つ
    new = _bar(window)
    new.add_development_action("検証", window.show)
    assert _items(new) == ["設定", "開発"]
    other_root = tmp_path / "another_version"
    with monkeypatch.context() as patch:
        patch.setattr(settings, "get_ui_settings_root", lambda: other_root)
        other = _bar(window)
        other.add_development_action("検証", window.show)
        assert _items(other) == ["設定"]
        assert not ui.get_ui_settings_file("_common/preferences").exists()
    _toggle(new, True)
    assert _items(new) == ["設定"] and _items(first) == ["設定", "開発"]
    restored = _bar(window)
    restored.add_development_action("検証", window.show)
    assert _items(restored) == ["設定"]

    ini = qt.QSettings(
        str(tmp_path / "_common" / "ui.ini"), qt.QSettings.Format.IniFormat
    )
    assert ini.value("preferences/unfocused_wheel_enabled", "", str) == "1"
    assert ini.value("preferences/development_menu_visible", "", str) == "0"


def test_save_error_does_not_change_menu(
    window: qt.QWidget, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """書き込めない保存先では警告し、次の操作で再試行できる。"""
    blocked = tmp_path / "_common"
    blocked.touch()
    warnings: list[str] = []

    def warn(
        parent: qt.QWidget, title: str, message: str, point: qt.QPoint
    ) -> None:
        """ダイアログを出さずにエラーの内容を記録する。"""
        warnings.append(message)

    monkeypatch.setattr(tool_menu_bar, "warning_near", warn)
    bar = _bar(window)
    bar.add_development_action("検証", window.show)
    _toggle(bar, False)
    assert len(warnings) == 1 and "保存できません" in warnings[0]
    assert _items(bar) == ["設定"]
    blocked.rename(tmp_path / "moved")
    _toggle(bar, False)
    assert _items(bar) == ["設定", "開発"]
