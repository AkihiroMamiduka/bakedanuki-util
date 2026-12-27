# coding: utf-8
"""各形状の一括編集・初期化と変更履歴を実ノードで検証する。"""

import math

import pytest
from maya import cmds

import bd_util as bdu
from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _cube(parent, kind="transform"):
    """親と、その名前から識別できる通常版 Cube を作成する。"""
    cmds.createNode(kind, name=parent)
    return cmds.createNode(
        "bdCtrlShp_Cube", name=parent + "Body", parent=parent
    )


@pytest.mark.parametrize("shape_type", ctrl_shp.editable_shape_names())
@pytest.mark.parametrize("deformable", [False, True])
def test_all_attributes_and_group_defaults_in_another_namespace(
    bd_util_nodes, shape_type, deformable
):
    """別リグの同名ノードを維持し、通常版・変形版の全共通区画を変更・初期化する。"""
    for ns in ("A", "B"):
        cmds.namespace(add=ns)
        _cube(ns + ":arm")
    ctrl_shp.set_shape("B:arm", shape_type=shape_type, deformable=deformable)
    left = ctrl_shp.main_shape("A:arm")
    right = ctrl_shp.main_shape("B:arm")
    defaults = ctrl_shp.get_values(left)
    groups = ctrl_shp.attribute_groups(shape_type)
    values = {}
    for group in groups:
        for attr in group.attributes:
            value = attr.default_value
            if attr.enum_items:
                value = next(i for i, _ in attr.enum_items if i != value)
            elif isinstance(value, bool):
                value = not value
            elif isinstance(value, int):
                value += 1
            elif attr.max_value is not None:
                value = 0.25
            else:
                value += 0.5
            values[attr.name] = value

    cmds.namespace(set=":A")
    try:
        cmds.namespace(relativeNames=True)
        cmds.flushUndo()
        original = ctrl_shp.get_values(right)
        expected = {**original, **values}
        edit = ctrl_shp.set_values(":B:arm", values=values)
        assert {item.name for item in edit.changed} == set(original) - {
            "deformType"
        }
        assert not edit.skipped and not edit.unchanged
        assert all(item.controller_name == "B:arm" for item in edit.changed)
        assert ctrl_shp.get_values(right) == pytest.approx(expected)
        reset = ctrl_shp.reset_values(
            ":B:arm", groups=(g.name for g in groups)
        )
        assert reset.changed == edit.changed
        assert not reset.skipped
        assert ctrl_shp.get_values(right) == original
        assert ctrl_shp.get_values(left) == defaults
        cmds.undo()
        assert ctrl_shp.get_values(right) == pytest.approx(expected)
        cmds.undo()
        assert ctrl_shp.get_values(right) == original
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    finally:
        cmds.namespace(relativeNames=False)
        cmds.namespace(set=":")


def test_corner_width_reset_after_reload(bd_util_nodes, tmp_path):
    """保存した両版の幅を読み戻し、Axis と Corner を個別に初期化する。"""
    widths = {"arm": 0.375, "hand": 0.625}
    for name, width in widths.items():
        cmds.createNode("transform", name=name)
        ctrl_shp.set_shape(
            name, shape_type="ColorCornerCube", deformable=name == "hand"
        )
        ctrl_shp.set_values(
            name, values={"cornerWidth": width, "axisSwap": True, "fin": True}
        )

    # 保存前のノードを参照せず、新しいシーンの設定だけを照合する
    path = str(tmp_path / "corner.ma")
    cmds.file(rename=path)
    cmds.file(save=True, type="mayaAscii", force=True)
    cmds.file(new=True, force=True)
    cmds.file(path, open=True, force=True)

    def check(*, swapped: bool, reset: bool) -> None:
        """初期化していない区画や別の本体に値が混ざらないことを確認する。"""
        for name, width in widths.items():
            shape = ctrl_shp.main_shape(name)
            values = ctrl_shp.get_values(
                shape, "axisSwap", "cornerWidth", "fin"
            )
            assert values == {
                "axisSwap": swapped,
                "cornerWidth": 0.2 if reset else width,
                "fin": True,
            }

    check(swapped=True, reset=False)
    ctrl_shp.reset_values(*widths, groups="Axis")
    check(swapped=False, reset=False)
    ctrl_shp.reset_values(*widths, groups="Corner")
    check(swapped=False, reset=True)
    cmds.undo()
    check(swapped=False, reset=False)


