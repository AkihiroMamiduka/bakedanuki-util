# coding: utf-8
"""本体・フォーカスの変形入力を一括・成分別で切り替える。"""

import pytest
from maya import cmds

import bd_util as bdu
from bd_util.maya import ctrl_shp

pytestmark = pytest.mark.maya


def _inputs(shape):
    """一括接続に由来する見かけ上の子入力を含めず直接接続を調べる。"""
    settings = ctrl_shp.capture_deformation_settings(
        bdu.Nodes().existing(shape)
    )
    return {
        link.destination: (link.source_name, link.source_path)
        for link in settings.connections
    }


@pytest.mark.parametrize(
    "role, kind",
    (
        ("main", "bdCtrlShp_DeformableCube"),
        ("focus", "bdCtrlShp_DeformableFocusBoundingBox"),
    ),
)
def test_preserve_explicit_disconnect_across_modes(bd_util_nodes, role, kind):
    """一括を初回だけ展開し、再表示時は手動切断と再接続先を保持する。"""
    arm = cmds.createNode("joint", name="arm")
    shape = cmds.createNode(kind, parent=arm)
    driver = cmds.createNode("transform", name="driver")
    cmds.setAttr("driver.scale", 2.0, 3.0, 4.0)
    cmds.connectAttr("driver.scale", f"{shape}.deformScale")
    cmds.connectAttr("driver.rotateOrder", f"{shape}.deformRotateOrder")
    original = _inputs(shape)
    api = ctrl_shp.DeformInputs(role=role)
    cmds.flushUndo()
    assert api.mode(arm, group="deformScale") == "compound"
    api.set_mode(arm, group="deformScale", mode="components")
    expanded = _inputs(shape)
    assert expanded == {
        "deformScaleX": (driver, "scale.scaleX"),
        "deformScaleY": (driver, "scale.scaleY"),
        "deformScaleZ": (driver, "scale.scaleZ"),
        "deformRotateOrder": (driver, "rotateOrder"),
    }
    assert api.mode(arm, group="deformScale") == "components"
    cmds.undo()
    assert _inputs(shape) == original
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert _inputs(shape) == expanded

    # 一度切った Y は方式を往復しても再接続を明示するまでは初期値のまま
    api.disconnect(arm, destination="deformScaleY")
    api.set_mode(arm, group="deformScale", mode="compound")
    assert _inputs(shape) == original
    api.set_mode(arm, group="deformScale", mode="components")
    assert _inputs(shape) == {
        k: v for k, v in expanded.items() if k != "deformScaleY"
    }
    assert cmds.getAttr(f"{shape}.deformScaleY") == 1.0
    api.reconnect(arm, destination="deformScaleY")
    assert _inputs(shape) == expanded
    assert cmds.getAttr(f"{shape}.deformScaleY") == 3.0


@pytest.mark.parametrize("different_driver", [True, False])
def test_aggregate_only_matching_components(bd_util_nodes, different_driver):
    """別ノードからの成分を一括へまとめず、再度成分別にすると元に戻す。"""
    arm = cmds.createNode("transform", name="arm")
    shape = cmds.createNode("bdCtrlShp_DeformableCube", parent=arm)
    cmds.createNode("transform", name="driver")
    cmds.createNode("transform", name="other")
    for axis in "XYZ":
        driver = "other" if different_driver and axis == "Y" else "driver"
        cmds.connectAttr(f"{driver}.scale{axis}", f"{shape}.deformScale{axis}")
    before = _inputs(shape)
    api = ctrl_shp.DeformInputs()
    assert api.mode(arm, group="deformScale") == "components"
    api.set_mode(arm, group="deformScale", mode="compound")
    assert api.mode(arm, group="deformScale") == "compound"
    assert _inputs(shape) == (
        {} if different_driver else {"deformScale": ("driver", "scale")}
    )
    api.set_mode(arm, group="deformScale", mode="components")
    assert _inputs(shape) == before


@pytest.mark.parametrize("mode", ["compound", "components"])
@pytest.mark.parametrize("parent_first", [True, False])
@pytest.mark.parametrize("axis", "XYZ")
def test_resolve_existing_mixed_connections(
    bd_util_nodes, mode, parent_first, axis
):
    """混在の照会は変更せず、方式を指定した時点で反対側だけを退避する。"""
    arm = cmds.createNode("transform", name="arm")
    shape = cmds.createNode("bdCtrlShp_DeformableCube", parent=arm)
    cmds.createNode("transform", name="driver")
    cmds.createNode("transform", name="other")
    cmds.setAttr("driver.scale", 2, 3, 4)
    cmds.setAttr("other.scale" + axis, 7)
    links = [
        ("driver.scale", "deformScale"),
        ("other.scale" + axis, "deformScale" + axis),
    ]
    for source, target in (links if parent_first else reversed(links)):
        cmds.connectAttr(source, f"{shape}.{target}")
    api = ctrl_shp.DeformInputs()
    whole = {"deformScale": ("driver", "scale")}
    partial = {"deformScale" + axis: ("other", "scale.scale" + axis)}
    cmds.flushUndo()
    assert api.mode(arm, group="deformScale") == "mixed"
    before_values = tuple(
        cmds.getAttr(f"{shape}.deformScale{a}") for a in "XYZ"
    )
    assert _inputs(shape) == whole | partial
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    api.set_mode(arm, group="deformScale", mode=mode)
    assert _inputs(shape) == (whole if mode == "compound" else partial)
    expected = (
        (2, 3, 4)
        if mode == "compound"
        else tuple(7 if a == axis else 1 for a in "XYZ")
    )
    assert (
        tuple(cmds.getAttr(f"{shape}.deformScale{a}") for a in "XYZ")
        == expected
    )
    opposite = "components" if mode == "compound" else "compound"
    api.set_mode(arm, group="deformScale", mode=opposite)
    assert _inputs(shape) == (partial if mode == "compound" else whole)
    cmds.undo()
    cmds.undo()
    assert _inputs(shape) == whole | partial
    assert (
        tuple(cmds.getAttr(f"{shape}.deformScale{a}") for a in "XYZ")
        == before_values
    )
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    cmds.redo()
    assert _inputs(shape) == (whole if mode == "compound" else partial)
    assert (
        tuple(cmds.getAttr(f"{shape}.deformScale{a}") for a in "XYZ")
        == expected
    )
