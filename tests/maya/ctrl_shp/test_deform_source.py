# coding: utf-8
"""変形入力への新規接続と単位変換の Undo／Redo を確認する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

import bd_util as bdu
from bd_util.maya.ctrl_shp._deform_source import (
    connect_sources,
    validate_source,
)

pytestmark = pytest.mark.maya


def _plug(name):
    """シーン内で一意なプラグを取得する。"""
    return om.MSelectionList().add(name).getPlug(0)


@pytest.mark.parametrize("shape", ["Cube", "FocusBoundingBox"])
def test_supported_inputs(bd_util_nodes, shape):
    """未使用タイプの接続も含めた全種類の入力をまとめて復旧する。"""
    cmds.createNode("transform", name="driver")
    cmds.createNode("decomposeMatrix", name="result")
    cmds.createNode("bdCtrlShp_Deformable" + shape, name="body")
    pairs = [
        (_plug(src), _plug("body.deform" + dst))
        for src, dst in (
            ("driver.worldMatrix[0]", "Matrix"),
            ("driver.scale", "Scale"),
            ("driver.rotate", "Rotate"),
            ("driver.rotateOrder", "RotateOrder"),
            ("result.outputQuat", "Quat"),
        )
    ]
    manager = bdu.ModifierManager()
    connect_sources(manager, iter(pairs))
    assert all(dst.sourceWithConversion() == src for src, dst in pairs)
    manager.undo_it()
    assert all(not dst.isDestination for _, dst in pairs)
    manager.redo_it()
    assert all(dst.sourceWithConversion() == src for src, dst in pairs)


@pytest.mark.parametrize("compound", [False, True])
def test_convert_units(bd_util_nodes, compound):
    """一括・成分別とも角度変換を一度だけ挟み、変換ノードも履歴に含める。"""
    cmds.currentUnit(angle="deg")
    cmds.createNode("transform", name="driver")
    cmds.createNode("bdCtrlShp_DeformableCube", name="body")
    cmds.setAttr("driver.scale", 45, 30, 60)
    component = "" if compound else "X"
    src = _plug("driver.scale" + component)
    dst = _plug("body.deformRotate" + component)
    manager = bdu.ModifierManager()
    connect_sources(manager, [(src, dst)])
    assert cmds.getAttr("body.deformRotateX") == pytest.approx(45.0)
    assert len(cmds.ls(type="unitConversion")) == 1
    manager.undo_it()
    assert not cmds.ls(type="unitConversion")
    manager.redo_it()
    assert len(cmds.ls(type="unitConversion")) == 1
    assert dst.source() == src
    assert cmds.getAttr("body.deformRotateX") == pytest.approx(45.0)


def test_numeric_elements(bd_util_nodes):
    """単一配列の任意の論理番号と型の異なる数値属性を受け入れる。"""
    cmds.createNode("transform", name="driver")
    cmds.createNode("bdCtrlShp_DeformableCube", name="body")
    cmds.addAttr(
        "driver", longName="values", attributeType="float", multi=True
    )
    cmds.addAttr("driver", longName="count", attributeType="long")
    cmds.setAttr("driver.values[7]", 3.5)
    cmds.setAttr("driver.count", 2)
    cmds.setAttr("driver.tx", 5)
    manager = bdu.ModifierManager()
    pairs = [
        (_plug("driver." + attr), _plug("body.deformScale" + axis))
        for attr, axis in zip(("values[7]", "count", "tx"), "XYZ", strict=True)
    ]
    connect_sources(manager, pairs)
    assert cmds.getAttr("body.deformScale")[0] == pytest.approx((3.5, 2, 5))
    manager.rollback()
    assert all(not dst.isDestination for _, dst in pairs)


def test_matrix_source_types(bd_util_nodes):
    """行列のデータ属性と浮動小数点の行列属性、配列の要素を区別する。"""
    cmds.createNode("transform", name="driver")
    cmds.createNode("bdCtrlShp_DeformableCube", name="body")
    cmds.addAttr("driver", ln="data", dt="matrix")
    cmds.addAttr("driver", ln="single", at="fltMatrix")
    dst = _plug("body.deformMatrix")
    validate_source(_plug("driver.data"), dst)
    validate_source(_plug("driver.single"), dst)
    with pytest.raises(ValueError):
        validate_source(_plug("driver.worldMatrix[0]").array(), dst)


@pytest.mark.parametrize(
    ("source", "target"),
    [
        ("driver.visibility", "ScaleX"),
        ("driver.rotateOrder", "RotateY"),
        ("time1.outTime", "QuatW"),
        ("driver.message", "Matrix"),
        ("driver.scale", "Quat"),
        ("driver.scaleX", "RotateOrder"),
        ("driver.rotateOrder", "Matrix"),
        ("driver.items[5].weight", "ScaleX"),
        ("driver.otherOrder", "RotateOrder"),
        ("invalid.rotateOrder", "RotateOrder"),
        ("driver.translate", "ScaleZ"),
        ("driver.worldMatrix[0]", "ScaleX"),
    ],
)
def test_reject_before_connect(bd_util_nodes, source, target):
    """候補外の型、配列や回転順を弾き、正常な指定も未予約のままにする。"""
    cmds.createNode("transform", name="driver")
    cmds.createNode("network", name="invalid")
    cmds.createNode("bdCtrlShp_DeformableCube", name="body")
    cmds.addAttr("driver", ln="items", at="compound", nc=1, multi=True)
    cmds.addAttr("driver", ln="weight", at="double", parent="items")
    cmds.addAttr(
        "driver", ln="otherOrder", at="enum", en="xyz:yzx:zxy:xzy:yxz:zyx"
    )
    cmds.addAttr(
        "invalid", ln="rotateOrder", at="enum", en="xyz:zxy:yzx:xzy:yxz:zyx"
    )
    manager = bdu.ModifierManager()
    pending = _plug("body.deformRotateX")
    with pytest.raises(ValueError):
        connect_sources(
            manager,
            [
                (_plug("driver.scaleX"), pending),
                (_plug(source), _plug("body.deform" + target)),
            ],
        )
    manager.do_it_dg()
    assert not pending.isDestination
    assert not cmds.ls(type="unitConversion")


def test_validate_without_changing_scene(bd_util_nodes):
    """使用中の入力への接続可否を調べても現在の配線と履歴を維持する。"""
    cmds.createNode("transform", name="driver")
    cmds.createNode("bdCtrlShp_DeformableCube", name="body")
    cmds.connectAttr("driver.sx", "body.deformScaleX")
    cmds.flushUndo()
    dst = _plug("body.deformScaleX")
    src = _plug("driver.rx")
    validate_source(src, dst)
    with pytest.raises(RuntimeError):
        connect_sources(bdu.ModifierManager(), [(src, dst)])
    assert dst.source() == _plug("driver.sx")
    assert cmds.undoInfo(query=True, undoQueueEmpty=True)
