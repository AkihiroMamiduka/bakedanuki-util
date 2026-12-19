# coding: utf-8
"""異種属性行の値入力を、全件事前検証と一つのUndoで適用する。"""

import math

import pytest
from maya import cmds

from bd_util.maya.ui import (
    MayaArithmeticEdit,
    MayaBoolPlugsBinding,
    MayaBoolValueEdit,
    MayaEnumPlugsBinding,
    MayaEnumValueEdit,
    MayaEditSession,
    MayaFloatPlugsBinding,
    MayaFloatOffsetEdit,
    MayaFloatRoundEdit,
    MayaFloatValueEdit,
    MayaIntPlugsBinding,
    MayaStringPlugsBinding,
    MayaStringValueEdit,
    apply_plugs_values,
    resolve_bool_plug,
    resolve_enum_plug,
    resolve_float_plug,
    resolve_int_plug,
    resolve_string_plug,
)
from bd_util.maya.ui.binding._float_edit import FloatEditUndo
from bd_util.ui import qt


def flush():
    """遅延同期とQObjectの破棄を処理する。"""
    qt.QtCore.QCoreApplication.processEvents()
    qt.QtCore.QCoreApplication.processEvents()
    qt.QtCore.QCoreApplication.sendPostedEvents(
        None, qt.QEvent.Type.DeferredDelete
    )


@pytest.fixture
def scene(new_scene):
    """三つのnodeと監視ownerを用意し、単位とUndo設定を復元する。"""
    owner = qt.QObject()
    nodes = [cmds.createNode("transform") for _ in range(3)]
    units = cmds.currentUnit(q=True, linear=True), cmds.currentUnit(
        q=True, angle=True
    )
    undo_enabled = cmds.undoInfo(q=True, state=True)
    cmds.currentUnit(linear="cm", angle="deg")
    cmds.undoInfo(state=True)
    yield nodes, owner
    owner.deleteLater()
    flush()
    assert FloatEditUndo._active is None
    cmds.currentUnit(linear=units[0], angle=units[1])
    cmds.undoInfo(state=undo_enabled)


def float_binding(nodes, owner, attribute="tx"):
    """同名属性の一行を、各nodeへの入力へ接続する。"""
    return MayaFloatPlugsBinding(
        [resolve_float_plug(node, attribute) for node in nodes], parent=owner
    )


def enum_binding(nodes, owner, attribute="rotateOrder"):
    """同じ定義のenum属性を一行の入力へ接続する。"""
    return MayaEnumPlugsBinding(
        [resolve_enum_plug(node, attribute) for node in nodes], parent=owner
    )


def values(nodes, attribute):
    """対象node群の現在値をMayaの表示単位で読む。"""
    return [cmds.getAttr(f"{node}.{attribute}") for node in nodes]


def test_mixed_types_and_units_share_one_undo(scene):
    """公開単位の異種入力を個別変換し、全行を一回でUndoとRedoする。"""
    nodes, owner = scene
    distance = float_binding(nodes, owner)
    angle = float_binding(nodes, owner, "rx")
    number = float_binding(nodes, owner, "sx")
    visible = MayaBoolPlugsBinding(
        [resolve_bool_plug(node, "visibility") for node in nodes],
        parent=owner,
    )
    rotation_order = enum_binding(nodes, owner)
    cmds.currentUnit(linear="m", angle="rad")
    flush()
    cmds.flushUndo()

    assert apply_plugs_values(
        [
            MayaFloatValueEdit(distance, 500.0),
            MayaFloatValueEdit(angle, 90.0),
            MayaFloatValueEdit(number, 5.0),
            MayaBoolValueEdit(visible, False),
            MayaEnumValueEdit(rotation_order, 5),
        ]
    )
    assert values(nodes, "tx") == pytest.approx([5.0] * 3)
    assert values(nodes, "rx") == pytest.approx([math.pi / 2] * 3)
    assert values(nodes, "sx") == [5.0] * 3
    assert values(nodes, "visibility") == [False] * 3
    assert values(nodes, "rotateOrder") == [5] * 3
    assert distance.value == 500.0
    assert angle.value == pytest.approx(90.0)
    assert not any(
        binding.is_mixed
        for binding in (distance, angle, number, visible, rotation_order)
    )

    cmds.undo()
    flush()
    for attribute in ("tx", "rx", "rotateOrder"):
        assert values(nodes, attribute) == [0] * 3
    for attribute in ("sx", "visibility"):
        assert values(nodes, attribute) == [1] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)
    cmds.redo()
    flush()
    assert distance.value == 500.0
    assert angle.value == pytest.approx(90.0)
    assert number.value == 5.0
    assert visible.value is False
    assert rotation_order.value == 5


