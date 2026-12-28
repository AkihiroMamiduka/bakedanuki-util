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

from ..._viewport_objects import connection_name, set_members
from .._edit_plug import queue_value
from ..attributes import attribute_definition
from ..definition import shape_definition, shape_names
from ..names import ShapeName
from . import _line_width
from .settings import IconCaptureSettings
from .source import relative_rotation

if TYPE_CHECKING:
    from ....ui import qt

__all__ = ["shape_order", "session", "capture_preview", "preview_image"]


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
    """通常版に撮影用の色、形状属性の差分と描画スタイルを設定する。"""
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
        # 調整用の元のピクセル値は本体への復元専用とし、撮影用には換算値を使う
        if name == "drawWidth":
            continue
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
    """Line だけ線幅を調整し、どちらの描画スタイルでも削除後の残像を調べる。"""
    from . import _image

    definition = shape_definition(settings.shape_type)
    _set_camera(camera, settings)
    background = _image.capture(view)
    shape = cmds.createNode(
        definition.node_type, parent=parent, skipSelect=True
    )
    try:
        _set_shape(shape, settings)
        # Line は既定値のため、保存された差分に描画スタイルがなくても線幅を揃える
        if settings.attributes.get("drawStyle", 0) == 0:
            if settings.line_width_ratio is None:
                width = _image.draw_width(_image.capture(view), background)
            else:
                width = _line_width.capture_width(
                    shape,
                    relative_rotation(settings),
                    settings.line_width_ratio,
                    view.portWidth(),
                    view.portHeight(),
                )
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
    with _session(panel, isolate=False) as capture:
        yield capture


def capture_preview(panel: str, settings: IconCaptureSettings) -> qt.QImage:
    """調整用パネルで撮影用の本体だけを表示し、透過画像を1枚作る。

    作成直後の変形版が見本に写り込まないよう、カメラと表示対象を
    切り替える前に、指定したパネルだけを一度再描画します。

    Args:
        panel: 表示中の埋め込みパネル名。縦横とも256px以上必要。
        settings: 通常版で再現する形状属性、描画スタイルとローカル空間の撮影方向。

    Returns:
        配布用の画像と同じ手順で撮影した64px四方の画像。

    Raises:
        RuntimeError: 撮影領域の不足、形状の欠け、残像などで撮影できない場合。
    """
    with _session(panel, isolate=True) as capture:
        return capture(settings)


def _isolate_parent(cleanup: ExitStack, panel: str, parent: str) -> None:
    """シーンの選択を触らず、撮影中のパネルだけを一時的な親に限定する。"""
    # 未制限のパネルでは mainListConnection の照会値が None になる
    editor = cast(Callable[..., str | bool | None], cmds.modelEditor)
    previous = editor(panel, query=True, mainListConnection=True)
    selected = editor(panel, query=True, viewSelected=True)
    if previous:
        # 接続先を替えると Maya が元の専用リストを破棄するため、中身だけを戻す
        if not isinstance(previous, str) or previous != connection_name(panel):
            raise RuntimeError("外部の表示リストが接続されています。")
        members = cast(
            list[str] | None,
            cmds.selectionConnection(previous, query=True, object=True),
        )
        cleanup.callback(editor, panel, edit=True, viewSelected=selected)
        cleanup.callback(set_members, previous, members or ())
        set_members(previous, (parent,))
        if not selected:
            cmds.modelEditor(panel, edit=True, viewSelected=True)
        return

    connection = cast(str, cmds.selectionConnection())
    cleanup.callback(cmds.deleteUI, connection)
    cleanup.callback(
        editor,
        panel,
        edit=True,
        mainListConnection=previous,
        viewSelected=selected,
    )
    cmds.selectionConnection(connection, edit=True, select=parent)
    cmds.modelEditor(
        panel, edit=True, mainListConnection=connection, viewSelected=True
    )


@contextmanager
def _session(
    panel: str, *, isolate: bool
) -> Generator[Callable[[IconCaptureSettings], qt.QImage]]:
    """配布用の一括撮影と作業シーンでの見本に同じ撮影条件を使う。"""
    view = omui.M3dView.getM3dViewFromModelPanel(panel)
    width, height = view.portWidth(), view.portHeight()
    if min(width, height) < 256:
        raise RuntimeError(f"撮影領域が不足しています。{width}x{height}")

    if isolate:
        # 変形版の初回描画が撮影用の背景に残らないよう、元のビューで先に描く
        view.refresh(False, True)

    with ExitStack() as cleanup:
        # 一時ノードを既存の履歴に残さず、準備途中の失敗でも逆順で片付ける
        if cmds.undoInfo(query=True, state=True):
            cmds.undoInfo(stateWithoutFlush=False)
            cleanup.callback(cmds.undoInfo, stateWithoutFlush=True)
        if isolate and not cmds.file(query=True, modified=True):
            # 見本用ノードだけで保存済みのシーンを変更扱いにしない
            cleanup.callback(cmds.file, modified=False)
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
            om.MDistance.internalToUI(
                _line_width.ORTHO_SPAN * max(1, width / height)
            ),
        )

        # 専用パネルだけを切り替え、カメラを削除する前に元に戻す
        previous = (
            view.getCamera().fullPathName()
            if isolate
            else cast(str, cmds.modelPanel(panel, query=True, camera=True))
        )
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
        if isolate:
            options["manipulators"] = False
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
        if isolate:
            _isolate_parent(cleanup, panel, parent)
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
