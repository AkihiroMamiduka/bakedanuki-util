"""標準 Cube 2型の Arrow3D の付け根をビューポートで検証する。"""

from __future__ import annotations

import ctypes
import faulthandler
import importlib.util
import json
import math
import os
from pathlib import Path


def main():
    """`launch.ps1 -Counts 2 -BenchmarkScript` で指定する。"""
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
        "arrow_part_benchmark", archive
    )
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.__file__ = __file__

    class ArrowPartProbe(base.CubeBenchmark):
        def _new_shape(self, parent, mode):
            if not self.shapes:
                return super()._new_shape(parent, mode)
            c = self.cmds
            shape = c.createNode("bdCtrlShpL_DeformableCube", parent=parent)
            c.setAttr(f"{shape}.overrideEnabled", True)
            c.setAttr(f"{shape}.overrideRGBColors", True)
            c.setAttr(f"{shape}.overrideColorRGB", 0.8, 0.8, 0.8)
            return c.ls(shape, long=True)[0]

        def _camera(self, elevated):
            """根元が本体の稜線と画面上で重ならない角度に向ける。"""
            self._orbit(32)
            if elevated:
                azimuth, elevation = map(math.radians, (32, 20))
                self.cmds.setAttr(
                    f"{self.camera}.translate",
                    self.distance * math.sin(azimuth) * math.cos(elevation),
                    self.distance * math.sin(elevation),
                    self.distance * math.cos(azimuth) * math.cos(elevation),
                )
                self.cmds.setAttr(f"{self.camera}.rotate", -20, 32, 0)

        def _pixels(self, image_name=None):
            """表示中のパネルを更新して RGBA バッファを得る。"""
            self._refresh()
            image = self.om.MImage()
            self.view.readColorBuffer(image, True)
            width, height = image.getSize()
            assert (width, height) == (
                self.view.portWidth(),
                self.view.portHeight(),
            )
            if image_name:
                image.writeToFile(str(self.output / image_name), "png")
            return ctypes.string_at(image.pixels(), width * height * 4)

        def _drawn_at(self, background, pixels, point):
            """投影点の周囲に Cube 単体との差があるか調べる。"""
            x, y, visible = self.view.worldToView(self.om.MPoint(*point))
            width, height = self.view.portWidth(), self.view.portHeight()
            assert (
                visible and 2 <= x < width - 2 and 2 <= y < height - 2
            ), point
            for row in range(y - 2, y + 3):
                for column in range(x - 2, x + 3):
                    index = (row * width + column) * 4
                    if (
                        pixels[index : index + 3]
                        != background[index : index + 3]
                    ):
                        return True
            return False

        def run(self):
            """両タイプの根元と斜線を確認し、高さゼロ時の輪郭を比較する。"""
            faulthandler.cancel_dump_traceback_later()
            self._scene(2, "arrow_part")
            c = self.cmds
            for parent in self.transforms:
                c.setAttr(f"{parent}.translate", 0, 0, 0)
            c.setAttr(
                self.view.getCamera().fullPathName() + ".orthographicWidth",
                1.7,
            )
            checks = self.result["arrow_part_cases"] = []
            for shape in self.shapes:
                for other in self.shapes:
                    c.setAttr(f"{other}.visibility", other == shape)
                for name, offset, height_scale, expected in (
                    ("contact", 0, 1, True),
                    ("outside", 0.01, 1, True),
                    ("inside", -0.01, 1, False),
                    ("negative_height", 0, -1, True),
                    ("surface_to_outside", 0, 10, True),
                    ("face_scale", 0, 1, True),
                    ("face_scale_inside", -0.01, 1, False),
                    ("signed_axes", 0, 1, True),
                    ("axis_swap", 0, 1, True),
                    ("zero_length", 0, 1, True),
                ):
                    elevated = name in ("signed_axes", "axis_swap")
                    self._camera(elevated)
                    c.setAttr(
                        f"{shape}.axis1", 2 if name == "signed_axes" else 0
                    )
                    c.setAttr(
                        f"{shape}.axis2", 1 if name == "signed_axes" else 2
                    )
                    c.setAttr(f"{shape}.axisSwap", name == "axis_swap")
                    c.setAttr(
                        f"{shape}.scale1P2",
                        1.3 if name.startswith("face_scale") else 1,
                    )
                    c.setAttr(f"{shape}.part", False)
                    image_prefix = f"{c.nodeType(shape)}_{name}"
                    background = self._pixels(
                        f"{image_prefix}_body.png" if elevated else None
                    )
                    c.setAttr(f"{shape}.partShape", 1)
                    c.setAttr(f"{shape}.partOffset", offset)
                    c.setAttr(
                        f"{shape}.partScaleL",
                        0 if name == "zero_length" else 1,
                    )
                    c.setAttr(f"{shape}.partScaleH", height_scale)
                    c.setAttr(f"{shape}.part", True)
                    pixels = self._pixels(
                        f"{image_prefix}_arrow.png" if elevated else None
                    )
                    rise_height = 0.0625 * height_scale
                    midpoint = (0.5 + offset, rise_height * 0.5, 0)
                    diagonal = (
                        0.5 + offset + 0.125 * 0.75,
                        rise_height * 0.25,
                        0,
                    )
                    if name == "signed_axes":
                        midpoint = (-midpoint[1], midpoint[0], 0)
                        diagonal = (-diagonal[1], diagonal[0], 0)
                    elif name == "axis_swap":
                        midpoint = (midpoint[1], midpoint[0], 0)
                        diagonal = (diagonal[1], diagonal[0], 0)
                    row = {
                        "node_type": c.nodeType(shape),
                        "case": name,
                        "root_drawn": self._drawn_at(
                            background, pixels, midpoint
                        ),
                        "diagonal_drawn": self._drawn_at(
                            background, pixels, diagonal
                        ),
                        "root_expected": expected,
                        "diagonal_expected": name != "zero_length",
                    }
                    if name == "surface_to_outside":
                        row["outside_root_drawn"] = self._drawn_at(
                            background, pixels, (0.5, 0.56, 0)
                        )
                        assert row["outside_root_drawn"], row
                    checks.append(row)
                    assert (
                        row["root_drawn"] == row["root_expected"]
                        and row["diagonal_drawn"] == row["diagonal_expected"]
                    ), row
                c.setAttr(f"{shape}.axis1", 0)
                c.setAttr(f"{shape}.axis2", 2)
                c.setAttr(f"{shape}.axisSwap", False)
                c.setAttr(f"{shape}.partScaleL", 1)
                c.setAttr(f"{shape}.partScaleH", 0)
                flat = self._pixels()
                c.setAttr(f"{shape}.partShape", 0)
                assert self._pixels() == flat, c.nodeType(shape)
                checks.append(
                    {"node_type": c.nodeType(shape), "case": "zero_height"}
                )
            self.result["status"] = "passed"

    base.CubeBenchmark = ArrowPartProbe
    QtCore.QTimer.singleShot(10000, base.main)


if __name__ == "__main__":
    main()
