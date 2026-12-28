# coding: utf-8
"""専用の Maya 本体で通常版の本体シェイプを撮影し、透過 PNG を作る。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from typing import TYPE_CHECKING, TypedDict, cast

if TYPE_CHECKING:
    from bd_util.ui import qt

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "bakedanuki/bakedanuki-util"
SHAPES_DIR = PACKAGE / "python/bd_util/maya/ctrl_shp/shapes"


class _CaptureResult(TypedDict):
    """撮影結果のうち、配布対象を特定する項目。"""

    shapes: list[str]
    icon_paths: dict[str, str]


def _shoot(year: str, output: Path) -> _CaptureResult:
    """専用の Maya で撮影し、正常に完了した結果だけを保存する。"""
    # 通常の Python と mayapy -I -S の両方で Maya に依存しない部分だけを読む
    if TYPE_CHECKING:
        from bd_util.maya import process
    else:
        directory = PACKAGE / "python/bd_util/maya"
        sys.path.insert(0, str(directory))
        try:
            import process
        finally:
            sys.path.pop(0)
        expected = directory / "process/__init__.py"
        if not Path(process.__file__).samefile(expected):
            raise ImportError(
                f"別の起動処理が読み込まれました。{process.__file__}"
            )

    # UI からは起動中の mayapy と同じ場所、通常の Python では指定年の標準配置を使う
    maya = None
    if Path(sys.executable).name.lower() != "mayapy.exe":
        maya = Path(f"C:/Program Files/Autodesk/Maya{year}/bin/maya.exe")
    result = process.run_maya_function(
        Path(__file__).resolve(),
        _generate.__name__,
        str(output),
        year,
        maya_path=maya,
        batch=False,
        visible=False,
        isolated=True,
        timeout=240,
        log_path=output / "process.log",
        env={
            "PYTHONPATH": str(PACKAGE / "python"),
            "MAYA_MODULE_PATH": str(ROOT / "bakedanuki/modules"),
        },
    )

    # 結果保存後の終了待ちは、撮影中のタイムアウトとは区別する
    if result.exit_timed_out:
        print(
            "結果保存後の終了待ちが長引いたため、撮影用 Maya を停止しました。",
            file=sys.stderr,
        )
    if not result.success:
        reason = (
            result.traceback or result.error_message or "撮影に失敗しました。"
        )
        (output / "error.txt").write_text(reason, encoding="utf-8")
        if result.timed_out:
            raise TimeoutError(f"撮影が完了しませんでした。{output}")
        raise RuntimeError(reason)
    if not isinstance(result.return_value, dict):
        raise RuntimeError("撮影結果を取得できませんでした。")
    (output / "result.json").write_text(
        json.dumps(result.return_value, indent=2), encoding="utf-8"
    )
    return cast(_CaptureResult, result.return_value)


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
    plugin = PACKAGE / f"plug-ins/maya{args.maya}/bdUtilNodes.mll"
    if not plugin.is_file():
        raise FileNotFoundError(plugin)

    base = ROOT / "build/ctrl_shp_icons"
    base.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix=f"{args.maya}-", dir=base))
    print(output, flush=True)
    (output / "shapes.json").write_text(
        json.dumps(args.shapes), encoding="utf-8"
    )
    result = _shoot(args.maya, output)
    if args.publish:
        if args.shapes and set(args.shapes) != set(result["shapes"]):
            raise RuntimeError("指定した形状と撮影結果が一致しません。")
        _publish(output, result["shapes"], result["icon_paths"])
        print(SHAPES_DIR)
    print(len(result["shapes"]), output / "preview.png")


def _publish(
    output: Path, names: list[str], icon_paths: dict[str, str]
) -> None:
    """指定した画像だけを配布し、途中で失敗した場合は更新済みの画像を戻す。"""
    preview = output / "preview.png"
    if not preview.is_file() or not preview.stat().st_size:
        raise FileNotFoundError(preview)

    # 撮影時の定義が返した相対パスを確認してから更新先を決める
    root = SHAPES_DIR.resolve()
    copies: list[tuple[Path, Path]] = []
    for name in names:
        source = output / f"{name}.png"
        target = (root / icon_paths[name]).resolve()
        if (
            source.parent != output
            or not source.is_file()
            or not source.stat().st_size
        ):
            raise FileNotFoundError(source)
        if (
            target.parent.parent != root
            or target != root / icon_paths[name]
            or target.name != "icon.png"
            or not target.with_name("__init__.py").is_file()
        ):
            raise ValueError(f"{name} のアイコン配布先が不正です。{target}")
        copies.append((source, target))

    # 配布先と同じボリュームに新旧の画像を全件そろえてから入れ替える
    with tempfile.TemporaryDirectory(dir=root) as work:
        staged: list[tuple[Path, Path, Path]] = []
        for index, (source, target) in enumerate(copies):
            new = Path(work) / f"{index}.png"
            backup = Path(work) / f"{index}.old"
            shutil.copyfile(source, new)
            if target.exists():
                shutil.copyfile(target, backup)
            staged.append((new, target, backup))

        updated: list[tuple[Path, Path]] = []
        try:
            for new, target, backup in staged:
                new.replace(target)
                updated.append((target, backup))
        except BaseException:
            # 初めて配布した形状には復元する画像がない
            for target, backup in reversed(updated):
                if backup.exists():
                    backup.replace(target)
                else:
                    target.unlink()
            raise


def _preview(images: list[qt.QImage], output: Path) -> None:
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


def _generate(directory: str, year: str) -> dict[str, object]:
    """専用シーンで本体を1つずつ描画し、空のビューとの比較で検査する。"""
    from maya import cmds
    from maya.api import OpenMayaUI as omui
    from bd_util.maya import ctrl_shp

    # 実行元の年版や開発コピーを取り違えていた場合は画像を作らない
    if str(cmds.about(majorVersion=True)) != year:
        raise RuntimeError(f"撮影用 Maya の年版が {year} と異なります。")
    if not Path(ctrl_shp.__file__).parent.samefile(SHAPES_DIR.parent):
        raise RuntimeError(
            f"別の開発コピーが読み込まれました。{ctrl_shp.__file__}"
        )
    output = Path(directory)
    requested = json.loads(
        (output / "shapes.json").read_text(encoding="utf-8")
    )
    names = ctrl_shp.icon_capture.shape_order(*requested)
    plugin = PACKAGE / f"plug-ins/maya{year}/bdUtilNodes.mll"
    cmds.loadPlugin(str(plugin), quiet=True)
    loaded = Path(str(cmds.pluginInfo("bdUtilNodes", query=True, path=True)))
    if not loaded.samefile(plugin):
        raise RuntimeError(f"別のプラグインが読み込まれました。{loaded}")
    panel = "modelPanel4"
    # Maya 全体の設定変更は使い捨ての撮影専用プロセス内に限定する
    cmds.currentUnit(linear="cm", angle="deg")
    cmds.displayPref(displayGradient=False)
    cmds.displayRGBColor("background", 0, 0, 0)
    cmds.toggleAxis(origin=False)
    if cmds.headsUpDisplay("HUDViewAxis", exists=True):
        cmds.headsUpDisplay("HUDViewAxis", edit=True, visible=False)
    cmds.setFocus(panel)
    cmds.select(clear=True)
    view = omui.M3dView.getM3dViewFromModelPanel(panel)
    images: list[qt.QImage] = []
    icon_paths: dict[str, str] = {}
    with ctrl_shp.icon_capture.session(panel) as capture:
        for name in names:
            definition = ctrl_shp.shape_definition(name)
            icon_paths[name] = definition.icon_path.relative_to(
                SHAPES_DIR
            ).as_posix()
            icon = capture(ctrl_shp.icon_capture_settings(name))
            if not icon.save(str(output / f"{name}.png")):
                raise OSError(name)
            images.append(icon)
    _preview(images, output)
    return {
        "shapes": list(names),
        "icon_paths": icon_paths,
        "version": cmds.about(installedVersion=True),
        "plugin": str(loaded),
        "device": cmds.ogs(deviceInformation=True),
        "viewport": [view.portWidth(), view.portHeight()],
    }


if __name__ == "__main__":
    _launch()
