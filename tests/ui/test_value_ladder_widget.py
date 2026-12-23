# coding: utf-8
"""数値ドラッグ中のラダーと現在値・累積変化量の小窓を検証する。"""

from collections.abc import Callable, Iterator
from math import ceil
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
    """名前欄の左側で位置を保ち、段移動では強調位置だけが変わり値を維持する。"""
    origin = area.center()
    drag = AdditiveDrag(float_steps(0.06), float_steps(1))
    left = origin.x() - 40
    popup.begin(origin, drag, label_left=left)
    first = popup.row_rect(drag.index)
    assert abs(popup.mapToGlobal(first.center()).y() - origin.y()) <= 1
    assert popup.texts[drag.index] == "0.06"
    assert popup.result_text == "0"
    position = popup.pos()
    assert popup.x() + popup.width() == left - 6

    drag.move(30)
    point = origin + qt.QPoint(30, 0)
    popup.display(point)
    assert popup.pos() == position
    assert popup.result_text == "+0.18"
    selected = popup.grab(first).toImage()

    point += qt.QPoint(0, first.height())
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
        assert window.testAttribute(attributes.WA_TranslucentBackground)
        assert window.windowOpacity() == 1.0
    popup.display(origin, result=25, direction="horizontal")
    assert popup.result_text == popup.info.result_text == "+25"
    assert popup.info.direction == "horizontal"
    assert popup.info.current_text == ""
    popup.finish()
    assert not popup.isVisible()
    assert not popup.info.isVisible()
    assert popup.info.direction is None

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
    """現在値はカーソルに合わせて動き、候補一覧は開始時の位置を保つ。"""
    origin = area.center()
    drag = AdditiveDrag(angle_steps(15))
    popup.begin(origin, drag, current="45°", suffix="°")
    info = popup.info
    assert info.current_text == "45°"
    assert popup.geometry().right() < origin.x()
    assert abs(info.geometry().center().x() - origin.x()) <= 1
    assert info.y() == origin.y() + 14
    assert popup.row_rect(len(popup.texts) - 1).bottom() == popup.height() - 2
    initial = popup.pos()

    # 値の適用後に段だけ変えても、現在値と増減量を同時に確認できる
    drag.move(20)
    point = origin + qt.QPoint(20, 0)
    popup.display(point, current="75°")
    assert popup.pos() == initial
    assert abs(info.geometry().center().x() - point.x()) <= 1
    assert info.y() == point.y() + 14
    assert info.current_text == "75°"
    assert info.result_text == "+30°"
    point.setY(popup.mapToGlobal(popup.row_rect(0).center()).y())
    assert drag.select(popup.selection_delta(point)) == 0
    popup.display(point, current="75°")
    assert popup.y() == initial.y()
    assert popup.pos() == initial
    assert info.y() == point.y() + 14
    assert info.result_text == "+30°"

    # そのままラダーの上まで戻しても情報窓を左右に逃がさない
    point.setX(popup.geometry().center().x())
    popup.display(point, current="75°")
    assert popup.geometry().intersects(info.geometry())
    assert abs(info.geometry().center().x() - point.x()) <= 1
    assert info.y() == point.y() + 14
    assert popup.pos() == initial

    # 倍率には角度の単位を付けない
    popup.finish()
    popup.begin(origin, MultiplicativeDrag(), current="75°", suffix="°")
    assert popup.info.current_text == "75°"
    assert popup.info.result_text == "×1.000"


