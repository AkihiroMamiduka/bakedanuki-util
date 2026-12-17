# coding: utf-8
"""通常版 Cube の一括作成を Maya の Undo 履歴に登録する。"""

from __future__ import annotations

from maya.api import OpenMaya as om

from ..mpx_cmd.base import MPxCommandBase
from .operation import apply_create_cubes


class CreateCtrlShpCubesCommand(MPxCommandBase[tuple[str, ...]]):
    """既存の親に通常版 Cube を追加し、全件をまとめて Undo／Redo する。"""

    COMMAND_NAME = "bdCreateCtrlShpCubes"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """親を1つ以上明示し、選択からの補完を禁止する。"""
        syntax = om.MSyntax()
        syntax.setObjectType(om.MSyntax.kStringObjects, 1)
        syntax.useSelectionAsDefault(False)
        return syntax

    def parse_arguments(
        self, arg_database: om.MArgDatabase
    ) -> tuple[str, ...]:
        """呼び出し元が指定した順で親のパスを取得する。"""
        return tuple(arg_database.getObjectStrings())

    def execute(self, params: tuple[str, ...]) -> None:
        """作成と失敗時の復旧に同じ変更履歴を使う。"""
        apply_create_cubes(self.nodes, params)
