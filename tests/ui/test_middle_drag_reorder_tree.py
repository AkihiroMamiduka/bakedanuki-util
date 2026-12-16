# coding: utf-8
"""中ボタンによるツリー移動要求と通常選択・再帰開閉の両立を確認する。"""

from collections.abc import Iterator

import pytest

from bd_util.ui import MiddleDragReorderTreeWidget, TreeReorderRequest, qt


class _Tree(MiddleDragReorderTreeWidget):
    """空グループも受け入れ、可否判定と移動要求の回数を記録する。"""

    def __init__(self) -> None:
        """移動前後の項目を比較できるように要求のみ記録する。"""
        super().__init__()
        self.checks: list[TreeReorderRequest] = []
        self.moves: list[TreeReorderRequest] = []
        self.allowed = True
        self.reorder_requested.connect(self.moves.append)

    def can_drop_into(self, item: qt.QTreeWidgetItem) -> bool:
        """空グループにも追加を許可する。"""
        return item.text(0) == "empty" or super().can_drop_into(item)

    def can_reorder(self, request: TreeReorderRequest) -> bool:
        """解放までに移動可否が変わる場合も再現する。"""
        self.checks.append(request)
        return self.allowed


@pytest.fixture
def tree(qt_application: qt.QApplication) -> Iterator[_Tree]:
    """選択中の先頭行と、空・展開中・閉じた枝を含むツリーを作る。"""
    view = _Tree()
    view.setHeaderHidden(True)
    first = qt.QTreeWidgetItem(view, ["first"])
    qt.QTreeWidgetItem(view, ["empty"])
    for name in ("open", "closed"):
        group = qt.QTreeWidgetItem(view, [name])
        qt.QTreeWidgetItem(group, ["sibling"])
        nested = qt.QTreeWidgetItem(group, ["nested"])
        qt.QTreeWidgetItem(nested, ["leaf"])
    view.setCurrentItem(first)
    view.topLevelItem(2).setExpanded(True)
    view.topLevelItem(2).child(1).setExpanded(True)
    view.resize(300, 300)
    view.show()
    qt_application.processEvents()
    try:
        yield view
    finally:
        view.cancel_reorder()
        view.close()
        view.deleteLater()
        qt_application.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _mouse(
    tree: _Tree,
    kind: qt.QEvent.Type,
    position: qt.QPoint,
    button: qt.Qt.MouseButton = qt.Qt.MouseButton.MiddleButton,
    modifiers: qt.Qt.KeyboardModifier = qt.Qt.KeyboardModifier.NoModifier,
) -> None:
    """画面上とツリー内の座標を揃えて押下・移動・解放を送る。"""
    viewport = tree.viewport()
    none = qt.Qt.MouseButton.NoButton
    event = qt.QtGui.QMouseEvent(
        kind,
        qt.QPointF(position),
        qt.QPointF(viewport.mapToGlobal(position)),
        none if kind == qt.QEvent.Type.MouseMove else button,
        none if kind == qt.QEvent.Type.MouseButtonRelease else button,
        modifiers,
    )
    qt.QApplication.sendEvent(viewport, event)


def _start(tree: _Tree, item: qt.QTreeWidgetItem, dest: qt.QPoint) -> None:
    """中ボタンで指定した行をドラッグし、表示を更新する。"""
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(item).center(),
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    tree.viewport().repaint()


def _drag(tree: _Tree, item: qt.QTreeWidgetItem, dest: qt.QPoint) -> None:
    """行をドラッグし、待機せずに解放する。"""
    _start(tree, item, dest)
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)


def _wait(milliseconds: int) -> None:
    """指定時間だけQtのタイマーと描画を進める。"""
    loop = qt.QtCore.QEventLoop()
    timer = qt.QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(milliseconds)
    loop.exec()


