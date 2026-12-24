# coding: utf-8
"""変形入力に使える接続元の列挙をシーン上の実属性で確認する。"""

from collections.abc import Iterator

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya.attr.connection import SourceCandidate, source_candidates
from bd_util.maya.ctrl_shp._deform_source import validate_source

pytestmark = pytest.mark.maya


@pytest.fixture(autouse=True)
def scene(bd_util_nodes: str) -> Iterator[None]:
    """変形入力と標準の接続元を用意し、角度を度に揃える。"""
    cmds.createNode("bdCtrlShp_DeformableCube", name="body")
    cmds.createNode("transform", name="driver")
    previous = cmds.currentUnit(query=True, angle=True)
    try:
        cmds.currentUnit(angle="deg")
        yield
    finally:
        cmds.currentUnit(angle=previous)


def _plug(name: str) -> om.MPlug:
    """配列要素を含むプラグ名を実体に解決する。"""
    return om.MSelectionList().add(name).getPlug(0)


def _candidates(node: str, target: str) -> tuple[SourceCandidate, ...]:
    """ノードと入力を実体に解決し、表示名と優先度を取得する。"""
    source = om.MSelectionList().add(node).getDependNode(0)
    return source_candidates(source, _plug(target))


def test_numeric_priority_and_definition_order() -> None:
    """同型、互換、単位変換の各群で属性の定義順を維持する。"""
    for name, kind in (
        ("testAngle", "doubleAngle"),
        ("testLong", "long"),
        ("testZ", "double"),
        ("testFloat", "float"),
        ("testA", "double"),
        ("testBool", "bool"),
        ("testTime", "time"),
    ):
        cmds.addAttr("driver", longName=name, attributeType=kind)
    cmds.addAttr(
        "driver", longName="testMode", attributeType="enum", enumName="a:b"
    )
    cmds.addAttr(
        "driver", longName="testInput", attributeType="double", readable=False
    )
    definition = om.MFnNumericAttribute()
    attr = definition.create("testBlocked", "tbk", om.MFnNumericData.kDouble)
    definition.connectable = False
    node = om.MSelectionList().add("driver").getDependNode(0)
    om.MFnDependencyNode(node).addAttribute(attr)

    candidates = _candidates("driver", "body.deformScaleX")
    assert [item for item in candidates if item.name.startswith("test")] == [
        SourceCandidate("testZ", False, 0),
        SourceCandidate("testA", False, 0),
        SourceCandidate("testLong", False, 1),
        SourceCandidate("testFloat", False, 1),
        SourceCandidate("testAngle", False, 2),
    ]
    assert SourceCandidate("scaleX", False, 0) in candidates
    assert "scaleX" not in {
        item.name for item in _candidates("driver", "driver.scaleX")
    }


def test_unit_conversion_uses_scene_units() -> None:
    """距離から単位なし数値への変換の要否をシーン単位ごとに調べる。"""
    previous = cmds.currentUnit(query=True, linear=True)
    try:
        cmds.currentUnit(linear="cm")
        cm = _candidates("driver", "body.deformScaleX")
        cmds.currentUnit(linear="m")
        meters = _candidates("driver", "body.deformScaleX")
    finally:
        cmds.currentUnit(linear=previous)
    assert SourceCandidate("translateX", False, 1) in cm
    assert SourceCandidate("translateX", False, 2) in meters


def test_compound_components_and_non_unique_names() -> None:
    """一括入力は成分数と単位、成分別入力は末端名の一意性を考慮する。"""
    cmds.createNode("decomposeMatrix", name="result")
    rotations = _candidates("driver", "body.deformRotate")
    assert SourceCandidate("rotate", False, 0) in rotations
    assert SourceCandidate("scale", False, 2) in rotations
    assert "rotateX" not in {item.name for item in rotations}
    quats = _candidates("result", "body.deformQuat")
    assert SourceCandidate("outputQuat", False, 0) in quats
    assert "outputScale" not in {item.name for item in quats}

    node = cmds.createNode("hierarchyTestNode4")
    values = _candidates(node, "body.deformScaleX")
    names = [item.name for item in values if item.name.endswith("envelope")]
    assert names == [".envelope", "kitA.envelope", "kitB.envelope"]


def test_rotation_order_requires_name_and_fields() -> None:
    """回転順序だけを特別扱いし、名前や項目の並びが異なる列挙を除く。"""
    cmds.createNode("network", name="other")
    cmds.addAttr(
        "other",
        longName="otherOrder",
        attributeType="enum",
        enumName="xyz:yzx:zxy:xzy:yxz:zyx",
    )
    cmds.addAttr(
        "other",
        longName="rotateOrder",
        attributeType="enum",
        enumName="xyz:zxy:yzx:xzy:yxz:zyx",
    )
    cmds.createNode("transform", name="target")
    for dest in ("body.deformRotateOrder", "target.rotateOrder"):
        assert _candidates("driver", dest) == (
            SourceCandidate("rotateOrder", False, 0),
        )
        assert _candidates("other", dest) == ()
    assert _candidates("driver", "other.otherOrder") == ()


def test_multi_is_listed_once_without_creating_elements() -> None:
    """単階層の配列のみを番号なしで列挙し、既存の配線と疎な番号を保つ。"""
    cmds.addAttr(
        "driver", longName="values", attributeType="double", multi=True
    )
    _plug("driver.values[7]").setDouble(3.5)
    cmds.connectAttr("driver.values[7]", "body.deformScaleX")
    cmds.addAttr("driver", longName="matrices", dataType="matrix", multi=True)
    cmds.addAttr("driver", longName="single", attributeType="fltMatrix")
    cmds.addAttr(
        "driver", longName="vectors", attributeType="double3", multi=True
    )
    for axis in "XYZ":
        cmds.addAttr(
            "driver",
            longName="value" + axis,
            attributeType="double",
            parent="vectors",
        )
    cmds.addAttr(
        "driver",
        longName="items",
        attributeType="compound",
        numberOfChildren=1,
        multi=True,
    )
    cmds.addAttr(
        "driver",
        longName="nested",
        attributeType="double",
        parent="items",
        multi=True,
    )
    cmds.flushUndo()

    scalars = _candidates("driver", "body.deformScaleX")
    matrices = _candidates("driver", "body.deformMatrix")
    vectors = _candidates("driver", "body.deformScale")
    assert scalars.count(SourceCandidate("values", True, 0)) == 1
    assert SourceCandidate("worldMatrix", True, 0) in matrices
    assert SourceCandidate("matrices", True, 0) in matrices
    assert SourceCandidate("single", False, 1) in matrices
    assert not any(
        "[" in item.name or item.name in {"vectors", "valueX", "nested"}
        for item in scalars + matrices + vectors
    )

    assert cmds.getAttr("driver.values", multiIndices=True) == [7]
    for name in ("matrices", "vectors", "items"):
        assert not cmds.getAttr("driver." + name, multiIndices=True)
    assert cmds.isConnected("driver.values[7]", "body.deformScaleX")
    assert not cmds.ls(type="unitConversion")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)

    # 末端の要素を直接指定しても、祖先が配列なら接続を許可しない
    source = _plug("driver.items[2].nested[5]")
    destination = _plug("body.deformScaleY")
    with pytest.raises(ValueError, match="配列"):
        validate_source(source, destination)
