# coding: utf-8
"""Cube の一括編集の境界値、除外、全件の検証と復旧を確認する。"""

from dataclasses import replace

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import attribute_edit, attributes, facade

pytestmark = pytest.mark.maya


def _create_pair():
    """空の履歴で2個の通常版 Cube の編集を始める。"""
    parents = tuple(cmds.createNode("transform") for _ in range(2))
    ctrl_shp.set_shape(*parents, shape_type="Cube")
    cmds.flushUndo()
    return parents


@pytest.mark.parametrize(
    "operation, name, value, error",
    [
        (ctrl_shp.set_values, "transparency", 1.01, ValueError),
        (ctrl_shp.set_values, "transparency", -1e-9, ValueError),
        (ctrl_shp.set_values, "drawWidth", 1e100, ValueError),
        (ctrl_shp.set_values, "geoScaleX", float("nan"), ValueError),
        (ctrl_shp.set_values, "drawStyle", 2, ValueError),
        (ctrl_shp.set_values, "axisSwap", 0, TypeError),
        (ctrl_shp.set_values, "size", False, TypeError),
        (ctrl_shp.set_values, "overrideColor", 3.5, TypeError),
        (ctrl_shp.set_values, "geoScale", 1.0, ValueError),
        (ctrl_shp.set_values, "visibility", False, ValueError),
        (ctrl_shp.add_values, "transparency", -1e-9, ValueError),
        (ctrl_shp.add_values, "offset1P", float("inf"), ValueError),
        (ctrl_shp.add_values, "axis1", 1, TypeError),
        (ctrl_shp.add_values, "axisSwap", True, TypeError),
        (ctrl_shp.add_values, "overrideColor", 0.5, TypeError),
        (ctrl_shp.multiply_values, "axis1", 2, TypeError),
        (ctrl_shp.multiply_values, "axisSwap", 1, TypeError),
        (ctrl_shp.multiply_values, "size", True, TypeError),
        (ctrl_shp.multiply_values, "size", float("nan"), ValueError),
        (ctrl_shp.multiply_values, "overrideColor", float("inf"), ValueError),
        (ctrl_shp.multiply_values, "drawWidth", 1e100, ValueError),
        (ctrl_shp.divide_values, "axis1", 2, TypeError),
        (ctrl_shp.divide_values, "axisSwap", 1, TypeError),
        (ctrl_shp.divide_values, "size", True, TypeError),
        (ctrl_shp.divide_values, "drawWidth", -2, ValueError),
    ],
)
def test_bad_value_does_not_write_earlier_attributes(
    bd_util_nodes, operation, name, value, error
):
    """後の項目が不正なときに先の項目も書き込まれない。"""
    parents = _create_pair()
    with pytest.raises(error, match=name):
        operation(*parents, values={"geoScaleZ": 2, name: value})
    assert all(ctrl_shp.main_shape(p).geoScaleZ.get() == 1 for p in parents)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_divide_by_zero_aborts_whole_batch(bd_util_nodes):
    """後の属性の除数が 0 なら、どの親の値も変更せず履歴に残さない。"""
    parents = _create_pair()
    cubes = [ctrl_shp.main_shape(p) for p in parents]
    before = [ctrl_shp.get_values(cube) for cube in cubes]
    with pytest.raises(ZeroDivisionError):
        ctrl_shp.divide_values(*parents, values={"geoScaleZ": 2, "size": 0})
    assert [ctrl_shp.get_values(cube) for cube in cubes] == before
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_can_negate_checks_each_value_without_editing(bd_util_nodes):
    """編集可能で反転後に値が変わる対象だけを、選択や履歴を変えずに見つける。"""
    first, second = _create_pair()
    left, right = (ctrl_shp.main_shape(p) for p in (first, second))
    ctrl_shp.set_values(
        first, values={"geoOffsetX": 3, "axis1": 4, "axisSwap": True}
    )
    ctrl_shp.set_values(second, values={"geoOffsetY": -2})
    cmds.setAttr(left.name + ".geoOffsetX", lock=True)
    cmds.setAttr(first + ".overrideColorR", 0.5)
    incoming = (first + ".overrideColorR", right.name + ".overrideColorR")
    cmds.connectAttr(*incoming)
    cmds.select(first, replace=True)
    cmds.flushUndo()
    before = [ctrl_shp.get_values(cube) for cube in (left, right)]

    # ロック、入力接続、範囲外、列挙値、真偽値、0 は反転対象にならない
    names = (
        "geoOffsetX",
        "overrideColorR",
        "drawWidth",
        "axis1",
        "axisSwap",
        "geoOffsetZ",
    )
    assert not ctrl_shp.can_negate_values(first, second, names=names)

    # 片方の親だけが 0 以外の値を持つ属性を加える
    mixed = (*names, "geoOffsetY")
    assert not ctrl_shp.can_negate_values(first, names=mixed)
    assert ctrl_shp.can_negate_values(first, second, names=iter(mixed))
    assert [ctrl_shp.get_values(cube) for cube in (left, right)] == before
    assert cmds.isConnected(*incoming)
    assert cmds.getAttr(left.name + ".geoOffsetX", lock=True)
    assert cmds.ls(selection=True) == [first]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


