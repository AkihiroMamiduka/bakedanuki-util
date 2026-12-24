# coding: utf-8
"""接続元の属性と論理インデックスの表示、選択、確定を検証する。"""

from collections.abc import Callable, Iterator
from typing import cast

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya.ui import AttributePicker, NodePicker
from bd_util.ui import qt

_scene = cast(Callable[..., str], cmds.file)
_KEY = qt.Qt.Key


def _plug(path: str) -> om.MPlug:
    """シーン上の属性を比較用のプラグに解決する。"""
    return cast(om.MPlug, om.MSelectionList().add(path).getPlug(0))


def _key(widget: qt.QWidget, key: qt.Qt.Key) -> None:
    """キーを押して離し、保留中の表示更新を処理する。"""
    for kind in (qt.QEvent.Type.KeyPress, qt.QEvent.Type.KeyRelease):
        event = qt.QtGui.QKeyEvent(
            kind, key, qt.Qt.KeyboardModifier.NoModifier
        )
        qt.QApplication.sendEvent(widget, event)
    qt.QApplication.processEvents()


@pytest.fixture
def picker(maya_standalone: None) -> Iterator[AttributePicker]:
    """接続先を指定した欄を表示し、破棄してからシーンを切り替える。"""
    _scene(new=True, force=True)
    for name in ("driver", "target"):
        cmds.createNode("transform", name=name, skipSelect=True)
    widget = AttributePicker(destination="target.scaleX")
    try:
        widget.show()
        widget.activateWindow()
        qt.QApplication.processEvents()
        yield widget
    finally:
        if qt.isValid(widget):
            widget.dispose()
            widget.deleteLater()
        qt.QApplication.sendPostedEvents(None, qt.QEvent.Type.DeferredDelete)
        _scene(new=True, force=True)


def test_scalar_candidates_and_node_changes(picker: AttributePicker) -> None:
    """数値候補の順序を確認し、別ノードの互換属性にだけ選択を引き継ぐ。"""
    combo = picker.combo_box
    assert not combo.isEnabled() and picker.source is None
    picker.set_node("driver")
    assert combo.isEnabled() and combo.currentIndex() == 0
    assert combo.itemText(0) == "" and picker.attribute_name == ""
    assert 0 < combo.findText("scaleX") < combo.findText("rotateX")
    assert combo.findText("translateX") > 0
    for name in ("visibility", "rotateOrder", "worldMatrix", "scale"):
        assert combo.findText(name) == -1

    picker.set_attribute("scaleX")
    assert picker.source == _plug("driver.scaleX")
    assert picker.logical_index is None
    assert not picker.index_spin_box.isVisible()
    cmds.createNode("transform", name="other", skipSelect=True)
    other = _plug("other.scaleX")
    picker.set_node(other.node())
    assert picker.source == other and picker.attribute_path == "scaleX"

    # 同名属性がない場合は先頭の空欄へ戻す
    cmds.createNode("multiplyDivide", name="math", skipSelect=True)
    picker.set_node("math")
    assert combo.currentIndex() == 0 and picker.source is None
    picker.set_node(None)
    assert not combo.isEnabled() and picker.attribute_path == ""


def test_search_and_blank_commit(picker: AttributePicker) -> None:
    """検索中は確定値を保ち、属性と空欄の選択をそれぞれ一度だけ通知する。"""
    committed: list[str] = []
    changed: list[str] = []
    picker.committed.connect(lambda: committed.append(picker.attribute_path))
    cmds.flushUndo()
    picker.set_node("driver")
    picker.set_attribute("scaleX")
    picker.changed.connect(lambda: changed.append(picker.attribute_path))
    combo = picker.combo_box
    combo.showPopup()
    combo.search_edit.insert("scaleY")
    assert combo.results_view.currentIndex().data() == "scaleY"
    assert picker.attribute_name == "scaleX" and not committed and not changed
    _key(combo.search_edit, _KEY.Key_Return)
    assert committed == changed == ["scaleY"]
    assert picker.source == _plug("driver.scaleY")
    assert not _plug("target.scaleX").isDestination

    # 検索結果の一覧から先頭の空欄を選択して確定する
    combo.showPopup()
    view = combo.results_view
    view.setCurrentIndex(view.model().index(0, 0))
    _key(combo.search_edit, _KEY.Key_Return)
    assert committed == changed == ["scaleY", ""]
    assert picker.source is None and picker.attribute_name == ""
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_rotate_order_auto_selection(picker: AttributePicker) -> None:
    """回転順序だけを自動選択し、表示の同期や解除では確定を通知しない。"""
    committed: list[str] = []
    picker.committed.connect(lambda: committed.append(picker.attribute_path))
    picker.set_destination(_plug("target.rotateOrder"))
    picker.set_node("driver")
    assert picker.source == _plug("driver.rotateOrder")
    assert picker.combo_box.currentText() == "rotateOrder"
    assert picker.combo_box.findText("scaleX") == -1
    picker.set_attribute(None)
    assert picker.source is None and picker.combo_box.currentIndex() == 0
    assert not committed


def test_node_picker_and_unit_conversion(picker: AttributePicker) -> None:
    """ノード欄から実体を渡すと、単位変換を越えて接続元を表示する。"""
    cmds.connectAttr("driver.rotateX", "target.scaleX")
    node_picker = NodePicker(picker)
    node_picker.changed.connect(lambda: picker.set_node(node_picker.node))
    node_picker.set_node("driver")
    assert picker.source == _plug("driver.rotateX")
    assert picker.attribute_name == "rotateX"
    node_picker.set_node("missing")
    assert not picker.combo_box.isEnabled() and picker.source is None
    assert _plug("target.scaleX").source() == _plug("driver.rotateX")


