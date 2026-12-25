# coding: utf-8
"""表示時の直接接続を共有し、削除の実行時に両端を改めて退避・切断する。"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator
from dataclasses import dataclass, field
from typing import NamedTuple, cast

from maya.api import OpenMaya as om

from ..node.modifier import ModifierManager

__all__ = [
    "ConnectionQuery",
    "DirectConnection",
    "ShapeConnection",
    "plug_path",
    "same_plug",
    "shape_connections",
    "disconnect_error",
    "disconnect_shapes",
]


def plug_path(plug: om.MPlug) -> str:
    """親属性、配列の論理番号を含む属性の相対パスをロングネームで返す。"""
    return cast(
        str,
        plug.partialName(
            includeNonMandatoryIndices=True,
            includeInstancedIndices=True,
            useAlias=False,
            useFullAttributePath=True,
            useLongNames=True,
        ),
    )


def same_plug(actual: om.MPlug, expected: om.MPlug) -> bool:
    """MPlug の等値比較で区別できない配列番号も含め、同じ入力元か調べる。"""
    return (
        not actual.isNull
        and not expected.isNull
        and actual.node() == expected.node()
        and plug_path(actual) == plug_path(expected)
    )


@dataclass(frozen=True, slots=True)
class ShapeConnection:
    """切断前のプラグと、切断後も参照できる両端の実体と属性パス。

    `source` と `destination` は切断を予約するまでに限り使用する。
    復元先はノードのハンドルと相対パスで特定し、取得時の属性定義で
    互換性を確認する。元のプラグ名は復元できなかった場合の警告用。
    """

    source: om.MPlug = field(compare=False, repr=False)
    destination: om.MPlug = field(compare=False, repr=False)
    source_node: om.MObjectHandle
    source_path: str
    destination_node: om.MObjectHandle
    destination_path: str
    source_attr: om.MObject = field(compare=False, repr=False)
    destination_attr: om.MObject = field(compare=False, repr=False)
    source_name: str = field(compare=False)
    destination_name: str = field(compare=False)

    @classmethod
    def capture(
        cls, source: om.MPlug, destination: om.MPlug
    ) -> ShapeConnection:
        """取得時に実体と相対パスを保存し、同名の別ノードを区別する。"""
        return cls(
            source,
            destination,
            om.MObjectHandle(source.node()),
            plug_path(source),
            om.MObjectHandle(destination.node()),
            plug_path(destination),
            source.attribute(),
            destination.attribute(),
            source.name(),
            destination.name(),
        )


def _pairs(
    plugs: Iterable[om.MPlug], targets: Collection[om.MObjectHandle]
) -> Iterator[tuple[om.MPlug, om.MPlug]]:
    """対象の両端を照会する配線は、入力側でだけ列挙する。"""
    for plug in plugs:
        # 親の一括接続と子の成分別接続は、それぞれ直接の配線だけを扱う
        if plug.isDestination:
            yield plug.sourceWithConversion(), plug
        if plug.isSource:
            for dest in plug.destinationsWithConversions():
                if om.MObjectHandle(dest.node()) not in targets:
                    yield plug, dest


def shape_connections(
    shapes: Iterable[om.MObject],
) -> tuple[ShapeConnection, ...]:
    """実行用に、切断後も復元できる両端の属性パスと名前を退避する。"""
    targets = dict.fromkeys(om.MObjectHandle(shape) for shape in shapes)
    links: list[ShapeConnection] = []
    for handle in targets:
        plugs = om.MFnDependencyNode(handle.object()).getConnections()
        if plugs:
            for source, dest in _pairs(plugs, targets):
                links.append(ShapeConnection.capture(source, dest))
    return tuple(links)


class DirectConnection(NamedTuple):
    """表示用のプラグと両端の実体、照会時点のロックによる中止理由。"""

    source: om.MPlug
    destination: om.MPlug
    source_node: om.MObjectHandle
    destination_node: om.MObjectHandle
    destination_error: str | None


def _direct_connections(
    handle: om.MObjectHandle,
) -> tuple[DirectConnection, ...]:
    """他の候補では対象外になる端点も含め、1シェイプの入出力を保存する。"""
    plugs = om.MFnDependencyNode(handle.object()).getConnections()
    if not plugs:
        return ()
    return tuple(
        DirectConnection(
            source,
            dest,
            om.MObjectHandle(source.node()),
            om.MObjectHandle(dest.node()),
            _destination_error(dest),
        )
        for source, dest in _pairs(plugs, (handle,))
    )


class ConnectionQuery:
    """表示更新中だけ、シェイプ単位で未接続も含めた直接の配線を共有する。"""

    def __init__(self) -> None:
        """実際に必要になったシェイプだけを初回に照会する。"""
        self._links: dict[om.MObjectHandle, tuple[DirectConnection, ...]] = {}

    def links(self, handle: om.MObjectHandle) -> tuple[DirectConnection, ...]:
        """削除候補から外れたシェイプでも変形入力を表示するときは照会する。"""
        links = self._links.get(handle)
        if links is None:
            links = _direct_connections(handle)
            self._links[handle] = links
        return links

    def for_shapes(
        self, targets: Collection[om.MObjectHandle]
    ) -> Iterator[DirectConnection]:
        """候補ごとに削除対象を判定し直し、両端が対象なら入力側だけを採る。"""
        for handle in targets:
            for link in self.links(handle):
                if (
                    link.destination_node == handle
                    or link.destination_node not in targets
                ):
                    yield link


def _destination_error(destination: om.MPlug) -> str | None:
    """切断や Undo 時の再接続を妨げる接続先のロックを調べる。"""
    if destination.isLocked:
        return f"接続先 {destination.name()} がロックされています。"
    return None


def disconnect_error(link: ShapeConnection | DirectConnection) -> str | None:
    """表示の候補間でロックを共有し、実行用の配線はその場で調べ直す。"""
    if isinstance(link, DirectConnection):
        return link.destination_error
    return _destination_error(link.destination)


def disconnect_shapes(
    manager: ModifierManager,
    shapes: tuple[om.MObject, ...],
    connections: tuple[ShapeConnection, ...],
) -> None:
    """削除の事前確認時と同じ配線を一括切断し、対象全件の未接続を確認する。

    削除の予約はこの処理が正常に完了してから別の modifier で行う。
    失敗時は呼び出し側で `manager.rollback()` により操作全体を取り消す。

    Args:
        manager: 削除と同じ履歴を管理する `ModifierManager`。
        shapes: 削除する全シェイプ。
        connections: `shape_connections(shapes)` で退避した接続。

    Raises:
        ValueError: 接続先がロックされている場合。
        RuntimeError: 配線が変化した場合や切断に失敗した場合。
    """
    # 退避時に配線がなければ、1本でも接続が増えた時点で中止する
    if not connections:
        if any(om.MFnDependencyNode(obj).getConnections() for obj in shapes):
            raise RuntimeError("事前確認後にシェイプの接続が変更されました。")
        return

    # 古いプラグで別の配線を切断しないよう、実行直前に全件を照合する
    current = shape_connections(shapes)
    if set(current) != set(connections):
        raise RuntimeError("事前確認後にシェイプの接続が変更されました。")
    for link in current:
        if error := disconnect_error(link):
            raise ValueError(error)
    for link in current:
        manager.dg_mod.disconnect(link.source, link.destination)
    manager.do_it_dg()

    # コールバック等で接続が残った場合も、連動削除の前に中止する
    for shape in shapes:
        node = om.MFnDependencyNode(shape)
        if node.getConnections():
            raise RuntimeError(f"{node.name()} に接続が残っています。")
