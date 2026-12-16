# coding: utf-8
"""グループのタイトルだけに共通の見出し色を使うことを検証する。"""

import pytest

from bd_util.ui import GroupBox, _heading, qt


def test_group_box_constructors(qt_application: qt.QApplication) -> None:
    """標準の親指定とタイトル指定を維持し、チェック操作もQtに任せる。"""
    parent = GroupBox()
    try:
        empty = GroupBox(parent)
        titled = GroupBox("Filter", parent)
        assert empty.parentWidget() is parent and empty.title() == ""
        assert titled.parentWidget() is parent and titled.title() == "Filter"
        check = qt.QCheckBox(titled)
        titled.setCheckable(True)
        titled.setChecked(False)
        assert not check.isEnabled()
        titled.setChecked(True)
        assert check.isEnabled()
    finally:
        parent.deleteLater()


def test_group_box_title_colors(qt_application: qt.QApplication) -> None:
    """配色の変更後も描画時だけ不透明度を掛け、子と枠の色を保つ。"""
    parent = qt.QWidget()
    try:
        box = GroupBox("Filter", parent)
        child = qt.QLabel("Search", box)
        role = qt.QPalette.ColorRole
        base = qt.QtWidgets.QStyleOptionGroupBox()
        actual = qt.QtWidgets.QStyleOptionGroupBox()
        for value in ("#e8ebed", "#d0252729"):
            original = qt.QColor(value)
            palette = parent.palette()
            palette.setColor(role.WindowText, original)
            parent.setPalette(palette)

            # 同じ描画情報の再利用でも不透明度を二重に掛けない
            qt.QGroupBox.initStyleOption(box, base)
            box.initStyleOption(actual)
            box.initStyleOption(actual)
            for source, title in (
                (base.textColor, actual.textColor),
                (
                    base.palette.color(role.WindowText),
                    actual.palette.color(role.WindowText),
                ),
            ):
                assert title.name() == source.name()
                assert title.alphaF() == pytest.approx(
                    source.alphaF() * _heading._HEADING_TEXT_OPACITY,
                    abs=1 / 65535,
                )

            for widget in (box, child):
                assert widget.palette().color(role.WindowText) == original
            for key in (role.Window, role.Mid, role.Dark):
                assert actual.palette.color(key) == base.palette.color(key)
    finally:
        parent.deleteLater()
