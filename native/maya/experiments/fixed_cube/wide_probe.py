"""標準 Cube 2型の Wide の輪郭と選択を Maya のビューポートで検証する。"""

from __future__ import annotations

import ctypes
import faulthandler
import importlib.util
import json
import math
import os
from pathlib import Path


def main():
    """`launch.ps1 -Counts 3 -BenchmarkScript` で指定する機能検証。"""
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
    spec = importlib.util.spec_from_file_location("wide_benchmark", archive)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.__file__ = __file__

    class WideProbe(base.CubeBenchmark):
        def _new_shape(self, parent, mode):
            index = len(self.shapes)
            if index == 0:
                return super()._new_shape(parent, "controller")
            if index == 1:
                return super()._new_shape(parent, "geometry")
            shape = self.cmds.createNode(
                "bdCtrlShpL_DeformableCube", parent=parent
            )
            self.cmds.setAttr(f"{shape}.overrideEnabled", True)
            self.cmds.setAttr(f"{shape}.overrideRGBColors", True)
            self.cmds.setAttr(f"{shape}.overrideColorRGB", 0.8, 0.8, 0.8)
            return self.cmds.ls(shape, long=True)[0]

        def _camera(self, azimuth, elevation):
            a, e = map(math.radians, (azimuth, elevation))
            self.cmds.setAttr(
                f"{self.camera}.translate",
                self.distance * math.sin(a) * math.cos(e),
                self.distance * math.sin(e),
                self.distance * math.cos(a) * math.cos(e),
            )
            self.cmds.setAttr(f"{self.camera}.rotate", -elevation, azimuth, 0)

        def _render(self, label, index):
            for j, shape in enumerate(self.shapes):
                self.cmds.setAttr(f"{shape}.visibility", j == index)
            self._refresh()
            image = self.om.MImage()
            self.view.readColorBuffer(image, True)
            width, height = image.getSize()
            pixels = ctypes.string_at(image.pixels(), width * height * 4)
            mask = {
                i // 4
                for i in range(0, len(pixels), 4)
                if pixels[i : i + 3] != pixels[:3]
            }
            assert len(mask) >= 20, (label, index)
            image.writeToFile(str(self.output / f"{label}_{index}.png"), "png")
            return mask

        def _compare(self, first, second):
            width = self.view.portWidth()
            offsets = tuple(
                row * width + col for row in (-1, 0, 1) for col in (-1, 0, 1)
            )
            return sum(
                all(i + offset not in other for offset in offsets)
                for mask, other in ((first, second), (second, first))
                for i in mask - other
            )

        def _samples(self, label, mask, samples):
            for point, expected in samples:
                x, y, visible = self.view.worldToView(self.om.MPoint(*point))
                assert visible, (label, point)
                present = any(
                    (y + dy) * self.view.portWidth() + x + dx in mask
                    for dx in range(-2, 3)
                    for dy in range(-2, 3)
                )
                assert present == expected, (
                    label,
                    point,
                    x,
                    y,
                    present,
                    expected,
                )

        def _pick(self, shape_index, point):
            self.cmds.setFocus(self.panel)
            self.cmds.select(clear=True)
            self._refresh()
            x, y, visible = self.view.worldToView(self.om.MPoint(*point))
            assert visible
            self.om.MGlobal.selectFromScreen(
                x - 2,
                y - 2,
                x + 2,
                y + 2,
                self.om.MGlobal.kReplaceList,
                self.om.MGlobal.kWireframeSelectMethod,
            )
            selected = self.cmds.ls(selection=True, long=True) or []
            self.cmds.select(clear=True)
            return (
                self.shapes[shape_index] in selected
                or self.transforms[shape_index] in selected
            )

        def run(self):
            faulthandler.cancel_dump_traceback_later()
            self._scene(3, "wide")
            for parent in self.transforms:
                self.cmds.setAttr(f"{parent}.translate", 0, 0, 0)
            self.cmds.setAttr(
                self.view.getCamera().fullPathName() + ".orthographicWidth",
                3.5,
            )
            self._camera(0, 0)
            defaults = dict(
                sasw=False,
                swd=True,
                sww=0.2,
                spt=False,
                spsh=6,
                spo=0,
                spls=2,
                spws=3,
                sphs=12,
                sfn=False,
                sfnt=0,
                sgl=False,
                sol=False,
                sbsp1p=0.5,
                sbsp1m=0.5,
                sbsp2p=0.5,
                sbsp2m=0.5,
                sbsp3p=0.5,
                sbsp3m=0.5,
                sbsp1ps2=1,
                sbsp1ps3=1,
                sbsp2ps1=1,
                sbsp3ps1=1,
                stx=0,
            )
            inner = (0.4, 0, 0.5)
            outer = (0.5, 0, 0.5)
            front = (0, 0)
            oblique = (55, 21)
            thin = dict(
                sww=0.5,
                sbsp1p=0.7,
                sbsp1m=0.7,
                sbsp2p=0.2,
                sbsp2m=0.2,
                sbsp3p=0.6,
                sbsp3m=0.6,
            )
            warp = dict(sbsp1ps2=1.6, sbsp2ps1=0.7)
            combined = dict(
                spt=True, sfn=True, sgl=True, sol=True, stx=0.35, **warp
            )
            twisted = dict(
                sbsp1p=0.7,
                sbsp2p=0.8,
                sbsp3p=0.55,
                sbsp1ps3=0.55,
                sbsp3ps1=1.25,
                **warp,
            )
            swapped_fin_tip = (0.85, -0.5, 0)
            cases = (
                (
                    "off",
                    dict(swd=False),
                    front,
                    ((outer, True), (inner, False)),
                    True,
                ),
                (
                    "zero",
                    dict(sww=0),
                    front,
                    ((outer, True), (inner, False)),
                    True,
                ),
                (
                    "default_width",
                    dict(sww=0.05),
                    front,
                    ((outer, True), ((0.475, 0, 0.5), True)),
                    True,
                ),
                (
                    "inner",
                    {},
                    front,
                    (
                        (outer, True),
                        (inner, True),
                        ((0.45, 0, 0.5), False),
                        ((0, 0, 0.5), False),
                    ),
                    True,
                ),
                (
                    "covered",
                    dict(sww=2),
                    front,
                    ((outer, True), (inner, False)),
                    True,
                ),
                ("thin_front", thin, front, (((0.45, 0, 0.6), False),), True),
                ("thin_top", thin, (0, 90), (((0.45, 0.2, 0), True),), True),
                ("warp", warp, oblique, (), True),
                ("before_part", {}, oblique, (((0.5, 0.4, 0), True),), True),
                (
                    "clipped_part",
                    dict(spt=True),
                    oblique,
                    (
                        ((0.5, 0.4, 0), False),
                        ((0.5, 0.4, 0.31), True),
                        ((0.6, 0.6, 0), True),
                    ),
                    False,
                ),
                ("restored", {}, oblique, (((0.5, 0.4, 0), True),), True),
                ("combined", combined, oblique, (), False),
                ("before_swap", twisted, oblique, (), True),
                (
                    "swap_twisted_wide",
                    dict(twisted, sasw=True),
                    oblique,
                    (),
                    True,
                ),
                (
                    "swap_clipped_part",
                    dict(sasw=True, spt=True),
                    (146, 50),
                    (
                        ((0.4, 0.5, 0), False),
                        ((0.4, 0.5, -0.31), True),
                        ((0.6, 0.6, 0), True),
                    ),
                    False,
                ),
                (
                    "swap_arrow3d",
                    dict(
                        sasw=True,
                        swd=False,
                        spt=True,
                        spsh=1,
                        spo=0.16,
                        sphs=1.5,
                    ),
                    oblique,
                    (),
                    True,
                ),
                (
                    "swap_tapered_fin",
                    dict(sasw=True, swd=False, sfn=True, sfnt=1),
                    oblique,
                    ((swapped_fin_tip, True), ((-0.5, 0.85, 0), False)),
                    True,
                ),
                (
                    "swap_twisted_combined",
                    dict(
                        twisted,
                        sasw=True,
                        spt=True,
                        sfn=True,
                        sfnt=1,
                        sgl=True,
                        sol=True,
                    ),
                    oblique,
                    (),
                    False,
                ),
                ("swap_restored", twisted, oblique, (), True),
                ("matrix", combined, oblique, (), False),
                (
                    "swap_matrix",
                    dict(combined, **twisted, sasw=True),
                    oblique,
                    (),
                    False,
                ),
            )
            cases_result = self.result["wide_cases"] = []
            first_masks = {}
            for (
                label,
                settings,
                direction,
                samples,
                compare_controller,
            ) in cases:
                self._camera(*direction)
                for shape in self.shapes:
                    for name, value in (defaults | settings).items():
                        self.cmds.setAttr(f"{shape}.{name}", value)
                if label in ("matrix", "swap_matrix"):
                    matrix = (
                        -1.1,
                        0.2,
                        0,
                        0,
                        0.1,
                        0.8,
                        0.1,
                        0,
                        0,
                        -0.2,
                        1.05,
                        0,
                        0.2,
                        -0.1,
                        0.15,
                        1,
                    )
                    self.cmds.xform(
                        self.transforms[1], matrix=matrix, worldSpace=True
                    )
                    self.cmds.setAttr(
                        f"{self.shapes[2]}.sdm", *matrix, type="matrix"
                    )
                masks = {
                    i: self._render(label, i)
                    for i in ((0, 1, 2) if compare_controller else (1, 2))
                }
                row = dict(
                    case=label,
                    fixed_deform_unmatched=self._compare(masks[1], masks[2]),
                    fixed_deform_exact=masks[1] == masks[2],
                )
                if compare_controller:
                    row["controller_unmatched"] = self._compare(
                        masks[0], masks[1]
                    )
                if label in ("off", "before_part", "before_swap"):
                    first_masks[label] = masks[1]
                if label in ("zero", "restored"):
                    row["restored_exact"] = (
                        masks[1]
                        == first_masks[
                            "off" if label == "zero" else "before_part"
                        ]
                    )
                if label == "swap_twisted_wide":
                    row["changed_wide_lines"] = (
                        masks[1] != first_masks["before_swap"]
                    )
                    assert row["changed_wide_lines"], row
                if label == "swap_restored":
                    row["restored_exact"] = (
                        masks[1] == first_masks["before_swap"]
                    )
                cases_result.append(row)
                base._write(self.output / "results.json", self.result)
                assert (
                    row["fixed_deform_unmatched"]
                    == row.get("controller_unmatched", 0)
                    == 0
                ), row
                assert row.get("restored_exact", True), row
                self._samples(label, masks[1], samples)
                self._samples(label, masks[2], samples)
                if label == "inner":
                    for i in (1, 2):
                        self._render("select", i)
                        assert self._pick(i, inner), (label, i, inner)
                        assert not self._pick(i, (0, 0, 0.5)), (
                            label,
                            i,
                            "hole",
                        )
                if label == "swap_tapered_fin":
                    for i in (1, 2):
                        self._render("select_swapped_fin", i)
                        assert self._pick(i, swapped_fin_tip), (label, i)
            self.result["status"] = "passed"

    base.CubeBenchmark = WideProbe
    QtCore.QTimer.singleShot(10000, base.main)


if __name__ == "__main__":
    main()
