"""標準 Cube 2種の透明度を VP2 の実画素、クリック、キャッシュ復元で確認する。"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path


def make_probe(wire_probe, base):
    """線幅検証と同じカメラ・クリック・再生手順を使う。"""
    import numpy as np

    base.__file__ = __file__

    class TransparencyProbe(wire_probe):
        # 投影が一致する表裏の辺を分離し、右端の縦線1本の色を観測する。
        edge_x = (math.cos(math.pi / 6) + math.sin(math.pi / 6)) / 2

        def _edge(self, rgb, x=None, view=None):
            px, py = self._point(self.edge_x if x is None else x, 0.13, view)
            band = rgb[py, px - 8 : px + 9].astype(int)
            bg = band[0]
            return band[np.argmax(np.max(np.abs(band - bg), axis=1))], bg

        def _color(self, view=None, x=None):
            return self._edge(self._image(view), x, view)[0]

        def _static_alpha(self):
            c = self.cmds
            bounds = c.exactWorldBoundingBox(self.shapes[0])
            result = self.report["ramp"] = {}
            for background in (0.55, 0.05):
                c.displayRGBColor("background", *[background] * 3)
                for width in (1, 6):
                    c.setAttr(self.width, width)
                    key = f"background_{background}_width_{width}"
                    colors = result[key] = {}
                    for t in (0, 0.25, 0.5, 0.75, 1, 0):
                        c.setAttr(self.plug, t)
                        color, bg = self._edge(self._image())
                        if str(t) in colors:
                            assert colors[str(t)] == color.tolist()
                        colors[str(t)] = color.tolist()
                        assert (
                            c.exactWorldBoundingBox(self.shapes[0]) == bounds
                        )
                    assert np.allclose(colors["1"], bg, atol=1), (key, colors)
                    contrasts = [
                        np.linalg.norm(np.asarray(colors[str(t)]) - bg)
                        for t in (0, 0.25, 0.5, 0.75, 1)
                    ]
                    assert np.all(np.diff(contrasts) < -3), (key, colors)
                    if width == 6:
                        thin = result[f"background_{background}_width_1"]
                        assert all(
                            np.allclose(color, thin[t], atol=2)
                            for t, color in colors.items()
                        ), (thin, colors)
                    if self.node_type != "bdControllerShape":
                        # 移植元の 6 px は孤立した辺の内側を複数画素で覆う。細線も同じ合成色になることを確認する。
                        reference = self.result["transparency"][
                            "bdControllerShape"
                        ]["ramp"][f"background_{background}_width_6"]
                        assert all(
                            np.allclose(color, reference[t], atol=2)
                            for t, color in colors.items()
                        ), (key, reference, colors)
                    self.chroma_cutoff = (
                        np.ptp(colors["0"]) + np.ptp(colors["0.5"])
                    ) / 2

        def _clicks_and_depth(self):
            c = self.cmds
            c.selectMode(object=True)
            c.selectType(allObjects=True)
            rows = self.report["clicks"] = []
            for behind in (False, True):
                c.setAttr(self.plate + ".visibility", behind)
                c.setAttr(self.plate + ".translateZ", -3)
                for t in (0, 0.5, 1, 0.5, 0):
                    c.setAttr(self.plug, t)
                    picked = self._click(self.edge_x, 0.13)
                    rows.append([behind, t, picked])
                    expected = (
                        "cube" if t < 1 else "mesh" if behind else "empty"
                    )
                    assert picked == expected, rows
            c.select(clear=True)
            c.setAttr(self.plate + ".translateZ", 3)
            parent = self.transforms[0]
            for width in (1, 6):
                c.setAttr(self.width, width)
                row = self.report.setdefault("depth", {})[str(width)] = {}
                for t in (0, 0.5, 1):
                    c.setAttr(self.plug, t)
                    colors = row[str(t)] = {}
                    for label, z, on in (
                        ("front", 6, False),
                        ("hidden", 0, False),
                        ("top_behind", 0, True),
                        ("top_front", 6, True),
                    ):
                        c.setAttr(parent + ".translateZ", z)
                        c.setAttr(self.shapes[0] + ".shapeDrawOnTop", on)
                        color, bg = self._edge(self._image())
                        colors[label] = color.tolist()
                    assert np.allclose(colors["hidden"], bg, atol=2), colors
                    assert np.allclose(
                        colors["top_behind"], colors["top_front"], atol=3
                    ), colors
                    assert np.allclose(
                        colors["top_behind"], colors["front"], atol=3
                    ), colors
                    if t == 1:
                        assert all(
                            np.allclose(v, bg, atol=2) for v in colors.values()
                        ), colors
                # drawLast と通常の透明描画はパスが異なる。各パス内で半透明の線が背景と不透明の間に入るか調べる。
                for label in ("front", "top_behind", "top_front"):
                    contrast = [
                        np.linalg.norm(np.asarray(row[t][label]) - bg)
                        for t in ("0", "0.5", "1")
                    ]
                    assert np.all(np.diff(contrast) < -5), (label, row)
            c.setAttr(parent + ".translateZ", 0)
            c.setAttr(self.shapes[0] + ".shapeDrawOnTop", False)
            c.setAttr(self.plate + ".visibility", False)

        def _accessory_alpha(self):
            c = self.cmds
            shape = self.shapes[0]
            rows = self.report["accessories"] = {}
            c.setAttr(self.width, 4)
            c.setAttr(shape + ".shapeTranslateX", 0.8)
            c.setAttr(shape + ".shapeWideWidth", 0.12)
            c.setAttr(shape + ".shapeRotateX", 17)
            c.setAttr(shape + ".shapeRotateZ", 9)
            try:
                for name in (
                    "shapeGuideLine",
                    "shapeFin",
                    "shapePart",
                    "shapeWide",
                    "shapeOffsetLine",
                ):
                    c.setAttr(self.plug, 0)
                    body = self._image().astype(int)
                    c.setAttr(shape + "." + name, True)
                    opaque = self._image().astype(int)
                    c.setAttr(self.plug, 0.5)
                    half = self._image().astype(int)
                    c.setAttr(self.plug, 1)
                    hidden = self._image().astype(int)
                    c.setAttr(shape + "." + name, False)
                    # 付属線だけが現れた画素を拾い、元の本体との交点を除く。
                    mask = (np.ptp(opaque, axis=2) > 45) & (
                        np.ptp(body, axis=2) < 3
                    )
                    row = rows[name] = dict(count=int(mask.sum()))
                    assert row["count"] > 8, (name, row)
                    full = np.linalg.norm((opaque - body)[mask], axis=1)
                    part = np.linalg.norm((half - body)[mask], axis=1)
                    row["median_relative_contrast"] = float(
                        np.median(part / full)
                    )
                    assert 0.05 < row["median_relative_contrast"] < 0.96, (
                        name,
                        row,
                    )
                    assert np.all(np.ptp(hidden, axis=2) <= 2), name
            finally:
                c.setAttr(shape + ".shapeTranslateX", 0)
                c.setAttr(shape + ".shapeRotateX", 0)
                c.setAttr(shape + ".shapeRotateZ", 0)

        def _instances(self):
            c = self.cmds
            parent = self.transforms[0]
            other = c.duplicate(parent, returnRootsOnly=True)[0]
            shape = c.listRelatives(other, shapes=True, fullPath=True)[0]
            rows = self.report["instances"] = {}
            try:
                c.setAttr(parent + ".translateX", -0.9)
                c.setAttr(other + ".translateX", 0.9)
                c.select(clear=True)
                for color in ("same", "different"):
                    if color == "different":
                        c.setAttr(shape + ".overrideColorRGB", 0.1, 0.65, 0.18)
                    for left, right in (
                        (0, 0),
                        (0.5, 0.5),
                        (1, 1),
                        (0, 0.5),
                        (1, 0.5),
                        (0.5, 0),
                    ):
                        c.setAttr(self.plug, left)
                        c.setAttr(shape + ".shapeTransparency", right)
                        rgb = self._image()
                        key = f"{color}_{left}_{right}"
                        row = rows[key] = [
                            self._edge(rgb, self.edge_x + dx)[0].tolist()
                            for dx in (-0.9, 0.9)
                        ]
                        if left != right:
                            assert row == [
                                rows[f"{color}_{left}_{left}"][0],
                                rows[f"{color}_{right}_{right}"][1],
                            ], (key, row)
                    assert (
                        rows[color + "_0_0"][0] == rows[color + "_0_0"][1]
                    ) == (color == "same")
            finally:
                c.delete(other)
                c.setAttr(parent + ".translateX", 0)

        def _panels(self):
            c = self.cmds
            window = c.window(
                title="Cube transparency", widthHeight=(370, 330)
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
            )
            c.showWindow(window)
            views = (
                self.view,
                self.omui.M3dView.getM3dViewFromModelPanel(panel),
            )
            rows = self.report["panels"] = {}
            try:
                self._activate()
                for width in (1, 6):
                    c.setAttr(self.width, width)
                    c.setAttr(self.plug, 0.5)
                    c.select(clear=True)
                    dormant = [self._color(v).tolist() for v in views]
                    c.select(self.transforms[0], replace=True)
                    for flags in (
                        (True, True),
                        (False, False),
                        (True, False),
                        (False, True),
                    ):
                        for name, flag in zip((self.panel, panel), flags):
                            c.modelEditor(
                                name, edit=True, selectionHiliteDisplay=flag
                            )
                        key = f"{width}_{int(flags[0])}{int(flags[1])}"
                        colors = rows[key] = [
                            self._color(v).tolist() for v in views
                        ]
                        if all(flags):
                            assert all(
                                a != b for a, b in zip(colors, dormant)
                            ), (key, colors, dormant)
                        else:
                            # 同じ半透明線を1項目で描いた色と照合し、ハイライトの二重合成を検出する。
                            for i, flag in enumerate(flags):
                                ref = (
                                    rows[f"{width}_11"][i]
                                    if flag
                                    else dormant[i]
                                )
                                assert np.allclose(colors[i], ref, atol=2), (
                                    key,
                                    colors,
                                    ref,
                                    i,
                                )
            finally:
                c.select(clear=True)
                c.deleteUI(window, window=True)
                c.modelEditor(
                    self.panel, edit=True, selectionHiliteDisplay=True
                )
                self._activate()

        def _animation_samples(self):
            return dict(
                enumerate(
                    (
                        (0, -0.25),
                        (0, -0.25),
                        (0.5, -0.25),
                        (0.5, 0.25),
                        (1, 0.25),
                        (0.5, 0.25),
                        (0.5, 0.25),
                        (0, 0.25),
                    ),
                    start=1,
                )
            )

        def _animation_reference(self, rgb, value, pos):
            color, bg = self._edge(rgb, self.edge_x + pos)
            if value == 1:
                assert np.allclose(color, bg, atol=1)
            else:
                assert np.max(np.abs(color - bg)) > 20

        def _animation_digest(self, rgb):
            chroma = np.ptp(rgb, axis=2)
            digest = hashlib.sha256((chroma > 20).tobytes())
            digest.update((chroma > self.chroma_cutoff).tobytes())
            return digest.hexdigest()

        def run(self):
            c = self.cmds
            reports = self.result["transparency"] = {}
            for self.node_type in (
                "bdControllerShape",
                "bdCtrlShpL_Cube",
                "bdCtrlShpL_DeformableCube",
            ):
                self.report = reports[self.node_type] = {}
                self._scene(1, self.node_type)
                shape = self.shapes[0]
                legacy = self.node_type == "bdControllerShape"
                self.plug = shape + (
                    ".shapeLineTransparency"
                    if legacy
                    else ".shapeTransparency"
                )
                self.width = shape + (
                    ".shapeLineWidth" if legacy else ".shapeDrawLineWidth"
                )
                assert c.getAttr(self.plug) == 0
                c.setAttr(shape + ".shapeRotateY", 30)
                c.setAttr(shape + ".overrideEnabled", True)
                c.setAttr(shape + ".overrideRGBColors", True)
                c.setAttr(shape + ".overrideColorRGB", 0.88, 0.13, 0.07)
                c.select(clear=True)
                self.report["checking"] = "_static_alpha"
                self._static_alpha()
                del self.report["checking"]
                base._write(self.output / "results.json", self.result)
                if legacy:
                    continue
                plate = c.polyCube(
                    width=4, height=3, depth=0.1, constructionHistory=False
                )[0]
                self.plate = c.ls(plate, long=True)[0]
                c.setAttr(self.plate + ".visibility", False)
                c.modelEditor(self.panel, edit=True, polymeshes=True)
                c.select(clear=True)
                for check in (
                    self._clicks_and_depth,
                    self._accessory_alpha,
                    self._instances,
                    self._panels,
                    self._animated,
                ):
                    self.report["checking"] = check.__name__
                    check()
                    base._write(self.output / "results.json", self.result)
                del self.report["checking"]
            self.result["status"] = "passed"

    return TransparencyProbe


def main():
    """線幅プローブと同じ Maya GUI を起動元にして検証する。"""
    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text("utf-8")
    )
    source = (
        Path(config["repository_directory"])
        / "native/maya/experiments/fixed_cube/line_width_probe.py"
    )
    archive = Path(config["output_directory"]) / "support_line_width_probe.py"
    archive.write_bytes(source.read_bytes())
    spec = importlib.util.spec_from_file_location("line_width_probe", archive)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main(make_probe)


if __name__ == "__main__":
    main()
