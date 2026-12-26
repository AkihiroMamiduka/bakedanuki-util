# coding: utf-8
"""初回描画を待つ実体の判定と履歴を、ビューの通知だけ置き換えて検証する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _pending_draw as draw

pytestmark = pytest.mark.maya


def _shape_ids():
    """同名で置換される本体とフォーカスを実体ごとに区別する。"""
    return sorted(cmds.ls("*BDMainShape", "*BDFocusBBShape", uuid=True))


@pytest.fixture
def refreshes(bd_util_nodes, monkeypatch):
    """同期更新の直前にシーンにあった実体を記録し、描画の完了を通知する。"""
    calls = []

    def refresh():
        """描画中に同じ実体の照会が再入しても再描画しないことを確認する。"""
        calls.append(_shape_ids())
        draw.before_removal(tuple(draw._pending))
        draw._clear()

    monkeypatch.setattr(draw, "_interactive", lambda: True)
    monkeypatch.setattr(draw, "_watch", lambda: True)
    monkeypatch.setattr(draw, "_refresh", refresh)
    try:
        yield calls
    finally:
        draw._clear()


def test_standalone_does_not_watch_views(bd_util_nodes, monkeypatch):
    """ビューのない実行環境では実体を保留せず、描画を要求しない。"""

    def reject():
        """描画監視と同期更新のどちらが呼ばれても失敗にする。"""
        pytest.fail("standalone での不要なビュー操作")

    monkeypatch.setattr(draw, "_watch", reject)
    monkeypatch.setattr(draw, "_refresh", reject)
    cmds.createNode("transform", name="arm")
    ctrl_shp.set_shape("arm", shape_type="Cube", deformable=True)
    ctrl_shp.set_shape("arm", shape_type=None)
    cmds.undo()
    assert not draw._pending


@pytest.mark.parametrize("route", ("direct", "memory", "retained"))
def test_refresh_once_per_replacement_and_history(refreshes, route):
    """複数の親でも各履歴で消える側を処理前に一度だけ描画する。"""
    parents = ("arm", "hand")
    for parent in parents:
        cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape(*parents, shape_type="Cube", deformable=True)
    original = _shape_ids()
    assert not refreshes

    # Editor の属性退避・入力退避も直接の作成コマンドと同じ単位で扱う
    options = {}
    if route == "memory":
        options["value_memory"] = {}
    elif route == "retained":
        shape = ctrl_shp.shape_state("arm").main_shape
        handle = om.MObjectHandle(shape.m_obj)
        options["retained_inputs"] = {
            handle: ctrl_shp.capture_deformation_settings(shape)
        }
    ctrl_shp.set_shape(*parents, shape_type="ColorCube", **options)
    replaced = _shape_ids()
    assert len(original) == len(replaced) == 2
    assert set(original).isdisjoint(replaced)
    assert refreshes == [original]
    cmds.undo()
    assert _shape_ids() == original
    assert refreshes == [original, replaced]
    cmds.redo()
    assert _shape_ids() == replaced
    assert refreshes == [original, replaced, original]


def test_skip_unrelated_protected_and_drawn_shapes(refreshes):
    """他の親、変更なし、追加属性で除外した親、描画済みの置換を区別する。"""
    for parent in ("arm", "hand"):
        cmds.createNode("transform", name=parent)
    ctrl_shp.set_shape("arm", shape_type="Cube", deformable=True)
    ctrl_shp.set_shape("arm", shape_type="Cube")
    ctrl_shp.set_shape("hand", shape_type="Cube")
    cmds.addAttr("armBDMainShape", longName="protect", attributeType="bool")
    ctrl_shp.set_shape("arm", "hand", shape_type="Sphere")
    assert cmds.nodeType("armBDMainShape") == "bdCtrlShp_DeformableCube"
    assert cmds.nodeType("handBDMainShape") == "bdCtrlShp_Sphere"
    assert not refreshes

    # 描画完了後に同名で作り直した実体だけが次回の同期対象になる
    draw._clear()
    cmds.deleteAttr("armBDMainShape.protect")
    ctrl_shp.set_shape("arm", shape_type="Circle")
    assert not refreshes
    current = _shape_ids()
    ctrl_shp.set_deformable("arm", deformable=False)
    assert refreshes == [current]
    assert not draw._pending


@pytest.mark.parametrize("route", ("none", "delete", "focus"))
def test_delete_and_redo_after_restoring_focus(refreshes, route):
    """本体と枠の同時削除と枠だけの削除で、Undo で戻った実体も追跡する。"""
    cmds.createNode("transform", name="arm")
    ctrl_shp.set_shape("arm", shape_type="Cube", deformable=True)
    ctrl_shp.set_focus("arm", enabled=True)
    ctrl_shp.set_deformable("arm", role="focus", deformable=True)
    original = _shape_ids()
    assert not refreshes
    if route == "none":
        ctrl_shp.set_shape("arm", shape_type=None)
    elif route == "delete":
        ctrl_shp.delete_shapes("arm", scope="all")
    else:
        ctrl_shp.set_focus("arm", enabled=False)
    assert cmds.objExists("armBDMainShape") == (route == "focus")
    assert not cmds.objExists("armBDFocusBBShape")
    assert refreshes == [original]
    remaining = _shape_ids()
    cmds.undo()
    assert _shape_ids() == original
    # 削除直後に戻すときは、削除そのものも復元前にビューへ反映する
    assert refreshes == [original, remaining]
    cmds.redo()
    assert refreshes == [original, remaining, original]
    draw._clear()
    cmds.undo()
    assert refreshes == [original, remaining, original]


def test_suspended_refresh_drops_removed_handles(refreshes, monkeypatch):
    """描画完了が届かなくても削除済みの実体は溜め込まない。"""
    monkeypatch.setattr(draw, "_refresh", lambda: None)
    cmds.createNode("transform", name="arm")
    for kind in ("Cube", "Sphere", "Circle"):
        ctrl_shp.set_shape("arm", shape_type=kind, deformable=True)
        assert len(draw._pending) == 1
    ctrl_shp.set_shape("arm", shape_type=None)
    assert not draw._pending


def test_view_loss_does_not_break_undo(refreshes, monkeypatch):
    """描画や登録の途中でビューが破棄されても編集履歴を整合させる。"""

    def unavailable():
        """すでに無効になったビューを模擬する。"""
        raise RuntimeError("view lost")

    cmds.createNode("transform", name="arm")
    ctrl_shp.set_shape("arm", shape_type="Cube", deformable=True)
    original = _shape_ids()
    monkeypatch.setattr(draw, "_refresh", unavailable)
    monkeypatch.setattr(draw, "_watch", unavailable)
    ctrl_shp.set_shape("arm", shape_type="Sphere")
    changed = _shape_ids()
    assert changed != original
    assert not draw._pending
    cmds.undo()
    assert _shape_ids() == original
    cmds.redo()
    assert _shape_ids() == changed
