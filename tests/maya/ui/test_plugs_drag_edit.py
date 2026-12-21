# coding: utf-8
"""属性ごとのドラッグ仮反映・取消・確定と正負反転を検証する。"""

from math import radians

import pytest
from maya import cmds

from bd_util.maya.ui import (
    MayaBoolPlugsBinding,
    MayaEnumPlugsBinding,
    MayaFloatPlugsBinding,
    MayaIntPlugsBinding,
    MayaPlugsDragEdit,
    can_negate_plugs_values,
    negate_plugs_values,
    resolve_bool_plug,
    resolve_enum_plug,
    resolve_float_plug,
    resolve_int_plug,
)
from bd_util.ui import qt


def flush():
    """入力と破棄の遅延通知を処理する。"""
    for _ in range(3):
        qt.QApplication.processEvents()
        qt.QtCore.QCoreApplication.sendPostedEvents(
            None, qt.QEvent.Type.DeferredDelete
        )


@pytest.fixture
def scene(new_scene):
    """二つの編集対象と所有者を作成し、UndoとAuto Keyを復元する。"""
    auto = cmds.autoKeyframe(q=True, state=True)
    undo = cmds.undoInfo(q=True, state=True)
    cmds.undoInfo(state=True)
    cmds.autoKeyframe(state=False)
    owner = qt.QObject()
    nodes = [cmds.createNode("transform") for _ in range(2)]
    yield nodes, owner
    owner.deleteLater()
    flush()
    cmds.autoKeyframe(state=auto)
    cmds.undoInfo(state=undo)


def _float(nodes, owner, attr="tx"):
    """通常キー・レイヤー・SDKも入力できる小数行を作る。"""
    return MayaFloatPlugsBinding(
        [resolve_float_plug(node, attr) for node in nodes],
        parent=owner,
        edit_connected=True,
        track_input_state=True,
    )


def _values(nodes, attr):
    """各ノードの表示単位の実値を返す。"""
    return [cmds.getAttr(f"{node}.{attr}") for node in nodes]


@pytest.mark.parametrize("kind", ["time", "layer", "sdk"])
@pytest.mark.parametrize("auto", [False, True])
@pytest.mark.parametrize("operation", ["factor", "deltas"])
def test_connected_drag_preview_cancel_and_commit(
    scene, kind, auto, operation
):
    """仮反映でキーを追加せず、確定時は通常の値入力と同じAuto Key設定を使う。"""
    nodes, owner = scene
    plug = nodes[0] + ".tx"
    driver = cmds.createNode("transform") + ".ty"
    if kind == "sdk":
        for value in (0, 10):
            cmds.setDrivenKeyframe(
                plug, currentDriver=driver, driverValue=value, value=value
            )
        cmds.setAttr(driver, 10)
    else:
        cmds.setKeyframe(plug, time=1, value=2)
        cmds.setKeyframe(plug, time=10, value=8)
        if kind == "layer":
            layer = cmds.animLayer("drag", attribute=plug)
            cmds.animLayer(layer, edit=True, selected=True, preferred=True)
            cmds.setKeyframe(plug, animLayer=layer, time=1, value=1)
            cmds.setKeyframe(plug, animLayer=layer, time=10, value=3)
        cmds.currentTime(5)

    cmds.setAttr(nodes[1] + ".tx", 3)
    binding = _float(nodes, owner)
    original = cmds.getAttr(plug)
    final = original * 2 if operation == "factor" else original + 3
    curve = cmds.keyframe(plug, q=True, valueChange=True)
    cmds.autoKeyframe(state=auto)
    cmds.flushUndo()
    for finish in ("escape", "return", "commit"):
        edit = MayaPlugsDragEdit([binding])
        for factor, delta in ((1.5, 1.5), (2.0, 3.0)):
            if operation == "factor":
                edit.preview_factor(factor)
                expected = original * factor
            else:
                edit.preview_deltas((delta,))
                expected = original + delta
            flush()
            assert binding.value == pytest.approx(expected)
            assert cmds.keyframe(plug, q=True, valueChange=True) == curve
            assert cmds.autoKeyframe(q=True, state=True) == auto
            assert cmds.undoInfo(q=True, undoQueueEmpty=True)
        if finish == "commit":
            assert edit.commit()
            break
        if finish == "return":
            if operation == "factor":
                edit.preview_factor(1.0)
            else:
                edit.preview_deltas((0,))
            assert not edit.commit()
        else:
            edit.cancel()
        assert _values(nodes, "tx") == pytest.approx([original, 3])
        assert cmds.undoInfo(q=True, undoQueueEmpty=True)
    flush()
    assert _values(nodes, "tx") == pytest.approx([final, 6])
    cmds.undo()
    flush()
    assert _values(nodes, "tx") == pytest.approx([original, 3])
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)
    cmds.redo()
    flush()
    assert _values(nodes, "tx") == pytest.approx([final, 6])
    if kind == "sdk":
        cmds.setAttr(driver, 0)
        cmds.setAttr(driver, 10)
    else:
        cmds.currentTime(6)
        cmds.currentTime(5)
    keyed = auto and kind != "sdk"
    assert cmds.getAttr(plug) == pytest.approx(final if keyed else original)


