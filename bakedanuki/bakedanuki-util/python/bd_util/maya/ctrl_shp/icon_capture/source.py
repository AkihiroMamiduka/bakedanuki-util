# coding: utf-8
"""シーンの本体とカメラから変形前の形状と撮影方向を取得する。"""

from __future__ import annotations

import math
from typing import cast

from maya.api import OpenMaya as om

from ...node._selection import node_selection
from .._edit_plug import read_value
from ..definition import definition_for_node_type
from ..names import ShapeName
from . import _line_width
from .settings import IconCaptureSettings, capture_attribute_definitions

__all__ = ["resolve_source", "settings_from_source", "settings_from_camera"]


def _path(value: str | om.MObject, *, unique: bool = False) -> om.MDagPath:
    """ワールド座標を使う場合はインスタンスの経路を明示してもらう。"""
    if isinstance(value, str):
        selection = node_selection(value)
        if selection.getDependNode(0).hasFn(om.MFn.kDagNode):
            return cast(om.MDagPath, selection.getDagPath(0))
        raise ValueError("DAG ノードを指定してください")
    node = value
    if not om.MObjectHandle(node).isValid() or not node.hasFn(om.MFn.kDagNode):
        raise ValueError("シーン内の DAG ノードを指定してください")
    path = om.MDagPath.getAPathTo(node)
    if unique and path.isInstanced():
        raise ValueError("インスタンスは DAG パスで指定してください")
    return cast(om.MDagPath, path)


def source_path(
    value: str | om.MObject, *, unique: bool = False
) -> tuple[om.MDagPath, ShapeName]:
    """本体の経路と、通常版・変形版で共通の形状名を一緒に返す。"""
    path = _path(value, unique=unique)

    # 本体の直接指定では自分自身、親の指定では浅い階層から子の順に調べる
    shapes = om.MItDag()
    shapes.reset(path, om.MItDag.kBreadthFirst, om.MFn.kShape)
    while not shapes.isDone():
        shape = cast(om.MObject, shapes.currentItem())
        definition = definition_for_node_type(
            om.MFnDependencyNode(shape).typeName
        )
        if definition is not None:
            return shapes.getPath(), cast(ShapeName, definition.name)
        shapes.next()
    raise ValueError("撮影対象の bdCtrlShp 本体シェイプが見つかりません")


def resolve_source(value: str | om.MObject) -> om.MObject:
    """撮影対象の本体を一つ返す。選択やシーンを変更しない。

    Args:
        value: 本体または親のノード名、DAG パス、実体。親の場合は直下を優先し、
            浅い階層から子の順に最初の本体を選ぶ。Gallery とフォーカスは除く。

    Raises:
        ValueError: 指定が曖昧、無効、または本体が見つからない場合。
    """
    return cast(om.MObject, source_path(value)[0].node())


def _settings(
    shape: om.MDagPath,
    name: ShapeName,
    azimuth: float,
    elevation: float,
    roll: float,
    width_view: tuple[om.MDagPath, str] | None = None,
) -> IconCaptureSettings:
    """形状属性と描画スタイルを取得し、Line の指定時だけ投影寸法を測る。"""
    node = om.MFnDependencyNode(shape.node())
    attributes = {
        attr.name: read_value(node.findPlug(attr.name, False), attr.attr_type)
        for attr in capture_attribute_definitions(name).values()
    }
    ratio = None
    if width_view is not None and attributes["drawStyle"] == 0:
        width = node.findPlug("drawWidth", False).asFloat()
        attributes["drawWidth"] = width
        ratio = _line_width.camera_ratio(shape, *width_view, width)
    return IconCaptureSettings(
        name, azimuth, elevation, roll, attributes, line_width_ratio=ratio
    )


