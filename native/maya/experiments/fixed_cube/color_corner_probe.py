"""検証専用の Maya 本体で ColorCornerCube の角の表裏を検査する。"""

from __future__ import annotations

import ctypes

from maya import cmds
from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui


def _center(panel: str) -> bytes:
    """正投影カメラを向けた色面の中央の RGB を読む。"""
    cmds.refresh(force=True)
    image = om.MImage()
    view = omui.M3dView.getM3dViewFromModelPanel(panel)
    view.readColorBuffer(image, True)
    width, height = image.getSize()
    if min(width, height) < 100 or not image.pixels():
        raise RuntimeError(f"{panel} の表示領域または画像を確認してください。")
    offset = 4 * ((height // 2) * width + width // 2)
    return ctypes.string_at(image.pixels() + offset, 3)


def _check_axis(
    panel: str, camera: str, shape: str, axis: int, sign: int
) -> None:
    """本体の手前半分を除き、遮蔽と片面描画を区別する。"""
    # カメラの視線を対象の色面に垂直に合わせる
    angles = ((0, 90, 0), (-90, 0, 0), (0, 0, 0))
    opposite = ((0, -90, 0), (90, 0, 0), (0, 180, 0))
    colors = []
    for side in (sign, -sign):
        position = [0.4, 0.4, 0.4]
        position[axis] = 5.0 * side
        rotation = angles[axis] if side > 0 else opposite[axis]
        cmds.setAttr(f"{camera}.translate", *position)
        cmds.setAttr(f"{camera}.rotate", *rotation)
        cmds.setAttr(f"{camera}.nearClipPlane", 0.1 if side == sign else 5.0)
        for style in (0, 1, 0):
            cmds.setAttr(f"{shape}.drawStyle", style)
            colors.append(_center(panel))

    # 表側の実測値を基準にして、表示変換による色の違いを許容する
    front = colors[0]
    if (
        front[axis] <= max(front[:axis] + front[axis + 1 :])
        or colors[:4] != [front] * 4
        or colors[4] == front
        or colors[5] != front
    ):
        raise AssertionError(
            f"{shape} の {'XYZ'[axis]} 面、符号 {sign} の表裏が不正です。"
            f"表・裏の Line → Fill → Line は {list(map(tuple, colors))}"
        )


def run(panel: str) -> None:
    """専用の空シーンで両版の三面を調べ、カメラを元に戻す。"""
    if (
        cmds.about(batch=True)
        or cmds.file(query=True, sceneName=True)
        or set(cmds.ls(assemblies=True)) - {"persp", "top", "side", "front"}
        or cmds.ls(selection=True)
        or cmds.currentUnit(query=True, linear=True) != "cm"
        or cmds.currentUnit(query=True, angle=True) != "deg"
    ):
        raise RuntimeError("cm・度を使う検証専用の新規シーンが必要です。")
    if (
        cmds.modelEditor(panel, query=True, rendererName=True) != "vp2Renderer"
        or cmds.modelEditor(panel, query=True, grid=True)
        or cmds.modelEditor(panel, query=True, headsUpDisplay=True)
    ):
        raise RuntimeError("グリッドと HUD を非表示にした VP2 を使用します。")

    original = cmds.modelPanel(panel, query=True, camera=True)
    camera, _ = cmds.camera(orthographic=True, orthographicWidth=1.5)
    try:
        cmds.lookThru(panel, camera)
        cmds.select(clear=True)
        for deformable in (False, True):
            prefix = "Deformable" if deformable else ""
            parent = cmds.createNode("transform", skipSelect=True)
            try:
                shape = cmds.createNode(
                    f"bdCtrlShp_{prefix}ColorCornerCube",
                    parent=parent,
                    skipSelect=True,
                )
                for axis, name in enumerate("XYZ"):
                    # 親の反転と変形入力による反転をそれぞれ検査する
                    plug = (
                        f"{shape}.deformScale{name}"
                        if deformable
                        else f"{parent}.scale{name}"
                    )
                    _check_axis(panel, camera, shape, axis, 1)
                    cmds.setAttr(plug, -1.0)
                    _check_axis(panel, camera, shape, axis, -1)
                    cmds.setAttr(plug, 1.0)
            finally:
                cmds.delete(parent)
    finally:
        cmds.lookThru(panel, original)
        cmds.delete(camera)
