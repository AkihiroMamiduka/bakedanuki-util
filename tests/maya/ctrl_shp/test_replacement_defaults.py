# coding: utf-8
"""全本体の版切り替え、形状変更、再作成で書き込みと復元値を照合する。"""

from dataclasses import replace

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


@pytest.mark.parametrize(
    "source,target", [("Cube", "Cube"), ("Line", "ArcAxial")]
)
@pytest.mark.parametrize("deformable", [True, False])
def test_compare_after_pending_edits(
    bd_util_nodes, monkeypatch, writes, source, target, deformable
):
    """作成時の実値や未確定の先行予約が初期値と異なる場合は上書きする。"""
    cmds.createNode("transform", name="reference")
    ctrl_shp.set_shape("reference", shape_type=target, deformable=deformable)
    expected = _values("reference")
    cmds.createNode("transform", name="ctrl")
    ctrl_shp.set_shape("ctrl", shape_type=source, deformable=not deformable)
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
    ctrl_shp.set_shape("ctrl", shape_type=target, deformable=deformable)
    assert _values("ctrl") == expected
    assert sorted(writes) == [
        "ctrlBDMainShape.axis1",
        "ctrlBDMainShape.rootSize",
    ]
    cmds.undo()
    assert _values("ctrl") == before
    cmds.redo()
    assert _values("ctrl") == expected


@pytest.mark.parametrize("name", ctrl_shp.editable_shape_names())
def test_default_main_round_trip(bd_util_nodes, writes, name):
    """両版の初期値は版変更と削除後の再作成のどちらでも書き込まない。"""
    cmds.createNode("transform", name="ctrl")
    ctrl_shp.set_shape("ctrl", shape_type=name)
    normal = _values("ctrl")
    for deformable in (True, False):
        ctrl_shp.set_deformable("ctrl", deformable=deformable)
        expected = dict(normal)
        if deformable and ctrl_shp.shape_definition(name).has_deform_type:
            expected["deformType"] = 0
        assert _values("ctrl") == expected
        assert not writes

        # 本体の情報が退避値からだけ供給される場合も同じ条件で判定する
        saved = ctrl_shp.capture_main_settings(ctrl_shp.main_shape("ctrl"))
        ctrl_shp.set_shape("ctrl", shape_type=None)
        ctrl_shp.set_shape(
            "ctrl", shape_type=name, main_settings={"|ctrl": saved}
        )
        assert _values("ctrl") == expected
        assert not writes


@pytest.mark.parametrize("deformable", [True, False])
def test_shape_change_resolves_memory_before_comparison(
    bd_util_nodes, writes, deformable
):
    """共通の初期値を省き、退避した円弧の角度と固有の列挙項目だけを戻す。"""
    cmds.createNode("transform", name="ctrl")
    ctrl_shp.set_shape("ctrl", shape_type="ArcRadial", deformable=deformable)
    cmds.setAttr("ctrlBDMainShape.arcAngle", 125.0)
    cmds.setAttr("ctrlBDMainShape.partType", 2)
    before = _values("ctrl")
    memory = {}
    ctrl_shp.set_shape("ctrl", shape_type="Cube", value_memory=memory)
    assert _values("ctrl")["partType"] == 0
    assert not writes
    ctrl_shp.set_shape("ctrl", shape_type="ArcRadial", value_memory=memory)
    assert _values("ctrl") == before
    assert sorted(writes) == [
        "ctrlBDMainShape.arcAngle",
        "ctrlBDMainShape.partType",
    ]


def test_compare_with_target_definition(bd_util_nodes, writes, monkeypatch):
    """置換先の定義だけ初期値が異なれば、実値と同じでも予約する。"""
    cmds.createNode("transform", name="ctrl")
    ctrl_shp.set_shape("ctrl", shape_type="Cube")
    original = settings.attribute_definition

    def changed_definition(shape_type, key, *, deformable):
        """共通属性の初期値が形状間で異なる場合を再現する。"""
        attr = original(shape_type, key, deformable=deformable)
        if shape_type == "Circle" and key == "rootSize":
            return replace(attr, default_value=2.0)
        return attr

    monkeypatch.setattr(settings, "attribute_definition", changed_definition)
    ctrl_shp.set_shape("ctrl", shape_type="Circle")
    assert writes == ["ctrlBDMainShape.rootSize"]
    assert _values("ctrl")["rootSize"] == 1.0


def test_focus_still_queues_defaults(bd_util_nodes, writes):
    """本体と同時に戻すフォーカスも単独の版切り替えも同値を予約する。"""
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
    assert writes == ["box.showShape"]
    writes.clear()
    ctrl_shp.set_deformable("ctrl", role="focus", deformable=True)
    assert "box.showShape" in writes