def test_string_rows_share_undo_and_reject_nul_before_writing(scene):
    """複数のstring行を一括入力し、NULなら全行を変更しない。"""
    nodes, owner = scene
    for node in nodes:
        for path in ("labelA", "labelB"):
            cmds.addAttr(node, longName=path, dataType="string")
            cmds.setAttr(f"{node}.{path}", "", type="string")
    first = MayaStringPlugsBinding(
        [resolve_string_plug(node, "labelA") for node in nodes],
        parent=owner,
    )
    second = MayaStringPlugsBinding(
        [resolve_string_plug(node, "labelB") for node in nodes],
        parent=owner,
    )
    cmds.flushUndo()
    with pytest.raises(ValueError, match="NUL"):
        apply_plugs_values(
            [
                MayaStringValueEdit(first, "変更"),
                MayaStringValueEdit(second, "不正\x00値"),
            ]
        )
    assert values(nodes, "labelA") == values(nodes, "labelB") == [""] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)

    assert apply_plugs_values(
        [
            MayaStringValueEdit(first, "日本語 😀"),
            MayaStringValueEdit(second, ""),
        ]
    )
    assert values(nodes, "labelA") == ["日本語 😀"] * 3
    cmds.undo()
    assert values(nodes, "labelA") == [""] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_arithmetic_reads_each_plug_before_writing(scene):
    """各実値から公開単位で四則演算し、全行を一度に戻して再適用する。"""
    nodes, owner = scene
    for node, count in zip(nodes, (5, -5, 9)):
        cmds.addAttr(node, ln="count", at="long")
        cmds.setAttr(node + ".count", count)
        cmds.setAttr(node + ".tx", 100 * count)
        cmds.setAttr(node + ".rx", 10 * count)
        cmds.setAttr(node + ".sx", count + 0.125)
    distance = float_binding(nodes, owner)
    angle = float_binding(nodes, owner, "rx")
    scale = float_binding(nodes, owner, "sx")
    integer = MayaIntPlugsBinding(
        [resolve_int_plug(node, "count") for node in nodes], parent=owner
    )
    cmds.currentUnit(linear="m", angle="rad")
    cmds.setAttr(nodes[2] + ".count", lock=True)
    flush()
    cmds.flushUndo()

    assert apply_plugs_values(
        [
            MayaArithmeticEdit(distance, "+=", 50),
            MayaArithmeticEdit(angle, "-=", 10),
            MayaArithmeticEdit(scale, "*=", -2),
            MayaArithmeticEdit(integer, "/=", 2),
        ]
    )
    assert values(nodes, "tx") == pytest.approx([5.5, -4.5, 9.5])
    assert values(nodes, "rx") == pytest.approx(
        [math.radians(v) for v in (40, -60, 80)]
    )
    assert values(nodes, "sx") == [-10.25, 9.75, -18.25]
    assert values(nodes, "count") == [3, -3, 9]
    cmds.undo()
    flush()
    assert values(nodes, "tx") == pytest.approx([5, -5, 9])
    assert values(nodes, "count") == [5, -5, 9]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)
    cmds.redo()
    flush()
    assert values(nodes, "count") == [3, -3, 9]


