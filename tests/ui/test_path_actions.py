"""パス操作の全文コピー、読取専用欄と、失敗通知の起点を検証する。"""

import pytest

from bd_util.ui import PathLineEdit, add_menu_section, add_path_actions, qt
from bd_util.ui import _heading
from bd_util.ui import path as path_module


def test_menu_section_keeps_the_visible_heading(qt_application):
    """標準の区切り線で文字が省略される環境でも見出しと線を配置する。"""
    menu = qt.QMenu()
    try:
        section = add_menu_section(menu, "<項目> & 操作")
        assert menu.actions() == [section]
        assert not section.isEnabled()
        header = section.defaultWidget()
        label = header.findChild(qt.QLabel)
        assert label.text() == section.text() == "<項目> & 操作"
        assert label.textFormat() == qt.Qt.TextFormat.PlainText
        assert any(
            line.frameShape() == qt.QtWidgets.QFrame.Shape.HLine
            for line in header.findChildren(qt.QtWidgets.QFrame)
        )
    finally:
        menu.deleteLater()


@pytest.mark.parametrize("text", ("#e8ebed", "#252729"))
def test_menu_section_dims_only_heading_text(qt_application, text):
    """明暗どちらの文字色でも、見出しだけに指定の不透明度を適用する。"""
    menu = qt.QMenu()
    try:
        role = qt.QPalette.ColorRole
        group = qt.QPalette.ColorGroup
        palette = menu.palette()
        original = qt.QColor(text)
        palette.setColor(group.Active, role.Text, original)
        menu.setPalette(palette)
        header = add_menu_section(menu, "操作").defaultWidget()
        label = header.findChild(qt.QLabel)
        line = next(
            frame
            for frame in header.findChildren(qt.QtWidgets.QFrame)
            if frame.frameShape() == qt.QtWidgets.QFrame.Shape.HLine
        )
        color = label.palette().color(group.Disabled, role.WindowText)
        assert color.name() == text
        assert color.alphaF() == pytest.approx(
            _heading._HEADING_TEXT_OPACITY, abs=1 / 65535
        )
        assert menu.palette().color(group.Active, role.Text) == original
        assert line.palette() == header.palette()
    finally:
        menu.deleteLater()


@pytest.mark.parametrize("exists", (False, True))
def test_path_menu_preserves_existing_actions_and_copies_missing_paths(
    qt_application, tmp_path, exists
):
    """標準項目を保持し、不在パスも全体をコピーして開く操作だけを無効にする。"""
    target = tmp_path / "日本語 空白,項目.json"
    if exists:
        target.write_text("{}", encoding="utf-8")
    menu = qt.QMenu()
    standard = menu.addAction("既存の操作")
    try:
        add_path_actions(menu, target, qt.QPoint(300, 400))
        assert menu.actions()[0] is standard
        section, opened, copied = menu.actions()[1:]
        assert section.text() == "パス"
        assert section.objectName() == "pathSection"
        assert not section.isEnabled()
        assert opened.isEnabled() == exists
        copied.trigger()
        assert qt.QApplication.clipboard().text() == str(target)
    finally:
        menu.deleteLater()


def test_open_failure_after_menu_creation_warns_at_original_anchor(
    qt_application, tmp_path, monkeypatch
):
    """表示後に消えた対象はExplorerを起動せず、右クリック位置へ失敗を通知する。"""
    target = tmp_path / "removed.json"
    target.write_text("{}", encoding="utf-8")
    parent = qt.QWidget()
    menu = qt.QMenu(parent)
    origin = qt.QPoint(300, 400)
    add_path_actions(menu, target, origin)
    target.unlink()
    warnings = []

    def warn(widget, title, message, anchor):
        """対象の消失と起点が通知へ渡ることを記録する。"""
        assert widget is parent
        assert "removed.json" in message
        warnings.append((title, anchor))

    monkeypatch.setattr(path_module, "warning_near", warn)
    try:
        menu.actions()[-2].trigger()
        assert warnings == [("パスを開けません", origin)]
    finally:
        parent.deleteLater()


def test_path_line_edit_keeps_standard_selection_copy_and_adds_full_copy(
    qt_application, tmp_path
):
    """読取専用欄の部分コピーとパスメニューの全文コピーを区別する。"""
    target = tmp_path / "出力 フォルダー"
    target.mkdir()
    edit = PathLineEdit(target)
    seen = []

    errors = []
    timer = qt.QTimer(edit)
    timer.setSingleShot(True)

    def execute():
        """標準メニューを保ったまま、パス全体をコピーする操作を実行する。"""
        menu = qt.QApplication.activePopupWidget()
        try:
            assert isinstance(menu, qt.QMenu)
            assert len(menu.actions()) > 3
            assert menu.actions()[-3].text() == "パス"
            menu.actions()[-1].trigger()
            seen.append("copied")
        except Exception as error:
            errors.append(error)
        finally:
            if isinstance(menu, qt.QMenu):
                menu.close()

    timer.timeout.connect(execute)
    try:
        assert edit.isReadOnly() and edit.isEnabled()
        edit.setSelection(0, 3)
        edit.copy()
        assert qt.QApplication.clipboard().text() == str(target)[:3]
        point = qt.QPoint(20, 10)
        event = qt.QtGui.QContextMenuEvent(
            qt.QtGui.QContextMenuEvent.Reason.Mouse, point, point
        )
        timer.start(0)
        qt.QApplication.sendEvent(edit, event)
        if errors:
            raise errors[0]
        assert seen == ["copied"]
        assert qt.QApplication.clipboard().text() == str(target)
    finally:
        timer.stop()
        edit.deleteLater()
