# coding: utf-8
"""選択項目のハイライトのビュー別設定と共通メニューを検証する。"""

from collections.abc import Iterator

import pytest

from bd_util.maya import ui
from bd_util.maya.ui import selection_highlighting
from bd_util.ui import qt


class _Panels:
    """フォーカスに関係なく、非表示のビューも設定を保持する状態を再現する。"""

    def __init__(self) -> None:
        """非表示の先頭パネルとアクティブビューの設定を分ける。"""
        self.active: str | None = "modelPanel2"
        self.states = {"modelPanel1": False, "modelPanel2": True}
        self.edits: list[tuple[str, bool]] = []
        self.unavailable: set[str] = set()

    def getPanel(self, *, type: str) -> list[str] | None:
        """表示状態を問わずモデルパネルだけを列挙する。"""
        assert type == "modelPanel"
        return list(self.states) or None

    def modelPanel(self, panel: str, *, query: bool, camera: bool) -> str:
        """パネルごとに異なるカメラ名を返す。"""
        assert query and camera
        return "persp" if panel == "modelPanel2" else "front"

    def modelEditor(
        self,
        panel: str,
        *,
        query: bool = False,
        activeView: bool = False,
        edit: bool = False,
        selectionHiliteDisplay: bool = False,
    ) -> bool | None:
        """ビューの照会と変更を区別し、操作中に閉じた場合も再現する。"""
        if panel in self.unavailable:
            raise RuntimeError(f"{panel} を操作できません")
        if query:
            assert not edit and (activeView or selectionHiliteDisplay)
            return panel == self.active if activeView else self.states[panel]
        assert edit and not activeView
        self.states[panel] = selectionHiliteDisplay
        self.edits.append((panel, selectionHiliteDisplay))
        return None


@pytest.fixture
def panels(monkeypatch: pytest.MonkeyPatch) -> _Panels:
    """他のMayaコマンドを残し、対象モジュールのパネル操作だけを置き換える。"""
    panels = _Panels()
    monkeypatch.setattr(selection_highlighting, "cmds", panels)
    return panels


@pytest.fixture
def menu(qt_application: qt.QApplication) -> Iterator[qt.QMenu]:
    """メニューと子アクションの破棄をテストごとに終える。"""
    menu = qt.QMenu()
    yield menu
    menu.deleteLater()
    qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def test_active_view_uses_menu_snapshot_and_reopens(
    menu: qt.QMenu, panels: _Panels
) -> None:
    """表示したビューだけを変更し、次回は外部で変更したカメラと状態を読む。"""
    menu.addMenu("既存の項目")
    ui.add_selection_highlighting_menu(menu)
    previous, section, active, submenu = menu.actions()
    assert previous.text() == "既存の項目"
    assert section.text() == "選択項目のハイライト"
    assert active.text() == "アクティブビュー（persp）"
    assert active.isCheckable() and active.isChecked()
    assert submenu.text() == "全てのビュー"
    assert not panels.edits

    # メニューを表示している間にアクティブビューが移っても対象を変えない
    panels.active = "modelPanel1"
    active.trigger()
    assert panels.edits == [("modelPanel2", False)]
    assert not ui.get_selection_highlighting("modelPanel2")

    menu.clear()
    ui.add_selection_highlighting_menu(menu)
    other = menu.actions()[1]
    assert other.text() == "アクティブビュー（front）"
    assert not other.isChecked()
    panels.states["modelPanel1"] = True
    menu.clear()
    ui.add_selection_highlighting_menu(menu)
    assert menu.actions()[1].isChecked()
    assert panels.edits == [("modelPanel2", False)]


def test_all_views_include_hidden_without_active_view(
    menu: qt.QMenu, panels: _Panels
) -> None:
    """アクティブビューが不明でも、全てのビューに明示した状態を適用する。"""
    panels.active = None
    assert ui.get_active_model_panel() is None
    assert ui.get_model_panels() == ("modelPanel1", "modelPanel2")
    ui.add_selection_highlighting_menu(menu)
    _, active, submenu = menu.actions()
    assert active.text() == "アクティブビュー" and not active.isEnabled()
    assert submenu.isEnabled()
    all_views = submenu.menu()
    assert isinstance(all_views, qt.QMenu)
    on, off = all_views.actions()
    assert (on.text(), off.text()) == ("ON", "OFF")
    on.trigger()
    assert all(panels.states.values())
    off.trigger()
    assert not any(panels.states.values())


def test_embedded_view_requires_explicit_panel(
    menu: qt.QMenu, panels: _Panels, monkeypatch: pytest.MonkeyPatch
) -> None:
    """専用ビューがアクティブでも、一括操作を通常ビューだけに適用する。"""
    embedded = "modelPanel2"
    monkeypatch.setattr(selection_highlighting, "_embedded_panels", {embedded})
    assert ui.get_model_panels() == ("modelPanel1",)
    assert ui.get_active_model_panel() is None
    ui.add_selection_highlighting_menu(menu)
    _, active, submenu = menu.actions()
    assert not active.isEnabled() and submenu.isEnabled()
    all_views = submenu.menu()
    assert isinstance(all_views, qt.QMenu)
    on, off = all_views.actions()
    on.trigger()
    off.trigger()
    assert panels.edits == [("modelPanel1", True), ("modelPanel1", False)]

    # 専用ビューは明示的な個別操作でのみ変更する
    assert ui.get_selection_highlighting(embedded)
    ui.set_selection_highlighting(embedded, False)
    assert not ui.get_selection_highlighting(embedded)
    panels.active = "modelPanel1"
    assert ui.get_active_model_panel() == "modelPanel1"


def test_only_embedded_views_disable_menu(
    menu: qt.QMenu, panels: _Panels, monkeypatch: pytest.MonkeyPatch
) -> None:
    """専用ビューしかないときは、全てのビューも操作できない。"""
    monkeypatch.setattr(
        selection_highlighting, "_embedded_panels", set(panels.states)
    )
    assert ui.get_model_panels() == ()
    ui.add_selection_highlighting_menu(menu)
    _, active, submenu = menu.actions()
    assert not active.isEnabled() and not submenu.isEnabled()
    ui.set_all_selection_highlighting(False)
    assert not panels.edits


def test_menu_without_views(menu: qt.QMenu, panels: _Panels) -> None:
    """ビューのない環境では誤操作を防ぐために両方の項目を無効にする。"""
    panels.states.clear()
    assert ui.get_model_panels() == ()
    ui.add_selection_highlighting_menu(menu)
    _, active, submenu = menu.actions()
    assert not active.isEnabled() and not submenu.isEnabled()
    assert not panels.edits


def test_all_views_continue_after_error(panels: _Panels) -> None:
    """列挙後に閉じたビューがあれば、残りを反映してから呼び出し元に伝える。"""
    panels.unavailable.add("modelPanel1")
    with pytest.raises(RuntimeError, match="modelPanel1"):
        ui.set_all_selection_highlighting(False)
    assert panels.edits == [("modelPanel2", False)]
