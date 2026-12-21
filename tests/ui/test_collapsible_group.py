# coding: utf-8
"""折りたたみ可能なグループの個別操作、一括操作、設定復元を検証する。"""

from pathlib import Path

from bd_util.ui import (
    CollapsibleGroup,
    SettingsPath,
    UiStateManager,
    qt,
    standard_control_height,
)


def test_header_toggles_content(qt_application: qt.QApplication) -> None:
    """見出しとキーで開閉し、子の値や個別の表示・有効状態を維持する。"""
    group = CollapsibleGroup("Axis")
    try:
        header = group.findChild(qt.QToolButton)
        assert isinstance(header, qt.QToolButton)
        layout = qt.QVBoxLayout(group.content_widget)
        field = qt.QLineEdit("X")
        field.setEnabled(False)
        hidden = qt.QLabel("Hidden")
        layout.addWidget(field)
        layout.addWidget(hidden)
        hidden.hide()
        changes: list[bool] = []
        group.toggle_action.toggled.connect(changes.append)
        group.show()
        qt_application.processEvents()
        full_height = group.sizeHint().height()
        assert group.is_expanded() and field.isVisible()
        assert header.arrowType() == qt.Qt.ArrowType.DownArrow
        assert header.height() == standard_control_height(header)

        # 見出し以外の高さを詰め、同じ状態の再指定では通知しない
        header.click()
        assert not group.is_expanded() and not field.isVisible()
        assert header.arrowType() == qt.Qt.ArrowType.RightArrow
        assert group.sizeHint().height() < full_height
        group.set_expanded(False)
        assert changes == [False]

        # キーで再展開したときも元の部品をそのまま利用する
        for kind in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
            event = qt.QtGui.QKeyEvent(
                kind,
                qt.Qt.Key.Key_Space,
                qt.Qt.KeyboardModifier.NoModifier,
            )
            qt.QApplication.sendEvent(header, event)
        assert changes == [False, True]
        assert field.isVisible() and not field.isEnabled()
        assert field.text() == "X" and hidden.isHidden()
        assert group.sizeHint().height() == full_height
    finally:
        group.close()
        group.deleteLater()


def test_header_background(qt_application: qt.QApplication) -> None:
    """開閉やフォーカスで枠を描かず、親の背景色の変更に追従する。"""
    group = CollapsibleGroup("Axis")
    try:
        header = group.findChild(qt.QToolButton)
        assert isinstance(header, qt.QToolButton)
        group.resize(240, 80)
        group.show()
        group.activateWindow()
        qt_application.processEvents()

        for base in (qt.QColor("#444444"), qt.QColor("#dddddd")):
            palette = group.palette()
            palette.setColor(qt.QPalette.ColorRole.Window, base)
            group.setPalette(palette)
            header.clearFocus()
            expanded = header.grab().toImage()
            background = expanded.pixelColor(
                expanded.width() // 2, expanded.height() // 2
            )
            assert base.lightness() * 0.8 < background.lightness()
            assert background.lightness() < base.lightness()

            # クリック後と再展開後も、文字や矢印のない右半分を端まで調べる
            header.setFocus(qt.Qt.FocusReason.MouseFocusReason)
            header.click()
            assert header.hasFocus() and not group.is_expanded()
            collapsed = header.grab().toImage()
            header.click()
            reopened = header.grab().toImage()
            assert expanded != collapsed
            assert expanded == reopened
            for image in (expanded, collapsed):
                assert all(
                    image.pixelColor(x, y) == background
                    for x in range(image.width() // 2, image.width())
                    for y in range(image.height())
                )
    finally:
        group.close()
        group.deleteLater()


def test_header_context_menu(qt_application: qt.QApplication) -> None:
    """見出しの右クリックで開閉せず、閉じたメニューは残さない。"""
    group = CollapsibleGroup("Axis", header_height=24)
    try:
        group.show()
        header = group.findChild(qt.QToolButton)
        assert isinstance(header, qt.QToolButton)
        assert header.height() == 24
        position = header.rect().center()
        event = qt.QtGui.QContextMenuEvent(
            qt.QtGui.QContextMenuEvent.Reason.Mouse,
            position,
            header.mapToGlobal(position),
        )
        qt.QApplication.sendEvent(header, event)
        menu = group.findChild(qt.QMenu)
        assert isinstance(menu, qt.QMenu) and menu.isVisible()
        menu.close()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
        assert group.findChild(qt.QMenu) is None
        assert group.is_expanded()
    finally:
        group.close()
        group.deleteLater()


def _menu_actions(group: CollapsibleGroup) -> dict[str, qt.QAction]:
    """見出しから新しいメニューを開いた時点の各操作を返す。"""
    menu = group.create_context_menu()
    assert menu.parentWidget() is group
    return {action.text(): action for action in menu.actions()}


def test_menu_targets_only_siblings(qt_application: qt.QApplication) -> None:
    """メニュー作成時の開閉に応じて項目を有効にし、別階層を保つ。"""
    parent = qt.QWidget()
    try:
        axis = CollapsibleGroup("Axis", parent)
        offset = CollapsibleGroup("Offset", parent, expanded=False)
        nested = CollapsibleGroup("Nested", axis.content_widget)
        other = CollapsibleGroup("Other", qt.QWidget(parent), expanded=False)
        assert offset.content_widget.isHidden()

        # 開閉が混在する間はどちらの操作も選べる
        actions = _menu_actions(axis)
        assert actions["全て展開"].isEnabled()
        assert actions["全て折りたたむ"].isEnabled()
        actions["全て展開"].trigger()
        assert axis.is_expanded() and offset.is_expanded()
        assert not other.is_expanded()

        actions = _menu_actions(offset)
        assert not actions["全て展開"].isEnabled()
        actions["全て折りたたむ"].trigger()
        assert not axis.is_expanded() and not offset.is_expanded()
        assert nested.is_expanded()
        assert not _menu_actions(axis)["全て折りたたむ"].isEnabled()
    finally:
        parent.deleteLater()


def test_top_level_group_is_independent(
    qt_application: qt.QApplication,
) -> None:
    """親がない場合は一括操作でも自身だけを開閉する。"""
    first = CollapsibleGroup("First")
    second = CollapsibleGroup("Second")
    try:
        first.collapse_all()
        assert not first.is_expanded() and second.is_expanded()
        second.set_expanded(False)
        first.expand_all()
        assert first.is_expanded() and not second.is_expanded()
    finally:
        first.deleteLater()
        second.deleteLater()


def test_restore_expansion(
    qt_application: qt.QApplication, tmp_path: Path
) -> None:
    """展開状態を固定キーで保存し、異なる見出しのグループへ復元する。"""
    settings = qt.QtCore.QSettings(
        str(tmp_path / "ui.ini"), qt.QtCore.QSettings.Format.IniFormat
    )
    path = SettingsPath("sample_tool/preferences/main")
    parent = qt.QWidget()
    try:
        source = CollapsibleGroup("Axis", parent)
        writer = UiStateManager(settings, path)
        writer.register_checkable_action("axis_expanded", source.toggle_action)
        source.set_expanded(False)
        assert writer.save_cached()

        restored = CollapsibleGroup("軸", parent)
        reader = UiStateManager(settings, path)
        reader.register_checkable_action(
            "axis_expanded", restored.toggle_action
        )
        assert reader.restore() == frozenset({"axis_expanded"})
        assert not restored.is_expanded()
        assert restored.content_widget.isHidden()
    finally:
        parent.deleteLater()
