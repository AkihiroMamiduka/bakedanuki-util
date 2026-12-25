# coding: utf-8
"""変形前の本体のローカル境界を、各フォーカスの軸に沿った距離に変換する。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from math import isfinite
from typing import Literal, TypeAlias, cast

from maya import cmds
from maya.api import OpenMaya as om

from .attribute_edit import (
    AttributeEditResult,
    AttributeTarget,
    Edits,
    prepare_edits,
)
from .attributes import AttributeValue, attribute_groups
from .definition import FOCUS_DEFINITION
from .facade import commit_edits
from .inspection import (
    ControllerInput,
    ShapeSummary,
    shape_summary,
    unique_controller_summaries,
)

__all__ = ["FocusFitMode", "base_bounds", "fit_focus"]

FocusFitMode: TypeAlias = Literal["shape", "center", "contain"]
_OFFSETS = tuple(
    attr.name
    for group in attribute_groups(FOCUS_DEFINITION.name)
    if group.name == "Offset"
    for attr in group.attributes
)


def _body_error(state: ShapeSummary) -> str | None:
    """境界を取得できる本体を一意に決められるか調べる。"""
    count = len(state.main_shapes)
    if count == 0:
        return "本体がありません。"
    if count > 1:
        return "本体が複数あります。"
    return None


def _bounds(state: ShapeSummary) -> om.MBoundingBox:
    """ネイティブ側で描画と共通の静的形状を評価し、cm 単位で受け取る。"""
    path = om.MFnDagNode(state.main_shapes[0].m_obj).fullPathName()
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


def base_bounds(controller: ControllerInput) -> om.MBoundingBox:
    """親直下の本体の変形前のローカル境界を cm 単位で返す。

    静的な形状調整を含め、通常版と変形版で同じ結果を返す。
    フォーカスの有無を問わず、選択・配線・Undo 履歴を変更しない。

    Args:
        controller: `shape_names()` のいずれかの本体を1つ持つ親。

    Raises:
        ValueError: 親または本体が一意に決まらない場合。
        RuntimeError: ネイティブコマンドで有効な境界を取得できない場合。
    """
    state = shape_summary(controller)
    error = _body_error(state)
    if error:
        raise ValueError(f"{state.controller_path}  {error}")
    return _bounds(state)


def _axes(box: om.MObject) -> tuple[tuple[int, int], ...]:
    """フォーカスの軸番号を、成分番号と向きの組に展開する。"""
    node = om.MFnDependencyNode(box)
    first = node.findPlug("axis1", False).asShort()
    second = node.findPlug("axis2", False).asShort()

    # SignedShapeAxes.h と同じ重複軸の補正を施し、第3軸を外積で決める
    a, b = first // 2, second // 2
    u = -1 if first % 2 else 1
    v = -1 if second % 2 else 1
    if a == b:
        b, v = (2 if a == 1 else 1), 1
    w = u * v if (b - a) % 3 == 1 else -u * v
    return (a, u), (b, v), (3 - a - b, w)


def _offsets(
    bounds: om.MBoundingBox, box: om.MObject, mode: FocusFitMode
) -> dict[str, AttributeValue]:
    """既存の軸と枠表示を保ち、正負の端までの符号付き距離だけを求める。"""
    lower, upper = bounds.min, bounds.max
    values: dict[str, AttributeValue] = {}
    for i, (axis, sign) in enumerate(_axes(box), 1):
        positive, negative = upper[axis], -lower[axis]
        if mode == "center":
            positive = negative = (positive + negative) * 0.5
        elif mode == "contain":
            positive = negative = max(positive, negative)
        elif sign < 0:
            positive, negative = negative, positive
        values[f"offset{i}P"] = positive
        values[f"offset{i}N"] = negative
    return values


def fit_focus(
    *controllers: ControllerInput, mode: FocusFitMode = "shape"
) -> AttributeEditResult:
    """異なる形状を含む各親の変形前の範囲を既存のフォーカスへ1回の Undo で反映する。

    `shape` は位置と大きさを維持し、`center` は幅を保って原点へ移す。
    `contain` は原点を中心に形状全体を含める。6端のいずれかが編集不能なら
    その親の範囲全体を保護し、理由を `skipped` に返す。
    """
    if mode not in ("shape", "center", "contain"):
        raise ValueError(f"未定義の範囲取得方法です: {mode!r}")
    changed: list[AttributeTarget] = []
    unchanged: list[AttributeTarget] = []
    skipped: list[AttributeTarget] = []
    edits: Edits = {}
    for _, _, state in unique_controller_summaries(controllers):
        boxes = state.focus_bounding_boxes
        reason = _body_error(state)
        if not reason and len(boxes) != 1:
            reason = (
                "フォーカスがありません。"
                if not boxes
                else "フォーカスが複数あります。"
            )
        if not reason:
            values = _offsets(_bounds(state), boxes[0], mode)
            result, pending = prepare_edits(
                (state.controller,), values, "set", "focus"
            )
            if not result.skipped:
                changed.extend(result.changed)
                unchanged.extend(result.unchanged)
                edits.update(pending)
                continue
            item = result.skipped[0]
            reason = f"{item.name}  {item.reason}"

        # 片側だけ更新して中心や幅が変わることを防ぐ
        skipped.extend(
            AttributeTarget(
                state.controller_name, state.controller_path, name, reason
            )
            for name in _OFFSETS
        )
    commit_edits(edits, "focus")
    return AttributeEditResult(
        tuple(changed), tuple(unchanged), tuple(skipped)
    )
