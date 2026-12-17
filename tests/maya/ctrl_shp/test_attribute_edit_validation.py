# coding: utf-8
"""通常版 Cube の一括編集の境界値、除外、全件の検証と復旧を確認する。"""

from dataclasses import replace

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import attribute_edit, facade

pytestmark = pytest.mark.maya


def _create_pair():
    """空の履歴で2個の通常版 Cube の編集を始める。"""
    parents = tuple(cmds.createNode("transform") for _ in range(2))
    ctrl_shp.set_shape(*parents, shape_type="Cube")
    cmds.flushUndo()
    return parents


@pytest.mark.parametrize(
    "name, value, relative, error",
    [
        ("transparency", 1.01, False, ValueError),
        ("transparency", -1e-9, False, ValueError),
        ("transparency", -1e-9, True, ValueError),
        ("drawWidth", 1e100, False, ValueError),
        ("geoScaleX", float("nan"), False, ValueError),
        ("offset1P", float("inf"), True, ValueError),
        ("drawStyle", 2, False, ValueError),
        ("axis1", 1, True, TypeError),
        ("axisSwap", True, True, TypeError),
        ("axisSwap", 0, False, TypeError),
        ("size", False, False, TypeError),
        ("overrideColor", 3.5, False, TypeError),
        ("geoScale", 1.0, False, ValueError),
        ("visibility", False, False, ValueError),
    ],
)
def test_bad_value_does_not_write_earlier_attributes(
    bd_util_nodes, name, value, relative, error
):
    """後の項目が不正なときに先の項目も書き込まれない。"""
    parents = _create_pair()
    with pytest.raises(error, match=name):
        ctrl_shp.set_attributes(
            *parents, values={"geoScaleZ": 2, name: value}, relative=relative
        )
    assert all(ctrl_shp.main_shape(p).geoScaleZ.get() == 1 for p in parents)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_out_of_range_relative_aborts_whole_batch(bd_util_nodes):
    """片方だけが範囲外になる場合も全件を中止し、除外後は残りに適用する。"""
    first, second = _create_pair()
    left = ctrl_shp.main_shape(first)
    right = ctrl_shp.main_shape(second)
    cmds.setAttr(right.name + ".overrideColor", 31)
    cmds.flushUndo()
    values = {"size": 1, "overrideColor": 1}
    with pytest.raises(ValueError, match=second):
        ctrl_shp.set_attributes(first, second, values=values, relative=True)
    assert left.size.get() == right.size.get() == 1.0
    assert left.overrideColor.get() == 0
    assert right.overrideColor.get() == 31
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    cmds.setAttr(right.name + ".overrideColor", lock=True)
    result = ctrl_shp.set_attributes(
        first, second, values=values, relative=True
    )
    assert left.size.get() == right.size.get() == 2.0
    assert left.overrideColor.get() == 1
    assert right.overrideColor.get() == 31
    assert [item.name for item in result.skipped] == ["overrideColor"]


@pytest.mark.parametrize(
    "name, start, delta, steps, expected",
    [
        ("transparency", 0.7, -0.7, 1, 0.0),
        ("transparency", 0.0, 0.1, 10, 1.0),
        ("transparency", 1.0, -0.1, 10, 0.0),
        ("rateTmp", 0.3, -0.1, 3, 0.0),
        ("wideWidth", 0.3, -0.1, 3, 0.0),
    ],
)
def test_relative_step_reaches_limit_despite_storage_error(
    bd_util_nodes, name, start, delta, steps, expected
):
    """反復した加減算で端点まで到達でき、そこから先の入力は拒否される。"""
    parent, _ = _create_pair()
    ctrl_shp.set_attributes(parent, values={name: start})
    for _ in range(steps):
        ctrl_shp.set_attributes(parent, values={name: delta}, relative=True)
    with pytest.raises(ValueError, match=name):
        ctrl_shp.set_attributes(parent, values={name: delta}, relative=True)
    cube = ctrl_shp.main_shape(parent)
    assert ctrl_shp.attribute_values(cube, name)[name] == expected