def test_time_change_preserves_new_evaluation_and_restores_other_values(scene):
    """時刻の変更で通常属性だけを復元し、新しい時刻の評価値に触れない。"""
    nodes, owner = scene
    plug = nodes[0] + ".tx"
    cmds.setKeyframe(plug, time=1, value=2)
    cmds.setKeyframe(plug, time=10, value=8)
    cmds.currentTime(1)
    cmds.autoKeyframe(state=True)
    cmds.flushUndo()
    edit = MayaPlugsDragEdit([_float(nodes, owner)], steps=[2.0])
    edit.preview_steps(3)
    assert _values(nodes, "tx") == [8, 6]
    cmds.currentTime(10)
    with pytest.raises(RuntimeError):
        edit.commit()
    assert _values(nodes, "tx") == [8, 0]
    assert cmds.keyframe(plug, q=True, valueChange=True) == [2, 8]
    assert cmds.autoKeyframe(q=True, state=True)


@pytest.mark.parametrize("operation", ["steps", "deltas", "factor", "negate"])
def test_mixed_numbers_use_each_limit_and_common_ratio(scene, operation):
    """加減は個別上限、乗算は負値も含めた共通倍率、正負反転は対象別に判定する。"""
    nodes, owner = scene
    for index, node in enumerate(nodes):
        cmds.addAttr(
            node,
            longName="num",
            attributeType="short",
            minValue=-9,
            maxValue=10,
        )
        cmds.setAttr(node + ".num", (-5, 10)[index])
        cmds.setAttr(node + ".tx", (-3, 7)[index])
    integer = MayaIntPlugsBinding(
        [resolve_int_plug(node, "num") for node in nodes], parent=owner
    )
    bindings = [_float(nodes, owner), integer]
    cmds.flushUndo()
    if operation == "negate":
        assert can_negate_plugs_values(bindings)
        assert negate_plugs_values(bindings)
        final = ([3, -7], [5, 10])
    else:
        edit = MayaPlugsDragEdit(bindings, steps=(0.25, 2))
        if operation == "factor":
            assert edit.maximum == 1
            assert edit.preview_factor(2) == 1
            assert edit.preview_factor(0.5) == 0.5
            final = ([-1.5, 3.5], [-3, 5])
        elif operation == "deltas":
            edit.preview_deltas((0.125, -20))
            assert _values(nodes, "num") == [-9, -9]
            edit.preview_deltas((-0.5, 5))
            final = ([-3.5, 6.5], [0, 10])
        else:
            edit.preview_steps(-10)
            assert _values(nodes, "num") == [-9, -9]
            edit.preview_steps(3)
            final = ([-2.25, 7.75], [1, 10])
        assert cmds.undoInfo(q=True, undoQueueEmpty=True)
        assert edit.commit()
    assert (_values(nodes, "tx"), _values(nodes, "num")) == final
    cmds.undo()
    assert _values(nodes, "tx") == [-3, 7]
    assert _values(nodes, "num") == [-5, 10]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_deltas_use_public_units_and_skip_locked_targets(scene):
    """ロックで編集対象数が異なる行にも順番どおりにcm・度の増減量を適用する。"""
    nodes, owner = scene
    linear = cmds.currentUnit(q=True, linear=True)
    angle = cmds.currentUnit(q=True, angle=True)
    try:
        cmds.currentUnit(linear="m", angle="rad")
        cmds.setAttr(nodes[1] + ".tx", lock=True)
        cmds.setAttr(nodes[1] + ".rz", radians(20))
        move = _float(nodes, owner)
        rotate = _float(nodes, owner, "rz")
        cmds.flushUndo()
        edit = MayaPlugsDragEdit([move, rotate])
        edit.preview_deltas((20, 15))
        assert _values(nodes, "tx") == pytest.approx([0.2, 0])
        assert _values(nodes, "rz") == pytest.approx(
            [radians(15), radians(35)]
        )

        # 別の段の累積値に切り替えた後も各行の0で元の値に戻せる
        edit.preview_deltas([0, -5.0])
        assert _values(nodes, "tx") == [0, 0]
        assert _values(nodes, "rz") == pytest.approx(
            [radians(-5), radians(15)]
        )
        edit.preview_deltas((0, 0))
        assert not edit.commit()
        assert cmds.undoInfo(q=True, undoQueueEmpty=True)
        with pytest.raises(RuntimeError):
            edit.preview_deltas((0, 0))
    finally:
        cmds.currentUnit(linear=linear, angle=angle)