@pytest.mark.parametrize(
    ("attr_type", "operator", "operand", "error"),
    [
        ("double", "/=", 0, ZeroDivisionError),
        ("double", "*=", 1e308, ValueError),
        ("float", "*=", 1e38, ValueError),
        ("byte", "*=", 100, ValueError),
        ("long", "-=", 0.5, TypeError),
        ("double", "*=", False, TypeError),
    ],
)
def test_invalid_arithmetic_aborts_all_rows(
    scene, attr_type, operator, operand, error
):
    """後続ノードの型固有範囲や演算量が不正なら、先行行も変更しない。"""
    nodes, owner = scene
    for node, initial in zip(nodes, [1, 1, 4]):
        cmds.addAttr(node, ln="number", at=attr_type)
        cmds.setAttr(node + ".number", initial)
    if attr_type in ("byte", "long"):
        binding = MayaIntPlugsBinding(
            [resolve_int_plug(node, "number") for node in nodes], parent=owner
        )
    else:
        binding = float_binding(nodes, owner, "number")
    scale = float_binding(nodes, owner, "sx")
    cmds.flushUndo()
    with pytest.raises(error):
        apply_plugs_values(
            [
                MayaArithmeticEdit(scale, "*=", 0),
                MayaArithmeticEdit(binding, operator, operand),
            ]
        )
    assert values(nodes, "sx") == [1, 1, 1]
    assert values(nodes, "number") == [1, 1, 4]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_arithmetic_rechecks_hard_limits_and_ignores_noop(scene):
    """読み取り専用の後続属性は演算せず、同値の要求は履歴に残さない。"""
    nodes, owner = scene
    for node, initial in zip(nodes, [1, 2, 4]):
        cmds.addAttr(node, ln="limited", at="double", min=0, max=5)
        cmds.setAttr(node + ".limited", initial)
    binding = float_binding(nodes, owner, "limited")
    with pytest.raises(TypeError):
        MayaArithmeticEdit(enum_binding(nodes, owner), "+=", 1)
    cmds.flushUndo()
    assert not apply_plugs_values([MayaArithmeticEdit(binding, "*=", 1)])
    with pytest.raises(ValueError, match="上限"):
        apply_plugs_values([MayaArithmeticEdit(binding, "*=", 2)])
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)
    cmds.setAttr(nodes[2] + ".limited", lock=True)
    assert apply_plugs_values([MayaArithmeticEdit(binding, "*=", 2)])
    assert values(nodes, "limited") == [2, 4, 4]