def settings_from_source(
    value: str | om.MObject,
    *,
    azimuth: float = 0.0,
    elevation: float = 0.0,
    roll: float = 0.0,
) -> IconCaptureSettings:
    """本体の変形前の形状と指定した撮影方向から撮影条件を作る。

    Args:
        value: `resolve_source()` と同じ本体または親の指定。
        azimuth: ローカル空間での方位角（度）。既定は 0 度。
        elevation: ローカル空間での仰角（度）。既定は 0 度。
        roll: カメラのローカル Z 軸回りの回転角（度）。既定は 0 度。

    Returns:
        形状属性と `drawStyle` の初期値との差分を保持する撮影条件。
        距離は cm、角度は度。線幅、色、変形入力や接続は含めない。

    Raises:
        ValueError: 本体を特定できない場合、撮影方向や属性値が不正な場合。
    """
    return _settings(*source_path(value), azimuth, elevation, roll)


def relative_rotation(settings: IconCaptureSettings) -> om.MMatrix:
    """本体基準の撮影方向を、適用と保存の照合で共通の回転行列に直す。"""
    return om.MEulerRotation(
        -math.radians(settings.elevation),
        math.radians(settings.azimuth),
        math.radians(settings.roll),
        om.MEulerRotation.kZXY,
    ).asMatrix()


def world_rotation(path: om.MDagPath) -> om.MMatrix:
    """対象とカメラの移動、非一様スケールやシアーを相対回転から除く。"""
    transform = om.MTransformationMatrix(path.inclusiveMatrix())
    # Maya ではスケール 0 でもワールド行列に約 1e-12 が残る
    if any(abs(s) <= 1e-11 for s in transform.scale(om.MSpace.kTransform)):
        raise ValueError("スケールが 0 に近いため撮影方向を決定できません")
    # asRotateMatrix() は非一様スケールを含むため、回転だけを取り出す
    rotation = transform.rotation(asQuaternion=True)
    return cast(om.MMatrix, rotation.asMatrix())


def camera_path(camera: str | om.MObject) -> om.MDagPath:
    """取得と適用で同じ経路のカメラシェイプを特定する。"""
    view = _path(camera, unique=True)
    if not view.node().hasFn(om.MFn.kCamera):
        lenses = [
            view.child(i)
            for i in range(view.childCount())
            if view.child(i).hasFn(om.MFn.kCamera)
        ]
        if len(lenses) != 1:
            raise ValueError("カメラを1つ指定してください")
        view.push(lenses[0])
    return view


def settings_from_camera(
    value: str | om.MObject,
    camera: str | om.MObject,
    *,
    panel: str | None = None,
) -> IconCaptureSettings:
    """本体のローカル空間で見たカメラの向きと、変形前の形状を取得する。

    撮影方向にはカメラの位置や画角を含めず、シーンや選択を変更しません。

    Args:
        value: `resolve_source()` と同じ本体または親。インスタンスは DAG パスで指定。
        camera: カメラシェイプまたは直下にカメラを1つ持つ親の名前、DAG パス、実体。
        panel: 線幅を合わせるモデルパネル名。省略時は線幅を自動調整する。
            Fill では指定してもパネルを照会しない。

    Returns:
        方位角・仰角・ロール（度）と、形状属性と `drawStyle` の差分。
        Line でパネルを指定した場合は元の線幅と、投影した長辺に対する割合も含む。

    Raises:
        ValueError: 対象・カメラ・投影が無効な場合、回転や形状属性が不正な場合。
        RuntimeError: 変形前の境界やビューの情報を取得できない場合。
    """
    shape, name = source_path(value, unique=True)
    view = camera_path(camera)

    # Maya の行ベクトルの積順で本体基準に戻し、撮影用カメラと同じ ZXY で分解する
    relative = world_rotation(view) * world_rotation(shape).transpose()
    angles = om.MEulerRotation.decompose(relative, om.MEulerRotation.kZXY)
    return _settings(
        shape,
        name,
        math.degrees(angles.y),
        -math.degrees(angles.x),
        math.degrees(angles.z),
        (view, panel) if panel is not None else None,
    )
