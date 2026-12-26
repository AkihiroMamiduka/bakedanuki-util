# coding: utf-8
"""既存のコントローラー直下の本体とフォーカス範囲を照会する。"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Literal, NamedTuple, TypeAlias, TypeVar, cast

from maya.api import OpenMaya as om

from ..node._selection import node_selection
from ..node.nodes import Nodes
from ..node.operator.node._core import NodeOperator
from ..node.operator.node.dag.shape._core import Shape
from ..node.operator.node.dag.shape.bd_ctrl_shp_deformable_focus_bounding_box import (
    BdCtrlShpDeformableFocusBoundingBox,
)
from ..node.operator.node.dag.shape.bd_ctrl_shp_focus_bounding_box import (
    BdCtrlShpFocusBoundingBox,
)
from .definition import (
    FOCUS_DEFINITION,
    ShapeDefinition,
    definition_for_node_type,
)
from .names import ShapeName

__all__ = [
    "ShapeNode",
    "ShapeSummary",
    "ShapeState",
    "shape_summary",
    "shape_state",
    "shape_states",
    "main_shape",
    "focus_bounding_box",
]

ControllerInput: TypeAlias = str | om.MObject | NodeOperator
ShapeRole = Literal["main", "focus"]
_FocusBox: TypeAlias = (
    BdCtrlShpFocusBoundingBox | BdCtrlShpDeformableFocusBoundingBox
)
_Shape = TypeVar("_Shape", bound=Shape)


def checked_shape(shape: object) -> tuple[ShapeDefinition, bool]:
    """本体またはフォーカスの設定を読む前に型と実体の有効性を確認する。"""
    if not isinstance(shape, Shape) or shape.NODE_TYPE is None:
        raise TypeError("本体またはフォーカス範囲を指定してください")
    definition = definition_for_node_type(shape.NODE_TYPE, include_focus=True)
    if definition is None:
        raise TypeError(f"{shape.NODE_TYPE} の設定取得は未対応です")
    if not om.MObjectHandle(shape.m_obj).isValid():
        raise ValueError("シーン内の有効なシェイプを指定してください")
    return definition, shape.NODE_TYPE == definition.deformable_node_type


class ShapeNode(NamedTuple):
    """親直下で見つけた本体またはフォーカスの実体と Maya ノード型名。"""

    m_obj: om.MObject
    node_type: str

    @property
    def shape_type(self) -> ShapeName | None:
        """両版に共通の形状名を返す。フォーカスや定義のない型は対象外。"""
        definition = definition_for_node_type(self.node_type)
        return None if definition is None else cast(ShapeName, definition.name)

    @property
    def deformable(self) -> bool:
        """照会時のノード型が本体またはフォーカスの変形版かを返す。"""
        definition = definition_for_node_type(
            self.node_type, include_focus=True
        )
        return (
            definition is not None
            and self.node_type == definition.deformable_node_type
        )


@dataclass(frozen=True, slots=True)
class ShapeSummary:
    """1回の表示や事前確認で使う親と子の情報。シーン変更後は取り直す。

    Attributes:
        controller: 親の実体。
        controller_path: 照会時の親の DAG フルパス。
        controller_name: ネームスペース付きの短名。
        main_shapes: 直下の本体を子の順に並べた候補。
        focus_bounding_boxes: 直下の補助シェイプの実体を子の順に並べた候補。
        first_shape_index: 管理外も含む最初のシェイプの子番号。なければ `None`。
        focus_is_first: 唯一のフォーカスが最初のシェイプか。一意でなければ `None`。
    """

    controller: om.MObject
    controller_path: str
    controller_name: str
    main_shapes: tuple[ShapeNode, ...]
    focus_bounding_boxes: tuple[om.MObject, ...]
    first_shape_index: int | None = None
    focus_is_first: bool | None = None

    def shape_for_role(self, role: ShapeRole) -> ShapeNode | None:
        """親を再走査せず、指定した役割の実体と型だけを返す。

        Args:
            role: 本体は `"main"`、フォーカス範囲は `"focus"`。

        Returns:
            指定した役割のシェイプ。存在しない場合は `None`。

        Raises:
            ValueError: 役割が未定義、候補が複数、または取得後に削除された場合。
        """
        if role == "main":
            if len(self.main_shapes) > 1:
                raise ValueError(
                    f"{self.controller_path} に本体が複数あります"
                )
            if not self.main_shapes:
                return None
            obj = self.main_shapes[0].m_obj
        elif role == "focus":
            if len(self.focus_bounding_boxes) > 1:
                raise ValueError(
                    f"{self.controller_path} にFocusBoundingBoxが複数あります"
                )
            if not self.focus_bounding_boxes:
                return None
            obj = self.focus_bounding_boxes[0]
        else:
            raise ValueError(f"未定義の役割です: {role!r}")

        # Undo履歴に残る削除済みの実体を同名の新しいシェイプとして扱わない
        if not om.MObjectHandle(obj).isValid():
            raise ValueError(
                f"{self.controller_path} の形状を再照会してください"
            )
        if role == "main":
            return self.main_shapes[0]
        return ShapeNode(obj, om.MFnDependencyNode(obj).typeName)

    def to_state(self) -> ShapeState:
        """直下を再走査せず、新規の変更履歴で操作用のシェイプを取得する。"""
        return make_shape_state(self, self.controller)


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
    focus_bounding_boxes: tuple[_FocusBox, ...]
    _focus_is_first: bool | None = None

    @property
    def main_shape(self) -> Shape | None:
        """本体がなければ `None`、複数なら `ValueError` とする。"""
        return _single(self.main_shapes, self.controller_path, "本体")

    @property
    def focus_bounding_box(self) -> _FocusBox | None:
        """補助シェイプがなければ `None`、複数なら `ValueError` とする。"""
        return _single(
            self.focus_bounding_boxes, self.controller_path, "FocusBoundingBox"
        )

    @property
    def has_focus_bounding_box(self) -> bool:
        """本体の有無にかかわらず、フォーカス範囲があるかを返す。"""
        return bool(self.focus_bounding_boxes)

    @property
    def focus_is_first(self) -> bool | None:
        """最初のシェイプがフォーカスかを返す。なしは `None`、複数は `ValueError`。"""
        return (
            self._focus_is_first
            if self.focus_bounding_box is not None
            else None
        )

    @property
    def definition(self) -> ShapeDefinition | None:
        """一意な本体の形状定義を返す。本体なしは `None`、複数は `ValueError`。"""
        main = self.main_shape
        if main is None or main.NODE_TYPE is None:
            return None
        return definition_for_node_type(main.NODE_TYPE)

    @property
    def shape_type(self) -> ShapeName | None:
        """通常版・変形版に共通の形状名を返す。本体なしは `None`、複数は `ValueError`。"""
        definition = self.definition
        # 本体だけを逆引きしているため、フォーカスの名前は含まれない
        return None if definition is None else cast(ShapeName, definition.name)

    @property
    def deformable(self) -> bool | None:
        """変形版なら `True`、通常版なら `False`。本体なしは `None`、複数は `ValueError`。"""
        definition = self.definition
        if definition is None:
            return None
        return self.main_shapes[0].NODE_TYPE == definition.deformable_node_type

    @property
    def focus_deformable(self) -> bool | None:
        """フォーカス範囲の変形版を判定し、なしは `None`、複数は `ValueError` とする。"""
        focus = self.focus_bounding_box
        if focus is None:
            return None
        return focus.NODE_TYPE == FOCUS_DEFINITION.deformable_node_type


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
    return make_shape_state(shape_summary(controller), controller)


def shape_summary(controller: ControllerInput) -> ShapeSummary:
    """`shape_state` と同じ親を調べ、操作オブジェクトを作らず実体と型を返す。"""
    return _inspect(_controller_path(controller))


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


def unique_controller_summaries(
    controllers: tuple[ControllerInput, ...],
) -> Iterator[tuple[om.MDagPath, ControllerInput, ShapeSummary]]:
    """候補の判定用に親の経路を、変更履歴の継承用に最初の指定を保つ。"""
    for path, controller in unique_controller_paths(controllers):
        yield path, controller, _inspect(path)


def _shape_children(
    parent: om.MFnDagNode,
) -> Iterator[tuple[int, om.MObject, str]]:
    """管理対象外のシェイプも含め、全ての子に対する位置とともに返す。"""
    for index in range(parent.childCount()):
        child = parent.child(index)
        if child.hasFn(om.MFn.kShape):
            yield index, child, om.MFnDependencyNode(child).typeName


def controller_shapes(
    parent: om.MFnDagNode, *, include_focus: bool
) -> Iterator[tuple[om.MObject, str, ShapeDefinition]]:
    """直下の個別形状を子の順に返す。"""
    for _, child, node_type in _shape_children(parent):
        definition = definition_for_node_type(
            node_type, include_focus=include_focus
        )
        if definition is not None:
            yield child, node_type, definition


def _inspect(path: om.MDagPath) -> ShapeSummary:
    """子を一度だけ列挙し、本体の判別に使った型を候補判定でも使う。"""
    parent = om.MFnDagNode(path)
    mains: list[ShapeNode] = []
    boxes: list[om.MObject] = []
    first_index = None
    focus_first = None
    for index, child, node_type in _shape_children(parent):
        if first_index is None:
            first_index = index
        definition = definition_for_node_type(node_type, include_focus=True)
        if definition is None:
            continue
        if definition.role == "focus":
            boxes.append(child)
            focus_first = first_index == index
        else:
            mains.append(ShapeNode(child, node_type))

    # 相対名モードでは DAG パスの末尾から所属リグを復元できない
    return ShapeSummary(
        controller=path.node(),
        controller_path=cast(str, path.fullPathName()),
        controller_name=cast(str, parent.absoluteName()).removeprefix(":"),
        main_shapes=tuple(mains),
        focus_bounding_boxes=tuple(boxes),
        first_shape_index=first_index,
        focus_is_first=focus_first if len(boxes) == 1 else None,
    )


def make_shape_state(
    summary: ShapeSummary, controller: ControllerInput
) -> ShapeState:
    """直下を再走査せず、親ごとの変更履歴で本体と補助シェイプを包む。"""
    mains: list[Shape] = []
    boxes: list[_FocusBox] = []
    if summary.main_shapes or summary.focus_bounding_boxes:
        manager = (
            controller.modifier_manager
            if isinstance(controller, NodeOperator)
            else None
        )
        bd_nodes = Nodes(modifier_manager=manager)
        for child in summary.main_shapes:
            main = bd_nodes.existing(child.m_obj)
            if not isinstance(main, Shape):
                raise TypeError(f"{child.node_type} はShapeではありません")
            mains.append(main)
        for child_object in summary.focus_bounding_boxes:
            box = bd_nodes.existing(child_object)
            if not isinstance(box, _FocusBox):
                raise TypeError(
                    f"{box.NODE_TYPE} はフォーカス範囲ではありません"
                )
            boxes.append(box)
    return ShapeState(
        summary.controller_path,
        summary.controller_name,
        tuple(mains),
        tuple(boxes),
        summary.focus_is_first,
    )


def shape_states(*controllers: ControllerInput) -> tuple[ShapeState, ...]:
    """指定順に各コントローラーの状態を返す。引数なしでは空のタプルを返す。"""
    return tuple(shape_state(controller) for controller in controllers)


def main_shape(controller: ControllerInput) -> Shape | None:
    """直下の本体を返す。本体なしは `None`、複数は `ValueError` とする。"""
    return shape_state(controller).main_shape


def focus_bounding_box(
    controller: ControllerInput,
) -> _FocusBox | None:
    """直下のフォーカス範囲を返す。該当なしは `None`、複数は `ValueError` とする。"""
    return shape_state(controller).focus_bounding_box
