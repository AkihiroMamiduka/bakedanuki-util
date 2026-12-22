# coding: utf-8
"""複数グループの属性名選択と表示行差し替え時の復元を検証する。"""

from collections.abc import Iterator

import pytest

from bd_util.ui import AttributeNameLabel, AttributeRowSelection, qt

_CTRL = qt.Qt.KeyboardModifier.ControlModifier
_SHIFT = qt.Qt.KeyboardModifier.ShiftModifier
_NONE = qt.Qt.KeyboardModifier.NoModifier


@pytest.fixture
def panel(qt_application: qt.QApplication) -> Iterator[qt.QWidget]:
    """名前欄にフォーカスを移せる一覧を用意する。"""
    widget = qt.QWidget()
    widget.resize(280, 190)
    widget.show()
    widget.activateWindow()
    qt_application.processEvents()
    yield widget
    widget.close()
    widget.deleteLater()
    qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _rows(panel: qt.QWidget) -> dict[str, AttributeNameLabel]:
    """二つの親に属性名を二つずつ縦に並べる。"""
    labels: dict[str, AttributeNameLabel] = {}
    for index, names in enumerate(("ab", "cd")):
        group = qt.QWidget(panel)
        group.setGeometry(0, 90 * index, 100, 72)
        for i, name in enumerate(names):
            label = AttributeNameLabel(name, group)
            label.setGeometry(0, 32 * i, 100, 28)
            labels[name] = label
        group.show()
    return labels


def _mouse(
    origin: qt.QWidget,
    kind: qt.QEvent.Type,
    target: qt.QWidget,
    modifiers: qt.Qt.KeyboardModifier = _NONE,
) -> None:
    """押下元へ移動先の座標を送る。"""
    position = target.mapToGlobal(target.rect().center())
    left = qt.Qt.MouseButton.LeftButton
    none = qt.Qt.MouseButton.NoButton
    qt.QApplication.sendEvent(
        origin,
        qt.QtGui.QMouseEvent(
            kind,
            qt.QPointF(origin.mapFromGlobal(position)),
            qt.QPointF(position),
            none if kind == qt.QEvent.Type.MouseMove else left,
            none if kind == qt.QEvent.Type.MouseButtonRelease else left,
            modifiers,
        ),
    )


def _click(
    label: AttributeNameLabel, modifiers: qt.Qt.KeyboardModifier = _NONE
) -> None:
    """属性名を指定した修飾キーで左クリックする。"""
    _mouse(label, qt.QEvent.Type.MouseButtonPress, label, modifiers)
    _mouse(label, qt.QEvent.Type.MouseButtonRelease, label, modifiers)


def test_click_range_and_menu(panel: qt.QWidget) -> None:
    """追加・反転と範囲選択を表示順で返し、右クリックは既存の選択を保つ。"""
    rows = _rows(panel)
    selection = AttributeRowSelection(panel)
    changes: list[tuple[str, ...]] = []
    selection.selection_changed.connect(
        lambda: changes.append(selection.selected_names())
    )
    selection.set_rows(rows)
    _click(rows["d"])
    _click(rows["b"], _CTRL)
    _click(rows["a"], _CTRL | _SHIFT)
    selection.select_for_menu("b")
    assert changes == [("d",), ("b", "d"), ("a", "b", "d")]
    _click(rows["b"], _CTRL)
    assert selection.selected_names() == ("a", "d")
    _click(rows["d"], _SHIFT)
    assert selection.selected_names() == ("b", "c", "d")
    _click(rows["c"], _SHIFT)
    assert selection.selected_names() == ("b", "c")
    selection.select_for_menu("a")
    assert selection.selected_names() == ("a",)
    selection.clear()
    _click(rows["c"], _SHIFT)
    assert changes[-2:] == [(), ("c",)]


def test_drag_across_groups(panel: qt.QWidget) -> None:
    """範囲を別の親の行まで広げて押下元に戻し、選び直せる。"""
    rows = _rows(panel)
    selection = AttributeRowSelection(panel)
    selection.set_rows(rows)
    _click(rows["a"])
    start = rows["d"]
    _mouse(start, qt.QEvent.Type.MouseButtonPress, start, _CTRL)
    _mouse(start, qt.QEvent.Type.MouseMove, rows["b"], _CTRL)
    assert selection.selected_names() == ("a", "b", "c", "d")
    _mouse(start, qt.QEvent.Type.MouseMove, start, _CTRL)
    assert selection.selected_names() == ("a", "d")
    _mouse(start, qt.QEvent.Type.MouseButtonRelease, start)
    _mouse(start, qt.QEvent.Type.MouseMove, rows["a"])
    assert selection.selected_names() == ("a", "d")


