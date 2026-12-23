# coding: utf-8
"""Cube の作成・属性編集と本体やフォーカスの削除を Maya の履歴に登録する。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import cast

from maya.api import OpenMaya as om

from ..mpx_cmd.base import MPxCommandBase
from .attribute_edit import Edits, apply_edits
from .operation import DeleteScope, apply_create_cubes, apply_delete_shapes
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


@dataclass(frozen=True, slots=True)
class _DeleteParams:
    """親のパスと、明示的な切断を許可した場合の削除範囲。"""

    paths: tuple[str, ...]
    scope: DeleteScope | None


class DeleteCtrlShpCubesCommand(MPxCommandBase[_DeleteParams]):
    """本体とフォーカスの切断・削除をまとめて Undo／Redo する。"""

    COMMAND_NAME = "bdDeleteCtrlShpCubes"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """親を明示し、削除範囲の省略時は従来の通常版専用の制限を保つ。"""
        syntax = _syntax()
        syntax.addFlag("-ds", "-deleteScope", om.MSyntax.kString)
        return syntax

    def parse_arguments(self, arg_database: om.MArgDatabase) -> _DeleteParams:
        """親のパスと削除範囲を取得し、未定義の範囲を拒否する。"""
        paths = tuple(arg_database.getObjectStrings())
        if not arg_database.isFlagSet("-deleteScope"):
            return _DeleteParams(paths, None)
        scope = arg_database.flagArgumentString("-deleteScope", 0)
        if scope not in ("all", "focus"):
            raise ValueError(f"未定義の削除範囲です: {scope!r}")
        return _DeleteParams(paths, scope)

    def execute(self, params: _DeleteParams) -> None:
        """実行直前の再検証、切断、削除と失敗時の復旧をまとめる。"""
        apply_delete_shapes(self.nodes, params.paths, params.scope or "cube")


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