def test_invalid_deltas_preserve_previous_preview(scene):
    """行数や後続行の型・有限性が不正なら全対象の直前の仮反映を維持する。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(node, longName="num", attributeType="long")
    integer = MayaIntPlugsBinding(
        [resolve_int_plug(node, "num") for node in nodes], parent=owner
    )
    cmds.flushUndo()
    edit = MayaPlugsDragEdit([integer, _float(nodes, owner)])
    edit.preview_deltas((3, -0.5))
    for values in ((0,), (0, 1, 2), (0, float("inf")), (0, float("nan"))):
        with pytest.raises(ValueError):
            edit.preview_deltas(values)
    for values in ((1.0, 1), (True, 1), (0, False), (0, "2")):
        with pytest.raises(TypeError):
            edit.preview_deltas(values)
    assert _values(nodes, "num") == [3, 3]
    assert _values(nodes, "tx") == [-0.5, -0.5]
    edit.cancel()
    assert _values(nodes, "num") == _values(nodes, "tx") == [0, 0]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_enum_and_bool_return_to_mixed_start(scene):
    """飛び番の列挙値は各行の表示順に動き、真偽値も開始時の混在に戻せる。"""
    nodes, owner = scene
    for i, node in enumerate(nodes):
        cmds.addAttr(
            node, longName="mode", attributeType="enum", enumName="A=0:B=2:C=5"
        )
        cmds.setAttr(node + ".mode", i * 2)
        cmds.setAttr(node + ".visibility", bool(i))
    enums = [
        MayaEnumPlugsBinding(
            [resolve_enum_plug(n, name) for n in nodes], parent=owner
        )
        for name in ("mode", "rotateOrder")
    ]
    visible = MayaBoolPlugsBinding(
        [resolve_bool_plug(n, "visibility") for n in nodes], parent=owner
    )
    cmds.flushUndo()
    edit = MayaPlugsDragEdit([visible])
    with pytest.raises(TypeError):
        edit.preview_deltas((1,))
    edit.preview_bool(True)
    assert _values(nodes, "visibility") == [True, True]
    edit.preview_bool(False)
    assert _values(nodes, "visibility") == [False, False]
    edit.preview_bool(None)
    assert not edit.commit()
    assert _values(nodes, "visibility") == [False, True]
    edit = MayaPlugsDragEdit(enums)
    with pytest.raises(TypeError):
        edit.preview_deltas((1, 1))
    edit.preview_steps(20)
    assert _values(nodes, "mode") == [5, 5]
    assert _values(nodes, "rotateOrder") == [5, 5]
    edit.preview_steps(1)
    assert edit.commit()
    assert _values(nodes, "mode") == [2, 5]
    assert _values(nodes, "rotateOrder") == [1, 1]
    cmds.undo()
    assert _values(nodes, "mode") == [0, 2]
    assert _values(nodes, "rotateOrder") == [0, 0]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_external_change_prevents_commit_without_overwriting_it(scene):
    """編集対象が外部から変更された場合は、残った仮反映だけを取り消す。"""
    nodes, owner = scene
    edit = MayaPlugsDragEdit([_float(nodes, owner)], steps=[1.0])
    edit.preview_steps(5)
    cmds.setAttr(nodes[0] + ".tx", 123)
    with pytest.raises(RuntimeError):
        edit.commit()
    assert _values(nodes, "tx") == [123, 0]
    edit.cancel()


def test_unavailable_negation_is_noop(scene):
    """値が0または反転結果が範囲外の属性だけならUndoを増やさない。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(node, longName="color", attributeType="byte")
        cmds.setAttr(node + ".color", 255)
    integer = MayaIntPlugsBinding(
        [resolve_int_plug(node, "color") for node in nodes], parent=owner
    )
    bindings = [_float(nodes, owner), integer]
    cmds.flushUndo()
    assert not can_negate_plugs_values(bindings)
    assert not negate_plugs_values(bindings)
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


