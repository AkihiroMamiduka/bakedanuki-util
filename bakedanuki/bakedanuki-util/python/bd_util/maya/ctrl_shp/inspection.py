# coding: utf-8
"""既存のコントローラー直下の本体とフォーカス範囲を照会する。"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import TypeAlias, TypeVar, cast

from maya.api import OpenMaya as om

from ..node._selection import node_selection
from ..node.nodes import Nodes
from ..node.operator.node._core import NodeOperator
from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.shape.bd_ctrl_shp_focus_bounding_box import (
    BdCtrlShpFocusBoundingBox,
)
from .definition import ShapeDefinition, definition_for_node_type

__all__ = [
    "ShapeState",
    "shape_state",
    "shape_states",
    "main_shape",
    "focus_bounding_box",
]

ControllerInput: TypeAlias = str | om.MObject | NodeOperator
_Shape = TypeVar("_Shape", bound=Shape)


def _single(
    shapes: tuple[_Shape, ...], controller_path: str, role: str
) -> _Shape | None:
    """複数候補から暗黙に先頭を選ばず、該当する親と候補を示す。"""
    if len(shapes) > 1:
        names = ", ".join(shape.name for shape in shapes)
        raise ValueError(f"{controller_path} に{role}が複数あります: {names}")
    return shapes[0] if shapes else None


@dataclass(frozen=True, slots=True)
class ShapeState:
    """照会時点の親パスと、直下にある役割別のシェイプ。

    Attributes:
        controller_path: 照会時の Maya の名前表記に従った DAG フルパス。
        controller_name: 相対名モードに左右されないネームスペース付き短名。
        main_shapes: 本体の候補を子の順に並べたタプル。
        focus_bounding_boxes: フォーカス範囲の候補を子の順に並べたタプル。
    """

    controller_path: str
    controller_name: str
    main_shapes: tuple[Shape, ...]
    focus_bounding_boxes: tuple[BdCtrlShpFocusBoundingBox, ...]

    @property
    def main_shape(self) -> Shape | None:
        """本体がなければ `None`、複数なら `ValueError` とする。"""
        return _single(self.main_shapes, self.controller_path, "本体")

    @property
    def focus_bounding_box(self) -> BdCtrlShpFocusBoundingBox | None:
        """補助シェイプがなければ `None`、複数なら `ValueError` とする。"""
        return _single(
            self.focus_bounding_boxes, self.controller_path, "FocusBoundingBox"
        )

    @property
    def has_focus_bounding_box(self) -> bool:
        """本体の有無にかかわらず、フォーカス範囲があるかを返す。"""
        return bool(self.focus_bounding_boxes)

    @property
    def definition(self) -> ShapeDefinition | None:
        """一意な本体の形状定義を返す。本体なしは `None`、複数は `ValueError`。"""
        main = self.main_shape
        if main is None or main.NODE_TYPE is None:
            return None
        return definition_for_node_type(main.NODE_TYPE)

    @property
    def shape_type(self) -> str | None:
        """通常版・変形版に共通の形状名を返す。本体なしは `None`、複数は `ValueError`。"""
        definition = self.definition
        return None if definition is None else definition.name

    @property
    def deformable(self) -> bool | None:
        """変形版なら `True`、通常版なら `False`。本体なしは `None`、複数は `ValueError`。"""
        definition = self.definition
        if definition is None:
            return None
        return self.main_shapes[0].NODE_TYPE == definition.deformable_node_type


def _controller_path(controller: object) -> om.MDagPath:
    """既存の transform 系に限定し、名前で明示されたパスを維持する。"""
    selection = None
    if isinstance(controller, str):
        selection = node_selection(controller)
        node = selection.getDependNode(0)
    elif isinstance(controller, NodeOperator):
        node = controller.m_obj
    elif isinstance(controller, om.MObject):
        node = controller
    else:
        raise TypeError("ノード名、MObject、NodeOperatorを指定してください")

    handle = om.MObjectHandle(node)
    if not handle.isAlive() or not handle.isValid():
        raise ValueError("シーン内の有効なコントローラーを指定してください")
    if not node.hasFn(om.MFn.kTransform):
        raise TypeError(
            "コントローラーにはtransform系ノードを指定してください"
        )
    if selection is not None:
        return selection.getDagPath(0)
    return om.MDagPath.getAPathTo(node)


def shape_state(controller: ControllerInput) -> ShapeState:
    """既存の親の直下を一度だけ調べ、本体と補助シェイプの候補を返す。

    プラグインをロードせず、シーンや選択、Undo 履歴を変更しない。
    `NodeOperator` を渡すと、取得したシェイプも同じ変更履歴を共有する。

    Args:
        controller: transform 系の一意なノード名、DAG パス、`MObject`
            または `NodeOperator`。

    Raises:
        TypeError: transform 系以外のノードや未対応の引数を指定した場合。
        ValueError: 名前が曖昧、未作成、削除済みなどで親を取得できない場合。
    """
    return _inspect(_controller_path(controller), controller)


def unique_controller_paths(
    controllers: tuple[ControllerInput, ...],
) -> Iterator[tuple[om.MDagPath, ControllerInput]]:
    """形状照会と属性編集で親を実体ごとにまとめ、最初の指定とパスを保つ。"""
    seen: set[om.MObjectHandle] = set()
    for controller in controllers:
        path = _controller_path(controller)
        handle = om.MObjectHandle(path.node())
        if handle not in seen:
            seen.add(handle)
            yield path, controller


def unique_controller_states(
    controllers: tuple[ControllerInput, ...],
) -> Iterator[tuple[om.MDagPath, ShapeState]]:
    """親の重複を取り除き、指定順に形状を調べる。"""
    for path, controller in unique_controller_paths(controllers):
        yield path, _inspect(path, controller)


def controller_shapes(
    parent: om.MFnDagNode, *, include_focus: bool
) -> Iterator[tuple[om.MObject, str]]:
    """直下の個別形状を子の順に返し、形状照会時だけ補助シェイプも含める。"""
    for index in range(parent.childCount()):
        child = parent.child(index)
        if not child.hasFn(om.MFn.kShape):
            continue
        node_type = om.MFnDependencyNode(child).typeName
        if definition_for_node_type(node_type) is not None or (
            include_focus and node_type == BdCtrlShpFocusBoundingBox.NODE_TYPE
        ):
            yield child, node_type


def _inspect(
    path: om.MDagPath,
    controller: ControllerInput,
) -> ShapeState:
    """解決済みの親の直下を調べ、指定元の変更履歴を引き継ぐ。"""
    parent = om.MFnDagNode(path)
    bd_nodes = None
    mains: list[Shape] = []
    boxes: list[BdCtrlShpFocusBoundingBox] = []

    for child, node_type in controller_shapes(parent, include_focus=True):
        # 本体も補助シェイプもない親には変更履歴を作らない
        if bd_nodes is None:
            manager = (
                controller.modifier_manager
                if isinstance(controller, NodeOperator)
                else None
            )
            bd_nodes = Nodes(modifier_manager=manager)
        if node_type == BdCtrlShpFocusBoundingBox.NODE_TYPE:
            boxes.append(bd_nodes.existing.bdCtrlShp_FocusBoundingBox(child))
        else:
            main = bd_nodes.existing(child)
            if not isinstance(main, Shape):
                raise TypeError(f"{node_type} はShapeではありません")
            mains.append(main)

    # 相対名モードでは DAG パスの末尾から所属リグを復元できない
    return ShapeState(
        controller_path=cast(str, path.fullPathName()),
        controller_name=cast(str, parent.absoluteName()).removeprefix(":"),
        main_shapes=tuple(mains),
        focus_bounding_boxes=tuple(boxes),
    )


def shape_states(*controllers: ControllerInput) -> tuple[ShapeState, ...]:
    """指定順に各コントローラーの状態を返す。引数なしでは空のタプルを返す。"""
    return tuple(shape_state(controller) for controller in controllers)


def main_shape(controller: ControllerInput) -> Shape | None:
    """直下の本体を返す。本体なしは `None`、複数は `ValueError` とする。"""
    return shape_state(controller).main_shape


def focus_bounding_box(
    controller: ControllerInput,
) -> BdCtrlShpFocusBoundingBox | None:
    """直下のフォーカス範囲を返す。該当なしは `None`、複数は `ValueError` とする。"""
    return shape_state(controller).focus_bounding_box
