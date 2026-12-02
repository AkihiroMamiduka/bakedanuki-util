"""標準 Cube の線幅を VP2 の画素、クリック、Cached Playback の復元で確認する。"""

from __future__ import annotations

import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path


def main(probe_factory=None):
    """`launch.ps1 -Mode geometry -BenchmarkScript` から起動する。"""
    import numpy as np
    from PySide6 import QtCore, QtGui

    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text("utf-8")
    )
    support = (
        Path(config["repository_directory"])
        / "native/maya/experiments/fixed_cube"
    )

    def load(name):
        path = Path(config["output_directory"]) / f"support_{name}.py"
        path.write_bytes((support / f"{name}.py").read_bytes())
        spec = importlib.util.spec_from_file_location("width_" + name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    base, cache = load("benchmark"), load("cached_playback_probe")
    base.__file__ = __file__

    class LineWidthProbe(base.CubeBenchmark):
        def _new_shape(self, parent, mode):
            if self.node_type == "bdControllerShape":
                return super()._new_shape(parent, "controller")
            return self.cmds.ls(
                self.cmds.createNode(self.node_type, parent=parent), long=True
            )[0]

        def _rgb(self, view):
            image = self.om.MImage()
            view.readColorBuffer(image, True)
            w, h = image.getSize()
            assert (w, h) == (view.portWidth(), view.portHeight())
            data = ctypes.string_at(image.pixels(), w * h * 4)
            return np.frombuffer(data, np.uint8).reshape(h, w, 4)[:, :, :3]

        def _image(self, view=None):
            view = self.view if view is None else view
            self.utils.processIdleEvents()
            self.application.processEvents()
            view.refresh(False, True)
            return self._rgb(view)

        @staticmethod
        def _ink(rgb):
            # 背景と遮蔽用メッシュは無彩色。線に指定した有彩色の画素だけを数える。
            return np.ptp(rgb, axis=2) > 32

        def _point(self, x, y, view=None):
            view = self.view if view is None else view
            px, py, visible = view.worldToView(self.om.MPoint(x, y, 0))
            assert visible, (x, y)
            return px, py

        def _sample(self, rgb, x, y, view=None, *, vertical_edge=True):
            px, py = self._point(x, y, view)
            # 背景・選択色とも解像度に依存しない同じ幅の窓で判定する。
            band = (
                rgb[py, px - 9 : px + 10]
                if vertical_edge
                else rgb[py - 9 : py + 10, px]
            )
            foreground = band[
                np.max(np.abs(band.astype(int) - band[0]), axis=1) > 32
            ]
            color = (
                np.median(foreground, axis=0).astype(int).tolist()
                if len(foreground)
                else []
            )
            return {"pixels": len(foreground), "color": color}

        def _check_width(
            self, rgb, value, x=0.5, y=0.13, view=None, *, vertical_edge=True
        ):
            sample = self._sample(rgb, x, y, view, vertical_edge=vertical_edge)
            assert abs(sample["pixels"] - value) <= 1 and sample["pixels"], (
                value,
                sample,
            )
            return sample

        def _static(self):
            c = self.cmds
            shape = self.shapes[0]
            rows = self.report["widths"] = {}
            bounds = c.exactWorldBoundingBox(shape)
            baseline = None
            for width in (1, 2.5, 4, 6, 1):
                c.setAttr(self.plug, width)
                rgb = self._image()
                rows[width] = [
                    self._check_width(rgb, width, 0.5, y)
                    for y in (-0.21, 0.16)
                ] + [
                    self._check_width(
                        rgb, width, 0.2, 0.5, vertical_edge=False
                    )
                ]
                assert c.exactWorldBoundingBox(shape) == bounds
                if width == 1:
                    ink = self._ink(rgb)
                    if baseline is not None:
                        assert np.array_equal(ink, baseline)
                    baseline = ink

        def _accessories(self):
            c = self.cmds
            shape = self.shapes[0]
            attrs = (
                "shapeGuideLine",
                "shapeFin",
                "shapePart",
                "shapeWide",
                "shapeOffsetLine",
            )
            # 原点線を長く取り、奥行き方向にも延びる線を斜めから観察する。
            c.setAttr(shape + ".shapeTranslateX", 0.8)
            c.setAttr(shape + ".shapeWideWidth", 0.12)
            c.setAttr(self.transforms[0] + ".rotate", 17, 25, 9)
            rows = self.report["accessories"] = {}
            for attr in attrs:
                row = rows[attr] = {}
                for width in (1, 6):
                    c.setAttr(self.plug, width)
                    without = self._ink(self._image())
                    c.setAttr(shape + "." + attr, True)
                    with_lines = self._ink(self._image())
                    c.setAttr(shape + "." + attr, False)
                    row[width] = int(np.count_nonzero(with_lines & ~without))
                assert row[1] > 4 and row[6] > 2 * row[1], (attr, row)
            c.setAttr(self.transforms[0] + ".rotate", 0, 0, 0)
            c.setAttr(shape + ".shapeTranslateX", 0)

        def _click(self, x, y, offset=0):
            c = self.cmds
            c.select(clear=True)
            c.setFocus(self.panel)
            self._image()
            px, py = self._point(x, y)
            widget = self.wrap(int(self.view.widget()), self.QtWidgets.QWidget)
            dpr = widget.devicePixelRatioF()
            local = QtCore.QPoint(
                round((px + offset) / dpr),
                round((self.view.portHeight() - 1 - py) / dpr),
            )
            for event, buttons in (
                (QtCore.QEvent.Type.MouseButtonPress, QtCore.Qt.LeftButton),
                (QtCore.QEvent.Type.MouseButtonRelease, QtCore.Qt.NoButton),
            ):
                self.application.sendEvent(
                    widget,
                    QtGui.QMouseEvent(
                        event,
                        QtCore.QPointF(local),
                        QtCore.QPointF(widget.mapToGlobal(local)),
                        QtCore.Qt.LeftButton,
                        buttons,
                        QtCore.Qt.NoModifier,
                    ),
                )
            self.utils.processIdleEvents()
            picked = c.ls(selection=True, long=True) or []
            if picked in ([self.transforms[0]], [self.shapes[0]]):
                return "cube"
            if picked in (
                [self.plate],
                c.listRelatives(self.plate, shapes=True, fullPath=True),
            ):
                return "mesh"
            assert not picked, picked
            return "empty"

        def _picking(self):
            c = self.cmds
            shape = self.shapes[0]
            c.selectMode(object=True)
            c.selectType(allObjects=True)
            rows = self.report["picking"] = {}
            for width in (1, 6):
                c.setAttr(self.plug, width)
                row = rows[width] = {}
                for offset in (0, 2, 14):
                    row[f"offset_{offset}px"] = self._click(0.5, 0.13, offset)
                row["inside"] = self._click(0, 0)
                assert (
                    row["offset_0px"] == "cube"
                    and row["inside"] == row["offset_14px"] == "empty"
                ), row
            c.setAttr(self.plate + ".visibility", True)
            for on in (False, True):
                c.setAttr(shape + ".shapeDrawOnTop", on)
                c.select(clear=True)
                image = self._image()
                if on:
                    self._check_width(image, 6)
                else:
                    assert not self._ink(image).any()
                row = rows[f"mesh_on_top_{on}"] = [
                    self._click(0.5, 0.13),
                    self._click(0, 0),
                ]
                assert row[0] in ("mesh", "cube") and row[1] == "mesh", row
            c.selectType(allObjects=False)
            c.selectType(polymesh=True)
            try:
                rows["mesh_only"] = self._click(0.5, 0.13)
                assert rows["mesh_only"] == "mesh", rows
            finally:
                c.selectType(allObjects=True)
                c.setAttr(shape + ".shapeDrawOnTop", False)
                c.setAttr(self.plate + ".visibility", False)
                c.select(clear=True)

        def _mixed(self):
            c = self.cmds
            parent = self.transforms[0]
            other = c.duplicate(parent, returnRootsOnly=True)[0]
            other_plug = (
                c.listRelatives(other, shapes=True, fullPath=True)[0]
                + ".shapeDrawLineWidth"
            )
            rows = self.report["same_color_instances"] = []
            camera_plug = (
                c.listRelatives(self.camera, shapes=True)[0]
                + ".orthographicWidth"
            )
            old_zoom = c.getAttr(camera_plug)
            try:
                c.setAttr(parent + ".translateX", -0.85)
                c.setAttr(other + ".translateX", 0.85)
                c.select(clear=True)
                for zoom, l, r in ((1, 1, 6), (1, 4, 2.5), (1.5, 4, 2.5)):
                    c.setAttr(camera_plug, old_zoom * zoom)
                    c.setAttr(self.plug, l)
                    c.setAttr(other_plug, r)
                    image = self._image()
                    row = [
                        self._check_width(image, l, -0.35),
                        self._check_width(image, r, 1.35),
                    ]
                    assert row[0]["color"] == row[1]["color"], row
                    rows.append(row)
            finally:
                c.setAttr(camera_plug, old_zoom)
                c.setAttr(parent + ".translateX", 0)
                c.delete(other)

        def _highlight(self):
            c = self.cmds
            window = c.window(
                title="Line width highlighting", widthHeight=(360, 320)
            )
            pane = c.paneLayout()
            panel = c.modelPanel(
                parent=pane, camera=self.camera, menuBarVisible=False
            )
            c.modelEditor(
                panel,
                edit=True,
                rendererName="vp2Renderer",
                allObjects=False,
                locators=True,
                pluginShapes=True,
                grid=False,
                headsUpDisplay=False,
                displayAppearance="smoothShaded",
                selectionHiliteDisplay=False,
            )
            c.showWindow(window)
            views = (
                self.view,
                self.omui.M3dView.getM3dViewFromModelPanel(panel),
            )
            rows = self.report["highlight_panels"] = {}
            try:
                self._activate()
                c.setAttr(self.plug, 4)
                for selected in (False, True):
                    if selected:
                        c.select(self.transforms[0], replace=True)
                    else:
                        c.select(clear=True)
                    rows[selected] = [
                        self._check_width(self._image(v), 4, view=v)
                        for v in views
                    ]
                assert rows[False][0]["color"] != rows[True][0]["color"], rows
                assert rows[False][1]["color"] == rows[True][1]["color"], rows
            finally:
                c.select(clear=True)
                c.deleteUI(window, window=True)
                self._activate()

        def _animation_samples(self):
            return {
                1: (1, -0.25),
                2: (1, -0.25),
                3: (4, -0.25),
                4: (4, 0.25),
                5: (6, 0.25),
                6: (2.5, 0.25),
                7: (2.5, 0.25),
                8: (1, 0.25),
            }

        def _animation_reference(self, rgb, value, pos):
            self._check_width(rgb, value, 0.5 + pos)

        def _animation_digest(self, rgb):
            return hashlib.sha256(self._ink(rgb).tobytes()).hexdigest()

        def _animated(self):
            c = self.cmds
            shape = self.shapes[0]
            moving = self.transforms[0] + ".translateX"
            if self.node_type == "bdCtrlShpL_DeformableCube":
                matrix = c.createNode("composeMatrix")
                c.connectAttr(
                    matrix + ".outputMatrix", shape + ".shapeDeformMatrix"
                )
                moving = matrix + ".inputTranslateX"
            rows = self.report["playback"] = {}
            samples = self._animation_samples()
            digest = self._animation_digest
            expected = {}
            c.select(clear=True)
            for frame, (value, pos) in samples.items():
                c.setAttr(moving, pos)
                c.setAttr(self.plug, value)
                rgb = self._image()
                self._animation_reference(rgb, value, pos)
                expected[frame] = digest(rgb)
            assert len(set(expected.values())) == len(set(samples.values()))
            for frame in (1, 4):
                c.setKeyframe(
                    moving,
                    time=frame,
                    value=samples[frame][1],
                    outTangentType="step",
                )
            cache._playback_range(c, 8)
            for source in ("direct", "incoming"):
                target = self.plug
                if source == "incoming":
                    driver = c.createNode("network")
                    c.addAttr(
                        driver,
                        longName="displayValue",
                        attributeType="float",
                        keyable=True,
                    )
                    target = driver + ".displayValue"
                    c.connectAttr(target, self.plug)
                for frame in (1, 3, 5, 6, 8):
                    c.setKeyframe(
                        target,
                        time=frame,
                        value=samples[frame][0],
                        outTangentType="step",
                    )
                c.select(clear=True)
                for mode in ("off", "evaluation"):
                    cache._configure_cache(self, mode, "syncOnly")
                    for phase in (
                        ("normal",) if mode == "off" else ("fill", "restore")
                    ):
                        c.currentTime(1)
                        self._image()
                        row = rows[f"{source}_{phase}"] = {
                            "frames": {},
                            "errors": [],
                        }
                        if phase == "restore":
                            state = row["cache"] = cache._cache_state(self)
                            assert cache._covered(state, samples), state

                        def posted(*unused):
                            try:
                                frame = int(c.currentTime(query=True))
                                if frame in samples and frame != 1:
                                    row["frames"][frame] = digest(
                                        self._rgb(self.view)
                                    )
                            except Exception as error:
                                row["errors"].append(repr(error))

                        self._activate()
                        self._guard()
                        callback = self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                            self.panel, posted
                        )
                        try:
                            c.play(forward=True, wait=True)
                        finally:
                            self.om.MMessage.removeCallback(callback)
                        assert not row["errors"] and row["frames"] == {
                            f: expected[f] for f in range(2, 9)
                        }, (row, expected)
                    for frame in (4, 2, 6, 5, 3):
                        c.currentTime(frame)
                        assert digest(self._image()) == expected[frame], (
                            source,
                            mode,
                            frame,
                        )
                cache._configure_cache(self, "off", "syncOnly")
                curves = c.listConnections(
                    target, source=True, destination=False, type="animCurve"
                )
                assert curves
                if source == "incoming":
                    c.disconnectAttr(target, self.plug)
                c.delete(curves)
                c.setAttr(self.plug, samples[8][0])
                c.currentTime(4)
                assert digest(self._image()) == expected[8]

        def run(self):
            c = self.cmds
            reports = self.result["line_width"] = {}
            for self.node_type in (
                "bdControllerShape",
                "bdCtrlShpL_Cube",
                "bdCtrlShpL_DeformableCube",
            ):
                self.report = reports[self.node_type] = {}
                self._scene(1, self.node_type)
                shape = self.shapes[0]
                reference = self.node_type == "bdControllerShape"
                self.plug = shape + (
                    ".shapeLineWidth" if reference else ".shapeDrawLineWidth"
                )
                c.setAttr(shape + ".overrideEnabled", True)
                c.setAttr(shape + ".overrideRGBColors", True)
                c.setAttr(shape + ".overrideColorRGB", 0.88, 0.13, 0.07)
                plate = c.polyCube(
                    width=4, height=3, depth=0.1, constructionHistory=False
                )[0]
                self.plate = c.ls(plate, long=True)[0]
                c.setAttr(self.plate + ".visibility", False)
                c.setAttr(self.plate + ".translateZ", 3)
                c.modelEditor(self.panel, edit=True, polymeshes=True)
                c.select(clear=True)
                self._static()
                self._picking()
                if not reference:
                    expected = reports["bdControllerShape"]["picking"]
                    assert self.report["picking"] == expected, (
                        self.report["picking"],
                        expected,
                    )
                    self._mixed()
                    self._highlight()
                    self._accessories()
                    self._animated()
                base._write(self.output / "results.json", self.result)
            self.result["status"] = "passed"

    base.CubeBenchmark = (
        probe_factory(LineWidthProbe, base) if probe_factory else LineWidthProbe
    )
    QtCore.QTimer.singleShot(10000, base.main)


if __name__ == "__main__":
    main()