def test_field_drag_uses_visible_order_and_resets_anchor(
    panel: qt.QWidget,
) -> None:
    """縦に決まった入力欄から別グループまで選択し、Shiftの起点を更新する。"""
    rows = _rows(panel)
    selection = AttributeRowSelection(panel)
    value = qt.QDoubleSpinBox(panel)
    step = qt.QDoubleSpinBox(panel)
    for index, field in enumerate((value, step)):
        field.setGeometry(110 + index * 80, 122, 72, 28)
        field.show()
    selection.set_rows(rows, fields={"d": (value, step)})
    starts: list[tuple[str, tuple[str, ...]]] = []
    selection.field_drag_started.connect(
        lambda name: starts.append((name, selection.selected_names()))
    )
    _click(rows["a"])
    _click(rows["b"], _CTRL)
    step.setFocus()
    line = step.lineEdit()
    kind = qt.QEvent.Type
    _mouse(line, kind.MouseButtonPress, line)
    assert not starts
    # 横へ移動する前に、他の列と同じ高さまで真上に動かす
    end = qt.QLineEdit(panel)
    end.setGeometry(step.x(), rows["b"].y(), step.width(), step.height())
    _mouse(line, kind.MouseMove, end)
    assert starts == [("d", ("a", "b"))]
    assert selection.selected_names() == ("b", "c", "d")
    _mouse(line, kind.MouseButtonRelease, rows["c"])
    assert selection.selected_names() == ("c", "d")
    assert step.hasFocus()
    _click(rows["a"], _SHIFT)
    assert selection.selected_names() == ("a", "b", "c", "d")


def test_field_drag_cleared_on_rebind(panel: qt.QWidget) -> None:
    """判定中に欄を登録し直した場合は古い入力欄から範囲を変更しない。"""
    rows = _rows(panel)
    field = qt.QLineEdit(panel)
    field.setGeometry(0, 0, 100, 28)
    field.show()
    selection = AttributeRowSelection(panel)
    with pytest.raises(ValueError):
        selection.set_rows(rows, fields={"missing": (field,)})
    selection.set_rows(rows, fields={"a": (field,)})
    _click(rows["b"])
    kind = qt.QEvent.Type
    _mouse(field, kind.MouseButtonPress, field)
    selection.set_rows(rows)
    _mouse(field, kind.MouseMove, rows["d"])
    _mouse(field, kind.MouseButtonRelease, rows["d"])
    assert selection.selected_names() == ("b",)


def test_rebind_labels_and_restore_colors(panel: qt.QWidget) -> None:
    """非表示行と古い部品を外し、同名の新しい部品へ選択だけを移す。"""
    rows = _rows(panel)
    selection = AttributeRowSelection(panel)
    a = rows["a"]
    palette = a.palette()
    role = qt.QPalette.ColorRole
    palette.setColor(role.Window, qt.QColor("#112233"))
    a.setPalette(palette)
    selection.set_rows(rows)
    _click(a)
    _click(rows["c"], _SHIFT)
    assert a.autoFillBackground()
    assert a.palette().color(role.Window) == palette.color(role.Highlight)

    replacement = AttributeNameLabel("A", panel)
    selection.set_rows({"c": rows["c"], "a": replacement})
    assert selection.selected_names() == ("c", "a")
    assert replacement.autoFillBackground()
    assert not a.autoFillBackground() and a.palette() == palette
    _click(a)
    assert selection.selected_names() == ("c", "a")
    _click(replacement)
    assert selection.selected_names() == ("a",)
    replacement.deleteLater()
    qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
    selection.set_rows({})
    assert not selection.selected_names()


def test_finish_input_with_previous_selection(panel: qt.QWidget) -> None:
    """編集中の値は属性選択の変更よりも先に確定する。"""
    rows = _rows(panel)
    selection = AttributeRowSelection(panel)
    selection.set_rows(rows)
    _click(rows["a"])
    field = qt.QLineEdit(panel)
    field.setGeometry(120, 0, 130, 24)
    field.show()
    field.setFocus()
    field.setText("2")
    field.setModified(True)
    commits: list[tuple[str, ...]] = []
    field.editingFinished.connect(
        lambda: commits.append(selection.selected_names())
    )
    _click(rows["b"])
    assert commits == [("a",)]
    assert selection.selected_names() == ("b",)
