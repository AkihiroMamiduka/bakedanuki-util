# coding: utf-8
"""調整ビューと正投影の撮影ビューで変形前の境界に対する線幅の割合を揃える。"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import product
from math import isfinite
from typing import Final, cast

from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui

from .._base_bounds import shape_bounds
from .settings import validate_draw_width

# 撮影用の正投影カメラで、ビューの短辺に収める長さ（cm）
ORTHO_SPAN: Final = 2.6


def _corners(path: str) -> Iterator[om.MPoint]:
    """フォーカスや変形入力を含めず、本体のローカル境界の8頂点を返す。"""
    box = shape_bounds(path)
    a, b = box.min, box.max
    for x, y, z in product((a.x, b.x), (a.y, b.y), (a.z, b.z)):
        yield om.MPoint(x, y, z)


def _length(points: list[tuple[float, float]]) -> float:
    """投影した境界を囲む長方形の長辺をサブピクセル精度で返す。"""
    x, y = zip(*points)
    length = max(max(x) - min(x), max(y) - min(y))
    if not isfinite(length) or length <= 1e-10:
        raise ValueError("本体の投影サイズから線幅を計算できません")
    return length


def _view(panel: str) -> omui.M3dView:
    """調整用のモデルパネルに対応するビューを取得する。"""
    try:
        return cast(omui.M3dView, omui.M3dView.getM3dViewFromModelPanel(panel))
    except RuntimeError as exc:
        raise ValueError("調整用のビューが見つかりません") from exc


def camera_ratio(
    path: om.MDagPath, camera: om.MDagPath, panel: str, width: float
) -> float:
    """現在のカメラと親の変換を反映した本体の投影長辺に対する割合を返す。"""
    view = _view(panel)
    if view.getCamera().fullPathName() != camera.fullPathName():
        raise ValueError("調整用ビューと指定されたカメラが一致しません")
    w, h = view.portWidth(), view.portHeight()
    if min(w, h) <= 0:
        raise ValueError("調整用ビューの大きさを取得できません")

    # ドリーやズームの直後でも再描画を待たずに最新の投影行列を使う
    view.updateViewingParameters()
    model = path.inclusiveMatrix() * view.modelViewMatrix()
    projection = view.projectionMatrix()
    points: list[tuple[float, float]] = []
    for corner in _corners(path.fullPathName()):
        eye = corner * model
        clip = eye * projection
        if eye.z >= 0 or clip.w <= 0:
            raise ValueError("本体の境界全体をカメラの前方に収めてください")
        x, y = clip.x / clip.w * w / 2, clip.y / clip.w * h / 2
        if not isfinite(x) or not isfinite(y):
            raise ValueError("調整用ビューに本体の境界を投影できません")
        points.append((x, y))
    return width / _length(points)


def capture_width(
    shape: str, rotation: om.MMatrix, ratio: float, width: int, height: int
) -> float:
    """一時通常版と撮影方向から、正投影で適用する線幅を求める。"""
    scale = min(width, height) / ORTHO_SPAN
    inverse = rotation.transpose()
    points = [corner * inverse for corner in _corners(shape)]
    length = _length([(p.x * scale, p.y * scale) for p in points])
    result = max(1.0, ratio * length)
    validate_draw_width(result)
    return result
