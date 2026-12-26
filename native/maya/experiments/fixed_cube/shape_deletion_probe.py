"""専用の Maya 本体で変形版の描画前後の削除と復元を検査する。

空の新規シーンで `bdUtilNodes` をロードし、原点を映すパネルのグリッドと
HUD を隠してから実行する。Undo 履歴を使用するため作業中の Maya では実行しない。
スクリプトエディタからは `runpy.run_path(path)["run"]("modelPanel4")` で
開始する。既存のタイマーで検証を進める場合は `yield from probe(panel)` を使う。
"""

from __future__ import annotations

import ctypes
from collections.abc import Generator
from typing import Literal

from maya import cmds
from maya.api import OpenMaya as om
from maya.api import OpenMayaUI as omui

from bd_util.maya import ctrl_shp
from bd_util.ui import qt

Mode = Literal["delete", "undo", "early_undo"]


def _pixels(panel: str) -> bytes:
    """描画済みのパネルから RGBA 画像を取得する。"""
    view = omui.M3dView.getM3dViewFromModelPanel(panel)
    image = om.MImage()
    view.readColorBuffer(image, True)
    width, height = image.getSize()
    if width == 0 or height == 0 or not image.pixels():
        raise RuntimeError(f"{panel} の画像を取得できません。")
    return ctypes.string_at(image.pixels(), width * height * 4)


