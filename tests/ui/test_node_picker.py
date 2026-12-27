# coding: utf-8
"""ノードの確定、実体の追跡、次の選択を待つ間の通知を検証する。"""

from collections.abc import Callable, Iterator
from typing import cast

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya.ui import NodePicker
from bd_util.ui import qt

_scene = cast(Callable[..., str], cmds.file)
_KEY = qt.Qt.Key


def _flush() -> None:
    """保留中の表示更新と削除を処理する。"""
    for _ in range(2):
        qt.QApplication.processEvents()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)


def _key(widget: qt.QWidget, key: qt.Qt.Key) -> None:
    """キー操作をアプリケーションのイベントフィルター経由で送る。"""
    for kind in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
        event = qt.QtGui.QKeyEvent(
            kind, key, qt.Qt.KeyboardModifier.NoModifier
        )
        qt.QApplication.sendEvent(widget, event)
    _flush()


@pytest.fixture
def picker(maya_standalone: None) -> Iterator[NodePicker]:
    """型を限定した欄を表示し、監視を終了してからシーンを切り替える。"""
    _scene(new=True, force=True)
    for name in ("arm", "hand"):
        cmds.createNode("transform", name=name, skipSelect=True)
    widget = NodePicker(allow_pick_next=True, node_types=("transform",))
    try:
        widget.show()
        _flush()
        yield widget
    finally:
        if qt.isValid(widget):
            widget.dispose()
            widget.deleteLater()
        _flush()
        _scene(new=True, force=True)


def test_resolver_checks_candidate_before_replacing(
    picker: NodePicker,
) -> None:
    """変換後のノードだけを追跡し、失敗時は元の監視と表示を保つ。"""
    cmds.createNode("transform", name="child", parent="arm", skipSelect=True)

    def child(node: om.MObject) -> om.MObject:
        """子が1つだけあればその実体を返す。"""
        parent = om.MFnDagNode(node)
        if parent.childCount() != 1:
            raise ValueError("子が1つある親を指定してください")
        return cast(om.MObject, parent.child(0))

    field = NodePicker(picker, node_resolver=child)
    changes: list[str] = []
    commits: list[str] = []
    errors: list[str] = []
    field.changed.connect(lambda: changes.append(field.node_name))
    field.committed.connect(lambda: commits.append(field.node_name))
    field.rejected.connect(errors.append)
    field.set_node("arm")
    assert changes == ["child"] and not commits
    with pytest.raises(ValueError, match="子が1つ"):
        field.set_node("hand")
    assert not errors and field.node_name == "child"

    # 名前解決と変換の失敗をそれぞれ試し、改名の通知先を確かめる
    for name in ("missing", "hand"):
        field.line_edit.setText(name)
        field.line_edit.editingFinished.emit()
        assert field.line_edit.text() == "child"
    assert len(errors) == 2 and not commits and changes == ["child"]
    cmds.rename("child", "newChild")
    _flush()
    assert changes == ["child", "newChild"]
    field.line_edit.clear()
    field.line_edit.editingFinished.emit()
    assert commits == [""] and field.node is None


def test_text_commits_once_and_escape_discards_draft(
    picker: NodePicker,
) -> None:
    """確定操作だけを通知し、表示用の指定と入力中の変更で通知しない。"""
    names: list[str] = []
    picker.committed.connect(lambda: names.append(picker.node_name))
    cmds.flushUndo()
    picker.set_node("arm")
    line = picker.line_edit
    line.setFocus()
    line.selectAll()
    line.insert("hand")
    assert not names and picker.node_name == "arm"
    _key(line, _KEY.Key_Escape)
    assert not names and line.text() == "arm"

    # Enter直後にフォーカスを移動しても、同じ確定を繰り返さない
    line.setFocus()
    line.selectAll()
    line.insert("hand")
    _key(line, _KEY.Key_Return)
    line.clearFocus()
    _flush()
    assert names == ["hand"]
    line.setFocus()
    line.selectAll()
    line.insert("arm")
    line.clearFocus()
    _flush()
    assert names == ["hand", "arm"]
    line.setFocus()
    line.selectAll()
    _key(line, _KEY.Key_Backspace)
    _key(line, _KEY.Key_Return)
    assert names == ["hand", "arm", ""]
    assert picker.node is None and not picker.error
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize("name", ("missing", "arm.tx", "ar*", "joint1"))
def test_rejected_input_keeps_text_and_reason(
    picker: NodePicker, name: str
) -> None:
    """存在しない名前、属性、パターン、許可外の型をノードに解決しない。"""
    cmds.createNode("joint", name="joint1", skipSelect=True)
    names: list[str] = []
    picker.committed.connect(lambda: names.append(picker.node_name))
    line = picker.line_edit
    line.insert(name)
    _key(line, _KEY.Key_Return)
    assert names == [name] and line.text() == name
    assert picker.node is None and picker.error
    assert picker.error in line.toolTip()
    color = line.palette().color(qt.QtGui.QPalette.ColorRole.Text)
    assert color.red() > max(color.green(), color.blue())
    picker.set_node(None)
    assert not picker.error and not line.text() and names == [name]


