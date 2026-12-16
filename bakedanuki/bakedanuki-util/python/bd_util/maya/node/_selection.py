# coding: utf-8
"""照会対象を選択状態に影響しないローカルの選択リストへ解決する。"""

from maya.api import OpenMaya as om


def node_selection(node_name: object) -> om.MSelectionList:
    """`node_name` に完全一致する既存ノードの選択リストを作る。"""
    if not isinstance(node_name, str):
        raise TypeError("node_nameにはstrを指定してください")
    if not node_name or any(char in node_name for char in ".*?[]"):
        raise ValueError("node_nameには単一の既存node名を指定してください")
    selection = om.MSelectionList()
    try:
        selection.add(node_name)
        if selection.length() != 1:
            raise ValueError(f"nodeを一意に解決できません: {node_name}")
    except RuntimeError as error:
        raise ValueError(f"nodeを一意に解決できません: {node_name}") from error
    return selection