def test_tree_order_selected_ancestor_and_collapsed_child(tree: _Tree) -> None:
    """選択順によらず、親子の重複を除き、閉じた枝の選択も含める。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    hidden = closed.child(0)
    hidden.setSelected(True)
    opened.setSelected(True)
    opened.child(0).setSelected(True)
    _drag(tree, opened.child(0), tree.visualItemRect(empty).center())
    assert tree.moves == [
        TreeReorderRequest((first, opened, hidden), empty, 0)
    ]
    assert opened.isSelected() and opened.child(0).isSelected()
    assert not opened.child(1).isSelected()
    assert opened.isExpanded() and not closed.isExpanded()
    assert tree.currentItem() is first and first.isSelected()
    assert hidden.isSelected() and hidden.parent() is closed
    assert tree.topLevelItemCount() == 4 and empty.childCount() == 0


def test_unselected_child_moves_alone_without_selection_changes(
    tree: _Tree,
) -> None:
    """選択した親から外した子だけを閉じたグループへ移す要求を出す。"""
    opened, closed = tree.topLevelItem(2), tree.topLevelItem(3)
    tree.setCurrentItem(opened)
    child = opened.child(0)
    _drag(tree, child, tree.visualItemRect(closed).center())
    assert tree.moves == [TreeReorderRequest((child,), closed, 2)]
    assert tree.currentItem() is opened and tree.selectedItems() == [opened]
    assert not closed.isExpanded() and child.parent() is opened


def test_group_edges_leaf_halves_and_root_end(tree: _Tree) -> None:
    """子孫のある枝の前後、末端の前後、空白を除去後の添字で通知する。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    rect = tree.visualItemRect(opened)
    _drag(tree, first, rect.topLeft() + qt.QPoint(16, 1))
    _drag(tree, first, rect.bottomLeft() + qt.QPoint(16, -1))
    leaf = tree.visualItemRect(opened.child(0))
    _drag(tree, first, leaf.center() - qt.QPoint(0, 2))
    _drag(tree, first, leaf.center() + qt.QPoint(0, 2))
    closed.setExpanded(True)
    empty.setSelected(True)
    _drag(tree, first, tree.viewport().rect().bottomLeft() + qt.QPoint(20, -4))
    assert tree.moves == [
        TreeReorderRequest((first,), None, 1),
        TreeReorderRequest((first,), None, 2),
        TreeReorderRequest((first,), opened, 0),
        TreeReorderRequest((first,), opened, 1),
        TreeReorderRequest((first, empty), None, 2),
    ]


def test_filtered_sibling_edges_share_one_insertion_index(tree: _Tree) -> None:
    """上下どちらの行から指しても、隠れた兄弟を越えた次の表示行の前に置く。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    empty.setHidden(True)
    after = tree.visualItemRect(first).bottomLeft() + qt.QPoint(16, -1)
    before = tree.visualItemRect(opened).topLeft() + qt.QPoint(16, 1)
    _drag(tree, closed, after)
    _drag(tree, closed, before)
    assert tree.moves == [TreeReorderRequest((closed,), None, 2)] * 2

    # 閉じた枝内の選択とは区別し、非表示の行とその子孫は単独で移動しない
    empty.setSelected(True)
    opened.child(0).setSelected(True)
    opened.setHidden(True)
    _drag(tree, first, tree.visualItemRect(closed).center())
    assert tree.moves[-1] == TreeReorderRequest((first,), closed, 2)


def test_filtered_root_end_uses_last_displayed_branch(tree: _Tree) -> None:
    """下部空白も最後の表示枝の下端も、同じ位置に線を引き全行の末尾へ移す。"""
    first, opened, closed = (tree.topLevelItem(i) for i in (0, 2, 3))
    closed.setHidden(True)
    leaf = tree.visualItemRect(opened.child(1).child(0))
    strip = qt.QRect(20, leaf.bottom() - 1, 120, 6)
    viewport = tree.viewport()
    baseline = viewport.grab(strip).toImage()
    dest = tree.visualItemRect(opened).bottomLeft() + qt.QPoint(16, -1)
    _start(tree, first, dest)
    line = viewport.grab(strip).toImage()
    assert line != baseline
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    blank = viewport.rect().bottomLeft() + qt.QPoint(20, -4)
    _start(tree, first, blank)
    assert viewport.grab(strip).toImage() == line
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, blank)
    assert tree.moves == [TreeReorderRequest((first,), None, 3)] * 2


def test_filtered_no_op_ignores_hidden_gaps(tree: _Tree) -> None:
    """単独でも複数でも、隠れた兄弟との前後関係だけが変わる移動は禁止する。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    empty.setHidden(True)
    closed.setHidden(True)
    before = tree.visualItemRect(opened).topLeft() + qt.QPoint(16, 1)
    end = tree.viewport().rect().bottomLeft() + qt.QPoint(20, -4)
    _drag(tree, first, before)
    _drag(tree, opened, end)
    opened.setSelected(True)
    _drag(tree, first, end)
    assert not tree.checks and not tree.moves

    # 間に表示された兄弟が残る場合は、複数行をまとめて末尾へ移せる
    empty.setHidden(False)
    _drag(tree, first, end)
    assert tree.moves == [TreeReorderRequest((first, opened), None, 2)]