def test_selection_and_duplicate_paths(picker: NodePicker) -> None:
    """選択末尾を取得し、同名のときだけ親で区別する。空の選択は無視する。"""
    cmds.namespace(addNamespace="Rig")
    cmds.createNode("transform", name="Rig:driver", parent="arm")
    picker.button.click()
    assert picker.node_name == "Rig:driver"
    node = picker.node
    assert node is not None
    cmds.createNode("transform", name="Rig:driver", parent="hand")
    picker.set_node("Rig:driver")
    assert picker.node is None and picker.error
    picker.set_node(node)
    assert picker.node_name.endswith("arm|Rig:driver") and not picker.error
    names: list[str] = []
    picker.committed.connect(lambda: names.append(picker.node_name))
    cmds.select("arm", "|hand|Rig:driver", replace=True)
    picker.button.click()
    assert picker.node_name.endswith("hand|Rig:driver")
    assert picker.node is not None and picker.node != node
    cmds.select(clear=True)
    picker.button.click()
    assert names == [picker.node_name]


def test_missing_source_keeps_name_without_resolving(
    picker: NodePicker,
) -> None:
    """失われた接続元と同じ名前のノードが存在しても、明示指定まで解決しない。"""
    name = cmds.createNode("transform", name="newDriver")
    picker.set_node(name)
    commits: list[str] = []
    picker.committed.connect(lambda: commits.append(picker.node_name))
    picker.set_missing(name, "元の接続元がありません")
    assert picker.node_name == name and picker.node is None
    assert (
        picker.error == picker.line_edit.toolTip() == "元の接続元がありません"
    )
    picker.set_node(name)
    assert picker.node is not None and not picker.error
    assert not commits


def test_tracking_follows_identity_through_undo(picker: NodePicker) -> None:
    """消失したノードを同名の別実体に置き換えず、Undoで元の実体に戻す。"""
    names: list[str] = []
    picker.committed.connect(lambda: names.append(picker.node_name))
    picker.set_node("arm")
    original = picker.node
    cmds.rename("arm", "elbow")
    _flush()
    assert picker.line_edit.text() == "elbow" and picker.node == original
    cmds.delete("elbow")
    _flush()
    assert picker.error and picker.node is None
    cmds.createNode("transform", name="elbow")
    _flush()
    assert picker.line_edit.text() == "elbow"
    assert picker.error and picker.node is None
    cmds.undo()
    cmds.undo()
    _flush()
    assert picker.node == original and not picker.error and not names


def test_relative_namespace_and_duplicate_path(picker: NodePicker) -> None:
    """相対名前空間の設定を変えず、表示した短名・DAGパスは再入力できる。"""
    cmds.namespace(addNamespace="Rig")
    for parent in ("arm", "hand"):
        cmds.createNode(
            "transform", name="Rig:driver", parent=parent, skipSelect=True
        )
    cmds.createNode("transform", name="Rig:arm", skipSelect=True)
    cmds.namespace(setNamespace=":Rig")
    cmds.namespace(relativeNames=True)
    try:
        picker.set_node("arm")
        assert picker.node is not None and picker.node_name == "arm"
        root = picker.node
        picker.set_node("Rig:arm")
        assert picker.node is not None and picker.node != root
        assert picker.node_name == "Rig:arm"
        picker.set_node("Rig:driver")
        assert picker.node is None and picker.error
        picker.set_node("arm|Rig:driver")
        assert picker.node is not None
        expected = picker.node
        full_name = picker.node_name
        assert full_name == "|arm|Rig:driver"
        picker.set_node(None)
        picker.set_node(full_name)
        assert picker.node == expected
        assert cmds.namespace(query=True, relativeNames=True)
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(setNamespace=":")