def test_float_offsets_preserve_each_target_difference_and_share_one_undo(
    scene,
):
    """属性ごとの現在値へ同じ増減量を加え、異なる行も一Undoにまとめる。"""
    nodes, owner = scene
    distance = float_binding(nodes, owner)
    angle = float_binding(nodes, owner, "rx")
    for index, node in enumerate(nodes):
        cmds.setAttr(node + ".tx", index + 1)
        cmds.setAttr(node + ".rx", (index + 1) * 10)
    distance.refresh()
    angle.refresh()
    cmds.flushUndo()
    assert apply_plugs_values(
        [
            MayaFloatOffsetEdit(distance, 2.0),
            MayaFloatOffsetEdit(angle, -5.0),
        ]
    )
    assert values(nodes, "tx") == [3.0, 4.0, 5.0]
    assert values(nodes, "rx") == pytest.approx([5.0, 15.0, 25.0])
    cmds.undo()
    flush()
    assert values(nodes, "tx") == [1.0, 2.0, 3.0]
    assert values(nodes, "rx") == pytest.approx([10.0, 20.0, 30.0])
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_float_offset_range_error_rejects_all_rows(scene):
    """いずれかの対象が増減後に範囲外なら全行を変更しない。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(node, ln="limited", at="double", min=0, max=10)
        cmds.setAttr(node + ".limited", 9)
    distance = float_binding(nodes, owner)
    limited = float_binding(nodes, owner, "limited")
    cmds.flushUndo()
    with pytest.raises(ValueError, match="上限"):
        apply_plugs_values(
            [
                MayaFloatOffsetEdit(distance, 2.0),
                MayaFloatOffsetEdit(limited, 2.0),
            ]
        )
    assert values(nodes, "tx") == [0.0, 0.0, 0.0]
    assert values(nodes, "limited") == [9.0, 9.0, 9.0]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_float_round_preserves_each_target_and_uses_display_units(scene):
    """各nodeの未丸め値を現在単位で四捨五入し、一回でUndoする。"""
    nodes, owner = scene
    for node, number, distance in zip(
        nodes, (1.245, -1.245, 1.234), (124.5, -124.5, 123.4)
    ):
        cmds.setAttr(node + ".sx", number)
        cmds.setAttr(node + ".tx", distance)
    number = float_binding(nodes, owner, "sx")
    distance = float_binding(nodes, owner)
    cmds.currentUnit(linear="m")
    cmds.flushUndo()

    assert apply_plugs_values(
        [MayaFloatRoundEdit(number, 2), MayaFloatRoundEdit(distance, 2)]
    )
    assert values(nodes, "sx") == [1.25, -1.25, 1.23]
    assert values(nodes, "tx") == pytest.approx([1.25, -1.25, 1.23])
    cmds.undo()
    flush()
    assert values(nodes, "sx") == [1.245, -1.245, 1.234]
    assert values(nodes, "tx") == pytest.approx([1.245, -1.245, 1.234])
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_float_round_validates_bounds_and_noop(scene):
    """範囲違反では全体を止め、同値ならUndoを増やさない。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(node, ln="limited", at="double", min=0, max=0.6)
        cmds.setAttr(node + ".limited", 0.6)
        cmds.setAttr(node + ".tx", 1.0)
    distance = float_binding(nodes, owner)
    limited = float_binding(nodes, owner, "limited")
    cmds.flushUndo()
    with pytest.raises(ValueError, match="上限"):
        apply_plugs_values(
            [MayaFloatRoundEdit(distance, 0), MayaFloatRoundEdit(limited, 0)]
        )
    assert values(nodes, "tx") == [1.0] * 3
    assert values(nodes, "limited") == [0.6] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)

    assert not apply_plugs_values([MayaFloatRoundEdit(distance, 2)])
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)
    for invalid in (True, -1, 324):
        with pytest.raises((TypeError, ValueError)):
            apply_plugs_values([MayaFloatRoundEdit(distance, invalid)])
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


@pytest.mark.parametrize("offset", [True, float("inf")])
def test_float_offset_rejects_invalid_delta_before_writing(scene, offset):
    """boolまたは非有限の増減量は、属性値とUndoを変更せず拒否する。"""
    nodes, owner = scene
    distance = float_binding(nodes, owner)
    cmds.flushUndo()
    with pytest.raises((TypeError, ValueError)):
        apply_plugs_values([MayaFloatOffsetEdit(distance, offset)])
    assert values(nodes, "tx") == [0.0, 0.0, 0.0]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_edit_session_groups_repeated_batch_values(scene):
    """連続編集session内の複数回入力を一回のUndoへまとめる。"""
    nodes, owner = scene
    distance = float_binding(nodes, owner)
    session = MayaEditSession(owner, chunk_name="TestBatchSlider")
    cmds.flushUndo()
    session.begin()
    assert apply_plugs_values(
        [MayaFloatValueEdit(distance, 2.0)], edit_session=session
    )
    assert apply_plugs_values(
        [MayaFloatValueEdit(distance, 4.0)], edit_session=session
    )
    session.finish()
    assert values(nodes, "tx") == [4.0, 4.0, 4.0]
    cmds.undo()
    flush()
    assert values(nodes, "tx") == [0.0, 0.0, 0.0]
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_later_range_violation_rejects_every_row_before_writing(scene):
    """後の行の後続対象が範囲外なら、先の行も書き込まない。"""
    nodes, owner = scene
    for index, node in enumerate(nodes):
        cmds.addAttr(
            node,
            ln="limited",
            at="doubleLinear",
            minValue=-10,
            maxValue=10 - index * 3,
        )
    first = float_binding(nodes, owner)
    limited = float_binding(nodes, owner, "limited")
    cmds.flushUndo()
    with pytest.raises(ValueError, match="上限"):
        apply_plugs_values(
            [MayaFloatValueEdit(first, 9), MayaFloatValueEdit(limited, 5)]
        )
    assert values(nodes, "tx") == values(nodes, "limited") == [0] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