def test_info_alone(popup: ValueLadder, area: qt.QRect) -> None:
    """単独表示でも両行の実幅に合わせて広げ、桁が減ったらすぐに縮める。"""
    info = ValueDragInfo(popup)
    origin = area.center()
    info.display(origin, "+1")
    assert info.isVisible() and not popup.isVisible()
    assert abs(info.geometry().center().x() - origin.x()) <= 1
    assert info.y() == origin.y() + 14
    assert info.current_text == "" and info.result_text == "+1"
    compact = info.size()
    assert compact.width() == info.fontMetrics().horizontalAdvance("+1") + 16
    bold = info.font()
    bold.setBold(True)
    current = "1234567890.123456789"
    info.display(origin, "+1", current=current)
    assert (
        info.width()
        == qt.QtGui.QFontMetrics(bold).horizontalAdvance(current) + 16
    )
    assert info.width() > compact.width()
    assert info.height() > compact.height()
    result = "×123456.000"
    info.display(origin, result, current="2")
    assert info.width() == info.fontMetrics().horizontalAdvance(result) + 16
    info.display(area.topLeft(), "+1", current="2")
    assert info.width() == compact.width()
    assert area.contains(info.geometry())
    assert area.left() == info.x()
    info.display(area.bottomRight(), "+1", current="2")
    assert info.geometry().bottomRight() == area.bottomRight()
    info.finish()
    assert not info.isVisible()
    info.display(origin, "+1")
    assert info.size() == compact
    assert info.current_text == ""
    info.finish()