def test_renamed_parent_and_unfinished_input(picker: NodePicker) -> None:
    """親の改名や同名ノードの増減は追跡し、入力中の文字は上書きしない。"""
    for parent in ("arm", "hand"):
        cmds.createNode("transform", name="child", parent=parent)
    picker.set_node("|arm|child")
    assert picker.node is not None
    line = picker.line_edit
    line.selectAll()
    line.insert("draft")
    cmds.rename("arm", "leg")
    _flush()
    assert line.text() == "draft" and picker.node_name == "|leg|child"
    _key(line, _KEY.Key_Escape)
    assert line.text() == "|leg|child"
    cmds.delete("|hand|child")
    _flush()
    assert line.text() == "child"


def test_single_drop_is_independent_of_selection(picker: NodePicker) -> None:
    """ドラッグの通過や複数名では確定せず、単一のドロップだけを通知する。"""
    names: list[str] = []
    picker.committed.connect(lambda: names.append(picker.node_name))
    cmds.select("arm", replace=True)
    data = qt.QtCore.QMimeData()
    action = qt.Qt.DropAction.CopyAction
    button = qt.Qt.MouseButton.MiddleButton
    modifier = qt.Qt.KeyboardModifier.NoModifier
    for text in ("", "arm\nhand", "arm hand", "file:///tmp/hand", "hand"):
        data.setText(text)
        enter = qt.QtGui.QDragEnterEvent(
            qt.QPoint(2, 2), action, data, button, modifier
        )
        qt.QApplication.sendEvent(picker, enter)
        assert enter.isAccepted() == (text == "hand")
        assert not names
    drop = qt.QtGui.QDropEvent(
        qt.QtCore.QPointF(2, 2), action, data, button, modifier
    )
    qt.QApplication.sendEvent(picker, drop)
    assert drop.isAccepted() and names == ["hand"]
    assert picker.node is not None and cmds.ls(selection=True) == ["arm"]


def test_wait_is_optional_and_exclusive(picker: NodePicker) -> None:
    """待機は明示的に有効にした1欄だけとし、確定通知の後に解除する。"""
    disabled = NodePicker(picker)
    disabled.start_pick()
    assert not disabled.is_picking
    other = NodePicker(picker, allow_pick_next=True)
    order: list[bool] = []
    other.picking_changed.connect(order.append)
    other.committed.connect(lambda: order.append(other.is_picking))
    picker.start_pick()
    other.start_pick()
    assert not picker.is_picking and other.is_picking
    cmds.select("hand", replace=True)
    _flush()
    assert order == [True, True, False]
    assert picker.node is None and other.node_name == "hand"

    # キューに残る変更も、次の選択を待つ間に終えた操作として破棄する
    other.start_pick()
    cmds.select("arm", replace=True)
    other.button.click()
    _flush()
    assert not other.is_picking and other.node_name == "hand"


def test_non_dag_and_new_scene(picker: NodePicker) -> None:
    """型を限定しない欄では DG ノードを指定でき、新規シーンで待機を終える。"""
    field = NodePicker(picker, allow_pick_next=True)
    field.set_node(cmds.createNode("multiplyDivide", name="driver"))
    assert field.node is not None and field.node_name == "driver"
    cmds.rename("driver", "driver2")
    _flush()
    assert field.node_name == "driver2" and not field.error
    field.start_pick()
    _scene(new=True, force=True)
    _flush()
    assert not field.is_picking and field.node is None
    assert field.error and field.node_name == "driver2"


def test_pick_next_then_cancel_and_destroy(picker: NodePicker) -> None:
    """次の選択だけを確定し、取消・非表示・破棄後の選択は取り込まない。"""
    names: list[str] = []
    states: list[bool] = []
    picker.committed.connect(lambda: names.append(picker.node_name))
    picker.picking_changed.connect(states.append)
    picker.start_pick()
    assert picker.is_picking and states == [True]
    cmds.select("arm", replace=True)
    _flush()
    assert names == ["arm"] and states == [True, False]
    assert not picker.is_picking

    # 入力欄以外にフォーカスがあるときのEscでも解除する
    picker.start_pick()
    _key(picker.window(), _KEY.Key_Escape)
    assert not picker.is_picking
    picker.start_pick()
    picker.cancel_pick()
    picker.start_pick()
    picker.hide()
    _flush()
    assert not picker.is_picking and states == [True, False] * 4
    picker.show()
    picker.start_pick()
    picker.deleteLater()
    _flush()
    assert not qt.isValid(picker)
    cmds.select("hand", replace=True)
    _flush()
    assert names == ["arm"]