@pytest.mark.parametrize("name", ["axis1", "axisSwap"])
def test_negate_rejects_non_numeric_attributes(bd_util_nodes, name):
    """数値と一緒に列挙値や真偽値を指定すると全体を中止する。"""
    parents = _create_pair()
    with pytest.raises(TypeError, match=name):
        ctrl_shp.negate_values(*parents, names=("geoScaleZ", name))
    assert all(ctrl_shp.main_shape(p).geoScaleZ.get() == 1 for p in parents)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_multiply_checks_integer_range_after_rounding(bd_util_nodes):
    """負の積も四捨五入してから整数属性の下限と比較する。"""
    first, second = _create_pair()
    ctrl_shp.set_values(second, values={"overrideColor": 1})
    cmds.flushUndo()

    # −0.5 は −1 となり、後の親だけが範囲外でも全体を中止する
    with pytest.raises(ValueError, match=second):
        ctrl_shp.multiply_values(
            first, second, values={"geoScaleZ": 2, "overrideColor": -0.5}
        )
    assert ctrl_shp.main_shape(first).geoScaleZ.get() == 1
    assert ctrl_shp.main_shape(second).overrideColor.get() == 1
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # −0.49 は 0 となるため、同じ負の倍率でも適用できる
    ctrl_shp.multiply_values(second, values={"overrideColor": -0.49})
    assert ctrl_shp.main_shape(second).overrideColor.get() == 0


def test_negate_skips_only_out_of_range_results(bd_util_nodes, monkeypatch):
    """正負反転では同じ属性でも親ごとの実値で可否を判断する。"""
    first, second = _create_pair()
    left, right = (ctrl_shp.main_shape(p) for p in (first, second))
    ctrl_shp.set_values(first, values={"geoOffsetX": 3, "geoRotateY": 30})
    ctrl_shp.set_values(second, values={"geoOffsetX": 8, "geoRotateY": -45})
    cmds.flushUndo()

    # 両符号を許す非対称な範囲を、実際の距離属性の定義に追加する
    attr = ctrl_shp.attribute_definition("Cube", "geoOffsetX")
    monkeypatch.setitem(
        attributes._layout("Cube", False).by_name,
        attr.name,
        replace(attr, min_value=-5.0, max_value=10.0),
    )
    with pytest.raises(ValueError, match=second):
        ctrl_shp.multiply_values(first, second, values={"geoOffsetX": -1})
    assert left.geoOffsetX.get() == 3 and right.geoOffsetX.get() == 8
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    names = ("geoOffsetX", "geoRotateY", "geoOffsetX")
    result = ctrl_shp.negate_values(first, second, names=iter(names))
    assert [(i.controller_name, i.name) for i in result.changed] == [
        (first, "geoOffsetX"),
        (first, "geoRotateY"),
        (second, "geoRotateY"),
    ]
    (excluded,) = result.skipped
    assert excluded.controller_name == second and excluded.name == "geoOffsetX"
    assert not excluded.editable and excluded.reason
    assert left.geoOffsetX.get() == -3 and right.geoOffsetX.get() == 8
    assert left.geoRotateY.get() == pytest.approx(-30)
    assert right.geoRotateY.get() == pytest.approx(45)
    cmds.undo()
    assert left.geoOffsetX.get() == 3 and right.geoOffsetX.get() == 8
    assert left.geoRotateY.get() == pytest.approx(30)
    assert right.geoRotateY.get() == pytest.approx(-45)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert left.geoOffsetX.get() == -3 and right.geoOffsetX.get() == 8


def test_out_of_range_relative_aborts_whole_batch(bd_util_nodes):
    """片方だけが範囲外になる場合も全件を中止し、除外後は残りに適用する。"""
    first, second = _create_pair()
    left = ctrl_shp.main_shape(first)
    right = ctrl_shp.main_shape(second)
    cmds.setAttr(right.name + ".overrideColor", 31)
    cmds.flushUndo()
    values = {"size": 1, "overrideColor": 1}
    with pytest.raises(ValueError, match=second):
        ctrl_shp.add_values(first, second, values=values)
    assert left.size.get() == right.size.get() == 1.0
    assert left.overrideColor.get() == 0
    assert right.overrideColor.get() == 31
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    cmds.setAttr(right.name + ".overrideColor", lock=True)
    result = ctrl_shp.add_values(first, second, values=values)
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
    ctrl_shp.set_values(parent, values={name: start})
    for _ in range(steps):
        ctrl_shp.add_values(parent, values={name: delta})
    with pytest.raises(ValueError, match=name):
        ctrl_shp.add_values(parent, values={name: delta})
    cube = ctrl_shp.main_shape(parent)
    assert ctrl_shp.get_values(cube, name)[name] == expected


