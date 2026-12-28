# coding: utf-8
"""本体・フォーカスの作成、置換、削除や属性編集を Maya の履歴に登録する。"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar, cast

from maya.api import OpenMaya as om

from ..mpx_cmd.base import MPxCommandBase
from ._build import BuildRequest, Settings, apply_build
from ._edit_command import (
    DEFORM_COMMAND,
    FOCUS_COMMAND,
    ICON_COMMAND,
    EditRequest,
)
from ._pending_draw import DrawHistory
from .attribute_edit import AttributeRole, Edits, apply_edits
from .definition import FOCUS_DEFINITION, shape_definition
from .deformation import DeformConnection, DeformationSettings
from .operation import DeleteScope, ShapeRole, apply_delete_shapes
from .names import CUBE, ShapeName
from .settings import FocusSettings, MainSettings


def _source_identity(handle: om.MObjectHandle) -> tuple[str, str]:
    """有効な接続元の現在のパスと UUID を同期コマンドに渡す。"""
    if not handle.isValid():
        return "", ""
    obj = handle.object()
    node = om.MFnDependencyNode(obj)
    path = (
        om.MFnDagNode(obj).fullPathName()
        if obj.hasFn(om.MFn.kDagNode)
        else node.absoluteName()
    )
    return path, node.uuid().asString()


def _source_handle(path: str, uid: str) -> om.MObjectHandle:
    """接続元の改名に対応し、消失した実体を同名の別ノードに置き換えない。"""
    if path:
        selection = om.MSelectionList()
        try:
            selection.add(path)
            obj = selection.getDependNode(0)
        except RuntimeError:
            return om.MObjectHandle()
        if om.MFnDependencyNode(obj).uuid().asString() == uid:
            return om.MObjectHandle(obj)
    return om.MObjectHandle()


def encode_settings(settings: dict[str, Settings]) -> str:
    """本体の形状名と静的設定に、変形版だけのタイプと接続を付ける。"""
    records: dict[str, list[object]] = {}
    for path, item in settings.items():
        record: list[object] = [
            item.shape_type if isinstance(item, MainSettings) else None,
            item.name,
            item.values,
        ]
        if item.deformation is not None:
            record.append(item.deformation.deform_type)
            record.append(
                [
                    (
                        link.destination,
                        link.source_path,
                        link.source_name,
                        *_source_identity(link.source_node),
                    )
                    for link in item.deformation.connections
                ]
            )
        records[path] = record
    return json.dumps(records, allow_nan=False)


def _decode_settings(raw: str, role: ShapeRole | None) -> dict[str, Settings]:
    """各設定型の検証を通し、接続元は変更前の実体で保持する。"""
    result: dict[str, Settings] = {}
    for path, record in cast(dict[str, list[object]], json.loads(raw)).items():
        shape_type, name, values, *extra = record
        if (shape_type is None) != (role == "focus"):
            raise ValueError("復元する設定とシェイプの役割が一致しません")
        deformation = None
        if extra:
            kind, links = extra
            deformation = DeformationSettings(
                cast(int, kind),
                tuple(
                    DeformConnection(dst, _source_handle(node, uid), attr, src)
                    for dst, attr, src, node, uid in cast(
                        list[tuple[str, str, str, str, str]], links
                    )
                ),
            )
        pairs = cast(list[tuple[str, bool | int | float]], values)
        values_tuple = tuple((key, value) for key, value in pairs)
        result[path] = (
            FocusSettings(cast(str, name), values_tuple, deformation)
            if role == "focus"
            else MainSettings(
                cast(str, name),
                values_tuple,
                deformation,
                shape_type=cast(ShapeName, shape_type),
            )
        )
    return result


def _syntax() -> om.MSyntax:
    """親を1つ以上明示し、選択からの補完を禁止する。"""
    syntax = om.MSyntax()
    syntax.setObjectType(om.MSyntax.kStringObjects, 1)
    syntax.useSelectionAsDefault(False)
    return syntax


_Params = TypeVar("_Params")


class _ShapeCommand(MPxCommandBase[_Params]):
    """初回操作と逆向きの履歴再生にも、変形版の削除前の判定を適用する。"""

    _draw: DrawHistory

    def doIt(self, args: om.MArgList) -> None:
        """プラグイン登録後のリロードにも追従して履歴を取得する。"""
        from . import _pending_draw

        with _pending_draw.capture() as self._draw:
            super().doIt(args)

    def undoIt(self) -> None:
        """新しい側の削除に備え、復帰した古い側を次の描画まで追跡する。"""
        from . import _pending_draw

        _pending_draw.before_removal(
            self._draw.created, self._draw.removal_frame
        )
        super().undoIt()
        _pending_draw.track(self._draw, undo=True)

    def redoIt(self) -> None:
        """初回実行と同じ側を同期し、再作成後の実体を追跡する。"""
        from . import _pending_draw

        _pending_draw.before_removal(
            self._draw.removed, self._draw.removal_frame
        )
        super().redoIt()
        _pending_draw.track(self._draw)


class CreateCtrlShpCubesCommand(_ShapeCommand[BuildRequest]):
    """本体の作成と本体・フォーカスの置換をまとめて Undo／Redo する。"""

    COMMAND_NAME = "bdCreateCtrlShpCubes"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """親のパス、対象の役割、変形の有無と再作成時の設定を受け取る。"""
        syntax = _syntax()
        syntax.addFlag("-st", "-shapeType", om.MSyntax.kString)
        syntax.addFlag("-cs", "-cubeSettings", om.MSyntax.kString)
        syntax.addFlag("-df", "-deformable", om.MSyntax.kBoolean)
        syntax.addFlag("-er", "-existingRole", om.MSyntax.kString)
        return syntax

    def parse_arguments(self, arg_database: om.MArgDatabase) -> BuildRequest:
        """役割と変形状態を検証し、一時保持情報だけをコマンド引数から戻す。"""
        paths = tuple(arg_database.getObjectStrings())
        role: ShapeRole | None = None
        if arg_database.isFlagSet("-existingRole"):
            if arg_database.isFlagSet("-shapeType"):
                raise ValueError(
                    "形状の指定と既存の版だけの変更は併用できません"
                )
            value = arg_database.flagArgumentString("-existingRole", 0)
            if value not in ("main", "focus"):
                raise ValueError(f"未定義の役割です: {value!r}")
            role = value
            definition = FOCUS_DEFINITION if role == "focus" else None
        else:
            # 従来の形状指定なしの呼び出しは Cube を作成する
            name = (
                arg_database.flagArgumentString("-shapeType", 0)
                if arg_database.isFlagSet("-shapeType")
                else CUBE
            )
            definition = shape_definition(name)
        deformable = None
        if arg_database.isFlagSet("-deformable"):
            deformable = arg_database.flagArgumentBool("-deformable", 0)
        settings: dict[str, Settings] = {}
        if arg_database.isFlagSet("-cubeSettings"):
            raw = arg_database.flagArgumentString("-cubeSettings", 0)
            settings = _decode_settings(raw, role)
        return BuildRequest(
            paths, definition, role is not None, deformable, settings
        )

    def execute(self, params: BuildRequest) -> None:
        """実行直前に再検証し、置換と復元に同じ変更履歴を使う。"""
        apply_build(self.nodes, params)


@dataclass(frozen=True, slots=True)
class _DeleteParams:
    """親のパスと、明示的な切断を許可した場合の削除範囲。"""

    paths: tuple[str, ...]
    scope: DeleteScope | None


class DeleteCtrlShpCubesCommand(_ShapeCommand[_DeleteParams]):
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


class EditCtrlShpAttributesCommand(
    MPxCommandBase[tuple[AttributeRole, Edits]]
):
    """複数の親と属性の変更を一つの履歴にまとめる。"""

    COMMAND_NAME = "bdEditCtrlShpAttributes"

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """親パスごとの変更と、親 joint 自体を変更する場合の指定を受け取る。"""
        syntax = om.MSyntax()
        syntax.addArg(om.MSyntax.kString)
        syntax.addFlag("-j", "-joint")
        return syntax

    def parse_arguments(
        self, arg_database: om.MArgDatabase
    ) -> tuple[AttributeRole, Edits]:
        """同名の属性でも本体と親を取り違えないように対象を区別する。"""
        edits = cast(Edits, json.loads(arg_database.commandArgumentString(0)))
        return ("joint" if arg_database.isFlagSet("-joint") else "main"), edits

    def execute(self, params: tuple[AttributeRole, Edits]) -> None:
        """コマンドが管理する変更履歴に編集をまとめる。"""
        role, edits = params
        apply_edits(self.nodes, edits, role=role)


class _EditCommand(_ShapeCommand[EditRequest]):
    """一連の編集をまとめ、必要な場合は一時情報も履歴に同期する。"""

    _update: Callable[[bool], None] | None

    @classmethod
    def create_syntax(cls) -> om.MSyntax:
        """実行中の要求を識別する文字列だけを受け取る。"""
        syntax = om.MSyntax()
        syntax.addArg(om.MSyntax.kString)
        return syntax

    def parse_arguments(self, arg_database: om.MArgDatabase) -> EditRequest:
        """プラグイン登録後にパッケージを再読み込みしても現在の要求を使う。"""
        from ._edit_command import take_request

        return take_request(arg_database.commandArgumentString(0))

    def execute(self, params: EditRequest) -> None:
        """全件正常に確定した後に一時保持の変更を反映する。"""
        params.apply(self.nodes)
        self._update = params.update
        if self._update is not None:
            self._update(True)

    def undoIt(self) -> None:
        """シーンを元に戻してから、操作前の一時情報を復旧する。"""
        super().undoIt()
        if self._update is not None:
            self._update(False)

    def redoIt(self) -> None:
        """初回に確定した変更と一時情報を再適用する。"""
        super().redoIt()
        if self._update is not None:
            self._update(True)


class EditCtrlShpDeformationCommand(_EditCommand):
    """変形入力の編集と接続方式・切断候補の変更をまとめる。"""

    COMMAND_NAME = DEFORM_COMMAND


class EditCtrlShpFocusCommand(_EditCommand):
    """フォーカスの作成・配置・属性編集・削除と削除時の設定の退避をまとめる。"""

    COMMAND_NAME = FOCUS_COMMAND


class ApplyCtrlShpIconSettingsCommand(_EditCommand):
    """本体の形状属性と撮影用カメラの移動・回転を一緒に取り消す。"""

    COMMAND_NAME = ICON_COMMAND