def probe(
    panel: str, *, mode: Mode = "delete"
) -> Generator[int, None, list[tuple[str, int]]]:
    """変形版の本体とフォーカスを順に作成し、削除後の実画像を検査する。

    Args:
        panel: 表示中の Viewport 2.0 のモデルパネル名。
        mode: `"delete"` は初回描画前の削除を調べる。`"undo"` では描画後、
            `"early_undo"` では描画前に削除し、Undo と Redo も調べる。

    Yields:
        描画完了を待つミリ秒数。

    Returns:
        各ノード型と背景から変化した画素数の組。`"delete"` では削除後、
        他の条件では Undo で表示が復帰したときの画素数を返す。
    """
    if mode not in ("delete", "undo", "early_undo"):
        raise ValueError(mode)
    cameras = {"|persp", "|top", "|front", "|side"}
    if (
        cmds.about(batch=True)
        or cmds.file(query=True, sceneName=True)
        or set(cmds.ls(assemblies=True, long=True)) - cameras
        or cmds.ls(selection=True)
        or not cmds.undoInfo(query=True, state=True)
    ):
        raise RuntimeError("Undo が有効な専用の空の新規シーンが必要です。")
    if (
        cmds.modelEditor(panel, query=True, rendererName=True) != "vp2Renderer"
        or cmds.modelEditor(panel, query=True, grid=True)
        or cmds.modelEditor(panel, query=True, headsUpDisplay=True)
    ):
        raise RuntimeError("グリッドと HUD を非表示にした VP2 を使用します。")

    frames = 0

    def rendered(*_: object) -> None:
        """対象のパネルで描画が完了した回数を数える。"""
        nonlocal frames
        frames += 1

    def capture(before: int) -> Generator[int, None, bytes]:
        """描画の完了を待ち、操作前の画像による誤判定を防ぐ。"""
        yield 180
        for _ in range(100):
            if frames > before:
                return _pixels(panel)
            yield 50
        raise RuntimeError(f"{panel} の描画が完了しませんでした。")

    results: list[tuple[str, int]] = []
    parent = cmds.createNode(
        "transform", name="bdDeletionProbe#", skipSelect=True
    )
    parent_id = cmds.ls(parent, uuid=True)
    callback = omui.MUiMessage.add3dViewPostRenderMsgCallback(panel, rendered)
    try:
        # 空の親を基準とし、背景色や解像度に依存せずに照合する
        before = frames
        cmds.refresh(force=True)
        background = yield from capture(before)

        def difference(image: bytes) -> int:
            """背景と異なる画素だけを数え、同一画像なら走査を省く。"""
            if len(image) != len(background):
                raise AssertionError("パネルの大きさが変わりました。")
            if image == background:
                return 0
            return sum(
                a != b
                for a, b in zip(
                    memoryview(background).cast("I"),
                    memoryview(image).cast("I"),
                )
            )

        def check_empty(node: str, step: str, image: bytes) -> int:
            """シーン上の削除と表示上の消失を個別に判定する。"""
            if cmds.listRelatives(parent, shapes=True):
                raise AssertionError(
                    f"{node} の {step} 後にシェイプが残っています。"
                )
            count = difference(image)
            if count:
                raise AssertionError(
                    f"{node} の {step} 後に {count} 画素の残像があります。"
                )
            return count

        for name in (*ctrl_shp.editable_shape_names(), "FocusBoundingBox"):
            node_type = f"bdCtrlShp_Deformable{name}"
            before = frames
            shape = cmds.createNode(node_type, parent=parent, skipSelect=True)
            if name == "FocusBoundingBox":
                cmds.setAttr(f"{shape}.showShape", True)
            uuid = cmds.ls(shape, uuid=True)
            original = None
            if mode == "undo":
                original = yield from capture(before)
                if original == background:
                    raise AssertionError(f"{node_type} を描画できません。")
                before = frames

            # 削除だけを Undo できるようにし、意図しない途中の描画を検出する
            cmds.undoInfo(openChunk=True, chunkName=node_type)
            try:
                cmds.delete(shape)
            finally:
                cmds.undoInfo(closeChunk=True)
            if frames != before:
                raise AssertionError(
                    f"{node_type} の削除前に描画が入りました。"
                )
            deleted = yield from capture(before)
            residual = check_empty(node_type, "削除", deleted)
            if mode == "delete":
                results.append((node_type, residual))
                continue

            # 同じノードが復帰し、実際に描画できることも確認する
            if cmds.undoInfo(query=True, undoName=True) != node_type:
                raise AssertionError(
                    f"{node_type} の削除後に別の操作が入りました。"
                )
            before = frames
            cmds.undo()
            restored = yield from capture(before)
            restored_ids = cmds.ls(shape, uuid=True)
            if restored_ids != uuid:
                raise AssertionError(
                    f"{node_type} の Undo 後の UUID が異なります。"
                    f"作成時 {uuid}、復元後 {restored_ids}、"
                    f"子シェイプ {cmds.listRelatives(parent, shapes=True)}"
                )
            changed = difference(restored)
            if not changed:
                raise AssertionError(
                    f"{node_type} の Undo でノードが復帰しましたが、"
                    f"背景との差分は 0 画素です。描画回数 {frames - before}"
                )
            if original is not None and restored != original:
                raise AssertionError(
                    f"{node_type} の復帰後の描画が異なります。"
                )
            before = frames
            cmds.redo()
            removed = yield from capture(before)
            check_empty(node_type, "Redo", removed)
            results.append((node_type, changed))

        # 削除だけを検査した場合にも、非表示設定や画角による偽の成功を防ぐ
        if mode == "delete":
            before = frames
            sphere = cmds.createNode(
                "bdCtrlShp_DeformableSphere", parent=parent, skipSelect=True
            )
            displayed = yield from capture(before)
            if not difference(displayed):
                raise AssertionError("対照用の Sphere を描画できません。")
            before = frames
            cmds.delete(sphere)
            removed = yield from capture(before)
            check_empty(sphere, "表示後の削除", removed)
    finally:
        om.MMessage.removeCallback(callback)
        if cmds.ls(parent, uuid=True) == parent_id:
            cmds.delete(parent)
    return results


def run(panel: str, *, mode: Mode = "delete") -> None:
    """専用パネルで `probe` を非同期に実行し、差分画素数を出力する。"""
    steps = probe(panel, mode=mode)

    def advance() -> None:
        """描画要求を処理できるように Maya に制御を返す。"""
        try:
            delay = next(steps)
        except StopIteration as done:
            print(done.value)
        else:
            qt.QTimer.singleShot(delay, advance)

    advance()
