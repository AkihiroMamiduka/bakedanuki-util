# coding: utf-8
"""数値ドラッグの小窓で候補、選択段と累積変化量の表示を検証する。"""

from collections.abc import Iterator

import pytest

from bd_util.py.value_ladder import (
    AdditiveDrag,
    MultiplicativeDrag,
    angle_steps,
    float_steps,
    int_steps,
)
from bd_util.ui import ValueLadder, qt
from bd_util.ui import value_ladder


@pytest.fixture
def popup(qt_application: qt.QApplication) -> Iterator[ValueLadder]:
    """親ウィジェットを破棄したときの小窓の解放まで確認する。"""
    parent = qt.QWidget()
    parent.show()
    ladder = ValueLadder(parent)
    try:
        yield ladder
    finally:
        parent.close()
        parent.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
        assert not qt.isValid(ladder)


@pytest.fixture
def area(qt_application: qt.QApplication) -> qt.QRect:
    """実行環境の画面サイズに応じて開始位置を決める。"""
    screen = qt_application.primaryScreen()
    assert screen is not None
    return screen.availableGeometry()


def test_addition(popup: ValueLadder, area: qt.QRect) -> None:
    """横だけ追従し、段移動では強調位置だけが変わり値を維持する。"""
    origin = area.center()
    drag = AdditiveDrag(float_steps(0.06), float_steps(1))
    popup.begin(origin, drag)
    first = popup.row_rect(drag.index)
    assert abs(popup.mapToGlobal(first.center()).y() - origin.y()) <= 1
    assert popup.texts[drag.index] == "0.06"
    assert popup.result_text == "0"
    position = popup.pos()
    assert position.x() > origin.x()

    drag.move(30)
    point = origin + qt.QPoint(30, 0)
    popup.display(point)
    assert popup.pos() == position + qt.QPoint(30, 0)
    assert popup.result_text == "+0.18"
    selected = popup.grab(first).toImage()

    point += qt.QPoint(0, 24)
    drag.select(popup.selection_delta(point))
    popup.display(point)
    assert popup.y() == position.y()
    assert popup.texts[drag.index] == "0.006"
    assert popup.grab(first).toImage() != selected
    assert popup.result_text == "+0.18"
    drag.move(10)
    popup.display(point + qt.QPoint(10, 0))
    assert popup.result_text == "+0.186"


def test_reuse(popup: ValueLadder, area: qt.QRect) -> None:
    """入力を遮らず、再表示では前の候補・結果を残さない。"""
    origin = area.center()
    popup.begin(origin, AdditiveDrag(int_steps(25)))
    assert popup.isVisible()
    flags = qt.Qt.WindowType
    assert popup.windowFlags() & flags.WindowDoesNotAcceptFocus
    assert popup.windowFlags() & flags.WindowTransparentForInput
    attributes = qt.Qt.WidgetAttribute
    assert popup.testAttribute(attributes.WA_ShowWithoutActivating)
    assert popup.testAttribute(attributes.WA_TransparentForMouseEvents)
    popup.display(origin, result=25)
    assert popup.result_text == "+25"
    popup.finish()
    assert not popup.isVisible()

    drag = MultiplicativeDrag()
    popup.begin(origin, drag)
    assert popup.isVisible()
    assert popup.texts == ("×100", "×10", "×2")
    assert popup.result_text == "×1.000"
    drag.move(150)
    popup.display(origin)
    assert popup.result_text == "×2.000"
    popup.display(origin, result=1.5)
    assert popup.result_text == "×1.500"
    assert drag.factor == 2.0


