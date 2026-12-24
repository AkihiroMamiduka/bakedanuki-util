# coding: utf-8
"""シェイプの直接接続を両端から退避し、削除を予約する前に切断する。"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import cast

from maya.api import OpenMaya as om

from ..node.modifier import ModifierManager

__all__ = [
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


def shape_connections(
    shapes: Iterable[om.MObject],
) -> tuple[ShapeConnection, ...]:
    """対象全体の入力と出力を、単位変換ノードを含む直接の組で一度ずつ取得する。"""
    targets = dict.fromkeys(om.MObjectHandle(shape) for shape in shapes)
    connections: list[ShapeConnection] = []
    for handle in targets:
        node = om.MFnDependencyNode(handle.object())
        for plug in node.getConnections():
            # 親の一括接続と子の成分別接続は、それぞれ直接の配線だけを扱う
            if plug.isDestination:
                connections.append(
                    ShapeConnection.capture(plug.sourceWithConversion(), plug)
                )
            if plug.isSource:
                # 両端が処理対象なら接続先の入力として一度だけ採用する
                for dest in plug.destinationsWithConversions():
                    if om.MObjectHandle(dest.node()) not in targets:
                        connections.append(ShapeConnection.capture(plug, dest))
    return tuple(connections)


def disconnect_error(link: ShapeConnection) -> str | None:
    """切断や Undo 時の再接続を妨げる接続先のロックを調べる。"""
    if link.destination.isLocked:
        return f"接続先 {link.destination.name()} がロックされています。"
    return None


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
    # 古いプラグで別の配線を切断しないよう、実行直前に全件を照合する
    current = shape_connections(shapes)
    if set(current) != set(connections):
        raise RuntimeError("事前確認後にシェイプの接続が変更されました。")
    if not current:
        return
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