def test_distinct_paths_and_unallocated_index(picker: AttributePicker) -> None:
    """重複する末端名を区別し、未使用の番号を照会しても要素を作らない。"""
    node = cmds.createNode("hierarchyTestNode4")
    picker.set_node(node)
    for path in (".envelope", "kitA.envelope", "kitB.envelope"):
        picker.set_attribute(path)
        source = picker.source
        assert source is not None
        assert om.MFnAttribute(source.attribute()).pathName() == path

    cmds.addAttr(
        "driver", longName="weights", attributeType="double", multi=True
    )
    cmds.flushUndo()
    picker.set_node("driver")
    picker.set_attribute("weights", index=42)
    source = picker.source
    assert source is not None and source.logicalIndex() == 42
    assert not cmds.getAttr("driver.weights", multiIndices=True)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_matrix_index_display(picker: AttributePicker) -> None:
    """Multi の初期値と指定値を区別し、通常属性では整数欄を隠す。"""
    picker.set_destination("target.offsetParentMatrix")
    picker.set_node("driver")
    assert picker.combo_box.findText("scaleX") == -1
    picker.set_attribute("worldMatrix")
    spin = picker.index_spin_box
    assert spin.isVisible() and spin.minimum() == 0
    assert spin.value() == picker.logical_index == 0
    assert picker.attribute_path == "worldMatrix[0]"
    picker.set_attribute("worldMatrix", index=3)
    assert spin.value() == 3 and picker.attribute_name == "worldMatrix"
    assert picker.source == _plug("driver.worldMatrix[3]")
    picker.set_attribute("matrix")
    assert not spin.isVisible() and picker.logical_index is None
    assert picker.attribute_path == "matrix"
    assert not _plug("target.offsetParentMatrix").isDestination


def test_existing_index_and_user_edit(picker: AttributePicker) -> None:
    """既存接続の論理インデックスを表示し、編集をシーンへ書き戻さない。"""
    destination = "target.offsetParentMatrix"
    # worldMatrix の実在しないインスタンス番号では接続できないため、
    # 任意の論理番号を使える行列配列を用意する
    cmds.addAttr("driver", longName="matrices", dataType="matrix", multi=True)
    cmds.connectAttr("driver.matrices[3]", destination)
    cmds.flushUndo()
    committed: list[str] = []
    picker.committed.connect(lambda: committed.append(picker.attribute_path))
    picker.set_destination(destination)
    picker.set_node("driver")
    spin = picker.index_spin_box
    assert spin.value() == picker.logical_index == 3
    assert picker.attribute_path == "matrices[3]" and not committed

    spin.setFocus()
    _key(spin, _KEY.Key_Up)
    _key(spin, _KEY.Key_Return)
    assert committed == ["matrices[4]"]
    assert cmds.isConnected("driver.matrices[3]", destination)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_complex_array_is_read_only(picker: AttributePicker) -> None:
    """複合配列の子への既存接続は、再照会後も保護して実際のパスを示す。"""
    cmds.addAttr(
        "driver", longName="vectors", attributeType="double3", multi=True
    )
    for suffix in "XYZ":
        cmds.addAttr(
            "driver",
            longName=f"vec{suffix}",
            attributeType="double",
            parent="vectors",
        )
    source = "driver.vectors[2].vecX"
    cmds.connectAttr(source, "target.scaleX")
    picker.set_node("driver")
    picker.refresh()
    assert not picker.combo_box.isEnabled()
    assert picker.unavailable_path == "vectors[2].vecX"
    assert picker.combo_box.placeholderText() == picker.unavailable_path
    assert picker.source is None
    with pytest.raises(ValueError):
        picker.set_attribute("scaleX")
    assert cmds.isConnected(source, "target.scaleX")
    picker.set_node(None)
    assert not picker.unavailable_path


def test_attribute_lifetime(picker: AttributePicker) -> None:
    """追加と改名に追従し、削除と取り消しでは同じ実体の選択を復帰する。"""
    picker.set_node("driver")
    cmds.addAttr("driver", longName="gain", attributeType="double")
    qt.QApplication.processEvents()
    picker.set_attribute("gain")
    cmds.renameAttr("driver.gain", "factor")
    qt.QApplication.processEvents()
    assert picker.attribute_name == "factor"
    assert picker.source == _plug("driver.factor")
    cmds.delete("driver")
    qt.QApplication.processEvents()
    assert not picker.combo_box.isEnabled() and picker.source is None
    cmds.undo()
    qt.QApplication.processEvents()
    assert picker.source == _plug("driver.factor")
    cmds.deleteAttr("driver.factor")
    cmds.addAttr("driver", longName="factor", attributeType="double")
    qt.QApplication.processEvents()
    assert not picker.attribute_name and picker.source is None


def test_index_validation_and_cleanup(picker: AttributePicker) -> None:
    """番号の範囲と配列かどうかを検査し、保留中の更新も破棄できる。"""
    picker.set_node("driver")
    with pytest.raises(ValueError):
        picker.set_attribute("scaleX", index=1)
    picker.set_destination("target.offsetParentMatrix")
    for index in (-1, 2**31):
        with pytest.raises(ValueError):
            picker.set_attribute("worldMatrix", index=index)
    cmds.delete("target")
    picker.dispose()
    qt.QApplication.processEvents()
    assert not picker.isEnabled()
