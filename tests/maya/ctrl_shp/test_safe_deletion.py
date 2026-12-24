# coding: utf-8
"""コントローラーの追加属性の保護と、全接続の切断を伴う削除の履歴。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import facade

pytestmark = pytest.mark.maya


@pytest.fixture
def warnings():
    """一括操作で Maya に実際に出力された警告を記録する。"""
    received = []

    def capture(message, kind, _data):
        """警告だけを取り出し、操作状況などのメッセージを除く。"""
        if kind == om.MCommandMessage.kWarning:
            received.append(message)

    callback = om.MCommandMessage.addCommandOutputCallback(capture)
    try:
        yield received
    finally:
        om.MMessage.removeCallback(callback)


def _pair(parent, main_flex=True, focus_flex=True):
    """他の子を挟み、フォーカスと本体を独立した型で用意する。"""
    cmds.createNode("joint", name=parent)
    focus = cmds.createNode(
        ctrl_shp.FOCUS_DEFINITION.node_type_for(deformable=focus_flex),
        parent=parent,
        name=f"{parent}Box",
    )
    cmds.createNode("locator", parent=parent, name=f"{parent}Other")
    main = cmds.createNode(
        ctrl_shp.shape_definition("Cube").node_type_for(deformable=main_flex),
        parent=parent,
        name=f"{parent}Body",
    )
    return main, focus


def test_focus_off_warns_only_for_unmanaged_links(bd_util_nodes, warnings):
    """変形入力と区別して再作成では戻らない配線を示し、Undo では全て戻す。"""
    main, focus = _pair("arm")
    cmds.connectAttr("arm.scale", focus + ".deformScale")
    cmds.connectAttr("arm.visibility", focus + ".visibility")
    cmds.connectAttr(focus + ".showShape", main + ".visibility")
    cmds.flushUndo()
    history = []
    ctrl_shp.set_focus("arm", enabled=False, on_deleted=history.append)
    assert history == [True]
    assert len(warnings) == 2
    assert any(
        "arm.visibility" in w and "armBox.visibility" in w for w in warnings
    )
    assert any(
        "armBox.showShape" in w and "armBody.visibility" in w for w in warnings
    )
    cmds.undo()
    assert history == [True, False]
    assert cmds.isConnected("arm.scale", focus + ".deformScale")
    assert cmds.isConnected("arm.visibility", focus + ".visibility")
    assert cmds.isConnected(focus + ".showShape", main + ".visibility")
    cmds.redo()
    assert history == [True, False, True]


def test_none_warns_only_for_unmanaged_links(bd_util_nodes, warnings):
    """本体と補助の両方を消すとき、元に戻すには Undo が必要な配線だけを示す。"""
    main, box = _pair("arm")
    cmds.connectAttr("arm.scale", main + ".deformScale")
    cmds.connectAttr(main + ".deformScale", box + ".deformScale")
    cmds.connectAttr("arm.visibility", main + ".visibility")
    cmds.connectAttr(main + ".visibility", box + ".visibility")
    cmds.connectAttr(box + ".visibility", "armOther.visibility")
    cmds.flushUndo()
    history = []
    ctrl_shp.set_shape("arm", shape_type=None, on_deleted=history.append)
    assert history == [True]
    assert len(warnings) == 3
    for source, target in (
        ("arm", main),
        (main, box),
        (box, "armOther"),
    ):
        assert any(
            f"{source}.visibility" in w and f"{target}.visibility" in w
            for w in warnings
        )
    # 実行不要時にコールバックや履歴を追加しない
    ctrl_shp.set_shape("arm", shape_type=None, on_deleted=history.append)
    cmds.undo()
    assert history == [True, False]
    assert cmds.isConnected("arm.scale", main + ".deformScale")
    assert cmds.isConnected(main + ".deformScale", box + ".deformScale")
    assert cmds.isConnected("arm.visibility", main + ".visibility")
    assert cmds.isConnected(main + ".visibility", box + ".visibility")
    assert cmds.isConnected(box + ".visibility", "armOther.visibility")
    cmds.redo()
    assert history == [True, False, True]
    assert len(warnings) == 3


@pytest.mark.parametrize("main_flex", (False, True))
@pytest.mark.parametrize("focus_flex", (False, True))
def test_delete_both_roles_with_history(bd_util_nodes, main_flex, focus_flex):
    """通常版・変形版の組み合わせにかかわらず親と無関係な子を残す。"""
    main, box = _pair("arm", main_flex, focus_flex)
    other, _ = _pair("leg")
    driver = cmds.createNode("transform")
    cmds.addAttr(driver, longName="showArm", attributeType="bool")
    cmds.addAttr("arm", longName="extra", attributeType="bool")
    cmds.connectAttr(f"{driver}.showArm", f"{main}.visibility")
    cmds.connectAttr(f"{main}.visibility", f"{box}.visibility")
    cmds.connectAttr(f"{box}.visibility", f"{other}.visibility")
    cmds.select("leg", "arm", replace=True)
    ids = cmds.ls(main, box, uuid=True)
    children = cmds.listRelatives("arm", children=True)
    kept = ["arm", "armOther", "leg", other, driver]
    previous = cmds.ls(*kept, uuid=True)
    cmds.flushUndo()

    preview = ctrl_shp.preview_delete_shapes("arm", "|arm", scope="all")
    assert preview.would_change and len(preview.changes) == 1
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    ctrl_shp.delete_shapes("arm", "|arm", scope="all")
    assert cmds.listRelatives("arm", children=True) == ["armOther"]
    assert cmds.ls(*kept, uuid=True) == previous
    assert cmds.ls(selection=True) == ["leg", "arm"]

    # 全接続と子の順序を1回で戻し、Redo で再び削除できる
    for _ in range(2):
        cmds.undo()
        assert cmds.undoInfo(query=True, undoQueueEmpty=True)
        assert cmds.ls(main, box, uuid=True) == ids
        assert cmds.listRelatives("arm", children=True) == children
        assert cmds.isConnected(f"{driver}.showArm", f"{main}.visibility")
        assert cmds.isConnected(f"{main}.visibility", f"{box}.visibility")
        assert cmds.isConnected(f"{box}.visibility", f"{other}.visibility")
        cmds.redo()
        assert cmds.listRelatives("arm", children=True) == ["armOther"]
        assert cmds.ls(*kept, uuid=True) == previous
        assert cmds.ls(selection=True) == ["leg", "arm"]


@pytest.mark.parametrize("extra", ("armBody", "armBox"))
def test_skip_whole_parent_and_warn(bd_util_nodes, warnings, extra):
    """追加属性が片方にだけあっても両方を残し、他の親だけを一括変更する。"""
    _pair("leg")
    main, box = _pair("arm")
    _pair("head")
    cmds.addAttr(extra, longName="rigWeight", attributeType="double")
    cmds.addAttr(extra, longName="memo", dataType="string")
    cmds.connectAttr("arm.tx", f"{extra}.rigWeight")
    cmds.connectAttr("arm.scale", f"{main}.deformScale")
    before = cmds.ls(main, box, uuid=True)
    targets = ("leg", "arm", "head", "|arm")
    cmds.flushUndo()

    preview = ctrl_shp.preview_delete_shapes(*targets, scope="all")
    assert not warnings
    assert preview.would_change and preview.can_apply and not preview.errors
    (protected,) = preview.skipped
    assert protected.controller_name == "arm" and protected.skipped
    ctrl_shp.delete_shapes(*targets, scope="all")
    (warning,) = warnings
    assert all(s in warning for s in (extra, "rigWeight", "memo"))
    assert cmds.ls(main, box, uuid=True) == before
    assert cmds.isConnected("arm.tx", f"{extra}.rigWeight")
    assert cmds.isConnected("arm.scale", f"{main}.deformScale")
    for name in ("head", "leg"):
        assert cmds.listRelatives(name, children=True) == [f"{name}Other"]
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.objExists("legBody") and cmds.objExists("headBox")
    cmds.redo()
    assert not cmds.objExists("legBody") and not cmds.objExists("headBox")
    assert len(warnings) == 1


def test_focus_only_checks_deleted_role(bd_util_nodes):
    """フォーカス単独削除では残す本体の追加属性や接続を保つ。"""
    main, box = _pair("arm")
    cmds.addAttr(main, longName="rigWeight", attributeType="double")
    cmds.connectAttr("arm.tx", f"{main}.rigWeight")
    cmds.connectAttr("arm.scale", f"{box}.deformScale")
    cmds.flushUndo()
    assert ctrl_shp.preview_delete_shapes("arm", scope="focus").would_change
    ctrl_shp.delete_shapes("arm", scope="focus")
    assert not cmds.objExists(box)
    assert cmds.isConnected("arm.tx", f"{main}.rigWeight")
    assert cmds.listRelatives("arm", children=True) == ["armOther", main]
    ctrl_shp.delete_shapes("arm", scope="focus")
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.isConnected("arm.scale", f"{box}.deformScale")


def test_protected_and_unchanged_only(bd_util_nodes, monkeypatch, warnings):
    """全件が保護または変更不要ならプラグインを準備せず、履歴も増やさない。"""
    arm = cmds.createNode("transform", name="arm")
    empty = cmds.createNode("transform", name="empty")
    main = cmds.createNode("bdCtrlShp_Cube", parent=arm)
    cmds.addAttr(main, longName="myAttr", at="bool", hidden=True)
    cmds.flushUndo()
    monkeypatch.setattr(
        facade, "ensure_util_commands_plugin_loaded", pytest.fail
    )
    preview = ctrl_shp.preview_shape(arm, empty, shape_type=None)
    assert not preview.can_apply and not preview.would_change
    assert preview.skipped == (preview.changes[0],)
    assert not preview.errors
    ctrl_shp.set_shape(arm, shape_type="Cube")
    assert not warnings
    ctrl_shp.set_shape(arm, empty, shape_type=None)
    ctrl_shp.delete_shapes(arm, scope="all")
    assert len(warnings) == 2
    assert all(main in w and "myAttr" in w for w in warnings)
    assert cmds.objExists(f"{main}.myAttr")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_recheck_added_attribute_in_command(bd_util_nodes, monkeypatch):
    """事前確認後の属性追加をコマンドでも検出し、該当する親だけを保護する。"""
    _pair("arm")
    _pair("leg")
    prepare = facade.ensure_util_commands_plugin_loaded

    def add_late():
        """事前確認から削除コマンド呼び出しまでに追加属性を作る。"""
        prepare()
        cmds.addAttr("armBox", longName="addedLate", at="bool")

    monkeypatch.setattr(facade, "ensure_util_commands_plugin_loaded", add_late)
    ctrl_shp.delete_shapes("arm", "leg", scope="all")
    assert cmds.objExists("armBox.addedLate") and cmds.objExists("armBody")
    assert not cmds.objExists("legBox") and not cmds.objExists("legBody")
    cmds.undo()
    assert cmds.objExists("legBox") and cmds.objExists("armBox.addedLate")


def test_all_disconnected_before_first_delete(bd_util_nodes, monkeypatch):
    """配列・変換・アニメーション・両端対象の全配線を最初の削除予約より先に切る。"""
    main, box = _pair("arm")
    other, other_box = _pair("leg")
    driver = cmds.createNode("transform")
    matrix = cmds.createNode("multMatrix")
    cmds.setKeyframe(f"{main}.visibility", time=1, value=True)
    curve = cmds.listConnections(f"{main}.visibility", source=True)[0]
    cmds.connectAttr(f"{driver}.scale", f"{main}.deformScale")
    cmds.connectAttr(f"{main}.deformScale", f"{box}.deformScale")
    cmds.connectAttr(f"{driver}.scaleZ", f"{box}.deformScaleZ")
    cmds.connectAttr(f"{box}.worldMatrix[0]", f"{matrix}.matrixIn[7]")
    cmds.connectAttr(f"{main}.visibility", f"{other}.visibility")
    cmds.connectAttr(f"{driver}.scaleX", f"{other_box}.deformRotateY")
    convert = cmds.listConnections(f"{other_box}.deformRotateY")[0]
    assert cmds.nodeType(convert) == "unitConversion"
    external = (driver, matrix, curve, convert)
    ids = cmds.ls(*external, uuid=True)
    bodies = (main, box, other, other_box)
    before = {
        obj: sorted(cmds.listConnections(obj, plugs=True, connections=True))
        for obj in bodies
    }
    cmds.flushUndo()

    # 予約自体に副作用があるため、最初の DAG modifier の取得直前を調べる
    prop = bdu.ModifierManager.dag_mod
    observed = []

    def record(manager):
        """シェイプの存在と入出力の残りを一度だけ記録する。"""
        if not observed:
            observed.extend(
                (cmds.objExists(obj), cmds.listConnections(obj))
                for obj in bodies
            )
        return prop.fget(manager)

    monkeypatch.setattr(bdu.ModifierManager, "dag_mod", property(record))
    ctrl_shp.delete_shapes("arm", "leg", scope="all")
    assert observed == [(True, None)] * 4
    assert not cmds.ls(*bodies)
    assert cmds.ls(*external, uuid=True) == ids
    assert cmds.isConnected(f"{driver}.scaleX", f"{convert}.input")
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    for obj in bodies:
        assert (
            sorted(cmds.listConnections(obj, plugs=True, connections=True))
            == before[obj]
        )
    cmds.redo()
    assert not cmds.ls(*bodies)
    assert cmds.ls(*external, uuid=True) == ids


@pytest.mark.parametrize("phase", ["cut", "delete", "residual"])
def test_failure_rolls_back_changes(bd_util_nodes, monkeypatch, phase):
    """切断後・一部削除後の失敗や接続の残存で、直前の操作まで巻き戻さない。"""
    main, box = _pair("arm")
    _pair("leg")
    cmds.connectAttr("arm.scale", f"{main}.deformScale")
    cmds.connectAttr(f"{main}.visibility", "legBox.visibility")
    cmds.connectAttr(f"{box}.visibility", "legBody.visibility")
    before = cmds.ls(main, box, "legBox", "legBody", uuid=True)
    cmds.flushUndo()
    cmds.setAttr("arm.tx", 2.0)
    original_dg = bdu.ModifierManager.do_it_dg
    original_dag = bdu.ModifierManager.do_it_dag
    deleted = []

    def cut(manager):
        """切断を確定した直後に失敗または残存を再現する。"""
        original_dg(manager)
        if phase == "cut":
            raise RuntimeError("切断直後の失敗")
        if phase == "residual":
            manager.undo_it()

    def delete(manager):
        """1件目を削除した時点で中止する。"""
        original_dag(manager)
        deleted.append(True)
        raise RuntimeError("一部削除後の失敗")

    monkeypatch.setattr(bdu.ModifierManager, "do_it_dg", cut)
    monkeypatch.setattr(bdu.ModifierManager, "do_it_dag", delete)
    with pytest.raises(RuntimeError):
        ctrl_shp.delete_shapes("arm", "leg", scope="all")
    assert bool(deleted) == (phase == "delete")
    assert cmds.ls(main, box, "legBox", "legBody", uuid=True) == before
    assert cmds.isConnected("arm.scale", f"{main}.deformScale")
    assert cmds.isConnected(f"{main}.visibility", "legBox.visibility")
    assert cmds.isConnected(f"{box}.visibility", "legBody.visibility")
    assert cmds.getAttr("arm.tx") == 2.0
    cmds.undo()
    assert cmds.getAttr("arm.tx") == 0.0


@pytest.mark.parametrize(
    "problem",
    [
        "lock",
        "shared",
        "duplicate",
        "parent",
        "endpoint",
        "protected",
        "single",
    ],
)
def test_blockers_stop_before_disconnect(bd_util_nodes, problem):
    """除外だけでは守れない接続や、構造上の問題がある場合は全件中止する。"""
    _pair("arm")
    main, box = _pair("leg")
    cmds.connectAttr("arm.visibility", "armBody.visibility")
    cmds.connectAttr("armBody.visibility", f"{box}.visibility")
    if problem == "lock":
        cmds.lockNode(box, lock=True)
    elif problem == "shared":
        parent = cmds.createNode("transform")
        cmds.parent(box, parent, shape=True, add=True)
    elif problem == "duplicate":
        cmds.createNode("bdCtrlShp_FocusBoundingBox", parent="leg")
    elif problem == "parent":
        cmds.lockNode("leg", lock=True)
    elif problem == "endpoint":
        cmds.setAttr(f"{box}.visibility", lock=True)
    elif problem == "protected":
        cmds.addAttr(main, longName="notes", dataType="string")
    else:
        cmds.delete(main)
        cmds.createNode("bdCtrlShp_Sphere", parent="leg")
    cmds.flushUndo()
    preview = ctrl_shp.preview_delete_shapes("arm", "leg", scope="all")
    assert not preview.can_apply and preview.errors
    with pytest.raises(ValueError):
        ctrl_shp.delete_shapes("arm", "leg", scope="all")
    assert cmds.isConnected("arm.visibility", "armBody.visibility")
    assert cmds.isConnected("armBody.visibility", f"{box}.visibility")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_reject_unknown_scope_and_empty_request(bd_util_nodes):
    """範囲の入力ミスや空の指定で選択中のシェイプを誤削除しない。"""
    _pair("arm")
    cmds.select("arm")
    cmds.flushUndo()
    with pytest.raises(ValueError):
        ctrl_shp.delete_shapes("arm", scope="main")
    ctrl_shp.delete_shapes(scope="all")
    assert cmds.objExists("armBody") and cmds.objExists("armBox")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
