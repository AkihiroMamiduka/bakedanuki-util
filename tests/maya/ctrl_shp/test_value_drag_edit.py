# coding: utf-8
"""通常版 Cube の増減量・段数・真偽値の仮反映と確定・取消を検証する。"""

from dataclasses import replace

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp.value_drag_edit import _move_enum

pytestmark = pytest.mark.maya


@pytest.fixture
def cubes(bd_util_nodes):
    """選択の異なる開始値を再現できる通常版 Cube を2つ用意する。"""
    for name in ("arm", "hand"):
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape("arm", "hand", shape_type="Cube")
    return ctrl_shp.main_shape("arm"), ctrl_shp.main_shape("hand")


def test_deltas_from_each_start_and_one_undo(cubes):
    """段の異なる区間を合計した増減量で各開始値から計算し、確定だけを戻す。"""
    arm, hand = cubes
    ctrl_shp.set_values("arm", values={"geoOffsetX": 100, "geoOffsetY": 2})
    ctrl_shp.set_values("hand", values={"geoOffsetX": -3, "geoOffsetY": 5})
    cmds.setAttr(hand.name + ".geoOffsetY", lock=True)
    cmds.flushUndo()
    edit = ctrl_shp.ValueDragEdit(
        "arm", "hand", names=("geoOffsetX", "geoOffsetY")
    )
    edit.preview_deltas({"geoOffsetX": 3, "geoOffsetY": 1.5})
    assert arm.geoOffsetX.get() == 103
    edit.preview_deltas({"geoOffsetX": 3.2, "geoOffsetY": 1.6})
    assert arm.geoOffsetX.get() == pytest.approx(103.2)
    edit.preview_deltas({"geoOffsetX": -6.8, "geoOffsetY": -3.4})
    assert arm.geoOffsetX.get() == pytest.approx(93.2)
    assert arm.geoOffsetY.get() == pytest.approx(-1.4)
    assert hand.geoOffsetX.get() == pytest.approx(-9.8)
    assert hand.geoOffsetY.get() == 5
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    result = edit.commit()
    assert len(result.changed) == 3
    (locked,) = result.skipped
    assert (locked.controller_name, locked.name) == ("hand", "geoOffsetY")
    cmds.undo()
    assert (arm.geoOffsetX.get(), arm.geoOffsetY.get()) == (100, 2)
    assert (hand.geoOffsetX.get(), hand.geoOffsetY.get()) == (-3, 5)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert arm.geoOffsetX.get() == pytest.approx(93.2)
    assert hand.geoOffsetX.get() == pytest.approx(-9.8)
    with pytest.raises(RuntimeError):
        edit.preview_deltas({"geoOffsetX": 0, "geoOffsetY": 0})


