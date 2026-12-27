# coding: utf-8
"""埋め込みパネルの表示対象をシーンの選択と分けて管理する。"""

from collections.abc import Iterable

from maya import cmds


def connection_name(panel: str) -> str:
    """専用パネルが作成・破棄する表示リストの名前を返す。"""
    return panel + "Objects"


def set_members(connection: str, paths: Iterable[str]) -> None:
    """リスト本体を維持したまま表示対象だけを入れ替える。"""
    cmds.selectionConnection(connection, edit=True, clear=True)
    for path in paths:
        cmds.selectionConnection(connection, edit=True, select=path)