def test_popup_opacity(popup: ValueLadder, area: qt.QRect) -> None:
    """背景だけを75%にし、現在値・増減量・候補と赤線の濃さを維持する。"""
    font = popup.font()
    font.setPixelSize(24)
    cast(Callable[[qt.QFont], None], getattr(popup, "setFont"))(font)
    drag = AdditiveDrag(float_steps(1))
    popup.begin(area.center(), drag, current="8888")
    popup.display(
        area.center() + qt.QPoint(0, 35), result=8888, current="8888"
    )

    def check_row(window: qt.QWidget, rect: qt.QRect) -> None:
        """枠と区切りを避け、背景と文字の内部の不透明度を調べる。"""
        image = window.grab(rect.adjusted(3, 3, -3, -3)).toImage()
        assert image.pixelColor(0, 0).alpha() == 191
        assert any(
            image.pixelColor(x, y).alpha() == 255
            for y in range(image.height())
            for x in range(image.width())
        )

    info = popup.info
    row = qt.QRect(0, 4, info.width(), (info.height() - 8) // 2)
    check_row(info, row)
    check_row(info, row.translated(0, row.height()))
    check_row(popup, popup.row_rect(0))
    check_row(popup, popup.row_rect(drag.index))


def test_direction_frame(popup: ValueLadder, area: qt.QRect) -> None:
    """値が同じでも方向に応じて左右・上下の枠だけを強調し、静止で戻す。"""
    origin = area.center()
    popup.begin(origin, MultiplicativeDrag(), current="12")
    info = popup.info
    geometry = info.geometry()
    normal = info.grab().toImage()
    color = qt.QColor(112, 202, 255)

    def check_edges(horizontal: bool) -> None:
        """各辺の中央で外側2論理pxの色と、内側の表示が変わらないことを確認する。"""
        image = info.grab().toImage()
        assert info.geometry() == geometry
        width, height = image.width(), image.height()
        scale = image.devicePixelRatio()
        for offset in range(int(2 * scale)):
            for x in (offset, width - offset - 1):
                y = height // 2
                expected = color if horizontal else normal.pixelColor(x, y)
                assert image.pixelColor(x, y) == expected
            for y in (offset, height - offset - 1):
                x = width // 2
                expected = normal.pixelColor(x, y) if horizontal else color
                assert image.pixelColor(x, y) == expected
        # 表示倍率による端数を除き、文字と背景への影響を検査する
        inset = round(3 * scale)
        inside = image.rect().adjusted(inset, inset, -inset, -inset)
        assert image.copy(inside) == normal.copy(inside)

    popup.display(origin, current="12", direction="horizontal")
    assert info.direction == "horizontal"
    check_edges(horizontal=True)
    popup.display(origin, current="12", direction="vertical")
    assert info.direction == "vertical"
    check_edges(horizontal=False)
    info.set_direction(None)
    assert info.direction is None
    assert info.grab().toImage() == normal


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
    assert popup.geometry().right() < origin.x()
    initial = popup.geometry()

    # 横移動と半段未満の手ブレでは開始段を維持する
    point = qt.QPoint(area.left(), origin.y() + (11 if top else -11))
    assert drag.select(popup.selection_delta(point)) == drag.ladder.start_index
    popup.display(point)
    assert popup.geometry() == initial
    assert area.contains(popup.geometry())
    assert area.contains(info.geometry())

    # 開始位置から遠い端を先に選び、表示位置に沿ってもう一方まで戻す
    assert len(popup.texts) == 10
    indices = range(9, -1, -1) if top else range(10)
    for index in indices:
        center = popup.mapToGlobal(popup.row_rect(index).center())
        point.setY(center.y())
        assert area.contains(point)
        assert drag.select(popup.selection_delta(point)) == index
        popup.display(point)
        assert popup.geometry() == initial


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

    # 横移動では候補一覧を左画面に残し、情報窓だけをカーソルの画面に移す
    initial = popup.geometry()
    assert left.contains(initial)
    right.moveTop(point.y() - 2)
    for x in (1, 30, -2, 10):
        point.setX(x)
        assert drag.select(popup.selection_delta(point)) == selected
        popup.display(point)
        assert popup.geometry() == initial
        assert area(point, popup).contains(popup.info.geometry())

    # 半段未満の揺れは無視し、その後は開始画面の全段に届く
    point.setY(point.y() + height // 2 - 1)
    assert drag.select(popup.selection_delta(point)) == selected
    for index in reversed(range(len(popup.texts))):
        point.setY(popup.mapToGlobal(popup.row_rect(index).center()).y())
        assert drag.select(popup.selection_delta(point)) == index
        popup.display(point)
    point.setX(-10)
    assert drag.select(popup.selection_delta(point)) == 0


@pytest.mark.parametrize("multiply", [False, True])
@pytest.mark.parametrize("from_left", [False, True])
def test_ladder_mixed_scale_edges(
    popup: ValueLadder,
    monkeypatch: pytest.MonkeyPatch,
    multiply: bool,
    from_left: bool,
) -> None:
    """表示倍率の違う画面の端を合成し、各倍率で描いた枠と段の位置を調べる。"""
    # 物理解像度が同じ2画面で、左は150%、右は100%の論理座標を使う
    left = qt.QRect(-1280, 0, 1280, 720)
    right = qt.QRect(0, 0 if from_left else -360, 1920, 1080)

    def area(point: qt.QPoint, owner: qt.QWidget) -> qt.QRect:
        """負の座標を含む左右の画面で作業領域を切り替える。"""
        return left if point.x() < 0 else right

    def render(widget: qt.QWidget, screen: qt.QRect) -> qt.QImage:
        """画面ごとの倍率を設定した描画先に小窓を描く。"""
        scale = 1.5 if screen == left else 1.0
        image = qt.QImage(
            ceil(widget.width() * scale),
            ceil(widget.height() * scale),
            qt.QImage.Format.Format_ARGB32_Premultiplied,
        )
        image.setDevicePixelRatio(scale)
        image.fill(0)
        widget.render(image)
        return image

    monkeypatch.setattr(value_ladder, "_available_area", area)
    source, target = (left, right) if from_left else (right, left)
    origin = source.topLeft() if from_left else source.bottomRight()
    drag = MultiplicativeDrag() if multiply else AdditiveDrag(angle_steps(20))
    popup.begin(origin, drag, current="20")
    initial = popup.geometry()
    assert source.contains(initial)

    # 同じ高さで画面の端まで往復し、情報窓の位置と強調枠だけを移動先で確かめる
    point = qt.QPoint(origin)
    start = drag.index
    for screen in (target, source):
        x = screen.left() if screen == left else screen.right()
        point.setX(x)
        assert drag.select(popup.selection_delta(point)) == start
        popup.display(point, current="20", direction="horizontal")
        assert popup.geometry() == initial
        assert screen.contains(popup.info.geometry())
        assert popup.info.geometry().contains(x, popup.info.y())
        image = render(popup.info, screen)
        y = image.height() // 2
        width = int(2 * image.devicePixelRatio())
        assert image.pixelColor(width - 1, y) == qt.QColor(112, 202, 255)
        assert image.pixelColor(width, y).alpha() == 191

    # 別画面から全段をたどっても、赤線と入力判定は操作元の段に合う
    point.setX(target.center().x())
    indices = range(len(popup.texts))
    for index in reversed(indices) if from_left else indices:
        row = popup.row_rect(index)
        point.setY(popup.mapToGlobal(row.center()).y())
        assert target.contains(point)
        assert drag.select(popup.selection_delta(point)) == index
        popup.display(point, current="20", direction="vertical")
        assert popup.geometry() == initial
        assert target.contains(popup.info.geometry())
        image = render(popup, source)
        scale = image.devicePixelRatio()
        y = round(row.center().y() * scale)
        assert any(
            image.pixelColor(round(3 * scale), pixel) == qt.QColor(255, 64, 64)
            for pixel in range(y - 1, y + 2)
        )


@pytest.mark.parametrize("margin", [0, 25, 220])
def test_label_anchor(popup: ValueLadder, area: qt.QRect, margin: int) -> None:
    """名前欄のどこで押しても左端を基準に固定し、空きがない分だけ重ねる。"""
    left = area.left() + margin
    for offset in (3, 95):
        point = qt.QPoint(left + offset, area.center().y())
        popup.begin(point, MultiplicativeDrag(), label_left=left)
        initial = popup.geometry()
        assert area.contains(initial)
        assert initial.x() == max(area.left(), left - popup.width() - 6)
        for x in (area.left(), area.right(), left):
            point.setX(x)
            popup.display(point, current="1234567890.123456789")
            assert popup.geometry() == initial
            assert area.contains(popup.info.geometry())
        popup.finish()


@pytest.mark.parametrize("multiply", [False, True])
def test_cursor_height_and_thresholds(
    popup: ValueLadder, area: qt.QRect, multiply: bool
) -> None:
    """同じ段の中でも赤線が動き、切り替えと戻りの境界で強調する段が変わる。"""
    origin = area.center()
    drag = MultiplicativeDrag() if multiply else AdditiveDrag(float_steps(1))
    start = drag.index
    popup.begin(origin, drag)
    assert popup.row_rect(start).height() == 24
    for distance, offset in ((0, 0), (11, 0), (12, 1), (10, 1), (9, 0)):
        point = origin - qt.QPoint(0, distance)
        assert drag.select(popup.selection_delta(point)) == start - offset
        popup.display(point)
        image = popup.grab().toImage()
        scale = image.devicePixelRatio()
        red: list[float] = []
        for y in range(image.height()):
            color = image.pixelColor(round(3 * scale), y)
            if color.red() > max(color.green(), color.blue()) + 100:
                assert color.alpha() == 255
                red.append(y / scale)
        expected = point.y() - popup.y()
        assert red and all(abs(height - expected) <= 1 for height in red)


def test_off_center_angle_rows(
    popup: ValueLadder, monkeypatch: pytest.MonkeyPatch
) -> None:
    """開始段の上の余裕が小さいときは高さを詰め、押下点と選択段を合わせる。"""
    area = qt.QRect(100, 40, 800, 900)

    def available_area(*_: object) -> qt.QRect:
        """上側の余白が小さい画面の作業領域を返す。"""
        return area

    monkeypatch.setattr(value_ladder, "_available_area", available_area)
    origin = qt.QPoint(500, 320)
    drag = AdditiveDrag(angle_steps(20), row_height=72)
    popup.begin(origin, drag)
    first = popup.row_rect(drag.index)
    assert area.contains(popup.geometry())
    assert first.height() < drag.row_height
    assert abs(popup.mapToGlobal(first.center()).y() - origin.y()) <= 1
    for index in range(len(popup.texts)):
        point = popup.mapToGlobal(popup.row_rect(index).center())
        assert drag.select(popup.selection_delta(point)) == index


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

    # 同じ方向では再描画せず、ロックと解除のときだけ枠を描き直す
    popup.display(origin, direction="horizontal")
    popup.display(origin, direction="horizontal")
    assert len(updates) == 1
    popup.info.set_direction(None)
    popup.info.set_direction(None)
    assert len(updates) == 2