def test_deltas_limits_and_zero_restore(cubes):
    """整数は本体ごとに範囲内に収め、0で角度も含め全件を正確に戻す。"""
    arm, hand = cubes
    ctrl_shp.set_values(
        "arm", values={"overrideColor": 30, "geoRotateX": 17.123456789}
    )
    ctrl_shp.set_values("hand", values={"overrideColor": 2, "geoRotateX": 5})
    original = arm.geoRotateX.get()
    cmds.flushUndo()
    edit = ctrl_shp.ValueDragEdit(
        "arm", "hand", names=("overrideColor", "geoRotateX")
    )
    edit.preview_deltas({"overrideColor": 6, "geoRotateX": -15})
    assert (arm.overrideColor.get(), hand.overrideColor.get()) == (31, 8)
    assert arm.geoRotateX.get() == pytest.approx(original - 15)
    edit.preview_deltas({"overrideColor": -3, "geoRotateX": 0})
    assert (arm.overrideColor.get(), hand.overrideColor.get()) == (27, 0)
    assert arm.geoRotateX.get() == original
    edit.preview_deltas({"overrideColor": 0, "geoRotateX": 0})
    assert len(edit.commit().unchanged) == 4
    assert (arm.overrideColor.get(), hand.overrideColor.get()) == (30, 2)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_deltas_invalid_input_is_atomic(cubes):
    """欠落・型違い・非有限の入力では、それ以前の仮反映を全件維持する。"""
    arm, _ = cubes
    cmds.flushUndo()
    edit = ctrl_shp.ValueDragEdit("arm", names=("geoOffsetX", "overrideColor"))
    edit.preview_deltas({"geoOffsetX": -0.5, "overrideColor": 2})
    with pytest.raises(ValueError):
        edit.preview_deltas({"geoOffsetX": 4})
    for invalid in (0.5, True):
        with pytest.raises(TypeError):
            edit.preview_deltas({"geoOffsetX": 4, "overrideColor": invalid})
    with pytest.raises(ValueError):
        edit.preview_deltas({"geoOffsetX": float("nan"), "overrideColor": 1})
    assert (arm.geoOffsetX.get(), arm.overrideColor.get()) == (-0.5, 2)
    edit.cancel()
    assert (arm.geoOffsetX.get(), arm.overrideColor.get()) == (0, 0)
    for name in ("axis1", "fin"):
        edit = ctrl_shp.ValueDragEdit("arm", names=name)
        with pytest.raises(TypeError):
            edit.preview_deltas({name: 1})
        edit.cancel()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_deltas_cancel_after_external_change(cubes):
    """外部からの変更を次の移動で検出し、変更のない本体だけを戻す。"""
    arm, hand = cubes
    edit = ctrl_shp.ValueDragEdit("arm", "hand", names="geoOffsetX")
    edit.preview_deltas({"geoOffsetX": 0.25})
    cmds.setAttr(hand.name + ".geoOffsetX", 5)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        edit.preview_deltas({"geoOffsetX": 3.5})
    assert arm.geoOffsetX.get() == 0.25
    edit.cancel()
    assert (arm.geoOffsetX.get(), hand.geoOffsetX.get()) == (0, 5)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_steps_per_attribute_and_one_undo(cubes):
    """異なる刻み幅を各本体の開始値に掛け直し、確定した変更だけを一括で戻す。"""
    arm, hand = cubes
    ctrl_shp.set_values("arm", values={"geoOffsetX": 1, "geoOffsetY": 2})
    ctrl_shp.set_values("hand", values={"geoOffsetX": -3, "geoOffsetY": 5})
    cmds.setAttr(hand.name + ".geoOffsetY", lock=True)
    cmds.flushUndo()
    increments = {"geoOffsetX": 0.1, "geoOffsetY": 0.5}
    edit = ctrl_shp.ValueDragEdit("arm", "hand", "arm", names=increments)
    assert edit.has_targets
    (locked,) = edit.skipped
    assert (locked.controller_name, locked.name) == ("hand", "geoOffsetY")
    edit.preview_steps(-8, increments=increments)
    edit.preview_steps(3, increments=increments)
    assert arm.geoOffsetX.get() == pytest.approx(1.3)
    assert arm.geoOffsetY.get() == 3.5
    assert hand.geoOffsetX.get() == pytest.approx(-2.7)
    assert hand.geoOffsetY.get() == 5
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    result = edit.commit()
    assert len(result.changed) == 3 and result.skipped == (locked,)
    cmds.undo()
    assert (arm.geoOffsetX.get(), arm.geoOffsetY.get()) == (1, 2)
    assert (hand.geoOffsetX.get(), hand.geoOffsetY.get()) == (-3, 5)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert arm.geoOffsetX.get() == pytest.approx(1.3)
    assert hand.geoOffsetX.get() == pytest.approx(-2.7)
    with pytest.raises(RuntimeError):
        edit.preview_steps(0, increments=increments)


def test_numeric_limits_are_per_target(cubes):
    """色番号と単精度の上下限に個別に止まり、範囲内へ戻れば開始値から再計算する。"""
    arm, hand = cubes
    ctrl_shp.set_values(
        "arm", values={"overrideColor": 30, "transparency": 0.9}
    )
    ctrl_shp.set_values(
        "hand", values={"overrideColor": 9, "transparency": 0.2}
    )
    increments = {"overrideColor": 2, "transparency": 0.1}
    cmds.flushUndo()
    edit = ctrl_shp.ValueDragEdit("arm", "hand", names=increments)
    edit.preview_steps(3, increments=increments)
    assert (arm.overrideColor.get(), arm.transparency.get()) == (31, 1)
    assert (
        hand.overrideColor.get(),
        hand.transparency.get(),
    ) == pytest.approx((15, 0.5))
    edit.preview_steps(-6, increments=increments)
    assert (arm.overrideColor.get(), arm.transparency.get()) == pytest.approx(
        (18, 0.3)
    )
    assert (hand.overrideColor.get(), hand.transparency.get()) == (0, 0)
    edit.cancel()
    assert (arm.overrideColor.get(), hand.overrideColor.get()) == (30, 9)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_linked_values_follow_preview_cancel_and_commit(cubes):
    """連動値を計算から除き、中央・取消・確定で各本体の色と一緒に戻す。"""
    ctrl_shp.set_values(
        "arm", values={"overrideColor": 3, "overrideRGBColors": True}
    )
    ctrl_shp.set_values(
        "hand", values={"overrideColor": 6, "overrideEnabled": True}
    )
    linked = {"overrideEnabled": True, "overrideRGBColors": False}

    def colors():
        """両方の本体から番号と連動属性だけを取得する。"""
        return [
            ctrl_shp.get_values(c, "overrideColor", *linked) for c in cubes
        ]

    original = colors()
    cmds.flushUndo()
    drag = ctrl_shp.ValueDragEdit(
        "arm", "hand", names="overrideColor", linked_values=linked
    )
    assert colors() == original
    drag.preview_steps(2, increments={"overrideColor": 1})
    assert colors() == [{"overrideColor": i, **linked} for i in (5, 8)]
    drag.cancel()
    assert colors() == original
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 倍率を一度元に戻し、次の仮反映の差分だけを履歴に残す
    scale = ctrl_shp.ValueScaleEdit(
        "arm", "hand", names="overrideColor", linked_values=linked
    )
    scale.preview(3)
    assert colors() == [{"overrideColor": i, **linked} for i in (9, 18)]
    scale.preview(1)
    assert colors() == original
    scale.preview(2)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    scale.commit()
    expected = [{"overrideColor": i, **linked} for i in (6, 12)]
    assert colors() == expected
    cmds.undo()
    assert colors() == original
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert colors() == expected