@pytest.mark.parametrize("undefined", [0, 1])
def test_undefined_enum_keeps_only_its_own_value(scene, undefined):
    """未定義の代表または後続値を維持し、定義内の値だけを移動する。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(
            node, longName="mode", attributeType="enum", enumName="A=0:B=5"
        )
    cmds.setAttr(nodes[undefined] + ".mode", 2)
    binding = MayaEnumPlugsBinding(
        [resolve_enum_plug(node, "mode") for node in nodes], parent=owner
    )
    original = _values(nodes, "mode")
    expected = original.copy()
    expected[1 - undefined] = 5
    cmds.flushUndo()
    edit = MayaPlugsDragEdit([binding])
    edit.preview_steps(1)
    assert _values(nodes, "mode") == expected
    assert edit.commit()
    assert _values(nodes, "mode") == expected
    cmds.undo()
    assert _values(nodes, "mode") == original
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_enum_changes_cancel_and_restore_original_values(scene):
    """ドラッグ中に全対象の項目名が同じように変わっても確定しない。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(
            node,
            longName="mode",
            attributeType="enum",
            enumName="First:Second",
        )
    binding = MayaEnumPlugsBinding(
        [resolve_enum_plug(node, "mode") for node in nodes], parent=owner
    )
    edit = MayaPlugsDragEdit([binding])
    edit.preview_steps(1)
    for node in nodes:
        cmds.addAttr(node + ".mode", edit=True, enumName="A:B")
    with pytest.raises(RuntimeError):
        edit.commit()
    assert _values(nodes, "mode") == [0, 0]


def test_drag_preserves_locked_values_and_redo(scene):
    """ドラッグ前のやり直し履歴とロックされた後続対象を保つ。"""
    nodes, owner = scene
    cmds.setAttr(nodes[1] + ".tx", lock=True)
    binding = _float(nodes, owner)
    cmds.flushUndo()
    cmds.setAttr(nodes[0] + ".ty", 5)
    cmds.undo()
    edit = MayaPlugsDragEdit([binding], steps=[0.5])
    edit.preview_steps(5)
    assert _values(nodes, "tx") == [2.5, 0]
    edit.cancel()
    assert _values(nodes, "tx") == [0, 0]
    cmds.redo()
    assert _values(nodes, "ty") == [5, 0]
