# coding: utf-8
"""変形入力へ新しく指定する接続元の検証と Maya の単位変換を伴う接続。"""

from __future__ import annotations

from collections.abc import Iterable

from maya.api import OpenMaya as om

from ..attr.connection import UNITLESS, connection_priority, in_compound_array
from ..node.modifier import ModifierManager
from ._connections import same_plug

__all__ = ["UNITLESS", "validate_source", "connect_sources"]


def validate_source(src: om.MPlug, dst: om.MPlug) -> None:
    """切断前にも使えるよう、現在の配線を変えずに接続元の適合性を調べる。

    Args:
        src: 新しい接続元。配列は論理番号を指定した単一要素に限る。
        dst: 型を照合する変形入力。

    Raises:
        ValueError: 自己接続、未対応の配列構成または互換性のない接続元。
    """
    if src == dst:
        raise ValueError(f"同じ属性には接続できません。{src.name()}")
    if src.isArray or in_compound_array(src):
        raise ValueError(f"新規接続できない配列です。{src.name()}")
    if connection_priority(src, dst) is None:
        raise ValueError(
            f"変形入力に接続できません。{src.name()} → {dst.name()}"
        )


def connect_sources(
    manager: ModifierManager, pairs: Iterable[tuple[om.MPlug, om.MPlug]]
) -> None:
    """全件を検証し、必要な単位変換の挿入を含めて同じ履歴に確定する。

    Args:
        manager: 既存入力の切断と初期化に使用した履歴。
        pairs: 新規接続元と切断済みの変形入力の組。

    Raises:
        ValueError: 接続元の型や配列構成が未対応の場合。
        RuntimeError: 入力の競合、ロック、接続の失敗。
    """
    pending = tuple(pairs)
    if not pending:
        return
    for src, dst in pending:
        validate_source(src, dst)
        if dst.isLocked or dst.isDestination:
            raise RuntimeError(f"ロックまたは入力接続があります。{dst.name()}")

    # 単位変換は Maya に任せ、変換をたどった先の指定元を照合する
    for src, dst in pending:
        manager.dg_mod.connect(src, dst)
    manager.do_it_dg()
    for src, dst in pending:
        if not same_plug(dst.source(), src):
            raise RuntimeError(f"接続できません。{src.name()} → {dst.name()}")
