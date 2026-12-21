# coding: utf-8
"""数値ドラッグ中のラダーと現在値・累積変化量の小窓を検証する。"""

from collections.abc import Callable, Iterator
from typing import cast

import pytest

from bd_util.py.value_ladder import (
    AdditiveDrag,
    MultiplicativeDrag,
    angle_steps,
    float_steps,
    int_steps,
)
from bd_util.ui import ValueDragInfo, ValueLadder, qt
from bd_util.ui import value_ladder


@pytest.fixture
def popup(qt_application: qt.QApplication) -> Iterator[ValueLadder]:
    """親ウィジェットを破棄したときの小窓の解放まで確認する。"""
    parent = qt.QWidget()
    parent.show()
    ladder = ValueLadder(parent)
    info = ladder.info
    try:
        yield ladder
    finally:
        parent.close()
        parent.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
        assert not qt.isValid(ladder)
        assert not qt.isValid(info)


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
    flags = qt.Qt.WindowType
    attributes = qt.Qt.WidgetAttribute
    for window in (popup, popup.info):
        assert window.isVisible()
        assert window.windowFlags() & flags.WindowDoesNotAcceptFocus
        assert window.windowFlags() & flags.WindowTransparentForInput
        assert window.testAttribute(attributes.WA_ShowWithoutActivating)
        assert window.testAttribute(attributes.WA_TransparentForMouseEvents)
    popup.display(origin, result=25)
    assert popup.result_text == popup.info.result_text == "+25"
    assert popup.info.current_text == ""
    popup.finish()
    assert not popup.isVisible()
    assert not popup.info.isVisible()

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


def test_value_and_step_positions(popup: ValueLadder, area: qt.QRect) -> None:
    """現在値はカーソル左で上下にも動き、右の候補は横だけに追従する。"""
    origin = area.center()
    drag = AdditiveDrag(angle_steps(15))
    popup.begin(origin, drag, current="45°", suffix="°")
    info = popup.info
    assert info.current_text == "45°"
    assert info.geometry().right() < origin.x() < popup.x()
    assert abs(info.geometry().center().y() - origin.y()) <= 1
    assert popup.row_rect(len(popup.texts) - 1).bottom() == popup.height() - 2
    initial = popup.pos()
    gap = origin.x() - info.geometry().right()

    # 値の適用後に段だけ変えても、現在値と増減量を同時に確認できる
    drag.move(20)
    point = origin + qt.QPoint(20, 0)
    popup.display(point, current="75°")
    assert popup.pos() == initial + qt.QPoint(20, 0)
    assert point.x() - info.geometry().right() == gap
    assert info.current_text == "75°"
    assert info.result_text == "+30°"
    point.setY(popup.mapToGlobal(popup.row_rect(0).center()).y())
    assert drag.select(popup.selection_delta(point)) == 0
    popup.display(point, current="75°")
    assert popup.y() == initial.y()
    assert info.geometry().right() < point.x() < popup.x()
    assert abs(info.geometry().center().y() - point.y()) <= 1
    assert info.result_text == "+30°"

    # 倍率には角度の単位を付けない
    popup.finish()
    popup.begin(origin, MultiplicativeDrag(), current="75°", suffix="°")
    assert popup.info.current_text == "75°"
    assert popup.info.result_text == "×1.000"


def test_info_alone(popup: ValueLadder, area: qt.QRect) -> None:
    """単独表示でも必要な幅だけを確保し、操作中は縮めず次回に戻す。"""
    info = ValueDragInfo(popup)
    origin = area.center()
    info.display(origin, "+1")
    assert info.isVisible() and not popup.isVisible()
    assert info.geometry().right() < origin.x()
    assert info.current_text == "" and info.result_text == "+1"
    compact = info.size()
    info.display(origin, "+1", current="1234567890.123456789")
    wide = info.width()
    assert wide > compact.width()
    assert info.height() > compact.height()
    info.display(area.topLeft(), "+1", current="2")
    assert info.width() == wide
    assert area.contains(info.geometry())
    assert area.left() < info.x()
    info.finish()
    assert not info.isVisible()
    info.display(origin, "+1")
    assert info.size() == compact
    assert info.current_text == ""
    info.finish()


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

    def available_area(*_: object) -> qt.QRect:
        """原点が負の小さいディスプレイを再現する。"""
        return area

    monkeypatch.setattr(value_ladder, "_available_area", available_area)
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
    cast(Callable[[qt.QFont], None], getattr(popup, "setFont"))(font)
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
    info = popup.info
    assert area.contains(info.geometry())
    assert popup.geometry().right() < info.x()
    assert info.geometry().right() < origin.x()
    y = popup.y()

    # 横移動と半段未満の手ブレでは開始段を維持する
    point = qt.QPoint(area.left(), origin.y() + (11 if top else -11))
    assert drag.select(popup.selection_delta(point)) == drag.ladder.start_index
    popup.display(point)
    assert popup.x() > point.x()
    assert popup.y() == y
    assert area.contains(popup.geometry())
    assert area.contains(info.geometry())
    assert popup.geometry().right() < info.x()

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


