"""Part 付き Cube 1,000個を Maya GUI の時刻変更と再生で検証する。"""

from __future__ import annotations

import ctypes
import faulthandler
import importlib.util
import json
import math
import os
from pathlib import Path

_COUNT = 1000
_SCRUB_FRAMES = (*range(1, 61), *range(59, 0, -1), 24, 8, 37, 10, 46, 17)
_CACHED_FRAMES = (24, 60, 4, 31, 2, 36, 12, 15)


def _load_helper(config, name):
    source = (
        Path(config["repository_directory"])
        / "native/maya/experiments/fixed_cube"
        / f"{name}.py"
    )
    archive = Path(config["output_directory"]) / f"support_{name}.py"
    archive.write_bytes(source.read_bytes())
    spec = importlib.util.spec_from_file_location(
        f"part_scrub_{name}", archive
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    """`launch.ps1` の `geometry` で固定版、`subscene` で行列接続済みの変形版を検証する。"""
    from PySide6 import QtCore

    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text(encoding="utf-8")
    )
    deformable = config["mode"] == "subscene"
    node_type = (
        "bdCtrlShpL_DeformableCube" if deformable else "bdCtrlShpL_Cube"
    )
    base = _load_helper(config, "benchmark")
    cache = _load_helper(config, "cached_playback_probe")
    # 共通ランナーの起動時監査には実際のエントリーポイントの SHA256 を使う。
    base.__file__ = __file__

    class PartScrubProbe(base.CubeBenchmark):
        def _create_scene(self):
            cmds = self.cmds
            base._write(
                self.output / "progress.json",
                {"status": "creating_scrub_scene"},
            )
            cmds.file(new=True, force=True)
            cmds.currentUnit(linear="cm", angle="deg", time="film")
            cmds.loadPlugin("cacheEvaluator", quiet=True)
            cmds.evaluationManager(mode="parallel")
            cache._configure_cache(self, "off", "syncOnly")
            group = cmds.createNode("transform", name="partScrubGroup")
            driver = None
            if deformable:
                driver = cmds.createNode(
                    "composeMatrix", name="partScrubRotation"
                )
                for frame, angle in ((1, 0), (60, 30)):
                    cmds.setKeyframe(
                        driver,
                        attribute="inputRotateZ",
                        time=frame,
                        value=angle,
                    )
            for index in range(_COUNT):
                transform = cmds.createNode(
                    "transform", parent=group, name=f"partScrubCube{index}"
                )
                shape = cmds.createNode(
                    node_type,
                    parent=transform,
                    name=f"partScrubShape{index}",
                )
                cmds.setAttr(f"{shape}.part", True)
                cmds.setAttr(f"{shape}.partScaleL", 3.0)
                if driver:
                    cmds.connectAttr(
                        f"{driver}.outputMatrix", f"{shape}.deformMatrix"
                    )
                for axis, initial in zip("XYZ", (0, 1, 2)):
                    for frame in (0, 60):
                        cmds.setKeyframe(
                            transform,
                            attribute=f"translate{axis}",
                            time=frame,
                            value=initial + frame,
                            inTangentType="auto",
                            outTangentType="auto",
                        )
            cmds.setAttr("persp.translate", 1.39394, 2.22989, 3.37461)
            cmds.setAttr("persp.rotate", -32.13835, 45.4, 0)
            cmds.setAttr("perspShape.focalLength", 35)
            if deformable:
                cmds.currentTime(1, update=False)
            scene = self.output / "part_scrub_scale3.ma"
            cmds.file(rename=str(scene))
            cmds.file(save=True, type="mayaAscii")
            if not scene.is_file() or not scene.stat().st_size:
                raise RuntimeError("スクラブ用シーンを保存できません")
            base._write(
                self.output / "progress.json",
                {"status": "reopening_scrub_scene"},
            )
            cmds.file(
                str(scene), open=True, force=True, executeScriptNodes=False
            )
            cache._playback_range(cmds, 60)
            self.shapes = cmds.ls(type=node_type, long=True)
            if (
                len(self.shapes) != _COUNT
                or len(cmds.ls(type="animCurveTL")) != 3 * _COUNT
            ):
                raise RuntimeError(
                    "再読込後の Cube またはアニメーションの数が異なります"
                )
            self.result["scrub_scene"] = {
                "path": str(scene),
                "sha256": base._sha(scene),
            }
            if driver:
                connected = sum(
                    cmds.isConnected(
                        f"{driver}.outputMatrix", f"{shape}.deformMatrix"
                    )
                    for shape in self.shapes
                )
                if connected != _COUNT:
                    raise RuntimeError(
                        f"再読込後の変形行列の接続数が異なります ({connected})"
                    )
                self.result["scrub_scene"][
                    "connected_deform_matrices"
                ] = connected
            self._verify_part(True, 3.0)

        def _connect_view(self):
            cmds = self.cmds
            cmds.paneLayout("viewPanes", edit=True, manage=True)
            self.panel = next(
                (
                    panel
                    for panel in cmds.getPanel(visiblePanels=True)
                    if cmds.getPanel(typeOf=panel) == "modelPanel"
                ),
                "modelPanel4",
            )
            cmds.lookThru(self.panel, "persp")
            cmds.modelEditor(self.panel, edit=True, rendererName="vp2Renderer")
            self.view = self.omui.M3dView.getM3dViewFromModelPanel(self.panel)
            self.widget = self.wrap(
                int(self.ui1.MQtUtil.mainWindow()), self.QtWidgets.QWidget
            )
            self.application = self.QtWidgets.QApplication.instance()
            self.widget.setWindowTitle(f"Cube Part Scrub - {self.output.name}")
            self._activate()
            self.callbacks.append(
                self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                    self.panel, self._on_render
                )
            )
            cmds.select(
                [shape.rsplit("|", 1)[0] for shape in self.shapes],
                replace=True,
            )
            self.result["scrub_scene"]["viewport"] = [
                self.view.portWidth(),
                self.view.portHeight(),
            ]

        def _verify_part(self, enabled, length):
            cmds = self.cmds
            if any(
                cmds.getAttr(f"{shape}.part") != enabled
                or cmds.getAttr(f"{shape}.partScaleL") != length
                for shape in self.shapes
            ):
                raise RuntimeError(
                    f"Part の設定値が異なります ({enabled}, {length})"
                )
            path = self.om.MSelectionList().add(self.shapes[0]).getDagPath(0)
            tip = self.om.MFnDagNode(path).boundingBox.max.x
            expected = 0.5 + (0.125 * length if enabled else 0.0)
            if abs(tip - expected) > 1e-9:
                raise RuntimeError(
                    f"Part の境界が異なります ({tip}, {expected})"
                )
            return tip

        def _scrub(self, case, frames):
            initial = self.posts
            for frame in frames:
                before = self.posts
                base._write(
                    self.output / "scrub_checkpoint.json",
                    {"case": case, "frame": frame, "draws": before - initial},
                )
                self.cmds.currentTime(frame, update=True)
                self.application.processEvents()
                if self.posts == before:
                    raise RuntimeError(
                        f"スクラブで描画がありません ({case}, {frame})"
                    )
            return self.posts - initial

        def _play(self):
            self.cmds.currentTime(1)
            before = self.posts
            self.cmds.play(forward=True, wait=True)
            if self.posts == before:
                raise RuntimeError("再生中の描画がありません")
            if self.cmds.currentTime(query=True) != 60:
                raise RuntimeError("再生が60フレーム目まで到達しません")
            return self.posts - before

        def _contact_view(self):
            """接合部と残った辺が画面上で重ならない正投影にする。"""
            cmds = self.cmds
            cmds.currentTime(1)
            self.contact_path = (
                self.om.MSelectionList().add(self.shapes[0]).getDagPath(0)
            )
            center = self.om.MPoint() * self.contact_path.inclusiveMatrix()
            azimuth, elevation = math.radians(56), math.radians(17)
            camera, shape = cmds.camera(orthographic=True)
            cmds.setAttr(
                f"{camera}.translate",
                center.x + 10 * math.cos(elevation) * math.sin(azimuth),
                center.y + 10 * math.sin(elevation),
                center.z + 10 * math.cos(elevation) * math.cos(azimuth),
            )
            cmds.setAttr(f"{camera}.rotate", -17, 56, 0)
            cmds.setAttr(
                f"{shape}.orthographicWidth",
                2.4 * max(1, self.view.portWidth() / self.view.portHeight()),
            )
            cmds.lookThru(self.panel, camera)
            cmds.modelEditor(
                self.panel, edit=True, grid=False, headsUpDisplay=False
            )
            cmds.setToolTo("selectSuperContext")
            cmds.select(clear=True)
            cmds.setAttr("partScrubGroup.visibility", False)
            self._refresh()
            blank = self.om.MImage()
            self.view.readColorBuffer(blank, True)
            width, height = blank.getSize()
            self.contact_blank = ctypes.string_at(
                blank.pixels(), width * height * 4
            )
            self.contact_size = (width, height)
            cmds.setAttr("partScrubGroup.visibility", True)

        def _contact_pixels(self, label, width_scale, height_scale, offset):
            """実際に再描画した色バッファで、辺が残る箇所と切れる箇所を照合する。"""
            self.cmds.currentTime(1)
            self._refresh()
            image = self.om.MImage()
            self.view.readColorBuffer(image, True)
            width, height = image.getSize()
            if (width, height) != self.contact_size:
                raise RuntimeError(
                    "接合部の検証中にビューポート寸法が変化しました"
                )
            rgba = ctypes.string_at(image.pixels(), width * height * 4)
            path = self.output / f"{label}.png"
            image.writeToFile(str(path), "png")
            # 幅と高さを入れ替え、+X 面で切れる辺が入れ替わることを確認する。
            half_width, half_height = 0.05 * width_scale, 0.05 * height_scale
            top_middle, side_middle = half_height < 0.5, half_width < 0.5
            samples = (
                ("top_middle", (0.5, 0.5, 0), top_middle),
                (
                    "top_left",
                    (0.5, 0.5, -0.34),
                    top_middle or half_width < 0.34,
                ),
                (
                    "top_right",
                    (0.5, 0.5, 0.34),
                    top_middle or half_width < 0.34,
                ),
                ("side_middle", (0.5, 0, 0.5), side_middle),
                (
                    "side_top",
                    (0.5, 0.34, 0.5),
                    side_middle or half_height < 0.34,
                ),
                (
                    "side_bottom",
                    (0.5, -0.34, 0.5),
                    side_middle or half_height < 0.34,
                ),
                ("opposite_body", (-0.5, 0.5, 0.15), True),
                ("part", (0.6 + offset, half_height, 0), True),
            )
            found = {}
            for name, local, expected in samples:
                world = (
                    self.om.MPoint(*local)
                    * self.contact_path.inclusiveMatrix()
                )
                x, y, visible = self.view.worldToView(world)
                if not visible or not (
                    2 <= x < width - 2 and 2 <= y < height - 2
                ):
                    raise RuntimeError(
                        f"接合部の検証点が画面外です ({label}, {name}, {x}, {y})"
                    )
                offsets = (
                    (py * width + px) * 4
                    for py in range(y - 2, y + 3)
                    for px in range(x - 2, x + 3)
                )
                found[name] = any(
                    rgba[i : i + 3] != self.contact_blank[i : i + 3]
                    for i in offsets
                )
                if found[name] != expected:
                    raise RuntimeError(
                        f"接合部の線が期待値と異なります ({label}, {name}, {x}, {y}, {found[name]})"
                    )
            return found

        def _contact_cases(self):
            self._contact_view()
            cases = self.result["contact_cases"] = []
            for mode, fill in (
                ("evaluation", "syncAsync"),
                ("off", "syncOnly"),
                ("evaluation", "syncOnly"),
            ):
                cache._configure_cache(self, mode, fill)
                for name, width, height, offset in (
                    ("split", 3, 12, 0.0),
                    ("side_split", 12, 3, 0.0),
                    ("removed", 12, 12, 0.0),
                    ("split_again", 3, 12, 0.0),
                    # どちらも20頂点・60インデックスのまま、切断した辺の接続が変わる。
                    ("equal_count_top", 6, 16, 0.1),
                    ("equal_count_side", 16, 6, 0.1),
                ):
                    label = f"{mode}_{fill}_{name}"
                    for shape in self.shapes:
                        for attribute, value in (
                            ("partShape", 6),
                            ("partScaleL", 2),
                            ("partScaleH", height),
                            ("partScaleW", width),
                            ("partOffset", offset),
                        ):
                            self.cmds.setAttr(f"{shape}.{attribute}", value)
                    self._refresh()
                    record = {
                        "case": label,
                        "width_scale": width,
                        "height_scale": height,
                        "offset_cm": offset,
                        "scrub_draws": self._scrub(label, _SCRUB_FRAMES),
                        "playback_draws": self._play(),
                    }
                    if mode != "off":
                        state = cache._cache_state(self)
                        if not cache._covered(state, (1, *_CACHED_FRAMES)):
                            raise RuntimeError(
                                f"接合部の検証フレームをキャッシュできません ({label}, {state})"
                            )
                        record["cache"] = state
                        record["cached_scrub_draws"] = self._scrub(
                            f"{label}_cached", _CACHED_FRAMES
                        )
                    record["pixels"] = self._contact_pixels(
                        label, width, height, offset
                    )
                    cases.append(record)
                    base._write(self.output / "results.json", self.result)

        def _arrow_cases(self):
            cases = self.result["scrub_cases"] = []
            for mode, fill in (
                ("evaluation", "syncAsync"),
                ("off", "syncOnly"),
                ("evaluation", "syncOnly"),
            ):
                cache._configure_cache(self, mode, fill)
                if not cases:
                    self.cmds.currentTime(0)
                    self._refresh()
                    draws = self._scrub("cold_scale3", _SCRUB_FRAMES)
                    cases.append({"case": "cold_scale3", "draws": draws})
                    base._write(self.output / "results.json", self.result)
                self._play()
                for enabled, length in (
                    (False, 1.0),
                    (True, 2.0),
                    (True, 3.0),
                ):
                    for shape in self.shapes:
                        self.cmds.setAttr(f"{shape}.part", enabled)
                        self.cmds.setAttr(f"{shape}.partScaleL", length)
                    self._refresh()
                    tip = self._verify_part(enabled, length)
                    label = (
                        f"{mode}_{fill}_part{int(enabled)}_length{length:g}"
                    )
                    record = {
                        "case": label,
                        "part": enabled,
                        "length_scale": length,
                        "tip": tip,
                        "scrub_draws": self._scrub(label, _SCRUB_FRAMES),
                        "playback_draws": self._play(),
                    }
                    if mode != "off":
                        state = cache._cache_state(self)
                        if not cache._covered(state, _CACHED_FRAMES):
                            raise RuntimeError(
                                f"キャッシュが充填されません ({label}, {state})"
                            )
                        record["cache"] = state
                        record["cached_scrub_draws"] = self._scrub(
                            f"{label}_cached", _CACHED_FRAMES
                        )
                    cases.append(record)
                    base._write(self.output / "results.json", self.result)

        def run(self):
            faulthandler.cancel_dump_traceback_later()
            self._create_scene()
            self._connect_view()
            if not deformable:
                self._arrow_cases()
            self._contact_cases()
            self.result["status"] = "passed"

    base.CubeBenchmark = PartScrubProbe
    QtCore.QTimer.singleShot(10000, base.main)


if __name__ == "__main__":
    main()
