# coding: utf-8
"""フォーカス範囲とアイコンの線幅に共通の、変形前の本体の境界取得。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from math import isfinite
from typing import cast

from maya import cmds
from maya.api import OpenMaya as om


def shape_bounds(path: str) -> om.MBoundingBox:
    """指定した本体の静的な形状をネイティブ側で評価し、cm 単位で返す。"""
    command = cast(
        Callable[[str], Sequence[float]] | None,
        getattr(cmds, "bdCtrlShpBaseBounds", None),
    )
    if command is None:
        raise RuntimeError(
            "範囲取得には bdCtrlShpBaseBounds が必要です。"
            "bdUtilNodes.mll を更新して Maya を再起動してください。"
        )
    try:
        values = command(path)
    except RuntimeError as error:
        raise RuntimeError(
            f"{path} の変形前の境界を取得できません。"
            "全形状に対応した bdUtilNodes.mll を使用してください。"
        ) from error
    if (
        len(values) != 6
        or not all(map(isfinite, values))
        or any(values[i] > values[i + 3] for i in range(3))
    ):
        raise RuntimeError(f"{path} の変形前の境界が不正です。")
    return om.MBoundingBox(om.MPoint(*values[:3]), om.MPoint(*values[3:]))
