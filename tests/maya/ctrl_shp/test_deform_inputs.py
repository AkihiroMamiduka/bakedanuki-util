# coding: utf-8
"""変形入力の公開操作で、実際の配線と一時保持情報の両方を検証する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya import ctrl_shp
from bd_util.maya.ctrl_shp import _deform_edit

pytestmark = pytest.mark.maya


@pytest.fixture
def inputs(bd_util_nodes):
    """2つの親と異なる接続元を作り、シーンと履歴の初期状態を揃える。"""
    for name in ("arm", "hand"):
        cmds.createNode("transform", name=name)
        cmds.createNode(
            "bdCtrlShp_DeformableCube", name=name + "Body", parent=name
        )
    cmds.createNode("transform", name="driver")
    cmds.createNode("transform", name="other")
    cmds.setAttr("driver.scale", 2, 3, 4)
    cmds.setAttr("other.scale", 5, 6, 7)
    cmds.select("other", "driver")
    cmds.flushUndo()
    return ctrl_shp.DeformInputs()


def _plug(name):
    """対象の接続元を名前から実体へ解決する。"""
    return om.MSelectionList().add(name).getPlug(0)


def test_manual_reconnect_tracks_conversion_and_undo(inputs):
    """同じ接続を重複させず、候補も直接の単位変換経路も正しく戻す。"""
    dest = "deformRotateX"
    plug = "armBody." + dest
    inputs.connect("arm", destination=dest, source="driver.scaleX")
    original = _plug(plug).sourceWithConversion()
    assert cmds.nodeType(original.name().split(".")[0]) == "unitConversion"
    inputs.connect("arm", destination=dest, source=_plug("driver.sx"))
    cmds.undo()
    assert not cmds.connectionInfo(plug, isDestination=True)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    cmds.flushUndo()
    inputs.disconnect("arm", destination=dest)
    assert inputs.candidate("arm", destination=dest).source_path == "output"
    cmds.undo()
    assert inputs.candidate("arm", destination=dest) is None
    assert _plug(plug).sourceWithConversion() == original
    cmds.redo()
    inputs.reconnect("arm", destination=dest)
    assert _plug(plug).sourceWithConversion() == original
    assert len(cmds.ls(type="unitConversion")) == 1
    assert cmds.ls(selection=True) == ["other", "driver"]


def test_restore_all_types_and_keep_other_parent(inputs):
    """親の設定の復元は複数タイプと非表示の配線も含め、他の親を変更しない。"""
    inputs.connect(
        "arm", destination="deformMatrix", source="driver.worldMatrix[0]"
    )
    inputs.connect(
        "arm", destination="deformRotateOrder", source="driver.rotateOrder"
    )
    inputs.connect("arm", destination="deformScaleX", source="driver.sx")
    inputs.connect("arm", destination="deformScaleZ", source="other.sz")
    inputs.set_type("arm", deform_type=1)
    (saved,) = ctrl_shp.capture_settings("arm")
    inputs.reset("arm")
    inputs.set_type("arm", deform_type=3)
    cmds.setAttr("armBody.deformQuatW", 0.5)
    cmds.setAttr("handBody.deformScaleZ", 2)
    cmds.rename("driver", "renamed")
    cmds.flushUndo()
    inputs.restore("hand", "arm", settings={"|arm": saved.main.deformation})
    assert ctrl_shp.capture_settings("arm") == (saved,)
    assert cmds.isConnected("renamed.sx", "armBody.deformScaleX")
    assert cmds.getAttr("armBody.deformQuatW") == 1
    assert cmds.getAttr("handBody.deformScaleZ") == 2
    cmds.undo()
    assert cmds.getAttr("armBody.deformQuatW") == 0.5
    assert cmds.getAttr("armBody.deformType") == 3
    assert not cmds.connectionInfo("armBody.deformMatrix", isDestination=True)
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert ctrl_shp.capture_settings("arm") == (saved,)


def test_modes_keep_missing_and_renamed_candidates(inputs):
    """一時保持中の改名に追従し、同名別実体には接続せず候補と警告を残す。"""
    inputs.connect("arm", destination="deformScale", source="driver.scale")
    inputs.set_mode("arm", group="deformScale", mode="components")
    inputs.connect("arm", destination="deformScaleY", source="other.scaleY")
    inputs.set_mode("arm", group="deformScale", mode="compound")
    cmds.rename("arm", "renamed")
    cmds.rename("driver", "renamedDriver")
    cmds.delete("other")
    cmds.createNode("transform", name="other")
    cmds.flushUndo()
    warnings = []

    def capture(message, kind, _data):
        """接続元の欠損に対する警告を捕捉する。"""
        if kind == om.MCommandMessage.kWarning:
            warnings.append(message)

    callback = om.MCommandMessage.addCommandOutputCallback(capture)
    try:
        inputs.set_mode("renamed", group="deformScale", mode="components")
    finally:
        om.MMessage.removeCallback(callback)
    assert any("other" in line and "deformScaleY" in line for line in warnings)
    candidate = inputs.candidate("renamed", destination="deformScaleY")
    assert (
        candidate.source_name == "other"
        and not candidate.source_node.isValid()
    )
    assert not cmds.connectionInfo(
        "renamedBody.deformScaleY", isDestination=True
    )
    assert cmds.getAttr("renamedBody.deformScaleY") == 1
    for axis in "XZ":
        assert cmds.isConnected(
            f"renamedDriver.s{axis.lower()}", f"renamedBody.deformScale{axis}"
        )


@pytest.mark.parametrize("role", ("main", "focus"))
def test_remember_missing_after_replacement(inputs, role):
    """最後の成分を復元できなくても、方式と接続元の実体を無警告で記憶する。"""
    if role == "focus":
        cmds.createNode("bdCtrlShp_DeformableFocusBoundingBox", parent="arm")
        inputs = ctrl_shp.DeformInputs(role=role)
    state = ctrl_shp.shape_state("arm")
    shape = state.main_shape if role == "main" else state.focus_bounding_box
    cmds.connectAttr("driver.scaleX", f"{shape.name}.deformScaleX")
    saved = getattr(ctrl_shp.capture_settings("arm")[0], role)
    ctrl_shp.set_deformable("arm", role=role, deformable=False)
    cmds.delete("driver")
    cmds.createNode("transform", name="driver")
    ctrl_shp.set_deformable(
        "arm", role=role, deformable=True, settings={"|arm": saved}
    )
    before = ctrl_shp.capture_settings("arm")
    cmds.flushUndo()
    warnings = []

    def capture(message, kind, _data):
        """置換時の警告を一時情報の記録で重ねて出さないことを確認する。"""
        if kind == om.MCommandMessage.kWarning:
            warnings.append(message)

    callback = om.MCommandMessage.addCommandOutputCallback(capture)
    try:
        inputs.remember_restored(
            "arm", "hand", "arm", settings={"|arm": saved.deformation}
        )
    finally:
        om.MMessage.removeCallback(callback)
    assert not warnings
    assert inputs.mode("arm", group="deformScale") == "components"
    candidate = inputs.candidate("arm", destination="deformScaleX")
    assert candidate == saved.deformation.connections[0]
    assert not candidate.source_node.isValid()
    assert inputs.candidate("hand", destination="deformScaleX") is None
    assert ctrl_shp.capture_settings("arm") == before
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_remember_restored_preserves_inactive_and_manual_choices(inputs):
    """別方式と手動切断の指定は残し、実際に接続した入力の旧候補だけを破棄する。"""
    inputs.connect("arm", destination="deformScale", source="driver.scale")
    inputs.set_mode("arm", group="deformScale", mode="components")
    inputs.disconnect("arm", destination="deformScaleX")
    inputs.disconnect("arm", destination="deformScaleY")
    cmds.connectAttr("other.scaleY", "armBody.deformScaleY")
    saved = ctrl_shp.capture_settings("arm")[0].main
    ctrl_shp.set_deformable("arm", deformable=False)
    ctrl_shp.set_deformable("arm", deformable=True, settings={"|arm": saved})
    inputs.remember_restored("arm", settings={"|arm": saved.deformation})

    # 外部から再び未接続にしても以前の候補には戻らない
    cmds.disconnectAttr("other.scaleY", "armBody.deformScaleY")
    assert inputs.candidate("arm", destination="deformScaleY") is None
    assert (
        inputs.candidate("arm", destination="deformScaleX").source_name
        == "driver"
    )
    inputs.set_mode("arm", group="deformScale", mode="compound")
    assert cmds.isConnected("driver.scale", "armBody.deformScale")
    inputs.set_mode("arm", group="deformScale", mode="components")
    assert cmds.isConnected("driver.sz", "armBody.deformScaleZ")
    assert not cmds.connectionInfo("armBody.deformScaleX", isDestination=True)


def test_remap_disconnected_source_across_undo(inputs):
    """置換したシェイプを候補から辿り、Undoで戻った実体も追跡する。"""
    cmds.connectAttr("handBody.geoScaleX", "armBody.deformScaleX")
    inputs.disconnect("arm", destination="deformScaleX")
    old = inputs.candidate("arm", destination="deformScaleX")
    cmds.flushUndo()
    ctrl_shp.set_deformable("hand", deformable=False)
    current = om.MObjectHandle(_plug("handBody.geoScaleX").node())
    inputs.remap_sources({old.source_node: current})
    assert (
        inputs.candidate("arm", destination="deformScaleX").source_node
        == current
    )
    cmds.undo()
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert inputs.candidate("arm", destination="deformScaleX") == old
    cmds.redo()
    inputs.reconnect("arm", destination="deformScaleX")
    assert cmds.isConnected("handBody.geoScaleX", "armBody.deformScaleX")


def test_reject_before_disconnect(inputs):
    """入力が不正、または1件でもロックされているときは全件の配線を維持する。"""
    for name in ("armBody", "handBody"):
        cmds.connectAttr("driver.scale", name + ".deformScale")
    cmds.setAttr("handBody.deformScaleX", lock=True)
    cmds.flushUndo()
    for source in (
        "driver.visibility",
        "driver.rotateOrder",
        "missing.sx",
        "driver.time",
        "driver.*",
    ):
        with pytest.raises(ValueError):
            inputs.connect("arm", destination="deformScaleX", source=source)
    with pytest.raises(ValueError):
        inputs.set_mode("arm", "hand", group="deformScale", mode="components")
    for name in ("armBody", "handBody"):
        assert cmds.isConnected("driver.scale", name + ".deformScale")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_failure_after_connection_rolls_back_all(inputs, monkeypatch):
    """別の方式への新規接続後に例外が起きてもシーンと候補を変更しない。"""
    inputs.connect(
        "arm", "hand", destination="deformScale", source="driver.scale"
    )
    original = _deform_edit.connect_sources
    completed = []

    def fail(manager, pairs):
        """実際の接続を確認した後に後続の検証失敗を再現する。"""
        original(manager, pairs)
        completed.append(cmds.isConnected("other.sy", "handBody.deformScaleY"))
        raise RuntimeError("接続後の失敗")

    monkeypatch.setattr(_deform_edit, "connect_sources", fail)
    cmds.flushUndo()
    cmds.setAttr("arm.tx", 5)
    with pytest.raises(RuntimeError):
        inputs.connect(
            "arm", "hand", destination="deformScaleY", source="other.sy"
        )
    assert completed == [True]
    for name in ("arm", "hand"):
        assert cmds.isConnected("driver.scale", name + "Body.deformScale")
        assert inputs.mode(name, group="deformScale") == "compound"
        assert inputs.candidate(name, destination="deformScaleY") is None
    cmds.undo()
    assert cmds.getAttr("arm.tx") == 0
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_session_and_mode_without_wiring(inputs):
    """シーン無変更の方式選択は履歴や別のインスタンスに影響しない。"""
    inputs.set_mode("arm", group="deformScale", mode="components")
    assert inputs.mode("arm", group="deformScale") == "components"
    assert (
        ctrl_shp.DeformInputs().mode("arm", group="deformScale") == "compound"
    )
    assert (
        ctrl_shp.DeformInputs(role="focus").mode("arm", group="deformScale")
        is None
    )
    inputs.disconnect("arm", destination="deformScaleX")
    inputs.reconnect("arm", destination="deformScaleX")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)


def test_order_uses_node_and_survives_rotate_switch(inputs):
    """回転順序だけはノード指定を許可し、回転の方式と独立に維持する。"""
    inputs.connect("arm", destination="deformRotateOrder", source="driver")
    inputs.connect("arm", destination="deformRotate", source="other.rotate")
    inputs.set_mode("arm", group="deformRotate", mode="components")
    assert cmds.isConnected("driver.rotateOrder", "armBody.deformRotateOrder")
    for axis in "XYZ":
        assert cmds.isConnected(
            "other.rotate" + axis, "armBody.deformRotate" + axis
        )
    inputs.disconnect("arm", destination="deformRotateOrder")
    assert inputs.mode("arm", group="deformRotate") == "components"


def test_no_automatic_reconnect_after_all_components_are_off(inputs):
    """既に使った方式の全成分を手動で切った記録も未使用と区別する。"""
    inputs.connect("arm", destination="deformScale", source="driver.scale")
    inputs.set_mode("arm", group="deformScale", mode="components")
    for axis in "XYZ":
        inputs.disconnect("arm", destination="deformScale" + axis)
    inputs.set_mode("arm", group="deformScale", mode="compound")
    inputs.set_mode("arm", group="deformScale", mode="components")
    assert inputs.mode("arm", group="deformScale") == "components"
    assert not ctrl_shp.capture_settings("arm")[0].main.deformation.connections
    for axis in "XYZ":
        assert inputs.candidate("arm", destination="deformScale" + axis)
    cmds.undo()
    assert inputs.mode("arm", group="deformScale") == "compound"
    cmds.redo()
    assert inputs.mode("arm", group="deformScale") == "components"


def test_multiple_roles_and_namespaces(inputs):
    """同名の2つの親とそれぞれの本体・フォーカスを個別の実体として扱う。"""
    cmds.namespace(add="Rig")
    cmds.createNode("transform", name="Rig:arm")
    cmds.createNode(
        "bdCtrlShp_DeformableCube", name="Rig:body", parent="Rig:arm"
    )
    cmds.createNode(
        "bdCtrlShp_DeformableFocusBoundingBox", name="frame", parent="arm"
    )
    box = ctrl_shp.DeformInputs(role="focus")
    inputs.connect(
        "arm", "Rig:arm", destination="deformScale", source="driver.scale"
    )
    box.connect(
        "arm", "Rig:arm", destination="deformScale", source="other.scale"
    )
    inputs.set_mode("arm", group="deformScale", mode="components")
    assert cmds.isConnected("other.scale", "frame.deformScale")
    assert cmds.isConnected("driver.scale", "Rig:body.deformScale")
    assert cmds.isConnected("driver.sx", "armBody.deformScaleX")
    assert box.mode("arm", group="deformScale") == "compound"
    assert inputs.mode("Rig:arm", group="deformScale") == "compound"
