"""工程5-15のフォーカスの調整枠と変形が再生に与える影響を測る。"""

import faulthandler
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from statistics import median
from time import perf_counter

from bd_util.ui import qt


def load(path):
    """今回の実行用に保存した計測部品を読み込む。"""
    spec = importlib.util.spec_from_file_location("focus_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


config = json.loads(
    Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text(encoding="utf-8")
)
source = (
    Path(config["repository_directory"])
    / "native/maya/experiments/fixed_cube/benchmark.py"
)
archive = Path(__file__).with_name("support_benchmark.py")
archive.write_bytes(source.read_bytes())
base = load(archive)
# 起動時のハッシュ検査には本エントリーポイントを使う
base.__file__ = __file__
cache_path = Path(__file__).with_name("cached_playback_probe.py")
if (
    hashlib.sha256(cache_path.read_bytes()).hexdigest()
    != config["cached_playback_probe_sha256"]
):
    raise RuntimeError("キャッシュの検証コードが変わりました")
cache = load(cache_path)


class FocusProbe(base.CubeBenchmark):
    """各コントローラーに Focus と Cube をこの順で配置する。"""

    def _new_shape(self, parent, mode):
        """同一の本体を用い、比較する補助シェイプだけを替える。"""
        name = "bdCtrlShp_"
        if self.variant != "normal":
            name += "Deformable"
        shape = self.cmds.createNode(name + "FocusBoundingBox", parent=parent)
        if self.visible:
            self.cmds.setAttr(shape + ".showShape", True)
        self.focuses.append(self.cmds.ls(shape, long=True)[0])
        return super()._new_shape(parent, mode)

    def _activate(self):
        """通常は前面を要求し、明示した比較に限り Maya 内のアクティブビューで測る。"""
        if not self.active_view_only:
            return super()._activate()
        self.application.processEvents()
        self.cmds.modelEditor(self.panel, edit=True, activeView=True)
        self.cmds.setFocus(self.panel)
        self.application.processEvents()

    def _guard(self, check=True):
        """前面の有無を混ぜず、同じ有効なパネルと描画条件で比較する。"""
        result = super()._guard(check and not self.active_view_only)
        if check and self.active_view_only:
            assert self.widget.isVisible() and not self.widget.isMinimized()
            assert (
                result["active_view"] and result["evaluation"][0] == "parallel"
            )
            assert result["cache_enabled"] == self.expected_cache_enabled
            assert not any(
                result[key]
                for key in (
                    "msaa",
                    "line_aa",
                    "profiler",
                    "hud",
                    "origin_axis",
                )
            )
            for key in ("foreground_valid", "viewport"):
                if self.result.setdefault(key, result[key]) != result[key]:
                    raise RuntimeError(
                        f"比較中に測定条件が変わりました: {key}"
                    )
        result["cache_state"] = cache._cache_state(self)
        return result

    def _setup(self, variant, count, visible):
        """先頭と表示状態を検証し、行列接続を用意する。"""
        c = self.cmds
        self.variant = variant
        self.visible = visible
        self.focuses = []
        self._scene(count, f"{variant}_{visible}")
        self.focus = self.focuses[0]
        shapes = c.listRelatives(
            self.transforms[0], shapes=True, fullPath=True
        )
        assert shapes == [self.focus, self.shapes[0]], shapes
        assert c.getAttr(self.focus + ".visibility")
        assert c.getAttr(self.focus + ".showShape") == visible
        self.driver = c.createNode("transform", name="focusDriver")
        if variant == "driven":
            for shape in self.focuses:
                c.connectAttr(self.driver + ".matrix", shape + ".deformMatrix")
        c.select(clear=True)
        if c.paneLayout("viewPanes", exists=True):
            c.paneLayout("viewPanes", edit=True, manage=False)
        self._refresh()

    def _path(self, node):
        """指定したノードの DAG パスを返す。"""
        selection = self.om.MSelectionList()
        selection.add(node)
        return selection.getDagPath(0)

    def _animate(self, frames):
        """全条件で同じ親を回し、行列接続時だけ補助シェイプにも回転を与える。"""
        c = self.cmds
        for frame, value in ((1, -12), (frames, 12)):
            c.setKeyframe(
                self.group, attribute="rotateY", time=frame, value=value
            )
            c.setKeyframe(
                self.driver, attribute="rotateZ", time=frame, value=value
            )
        c.keyTangent(
            self.group,
            self.driver,
            inTangentType="linear",
            outTangentType="linear",
        )
        cache._playback_range(c, frames)

    def _measure(self, frames, mode):
        """再生開始から停止までを測り、キャッシュ使用時は範囲も照合する。"""
        c = self.cmds
        cache._configure_cache(self, mode, "syncOnly")
        samples, draws = [], []
        warmup = self.config["warmup"]
        for trial in range(warmup + self.config["trials"]):
            c.currentTime(1)
            self._refresh()
            self._activate()
            before = self._guard()
            if mode != "off" and trial >= warmup:
                state = before["cache_state"]
                assert cache._covered(state, range(2, frames + 1)), state

            # 計測区間にはガードや画像の読み戻しを含めない
            start_posts = self.posts
            started = perf_counter()
            c.play(forward=True, wait=True)
            elapsed = perf_counter() - started
            posts = self.posts - start_posts
            after = self._guard()
            assert before["viewport"] == after["viewport"]
            assert after["current_time"] == frames and posts >= frames - 1
            if trial >= warmup:
                samples.append(round(1000 * elapsed / (frames - 1), 4))
                draws.append(posts)
        cache._configure_cache(self, "off", "syncOnly")
        return {
            "viewport": before["viewport"],
            "intervals": frames - 1,
            "median_ms": median(samples),
            "samples_ms": samples,
            "posts": draws,
        }

    def _probe(self, variant, count):
        """各表示状態のシーンを独立に作り、境界の追従と再生時間を比較する。"""
        c = self.cmds
        frames = self.config["frames"]
        measurements = self.result["timing"][variant] = {}
        for visible in (False, True):
            # 表示変更直後の描画やキャッシュの無効化を定常再生から分離する
            self._setup(variant, count, visible)
            self._animate(frames)
            box = self.om.MFnDagNode(self._path(self.focus))
            widths = []
            for frame in (1, (frames + 1) / 2, frames):
                c.currentTime(frame)
                self._refresh()
                widths.append(box.boundingBox.width)
            assert min(widths) > 0
            assert (max(widths) - min(widths) > 1e-5) == (
                variant == "driven"
            ), widths
            if visible:
                assert widths == measurements["hidden"]["widths"]

            # 未接続と接続済みの差、表示による差をそれぞれ保存する
            row = measurements["visible" if visible else "hidden"] = {
                "widths": widths
            }
            for mode in ("off", "evaluation"):
                row[mode] = self._measure(frames, mode)
            base._write(self.output / "results.json", self.result)

    def run(self):
        """初回のウォームアップとキャッシュ充填を反復から除く。"""
        faulthandler.cancel_dump_traceback_later()
        metadata = self.config.get("run_metadata") or {}
        self.active_view_only = metadata.get("active_view_only") is True
        self.result["active_view_only"] = self.active_view_only
        self.cmds.loadPlugin("cacheEvaluator", quiet=True)
        self.result["timing"] = {}
        (count,) = self.config["counts"]
        for variant in ("normal", "deformable", "driven"):
            self._probe(variant, count)
        self.result["status"] = "passed"


if __name__ == "__main__":
    base.CubeBenchmark = FocusProbe
    qt.QTimer.singleShot(7000, base.main)