@pytest.mark.parametrize("invalid_definition", [False, True])
def test_later_enum_error_rejects_every_row(scene, invalid_definition):
    """enumの未定義入力と途中の定義不一致を、全行の書込み前に拒否する。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(node, ln="mode", at="enum", enumName="Off=0:On=5")
    first = float_binding(nodes, owner)
    mode = enum_binding(nodes, owner, "mode")
    if invalid_definition:
        cmds.addAttr(nodes[1] + ".mode", edit=True, enumName="Off=0:Other=5")
    cmds.flushUndo()
    with pytest.raises(RuntimeError if invalid_definition else ValueError):
        apply_plugs_values(
            [
                MayaFloatValueEdit(first, 9),
                MayaEnumValueEdit(mode, 5 if invalid_definition else 1),
            ]
        )
    assert values(nodes, "tx") == values(nodes, "mode") == [0] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_readonly_followers_skip_and_later_representative_blocks(scene):
    """後続のlockと接続は除外し、別行の代表lockでは全行を停止する。"""
    nodes, owner = scene
    first = float_binding(nodes, owner)
    second = float_binding(nodes, owner, "rx")
    cmds.setAttr(nodes[1] + ".tx", lock=True)
    cmds.connectAttr(nodes[1] + ".ty", nodes[2] + ".tx")
    assert apply_plugs_values(
        [MayaFloatValueEdit(first, 4), MayaFloatValueEdit(second, 8)]
    )
    assert values(nodes, "tx") == [4, 0, 0]
    assert values(nodes, "rx") == [8] * 3
    assert first.is_mixed

    cmds.setAttr(nodes[0] + ".rotate", lock=True)
    cmds.flushUndo()
    with pytest.raises(RuntimeError):
        apply_plugs_values(
            [MayaFloatValueEdit(first, 6), MayaFloatValueEdit(second, 12)]
        )
    assert values(nodes, "tx") == [4, 0, 0]
    assert values(nodes, "rx") == [8] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


@pytest.mark.parametrize("same_binding", [False, True])
def test_duplicate_binding_or_plug_is_rejected_before_writing(
    scene, same_binding
):
    """同じbindingと、別binding内の重複する属性実体を拒否する。"""
    nodes, owner = scene
    first = float_binding(nodes[:2], owner)
    second = first if same_binding else float_binding(nodes[1:], owner)
    cmds.flushUndo()
    with pytest.raises(ValueError):
        apply_plugs_values(
            [MayaFloatValueEdit(first, 4), MayaFloatValueEdit(second, 4)]
        )
    assert values(nodes, "tx") == [0] * 3
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


def test_empty_and_storage_precision_noop_leave_undo_empty(scene):
    """空入力とfloat32格納精度で同値の入力はUndo項目を作らない。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(node, ln="weight", at="float")
    first = float_binding(nodes, owner)
    weight = float_binding(nodes, owner, "weight")
    weight.set_value(0.1)
    cmds.flushUndo()
    assert not apply_plugs_values([])
    assert not apply_plugs_values(
        [MayaFloatValueEdit(first, 0), MayaFloatValueEdit(weight, 0.1)]
    )
    assert cmds.undoInfo(q=True, undoQueueEmpty=True)


