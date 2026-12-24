# coding: utf-8
"""本体とフォーカスに同名の属性がある状態で編集対象と履歴を検証する。"""

import pytest
from maya import cmds

from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


@pytest.fixture
def parents(bd_util_nodes):
    """通常版と変形版を組み合わせ、片方だけ本体を先頭に配置する。"""
    names = ("arm", "hand")
    for name in names:
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape(*names, shape_type="Cube")
    ctrl_shp.set_deformable("arm", deformable=True)
    ctrl_shp.set_focus(*names, enabled=True)
    ctrl_shp.set_deformable("hand", role="focus", deformable=True)
    cmds.reorder("handBDFocusBBShape", back=True)
    ctrl_shp.set_values(*names, values={"offset1P": 11})
    cmds.flushUndo()
    return names


def _offsets(names):
    """通常版と変形版のフォーカスだけから正側の距離を取得する。"""
    return [ctrl_shp.focus_bounding_box(p).offset1P.get() for p in names]


def test_all_focus_values_and_reset(parents):
    """9項目の変更と区画の初期化が本体や変形設定、標準の可視性に影響しない。"""
    before = ctrl_shp.capture_settings(*parents)
    values = {"showShape": True, "axis1": 1, "axis2": 4}
    for i in (1, 2, 3):
        values[f"offset{i}P"] = i
        values[f"offset{i}N"] = -i
    result = ctrl_shp.set_values(*parents, role="focus", values=values)
    assert len(result.changed) == 18
    for item in ctrl_shp.capture_settings(*parents):
        assert dict(item.focus.values) == values
        assert cmds.getAttr(item.focus.name + ".visibility")
    after = ctrl_shp.capture_settings(*parents)
    for old, new in zip(before, after, strict=True):
        assert old.main == new.main
        assert old.focus.deformation == new.focus.deformation
    ctrl_shp.reset_values(
        *parents, role="focus", groups=("Display", "Axis", "Offset")
    )
    assert ctrl_shp.capture_settings(*parents) == before
    cmds.undo()
    assert ctrl_shp.capture_settings(*parents) == after
    cmds.undo()
    assert ctrl_shp.capture_settings(*parents) == before
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert ctrl_shp.capture_settings(*parents) == after


def test_focus_calculations(parents):
    """各親の開始値から加算、乗算、除算と正負反転を行う。"""
    ctrl_shp.set_values("hand", role="focus", values={"offset1P": -1.5})
    ctrl_shp.add_values(*parents, role="focus", values={"offset1P": 0.5})
    assert _offsets(parents) == [1, -1]
    ctrl_shp.multiply_values(*parents, role="focus", values={"offset1P": 3})
    ctrl_shp.divide_values(*parents, role="focus", values={"offset1P": 2})
    assert _offsets(parents) == [1.5, -1.5]
    assert ctrl_shp.can_negate_values(*parents, role="focus", names="offset1P")
    ctrl_shp.negate_values(*parents, role="focus", names="offset1P")
    assert _offsets(parents) == [-1.5, 1.5]
    assert all(ctrl_shp.main_shape(p).offset1P.get() == 11 for p in parents)


def test_focus_editability(parents):
    """未作成、重複、属性とノードのロックを除外し、同名の本体に書き込まない。"""
    for name in ("absent", "duplicate"):
        cmds.createNode("transform", name=name)
    ctrl_shp.set_shape("absent", "duplicate", shape_type="Cube")
    for _ in range(2):
        cmds.createNode("bdCtrlShp_FocusBoundingBox", parent="duplicate")
    cmds.setAttr("armBDFocusBBShape.offset1P", lock=True)
    cmds.lockNode("handBDFocusBBShape", lock=True)
    cmds.flushUndo()
    names = (*parents, "absent", "duplicate")
    items = ctrl_shp.attribute_editability(
        *names, names="offset1P", role="focus"
    )
    assert not any(item.editable for item in items)
    assert len({item.reason for item in items}) == 4
    assert not ctrl_shp.can_negate_values(
        *names, names="offset1P", role="focus"
    )
    result = ctrl_shp.set_values(*names, role="focus", values={"offset1P": 5})
    assert result.skipped == items
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.lockNode("handBDFocusBBShape", lock=False)
    assert all(ctrl_shp.main_shape(p).offset1P.get() == 11 for p in parents)


def test_wrong_role_or_group(parents):
    """未知の役割や役割の違う属性・区画の入力は編集前に拒否する。"""
    with pytest.raises(ValueError):
        ctrl_shp.set_values(*parents, role="other", values={"offset1P": 1})
    for name in ("axisSwap", "deformType", "visibility"):
        with pytest.raises(ValueError):
            ctrl_shp.set_values(*parents, role="focus", values={name: 1})
    with pytest.raises(ValueError):
        ctrl_shp.reset_values(*parents, role="focus", groups="Transform")
    with pytest.raises(ValueError):
        ctrl_shp.set_values(*parents, values={"showShape": True})
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_focus_drag(parents):
    """仮反映の取消、確定と Undo で数値・列挙・真偽値の対象を維持する。"""
    start = ctrl_shp.capture_settings(*parents)
    drag = ctrl_shp.ValueDragEdit(*parents, role="focus", names="offset1P")
    drag.preview_deltas({"offset1P": 0.25})
    assert _offsets(parents) == [0.75, 0.75]
    drag.cancel()
    assert ctrl_shp.capture_settings(*parents) == start
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    scale = ctrl_shp.ValueScaleEdit(*parents, role="focus", names="offset1P")
    scale.preview(3)
    scale.commit()
    assert _offsets(parents) == [1.5, 1.5]
    axis = ctrl_shp.ValueDragEdit(*parents, role="focus", names="axis1")
    axis.preview_steps(1)
    axis.commit()
    frame = ctrl_shp.ValueDragEdit(*parents, role="focus", names="showShape")
    frame.preview_bool(True)
    frame.commit()
    for old, new in zip(
        start, ctrl_shp.capture_settings(*parents), strict=True
    ):
        assert old.main == new.main
        assert dict(new.focus.values)["axis1"] == 1
        assert dict(new.focus.values)["showShape"] is True
    for _ in range(3):
        cmds.undo()
    assert ctrl_shp.capture_settings(*parents) == start
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