def test_arc_specific_part_item_with_mixed_shapes(bd_util_nodes):
    """一部の形状にだけ存在する列挙項目を適用し、範囲外の入力は全体を止める。"""
    parents = ("body", "gear", "arc", "cross")
    for name, shape in zip(
        parents, ("Cube", "Gear", "ArcRadial", "CrossArcAxial"), strict=True
    ):
        cmds.createNode("transform", name=name)
        ctrl_shp.set_shape(name, shape_type=shape)
    cmds.flushUndo()
    values = {"partType": 2, "rootSize": 3.0}
    result = ctrl_shp.set_values(*parents, values=values)
    assert [
        (i.controller_name, i.name, i.applies) for i in result.skipped
    ] == [
        ("body", "partType", False),
        ("gear", "partType", False),
    ]
    assert ctrl_shp.get_controller_values(*parents, names=tuple(values)) == {
        "|body": {"partType": 0, "rootSize": 3.0},
        "|gear": {"rootSize": 3.0},
        "|arc": values,
        "|cross": values,
    }
    cmds.undo()
    with pytest.raises(ValueError, match="partType"):
        ctrl_shp.set_values("body", values=values)
    with pytest.raises(ValueError, match="partType"):
        ctrl_shp.set_values(*parents, values={"rootSize": 4.0, "partType": 3})
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 対応する親だけがロック中でも、他の共通属性の編集までは止めない
    cmds.setAttr("arcBDMainShape.partType", lock=True)
    result = ctrl_shp.set_values("body", "arc", values=values)
    assert [(i.controller_name, i.applies) for i in result.skipped] == [
        ("body", False),
        ("arc", True),
    ]
    assert [i.name for i in result.changed] == ["rootSize", "rootSize"]


def test_batch_edits_preserve_order_selection_and_history(bd_util_nodes):
    """同じ親を異なる方法で指定しても各値へ一度だけ加減し、一括で戻す。"""
    arm = _cube("arm")
    hand = _cube("hand", "joint")
    cmds.setAttr(arm + ".size", 2.0)
    cmds.setAttr(hand + ".geoScaleX", 0.75)
    joint = bdu.Nodes().existing.joint("hand")
    targets = (joint, "arm", joint.m_obj, "|arm")
    cmds.select("arm", "hand", replace=True)
    cmds.flushUndo()

    # 事前照会では属性の指定順を保ち、選択や履歴に影響しない
    items = ctrl_shp.attribute_editability(
        *targets, names=("size", "geoScaleX", "size")
    )
    assert [(i.controller_path, i.name) for i in items] == [
        ("|hand", "size"),
        ("|hand", "geoScaleX"),
        ("|arm", "size"),
        ("|arm", "geoScaleX"),
    ]
    assert all(i.editable and i.reason is None for i in items)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    result = ctrl_shp.add_values(
        *targets, values={"size": 0.25, "geoScaleX": -0.5}
    )
    assert result.changed == items
    assert not result.unchanged and not result.skipped
    assert cmds.getAttr(hand + ".size") == 1.25
    assert cmds.getAttr(arm + ".size") == 2.25
    assert cmds.getAttr(hand + ".geoScaleX") == 0.25
    assert cmds.getAttr(arm + ".geoScaleX") == 0.5
    assert cmds.getAttr(arm + ".geoScaleY") == 1.0
    assert cmds.ls(selection=True) == ["arm", "hand"]
    cmds.undo()
    assert cmds.getAttr(hand + ".size") == 1.0
    assert cmds.getAttr(arm + ".size") == 2.0
    assert cmds.getAttr(hand + ".geoScaleX") == 0.75
    assert cmds.getAttr(arm + ".geoScaleX") == 1.0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert cmds.getAttr(arm + ".geoScaleX") == 0.5
    assert cmds.getAttr(hand + ".geoScaleX") == 0.25
    assert cmds.ls(selection=True) == ["arm", "hand"]

    # 片方が既に指定値なら変更された親だけを履歴に含める
    result = ctrl_shp.set_values(*targets, values={"size": 1.25})
    assert [i.controller_name for i in result.changed] == ["arm"]
    assert [i.controller_name for i in result.unchanged] == ["hand"]
    assert cmds.getAttr(arm + ".size") == cmds.getAttr(hand + ".size") == 1.25
    cmds.undo()
    assert cmds.getAttr(arm + ".size") == 2.25
    assert cmds.getAttr(hand + ".size") == 1.25


