# coding: utf-8
"""ノードの標準属性とユーザー追加属性を Maya の実際の定義で区別する。"""

import pytest
from maya import cmds
from maya.api import OpenMaya as om

from bd_util.maya.ctrl_shp._user_attributes import user_attributes

pytestmark = pytest.mark.maya


@pytest.mark.parametrize(
    "name",
    (
        "Cube",
        "DeformableCube",
        "FocusBoundingBox",
        "DeformableFocusBoundingBox",
    ),
)
def test_local_attributes_are_queried_for_each_shape(bd_util_nodes, name):
    """同じ型でも実体別に、ロック・非表示・複合・配列を含む追加属性を検出する。"""
    first, second = [cmds.createNode(f"bdCtrlShp_{name}") for _ in range(2)]
    shape, other = [
        om.MFnDagNode(om.MSelectionList().add(node).getDependNode(0))
        for node in (first, second)
    ]
    assert not user_attributes(shape)
    assert (
        shape.attributeCount() == om.MNodeClass(shape.typeName).attributeCount
    )

    # 属性の一部が削除されても残った属性を取りこぼさない
    cmds.addAttr(first, ln="temporary", at="bool")
    cmds.addAttr(first, ln="myNote", dt="string", hidden=True)
    cmds.setAttr(f"{first}.myNote", lock=True)
    cmds.addAttr(first, ln="weightsArray", at="compound", nc=1, multi=True)
    cmds.addAttr(first, ln="weightValue", at="double", parent="weightsArray")
    cmds.deleteAttr(f"{first}.temporary")
    assert set(user_attributes(shape)) == {
        "myNote",
        "weightsArray",
        "weightValue",
    }
    assert not user_attributes(other)
    cmds.setAttr(f"{first}.myNote", lock=False)
    cmds.deleteAttr(f"{first}.myNote")
    cmds.deleteAttr(f"{first}.weightsArray")
    assert not user_attributes(shape)
    cmds.undo()
    assert set(user_attributes(shape)) == {"weightsArray", "weightValue"}
    cmds.redo()
    assert not user_attributes(shape)
