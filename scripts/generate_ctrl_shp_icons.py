# coding: utf-8
"""専用の Maya 本体で通常版の本体シェイプを撮影し、透過 PNG を作る。"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "bakedanuki/bakedanuki-util"
SHAPES_DIR = PACKAGE / "python/bd_util/maya/ctrl_shp/shapes"
OUTPUT_KEY = "BD_CTRL_SHP_ICON_RUN"
SIZE = 64
PADDING = 5


def _launch() -> None:
    """通常の環境から分離して起動し、全画像の成功後に指定分だけ配布する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "shapes", nargs="*", help="形状名を指定。省略時は全形状"
    )
    parser.add_argument(
        "--maya", default="2025", choices=("2025", "2026", "2027")
    )
    parser.add_argument(
        "--publish", action="store_true", help="生成した画像を配布先に反映"
    )
    args = parser.parse_args()
    maya = Path(f"C:/Program Files/Autodesk/Maya{args.maya}/bin/maya.exe")
    plugin = PACKAGE / f"plug-ins/maya{args.maya}/bdUtilNodes.mll"
    for path in (maya, plugin):
        if not path.is_file():
            raise FileNotFoundError(path)

    base = ROOT / "build/ctrl_shp_icons"
    base.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix=f"{args.maya}-", dir=base))
    print(output, flush=True)
    env = os.environ.copy()
    env.pop("QT_QPA_PLATFORM", None)
    for key, name in (
        ("MAYA_APP_DIR", "prefs"),
        ("MAYA_ENV_DIR", "env"),
        ("MAYA_PROJECT", "project"),
        ("MAYA_SCRIPT_PATH", "scripts"),
    ):
        (output / name).mkdir()
        env[key] = str(output / name)
    env.update(
        MAYA_SKIP_USERSETUP_PY="1",
        MAYA_DISABLE_ADP="1",
        PYTHONNOUSERSITE="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONPATH=str(PACKAGE / "python"),
        MAYA_MODULE_PATH=str(ROOT / "bakedanuki/modules"),
    )
    env[OUTPUT_KEY] = str(output)
    startup = output / "startup.mel"
    script = Path(__file__).resolve().as_posix()
    call = f"import runpy; runpy.run_path({script!r}, run_name='__icons__')"
    startup.write_text(f"python({json.dumps(call)});\n", encoding="utf-8")
    (output / "shapes.json").write_text(
        json.dumps(args.shapes), encoding="utf-8"
    )
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = subprocess.SW_HIDE
    success = output / "result.json"
    error = output / "error.txt"
    with (output / "process.log").open("wb") as log:
        worker = subprocess.Popen(
            [
                str(maya),
                "-noAutoloadPlugins",
                "-proj",
                env["MAYA_PROJECT"],
                "-log",
                str(output / "maya.log"),
                "-script",
                str(startup),
            ],
            cwd=output,
            env=env,
            startupinfo=info,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        # 描画・保存の失敗と、保存した後の Maya の終了待ちを区別する
        try:
            deadline = time.monotonic() + 240
            while worker.poll() is None and not (
                success.exists() or error.exists()
            ):
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"撮影が完了しませんでした。{output}")
                time.sleep(0.5)
            try:
                code = worker.wait(timeout=30)
            except subprocess.TimeoutExpired:
                print(
                    "結果保存後の終了待ちが30秒を超えたため、撮影用 Maya を停止します。",
                    file=sys.stderr,
                )
                code = None
        finally:
            if worker.poll() is None:
                worker.terminate()
                worker.wait(timeout=30)
    if error.exists():
        raise RuntimeError(error.read_text(encoding="utf-8"))
    log = (output / "process.log").read_bytes()
    if code or not success.is_file() or b"* CRASHED in " in log:
        raise RuntimeError(
            f"撮影用 Maya の終了を確認してください。{code=}, {output}"
        )
    result = json.loads(success.read_text(encoding="utf-8"))
    if args.publish:
        _publish(output, result["shapes"], result["icon_paths"])
        print(SHAPES_DIR)
    print(len(result["shapes"]), output / "preview.png")


def _publish(
    output: Path, names: list[str], icon_paths: dict[str, str]
) -> None:
    """撮影結果と形状別の配布先を全件確認してから、指定分の画像だけを更新する。"""
    if not (output / "preview.png").is_file():
        raise FileNotFoundError(output / "preview.png")

    # 通常の Python 側では Maya を読み込まず、撮影時の定義が返した相対パスを使う
    root = SHAPES_DIR.resolve()
    copies: list[tuple[Path, Path]] = []
    for name in names:
        source = output / f"{name}.png"
        target = (root / icon_paths[name]).resolve()
        if source.parent != output or not source.is_file():
            raise FileNotFoundError(source)
        if (
            target.parent.parent != root
            or target.name != "icon.png"
            or not target.with_name("definition.py").is_file()
        ):
            raise ValueError(f"{name} のアイコン配布先が不正です。{target}")
        copies.append((source, target))

    for source, target in copies:
        shutil.copyfile(source, target)