def test_multiply_uses_each_value_and_records_one_undo(bd_util_nodes):
    """親ごとの実値に負・小数・ゼロの倍率を掛け、変更分を一度で戻す。"""
    _cube("arm")
    hand = _cube("hand", "joint")
    arm_values = {
        "geoScaleX": 2.0,
        "drawWidth": 3.0,
        "overrideColor": 5,
        "transparency": 0.75,
    }
    hand_values = {
        "geoScaleX": -3.0,
        "drawWidth": 2.0,
        "overrideColor": 3,
        "transparency": 0.0,
    }
    ctrl_shp.set_values("arm", values=arm_values)
    ctrl_shp.set_values("hand", values=hand_values)
    cmds.setAttr(hand + ".drawWidth", lock=True)
    cmds.flushUndo()

    factors = {
        "geoScaleX": -1.5,
        "drawWidth": 1.5,
        "overrideColor": 0.5,
        "transparency": 0,
    }
    result = ctrl_shp.multiply_values("arm", "hand", "arm", values=factors)
    assert len(result.changed) == 6
    assert [(i.controller_name, i.name) for i in result.unchanged] == [
        ("hand", "transparency")
    ]
    assert [(i.controller_name, i.name) for i in result.skipped] == [
        ("hand", "drawWidth")
    ]

    # 整数の 2.5 と 1.5 はいずれも 0 から遠い方へ丸める
    def read_values():
        """親ごとに編集した属性だけを指定順で読み直す。"""
        return [
            ctrl_shp.get_values(ctrl_shp.main_shape(p), *factors)
            for p in ("arm", "hand")
        ]

    expected = [
        dict(
            arm_values,
            geoScaleX=-3,
            drawWidth=4.5,
            overrideColor=3,
            transparency=0,
        ),
        dict(hand_values, geoScaleX=4.5, overrideColor=2),
    ]
    assert read_values() == expected
    cmds.undo()
    assert read_values() == [arm_values, hand_values]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert read_values() == expected


def test_multiply_color_rounds_decimal_midpoint(bd_util_nodes):
    """小数の倍率が二進表現で中間値を下回っても、共通入力欄と同じ色番号にする。"""
    _cube("arm")
    ctrl_shp.set_values("arm", values={"overrideColor": 25})
    ctrl_shp.multiply_values("arm", values={"overrideColor": 0.58})
    assert ctrl_shp.main_shape("arm").overrideColor.get() == 15


def test_divide_rounds_each_quotient_and_records_one_undo(bd_util_nodes):
    """親ごとの実値を割り、整数の商が中間値なら 0 から遠い方へ丸める。"""
    _cube("arm")
    _cube("hand", "joint")
    ctrl_shp.set_values("arm", values={"geoOffsetX": 5, "overrideColor": 3})
    ctrl_shp.set_values("hand", values={"geoOffsetX": -8, "overrideColor": 9})
    arm = ctrl_shp.main_shape("arm")
    hand = ctrl_shp.main_shape("hand")
    cmds.flushUndo()

    # 逆数の乗算では 3 ÷ 6 が 0.5 をわずかに下回る場合がある
    result = ctrl_shp.divide_values(
        "arm", "hand", values={"geoOffsetX": -2.0, "overrideColor": 6}
    )
    assert len(result.changed) == 4
    assert not result.unchanged and not result.skipped
    assert arm.geoOffsetX.get() == -2.5 and hand.geoOffsetX.get() == 4
    assert arm.overrideColor.get() == 1 and hand.overrideColor.get() == 2

    # 親や属性が複数でも一度に戻し、同じ商を再適用する
    cmds.undo()
    assert arm.geoOffsetX.get() == 5 and hand.geoOffsetX.get() == -8
    assert arm.overrideColor.get() == 3 and hand.overrideColor.get() == 9
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert arm.geoOffsetX.get() == -2.5 and hand.geoOffsetX.get() == 4
    assert arm.overrideColor.get() == 1 and hand.overrideColor.get() == 2


