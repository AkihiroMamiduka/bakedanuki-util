"""Cube 4型の選択ハイライトと非選択色をビューポートで照合する。"""

from __future__ import annotations

import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path

_NODE_TYPES = (
    "bdCtrlShpL_Cube",
    "bdCtrlShpL_SimpleCube",
    "bdCtrlShpL_DeformableCube",
    "bdCtrlShpL_DeformableSimpleCube",
)
_RGB = (0.83, 0.20, 0.07)
_EDITED_RGB = (0.13, 0.69, 0.44)


def main():
    """`launch.ps1 -Mode geometry -Counts 4 -BenchmarkScript` で起動する。"""
    from PySide6 import QtCore

    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text(encoding="utf-8")
    )
    source = (
        Path(config["repository_directory"])
        / "native/maya/experiments/fixed_cube/benchmark.py"
    )
    archive = Path(config["output_directory"]) / "support_benchmark.py"
    archive.write_bytes(source.read_bytes())
    spec = importlib.util.spec_from_file_location(
        "highlight_benchmark", archive
    )
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.__file__ = __file__

    class HighlightProbe(base.CubeBenchmark):
        def _prepare_scene(self):
            cmds = self.cmds
            cmds.file(new=True, force=True)
            cmds.currentUnit(linear="cm", angle="deg", time="film")
            cmds.evaluationManager(mode="parallel")
            if "cache" in (cmds.evaluator(query=True) or []):
                cmds.evaluator(name="cache", enable=False)
            cmds.setAttr("hardwareRenderingGlobals.multiSampleEnable", False)
            cmds.setAttr("hardwareRenderingGlobals.lineAAEnable", False)
            self.group = cmds.createNode("transform", name="highlightGroup")
            self.shapes = {}
            for node_type in _NODE_TYPES:
                parent = cmds.createNode("transform", parent=self.group)
                shape = cmds.createNode(node_type, parent=parent)
                self.shapes[node_type] = (
                    cmds.ls(parent, long=True)[0],
                    cmds.ls(shape, long=True)[0],
                )
                cmds.setAttr(shape + ".visibility", False)

            self.camera, camera_shape = cmds.camera(orthographic=True)
            self.distance = 100.0
            self._orbit(28.0)
            cmds.setAttr(camera_shape + ".orthographicWidth", 2.75)
            self.window = cmds.window(
                title="Cube Selection Highlighting",
                widthHeight=(1040, 580),
            )
            pane = cmds.paneLayout(configuration="vertical2")
            self.panels = {
                label: cmds.modelPanel(
                    parent=pane, camera=self.camera, menuBarVisible=False
                )
                for label in ("left", "right")
            }
            self.panel = self.panels["left"]
            for panel in self.panels.values():
                cmds.modelEditor(
                    panel,
                    edit=True,
                    rendererName="vp2Renderer",
                    allObjects=False,
                    pluginShapes=True,
                    locators=True,
                    displayAppearance="smoothShaded",
                    grid=False,
                    headsUpDisplay=False,
                    selectionHiliteDisplay=True,
                )
            cmds.displayPref(displayGradient=False)
            cmds.displayRGBColor("background", 0.05, 0.05, 0.05)
            cmds.showWindow(self.window)
            cmds.setFocus(self.panel)
            cmds.toggleAxis(origin=False)
            if cmds.headsUpDisplay("HUDViewAxis", exists=True):
                cmds.headsUpDisplay("HUDViewAxis", edit=True, visible=False)
            cmds.setToolTo("selectSuperContext")
            cmds.select(clear=True)
            self.utils.processIdleEvents()
            self.views = {
                label: self.omui.M3dView.getM3dViewFromModelPanel(panel)
                for label, panel in self.panels.items()
            }
            self.view = self.views["left"]
            self.widget = self.wrap(
                int(self.ui1.MQtUtil.findWindow(self.window)),
                self.QtWidgets.QWidget,
            )
            self.application = self.QtWidgets.QApplication.instance()
            self._activate()
            assert int(self.views["left"].widget()) != int(
                self.views["right"].widget()
            )
            self.post_counts = dict.fromkeys(self.panels, 0)
            for label, panel in self.panels.items():
                self.callbacks.append(
                    self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                        panel,
                        lambda *args, label=label: self._post_render(label),
                    )
                )
            self.blank = {
                panel: self._capture(panel, "blank", allow_blank=True)
                for panel in self.panels
            }
            self.result["highlight_environment"] = {
                "guard": self._guard(),
                "panels": self.panels,
                "blank": self.blank,
            }

        def _post_render(self, panel):
            self.post_counts[panel] += 1

        def _read_frame(self, panel, label):
            view = self.views[panel]
            before = self.post_counts[panel]
            # アクティブパネルを変えず、対象ビューポートだけを描画する。
            view.refresh(False, True)
            assert self.post_counts[panel] > before, (panel, label)
            image = self.om.MImage()
            view.readColorBuffer(image, True)
            width, height = image.getSize()
            assert width > 0 and height > 0, (panel, label)
            pixels = ctypes.string_at(image.pixels(), width * height * 4)
            rgb = bytearray(width * height * 3)
            for channel in range(3):
                rgb[channel::3] = pixels[channel::4]
            return (
                image,
                width,
                height,
                pixels,
                hashlib.sha256(rgb).hexdigest(),
            )

        def _process_ui_events(self):
            self.utils.processIdleEvents()
            self.application.processEvents()

        def _capture(self, panel, label, allow_blank=False, settle=True):
            before = self.post_counts[panel]
            first = self._read_frame(panel, label)
            if settle:
                # 連続実行した属性編集や選択通知を、通常の GUI の idle と同じように処理する。
                self._process_ui_events()
                frame = self._read_frame(panel, label)
            else:
                frame = first
            image, width, height, pixels, rgb_sha256 = frame
            non_background = sum(
                pixels[offset : offset + 3] != pixels[:3]
                for offset in range(0, len(pixels), 4)
            )
            if not allow_blank:
                assert non_background > 20, (panel, label, non_background)
            path = self.output / f"{label}_{panel}.png"
            image.writeToFile(str(path), "png")
            record = {
                "path": str(path),
                "size": [width, height],
                "rgb_sha256": rgb_sha256,
                "first_rgb_sha256": first[4],
                "settled_after_ui_events": settle,
                "foreground_pixels": non_background,
                "draws": self.post_counts[panel] - before,
                "highlight": bool(
                    self.cmds.modelEditor(
                        self.panels[panel],
                        query=True,
                        selectionHiliteDisplay=True,
                    )
                ),
                "selection": self.cmds.ls(selection=True, long=True) or [],
            }
            if not allow_blank:
                assert record["size"] == self.blank[panel]["size"], (
                    panel,
                    label,
                )
                assert (
                    record["rgb_sha256"] != self.blank[panel]["rgb_sha256"]
                ), (
                    panel,
                    label,
                )
            return record

        def _highlight(self, panel, enabled):
            self.cmds.modelEditor(
                self.panels[panel], edit=True, selectionHiliteDisplay=enabled
            )

        def _color(self, node, color, *, layer=False):
            cmds = self.cmds
            is_rgb = isinstance(color, tuple)
            cmds.setAttr(node + ".overrideRGBColors", is_rgb)
            if is_rgb:
                cmds.setAttr(node + ".overrideColorRGB", *color)
            else:
                cmds.setAttr(
                    node + (".color" if layer else ".overrideColor"), color
                )
            if not layer:
                cmds.setAttr(node + ".overrideEnabled", True)

        @staticmethod
        def _same(first, second):
            return first["rgb_sha256"] == second["rgb_sha256"]

        def _record(self, node_type, case, captures, checks):
            self.result["highlight_cases"].append(
                {
                    "node_type": node_type,
                    "case": case,
                    "captures": captures,
                    "checks": checks,
                    "passed": all(checks.values()),
                }
            )
            base._write(self.output / "results.json", self.result)

        def _single_panel(
            self, node_type, case, target, *, same=None, differs=None
        ):
            cmds = self.cmds
            label = f"{node_type}_{case}"
            cmds.select(clear=True)
            self._highlight("left", True)
            unselected = self._capture("left", label + "_unselected")
            cmds.select(target, replace=True)
            on = self._capture("left", label + "_on")
            self._highlight("left", False)
            off = self._capture("left", label + "_off")
            self._highlight("left", True)
            restored = self._capture("left", label + "_restored")
            checks = {
                "active_selection": all(
                    view["selection"] == [target]
                    for view in (on, off, restored)
                ),
                "panel_flags": (
                    unselected["highlight"]
                    and on["highlight"]
                    and not off["highlight"]
                    and restored["highlight"]
                ),
                "on_shows_selection_color": not self._same(on, unselected),
                "off_matches_unselected": self._same(off, unselected),
                "on_restores_selection_color": self._same(restored, on),
            }
            if same is not None:
                checks["matches_reference_color"] = self._same(
                    unselected, same
                )
            if differs is not None:
                checks["override_changes_color"] = not self._same(
                    unselected, differs
                )
            self._record(
                node_type,
                case,
                {
                    "unselected": unselected,
                    "on": on,
                    "off": off,
                    "restored": restored,
                },
                checks,
            )
            return unselected

        def _edit_while_selected(self, node_type, parent, shape, previous):
            cmds = self.cmds
            label = f"{node_type}_edit_while_selected"
            cmds.select(parent, replace=True)
            self._highlight("left", False)
            self._capture("left", label + "_before")
            self._color(shape, _EDITED_RGB)
            edited = self._capture("left", label + "_edited")
            cmds.select(clear=True)
            reference = self._capture("left", label + "_unselected")
            self._record(
                node_type,
                "edit_while_selected",
                {"edited": edited, "unselected": reference},
                {
                    "changes_unselected_color": not self._same(
                        reference, previous
                    ),
                    "active_selection": edited["selection"] == [parent],
                    "highlight_stays_off": not edited["highlight"]
                    and not reference["highlight"],
                    "edited_matches_unselected": self._same(edited, reference),
                },
            )

        def _two_panels(
            self, node_type, target, case="two_panels", checks_extra=None
        ):
            cmds = self.cmds
            label = f"{node_type}_{case}"
            cmds.select(clear=True)
            for panel in self.panels:
                self._highlight(panel, True)
            dormant = {
                panel: self._capture(panel, label + "_dormant")
                for panel in self.panels
            }
            cmds.select(target, replace=True)
            highlighted = {
                panel: self._capture(panel, label + "_highlighted")
                for panel in self.panels
            }
            for off_panel, on_panel in (("left", "right"), ("right", "left")):
                self._highlight(off_panel, False)
                self._highlight(on_panel, True)
                self._process_ui_events()
                captures = {
                    "dormant": dormant[off_panel],
                    "highlighted": highlighted[on_panel],
                }
                checks = {
                    "on_shows_selection_color": not self._same(
                        highlighted[on_panel], dormant[on_panel]
                    ),
                }
                if checks_extra:
                    checks.update(checks_extra)
                for repeat in (1, 2):
                    for panel, expected in (
                        (off_panel, dormant[off_panel]),
                        (on_panel, highlighted[on_panel]),
                    ):
                        key = f"{panel}_{repeat}"
                        image = self._capture(
                            panel,
                            f"{label}_{off_panel}_off_{key}",
                            settle=False,
                        )
                        captures[key] = image
                        checks[key] = (
                            image["selection"] == [target]
                            and image["highlight"] == (panel == on_panel)
                            and self._same(image, expected)
                        )
                self._record(
                    node_type, f"{case}_{off_panel}_off", captures, checks
                )

        def _group_colors(self):
            cmds = self.cmds
            node_type = "bdCtrlShpL_Cube"
            group = cmds.createNode("transform", name="highlightColorGroup")
            group = cmds.ls(group, long=True)[0]
            shapes = []
            for n in range(36):
                parent = cmds.createNode("transform", parent=group)
                shape = cmds.createNode(node_type, parent=parent)
                cmds.setAttr(
                    parent + ".translate",
                    (n % 6 - 2.5) * 0.31,
                    (n // 6 - 2.5) * 0.31,
                    0,
                )
                cmds.setAttr(parent + ".scale", 0.19, 0.19, 0.19)
                self._color(shape, _RGB)
                shapes.append(shape)
            cmds.select(clear=True)
            self._highlight("left", True)
            one = self._capture("left", "group_one_dormant_color")
            for shape in shapes[1::3]:
                self._color(shape, _EDITED_RGB)
            two = self._capture("left", "group_two_dormant_colors")
            for shape in shapes[2::3]:
                self._color(shape, 13)
            three = self._capture("left", "group_three_dormant_colors")
            self._two_panels(
                node_type,
                group,
                case="group_mixed_colors",
                checks_extra={
                    "second_dormant_color_visible": not self._same(one, two),
                    "third_dormant_color_visible": not self._same(two, three),
                },
            )

        def run(self):
            cmds = self.cmds
            self.result["highlight_cases"] = []
            self._prepare_scene()
            for node_type, (parent, shape) in self.shapes.items():
                cmds.setAttr(shape + ".visibility", True)
                default = self._single_panel(node_type, "default", parent)
                self._color(shape, _RGB)
                cmds.setAttr(shape + ".overrideEnabled", False)
                self._single_panel(
                    node_type, "disabled_shape_override", parent, same=default
                )
                self._color(shape, _RGB)
                shape_rgb = self._single_panel(
                    node_type, "shape_rgb", shape, differs=default
                )
                self._edit_while_selected(node_type, parent, shape, shape_rgb)
                self._color(shape, 13)
                self._single_panel(
                    node_type, "shape_index", parent, differs=default
                )
                cmds.setAttr(shape + ".overrideEnabled", False)
                self._color(parent, _RGB)
                self._single_panel(
                    node_type, "parent_rgb", parent, same=shape_rgb
                )
                self._color(parent, 13)
                self._single_panel(
                    node_type, "parent_index", parent, differs=default
                )
                cmds.setAttr(parent + ".overrideEnabled", False)
                layer = cmds.createDisplayLayer(empty=True)
                try:
                    cmds.editDisplayLayerMembers(layer, parent, noRecurse=True)
                    self._color(layer, _RGB, layer=True)
                    self._single_panel(
                        node_type, "display_layer_rgb", parent, same=shape_rgb
                    )
                    self._color(layer, 13, layer=True)
                    self._single_panel(
                        node_type,
                        "display_layer_index",
                        parent,
                        differs=default,
                    )
                    self._two_panels(node_type, parent)
                finally:
                    cmds.delete(layer)
                cmds.select(clear=True)
                cmds.setAttr(shape + ".visibility", False)

            self._group_colors()
            failed = [
                (
                    row["node_type"],
                    row["case"],
                    [k for k, ok in row["checks"].items() if not ok],
                )
                for row in self.result["highlight_cases"]
                if not row["passed"]
            ]
            assert not failed, failed
            self.result["status"] = "passed"

    base.CubeBenchmark = HighlightProbe
    QtCore.QTimer.singleShot(10000, base.main)


if __name__ == "__main__":
    main()