def _setup(name: str) -> tuple[float, float, dict[str, float]]:
    """形状ごとの方位角、仰角、撮影用の属性値を返す。"""
    from bd_util.maya.ctrl_shp import names

    if name in (
        names.SQUARE,
        names.CIRCLE,
        names.DIAMOND,
        names.TRIANGLE,
        names.LINE,
        names.CROSS_LINE,
        names.GEAR,
        names.ARROW_PLANAR,
        names.SQUARE_ARROW_PLANAR,
        names.DIAMOND_ARROW_PLANAR,
        names.CIRCLE_ARROW_PLANAR,
    ):
        return 0, 90, {}
    if name in (
        names.ARC_RADIAL,
        names.ARC_AXIAL,
        names.CROSS_ARC_RADIAL,
        names.CROSS_ARC_AXIAL,
    ):
        # 既定の線が一致する円弧は、幅を持たせて方向を見せる
        attrs = {"wide": True, "wideWidth": 0.23}
        if name == names.ARC_RADIAL:
            return 0, 90, attrs
        if name == names.CROSS_ARC_RADIAL:
            return 0, 30, attrs
        if name == names.ARC_AXIAL:
            return 42, 14, attrs
        return -35, 34, attrs
    if name == names.OCTAHEDRON:
        return 0, 30, {}
    if name in (names.CYLINDER, names.CAPSULE) or name.endswith(
        ("ArrowSpatial", "ArrowAxial")
    ):
        return -28, 17, {}
    if name == names.COLOR_CORNER_CUBE:
        return 32, 24, {"cornerWidth": 0.28}
    return 32, 24, {}


def _capture(view):
    """VP2 の描画結果を左上原点の RGB 配列で読み込む。"""
    import numpy as np
    from maya.api import OpenMaya as om

    view.refresh(False, True)
    image = om.MImage()
    view.readColorBuffer(image, True)
    w, h = image.getSize()
    if not image.pixels() or min(w, h) < 256:
        raise RuntimeError(f"撮影領域が不足しています。{w}x{h}")
    data = ctypes.string_at(image.pixels(), w * h * 4)
    return np.frombuffer(data, dtype=np.uint8).reshape(h, w, 4)[::-1, :, :3]


def _crop(rgb, background):
    """背景と異なる部分を抽出し、画面からはみ出した場合は生成を止める。"""
    import numpy as np

    mask = np.any(rgb != background, axis=2)
    y, x = np.nonzero(mask)
    if not x.size:
        raise RuntimeError("描画されていません。")
    left, top, right, bottom = x.min(), y.min(), x.max() + 1, y.max() + 1
    if min(left, top, mask.shape[1] - right, mask.shape[0] - bottom) < 2:
        raise RuntimeError("形状が画面からはみ出しています。")
    region = np.s_[top:bottom, left:right]
    return np.dstack((rgb[region], mask[region].astype(np.uint8) * 255))


def _icon(pixels):
    """透過した状態で縮小し、非対称な形状も余白の中央に収める。"""
    import numpy as np
    from bd_util.ui import qt

    h, w = pixels.shape[:2]
    # 縮小前に余白を含めて正方形にし、線の端の被覆率を保つ
    side = round(max(w, h) * SIZE / (SIZE - 2 * PADDING))
    x, y = (side - w) // 2, (side - h) // 2
    square = np.zeros((side, side, 4), dtype=np.uint8)
    square[y : y + h, x : x + w] = pixels
    image = qt.QImage(
        square.tobytes(),
        side,
        side,
        side * 4,
        qt.QImage.Format.Format_RGBA8888,
    )
    return image.scaled(
        SIZE,
        SIZE,
        qt.Qt.AspectRatioMode.IgnoreAspectRatio,
        qt.Qt.TransformationMode.SmoothTransformation,
    )


def _preview(images, output: Path) -> None:
    """形状タイプの順で配布サイズと一覧表示サイズを並べる。"""
    from bd_util.ui import qt

    rows = (len(images) + 7) // 8
    sheet = qt.QImage(8 * 76, rows * 120, qt.QImage.Format.Format_RGB32)
    sheet.fill(qt.QColor("#333333"))
    painter = qt.QPainter(sheet)
    painter.setRenderHint(qt.QPainter.RenderHint.SmoothPixmapTransform)
    for i, icon in enumerate(images):
        r, c = divmod(i, 8)
        for size, x, y in ((64, 6, 6), (32, 22, rows * 76 + 6)):
            rect = qt.QRect(c * 76 + x, r * (size + 12) + y, size, size)
            painter.fillRect(rect, qt.QColor("#494949"))
            painter.drawImage(rect, icon)
    painter.end()
    if not sheet.save(str(output / "preview.png")):
        raise OSError(output)


