# coding: utf-8
"""本体とフォーカス範囲に共通する変形タイプと直接接続を読み取る。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Literal

from maya.api import OpenMaya as om

from ..node.operator.node.dag.shape._core import Shape
from ._connections import ConnectionQuery, plug_path
from ._reconnect import resolve_plug
from .definition import ShapeDefinition
from .inspection import checked_shape

__all__ = [
    "COMPONENTS",
    "INPUTS",
    "SCALE_INPUTS",
    "SCALE_TYPE",
    "DeformConnection",
    "DeformationSettings",
    "capture_deformation_settings",
]

COMPONENTS = {
    name: tuple(f"{name}{axis}" for axis in axes)
    for name, axes in (
        ("deformScale", "XYZ"),
        ("deformQuat", "XYZW"),
        ("deformRotate", "XYZ"),
    )
}
SCALE_INPUTS = ("deformScale", *COMPONENTS["deformScale"])
SCALE_TYPE = 1
INPUTS = (
    "deformMatrix",
    *(
        key
        for name, children in COMPONENTS.items()
        for key in (name, *children)
    ),
    "deformRotateOrder",
)


@dataclass(frozen=True, slots=True)
class DeformConnection:
    """変形入力への直接接続を、取得元のシェイプに依存せず保持する。

    Attributes:
        destination: 接続先の属性のロングネーム。成分別なら `deformScaleX` など。
        source_node: 単位変換ノードを含む直接の接続元の実体。参照前に
            `isValid()` で削除の有無を確認する。
        source_path: 接続元の親属性と論理インデックスを含む相対属性パス。
        source_name: 取得時点の名前空間付き短名。接続元の同一性は
            `source_node` で判定し、改名の前後でも比較できる。
        source_uuid: 同時復元する配線の照合用に取得した接続元の UUID。未取得なら空文字。
    """

    destination: str
    source_node: om.MObjectHandle
    source_path: str
    source_name: str = field(compare=False)
    source_uuid: str = field(
        default="", compare=False, repr=False, kw_only=True
    )
    _previous: tuple[om.MObjectHandle, ...] = field(
        default=(), compare=False, repr=False, kw_only=True
    )

    def source_plug(self, *, skip_conversion: bool = True) -> om.MPlug | None:
        """接続元を実体と相対パスで取得する。手動切断中の候補にも使える。

        Args:
            skip_conversion: 既定では単位変換前のプラグを返す。
                `False` なら配線復元に使う直接の接続元を返す。

        Returns:
            指定された接続元。ノードや属性の消失、変換元の欠落時は `None`。
        """
        if not self.source_node.isValid():
            return None
        node = self.source_node.object()
        plug = resolve_plug(node, self.source_path)
        if (
            skip_conversion
            and plug is not None
            and node.hasFn(om.MFn.kUnitConversion)
            and self.source_path == "output"
        ):
            upstream = (
                om.MFnDependencyNode(node).findPlug("input", False).source()
            )
            return None if upstream.isNull else upstream
        return plug

    def remap_source(
        self,
        replacements: (
            Mapping[om.MObjectHandle, om.MObjectHandle] | None
        ) = None,
    ) -> DeformConnection:
        """置換と Undo／Redo に追従した接続元を返す。名前では再検索しない。

        Args:
            replacements: 今回置換したシェイプの旧実体から新実体への対応。
                省略時は既に記録された実体だけを照合する。

        Returns:
            現在の実体に対応した接続。変更がないときと、接続元が消失した
            ときは元の記録を返す。シーンの配線は変更しない。
        """
        if self.source_node.isValid():
            return self
        handles = (self.source_node, *self._previous)
        for old in handles:
            if not old.isAlive():
                continue
            current = replacements.get(old, old) if replacements else old
            if current.isValid():
                previous = tuple(
                    h for h in handles if h != current and h.isAlive()
                )
                return replace(
                    self,
                    source_node=current,
                    source_uuid=om.MFnDependencyNode(current.object())
                    .uuid()
                    .asString(),
                    _previous=previous,
                )
        return self

    def __post_init__(self) -> None:
        """未対応の入力や接続元の欠落を拒否する。"""
        if self.destination not in INPUTS:
            raise ValueError(f"変形入力の対象外です: {self.destination!r}")
        if type(self.source_node) is not om.MObjectHandle:
            raise TypeError("接続元の MObjectHandle を指定してください")
        if type(self.source_path) is not str or not self.source_path:
            raise ValueError("接続元の相対属性パスを指定してください")
        if type(self.source_name) is not str or not self.source_name:
            raise ValueError("接続元の短名を指定してください")


@dataclass(frozen=True, slots=True)
class DeformationSettings:
    """変形タイプと、選択していないタイプを含む全変形入力の配線。

    Attributes:
        deform_type: Matrix、Scale、Quat、Rotate の順に 0～3。
            `deformType` のない軸カラーの変形版では Scale を示す 1。
        connections: 直接接続のある変形入力だけを保持する。
    """

    deform_type: int
    connections: tuple[DeformConnection, ...] = ()

    def __post_init__(self) -> None:
        """同じ入力の重複を禁止し、親と子の同時接続は許可する。"""
        if type(self.deform_type) is not int:
            raise TypeError("変形タイプは整数で指定してください")
        if self.deform_type not in range(4):
            raise ValueError(f"未定義の変形タイプです: {self.deform_type}")
        if type(self.connections) is not tuple or not all(
            type(item) is DeformConnection for item in self.connections
        ):
            raise TypeError(
                "変形接続は DeformConnection のタプルで指定してください"
            )
        destinations = {item.destination for item in self.connections}
        if len(destinations) != len(self.connections):
            raise ValueError("同じ変形入力への接続が重複しています")

    def for_scale(self) -> DeformationSettings:
        """軸カラーの変形版が持つ Scale の直接接続だけを取り出す。"""
        return DeformationSettings(
            SCALE_TYPE,
            tuple(
                c for c in self.connections if c.destination in SCALE_INPUTS
            ),
        )

    def with_scale_from(
        self, current: DeformationSettings
    ) -> DeformationSettings:
        """退避中の変形タイプと他の配線を維持し、Scale の配線だけを差し替える。

        Args:
            current: 現在の設定。切断済みの Scale 入力は未接続のままにする。

        Returns:
            変形入力の宣言順に接続をまとめた設定。
        """
        links = {
            c.destination: c
            for c in self.connections
            if c.destination not in SCALE_INPUTS
        }
        links.update(
            (c.destination, c)
            for c in current.connections
            if c.destination in SCALE_INPUTS
        )
        return DeformationSettings(
            self.deform_type, tuple(links[k] for k in INPUTS if k in links)
        )

    def connection_mode(
        self, name: str
    ) -> Literal["compound", "components", "mixed"] | None:
        """複合属性の直接接続から接続方式を判定する。

        Args:
            name: `deformScale`、`deformQuat`、`deformRotate` のいずれか。

        Returns:
            一括は `compound`、成分別は `components`、混在は `mixed`、
            配線がなければ `None`。回転順序の接続は判定に含めない。

        Raises:
            ValueError: 対応する複合属性以外を指定した場合。
        """
        if name not in COMPONENTS:
            raise ValueError(f"変形入力の複合属性を指定してください: {name!r}")
        destinations = {item.destination for item in self.connections}
        has_children = not destinations.isdisjoint(COMPONENTS[name])
        if name in destinations:
            return "mixed" if has_children else "compound"
        return "components" if has_children else None


def capture_deformation_settings(shape: Shape) -> DeformationSettings:
    """変形タイプと入力接続を読み取り、シーン、選択、Undo 履歴を維持する。

    Args:
        shape: 本体32形状またはフォーカス範囲の変形版。

    Returns:
        未接続入力の手入力値や接続中の評価値を含まない変形設定。

    Raises:
        TypeError: 対象外のシェイプを指定した場合。
        ValueError: シェイプが削除済みの場合。
    """
    definition, deformable = checked_shape(shape)
    if not deformable:
        raise TypeError("本体またはフォーカス範囲の変形版を指定してください")

    return read_deformation(om.MFnDependencyNode(shape.m_obj), definition)


def read_deformation(
    node: om.MFnDependencyNode, definition: ShapeDefinition
) -> DeformationSettings:
    """検証済みの変形版から入力だけを直接取得し、出力の退避や共有は行わない。"""
    return _settings(
        node,
        ((plug, None) for plug in node.getConnections() if plug.isDestination),
        scale_only=definition.scale_only,
    )


def settings_from_query(
    node: om.MFnDependencyNode,
    definition: ShapeDefinition,
    query: ConnectionQuery,
) -> DeformationSettings:
    """表示側で解決済みの型と直接接続を使い、変形版への入力だけを読む。"""
    handle = om.MObjectHandle(node.object())
    return _settings(
        node,
        (
            (link.destination, link.source)
            for link in query.links(handle)
            if link.destination_node == handle
        ),
        scale_only=definition.scale_only,
    )


def _settings(
    node: om.MFnDependencyNode,
    pairs: Iterable[tuple[om.MPlug, om.MPlug | None]],
    *,
    scale_only: bool,
) -> DeformationSettings:
    """親と子の直接接続を区別し、単位変換を含めた接続元の実体を記録する。"""
    inputs = SCALE_INPUTS if scale_only else INPUTS
    connections: dict[str, DeformConnection] = {}
    for plug, source in pairs:
        name = om.MFnAttribute(plug.attribute()).name
        if name not in inputs:
            continue
        if source is None:
            source = plug.sourceWithConversion()
        source_node = source.node()
        source_fn = om.MFnDependencyNode(source_node)
        connections[name] = DeformConnection(
            name,
            om.MObjectHandle(source_node),
            plug_path(source),
            source_fn.absoluteName().removeprefix(":"),
            source_uuid=source_fn.uuid().asString(),
        )

    # Maya の接続順によらず、親、各成分の順で比較できるようにする
    return DeformationSettings(
        (
            SCALE_TYPE
            if scale_only
            else node.findPlug("deformType", False).asShort()
        ),
        tuple(connections[key] for key in inputs if key in connections),
    )