def test_reset_selected_names_and_groups_once(bd_util_nodes):
    """グループと重複する個別指定をまとめ、除外した項目は維持する。"""
    shape = _cube("arm")
    values = {
        "axis1": 5,
        "axis2": 0,
        "axisSwap": True,
        "drawStyle": 1,
        "transparency": 1.0,
        "size": 2.0,
    }
    ctrl_shp.set_values("arm", values=values)
    cmds.setAttr(shape + ".axis2", lock=True)
    cmds.flushUndo()

    result = ctrl_shp.reset_values(
        "arm", names=("axis1", "transparency"), groups="Axis"
    )
    assert sorted(i.name for i in result.changed) == [
        "axis1",
        "axisSwap",
        "transparency",
    ]
    assert [i.name for i in result.skipped] == ["axis2"]
    assert cmds.getAttr(shape + ".axis2", lock=True)
    assert cmds.getAttr(shape + ".axis2") == 0
    assert cmds.getAttr(shape + ".axis1") == 0
    assert not cmds.getAttr(shape + ".axisSwap")
    assert cmds.getAttr(shape + ".transparency") == 0.0
    assert cmds.getAttr(shape + ".drawStyle") == 1
    assert cmds.getAttr(shape + ".size") == 2.0
    cmds.undo()
    assert {k: cmds.getAttr(f"{shape}.{k}") for k in values} == values
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_edit_rechecks_locks_and_inputs_but_keeps_outputs(bd_util_nodes):
    """事前照会後のロックと入力だけを除外し、出力元の編集を許可する。"""
    shape = _cube("arm")
    driver = cmds.createNode("transform")
    driven = cmds.createNode("transform")
    names = ("overrideColorR", "overrideColorG", "overrideColorB")
    assert all(
        i.editable for i in ctrl_shp.attribute_editability("arm", names=names)
    )
    cmds.setAttr(shape + ".overrideColorR", lock=True)
    cmds.setAttr(driver + ".overrideColorG", 0.25)
    incoming = (driver + ".overrideColorG", shape + ".overrideColorG")
    outgoing = (shape + ".overrideColorB", driven + ".overrideColorB")
    cmds.connectAttr(*incoming)
    cmds.connectAttr(*outgoing)
    cmds.flushUndo()

    result = ctrl_shp.set_values("arm", values=dict.fromkeys(names, 0.75))
    assert [i.name for i in result.changed] == ["overrideColorB"]
    assert [i.name for i in result.skipped] == [
        "overrideColorR",
        "overrideColorG",
    ]
    assert all(i.reason and not i.editable for i in result.skipped)
    assert cmds.getAttr(shape + ".overrideColorR", lock=True)
    assert cmds.getAttr(shape + ".overrideColorR") == 0.0
    assert cmds.isConnected(*incoming)
    assert cmds.getAttr(shape + ".overrideColorG") == 0.25
    assert cmds.isConnected(*outgoing)
    assert cmds.getAttr(driven + ".overrideColorB") == 0.75
    cmds.undo()
    assert cmds.getAttr(driven + ".overrideColorB") == 0.0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_compound_lock_and_connection_exclude_children(bd_util_nodes):
    """複合親の制約を子で確認し、全件除外の操作を履歴に加えない。"""
    shape = _cube("arm")
    driver = cmds.createNode("transform")
    incoming = (driver + ".overrideColorRGB", shape + ".overrideColorRGB")
    cmds.connectAttr(*incoming)
    cmds.setAttr(shape + ".geoRotate", lock=True)
    cmds.flushUndo()
    values = {"overrideColorR": 0.5, "geoRotateZ": 90.0}
    items = ctrl_shp.attribute_editability("arm", names=tuple(values))
    result = ctrl_shp.set_values("arm", values=values)
    assert len(items) == 2 and all(not i.editable for i in items)
    assert result.skipped == items and not result.changed
    assert cmds.isConnected(*incoming)
    assert cmds.getAttr(shape + ".geoRotate", lock=True)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_mixed_controllers_only_edit_main_with_focus(bd_util_nodes, tmp_path):
    """参照・本体なし・複数を除外し、補助と同名の属性も両版の本体だけ編集する。"""
    path = str(tmp_path / "rig.ma")
    _cube("arm")
    cmds.select("arm", replace=True)
    cmds.file(path, force=True, type="mayaAscii", exportSelected=True)
    cmds.file(new=True, force=True)
    cmds.file(path, reference=True, namespace="ref")
    body = _cube("arm")
    focus = cmds.createNode("bdCtrlShp_FocusBoundingBox", parent="arm")
    cmds.createNode("transform", name="empty")
    _cube("multiple")
    cmds.createNode("bdCtrlShp_Cube", parent="multiple")
    for kind in ("DeformableSphere", "Sphere"):
        parent = cmds.createNode("transform", name=kind)
        cmds.createNode(f"bdCtrlShp_{kind}", parent=parent)
    excluded = ("ref:arm", "empty", "multiple")
    targets = ("arm", "DeformableSphere", "Sphere")
    children = cmds.listRelatives("arm", children=True)
    cmds.flushUndo()

    result = ctrl_shp.set_values(*targets, *excluded, values={"axis1": 4})
    assert tuple(i.controller_name for i in result.changed) == targets
    assert tuple(i.controller_name for i in result.skipped) == excluded
    assert all(i.name == "axis1" and i.reason for i in result.skipped)
    assert cmds.getAttr(body + ".axis1") == 4
    assert cmds.getAttr(focus + ".axis1") == 0
    assert cmds.getAttr("ref:armBody.axis1") == 0
    assert cmds.getAttr("multipleBody.axis1") == 0
    assert cmds.listRelatives("arm", children=True) == children
    assert ctrl_shp.preview_shape("arm", shape_type=None).would_change
    cmds.undo()
    assert cmds.getAttr(body + ".axis1") == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_mixed_cube_drags_keep_deformation_inputs(bd_util_nodes):
    """両版をまとめてドラッグし、変形接続やロック付きの属性を維持する。"""
    arm = _cube("arm")
    _cube("hand")
    ctrl_shp.set_deformable("hand", deformable=True)
    hand = ctrl_shp.main_shape("hand").name
    driver = cmds.createNode("transform", name="driver")
    incoming = (driver + ".scale", hand + ".deformScale")
    cmds.connectAttr(*incoming)
    cmds.setAttr(hand + ".deformType", 1)
    cmds.setAttr(hand + ".drawWidth", lock=True)
    cmds.setAttr(hand + ".size", 2)
    cmds.flushUndo()

    drag = ctrl_shp.ValueDragEdit("arm", "hand", names=("size", "drawWidth"))
    drag.preview_deltas({"size": 1, "drawWidth": 1})
    assert cmds.getAttr(hand + ".size") == 3
    assert cmds.getAttr(hand + ".drawWidth") == 1
    assert cmds.getAttr(arm + ".drawWidth") == 2
    drag.cancel()
    assert cmds.getAttr(arm + ".drawWidth") == 1
    scale = ctrl_shp.ValueScaleEdit("hand", "arm", names="size")
    scale.preview(2)
    assert len(scale.commit().changed) == 2
    assert cmds.getAttr(hand + ".size") == 4
    assert cmds.getAttr(arm + ".size") == 2
    cmds.undo()
    assert cmds.getAttr(hand + ".size") == 2
    assert cmds.getAttr(arm + ".size") == 1

    # 変形専用の項目を含むときは共通属性も変更しない
    for name in ("deformType", "deformScaleX"):
        with pytest.raises(ValueError, match=name):
            ctrl_shp.set_values("hand", values={"size": 3, name: 0})
    with pytest.raises(ValueError, match="Deform"):
        ctrl_shp.reset_values("hand", groups="Deform")
    assert cmds.getAttr(hand + ".size") == 2
    assert cmds.getAttr(hand + ".deformType") == 1
    assert cmds.isConnected(*incoming)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_distance_and_angle_edits_always_use_cm_and_degrees(bd_util_nodes):
    """表示単位にかかわらず入力と加減量は cm と度、倍率は単位なしで扱う。"""
    shape = _cube("arm")
    linear = cmds.currentUnit(query=True, linear=True)
    angle = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(linear="mm", angle="rad")
        ctrl_shp.set_values(
            "arm", values={"geoOffsetX": 1.5, "geoRotateY": 30.0}
        )
        ctrl_shp.add_values(
            "arm", values={"geoOffsetX": -0.5, "geoRotateY": 15.0}
        )
        assert cmds.getAttr(shape + ".geoOffsetX") == pytest.approx(10.0)
        assert cmds.getAttr(shape + ".geoRotateY") == pytest.approx(
            math.pi / 4
        )
        ctrl_shp.multiply_values(
            "arm", values={"geoOffsetX": 0.5, "geoRotateY": -2}
        )
        assert cmds.getAttr(shape + ".geoOffsetX") == pytest.approx(5.0)
        assert cmds.getAttr(shape + ".geoRotateY") == pytest.approx(
            -math.pi / 2
        )
    finally:
        cmds.currentUnit(linear=linear, angle=angle)


