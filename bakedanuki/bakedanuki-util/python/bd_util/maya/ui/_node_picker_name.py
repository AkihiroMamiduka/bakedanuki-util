# coding: utf-8
"""ノード欄で使う名前をルート名前空間を基準に解決する。"""

from __future__ import annotations

from typing import cast

from maya.api import OpenMaya as om


def _resolve(name: str) -> om.MSelectionList:
    """ルートから解決した1件のパスを、インスタンスを区別したまま返す。"""
    parts = name.removeprefix("|").split("|")
    if any(
        not part
        or not part.removeprefix(":")
        or "::" in part
        or part.endswith(":")
        for part in parts
    ) or any(c.isspace() or c in "*.[]?/,;\\" for c in name):
        raise ValueError("単一のノード名または DAG パスを指定してください")

    # 相対名前空間が有効でも表示名をそのまま再入力できるようにする
    path = "|".join(":" + part.removeprefix(":") for part in parts)
    if name.startswith("|"):
        path = "|" + path
    matches = om.MSelectionList()
    try:
        matches.add(path)
    except (RuntimeError, TypeError) as exc:
        raise ValueError("指定したノードが見つかりません") from exc
    if matches.length() != 1:
        raise ValueError("同名のノードがあります。DAG パスを指定してください")
    return matches


def resolve_node(name: str) -> om.MObject:
    """名前や DAG パスが示すノードを一意に特定する。"""
    return cast(om.MObject, _resolve(name).getDependNode(0))


def resolve_dag_path(name: str) -> om.MDagPath:
    """表示対象やカメラを一意に特定し、DAG 外のノードを除く。"""
    matches = _resolve(name)
    try:
        return cast(om.MDagPath, matches.getDagPath(0))
    except (RuntimeError, TypeError) as exc:
        raise ValueError(f"DAG ノードを指定してください: {name}") from exc


def display_name(node: om.MObject) -> str:
    """名前空間を含む短名を優先し、同名の場合だけ DAG パスを返す。"""
    fn = om.MFnDependencyNode(node)
    if not node.hasFn(om.MFn.kDagNode) or fn.hasUniqueName():
        return cast(str, fn.absoluteName()).removeprefix(":")
    path = om.MDagPath.getAPathTo(node)
    names: list[str] = []
    while path.length():
        name = om.MFnDependencyNode(path.node()).absoluteName()
        names.append(name.removeprefix(":"))
        path.pop()
    return "|" + "|".join(reversed(names))