def _generate(output: Path) -> dict[str, object]:
    """専用シーンで本体を1つずつ描画し、空のビューとの比較で検査する。"""
    from maya import cmds
    from maya.api import OpenMayaUI as omui
    from bd_util.maya import ctrl_shp

    requested = json.loads(
        (output / "shapes.json").read_text(encoding="utf-8")
    )
    for name in requested:
        ctrl_shp.shape_definition(name)
    # 追加したばかりでまだ編集できない本体も末尾に含める
    order = dict.fromkeys(
        (*ctrl_shp.editable_shape_names(), *ctrl_shp.shape_names())
    )
    names = [n for n in order if not requested or n in requested]
    plugin = (
        PACKAGE
        / "plug-ins"
        / f"maya{cmds.about(majorVersion=True)}"
        / "bdUtilNodes.mll"
    )
    cmds.loadPlugin(str(plugin), quiet=True)
    loaded = Path(cmds.pluginInfo("bdUtilNodes", query=True, path=True))
    if not loaded.samefile(plugin):
        raise RuntimeError(f"別のプラグインが読み込まれました。{loaded}")
    panel = "modelPanel4"
    camera, lens = cmds.camera(orthographic=True)
    cmds.modelPanel(panel, edit=True, camera=camera)
    cmds.modelEditor(
        panel,
        edit=True,
        rendererName="vp2Renderer",
        grid=False,
        headsUpDisplay=False,
        selectionHiliteDisplay=False,
        displayAppearance="smoothShaded",
        pluginShapes=True,
        locators=True,
    )
    cmds.displayPref(displayGradient=False)
    cmds.displayRGBColor("background", 0, 0, 0)
    cmds.toggleAxis(origin=False)
    if cmds.headsUpDisplay("HUDViewAxis", exists=True):
        cmds.headsUpDisplay("HUDViewAxis", edit=True, visible=False)
    cmds.setFocus(panel)
    cmds.select(clear=True)
    view = omui.M3dView.getM3dViewFromModelPanel(panel)
    cmds.setAttr(
        lens + ".orthographicWidth",
        2.6 * max(1, view.portWidth() / view.portHeight()),
    )
    parent = cmds.createNode("transform", skipSelect=True)
    images = []
    icon_paths: dict[str, str] = {}
    for name in names:
        definition = ctrl_shp.shape_definition(name)
        icon_paths[name] = definition.icon_path.relative_to(
            SHAPES_DIR
        ).as_posix()
        azimuth, elevation, attrs = _setup(name)
        a, e = math.radians(azimuth), math.radians(elevation)
        cmds.setAttr(camera + ".rotate", -elevation, azimuth, 0)
        cmds.setAttr(
            camera + ".translate",
            10 * math.sin(a) * math.cos(e),
            10 * math.sin(e),
            10 * math.cos(a) * math.cos(e),
        )
        background = _capture(view)
        shape = cmds.createNode(
            definition.node_type,
            parent=parent,
            skipSelect=True,
        )
        cmds.setAttr(shape + ".overrideEnabled", True)
        cmds.setAttr(shape + ".overrideRGBColors", True)
        cmds.setAttr(shape + ".overrideColorRGB", 0.81, 0.89, 0.96)
        for key, value in attrs.items():
            cmds.setAttr(f"{shape}.{key}", value)

        # 最長辺の実測値から 32px 表示での線幅を揃える
        measure = _crop(_capture(view), background)
        width = max(measure.shape[:2]) * 1.45 / ((SIZE - 2 * PADDING) / 2)
        cmds.setAttr(shape + ".drawWidth", width)
        pixels = _crop(_capture(view), background)
        icon = _icon(pixels)
        if not icon.save(str(output / f"{name}.png")):
            raise OSError(name)
        images.append(icon)
        cmds.delete(shape)
        if (_capture(view) != background).any():
            raise RuntimeError(f"{name} の削除後に描画が残っています。")
    _preview(images, output)
    return {
        "shapes": names,
        "icon_paths": icon_paths,
        "version": cmds.about(installedVersion=True),
        "plugin": str(loaded),
        "device": cmds.ogs(deviceInformation=True),
        "viewport": [view.portWidth(), view.portHeight()],
    }


def _run_in_maya() -> None:
    """専用の Maya で結果を記録し、成功時も失敗時も終了する。"""
    from maya import cmds

    output = Path(os.environ[OUTPUT_KEY])
    try:
        result = _generate(output)
        (output / "result.json").write_text(
            json.dumps(result, indent=2), encoding="utf-8"
        )
    except Exception:
        (output / "error.txt").write_text(
            traceback.format_exc(), encoding="utf-8"
        )
    cmds.evalDeferred("quit -force", lowestPriority=True)


if __name__ == "__main__":
    _launch()
elif __name__ == "__icons__":
    from bd_util.ui import qt

    qt.QTimer.singleShot(6500, _run_in_maya)
