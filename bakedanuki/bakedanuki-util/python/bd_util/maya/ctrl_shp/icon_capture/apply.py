# coding: utf-8
"""共有したアイコンの撮影条件を本体と調整用カメラにまとめて反映する。"""

from __future__ import annotations

import math

from maya.api import OpenMaya as om

from ...node.nodes import Nodes
from .._edit_command import ICON_COMMAND, commit_edit
from .._edit_plug import queue_value, read_value
from ..attribute_edit import plug_error, stored_value
from ..attributes import AttributeValue
from .settings import IconCaptureSettings, capture_attribute_definitions
from .source import camera_path, relative_rotation, source_path, world_rotation

__all__ = ["apply_settings"]

_Change = tuple[om.MPlug, str, AttributeValue]


def _check_plug(plug: om.MPlug) -> None:
    """書き込み時に既存の接続やロックを解除せず、操作全体を中止する。"""
    reason = plug_error(plug)
    if reason:
        raise ValueError(f"{plug.name()} を変更できません。{reason}")


def _shape_changes(
    path: om.MDagPath, settings: IconCaptureSettings
) -> list[_Change]:
    """撮影対象の末端属性だけを復元し、差分にない属性は初期値に戻す。"""
    node = om.MFnDagNode(path)
    if (
        node.isFromReferencedFile
        or om.MFnDagNode(node.parent(0)).isFromReferencedFile
        or node.isLocked
        or path.isInstanced()
    ):
        raise ValueError("撮影対象が参照、ロックまたはインスタンスです。")

    # 割合指定時は元の線幅を復元し、差分から省略された場合は1pxに戻す
    definitions = capture_attribute_definitions(
        settings.shape_type,
        include_draw_width=settings.line_width_ratio is not None,
    )
    changes: list[_Change] = []
    for attr in definitions.values():
        plug = node.findPlug(attr.name, False)
        current = read_value(plug, attr.attr_type)
        value = settings.attributes.get(attr.name, attr.default_value)
        value = stored_value(attr, current, value)
        if current != value:
            _check_plug(plug)
            changes.append((plug, attr.attr_type, value))
    return changes


def _camera_changes(
    view: om.MDagPath, shape: om.MDagPath, settings: IconCaptureSettings
) -> list[_Change]:
    """本体基準の向きをワールドに戻し、現在の注視距離で本体の原点を狙う。"""
    if view.length() != 2 or view.isInstanced():
        raise ValueError("ワールド直下のカメラを指定してください。")
    camera = om.MFnCamera(view)
    distance = float(camera.centerOfInterest)
    if not math.isfinite(distance) or distance <= 0:
        raise ValueError("カメラの注視距離が不正です。")
    transform = om.MDagPath(view)
    transform.pop()
    node = om.MFnTransform(transform)
    if node.isFromReferencedFile or node.isLocked:
        raise ValueError("カメラが参照またはロックされています。")
    if shape.fullPathName().startswith(transform.fullPathName() + "|"):
        raise ValueError("カメラの下にある本体には適用できません。")

    # 正投影撮影と同じ ZXY から、調整用カメラ固有の回転順に変換する
    world = relative_rotation(settings) * world_rotation(shape)
    order = node.findPlug("rotateOrder", False).asShort()
    rotation = om.MEulerRotation.decompose(world, order)
    rotation = rotation.closestSolution(node.rotation())
    center = om.MPoint() * shape.inclusiveMatrix()
    position = center + om.MVector(0, 0, distance) * world

    # 回転軸やピボット等が標準と異なり、移動と回転だけで再現できない場合は中止する
    matrix = node.transformation()
    matrix.setRotation(rotation)
    matrix.setTranslation(om.MVector(position), om.MSpace.kTransform)
    target = om.MTransformationMatrix(
        matrix.asMatrix() * transform.exclusiveMatrix()
    )
    if not target.rotation(asQuaternion=True).asMatrix().isEquivalent(
        world, 1e-9
    ) or not (om.MPoint() * target.asMatrix()).isEquivalent(position, 1e-8):
        raise ValueError(
            "このカメラの移動と回転だけでは構図を再現できません。"
        )

    changes: list[_Change] = []
    for i, axis in enumerate("XYZ"):
        for name, kind, value in (
            ("rotate", "doubleAngle", math.degrees(rotation[i])),
            ("translate", "doubleLinear", position[i]),
        ):
            plug = node.findPlug(name + axis, False)
            if not math.isclose(
                read_value(plug, kind), value, rel_tol=1e-14, abs_tol=1e-10
            ):
                _check_plug(plug)
                changes.append((plug, kind, value))
    return changes


def apply_settings(
    value: str | om.MObject,
    camera: str | om.MObject,
    settings: IconCaptureSettings,
) -> None:
    """同じ形状の本体と調整用カメラに撮影条件を適用する。

    省略された形状属性は初期値に、`drawStyle` は省略時に Line に戻します。
    線幅は割合指定時だけ元のピクセル値に戻し、自動調整と Fill では維持します。
    色、変形入力やカメラの投影方法は変更しません。変更がある場合は1回の Undo で
    本体とカメラを戻せます。

    Args:
        value: 本体またはその親の名前、DAG パス、実体。
        camera: ワールド直下のカメラの親またはシェイプ。
        settings: 対象のローカル空間での向きと形状・描画属性の差分。

    Raises:
        ValueError: 形状が異なる、対象が編集できない、構図を再現できない場合。
        RuntimeError: コマンドの読み込みや設定の反映に失敗した場合。
    """
    shape, name = source_path(value, unique=True)
    if name != settings.shape_type:
        raise ValueError(
            f"撮影対象は {name} です。{settings.shape_type} の設定は使えません。"
        )
    view = camera_path(camera)
    changes = _shape_changes(shape, settings)
    changes.extend(_camera_changes(view, shape, settings))
    if not changes:
        return

    def apply(bd_nodes: Nodes) -> None:
        """すべての変更を同じモディファイアで確定する。"""
        manager = bd_nodes.modifier_manager
        for plug, kind, new in changes:
            queue_value(manager.dg_mod, plug, kind, new)
        manager.do_it_dg()

    commit_edit(ICON_COMMAND, apply)
