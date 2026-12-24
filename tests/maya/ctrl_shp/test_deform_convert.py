# coding: utf-8
"""変形入力の一括と成分別の初回変換を Maya の直接接続で確認する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp import capture_deformation_settings
from bd_util.maya.ctrl_shp._deform_convert import convert_connections
from bd_util.maya.ctrl_shp._reconnect import resolve_plug
from bd_util.maya.ctrl_shp.deformation import COMPONENTS

pytestmark = pytest.mark.maya


def _links(shape):
    """シーン内の直接接続だけを取得する。"""
    return capture_deformation_settings(
        bdu.Nodes().existing(shape)
    ).connections


@pytest.mark.parametrize(
    "source, group",
    (
        ("driver.scale", "deformScale"),
        ("driver.rotate", "deformRotate"),
        ("decompose.outputQuat", "deformQuat"),
        ("color.output", "deformScale"),
    ),
)
def test_convert_compound_round_trip(bd_util_nodes, source, group):
    """XYZ・XYZW・RGBを定義順に展開し、両方向で評価値と接続元を保つ。"""
    driver = cmds.createNode("transform", name="driver")
    cmds.setAttr("driver.scale", 2.0, 3.0, 5.0)
    cmds.setAttr("driver.rotate", 12.0, -48.0, 80.0)
    cmds.createNode("decomposeMatrix", name="decompose")
    cmds.connectAttr("driver.matrix", "decompose.inputMatrix")
    cmds.createNode("blendColors", name="color")
    original = cmds.createNode("bdCtrlShp_DeformableCube")
    other = cmds.createNode("bdCtrlShp_DeformableFocusBoundingBox")
    cmds.connectAttr(source, f"{original}.{group}")
    before = _links(original)
    cmds.select(driver)
    cmds.flushUndo()

    children = convert_connections(group, "components", before)
    assert tuple(c.destination for c in children) == COMPONENTS[group]
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
    assert cmds.ls(selection=True) == [driver]

    # 別のシェイプへ実際に各成分を接続して元の一括入力と照合する
    manager = bdu.ModifierManager()
    dst = om.MSelectionList().add(other).getDependNode(0)
    for child in children:
        src = resolve_plug(child.source_node.object(), child.source_path)
        manager.dg_mod.connect(
            src, om.MFnDependencyNode(dst).findPlug(child.destination, False)
        )
    manager.do_it_dg()
    assert _links(other) == children
    for name in COMPONENTS[group]:
        assert cmds.getAttr(f"{other}.{name}") == pytest.approx(
            cmds.getAttr(f"{original}.{name}")
        )
    assert convert_connections(group, "compound", children[::-1]) == before


@pytest.mark.parametrize(
    "sources",
    (
        ("a.sx", "a.sy"),
        ("a.sx", "a.sy", "b.sz"),
        ("a.sy", "a.sx", "a.sz"),
        ("a.sx", "a.sx", "a.sz"),
        ("a.sx", "a.sy", "a.tz"),
    ),
)
def test_reject_incomplete_components(bd_util_nodes, sources):
    """成分不足、別の実体、順序違い、重複、一部別属性では一括にまとめない。"""
    cmds.createNode("transform", name="a")
    cmds.createNode("transform", name="b")
    target = cmds.createNode("bdCtrlShp_DeformableCube")
    for source, attr in zip(sources, COMPONENTS["deformScale"]):
        cmds.connectAttr(source, f"{target}.{attr}")
    assert not convert_connections("deformScale", "compound", _links(target))


@pytest.mark.parametrize("mode", ("compound", "components"))
def test_unit_conversion_is_not_bypassed(bd_util_nodes, mode):
    """変換ノードを経由した一括・成分別の接続を直接つなぎ直さない。"""
    driver = cmds.createNode("transform")
    target = cmds.createNode("bdCtrlShp_DeformableCube")
    for axis in ("XYZ" if mode == "compound" else ("",)):
        cmds.connectAttr(
            f"{driver}.scale{axis}", f"{target}.deformRotate{axis}"
        )
    before = _links(target)
    assert all(
        cmds.nodeType(c.source_name) == "unitConversion" for c in before
    )
    assert not convert_connections("deformRotate", mode, before)
    assert _links(target) == before


def test_changed_linear_unit_is_not_reinterpreted(bd_util_nodes):
    """接続後に表示単位が変わり成分別で変換が入る場合は自動展開しない。"""
    driver = cmds.createNode("transform")
    target = cmds.createNode("bdCtrlShp_DeformableCube")
    previous = cmds.currentUnit(query=True, linear=True)
    try:
        cmds.currentUnit(linear="cm")
        cmds.connectAttr(f"{driver}.translate", f"{target}.deformScale")
        before = _links(target)
        assert convert_connections("deformScale", "components", before)
        cmds.currentUnit(linear="m")
        assert not convert_connections("deformScale", "components", before)
    finally:
        cmds.currentUnit(linear=previous)


def test_missing_source_is_not_resolved_by_name(bd_util_nodes):
    """退避後に同名で作られた別ノードから成分を推測しない。"""
    driver = cmds.createNode("transform", name="driver")
    target = cmds.createNode("bdCtrlShp_DeformableCube")
    cmds.connectAttr("driver.scale", f"{target}.deformScale")
    before = _links(target)
    cmds.delete(driver)
    cmds.createNode("transform", name="driver")
    assert not convert_connections("deformScale", "components", before)


@pytest.mark.parametrize("mode", ("compound", "components"))
def test_exclude_compound_array(bd_util_nodes, mode):
    """既存の複合配列要素は読み取れるが、別の方式へ自動変換しない。"""
    driver = cmds.createNode("network")
    cmds.addAttr(driver, longName="vectors", at="double3", multi=True)
    for axis in "XYZ":
        cmds.addAttr(
            driver, longName="vec" + axis, at="double", parent="vectors"
        )
    shape = cmds.createNode("bdCtrlShp_DeformableCube")
    source = f"{driver}.vectors[7]"
    if mode == "components":
        cmds.connectAttr(source, f"{shape}.deformScale")
    else:
        for axis in "XYZ":
            cmds.connectAttr(
                f"{source}.vec{axis}", f"{shape}.deformScale{axis}"
            )
    before = _links(shape)
    assert before and all(
        c.source_path.startswith("vectors[7]") for c in before
    )
    assert not convert_connections("deformScale", mode, before)
    assert _links(shape) == before