@pytest.mark.parametrize(
    "operation, operand, expected",
    [
        (ctrl_shp.set_values, 0.5, 0.5),
        (ctrl_shp.add_values, 0.25, 0.75),
        (ctrl_shp.multiply_values, 2, 1.0),
        (ctrl_shp.divide_values, 2, 0.25),
    ],
)
def test_linked_values_are_absolute_and_opt_in(
    bd_util_nodes, operation, operand, expected
):
    """明示した連動値だけを演算せずに適用し、同値の再入力でも一度で戻す。"""
    _cube("arm")
    cube = ctrl_shp.main_shape("arm")
    linked = {"overrideEnabled": True, "overrideRGBColors": True}
    ctrl_shp.set_values("arm", values={"overrideColorA": 0.5})
    before = ctrl_shp.get_values(cube, "overrideColorA", *linked)
    assert before == {
        "overrideColorA": 0.5,
        "overrideEnabled": False,
        "overrideRGBColors": False,
    }
    cmds.flushUndo()

    result = operation(
        "arm", values={"overrideColorA": operand}, linked_values=linked
    )
    assert not result.skipped
    assert {item.name for item in result.changed} >= set(linked)
    after = {"overrideColorA": expected, **linked}
    assert ctrl_shp.get_values(cube, *before) == after
    cmds.undo()
    assert ctrl_shp.get_values(cube, *before) == before
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert ctrl_shp.get_values(cube, *before) == after


