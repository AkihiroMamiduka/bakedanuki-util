# coding: utf-8
"""専用の Maya ビューで通常版の本体を撮影し、同じ画像から見本を作る。"""

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import ExitStack, contextmanager
import math
from typing import TYPE_CHECKING, Literal, cast

from maya import cmds
from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui

from .._edit_plug import queue_value
from ..attributes import attribute_definition
from ..definition import shape_definition, shape_names
from ..names import ShapeName
from .settings import IconCaptureSettings

if TYPE_CHECKING:
    from ....ui import qt

__all__ = ["shape_order", "session", "preview_image"]


def _set_attr(plug: str, *values: float) -> None:
    """standalone 初期化前の定義参照でも使えるよう、撮影時にコマンドを取得する。"""
    set_attr = cast(Callable[..., None], cmds.setAttr)
    set_attr(plug, *values)


def shape_order(*names: ShapeName) -> tuple[ShapeName, ...]:
    """指定した本体を表示順に並べ、未対応の形状を型ID順に加える。

    Args:
        *names: 撮影する形状名。重複は除き、省略時は全形状を返す。

    Raises:
        ValueError: 未定義の形状名が含まれる場合。
    """
    from ..operation import editable_shape_names

    for name in names:
        shape_definition(name)
    order = dict.fromkeys((*editable_shape_names(), *shape_names()))
    return tuple(name for name in order if not names or name in names)


def preview_image(image: qt.QImage, size: Literal[16, 32, 64]) -> qt.QImage:
    """撮影済みの64pxの透過画像から、指定した大きさの見本を作る。

    Args:
        image: `session()` で撮影した配布サイズの画像。
        size: 見本の一辺のピクセル数。再撮影は行わない。

    Raises:
        ValueError: 入力画像または見本の寸法が異なる場合。
    """
    from ....ui import qt
    from ._image import SIZE

    if image.width() != SIZE or image.height() != SIZE:
        raise ValueError(f"撮影画像には {SIZE}px 四方の画像が必要です。")
    if size not in (16, 32, SIZE):
        raise ValueError(f"未対応の見本サイズです: {size}")
    return image.scaled(
        size,
        size,
        qt.Qt.AspectRatioMode.IgnoreAspectRatio,
        qt.Qt.TransformationMode.SmoothTransformation,
    )


def _set_camera(camera: str, settings: IconCaptureSettings) -> None:
    """撮影対象の原点にカメラを向け、ローカル Z 軸でロールする。"""
    a = math.radians(settings.azimuth)
    e = math.radians(settings.elevation)
    r = math.radians(settings.roll)
    angle = om.MAngle.internalToUI
    distance = om.MDistance.internalToUI
    _set_attr(camera + ".rotate", angle(-e), angle(a), angle(r))
    _set_attr(
        camera + ".translate",
        distance(10 * math.sin(a) * math.cos(e)),
        distance(10 * math.sin(e)),
        distance(10 * math.cos(a) * math.cos(e)),
    )


def _set_shape(shape: str, settings: IconCaptureSettings) -> None:
    """通常版に撮影用の色と、表示単位に依存しない形状差分を設定する。"""
    _set_attr(shape + ".overrideEnabled", True)
    _set_attr(shape + ".overrideRGBColors", True)
    _set_attr(shape + ".overrideColorRGB", 0.81, 0.89, 0.96)
    if not settings.attributes:
        return

    # Editor と同じく距離を cm、角度を度として書き込む
    selection = om.MSelectionList()
    selection.add(shape)
    node = om.MFnDependencyNode(selection.getDependNode(0))
    modifier = om.MDGModifier()
    for name, value in settings.attributes.items():
        attr = attribute_definition(settings.shape_type, name)
        plug = node.findPlug(name, False)
        queue_value(modifier, plug, attr.attr_type, value)
    modifier.doIt()