def test_bool_restore_mixed_and_commit(cubes):
    """方向を切り替えても中央で各開始値を復元し、最後の差分だけを確定する。"""
    arm, hand = cubes
    ctrl_shp.set_values("arm", values={"fin": True, "part": False})
    ctrl_shp.set_values("hand", values={"fin": False, "part": True})
    cmds.flushUndo()
    edit = ctrl_shp.ValueDragEdit("arm", "hand", names=("fin", "part"))

    def states():
        """両方の本体から2項目ずつ、同じ順で真偽値を取得する。"""
        return tuple((cube.fin.get(), cube.part.get()) for cube in (arm, hand))

    original = states()
    edit.preview_bool(False)
    assert states() == ((False, False), (False, False))
    edit.preview_bool(True)
    assert states() == ((True, True), (True, True))
    edit.preview_bool(None)
    assert states() == original
    edit.preview_bool(False)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    result = edit.commit()
    assert len(result.changed) == len(result.unchanged) == 2
    cmds.undo()
    assert states() == original
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert states() == ((False, False), (False, False))


def test_enum_offsets_for_different_definitions(cubes):
    """定義の異なる列挙行を各開始位置から移動し、両端で折り返さない。"""
    arm, hand = cubes
    ctrl_shp.set_values("arm", values={"axis1": 4, "drawStyle": 0})
    ctrl_shp.set_values("hand", values={"axis1": 2, "drawStyle": 1})
    cmds.flushUndo()
    edit = ctrl_shp.ValueDragEdit("arm", "hand", names=("axis1", "drawStyle"))
    edit.preview_steps(2)
    assert (arm.axis1.get(), arm.drawStyle.get()) == (5, 1)
    assert (hand.axis1.get(), hand.drawStyle.get()) == (4, 1)
    edit.preview_steps(-3)
    assert (arm.axis1.get(), arm.drawStyle.get()) == (1, 0)
    assert (hand.axis1.get(), hand.drawStyle.get()) == (0, 0)
    edit.preview_steps(0)
    assert len(edit.commit().unchanged) == 4
    assert (arm.axis1.get(), arm.drawStyle.get()) == (4, 0)
    assert (hand.axis1.get(), hand.drawStyle.get()) == (2, 1)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_sparse_enum_moves_by_item():
    """飛び番の項目では段数を足すのは表示位置だけとし、実際の番号を返す。"""
    attr = replace(
        ctrl_shp.attribute_definition("Cube", "axis1"),
        enum_items=((0, "A"), (2, "B"), (5, "C"), (10, "D")),
    )
    assert _move_enum(attr, 2, 1) == 5
    assert _move_enum(attr, 5, -1) == 2
    assert _move_enum(attr, 2, -20) == 0
    assert _move_enum(attr, 5, 20) == 10


def test_return_to_angle_start_preserves_redo(cubes):
    """元の角度へ戻した場合は換算誤差で履歴を作らず、既存の Redo を保つ。"""
    arm, _ = cubes
    ctrl_shp.set_values("arm", values={"geoRotateX": 17.123456789})
    original = arm.geoRotateX.get()
    cmds.flushUndo()
    ctrl_shp.set_values("arm", values={"geoRotateX": 90})
    cmds.undo()
    edit = ctrl_shp.ValueDragEdit("arm", names="geoRotateX")
    edit.preview_steps(15, increments={"geoRotateX": 0.25})
    assert arm.geoRotateX.get() == pytest.approx(original + 3.75)
    edit.preview_steps(0, increments={"geoRotateX": 0.25})
    assert not edit.commit().changed
    assert arm.geoRotateX.get() == original
    cmds.redo()
    assert arm.geoRotateX.get() == pytest.approx(90)


