"""フォーカスの調整枠・境界・再生画像を専用の Maya 本体で照合する。"""

import ctypes
import faulthandler
import hashlib
import importlib.util
import itertools
import json
import math
import os
from pathlib import Path


def _support():
    """処理を今回の出力先に固定し、再生計測と同じパネルを使う。"""
    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text(encoding="utf-8")
    )
    root = Path(config["repository_directory"])
    source = root / "native/maya/experiments/fixed_cube/focus_playback.py"
    archive = Path(__file__).with_name("focus_playback.py")
    archive.write_bytes(source.read_bytes())
    spec = importlib.util.spec_from_file_location("focus_playback", archive)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.base.__file__ = __file__
    return module


support = _support()
base = support.base
cache = support.cache


def _read(benchmark, name, frame, *, allow_blank=False):
    """描画直後の画素を頂点の照合に残し、再生時は画像のハッシュで比較する。"""
    image = benchmark.om.MImage()
    benchmark.view.readColorBuffer(image, True)
    width, height = image.getSize()
    assert width > 0 and height > 0
    pixels = ctypes.string_at(image.pixels(), width * height * 4)
    image.writeToFile(str(benchmark.output / (name + ".png")), "png")
    benchmark.latest = pixels
    return {"frame": frame, "rgba_sha256": hashlib.sha256(pixels).hexdigest()}


