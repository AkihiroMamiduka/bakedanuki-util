# coding: utf-8
"""シェイプの置換前の子の並びを同じ Undo 履歴で復元する。"""

from __future__ import annotations

from maya import cmds
from maya.api import OpenMaya as om

from ..node.modifier import ModifierManager


def restore_child_order(
    manager: ModifierManager, shape: om.MObject, index: int
) -> None:
    """置換後の子だけを移動し、変更した場合は DAG 操作を確定する。

    Args:
        manager: シェイプの作成までを確定した変更履歴。
        shape: 共有されていない置換後のシェイプ。
        index: 他のシェイプや transform を含む全子の中での0始まりの位置。

    Raises:
        ValueError: 共有、無効な対象または範囲外の位置を指定した場合。
        RuntimeError: 指定した位置に移動できなかった場合。
    """
    if not om.MObjectHandle(shape).isValid() or not shape.hasFn(om.MFn.kShape):
        raise ValueError("有効なシェイプを指定してください。")
    node = om.MFnDagNode(shape)
    if node.isInstanced(True):
        raise ValueError("共有シェイプの並び順は変更できません。")
    parent = om.MFnDagNode(node.parent(0))
    count = parent.childCount()
    if not 0 <= index < count:
        raise ValueError(f"子の位置が範囲外です: {index}")
    if parent.child(index) == shape:
        return
    current = next(i for i in range(count) if parent.child(i) == shape)

    def move() -> None:
        """現在の名前空間に応じたフルパスをコマンドの引数として渡す。"""
        cmds.reorder(node.fullPathName(), relative=index - current)

    # 置換と同じ履歴に積み、取り消し時には旧シェイプの復元より先に戻す
    manager.dag_mod.pythonCommandToExecute(move)
    manager.do_it_dag()
    if parent.child(index) != shape:
        raise RuntimeError(f"{node.fullPathName()} の並び順を戻せません。")