def test_invalid_preview_is_atomic(cubes):
    """不正な段数・刻み幅や異なる操作を拒否し、直前の仮反映を維持する。"""
    arm, _ = cubes
    cmds.flushUndo()
    edit = ctrl_shp.ValueDragEdit("arm", names=("geoOffsetX", "overrideColor"))
    increments = {"geoOffsetX": 0.5, "overrideColor": 1}
    edit.preview_steps(2, increments=increments)
    for invalid in (0, -1, True, 0.5, float("nan"), float("inf")):
        with pytest.raises((TypeError, ValueError)):
            edit.preview_steps(
                3, increments=dict(increments, overrideColor=invalid)
            )
    with pytest.raises(TypeError):
        edit.preview_steps(True, increments=increments)
    with pytest.raises(TypeError):
        edit.preview_steps(3)
    with pytest.raises(TypeError):
        edit.preview_bool(True)
    with pytest.raises(ValueError):
        edit.preview_steps(3, increments={"geoOffsetX": 1})
    assert arm.geoOffsetX.get() == 1 and arm.overrideColor.get() == 2
    edit.cancel()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_cancel_after_external_change(cubes):
    """仮反映中の外部編集は上書きせず、残りの本体だけを復元する。"""
    arm, hand = cubes
    ctrl_shp.set_values("arm", "hand", values={"axis1": 1})
    edit = ctrl_shp.ValueDragEdit("arm", "hand", names="axis1")
    edit.preview_steps(1)
    cmds.setAttr(arm.name + ".axis1", 4)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        edit.commit()
    assert (arm.axis1.get(), hand.axis1.get()) == (4, 1)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize("lock", [True, False])
def test_drag_rechecks_compound_with_unchanged_value(cubes, lock):
    """仮反映と同値でも複合親のロックや接続を守り、残りだけを復元する。"""
    arm, hand = cubes
    ctrl_shp.set_values("arm", "hand", values={"overrideColorR": 0.25})
    increments = {"overrideColorR": 0.25}
    edit = ctrl_shp.ValueDragEdit("arm", "hand", names=increments)
    edit.preview_steps(1, increments=increments)

    # 2件目の成分値は変えずに編集条件だけを変える
    compound = hand.name + ".overrideColorRGB"
    driver = cmds.createNode("transform")
    source = driver + ".overrideColorRGB"
    if lock:
        cmds.setAttr(compound, lock=True)
    else:
        cmds.setAttr(driver + ".overrideColorR", 0.5)
        cmds.connectAttr(source, compound)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        edit.preview_steps(2, increments=increments)
    left = arm.overrideColorRGB.overrideColorR
    right = hand.overrideColorRGB.overrideColorR
    assert left.get() == right.get() == 0.5
    edit.cancel()
    assert left.get() == 0.25
    assert right.get() == 0.5
    if lock:
        assert cmds.getAttr(compound, lock=True)
    else:
        assert cmds.isConnected(source, compound)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_drag_rejects_changed_parent_path(cubes):
    """本体とプラグが有効でも、親の階層が変わったら仮反映を中止する。"""
    arm, hand = cubes
    edit = ctrl_shp.ValueScaleEdit("arm", "hand", names="size")
    cmds.parent("hand", "arm")
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        edit.preview(2)
    edit.cancel()
    assert arm.size.get() == hand.size.get() == 1
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_indirect_instance_is_excluded_during_drag_and_batch(cubes):
    """親の共有で本体のパスが増えた場合も、開始済みの操作と次の編集で検出する。"""
    arm, hand = cubes
    edit = ctrl_shp.ValueScaleEdit("arm", "hand", names="size")
    cmds.parent("hand", "arm", add=True)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        edit.preview(2)
    edit.cancel()
    assert arm.size.get() == hand.size.get() == 1

    # 共有されている本体は重複を除いて1件だけ報告し、変更可能な親は残す
    result = ctrl_shp.set_values(
        "|hand", "|arm|hand", "arm", values={"size": 2}
    )
    (skipped,) = result.skipped
    assert skipped.controller_path == "|hand" and "DAG" in skipped.reason
    assert arm.size.get() == 2 and hand.size.get() == 1
    cmds.undo()
    assert arm.size.get() == 1
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
