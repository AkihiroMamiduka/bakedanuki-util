"""Gallery の本体切り替えと面の選択を実際の Maya GUI で確認する。"""

import importlib.util
import json
import os
from pathlib import Path


def main():
    """`launch.ps1 -Mode controller -BenchmarkScript` で起動する。"""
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
    spec = importlib.util.spec_from_file_location("gallery_benchmark", archive)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.__file__ = __file__

    class GalleryProbe(base.CubeBenchmark):
        def _new_shape(self, parent, mode):
            shape = self.cmds.createNode("bdCtrlShp_Gallery", parent=parent)
            self.cmds.setAttr(f"{shape}.fill", True)
            return self.cmds.ls(shape, long=True)[0]

        def run(self):
            c = self.cmds
            self._scene(1, "gallery")
            shape = self.shapes[0]
            parent = self.transforms[0]
            c.selectMode(object=True)
            c.selectType(allObjects=True)
            selection = self.om.MSelectionList()
            selection.add(shape)
            node = self.om.MFnDependencyNode(selection.getDependNode(0))
            assert node.typeId.id() == 0x0014271F
            classification = c.getClassification("bdCtrlShp_Gallery")
            assert "drawdb/subscene/bdCtrlShp_Gallery" in classification
            names = c.attributeQuery("shape", node=shape, listEnum=True)[
                0
            ].split(":")
            results = self.result["gallery"] = {}
            for preset in ("Cube", "Sphere"):
                c.select(clear=True)
                c.setAttr(f"{shape}.shape", names.index(preset))
                before = self.posts
                image = self._capture(f"gallery_{preset.lower()}")
                assert self.posts > before, preset
                x, y, visible = self.view.worldToView(self.om.MPoint(0, 0, 0))
                assert visible, preset
                self.om.MGlobal.selectFromScreen(
                    x - 2,
                    y - 2,
                    x + 2,
                    y + 2,
                    self.om.MGlobal.kReplaceList,
                    self.om.MGlobal.kSurfaceSelectMethod,
                )
                picked = c.ls(selection=True, long=True) or []
                results[preset] = dict(image=image, selected=picked)
                assert parent in picked or shape in picked, (preset, picked)
            assert (
                results["Cube"]["image"]["rgba_sha256"]
                != results["Sphere"]["image"]["rgba_sha256"]
            )
            self.result["status"] = "passed"

    base.CubeBenchmark = GalleryProbe
    QtCore.QTimer.singleShot(10000, base.main)


if __name__ == "__main__":
    main()
