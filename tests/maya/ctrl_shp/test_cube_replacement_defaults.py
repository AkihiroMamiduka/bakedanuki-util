# coding: utf-8
"""Cube の版切り替えで省いた書き込みと、実際の復元値を照合する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _build, settings

pytestmark = pytest.mark.maya


@pytest.fixture
def writes(monkeypatch):
    """通常の予約を実行しながら、書き込んだ末端プラグを記録する。"""
    queue = settings.queue_value
    names = []

    def record(modifier, plug, kind, value):
        """実際に予約された属性だけを数える。"""
        names.append(plug.name())
        queue(modifier, plug, kind, value)

    monkeypatch.setattr(settings, "queue_value", record)
    return names


def _values(parent):
    """置換前の実体を参照し続けず、現在の本体の全設定値を読む。"""
    return ctrl_shp.get_values(ctrl_shp.main_shape(parent))


def test_cube_round_trip_writes_only_changes(bd_util_nodes, writes):
    """初期値を優先する属性と微小な編集値を含む複数の本体を往復する。"""
    for parent in ("plain", "edited"):
        cmds.createNode("transform", name=parent)
        cmds.createNode("bdCtrlShp_Cube", parent=parent, name=parent + "Shape")
    changes = {
        "rootSize": 1.0 + 1e-12,
        "offset1P": 3.25,
        "geoRotateY": 45.0,
        "axis1": 4,
        "overrideEnabled": True,
        "overrideColor": 6,
        "overrideColorG": 0.25,
    }
    for name, value in changes.items():
        cmds.setAttr(f"editedShape.{name}", value)
    saved = {
        "|plain": ctrl_shp.MainSettings(
            "plainShape",
            (("rootSize", 8.0),),
            ctrl_shp.DeformationSettings(0),
            shape_type="Cube",
        ),
        "|edited": ctrl_shp.MainSettings(
            "editedShape",
            (("rootSize", 9.0),),
            ctrl_shp.DeformationSettings(3),
            shape_type="Cube",
        ),
    }
    original = _values("plain"), _values("edited")
    expected = [f"editedShape.{name}" for name in changes]
    linear = cmds.currentUnit(query=True, linear=True)
    angle = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(linear="mm", angle="rad")
        cmds.flushUndo()
        ctrl_shp.set_deformable(
            "plain", "edited", deformable=True, settings=saved
        )
        assert sorted(writes) == sorted([*expected, "editedShape.deformType"])
        changed = _values("plain"), _values("edited")
        assert changed == (
            dict(original[0], deformType=0),
            dict(original[1], deformType=3),
        )
        assert changed[1]["rootSize"] == changes["rootSize"]

        # 逆方向でも同じ静的設定だけを書き、履歴の再実行時に再判定しない
        writes.clear()
        ctrl_shp.set_deformable("plain", "edited", deformable=False)
        assert sorted(writes) == sorted(expected)
        assert (_values("plain"), _values("edited")) == original
        writes.clear()
        cmds.undo()
        assert (_values("plain"), _values("edited")) == changed
        cmds.undo()
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)
        assert (_values("plain"), _values("edited")) == original
        cmds.redo()
        assert (_values("plain"), _values("edited")) == changed
        cmds.redo()
        assert (_values("plain"), _values("edited")) == original
        assert not writes
    finally:
        cmds.currentUnit(linear=linear, angle=angle)


@pytest.mark.parametrize("deformable", [True, False])
def test_cube_compares_after_pending_edits(
    bd_util_nodes, monkeypatch, writes, deformable
):
    """作成時の実値や未確定の先行予約が初期値と異なる場合は上書きする。"""
    cmds.createNode("transform", name="ctrl")
    ctrl_shp.set_shape("ctrl", shape_type="Cube", deformable=not deformable)
    before = _values("ctrl")
    restore = _build.restore_child_order

    def change_created(manager, shape, index):
        """子順復元後の本体に即時の変更と同じ履歴の予約を加える。"""
        restore(manager, shape, index)
        node = om.MFnDependencyNode(shape)
        node.findPlug("rootSize", False).setDouble(1.0 + 1e-12)
        plug = node.findPlug("axis1", False)
        manager.dg_mod.newPlugValueShort(plug, 4)

    monkeypatch.setattr(_build, "restore_child_order", change_created)
    cmds.flushUndo()
    ctrl_shp.set_deformable("ctrl", deformable=deformable)
    expected = dict(before)
    if deformable:
        expected["deformType"] = 0
    else:
        del expected["deformType"]
    assert _values("ctrl") == expected
    assert sorted(writes) == [
        "ctrlBDMainShape.axis1",
        "ctrlBDMainShape.rootSize",
    ]
    cmds.undo()
    assert _values("ctrl") == before
    cmds.redo()
    assert _values("ctrl") == expected


@pytest.mark.parametrize(
    "source,target",
    [("Circle", "Circle"), ("Circle", "Cube"), ("Cube", "Circle")],
)
def test_other_replacements_still_queue_defaults(
    bd_util_nodes, writes, source, target
):
    """別形状への置換と Cube 以外の版切り替えでは同値も予約する。"""
    cmds.createNode("transform", name="ctrl")
    ctrl_shp.set_shape("ctrl", shape_type=source)
    ctrl_shp.set_shape("ctrl", shape_type=target, deformable=True)
    assert "ctrlBDMainShape.rootSize" in writes


def test_saved_cube_and_focus_still_queue_defaults(bd_util_nodes, writes):
    """本体の再作成とフォーカスの版切り替えは省略の対象に含めない。"""
    cmds.createNode("transform", name="ctrl")
    main = ctrl_shp.MainSettings(
        "body", (("rootSize", 1.0),), shape_type="Cube"
    )
    focus = ctrl_shp.FocusSettings("box", (("showShape", False),))
    ctrl_shp.set_shape(
        "ctrl",
        shape_type="Cube",
        main_settings={"|ctrl": main},
        focus_settings={"|ctrl": focus},
    )
    assert sorted(writes) == ["body.rootSize", "box.showShape"]
    writes.clear()
    ctrl_shp.set_deformable("ctrl", role="focus", deformable=True)
    assert "box.showShape" in writes