def test_stored_precision_and_empty_edits_preserve_history(
    bd_util_nodes, monkeypatch
):
    """float と度の再入力や空の指定ではコマンドを呼ばず、前の履歴を保つ。"""
    parents = _create_pair()
    values = {"drawWidth": 1.1, "geoRotateY": 30, "transparency": 0.8}
    ctrl_shp.set_values(*parents, values=values)

    def reject_command():
        """同値の再指定ではプラグインの準備にも進まない。"""
        pytest.fail("不要なコマンド呼び出しです")

    with monkeypatch.context() as patch:
        patch.setattr(
            facade, "ensure_util_commands_plugin_loaded", reject_command
        )
        result = ctrl_shp.set_values(*parents, values=values)
        assert not result.changed and len(result.unchanged) == 6
        result = ctrl_shp.multiply_values(
            *parents, values={"drawWidth": 1.000000001, "geoRotateY": 1}
        )
        assert not result.changed and len(result.unchanged) == 4
        result = ctrl_shp.negate_values(
            *parents, names=("geoOffsetX", "drawWidth")
        )
        assert not result.changed
        assert [i.name for i in result.unchanged] == ["geoOffsetX"] * 2
        assert [i.name for i in result.skipped] == ["drawWidth"] * 2
        assert not ctrl_shp.set_values(values=values).changed
        assert not ctrl_shp.set_values(*parents, values={}).changed
        assert not ctrl_shp.reset_values(*parents).changed
        with pytest.raises(ValueError, match="unknown"):
            ctrl_shp.reset_values(*parents, names="size", groups="unknown")
    ctrl_shp.add_values(*parents, values={"transparency": 0.2})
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
    result = ctrl_shp.set_values(*parents, values=values)
    assert [item.name for item in result.changed] == ["fin", "fin"]
    assert len(result.skipped) == 8
    for parent in parents:
        cube = ctrl_shp.main_shape(parent)
        assert cube.size.get() == 1.0
        assert cube.drawWidth.get() == 1.0 and cube.geoRotateX.get() == 0.0
        assert cube.drawStyle.get() == 0 and cube.fin.get()


def test_mixed_definitions_checked_once_per_node_type(
    bd_util_nodes, monkeypatch
):
    """一方の版だけに定義の違いがあっても、同じ版の親にだけ判定を適用する。"""
    first, second = _create_pair()
    third, fourth = _create_pair()
    ctrl_shp.set_deformable(second, fourth, deformable=True)
    size = om.MNodeClass("bdCtrlShp_DeformableCube").attribute("size")
    checked = []

    def check_definition(obj, attr):
        """変形版の size だけが非互換な状態を再現する。"""
        checked.append(obj)
        return "型が不一致" if obj == size else None

    monkeypatch.setattr(attribute_edit, "_definition_error", check_definition)
    result = ctrl_shp.set_values(
        first, second, third, fourth, values={"size": 3}
    )
    assert len(checked) == 2
    assert [i.controller_name for i in result.changed] == [first, third]
    assert [i.controller_name for i in result.skipped] == [second, fourth]


def test_locked_and_instanced_bodies_are_excluded(bd_util_nodes):
    """本体ロックやインスタンス共有を親の属性変更で回避しない。"""
    first, second = _create_pair()
    locked, shared = (ctrl_shp.main_shape(p).name for p in (first, second))
    cmds.lockNode(locked, lock=True)
    other = cmds.createNode("transform")
    cmds.parent(shared, other, shape=True, add=True)
    cmds.flushUndo()
    result = ctrl_shp.set_values(first, second, other, values={"size": 2})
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
        ctrl_shp.add_values(first, second, values={"size": 2})
    assert left.size.get() == 1.0 and right.size.get() == 5.0
    cmds.undo()
    assert right.size.get() == 1.0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_command_rechecks_other_main_shapes(bd_util_nodes, monkeypatch):
    """事前確認後に別型の本体が追加されたら、通常版 Cube が先頭でも全件を中止する。"""
    first, second = _create_pair()
    left = ctrl_shp.main_shape(first)
    right = ctrl_shp.main_shape(second)

    def add_sphere():
        """コマンド準備時に2件目だけ本体を複数にする。"""
        cmds.createNode("bdCtrlShp_Sphere", parent=second, skipSelect=True)

    monkeypatch.setattr(
        facade, "ensure_util_commands_plugin_loaded", add_sphere
    )
    with pytest.raises(RuntimeError):
        ctrl_shp.set_values(first, second, values={"size": 3})
    assert left.size.get() == right.size.get() == 1
    assert len(ctrl_shp.shape_state(second).main_shapes) == 2
    cmds.undo()
    assert ctrl_shp.main_shape(second).name == right.name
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
        ctrl_shp.set_values(first, second, values={"size": 3, "drawStyle": 1})
    assert executed == [(3.0, 1), (3.0, 1)]
    assert all(c.size.get() == 1 and c.drawStyle.get() == 0 for c in cubes)
    assert cmds.getAttr(first + ".tx") == 5.0
    cmds.undo()
    assert cmds.getAttr(first + ".tx") == 0.0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
