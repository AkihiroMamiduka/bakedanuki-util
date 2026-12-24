# coding: utf-8
"""本体とフォーカスの切断済みの変形入力をノードの既定値に戻す。"""

from __future__ import annotations

from collections.abc import Iterable

from maya.api import OpenMaya as om

from ..node.modifier import ModifierManager

__all__ = ["is_default", "reset_inputs"]


def is_default(plug: om.MPlug) -> bool:
    """未接続の変形入力の末端が属性定義の初期値か判定する。"""
    return bool(plug.isDefaultValue())


def _queue_default(modifier: om.MDGModifier, plug: om.MPlug) -> None:
    """成分ごとの既定値と角度の単位を属性定義から取得して予約する。"""
    attr = plug.attribute()
    kind = attr.apiType()
    if kind == om.MFn.kNumericAttribute:
        modifier.newPlugValueDouble(plug, om.MFnNumericAttribute(attr).default)
    elif kind == om.MFn.kDoubleAngleAttribute:
        modifier.newPlugValueMAngle(plug, om.MFnUnitAttribute(attr).default)
    elif kind == om.MFn.kEnumAttribute:
        modifier.newPlugValueShort(plug, om.MFnEnumAttribute(attr).default)
    elif kind == om.MFn.kTypedAttribute:
        # `deformMatrix` は行列データを保持する型付き属性
        modifier.newPlugValue(plug, om.MFnTypedAttribute(attr).default)
    else:
        raise TypeError(f"未対応の変形入力です。{plug.name()}")


def reset_inputs(manager: ModifierManager, plugs: Iterable[om.MPlug]) -> None:
    """切断済みの末端だけを初期化し、変更があれば同じ履歴にまとめて確定する。"""
    pending: list[om.MPlug] = []
    for plug in plugs:
        # 親に一括接続がある場合、子の直接接続だけでは判別できない
        if (
            plug.isCompound
            or plug.isDestination
            or (plug.isChild and plug.parent().isDestination)
        ):
            raise ValueError(f"未接続の末端を指定してください。{plug.name()}")
        if not is_default(plug):
            if plug.isLocked:
                raise ValueError(f"入力がロックされています。{plug.name()}")
            pending.append(plug)

    if pending:
        for plug in pending:
            _queue_default(manager.dg_mod, plug)
        manager.do_it_dg()