def test_units_alignment(popup: ValueLadder, area: qt.QRect) -> None:
    """描画後の整数部の右端と小数部の先頭の0が各段で揃うことを確認する。"""
    popup.begin(area.center(), AdditiveDrag(float_steps(1)))
    image = popup.grab().toImage()
    ratio = image.devicePixelRatio()
    center = image.width() / 2
    digit = qt.QtGui.QFontMetricsF(popup.font()).horizontalAdvance("0")
    ends: list[int] = []
    starts: list[int] = []
    for i in (0, 1, 2, 4, 5, 6):
        # 区切り線と外枠を除き、背景色以外の文字の左右端を測る
        row = popup.row_rect(i)
        left = round((row.left() + 1) * ratio)
        right = round(row.right() * ratio)
        background = image.pixel(left, round(row.center().y() * ratio))
        ys = range(round((row.top() + 2) * ratio), round(row.bottom() * ratio))
        xs = [
            x
            for x in range(left, right)
            if any(image.pixel(x, y) != background for y in ys)
        ]
        assert xs and left < xs[0] and xs[-1] < right - 1
        if i < 3:
            ends.append(xs[-1] + 1)
        else:
            starts.append(xs[0])

    # 字送りに含まれる左右の余白はフォントにより異なるため、同じ0同士で比較する
    assert max(ends) - min(ends) <= ratio
    assert max(starts) - min(starts) <= ratio
    assert 0 < (ends[0] - center) / ratio <= digit / 2 + 1
    assert 0 < (center - starts[0]) / ratio <= digit / 2 + 1


def test_compact_screen(
    popup: ValueLadder, monkeypatch: pytest.MonkeyPatch
) -> None:
    """高さの足りない画面で段を縮めた場合も、表示中の段と入力を揃える。"""
    area = qt.QRect(-500, 60, 480, 200)
    monkeypatch.setattr(value_ladder, "_available_area", lambda *_: area)
    drag = AdditiveDrag(angle_steps(20), row_height=30)
    popup.begin(area.center(), drag)
    assert area.contains(popup.geometry())
    assert popup.row_rect(0).height() < drag.row_height
    for i in range(len(popup.texts)):
        point = popup.mapToGlobal(popup.row_rect(i).center())
        assert drag.select(popup.selection_delta(point)) == i


def test_custom_height_and_large_font(
    popup: ValueLadder, area: qt.QRect
) -> None:
    """指定の段高と大きなフォントの双方で、操作元の高さと感度を保つ。"""
    font = popup.font()
    font.setPixelSize(24)
    popup.setFont(font)
    for height in (24, 42):
        drag = MultiplicativeDrag(row_height=height)
        popup.begin(area.center(), drag)
        row = popup.row_rect(drag.index)
        assert row.height() >= max(height, popup.fontMetrics().height())
        above = area.center() - qt.QPoint(0, row.height())
        assert popup.selection_delta(above) == -height
        assert drag.select(popup.selection_delta(above)) == drag.index == 1
        popup.finish()


@pytest.mark.parametrize("top", [True, False])
def test_screen_edge(popup: ValueLadder, area: qt.QRect, top: bool) -> None:
    """画面の隅からでも横移動で段がずれず、角度の全10段を選べる。"""
    origin = area.topRight() if top else area.bottomRight()
    drag = AdditiveDrag(angle_steps(20))
    popup.begin(origin, drag)
    assert area.contains(popup.geometry())
    assert popup.geometry().right() < origin.x()
    y = popup.y()

    # 横移動と半段未満の手ブレでは開始段を維持する
    point = qt.QPoint(area.left(), origin.y() + (11 if top else -11))
    assert drag.select(popup.selection_delta(point)) == drag.ladder.start_index
    popup.display(point)
    assert popup.x() > point.x()
    assert popup.y() == y
    assert area.contains(popup.geometry())

    # 開始位置から遠い端を先に選び、表示位置に沿ってもう一方まで戻す
    assert len(popup.texts) == 10
    indices = range(9, -1, -1) if top else range(10)
    for index in indices:
        center = popup.mapToGlobal(popup.row_rect(index).center())
        point.setY(center.y())
        assert area.contains(point)
        assert drag.select(popup.selection_delta(point)) == index
        popup.display(point)
        assert popup.y() == y


def test_unchanged_display(
    popup: ValueLadder, area: qt.QRect, monkeypatch: pytest.MonkeyPatch
) -> None:
    """同じ段で同じ文字を再表示するとき、追加の再描画を要求しない。"""
    origin = area.center()
    popup.begin(origin, AdditiveDrag(int_steps(1)))
    updates: list[tuple[object, ...]] = []
    monkeypatch.setattr(popup, "update", lambda *args: updates.append(args))
    popup.display(origin)
    popup.display(origin + qt.QPoint(3, 0))
    assert not updates
