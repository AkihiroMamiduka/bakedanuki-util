# coding: utf-8
"""通常版 Cube の作成・設定の復元・削除・属性編集を Maya の Undo 履歴に登録する。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import cast

from maya.api import OpenMaya as om

from ..mpx_cmd.base import MPxCommandBase
from .attribute_edit import Edits, apply_edits
from .operation import apply_create_cubes, apply_delete_cubes
from .settings import CubeSettings


def _syntax() -> om.MSyntax:
    """親を1つ以上明示し、選択からの補完を禁止する。"""
    syntax = om.MSyntax()
    syntax.setObjectType(om.MSyntax.kStringObjects, 1)
    syntax.useSelectionAsDefault(False)
    return syntax


@dataclass(frozen=True, slots=True)
class _CreateParams:
    """対象の親パスと、再作成する親だけの設定。"""

    paths: tuple[str, ...]
    settings: dict[str, CubeSettings]


class CreateCtrlShpCubesCommand(MPxCommandBase[_CreateParams]):
    """既存の親に通常版 Cube を追加し、全件をまとめて Undo／Redo する。"""

    COMMAND_NAME = "bdCreateCtrlShpCubes"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """親のパスと再作成時の設定を受け取る。"""
        syntax = _syntax()
        syntax.addFlag("-cs", "-cubeSettings", om.MSyntax.kString)
        return syntax

    def parse_arguments(self, arg_database: om.MArgDatabase) -> _CreateParams:
        """文字列で渡された属性を `CubeSettings` に戻して検証する。"""
        paths = tuple(arg_database.getObjectStrings())
        settings: dict[str, CubeSettings] = {}
        if arg_database.isFlagSet("-cubeSettings"):
            raw = arg_database.flagArgumentString("-cubeSettings", 0)
            records = cast(
                dict[str, tuple[str, list[tuple[str, bool | int | float]]]],
                json.loads(raw),
            )
            for path, (name, values) in records.items():
                settings[path] = CubeSettings(
                    name, tuple((key, value) for key, value in values)
                )
        return _CreateParams(paths, settings)

    def execute(self, params: _CreateParams) -> None:
        """本体の作成と設定の復元に同じ変更履歴を使う。"""
        apply_create_cubes(self.nodes, params.paths, params.settings)


class DeleteCtrlShpCubesCommand(MPxCommandBase[tuple[str, ...]]):
    """複数の親から通常版 Cube だけを削除し、まとめて Undo／Redo する。"""

    COMMAND_NAME = "bdDeleteCtrlShpCubes"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """本体を削除する親のパスを明示して受け取る。"""
        return _syntax()

    def parse_arguments(
        self, arg_database: om.MArgDatabase
    ) -> tuple[str, ...]:
        """呼び出し元が指定した順で親のパスを取得する。"""
        return tuple(arg_database.getObjectStrings())

    def execute(self, params: tuple[str, ...]) -> None:
        """削除と失敗時の復旧に同じ変更履歴を使う。"""
        apply_delete_cubes(self.nodes, params)


class EditCtrlShpAttributesCommand(MPxCommandBase[Edits]):
    """複数の親と属性の変更を一つの履歴にまとめる。"""

    COMMAND_NAME = "bdEditCtrlShpAttributes"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """変更前後の値を親パスと属性名ごとに受け取る。"""
        syntax = om.MSyntax()
        syntax.addArg(om.MSyntax.kString)
        return syntax

    def parse_arguments(self, arg_database: om.MArgDatabase) -> Edits:
        """事前確認した項目だけを復元する。"""
        return cast(Edits, json.loads(arg_database.commandArgumentString(0)))

    def execute(self, params: Edits) -> None:
        """コマンドが管理する変更履歴に編集をまとめる。"""
        apply_edits(self.nodes, params)