def test_stored_precision_and_empty_edits_preserve_history(
    bd_util_nodes, monkeypatch
):
    """float と度の再入力や空の指定ではコマンドを呼ばず、前の履歴を保つ。"""
    parents = _create_pair()
    values = {"drawWidth": 1.1, "geoRotateY": 30, "transparency": 0.8}
    ctrl_shp.set_attributes(*parents, values=values)

    def reject_command():
        """同値の再指定ではプラグインの準備にも進まない。"""
        pytest.fail("不要なコマンド呼び出しです")

    with monkeypatch.context() as patch:
        patch.setattr(
            facade, "ensure_util_commands_plugin_loaded", reject_command
        )
        result = ctrl_shp.set_attributes(*parents, values=values)
        assert not result.changed and len(result.unchanged) == 6
        assert not ctrl_shp.set_attributes(values=values).changed
        assert not ctrl_shp.set_attributes(*parents, values={}).changed
        assert not ctrl_shp.reset_attributes(*parents).changed
        with pytest.raises(ValueError, match="unknown"):
            ctrl_shp.reset_attributes(*parents, names="size", groups="unknown")
    ctrl_shp.set_attributes(
        *parents, values={"transparency": 0.2}, relative=True
    )
    assert ctrl_shp.main_shape(parents[0]).transparency.get() == 1.0
    cmds.undo()
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_missing_or_incompatible_definitions_are_skipped(
    bd_util_nodes, monkeypatch
):
    """旧版プラグインとの型・単位・enum 項目の差を属性ごとに除外する。"""
    parents = _create_pair()
    original = attribute_edit._definition_error

    def different_definition(obj, attr):
        """定義の欠落や実ノードとの差を再現して同じ照合処理に渡す。"""
        if attr.name == "size":
            obj = om.MObject.kNullObj
        if attr.name == "drawWidth":
            attr = replace(attr, attr_type="double")
        if attr.name == "geoRotateX":
            attr = replace(attr, attr_type="doubleLinear")
        if attr.name == "drawStyle":
            attr = replace(attr, enum_items=((0, "Line"), (1, "Other")))
        return original(obj, attr)

    monkeypatch.setattr(
        attribute_edit, "_definition_error", different_definition
    )
    values = {
        "size": 2,
        "drawWidth": 2,
        "geoRotateX": 30,
        "drawStyle": 1,
        "fin": True,
    }
    result = ctrl_shp.set_attributes(*parents, values=values)
    assert [item.name for item in result.changed] == ["fin", "fin"]
    assert len(result.skipped) == 8
    for parent in parents:
        cube = ctrl_shp.main_shape(parent)
        assert cube.size.get() == 1.0
        assert cube.drawWidth.get() == 1.0 and cube.geoRotateX.get() == 0.0
        assert cube.drawStyle.get() == 0 and cube.fin.get()


def test_locked_and_instanced_bodies_are_excluded(bd_util_nodes):
    """本体ロックやインスタンス共有を親の属性変更で回避しない。"""
    first, second = _create_pair()
    locked, shared = (ctrl_shp.main_shape(p).name for p in (first, second))
    cmds.lockNode(locked, lock=True)
    other = cmds.createNode("transform")
    cmds.parent(shared, other, shape=True, add=True)
    cmds.flushUndo()
    result = ctrl_shp.set_attributes(first, second, other, values={"size": 2})
    assert len(result.skipped) == 3
    assert all(item.reason for item in result.skipped)
    assert (
        cmds.getAttr(locked + ".size") == cmds.getAttr(shared + ".size") == 1
    )
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_command_rechecks_inputs_before_applying(bd_util_nodes, monkeypatch):
    """事前確認からコマンド実行までに変わった値を上書きしない。"""
    first, second = _create_pair()
    left = ctrl_shp.main_shape(first)
    right = ctrl_shp.main_shape(second)

    def change_value():
        """コマンド準備時の外部操作で片方の基準値だけを変える。"""
        cmds.setAttr(right.name + ".size", 5.0)

    monkeypatch.setattr(
        facade, "ensure_util_commands_plugin_loaded", change_value
    )
    with pytest.raises(RuntimeError):
        ctrl_shp.set_attributes(
            first, second, values={"size": 2}, relative=True
        )
    assert left.size.get() == 1.0 and right.size.get() == 5.0
    cmds.undo()
    assert right.size.get() == 1.0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_failure_during_write_rolls_back_and_keeps_previous_undo(
    bd_util_nodes, monkeypatch
):
    """DG の一部が反映された直後の例外で全項目を戻し、前の履歴も維持する。"""
    first, second = _create_pair()
    cubes = tuple(ctrl_shp.main_shape(p) for p in (first, second))
    cmds.setAttr(first + ".tx", 5.0)
    executed = []
    original = bdu.ModifierManager.do_it_dg

    def fail_after_writes(manager):
        """同じ処理内で値が反映された後に失敗させる。"""

        def fail(modifier):
            """直前の変更を実測し、次の DG 処理が失敗する状況を作る。"""
            executed.extend((c.size.get(), c.drawStyle.get()) for c in cubes)
            raise RuntimeError("injected error")

        manager.queue_dg_modifier(fail)
        original(manager)

    monkeypatch.setattr(bdu.ModifierManager, "do_it_dg", fail_after_writes)
    with pytest.raises(RuntimeError):
        ctrl_shp.set_attributes(
            first, second, values={"size": 3, "drawStyle": 1}
        )
    assert executed == [(3.0, 1), (3.0, 1)]
    assert all(c.size.get() == 1 and c.drawStyle.get() == 0 for c in cubes)
    assert cmds.getAttr(first + ".tx") == 5.0
    cmds.undo()
    assert cmds.getAttr(first + ".tx") == 0.0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