@pytest.mark.parametrize("multiply", [False, True])
@pytest.mark.parametrize("changed", [False, True])
def test_cross_screen_holds_selected_step(
    popup: ValueLadder,
    monkeypatch: pytest.MonkeyPatch,
    multiply: bool,
    changed: bool,
) -> None:
    """上下にずれた画面を往復しても、横移動だけでは段を変えない。"""
    left = qt.QRect(-600, 0, 600, 900)
    right = qt.QRect(0, 0, 600, 600)

    def area(point: qt.QPoint, owner: qt.QWidget) -> qt.QRect:
        """境界の左右で作業領域を切り替える。"""
        return left if point.x() < 0 else right

    monkeypatch.setattr(value_ladder, "_available_area", area)
    drag = MultiplicativeDrag() if multiply else AdditiveDrag(angle_steps(20))
    point = left.center()
    popup.begin(point, drag)
    height = popup.row_rect(0).height()
    selected = drag.index - int(changed)
    if changed:
        point.setY(point.y() - height)
        assert drag.select(popup.selection_delta(point)) == selected
        popup.display(point)

    # 右画面では選択段がカーソルより下にずれる
    right.moveTop(point.y() - 2)
    for x in (1, 30, -2, 10):
        point.setX(x)
        assert drag.select(popup.selection_delta(point)) == selected
        popup.display(point)
        assert area(point, popup).contains(popup.geometry())

    # 半段未満の揺れは無視し、その後は移動先の全段に届く
    point.setY(point.y() + height // 2 - 1)
    assert drag.select(popup.selection_delta(point)) == selected
    for index in reversed(range(len(popup.texts))):
        point.setY(popup.mapToGlobal(popup.row_rect(index).center()).y())
        assert drag.select(popup.selection_delta(point)) == index
        popup.display(point)
    point.setX(-10)
    assert drag.select(popup.selection_delta(point)) == 0


@pytest.mark.parametrize("left", [True, False])
def test_edge_hysteresis(
    popup: ValueLadder, area: qt.QRect, left: bool
) -> None:
    """端から数px戻る手ブレで左右の配置が切り替わらないことを確認する。"""
    point = area.center()
    popup.begin(point, MultiplicativeDrag(), current="5")
    info = popup.info
    if left:
        boundary = area.left() + point.x() - info.x()
    else:
        boundary = area.right() + point.x() - popup.geometry().right()

    # いったん端に寄せ、両側に入るぎりぎりの位置まで戻す
    for offset in (-3, 3):
        point.setX(boundary + (offset if left else -offset))
        popup.display(point, current="5")
        assert area.contains(info.geometry())
        assert area.contains(popup.geometry())
        assert popup.geometry().right() < info.x()
        if left:
            assert point.x() < popup.x()
        else:
            assert info.geometry().right() < point.x()

    point.setX(boundary + (12 if left else -12))
    popup.display(point, current="5")
    assert info.geometry().right() < point.x() < popup.x()


def test_unchanged_display(
    popup: ValueLadder, area: qt.QRect, monkeypatch: pytest.MonkeyPatch
) -> None:
    """同じ段で同じ文字を再表示するとき、追加の再描画を要求しない。"""
    origin = area.center()
    popup.begin(origin, AdditiveDrag(int_steps(1)))
    updates: list[tuple[object, ...]] = []

    def record(*args: object) -> None:
        """両方の小窓から明示的に要求された再描画を記録する。"""
        updates.append(args)

    monkeypatch.setattr(popup, "update", record)
    monkeypatch.setattr(popup.info, "update", record)
    popup.display(origin)
    popup.display(origin + qt.QPoint(3, 0))
    assert not updates
