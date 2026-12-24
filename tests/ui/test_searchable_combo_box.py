# coding: utf-8
"""検索中の候補移動とプルダウンの選択確定を検証する。"""

from collections.abc import Iterator

import pytest

from bd_util.ui import SearchableComboBox, qt

_KEY = qt.Qt.Key


@pytest.fixture
def combo(qt_application: qt.QApplication) -> Iterator[SearchableComboBox]:
    """絞り込み後の行番号と元の行番号が異なる候補を用意する。"""
    widget = SearchableComboBox()
    for name in ("rotateX", "translateX", "scaleX", "translateY"):
        widget.addItem(name)
    widget.show()
    widget.activateWindow()
    widget.setFocus()
    qt_application.processEvents()
    try:
        yield widget
    finally:
        widget.hidePopup()
        widget.close()
        widget.deleteLater()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _key(widget: qt.QWidget, key: qt.Qt.Key, text: str = "") -> None:
    """キーの押下と解放を送り、表示更新を処理する。"""
    for kind in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
        event = qt.QtGui.QKeyEvent(
            kind, key, qt.Qt.KeyboardModifier.NoModifier, text
        )
        qt.QApplication.sendEvent(widget, event)
    qt.QApplication.processEvents()


def _click_row(view: qt.QListView, row: int) -> None:
    """検索結果の指定行の中央を左クリックする。"""
    qt.QApplication.processEvents()
    viewport = view.viewport()
    position = view.visualRect(view.model().index(row, 0)).center()
    assert view.indexAt(position).row() == row
    _click(viewport, position)


