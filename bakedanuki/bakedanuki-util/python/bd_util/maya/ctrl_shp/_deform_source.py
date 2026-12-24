# coding: utf-8
"""変形入力へ新しく指定する接続元の検証と Maya の単位変換を伴う接続。"""

from __future__ import annotations

from collections.abc import Iterable

from maya.api import OpenMaya as om

from ..attr.query import (
    get_data_type_name_from_attr,
    get_numeric_attribute_type_name,
    get_unit_attribute_type_name,
)
from ..node.modifier import ModifierManager

__all__ = ["UNITLESS", "validate_source", "connect_sources"]

UNITLESS = frozenset(
    ("byte", "char", "short", "long", "long long int", "float", "double")
)


def _numeric(plug: om.MPlug) -> bool:
    """単位なし数値、距離、角度の単一成分に絞る。"""
    attr = plug.attribute()
    return not plug.isArray and (
        get_numeric_attribute_type_name(attr) in UNITLESS
        or get_unit_attribute_type_name(attr)
        in ("doubleLinear", "doubleAngle")
    )


def _rotate_order(src: om.MObject, dst: om.MObject) -> bool:
    """回転順序は属性名と全項目の番号・名前が合致する場合だけ許容する。"""
    if not src.hasFn(om.MFn.kEnumAttribute):
        return False
    order = om.MFnEnumAttribute(src)
    expected = om.MFnEnumAttribute(dst)
    if (
        order.name != "rotateOrder"
        or order.getMin() != expected.getMin()
        or order.getMax() != expected.getMax()
    ):
        return False
    try:
        return all(
            order.fieldName(i) == expected.fieldName(i)
            for i in range(expected.getMin(), expected.getMax() + 1)
        )
    except RuntimeError:
        # 番号に欠けがある同名の追加属性も除外する
        return False


def _compatible(src: om.MPlug, dst: om.MPlug) -> bool:
    """Maya が許容する接続のうち、入力の役割と成分数が合うものを選ぶ。"""
    source = om.MFnAttribute(src.attribute())
    target = om.MFnAttribute(dst.attribute())
    if not (
        source.readable
        and source.connectable
        and target.acceptsAttribute(source)
    ):
        return False
    if target.name == "deformMatrix":
        return src.attribute().hasFn(om.MFn.kMatrixAttribute) or (
            get_data_type_name_from_attr(src.attribute()) == "matrix"
        )
    if target.name == "deformRotateOrder":
        return _rotate_order(src.attribute(), dst.attribute())
    if dst.isCompound:
        return (
            src.isCompound
            and src.numChildren() == dst.numChildren()
            and all(_numeric(src.child(i)) for i in range(src.numChildren()))
        )
    return _numeric(src)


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
    # 複合配列の子から始めた場合も、配列を含む祖先を判定する
    current = src
    while True:
        if current.isArray or (current.isElement and current.isCompound):
            raise ValueError(f"新規接続できない配列です。{src.name()}")
        if not current.isChild:
            break
        current = current.parent()
    if not _compatible(src, dst):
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
        if dst.source() != src:
            raise RuntimeError(f"接続できません。{src.name()} → {dst.name()}")
