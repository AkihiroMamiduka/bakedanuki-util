# coding: utf-8
"""通常版 Cube の倍率プレビューと確定・取消を実ノードで検証する。"""

import pytest
from maya import cmds

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.py.value_ladder import MultiplicativeDrag

pytestmark = pytest.mark.maya


def _cube(parent, **values):
    """親の識別名に合わせた通常版 Cube を作り、開始値を設定する。"""
    cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape(parent, shape_type="Cube")
    ctrl_shp.set_values(parent, values=values)
    return ctrl_shp.main_shape(parent)


def test_preview_from_original_values_and_commit_once(bd_util_nodes):
    """異なる単位と色番号を開始時の各実値から計算し、全件を一度で戻す。"""
    arm = _cube("arm", geoOffsetX=-2.5, geoRotateY=30, overrideColor=3)
    hand = _cube("hand", geoOffsetX=5, geoRotateY=-45, overrideColor=13)
    names = ("geoOffsetX", "geoRotateY", "overrideColor")
    originals = [ctrl_shp.get_values(c, *names) for c in (arm, hand)]
    parent = bdu.Nodes().existing.transform("arm")
    cmds.select("hand", replace=True)
    cmds.flushUndo()
    edit = ctrl_shp.ValueScaleEdit(
        parent, "hand", parent.m_obj, names=iter((*names, "geoOffsetX"))
    )
    assert edit.has_targets and not edit.skipped

    # 直前に丸めた結果を次の倍率の基準にしない
    assert edit.preview(0.5) == 0.5
    assert (arm.overrideColor.get(), hand.overrideColor.get()) == (2, 7)
    assert edit.preview(1.5) == 1.5
    preview = [ctrl_shp.get_values(c, *names) for c in (arm, hand)]
    assert preview[0] == pytest.approx(
        dict(geoOffsetX=-3.75, geoRotateY=45, overrideColor=5)
    )
    assert preview[1] == pytest.approx(
        dict(geoOffsetX=7.5, geoRotateY=-67.5, overrideColor=20)
    )
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 親や属性の重複を除き、確定後の操作は再実行させない
    result = edit.commit()
    assert len(result.changed) == 6
    assert not result.unchanged and not result.skipped
    assert [ctrl_shp.get_values(c, *names) for c in (arm, hand)] == preview
    with pytest.raises(RuntimeError):
        edit.commit()
    with pytest.raises(RuntimeError):
        edit.preview(2)
    cmds.undo()
    assert [ctrl_shp.get_values(c, *names) for c in (arm, hand)] == originals
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert [ctrl_shp.get_values(c, *names) for c in (arm, hand)] == preview
    assert cmds.ls(selection=True) == ["hand"]


def test_multiplier_ladder_rounds_from_start_and_limits_factor(bd_util_nodes):
    """途中の整数丸めは引き継がず、別の属性で制限した共通倍率を適用する。"""
    cube = _cube("arm", overrideColor=3, drawWidth=2, transparency=0.125)
    edit = ctrl_shp.ValueScaleEdit(
        "arm", names=("overrideColor", "drawWidth", "transparency")
    )
    assert (edit.minimum, edit.maximum) == (0.5, 8.0)
    ladder = MultiplicativeDrag(minimum=edit.minimum, maximum=edit.maximum)
    cmds.flushUndo()
    try:
        # 2倍段で半分にした後、10倍段で開始値の5倍にする
        assert edit.preview(ladder.move(-150)) == 0.5
        assert cube.overrideColor.get() == 2
        ladder.select(-ladder.row_height)
        assert edit.preview(ladder.move(150)) == 5
        assert cube.overrideColor.get() == 15

        # 100倍段で透明度の上限に達し、逆方向に戻すと線幅の下限に達する
        ladder.select(-2 * ladder.row_height)
        assert edit.preview(ladder.move(150)) == 8
        assert cube.overrideColor.get() == 24
        assert cube.transparency.get() == 1
        assert edit.preview(ladder.move(-300)) == 0.5
        assert cube.drawWidth.get() == 1
    finally:
        edit.cancel()
    assert cube.overrideColor.get() == 3
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_shared_range_ignores_locked_values_and_cancel_restores(bd_util_nodes):
    """線幅の下限と透明度の上限を共有し、ロック中の値は範囲計算からも除く。"""
    arm = _cube("arm", drawWidth=2, transparency=0.5)
    hand = _cube("hand", drawWidth=4, transparency=1)
    cmds.setAttr(hand.name + ".transparency", lock=True)
    cmds.flushUndo()
    edit = ctrl_shp.ValueScaleEdit(
        "arm", "hand", names=("drawWidth", "transparency")
    )
    assert edit.minimum == 0.5 and edit.maximum == 2.0
    (locked,) = edit.skipped
    assert (locked.controller_name, locked.name) == ("hand", "transparency")
    assert locked.reason
    assert edit.preview(3) == 2.0
    assert (arm.drawWidth.get(), hand.drawWidth.get()) == (4, 8)
    assert arm.transparency.get() == 1
    assert edit.preview(0.1) == 0.5
    assert (arm.drawWidth.get(), hand.drawWidth.get()) == (1, 2)
    assert (arm.transparency.get(), hand.transparency.get()) == (0.25, 1)
    edit.cancel()
    edit.cancel()
    assert (arm.drawWidth.get(), hand.drawWidth.get()) == (2, 4)
    assert (arm.transparency.get(), hand.transparency.get()) == (0.5, 1)
    with pytest.raises(RuntimeError):
        edit.preview(1)
    with pytest.raises(RuntimeError):
        edit.commit()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize("factors", [(), (1.1,), (2, 1)])