def _click(widget: qt.QWidget, position: qt.QPoint) -> None:
    """ウィジェット上の指定位置で左ボタンを押して離す。"""
    left = qt.Qt.MouseButton.LeftButton
    for kind, buttons in (
        (qt.QEvent.Type.MouseButtonPress, left),
        (qt.QEvent.Type.MouseButtonRelease, qt.Qt.MouseButton.NoButton),
    ):
        event = qt.QtGui.QMouseEvent(
            kind,
            qt.QPointF(position),
            qt.QPointF(widget.mapToGlobal(position)),
            left,
            buttons,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(widget, event)
    qt.QApplication.processEvents()


def test_keyboard_commits_only_on_enter(combo: SearchableComboBox) -> None:
    """部分一致した候補間を移動し、Enterで元の行番号を一度だけ通知する。"""
    activated: list[int] = []
    changed: list[int] = []
    combo.activated.connect(activated.append)
    combo.currentIndexChanged.connect(changed.append)
    combo.showPopup()
    edit = combo.search_edit
    view = combo.results_view
    edit.insert("AnSL")
    assert view.model().rowCount() == 2
    assert view.currentIndex().data() == "translateX"
    _key(edit, _KEY.Key_Down)
    assert view.currentIndex().data() == "translateY"
    _key(edit, _KEY.Key_Up)
    assert view.currentIndex().data() == "translateX"
    assert combo.currentText() == "rotateX"
    assert not activated and not changed

    _key(edit, _KEY.Key_Return)
    assert combo.currentIndex() == 1
    assert activated == changed == [1]
    assert not view.isVisible()

    # 同じ項目の再選択でも確定だけは通知する
    combo.showPopup()
    edit.insert("translateX")
    _key(edit, _KEY.Key_Enter)
    assert activated == [1, 1] and changed == [1]


def test_click_on_duplicate_label(combo: SearchableComboBox) -> None:
    """同じ表示名でもクリックした行のデータを取得できる。"""
    combo.setItemData(1, "first")
    combo.addItem("translateX", "second")
    activated: list[int] = []
    combo.activated.connect(activated.append)
    combo.showPopup()
    combo.search_edit.insert("translateX")
    _click_row(combo.results_view, 1)
    assert activated == [4]
    assert combo.currentIndex() == 4
    assert combo.currentText() == "translateX"
    assert combo.currentData() == "second"
    assert not combo.results_view.isVisible()


@pytest.mark.parametrize("escape", [True, False])
def test_cancel_and_reopen(combo: SearchableComboBox, escape: bool) -> None:
    """表示用の選択設定と取消では通知せず、再表示時は全候補に戻す。"""
    activated: list[int] = []
    combo.activated.connect(activated.append)
    combo.setCurrentIndex(2)
    combo.showPopup()
    combo.search_edit.insert("translate")
    _key(combo.search_edit, _KEY.Key_Down)
    if escape:
        _key(combo.search_edit, _KEY.Key_Escape)
    else:
        combo.hidePopup()
    assert not combo.search_edit.isVisible()
    assert combo.currentIndex() == 2

    combo.showPopup()
    assert combo.search_edit.text() == ""
    assert combo.results_view.model().rowCount() == 4
    assert combo.currentText() == "scaleX"
    assert not activated


def test_typing_opens_literal_search(combo: SearchableComboBox) -> None:
    """閉じた状態の最初の文字から検索し、角括弧を文字どおり照合する。"""
    for name in ("worldMatrix0", "worldMatrix[0]", "worldMatrix[1]"):
        combo.addItem(name)
    activated: list[int] = []
    combo.activated.connect(activated.append)
    _key(combo, _KEY.Key_X, "x")
    assert combo.search_edit.isVisible()
    assert combo.search_edit.text() == "x"
    combo.search_edit.insert("[0]")
    assert combo.search_edit.text() == "x[0]"
    assert combo.results_view.model().rowCount() == 1
    assert combo.results_view.currentIndex().data() == "worldMatrix[0]"
    assert combo.currentIndex() == 0 and not activated


def test_no_match_cannot_commit(combo: SearchableComboBox) -> None:
    """候補が消えてからEnterを押しても直前の候補や検索語は確定しない。"""
    activated: list[int] = []
    combo.activated.connect(activated.append)
    combo.showPopup()
    combo.search_edit.insert("translateY")
    assert combo.results_view.currentIndex().isValid()
    combo.search_edit.insert("Z")
    assert combo.results_view.model().rowCount() == 0
    _key(combo.search_edit, _KEY.Key_Return)
    assert combo.currentText() == "rotateX"
    assert combo.count() == 4 and not activated
    combo.search_edit.clear()
    _click_row(combo.results_view, 2)
    assert activated == [2]


def test_mouse_opens_and_keyboard_does_not_bypass_search(
    combo: SearchableComboBox,
) -> None:
    """クリックで検索欄に移り、閉じた状態でも方向キーが即確定しない。"""
    activated: list[int] = []
    combo.activated.connect(activated.append)
    _click(combo, combo.rect().center())
    assert combo.search_edit.isVisible() and combo.search_edit.hasFocus()
    _key(combo.search_edit, _KEY.Key_Escape)
    _key(combo, _KEY.Key_End)
    _key(combo, _KEY.Key_Right)
    _key(combo, _KEY.Key_Down)
    assert combo.search_edit.isVisible()
    assert combo.currentIndex() == 0 and not activated
    combo.setEnabled(False)
    assert not combo.search_edit.isVisible()
    combo.showPopup()
    assert not combo.search_edit.isVisible()


def test_replaced_model_and_disabled_rows(combo: SearchableComboBox) -> None:
    """表示列の差し替えと選択できない候補を考慮して元の行を確定する。"""
    combo.showPopup()
    combo.hidePopup()
    model = qt.QStandardItemModel(combo)
    for i, name in enumerate(("A", "B", "C", "D")):
        item = qt.QStandardItem(name)
        item.setEnabled(i not in (0, 2))
        model.setItem(i, 0, qt.QStandardItem(str(i)))
        model.setItem(i, 1, item)
    combo.setModel(model)
    combo.setModelColumn(1)
    combo.setCurrentIndex(-1)
    combo.showPopup()
    assert combo.results_view.currentIndex().data() == "B"
    _key(combo.search_edit, _KEY.Key_Down)
    assert combo.results_view.currentIndex().data() == "D"
    combo.search_edit.insert("c")
    _key(combo.search_edit, _KEY.Key_Return)
    assert combo.currentIndex() == -1
    combo.search_edit.clear()
    combo.search_edit.insert("d")
    _key(combo.search_edit, _KEY.Key_Return)
    assert combo.currentIndex() == 3 and combo.currentText() == "D"


def test_popup_limits_and_explicit_blank(combo: SearchableComboBox) -> None:
    """表示件数の制限を守り、空欄も候補に含めたときだけ選べる。"""
    combo.insertItem(0, "")
    for i in range(10):
        combo.addItem(f"item{i}")
    combo.showPopup()
    qt.QApplication.processEvents()
    view = combo.results_view
    assert view.verticalScrollBar().maximum() == 0
    _click_row(view, 0)
    assert combo.currentIndex() == 0 and not combo.currentText()
    combo.setMaxVisibleItems(3)
    combo.showPopup()
    qt.QApplication.processEvents()
    assert view.verticalScrollBar().maximum() == combo.count() - 3
    combo.hide()
    assert not combo.search_edit.isVisible()


def test_tab_leaves_search_without_commit(
    qt_application: qt.QApplication,
) -> None:
    """Tab、Shift+Tab は仮選択を取り消し、前後の入力欄へ移る。"""
    parent = qt.QWidget()
    layout = qt.QVBoxLayout(parent)
    before = qt.QLineEdit(parent)
    field = SearchableComboBox(parent)
    after = qt.QLineEdit(parent)
    for item in (before, field, after):
        layout.addWidget(item)
    field.addItem("one")
    field.addItem("two")
    try:
        parent.show()
        parent.activateWindow()
        for key, target in ((_KEY.Key_Tab, after), (_KEY.Key_Backtab, before)):
            field.setFocus()
            qt_application.processEvents()
            field.showPopup()
            qt_application.processEvents()
            field.search_edit.insert("two")
            _key(field.search_edit, key)
            assert not field.search_edit.isVisible()
            assert target.hasFocus() and field.currentIndex() == 0
    finally:
        parent.close()
        parent.deleteLater()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
