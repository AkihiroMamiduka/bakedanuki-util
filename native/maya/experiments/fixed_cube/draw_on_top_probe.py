"""標準 Cube の最前面表示を、遮蔽・選択・キャッシュ復元後の実描画で検証する。"""

from __future__ import annotations

import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path


def main():
    """`launch.ps1 -Mode geometry -BenchmarkScript` から起動する。"""
    from PySide6 import QtCore, QtGui

    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text(encoding="utf-8")
    )
    support = (
        Path(config["repository_directory"])
        / "native/maya/experiments/fixed_cube"
    )

    def load_support(name):
        path = Path(config["output_directory"]) / ("support_" + name + ".py")
        path.write_bytes((support / (name + ".py")).read_bytes())
        spec = importlib.util.spec_from_file_location(
            "draw_on_top_" + name, path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    base = load_support("benchmark")
    cache = load_support("cached_playback_probe")
    base.__file__ = __file__

    class DrawOnTopProbe(base.CubeBenchmark):
        def _new_shape(self, parent, mode):
            if self.node_type == "bdControllerShape":
                return super()._new_shape(parent, "controller")
            return self.cmds.ls(
                self.cmds.createNode(self.node_type, parent=parent), long=True
            )[0]

        def _read(self, view, label=None, *, background=False):
            image = self.om.MImage()
            view.readColorBuffer(image, True)
            width, height = image.getSize()
            assert (width, height) == (view.portWidth(), view.portHeight())
            pixels = ctypes.string_at(image.pixels(), width * height * 4)
            if label:
                image.writeToFile(
                    str(self.output / f"{self.node_type}_{label}.png"), "png"
                )
            if self.directx:
                import numpy as np

                rgb = np.frombuffer(pixels, dtype=np.uint8).reshape(-1, 4)[
                    :, :3
                ]
                key = (int(view.widget()), width, height)
                if background:
                    self.backgrounds[key] = rgb.astype(np.int16)
                reference = self.backgrounds[key]
                # DX11 のメッシュ面では、線の外側の RGB に 1 階調の揺れがある。
                # メッシュ単体と区別できる画素は、位置も RGB も完全一致で比較する。
                foreground = np.any(np.abs(rgb - reference) > 1, axis=1)
                if label:
                    self.report.setdefault("foreground_pixels", {})[label] = (
                        int(foreground.sum())
                    )
                digest = hashlib.sha256(foreground.tobytes())
                digest.update(rgb[foreground].tobytes())
                return digest.hexdigest()
            digest = hashlib.sha256()
            for channel in range(3):
                digest.update(pixels[channel::4])
            return digest.hexdigest()

        def _image(self, label=None, view=None, *, background=False):
            view = self.view if view is None else view
            self.utils.processIdleEvents()
            self.application.processEvents()
            view.refresh(False, True)
            return self._read(view, label, background=background)

        def _background(self, view):
            if self.directx:
                shape = self.shapes[0]
                self.cmds.setAttr(shape + ".visibility", False)
                try:
                    self._image(view=view, background=True)
                finally:
                    self.cmds.setAttr(shape + ".visibility", True)

        def _click(self, x_world, y_world):
            self.cmds.select(clear=True)
            self.cmds.setFocus(self.panel)
            self._image()
            view = self.view
            x, y, visible = view.worldToView(
                self.om.MPoint(x_world, y_world, 0)
            )
            assert visible
            widget = self.wrap(int(view.widget()), self.QtWidgets.QWidget)
            scale = widget.devicePixelRatioF()
            position = QtCore.QPoint(
                round(x / scale), round((view.portHeight() - 1 - y) / scale)
            )
            for kind, buttons in (
                (QtCore.QEvent.Type.MouseButtonPress, QtCore.Qt.LeftButton),
                (QtCore.QEvent.Type.MouseButtonRelease, QtCore.Qt.NoButton),
            ):
                event = QtGui.QMouseEvent(
                    kind,
                    QtCore.QPointF(position),
                    QtCore.QPointF(widget.mapToGlobal(position)),
                    QtCore.Qt.LeftButton,
                    buttons,
                    QtCore.Qt.NoModifier,
                )
                self.application.sendEvent(widget, event)
            self.utils.processIdleEvents()
            paths = (
                self.cmds.ls(selection=True, objectsOnly=True, long=True) or []
            )
            if paths == [self.transforms[0]] or paths == [self.shapes[0]]:
                return "cube"
            if paths == [self.plate] or paths == self.cmds.listRelatives(
                self.plate, shapes=True, fullPath=True
            ):
                return "mesh"
            return paths

        def _selection(self):
            c = self.cmds
            c.selectMode(object=True)
            c.selectType(allObjects=True)
            picks = self.report["clicks"] = {}
            c.setAttr(self.plate + ".visibility", False)
            picks["unoccluded_line"] = self._click(0.5, 0.16)
            assert picks["unoccluded_line"] == "cube", picks
            c.setAttr(self.plate + ".visibility", True)
            for on in (False, True):
                c.setAttr(self.plug, on)
                row = picks["on" if on else "off"] = {
                    "overlapping_line": self._click(0.5, 0.16),
                    "empty_center": self._click(0, 0),
                }
                assert row["empty_center"] == "mesh", row
                assert row["overlapping_line"] in ("mesh", "cube"), row
            c.select(clear=True)
            c.setAttr(self.plug, False)

        def _mixed_objects(self):
            c = self.cmds
            parent = self.transforms[0]
            c.setAttr(self.plug, True)
            other = c.duplicate(parent, returnRootsOnly=True)[0]
            other_shape = c.listRelatives(other, shapes=True, fullPath=True)[0]
            plugs = (self.plug, other_shape + ".shapeDrawOnTop")
            states = (
                ("both_off", False, False),
                ("left", True, False),
                ("right", False, True),
                ("both_on", True, True),
            )
            result = self.report["mixed_objects"] = {}
            try:
                c.setAttr(parent + ".translateX", -0.8)
                c.setAttr(other + ".translateX", 0.8)
                c.select(clear=True)
                assert c.getAttr(plugs[1])
                duplicated = self._image("duplicated_on")
                for plug in plugs:
                    c.setAttr(plug, False)
                # 同じ色の2個体を維持し、手前へ動かす個体だけ変えて参照画像を作る。
                for label, left, right in states:
                    c.setAttr(parent + ".translateZ", 6 if left else 0)
                    c.setAttr(other + ".translateZ", 6 if right else 0)
                    result[label] = {"physical_front": self._image()}
                assert (
                    len({row["physical_front"] for row in result.values()})
                    == 4
                )
                assert duplicated == result["both_on"]["physical_front"]
                c.setAttr(parent + ".translateZ", 0)
                c.setAttr(other + ".translateZ", 0)
                for label, left, right in states:
                    c.setAttr(plugs[0], left)
                    c.setAttr(plugs[1], right)
                    row = result[label]
                    row["actual"] = self._image("mixed_" + label)
                    assert row["actual"] == row["physical_front"], (label, row)
            finally:
                c.delete(other)
                c.setAttr(parent + ".translateX", 0)
                c.setAttr(parent + ".translateZ", 0)
                c.setAttr(self.plug, False)

        def _static(self):
            c = self.cmds
            parent = self.transforms[0]
            shape = self.shapes[0]
            original_bounds = c.exactWorldBoundingBox(shape)
            c.setAttr(shape + ".visibility", False)
            plate = self._image("mesh_only")
            c.setAttr(shape + ".visibility", True)
            states = self.report["depth"] = {}
            for case in ("wire", "accessories"):
                if case == "accessories":
                    for name, value in {
                        "shapeWide": True,
                        "shapePart": True,
                        "shapeFin": True,
                        "shapeGuideLine": True,
                        "shapeOffsetLine": True,
                        "shapeTranslateX": 0.27,
                        "shapeRotateX": 18,
                        "shapeRotateY": 23,
                    }.items():
                        c.setAttr(shape + "." + name, value)
                bounds = c.exactWorldBoundingBox(shape)
                # 正投影の奥行きだけを変え、実際にメッシュの手前に置いた像を参照する。
                c.setAttr(parent + ".translateZ", 6)
                front = self._image(case + "_physically_in_front")
                c.setAttr(parent + ".translateZ", 0)
                off = self._image(case + "_off")
                c.setAttr(self.plug, True)
                on = self._image(case + "_on")
                assert c.exactWorldBoundingBox(shape) == bounds, case
                c.setAttr(self.plug, False)
                restored = self._image(case + "_restored")
                states[case] = dict(
                    mesh=plate,
                    physical_front=front,
                    off=off,
                    on=on,
                    restored=restored,
                )
                assert plate == off == restored and on != plate, (case, states)
                if self.node_type != "bdControllerShape":
                    assert on == front, (case, states)
            assert original_bounds != bounds and states["wire"]["on"] != on
            return plate

        def _highlight(self):
            c = self.cmds
            child_window = c.window(
                title="Draw On Top highlight comparison",
                widthHeight=(360, 320),
            )
            pane = c.paneLayout()
            second = c.modelPanel(
                parent=pane, camera=self.camera, menuBarVisible=False
            )
            c.modelEditor(
                second,
                edit=True,
                rendererName="vp2Renderer",
                allObjects=False,
                pluginShapes=True,
                locators=True,
                polymeshes=True,
                grid=False,
                displayAppearance="smoothShaded",
                headsUpDisplay=False,
                selectionHiliteDisplay=False,
            )
            c.showWindow(child_window)
            second_view = self.omui.M3dView.getM3dViewFromModelPanel(second)
            self._activate()
            parent = self.transforms[0]
            try:
                c.select(clear=True)
                self._background(second_view)
                c.setAttr(self.plug, True)
                dormant = [
                    self._image(view=view) for view in (self.view, second_view)
                ]
                c.select(parent, replace=True)
                selected = [
                    self._image("mixed_" + str(i), view)
                    for i, view in enumerate((self.view, second_view))
                ]
                c.setAttr(self.plug, False)
                c.setAttr(parent + ".translateZ", 6)
                front = [
                    self._image(view=view) for view in (self.view, second_view)
                ]
                self.report["mixed_panels"] = dict(
                    dormant=dormant, selected=selected, physical_front=front
                )
                assert (
                    selected == front
                    and selected[0] != dormant[0]
                    and selected[1] == dormant[1]
                ), self.report["mixed_panels"]
            finally:
                c.setAttr(parent + ".translateZ", 0)
                c.select(clear=True)
                c.setAttr(self.plug, False)
                c.deleteUI(child_window, window=True)
                self._activate()

        def _animated(self, plate):
            c = self.cmds
            shape = self.shapes[0]
            parent = self.transforms[0]
            poses = (-0.25, 0.25)
            move = parent + ".translateX"
            if self.node_type == "bdCtrlShpL_DeformableCube":
                matrix = c.createNode("composeMatrix")
                move = matrix + ".inputTranslateX"
                c.connectAttr(
                    matrix + ".outputMatrix", shape + ".shapeDeformMatrix"
                )
            c.select(clear=True)
            c.setAttr(parent + ".translateZ", 6)
            fronts = []
            for offset in poses:
                c.setAttr(move, offset)
                fronts.append(self._image())
            assert fronts[0] != fronts[1] and plate not in fronts
            c.setAttr(parent + ".translateZ", 0)
            for frame, value in zip((1, 4), poses):
                c.setKeyframe(
                    move, time=frame, value=value, outTangentType="step"
                )
            cache._playback_range(c, 8)
            expected = {
                2: plate,
                3: fronts[0],
                4: fronts[1],
                5: plate,
                6: fronts[1],
                7: fronts[1],
                8: plate,
            }
            rows = self.report["animation"] = {}
            for source in ("direct", "incoming"):
                target = self.plug
                if source == "incoming":
                    driver = c.createNode("network")
                    c.addAttr(
                        driver,
                        longName="onTop",
                        attributeType="bool",
                        keyable=True,
                    )
                    target = driver + ".onTop"
                    c.connectAttr(target, self.plug)
                for frame, value in (
                    (1, False),
                    (3, True),
                    (5, False),
                    (6, True),
                    (8, False),
                ):
                    c.setKeyframe(
                        target,
                        time=frame,
                        value=int(value),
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
                            state = cache._cache_state(self)
                            row["cache"] = state
                            assert cache._covered(state, expected), state

                        def posted(*unused):
                            try:
                                frame = c.currentTime(query=True)
                                if frame in expected:
                                    row["frames"][frame] = self._read(
                                        self.view
                                    )
                            except Exception as error:
                                row["errors"].append(repr(error))

                        # 再生対象は active view。各回の開始前にこのパネルへ戻して確認する。
                        self._activate()
                        row["before_play"] = self._guard()
                        callback = self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                            self.panel, posted
                        )
                        try:
                            c.play(forward=True, wait=True)
                        finally:
                            self.om.MMessage.removeCallback(callback)
                        row["after_play"] = self._guard(check=False)
                        assert (
                            not row["errors"] and row["frames"] == expected
                        ), (source, phase, row, expected)
                    for frame in (4, 2, 6, 5, 3):
                        c.currentTime(frame)
                        actual = self._image()
                        assert actual == expected[frame], (
                            source,
                            mode,
                            frame,
                            actual,
                            expected,
                        )
                cache._configure_cache(self, "off", "syncOnly")
                curve = c.listConnections(
                    target, source=True, destination=False, type="animCurve"
                )
                assert curve
                if source == "incoming":
                    c.disconnectAttr(target, self.plug)
                for node in curve:
                    if c.objExists(node):
                        c.delete(node)
                c.setAttr(self.plug, True)
                c.currentTime(4)
                assert self._image() == fronts[1]

        def run(self):
            c = self.cmds
            self.directx = (
                "directx" in str(self.result["runtime"]["gpu"]).lower()
            )
            reports = self.result["draw_on_top"] = {}
            for self.node_type in (
                "bdControllerShape",
                "bdCtrlShpL_Cube",
                "bdCtrlShpL_DeformableCube",
            ):
                self.report = reports[self.node_type] = {}
                self.backgrounds = {}
                self._scene(1, self.node_type)
                shape = self.shapes[0]
                self.plug = shape + ".shapeDrawOnTop"
                c.setAttr(shape + ".overrideEnabled", True)
                c.setAttr(shape + ".overrideRGBColors", True)
                c.setAttr(shape + ".overrideColorRGB", 0.88, 0.13, 0.07)
                plate = c.polyCube(
                    name="occludingMesh",
                    width=4,
                    height=3,
                    depth=0.1,
                    constructionHistory=False,
                )[0]
                self.plate = c.ls(plate, long=True)[0]
                c.setAttr(self.plate + ".translateZ", 3)
                c.modelEditor(self.panel, edit=True, polymeshes=True)
                c.select(clear=True)
                self._background(self.view)
                self._selection()
                if self.node_type != "bdControllerShape":
                    reference = reports["bdControllerShape"]["clicks"]
                    clicks = self.report["clicks"]
                    self.report["matches_reference_clicks"] = (
                        clicks == reference
                    )
                    assert clicks == reference, (
                        self.node_type,
                        clicks,
                        reference,
                    )
                    self._mixed_objects()
                plate_image = self._static()
                if self.node_type != "bdControllerShape":
                    self._highlight()
                    self._animated(plate_image)
                base._write(self.output / "results.json", self.result)
            self.result["status"] = "passed"

    base.CubeBenchmark = DrawOnTopProbe
    QtCore.QTimer.singleShot(10000, base.main)


if __name__ == "__main__":
    main()