def test_linked_values_require_editable_targets_per_cube(bd_util_nodes):
    """色を変えられない本体と、必要なモードに切り替えられない本体を除く。"""
    arm, hand, leg = (_cube(name) for name in ("arm", "hand", "leg"))
    cmds.setAttr(arm + ".overrideColor", lock=True)
    cmds.setAttr("hand.overrideRGBColors", True)
    incoming = ("hand.overrideRGBColors", hand + ".overrideRGBColors")
    cmds.connectAttr(*incoming)
    # すでに必要なモードなら、ロックを解除せずに色を適用できる
    cmds.setAttr(leg + ".overrideRGBColors", lock=True)
    cmds.flushUndo()
    result = ctrl_shp.set_values(
        "arm",
        "hand",
        "leg",
        values={"overrideColor": 17},
        linked_values={"overrideEnabled": True, "overrideRGBColors": False},
    )
    assert {item.controller_name for item in result.changed} == {"leg"}
    assert [i.controller_name for i in result.skipped] == ["arm", "hand"]
    for shape in (arm, hand):
        assert not cmds.getAttr(shape + ".overrideEnabled")
        assert cmds.getAttr(shape + ".overrideColor") == 0
    assert cmds.isConnected(*incoming)
    assert cmds.getAttr(leg + ".overrideRGBColors", lock=True)
    assert cmds.getAttr(leg + ".overrideEnabled")
    assert cmds.getAttr(leg + ".overrideColor") == 17