@pytest.mark.parametrize("change_definition", [False, True])
def test_later_row_state_change_during_write_restores_previous_rows(
    scene, monkeypatch, change_definition
):
    """先の行の書込み中に後の行が変化したら、直前検証で止めて復旧する。"""
    nodes, owner = scene
    for node in nodes:
        cmds.addAttr(node, ln="mode", at="enum", enumName="Off=0:On=5")
    first = float_binding(nodes, owner)
    mode = enum_binding(nodes, owner, "mode")
    real_set_attr = cmds.setAttr
    changed = False
    mode_writes = []

    def changing_set_attr(path, value):
        """最初の入力に続いて、後の行の代表をlockまたは定義変更する。"""
        nonlocal changed
        if value == 5:
            mode_writes.append(path)
        real_set_attr(path, value)
        if value == 6 and not changed:
            changed = True
            if change_definition:
                cmds.addAttr(
                    nodes[0] + ".mode", edit=True, enumName="Off=0:Other=5"
                )
            else:
                real_set_attr(nodes[0] + ".mode", lock=True)

    monkeypatch.setattr(cmds, "setAttr", changing_set_attr)
    with pytest.raises(ValueError if change_definition else RuntimeError):
        apply_plugs_values(
            [MayaFloatValueEdit(first, 6), MayaEnumValueEdit(mode, 5)]
        )
    assert changed
    assert not mode_writes
    assert values(nodes, "tx") == values(nodes, "mode") == [0] * 3
    assert first.value == 0
    assert not mode.view_model.set_value_command.can_execute
    assert FloatEditUndo._active is None


@pytest.mark.parametrize("restore_fails", [False, True])
def test_later_write_failure_restores_earlier_rows(
    scene, monkeypatch, restore_fails
):
    """後の行で書込み後に失敗しても全行を復旧し、復旧失敗も通知する。"""
    nodes, owner = scene
    first = float_binding(nodes, owner)
    second = float_binding(nodes, owner, "rx")
    first.set_value(2)
    second.set_value(3)
    real_set_attr = cmds.setAttr
    failed = False

    def failing_set_attr(path, value):
        """後の行を一つ変更した直後と、指定時だけ復旧で失敗させる。"""
        nonlocal failed
        if restore_fails and failed and value == 2:
            raise RuntimeError("restore failed")
        real_set_attr(path, value)
        if value == 8 and not failed:
            failed = True
            raise RuntimeError("write failed")

    monkeypatch.setattr(cmds, "setAttr", failing_set_attr)
    with pytest.raises(
        ExceptionGroup if restore_fails else RuntimeError
    ) as captured:
        apply_plugs_values(
            [MayaFloatValueEdit(first, 6), MayaFloatValueEdit(second, 8)]
        )
    expected_first = [6 if restore_fails else 2] * 3
    assert values(nodes, "tx") == expected_first
    assert values(nodes, "rx") == pytest.approx([3] * 3)
    assert first.value == expected_first[0]
    assert second.value == pytest.approx(3)
    if restore_fails:
        assert isinstance(captured.value, ExceptionGroup)
        errors = [str(error) for error in captured.value.exceptions]
        assert any("write failed" in error for error in errors)
        assert any("restore failed" in error for error in errors)
    assert FloatEditUndo._active is None

    # 失敗後の別操作が未終了chunkへ巻き込まれないことを確認する
    monkeypatch.setattr(cmds, "setAttr", real_set_attr)
    cmds.setAttr(nodes[0] + ".ty", 9)
    cmds.undo()
    assert cmds.getAttr(nodes[0] + ".ty") == 0
    assert values(nodes, "tx") == expected_first
