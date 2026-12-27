# coding: utf-8
"""シーンの本体からアイコン撮影用の静的な形状を取得する。"""

from __future__ import annotations

from typing import cast

from maya.api import OpenMaya as om

from ...node._selection import node_selection
from .._edit_plug import read_value
from ..definition import definition_for_node_type
from ..names import ShapeName
from .settings import IconCaptureSettings, shape_attribute_definitions

__all__ = ["resolve_source", "settings_from_source"]


def _source(value: str | om.MObject) -> tuple[om.MObject, ShapeName]:
    """本体の実体と、通常版・変形版で共通の形状名を一緒に返す。"""
    node = (
        node_selection(value).getDependNode(0)
        if isinstance(value, str)
        else value
    )
    if not om.MObjectHandle(node).isValid() or not node.hasFn(om.MFn.kDagNode):
        raise ValueError("シーン内の本体シェイプまたは親を指定してください")

    # 本体の直接指定では自分自身、親の指定では浅い階層から子の順に調べる
    shapes = om.MItDag()
    shapes.reset(node, om.MItDag.kBreadthFirst, om.MFn.kShape)
    while not shapes.isDone():
        shape = cast(om.MObject, shapes.currentItem())
        definition = definition_for_node_type(
            om.MFnDependencyNode(shape).typeName
        )
        if definition is not None:
            return shape, cast(ShapeName, definition.name)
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
    return _source(value)[0]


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
        形状属性の初期値との差分を cm と度で保持する撮影条件。
        色、描画設定、変形入力や接続は読み取らない。

    Raises:
        ValueError: 本体を特定できない場合、撮影方向や属性値が不正な場合。
    """
    shape, name = _source(value)
    node = om.MFnDependencyNode(shape)
    attributes = {
        attr.name: read_value(node.findPlug(attr.name, False), attr.attr_type)
        for attr in shape_attribute_definitions(name).values()
    }
    return IconCaptureSettings(name, azimuth, elevation, roll, attributes)