def test_no_change_preserves_existing_redo(bd_util_nodes, factors):
    """クリックのみ、整数の丸め後に同値、開始位置への往復で履歴を増やさない。"""
    cube = _cube("arm", overrideColor=3)
    cmds.flushUndo()
    ctrl_shp.set_values("arm", values={"overrideColor": 9})
    cmds.undo()
    edit = ctrl_shp.ValueScaleEdit("arm", names="overrideColor")
    assert edit.minimum is None
    for factor in factors:
        edit.preview(factor)
    assert not edit.commit().changed
    assert cube.overrideColor.get() == 3
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert cube.overrideColor.get() == 9


def test_no_targets_for_missing_shape_or_connected_plug(bd_util_nodes):
    """本体なしと入力接続のある色成分はどちらも編集しない。"""
    cube = _cube("arm", overrideColorR=0.5)
    driver = cmds.createNode("transform", name="driver")
    cmds.setAttr(driver + ".overrideColorR", 0.75)
    cmds.connectAttr(driver + ".overrideColorR", cube.name + ".overrideColorR")
    cmds.flushUndo()
    edit = ctrl_shp.ValueScaleEdit("arm", driver, names="overrideColorR")
    assert not edit.has_targets
    assert [item.controller_name for item in edit.skipped] == ["arm", driver]
    edit.cancel()
    assert cmds.getAttr(cube.name + ".overrideColorR") == 0.75
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_invalid_operands_never_change_values(bd_util_nodes):
    """真偽値・列挙属性と正の有限値以外の倍率を適用前に拒否する。"""
    cube = _cube("arm", size=2)
    cmds.flushUndo()
    for name in ("axisSwap", "axis1"):
        with pytest.raises(TypeError):
            ctrl_shp.ValueScaleEdit("arm", names=("size", name))
    for factor in (0, -1, float("nan"), float("inf")):
        edit = ctrl_shp.ValueScaleEdit("arm", names="size")
        with pytest.raises(ValueError):
            edit.preview(factor)
        edit.cancel()
    assert cube.size.get() == 2
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_external_change_preserved_during_cancel(bd_util_nodes):
    """仮反映後に外部で変更された値を上書きせず、残りだけを開始値へ戻す。"""
    cube = _cube("arm", size=2, geoOffsetX=-3)
    edit = ctrl_shp.ValueScaleEdit("arm", names=("size", "geoOffsetX"))
    edit.preview(2)
    cmds.setAttr(cube.name + ".size", 7)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        edit.commit()
    assert cube.size.get() == 7
    assert cube.geoOffsetX.get() == -3
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize("commit", [False, True])
def test_replaced_shape_is_not_a_target(bd_util_nodes, commit):
    """操作中に同じ名前・同じ値で作り直した別の本体へ書き込まない。"""
    cube = _cube("arm", size=2)
    name = cube.name
    edit = ctrl_shp.ValueScaleEdit("arm", names="size")
    if commit:
        edit.preview(2)
    value = cube.size.get()
    cmds.delete(name)
    replacement = cmds.createNode("bdCtrlShp_Cube", name=name, parent="arm")
    cmds.setAttr(replacement + ".size", value)
    cmds.flushUndo()
    with pytest.raises((RuntimeError, ValueError)):
        if commit:
            edit.commit()
        else:
            edit.preview(2)
    edit.cancel()
    assert cmds.getAttr(replacement + ".size") == value
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