def test_linked_values_reject_overlapping_names(bd_util_nodes):
    """演算対象を連動値にも指定した場合は、仮反映や変更前に拒否する。"""
    _cube("arm")
    values = {"overrideColor": 5}
    cmds.flushUndo()
    with pytest.raises(ValueError):
        ctrl_shp.add_values("arm", values=values, linked_values=values)
    with pytest.raises(ValueError):
        ctrl_shp.ValueDragEdit("arm", names=values, linked_values=values)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_restore_edited_shape_and_both_color_modes(bd_util_nodes):
    """親を変えず、両方の色と表示タイプを含めて本体を再作成する。"""
    shape = _cube("arm")
    cmds.setAttr("arm.overrideEnabled", True)
    cmds.setAttr("arm.overrideColor", 12)
    values = {
        "overrideEnabled": True,
        "overrideRGBColors": True,
        "overrideColor": 31,
        "overrideColorR": 0.25,
        "overrideColorA": 0.5,
        "overrideDisplayType": 1,
        "drawWidth": 3.0,
        "geoScaleY": 1.5,
    }
    ctrl_shp.set_values("arm", values=values)
    ctrl_shp.set_values("arm", values={"overrideRGBColors": False})
    ctrl_shp.set_values("arm", values={"overrideRGBColors": True})
    assert {k: cmds.getAttr(f"{shape}.{k}") for k in values} == values
    saved = ctrl_shp.capture_main_settings(ctrl_shp.main_shape("arm"))
    ctrl_shp.set_shape("arm", shape_type=None)
    ctrl_shp.set_shape("arm", shape_type="Cube", main_settings={"|arm": saved})
    assert {k: cmds.getAttr(f"{shape}.{k}") for k in values} == values
    assert cmds.getAttr("arm.overrideColor") == 12


def test_display_type_survives_disabled_override_and_reload(
    bd_util_nodes, tmp_path
):
    """上書き無効時の色と表示タイプを変形版への切り替えと再読込後も保つ。"""
    _cube("arm")
    colors = {
        "overrideRGBColors": True,
        "overrideColor": 14,
        "overrideColorR": 0.25,
    }
    ctrl_shp.set_values("arm", values=colors)
    body = ctrl_shp.main_shape("arm")
    before = dict(colors, overrideEnabled=False, overrideDisplayType=0)
    assert ctrl_shp.get_values(body, *before) == before

    # 表示タイプと上書きの有効化を一度に取り消し、色を維持する
    cmds.flushUndo()
    ctrl_shp.set_values(
        "arm",
        values={"overrideDisplayType": 2},
        linked_values={"overrideEnabled": True},
    )
    enabled = dict(colors, overrideEnabled=True, overrideDisplayType=2)
    assert ctrl_shp.get_values(body, *enabled) == enabled
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert ctrl_shp.get_values(body, *before) == before
    cmds.redo()
    assert ctrl_shp.get_values(body, *enabled) == enabled

    # 上書きが無効でも表示に使う値は次の本体に引き継ぐ
    ctrl_shp.set_values("arm", values={"overrideEnabled": False})
    disabled = dict(enabled, overrideEnabled=False)
    assert ctrl_shp.get_values(body, *disabled) == disabled
    ctrl_shp.set_deformable("arm", deformable=True)
    deformed = ctrl_shp.main_shape("arm")
    assert ctrl_shp.get_values(deformed, *disabled) == disabled
    assert cmds.nodeType(deformed.name) == "bdCtrlShp_DeformableCube"

    # Maya ASCII からノードを引き直し、色は維持したまま通常表示に戻す
    path = str(tmp_path / "override.ma")
    cmds.file(rename=path)
    cmds.file(save=True, type="mayaAscii", force=True)
    cmds.file(new=True, force=True)
    cmds.file(path, open=True, force=True)
    restored = ctrl_shp.main_shape("arm")
    assert ctrl_shp.get_values(restored, *disabled) == disabled
    ctrl_shp.reset_values("arm", names="overrideDisplayType")
    assert ctrl_shp.get_values(restored, *before) == before
