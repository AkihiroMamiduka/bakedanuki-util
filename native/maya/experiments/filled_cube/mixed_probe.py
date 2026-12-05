"""同一カメラの2パネルを交互に強制再描画し、パネルごとの時間と実描画数を照合する。"""

import ctypes
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import time


def main():
    from PySide6 import QtCore, QtGui

    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text(encoding="utf-8")
    )
    meta = config["run_metadata"]
    output = Path(config["output_directory"])
    os.environ.update(
        BD_FILLED_CUBE_BACKEND="SubScene",
        BD_FILLED_CUBE_MATRIX="0",
        BD_FILLED_CUBE_WIRE_EDGES=str(int(meta["edges"])),
        BD_FILLED_CUBE_REPLACE_ITEM="0",
    )
    source = (
        Path(config["repository_directory"])
        / "native/maya/experiments/fixed_cube/benchmark.py"
    )
    archived = output / "support_benchmark.py"
    archived.write_bytes(source.read_bytes())
    spec = importlib.util.spec_from_file_location("mixed_cube_base", archived)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.__file__ = __file__

    class MixedBenchmark(base.CubeBenchmark):
        def _activate(self):
            if self._guard(check=False)["foreground_valid"]:
                return super()._activate()
            helper = subprocess.Popen(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    "(New-Object -ComObject WScript.Shell).AppActivate("
                    + str(os.getpid())
                    + ")",
                ],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                super()._activate()
            finally:
                if helper.poll() is None:
                    helper.terminate()
                helper.wait(timeout=5)

        def _new_shape(self, parent, mode):
            c = self.cmds
            shape = c.createNode("bdCtrlShpF_Cube", parent=parent)
            c.setAttr(shape + ".overrideEnabled", True)
            c.setAttr(shape + ".overrideRGBColors", True)
            c.setAttr(shape + ".overrideColorRGB", 0.8, 0.25, 0.1)
            return c.ls(shape, long=True)[0]

        def run(self):
            c = self.cmds
            assert "drawdb/subscene/bdCtrlShpF_Cube" in c.getClassification(
                "bdCtrlShpF_Cube"
            )
            if c.workspaceControl("ChannelBoxLayerEditor", exists=True):
                c.workspaceControl(
                    "ChannelBoxLayerEditor", edit=True, visible=False
                )
            (count,) = config["counts"]
            self._scene(count, "mixed")
            assert len(set(c.ls(type="bdCtrlShpF_Cube", uuid=True))) == count
            rect = QtGui.QGuiApplication.primaryScreen().availableGeometry()
            width = min(890, (rect.width() - 40) // 2)
            height = min(650, rect.height() - 120)
            top, left = rect.top() + 25, rect.left() + 5
            c.window(
                self.window,
                edit=True,
                widthHeight=(width, height),
                topLeftCorner=(top, left),
            )
            other_window = c.window(
                title="Filled Cube mixed: Wireframe",
                widthHeight=(width, height),
                topLeftCorner=(top, left + width + 10),
            )
            c.paneLayout()
            other = c.modelPanel(camera=self.camera, menuBarVisible=False)
            c.modelEditor(
                other,
                edit=True,
                rendererName="vp2Renderer",
                allObjects=False,
                pluginShapes=True,
                locators=True,
                grid=False,
                headsUpDisplay=False,
                selectionHiliteDisplay=True,
                displayAppearance="wireframe",
                manipulators=False,
            )
            c.modelEditor(
                self.panel,
                edit=True,
                manipulators=False,
                displayAppearance="smoothShaded",
            )
            c.showWindow(other_window)
            c.window(
                other_window,
                edit=True,
                widthHeight=(width, height),
                topLeftCorner=(top, left + width + 10),
            )
            c.select(clear=True)
            c.setFocus(self.panel)
            self._activate()
            self.application.processEvents()
            views = [
                self.view,
                self.omui.M3dView.getM3dViewFromModelPanel(other),
            ]
            panels = [self.panel, other]
            sizes = [[v.portWidth(), v.portHeight()] for v in views]
            assert sizes[0] == sizes[1], sizes
            cameras = [v.getCamera().fullPathName() for v in views]
            assert cameras[0] == cameras[1], cameras
            c.setAttr(
                cameras[0] + ".orthographicWidth",
                self.span * max(1, sizes[0][0] / sizes[0][1]),
            )
            self._bounds()
            self.result.update(
                variant=meta["variant"],
                sizes=sizes,
                cameras=cameras,
                support_sha256=hashlib.sha256(
                    archived.read_bytes()
                ).hexdigest(),
                checks={},
                trials=[],
            )
            center = self.om.MPoint(
                *c.xform(
                    self.transforms[count // 2],
                    query=True,
                    worldSpace=True,
                    translation=True,
                )
            )
            seen = [0, 0]

            def observer(i):
                def posted(*unused):
                    seen[i] += 1

                return posted

            for i, panel in enumerate(panels):
                self.callbacks.append(
                    self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                        panel, observer(i)
                    )
                )

            def refresh(i):
                views[i].refresh(False, True)

            def inspect(i, label, want_faces):
                view = views[i]
                refresh(i)
                image = self.om.MImage()
                view.readColorBuffer(image, True)
                w, h = image.getSize()
                pixels = ctypes.string_at(image.pixels(), w * h * 4)
                x, y, visible = view.worldToView(center)
                assert visible and 1 < x < w - 2 and 1 < y < h - 2, (
                    x,
                    y,
                    w,
                    h,
                )
                rgb = lambda col, row: pixels[
                    (row * w + col) * 4 : (row * w + col) * 4 + 3
                ]
                has_face = rgb(x, y) != rgb(1, 1)
                assert has_face == want_faces, (
                    label,
                    has_face,
                    want_faces,
                    x,
                    y,
                    w,
                    h,
                )
                ex, ey, visible = view.worldToView(
                    center + self.om.MVector(0.5, 0, 0)
                )
                assert visible and any(
                    rgb(ex + dx, ey + dy) != rgb(1, 1)
                    for dx in (-1, 0, 1)
                    for dy in (-1, 0, 1)
                ), label
                digest = hashlib.sha256(pixels).hexdigest()
                self.result["checks"][label] = dict(
                    hash=digest, center_filled=has_face, edge_visible=True
                )
                image.writeToFile(str(output / (label + ".png")), "png")
                return digest

            def check_views(prefix):
                return [
                    inspect(0, prefix + "_main5", True),
                    inspect(1, prefix + "_other4", not meta["edges"]),
                ]

            reference = check_views("before")
            c.modelEditor(self.panel, edit=True, displayAppearance="wireframe")
            c.modelEditor(other, edit=True, displayAppearance="smoothShaded")
            swapped = [
                inspect(0, "main4", not meta["edges"]),
                inspect(1, "other5", True),
            ]
            assert swapped == list(reversed(reference)), (reference, swapped)
            c.modelEditor(
                self.panel, edit=True, displayAppearance="smoothShaded"
            )
            c.modelEditor(other, edit=True, displayAppearance="wireframe")
            assert check_views("restored") == reference

            def block(order, frames):
                taken = [0.0, 0.0]
                previous_counts = seen[:]
                pair_ms = 0.0
                for step in range(frames):
                    begin = time.perf_counter()
                    c.setAttr(
                        self.group + ".translateX",
                        math.sin((step + 1) * 0.3) * 0.9,
                    )
                    for i in order:
                        before = seen[:]
                        start = time.perf_counter()
                        refresh(i)
                        taken[i] += time.perf_counter() - start
                        assert (
                            seen[i] - before[i] == 1
                            and seen[1 - i] == before[1 - i]
                        ), (i, before, seen)
                    pair_ms += 1000 * (time.perf_counter() - begin)
                counts = [seen[i] - previous_counts[i] for i in range(2)]
                assert counts == [frames, frames], (frames, counts)
                return dict(
                    order=list(order),
                    frames=frames,
                    draws=counts,
                    ms_per_refresh=[1000 * v / frames for v in taken],
                    ms_per_pair=pair_ms / frames,
                )

            for order in ((0, 1), (1, 0)):
                block(order, 4)
            for index in range(config["trials"]):
                self._guard()
                orders = (
                    [(0, 1), (1, 0)] if index % 2 == 0 else [(1, 0), (0, 1)]
                )
                records = [
                    block(order, config["frames"] // 2) for order in orders
                ]
                self._guard()
                self.result["trials"].append(records)
                base._write(output / "results.json", self.result)
            c.setAttr(self.group + ".translateX", 0)
            assert check_views("after") == reference
            self.result["median_ms_per_refresh"] = [
                statistics.median(
                    statistics.mean(
                        block_data["ms_per_refresh"][i] for block_data in trial
                    )
                    for trial in self.result["trials"]
                )
                for i in (0, 1)
            ]
            self.result["median_ms_per_pair"] = statistics.median(
                statistics.mean(
                    block_data["ms_per_pair"] for block_data in trial
                )
                for trial in self.result["trials"]
            )
            self.result["status"] = "passed"

    base.CubeBenchmark = MixedBenchmark
    QtCore.QTimer.singleShot(6000, base.main)


if __name__ == "__main__":
    main()