def _capture(
    view: omui.M3dView,
    camera: str,
    parent: str,
    settings: IconCaptureSettings,
) -> qt.QImage:
    """背景と比較し、線幅を調整してから撮影して削除後の描画も検査する。"""
    from . import _image

    definition = shape_definition(settings.shape_type)
    _set_camera(camera, settings)
    background = _image.capture(view)
    shape = cmds.createNode(
        definition.node_type, parent=parent, skipSelect=True
    )
    try:
        _set_shape(shape, settings)
        width = _image.draw_width(_image.capture(view), background)
        _set_attr(shape + ".drawWidth", width)
        image = _image.icon(_image.capture(view), background)
    finally:
        cmds.delete(shape)
    _image.check_background(
        _image.capture(view), background, settings.shape_type
    )
    return image


@contextmanager
def session(
    panel: str,
) -> Generator[Callable[[IconCaptureSettings], qt.QImage]]:
    """撮影専用のパネルで正投影カメラを共用し、本体を1つずつ撮影する。

    事前に `bdUtilNodes` を読み込み、他の物体の映らないビューを用意します。
    ブロック中は Undo の記録を止めるため、撮影以外の編集は行わないでください。
    終了時に一時ノードを削除し、カメラ、表示設定と Undo の状態を戻します。

    Args:
        panel: Maya 本体で表示中の撮影専用モデルパネル名。縦横とも256px以上。

    Yields:
        撮影条件を受け取り、64px 四方の透過画像を返す関数。ブロック内でのみ有効。

    Raises:
        RuntimeError: ビューが小さい場合や撮影中に形状の欠けや残像を検出した場合。
    """
    view = omui.M3dView.getM3dViewFromModelPanel(panel)
    width, height = view.portWidth(), view.portHeight()
    if min(width, height) < 256:
        raise RuntimeError(f"撮影領域が不足しています。{width}x{height}")

    with ExitStack() as cleanup:
        # 一時ノードを既存の履歴に残さず、準備途中の失敗でも逆順で片付ける
        if cmds.undoInfo(query=True, state=True):
            cmds.undoInfo(stateWithoutFlush=False)
            cleanup.callback(cmds.undoInfo, stateWithoutFlush=True)
        camera = cmds.createNode("transform", skipSelect=True)
        cleanup.callback(cmds.delete, camera)
        lens = cmds.createNode("camera", parent=camera, skipSelect=True)
        cmds.xform(camera, rotateOrder="zxy")
        _set_attr(lens + ".orthographic", True)
        # m 表示の初期近接面は 10cm になり、原点までの距離と重なる
        _set_attr(lens + ".nearClipPlane", om.MDistance.internalToUI(0.1))
        _set_attr(lens + ".farClipPlane", om.MDistance.internalToUI(10000))
        _set_attr(
            lens + ".orthographicWidth",
            om.MDistance.internalToUI(2.6 * max(1, width / height)),
        )

        # 専用パネルだけを切り替え、カメラを削除する前に元に戻す
        previous = cast(str, cmds.modelPanel(panel, query=True, camera=True))
        cleanup.callback(cmds.modelPanel, panel, edit=True, camera=previous)
        cmds.modelPanel(panel, edit=True, camera=camera)
        options = {
            "rendererName": "vp2Renderer",
            "grid": False,
            "headsUpDisplay": False,
            "selectionHiliteDisplay": False,
            "displayAppearance": "smoothShaded",
            "pluginShapes": True,
            "locators": True,
        }
        # 表示設定も Maya が初期化されてからコマンドを取得する
        model_editor = cast(Callable[..., str | bool | None], cmds.modelEditor)
        original = {
            key: model_editor(panel, query=True, **{key: True})
            for key in options
        }
        cleanup.callback(model_editor, panel, edit=True, **original)
        model_editor(panel, edit=True, **options)
        parent = cmds.createNode("transform", skipSelect=True)
        cleanup.callback(cmds.delete, parent)
        active = True

        def capture(settings: IconCaptureSettings) -> qt.QImage:
            """撮影用ノードを破棄した後の呼び出しを防ぐ。"""
            if not active:
                raise RuntimeError("アイコンの撮影は終了しています。")
            return _capture(view, camera, parent, settings)

        try:
            yield capture
        finally:
            active = False