class PreviewProbe(support.FocusProbe):
    """本体から離した枠を用い、軸に沿った境界と回転する線を別々に検証する。"""

    def _box(self, points):
        """変形後の8点が作る最小・最大座標とローカル境界を照合する。"""
        box = self.om.MFnDagNode(self._path(self.focus)).boundingBox
        for corner, fn in ((box.min, min), (box.max, max)):
            for i in range(3):
                value = fn(p[i] for p in points)
                assert abs(corner[i] - value) < 1e-6, (corner, value)

    def _fit(self, points):
        """枠を隠した状態で親へ F 相当を実行し、画面中心のずれを返す。"""
        self._box(points)
        c = self.cmds
        camera = self.view.getCamera().fullPathName()
        c.select(self.transforms[0], replace=True)
        c.viewFit(camera, fitFactor=0.7, animate=False, noChildren=True)
        self._refresh()
        center = self.om.MPoint(
            *(sum(p[i] for p in points) / 8 for i in range(3))
        )
        x, y, visible = self.view.worldToView(center)
        cx, cy = self.view.portWidth() / 2, self.view.portHeight() / 2
        error = max(abs(x - cx), abs(y - cy))
        assert visible and error <= 3, (x, y, cx, cy)
        c.select(clear=True)
        self._orbit(19)
        c.setAttr(camera + ".orthographicWidth", 7.0)
        self._refresh()
        return error

    def _wire(self, label, points, off, offsets=(0.0,)):
        """非表示画像との差を使い、8頂点と12辺の中点の描画を調べる。"""
        self.images._refresh_read(self, label, force=True)
        self._box(points)
        width, height = self.view.portWidth(), self.view.portHeight()
        assert len(off) == len(self.latest) == width * height * 4

        def near(point):
            """線の丸めを考慮し、投影位置の前後3ピクセルを調べる。"""
            x, y, visible = self.view.worldToView(point)
            assert visible and 3 < x < width - 3 and 3 < y < height - 3
            for dy, dx in itertools.product(range(-3, 4), repeat=2):
                i = ((y + dy) * width + x + dx) * 4
                if off[i : i + 3] != self.latest[i : i + 3]:
                    return True
            return False

        checks = list(points)
        for i, a in enumerate(points):
            for bit in (1, 2, 4):
                if not i & bit:
                    checks.append(a + (points[i | bit] - a) * 0.5)
        hits = [
            near(point + self.om.MVector(0, y, 0))
            for y in offsets
            for point in checks
        ]
        assert all(hits), (label, hits)
        return sum(hits)

    def _switch(self, points, off):
        """親を固定し、行列・負の倍率・クォータニオン・回転順序を切り替える。"""
        c = self.cmds
        c.loadPlugin("quatNodes", quiet=True)
        d, f = self.driver, self.focus
        converter = c.createNode("eulerToQuat", skipSelect=True)
        c.connectAttr(d + ".scale", f + ".deformScale")
        c.connectAttr(d + ".rotate", converter + ".inputRotate")
        c.connectAttr(d + ".rotateOrder", converter + ".inputRotateOrder")
        c.connectAttr(converter + ".outputQuat", f + ".deformQuat")
        c.connectAttr(d + ".rotateOrder", f + ".deformRotateOrder")
        for axis in "XYZ":
            c.connectAttr(d + ".rotate" + axis, f + ".deformRotate" + axis)
        report = self.result["modes"] = {}
        for index, mode in enumerate((0, 1, 2, 3, 0)):
            c.setAttr(f + ".deformType", mode)
            for k in (1, -1):
                order = 5 if k > 0 else 0
                degrees = (6, 19, 26 * k)
                scales = (k * 1.25, 1.15, 1.21)
                c.setAttr(d + ".rotateOrder", order)
                c.setAttr(d + ".rotate", *degrees)
                c.setAttr(d + ".scale", *scales)
                c.setAttr(d + ".translateX", 0.25 * k)
                if mode == 0:
                    matrix = self._path(d).inclusiveMatrix()
                elif mode == 1:
                    scale = self.om.MTransformationMatrix()
                    scale.setScale(scales, self.om.MSpace.kTransform)
                    matrix = scale.asMatrix()
                else:
                    matrix = self.om.MEulerRotation(
                        *map(math.radians, degrees), order
                    ).asMatrix()
                name = f"mode_{index}_{mode}_{k}"
                report[name] = self._wire(
                    name, [p * matrix for p in points], off
                )

    def _instances(self, points, off):
        """同じ枠を2つの親に表示し、移動・寸法・片側の表示と削除を照合する。"""
        c = self.cmds
        c.setAttr(self.driver + ".translateX", 0)
        c.setAttr(self.driver + ".scale", 1, 1, 1)
        c.setAttr(self.driver + ".rotate", 0, 0, 10)
        matrix = self._path(self.driver).inclusiveMatrix()
        local = [p * matrix for p in points]
        result = self.result["instances"] = {}

        def check(label, vertices, y=None):
            """表示対象の全点を照合し、残像の確認用に画素を返す。"""
            offsets = (0.0,) if y is None else (0.0, y)
            result[label] = self._wire(
                "instance_" + label, vertices, off, offsets
            )
            return self.latest

        first = check("first", local)
        other = c.createNode("transform", name="other", skipSelect=True)
        c.setAttr(other + ".translateY", -1.25)
        c.parent(self.focus, other, add=True, shape=True)
        second = c.listRelatives(other, shapes=True, fullPath=True)[0]
        assert c.ls(second, uuid=True) == c.ls(self.focus, uuid=True)
        check("both", local, -1.25)
        c.setAttr(other + ".translateY", 1.25)
        moved = check("moved", local, 1.25)
        c.setAttr(other + ".visibility", False)
        assert check("hidden", local) == first
        c.setAttr(other + ".visibility", True)
        assert check("revealed", local, 1.25) == moved

        # 寸法変更と復元が両方の親に届くことを確認する
        c.setAttr(self.focus + ".offset1P", 2.55)
        wider = [
            self.om.MPoint(2.55 if i >= 4 else p.x, p.y, p.z) * matrix
            for i, p in enumerate(points)
        ]
        assert check("wider", wider, 1.25) != moved
        c.setAttr(self.focus + ".offset1P", points[-1].x)
        assert check("restored", local, 1.25) == moved

        # 画像取得に伴うパネル操作も含め、片側の削除を一度で取り消す
        c.undoInfo(openChunk=True, chunkName="removeFocusInstance")
        try:
            c.parent(second, removeObject=True, shape=True)
            assert not c.objExists(second)
            assert check("removed", local) == first
        finally:
            c.undoInfo(closeChunk=True)
        c.undo()
        assert c.objExists(second)
        assert check("undo", local, 1.25) == moved

    def _playback(self, variant):
        """親と入力を動かし、通常再生・キャッシュ充填・復元を静止画と比較する。"""
        c = self.cmds
        frames = self.config["frames"]
        assert frames >= max(cache._SAMPLE_FRAMES)
        for frame, k in ((1, -1), (8, 0), (16, 1)):
            c.setKeyframe(
                self.group, at="translateY", time=frame, value=k * 0.3
            )
            c.setKeyframe(self.driver, at="rotateZ", time=frame, value=k * 28)
        c.keyTangent(self.group, self.driver, outTangentType="step")
        cache._playback_range(c, frames)
        refs = {}
        for frame in cache._SAMPLE_FRAMES:
            c.currentTime(frame)
            image = self.images._refresh_read(
                self, f"{variant}_reference_{frame}", force=True
            )
            refs[frame] = image["rgba_sha256"]
        assert len(set(refs.values())) == len(refs)
        for phase in ("normal", "fill", "restore"):
            if phase != "restore":
                mode = "off" if phase == "normal" else "evaluation"
                cache._configure_cache(self, mode, "syncOnly")
            label = variant + "_" + phase
            run = cache._play(self, self.images, label)
            self.result["playback"][label] = run
            assert not run["errors"] and run["last_frame"] == frames, run
            if phase == "restore":
                assert cache._covered(run["before"], range(2, frames + 1)), run
            actual = {i: im["rgba_sha256"] for i, im in run["frames"].items()}
            assert actual == refs, (label, actual, refs)
        cache._configure_cache(self, "off", "syncOnly")

    def _preview(self, variant):
        """表示切り替え前後の境界と画像を比較する。"""
        c = self.cmds
        if variant == "modes":
            # 変形方式を切り替える試験には、再生用のキーや接続を持ち越さない
            self._setup("driven", 1, True)
            c.setAttr(self.focus + ".showShape", False)
        else:
            self._setup(variant, 1, False)
        report = self.result["preview"][variant] = {}
        axes = ((1.2, 2.1), (-0.27, 0.27), (-0.24, 0.24))
        for i, (lo, hi) in enumerate(axes, 1):
            c.setAttr(f"{self.focus}.offset{i}N", -lo)
            c.setAttr(f"{self.focus}.offset{i}P", hi)
        points = [self.om.MPoint(*v) for v in itertools.product(*axes)]
        report["fit_px"] = self._fit(points)
        expected = points
        if variant == "driven":
            c.setAttr(self.driver + ".translateX", 0.31)
            c.setAttr(self.driver + ".rotateZ", 28)
            self._refresh()
            matrix = self._path(self.driver).inclusiveMatrix()
            expected = [p * matrix for p in points]
            report["rotated_fit_px"] = self._fit(expected)
        self.images._refresh_read(self, variant + "_off", force=True)
        off = self.latest
        c.setAttr(self.focus + ".showShape", True)
        if variant == "modes":
            self._switch(points, off)
            self._instances(points, off)
            return
        report["wire_points"] = self._wire(variant + "_on", expected, off)
        c.setAttr(self.focus + ".showShape", False)
        self.images._refresh_read(self, variant + "_off_again", force=True)
        self._box(expected)
        assert self.latest == off
        report["off_restored"] = True
        c.setAttr(self.focus + ".showShape", True)
        self._playback(variant)

    def run(self):
        """定常再生の計時とは別に描画内容だけを照合する。"""
        faulthandler.cancel_dump_traceback_later()
        metadata = self.config.get("run_metadata") or {}
        self.active_view_only = metadata.get("active_view_only") is True
        self.cmds.loadPlugin("cacheEvaluator", quiet=True)
        path = Path(__file__).with_name("playback_gate.py")
        assert base._sha(path) == self.config["playback_gate_sha256"]
        self.images = support.load(path)
        self.images._read_buffer = _read
        self.result.update(preview={}, playback={})
        for variant in ("normal", "driven", "modes"):
            self._preview(variant)
            base._write(self.output / "results.json", self.result)
        self.result["status"] = "passed"


if __name__ == "__main__":
    base.CubeBenchmark = PreviewProbe
    support.qt.QTimer.singleShot(7000, base.main)