def test_filtered_children_allow_append_without_expansion(tree: _Tree) -> None:
    """非表示の子の後ろへ追加でき、子が全て非表示なら自動展開を始めない。"""
    first, opened, closed = (tree.topLevelItem(i) for i in (0, 2, 3))
    opened.child(1).setHidden(True)
    edge = tree.visualItemRect(opened.child(0)).bottomLeft()
    _drag(tree, first, edge + qt.QPoint(8, -1))
    closed.child(0).setHidden(True)
    closed.child(1).setHidden(True)
    tree.setAutoExpandDelay(0)
    dest = tree.visualItemRect(closed).center()
    _start(tree, first, dest)
    qt.QApplication.processEvents()
    assert not closed.isExpanded()
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert tree.moves == [
        TreeReorderRequest((first,), opened, 2),
        TreeReorderRequest((first,), closed, 2),
    ]


def test_no_cycle_no_op_disabled_and_minimum_distance(tree: _Tree) -> None:
    """禁止位置・無変更・無効行・微動を利用側の判定前に除外する。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    _drag(tree, opened, tree.visualItemRect(opened.child(1)).center())
    _drag(
        tree, opened, tree.visualItemRect(opened).center() + qt.QPoint(50, 0)
    )
    _drag(tree, first, tree.visualItemRect(empty).topLeft() + qt.QPoint(16, 1))
    _drag(tree, empty, tree.visualItemRect(empty).center() + qt.QPoint(1, 0))
    first.setDisabled(True)
    _drag(tree, first, tree.visualItemRect(closed).center())
    assert not tree.checks and not tree.moves


def test_cache_cursor_and_validation_on_release(tree: _Tree) -> None:
    """同じ行上の連続移動を一度だけ検証し、解放時の拒否を尊重する。"""
    first, closed = tree.topLevelItem(0), tree.topLevelItem(3)
    dest = tree.visualItemRect(closed).center()
    viewport = tree.viewport()
    cursor = qt.Qt.CursorShape
    viewport.setCursor(cursor.CrossCursor)
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(first).center(),
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    _mouse(tree, qt.QEvent.Type.MouseMove, dest + qt.QPoint(1, 0))
    assert viewport.cursor().shape() == cursor.ClosedHandCursor
    assert len(tree.checks) == 1
    tree.allowed = False
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert len(tree.checks) == 2 and not tree.moves
    assert viewport.cursor().shape() == cursor.CrossCursor

    # 開始時から無効な場合もカーソルを戻す
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(first).center(),
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    assert viewport.cursor().shape() == cursor.ForbiddenCursor
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert viewport.cursor().shape() == cursor.CrossCursor and not tree.moves


@pytest.mark.parametrize(
    "reason", ["escape", "outside", "clear", "remove", "close", "cancel"]
)
def test_cancellation(tree: _Tree, reason: str) -> None:
    """中断後に解放が届いても古い枝の要求を出さずカーソルを戻す。"""
    origin = tree.visualItemRect(tree.topLevelItem(0)).center()
    dest = tree.visualItemRect(tree.topLevelItem(3)).center()
    previous = tree.viewport().cursor().shape()
    _mouse(tree, qt.QEvent.Type.MouseButtonPress, origin)
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    assert len(tree.checks) == 1
    if reason == "escape":
        event = qt.QtGui.QKeyEvent(
            qt.QEvent.Type.KeyPress,
            qt.Qt.Key.Key_Escape,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(tree, event)
    elif reason == "outside":
        dest = qt.QPoint(-1, 100)
    elif reason == "clear":
        tree.clear()
    elif reason == "remove":
        tree.takeTopLevelItem(0)
    elif reason == "close":
        tree.close()
    else:
        tree.cancel_reorder()
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert tree.viewport().cursor().shape() == previous
    assert not tree.moves


def test_left_range_selection_and_shift_arrow(tree: _Tree) -> None:
    """左ドラッグで範囲を選び、Shiftで閉じた枝も一括展開する。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    left = qt.Qt.MouseButton.LeftButton
    target = tree.visualItemRect(opened).center()
    _mouse(
        tree,
        qt.QEvent.Type.MouseButtonPress,
        tree.visualItemRect(first).center(),
        left,
    )
    _mouse(tree, qt.QEvent.Type.MouseMove, target, left)
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, target, left)
    assert all(item.isSelected() for item in (first, empty, opened))
    rect = tree.visualItemRect(closed)
    arrow = qt.QPoint(rect.left() - tree.indentation() // 2, rect.center().y())
    for kind in (
        qt.QEvent.Type.MouseButtonPress,
        qt.QEvent.Type.MouseButtonRelease,
    ):
        _mouse(tree, kind, arrow, left, qt.Qt.KeyboardModifier.ShiftModifier)
    assert closed.isExpanded() and closed.child(1).isExpanded()
    assert not tree.moves


def test_drag_does_not_watch_unrelated_objects(
    tree: _Tree, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ドラッグ中もアプリケーション全体のイベント監視を追加しない。"""
    watched: list[qt.QObject] = []

    def record(app: qt.QApplication, obj: qt.QObject) -> None:
        """全体へのイベント監視の登録を記録する。"""
        watched.append(obj)

    monkeypatch.setattr(qt.QApplication, "installEventFilter", record)
    first = tree.topLevelItem(0)
    dest = tree.visualItemRect(tree.topLevelItem(3)).center()
    _drag(tree, first, dest)
    assert len(tree.moves) == 1
    assert not watched


def test_expand_only_over_allowed_center_after_delay(tree: _Tree) -> None:
    """待機前の解放、中央から外した場合、禁止時には自動展開しない。"""
    first, closed = tree.topLevelItem(0), tree.topLevelItem(3)
    rect = tree.visualItemRect(closed)
    assert tree.autoExpandDelay() == -1
    tree.setAutoExpandDelay(30)
    _drag(tree, first, rect.center())
    _wait(65)
    assert not closed.isExpanded()
    _start(tree, first, rect.center())
    _mouse(tree, qt.QEvent.Type.MouseMove, rect.topLeft() + qt.QPoint(10, 1))
    _wait(65)
    assert not closed.isExpanded()
    tree.allowed = False
    _mouse(tree, qt.QEvent.Type.MouseMove, rect.center())
    _wait(65)
    assert not closed.isExpanded()
    tree.cancel_reorder()
    assert len(tree.moves) == 1

    # 閉じた枝に留まれば、マウスを動かさずに展開する
    tree.allowed = True
    _start(tree, first, rect.center())
    assert not closed.isExpanded()
    _wait(65)
    assert closed.isExpanded()
    tree.cancel_reorder()
    assert not closed.isExpanded()


def _expand_timer(tree: _Tree) -> qt.QTimer:
    """待機中の単発タイマーを取得し、実時間に依存せず次の更新を検証する。"""
    (timer,) = (
        child
        for child in tree.children()
        if isinstance(child, qt.QTimer)
        and child.isSingleShot()
        and child.isActive()
    )
    return timer


def test_blink_settings(tree: _Tree) -> None:
    """既定は点滅せず、不正な設定は直前の有効値を変えない。"""
    assert tree.autoExpandBlinkCount() == 0
    assert tree.autoExpandBlinkInterval() == 100
    tree.setAutoExpandBlinkCount(3)
    tree.setAutoExpandBlinkInterval(80)
    with pytest.raises(ValueError):
        tree.setAutoExpandBlinkCount(-1)
    with pytest.raises(ValueError):
        tree.setAutoExpandBlinkInterval(0)
    assert tree.autoExpandBlinkCount() == 3
    assert tree.autoExpandBlinkInterval() == 80


@pytest.mark.parametrize(
    "delay, interval, count, first_update",
    [
        (600, 100, 2, 200),
        (1000, 100, 2, 600),
        (350, 100, 2, 150),
        (199, 100, 2, 199),
        (600, 75, 3, 150),
        (600, 100, 0, 600),
    ],
)
def test_blink_fits_before_expansion(
    tree: _Tree, delay: int, interval: int, count: int, first_update: int
) -> None:
    """展開時刻から逆算し、収まらない点滅は非表示と表示を対で省く。"""
    tree.setAutoExpandDelay(delay)
    tree.setAutoExpandBlinkInterval(interval)
    tree.setAutoExpandBlinkCount(count)
    target = tree.visualItemRect(tree.topLevelItem(3)).center()
    _start(tree, tree.topLevelItem(0), target)
    assert _expand_timer(tree).interval() == first_update
    assert tree.autoExpandBlinkCount() == count


def test_blink_tracks_elapsed_time_and_only_changes_the_frame(
    tree: _Tree, monkeypatch: pytest.MonkeyPatch
) -> None:
    """同じ枠での移動や通知の遅れがあっても展開時刻と移動先を維持する。"""
    first, closed = tree.topLevelItem(0), tree.topLevelItem(3)
    rect = tree.visualItemRect(closed)
    viewport = tree.viewport()
    tree.setAutoExpandDelay(600)
    tree.setAutoExpandBlinkCount(2)
    _start(tree, first, rect.center())
    frame = viewport.grab(rect).toImage()
    timer = _expand_timer(tree)
    elapsed = 0

    def elapsed_ms(clock: qt.QtCore.QElapsedTimer) -> int:
        """通知時刻をずらして、次の待ち時間が補正されることを確認する。"""
        return elapsed

    monkeypatch.setattr(qt.QtCore.QElapsedTimer, "elapsed", elapsed_ms)
    for elapsed, visible, timeout in (
        (200, False, 100),
        (300, True, 100),
        (425, False, 75),
        (500, True, 100),
    ):
        timer.timeout.emit()
        _mouse(tree, qt.QEvent.Type.MouseMove, rect.center() + qt.QPoint(2, 0))
        assert timer.interval() == timeout
        assert (viewport.grab(rect).toImage() == frame) == visible
        assert viewport.cursor().shape() == qt.Qt.CursorShape.ClosedHandCursor
        assert not closed.isExpanded() and len(tree.checks) == 1

    elapsed = 600
    timer.timeout.emit()
    assert closed.isExpanded() and not timer.isActive()
    assert viewport.grab(rect).toImage() == frame


@pytest.mark.parametrize("action", ["drop", "cancel", "retarget"])
def test_blink_does_not_block_or_outlive_a_drag(
    tree: _Tree, action: str
) -> None:
    """枠が消えている間も移動でき、次の候補や中止後に点滅を残さない。"""
    first, empty, opened, closed = (tree.topLevelItem(i) for i in range(4))
    tree.setAutoExpandDelay(400)
    tree.setAutoExpandBlinkCount(2)
    dest = tree.visualItemRect(closed).center()
    _start(tree, first, dest)
    timer = _expand_timer(tree)
    assert timer.interval() == 100
    if action == "cancel":
        tree.cancel_reorder()
    elif action == "retarget":
        # 空グループと展開済みの枝は、枠だけを描いて待機しない
        for item in (empty, opened):
            rect = tree.visualItemRect(item)
            baseline = tree.viewport().grab(rect).toImage()
            _mouse(tree, qt.QEvent.Type.MouseMove, rect.center())
            assert not timer.isActive()
            assert tree.viewport().grab(rect).toImage() != baseline
        dest = tree.visualItemRect(opened).center()
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert not timer.isActive() and not closed.isExpanded()
    if action == "cancel":
        assert not tree.moves
    else:
        parent = closed if action == "drop" else opened
        assert tree.moves == [TreeReorderRequest((first,), parent, 2)]


@pytest.mark.parametrize("cancel", [False, True])
def test_restore_auto_expansion_before_and_after_notification(
    tree: _Tree, cancel: bool
) -> None:
    """通知前に経路外の枝を戻し、確認を取り消した場合は経路の枝も閉じる。"""
    first, opened, closed = (tree.topLevelItem(i) for i in (0, 2, 3))
    nested = closed.child(1)
    other = qt.QTreeWidgetItem(tree, ["other"])
    qt.QTreeWidgetItem(other, ["unrelated"])
    tree.setAutoExpandDelay(0)
    during: list[tuple[bool, bool, bool]] = []

    def on_drop(request: TreeReorderRequest) -> None:
        """利用側で移動先と途中のグループを確認してから実行または中止する。"""
        during.append(
            (other.isExpanded(), closed.isExpanded(), nested.isExpanded())
        )
        if cancel:
            tree.cancel_reorder()

    tree.reorder_requested.connect(on_drop)
    _start(tree, first, tree.visualItemRect(other).center())
    qt.QApplication.processEvents()
    assert other.isExpanded()
    for branch in (closed, nested):
        dest = tree.visualItemRect(branch).center()
        _mouse(tree, qt.QEvent.Type.MouseMove, dest)
        qt.QApplication.processEvents()
        assert branch.isExpanded()

    # 開いたばかりの子グループ内の先頭を指定する
    dest = tree.visualItemRect(nested.child(0)).topLeft() + qt.QPoint(10, 1)
    _mouse(tree, qt.QEvent.Type.MouseMove, dest)
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert tree.moves == [TreeReorderRequest((first,), nested, 0)]
    assert during == [(False, True, True)]
    assert opened.isExpanded() and not other.isExpanded()
    assert closed.isExpanded() == nested.isExpanded() == (not cancel)
    assert tree.currentItem() is first and first.isSelected()


@pytest.mark.parametrize("timing", ["collapse", "notify"])
def test_rebuild_while_restoring_or_notifying(
    tree: _Tree, timing: str
) -> None:
    """復元中の構成変更では通知せず、通知後は利用側の再構築を妨げない。"""
    first, opened, closed = (tree.topLevelItem(i) for i in (0, 2, 3))
    tree.setAutoExpandDelay(0)
    _start(tree, first, tree.visualItemRect(closed).center())
    qt.QApplication.processEvents()
    assert closed.isExpanded()

    def rebuild() -> None:
        """移動先を含む全ての行を入れ替える。"""
        tree.clear()
        qt.QTreeWidgetItem(tree, ["new"])

    if timing == "collapse":
        tree.itemCollapsed.connect(rebuild)
    else:
        tree.reorder_requested.connect(rebuild)
    dest = tree.visualItemRect(opened).center()
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert tree.topLevelItemCount() == 1
    assert tree.topLevelItem(0).text(0) == "new"
    assert len(tree.moves) == int(timing == "notify")


@pytest.mark.parametrize("end", ["outside", "invalid", "escape", "clear"])
def test_aborted_drag_closes_temporary_branch(tree: _Tree, end: str) -> None:
    """一時展開中に中断しても元の開閉を復元し、古い行を通知しない。"""
    first, closed = tree.topLevelItem(0), tree.topLevelItem(3)
    tree.setAutoExpandDelay(0)
    dest = tree.visualItemRect(closed).center()
    _start(tree, first, dest)
    qt.QApplication.processEvents()
    assert closed.isExpanded()
    if end == "outside":
        dest = qt.QPoint(-1, 20)
    elif end == "invalid":
        dest = tree.visualItemRect(first).center()
    elif end == "escape":
        event = qt.QtGui.QKeyEvent(
            qt.QEvent.Type.KeyPress,
            qt.Qt.Key.Key_Escape,
            qt.Qt.KeyboardModifier.NoModifier,
        )
        qt.QApplication.sendEvent(tree, event)
    else:
        tree.clear()
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    assert not tree.moves
    if end != "clear":
        assert not closed.isExpanded() and tree.topLevelItem(2).isExpanded()


@pytest.mark.parametrize("end", ["drop", "cancel", "reject", "disabled"])
def test_scroll_retargets_and_restores_on_cancel(
    tree: _Tree, end: str
) -> None:
    """上下端で送り、現在の行へ移動するか、取消で元のスクロール位置へ戻す。"""
    for i in range(70):
        qt.QTreeWidgetItem(tree, [f"item{i}"])
    source = tree.topLevelItem(35)
    tree.scrollToItem(source, qt.QAbstractItemView.ScrollHint.PositionAtCenter)
    qt.QApplication.processEvents()
    scroll = tree.verticalScrollBar()
    start = scroll.value()
    tree.setAutoScroll(end != "disabled")
    dest = qt.QPoint(40, tree.viewport().height() - 2)
    _start(tree, source, dest)
    _wait(175)
    if end == "disabled":
        assert scroll.value() == start
        tree.cancel_reorder()
        return
    assert scroll.value() > start

    if end == "cancel":
        previous = scroll.value()
        _mouse(tree, qt.QEvent.Type.MouseMove, qt.QPoint(40, 1))
        _wait(100)
        assert scroll.value() < previous
        tree.cancel_reorder()
    elif end == "reject":
        tree.reorder_requested.connect(tree.cancel_reorder)
    candidate = tree.checks[-1]
    _mouse(tree, qt.QEvent.Type.MouseButtonRelease, dest)
    stopped = scroll.value()
    _wait(110)
    assert scroll.value() == stopped
    if end == "drop":
        assert stopped > start
        assert tree.moves == [candidate] and candidate != tree.checks[0]
    else:
        assert stopped == start
        assert len(tree.moves) == int(end == "reject")
