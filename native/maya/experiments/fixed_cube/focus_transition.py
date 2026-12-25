"""工程5-16-1の一括表示と直後の時刻変更を、専用の Maya 本体で切り分ける。"""

import faulthandler
import importlib.util
import json
import os
from pathlib import Path


def _support():
    """工程5-15の計測部品を今回の出力先に固定し、同じシーン生成処理を使う。"""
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
CubeBase = base.CubeBenchmark
CONTROLS = {
    "cube": "bdCtrlShp_Cube",
    "sphere": "bdCtrlShp_Sphere",
    "locator": "locator",
}


class TransitionProbe(support.FocusProbe):
    """表示の前後と各再生の通過点を、プロセスの終了結果とは別に保存する。"""

    def _mark(self, stage, **details):
        """異常終了時も直前の呼び出しが分かるよう、1行ずつファイルを閉じる。"""
        posts = None if stage == "setup" else self.posts
        data = dict(case=self.case, stage=stage, posts=posts, **details)
        with (self.output / "transition.jsonl").open(
            "a", encoding="utf-8"
        ) as f:
            f.write(json.dumps(data) + "\n")

    def _cache_sample(self, stage):
        """キャッシュの充填と、時刻を戻した後の保持を区別する。"""
        state = cache._cache_state(self)
        self._mark(
            stage,
            enabled=bool(
                self.cmds.evaluator(query=True, name="cache", enable=True)
            ),
            evaluation=self.cmds.evaluationManager(query=True, mode=True),
            fill=state["fill_mode"],
            points=len(state["points"]),
            ranges=state["cached_frames"],
            covered=cache._covered(state, range(2, self.config["frames"] + 1)),
            safe=state["safe_mode"],
        )

    def _advance(self, frame):
        """時刻変更中の失敗と明示した再描画中の失敗を区別する。"""
        self._mark("currentTime", frame=frame)
        self.cmds.currentTime(frame)
        self._mark("refresh", frame=frame)
        self._refresh()

    def _prepare(self, history, frames):
        """元の計測と同じ回数だけ非表示で再生し、キャッシュ履歴を変える。"""
        if history == "fresh":
            return
        self._measure(frames, "off")
        if history == "off":
            self._measure(frames, "off")
        elif history == "release":
            # 元の再生計測は、充填・復元を確認してから無効にしていた
            self._measure(frames, "evaluation")
        elif history == "keep":
            cache._configure_cache(self, "evaluation", "syncOnly")
            for i in range(self.config["warmup"] + self.config["trials"]):
                self.cmds.currentTime(1)
                self._refresh()
                self._activate()
                if i:
                    state = self._guard()["cache_state"]
                    assert cache._covered(state, range(2, frames + 1)), state
                self.cmds.play(forward=True, wait=True)
                assert self._guard()["current_time"] == frames
        else:
            raise ValueError(history)

    def _inspect_activation(self, index):
        """計測用パネルを再度アクティブにする各段階の充填範囲を調べる。"""
        if self.active_view_only:
            self.application.processEvents()
            self._cache_sample(f"events_{index}")
            self.cmds.modelEditor(self.panel, edit=True, activeView=True)
            self._cache_sample(f"panel_{index}")
            self.cmds.setFocus(self.panel)
            self._cache_sample(f"focus_{index}")
            self.application.processEvents()
        else:
            self._activate()
        self._cache_sample(f"activated_{index}")

    def _after(self, frames):
        """再生直後、巻き戻し、再描画、イベント処理後のキャッシュを比較する。"""
        c = self.cmds
        self._mark("post_playback")
        self._measure(frames, "off")
        cache._configure_cache(self, "evaluation", "syncOnly")
        c.currentTime(1)
        self._refresh()
        self._activate()
        for i in range(2):
            self._guard()
            c.play(forward=True, wait=True)
            assert self._guard()["current_time"] == frames
            self._cache_sample(f"played_{i}")
            c.currentTime(1)
            self._cache_sample(f"rewound_{i}")
            self._refresh()
            self._cache_sample(f"refreshed_{i}")
            self._inspect_activation(i)
        cache._configure_cache(self, "off", "syncOnly")

    def _transition(self, options):
        """一つの検証シーンで、指定した前処理と表示後の操作を試す。"""
        c = self.cmds
        frames = self.config["frames"]
        variant = options.get("shape", "normal")
        count = options["count"]
        action = options.get("action", "scrub")
        history = options.get("history", "release")
        self._mark("setup", options=options)
        if variant in CONTROLS or variant == "group":
            self.variant = variant
            self.focuses = []
            self._scene(count, f"control_{self.case}")
            self.driver = c.createNode("transform", name="focusDriver")
            c.select(clear=True)
            if c.paneLayout("viewPanes", exists=True):
                c.paneLayout("viewPanes", edit=True, manage=False)
            if variant == "group":
                self.focuses = [self.group]
            attr = ".visibility"
        else:
            if variant not in ("normal", "deformable", "driven"):
                raise ValueError(variant)
            self._setup(variant, count, False)
            attr = ".showShape"
        self._animate(frames)
        for shape in self.focuses:
            c.setAttr(shape + attr, False)

        # 前回の予備計測と同じ順序で最終フレームまで進める
        for frame in (1, (frames + 1) // 2, frames):
            self._advance(frame)
        self._mark("history", mode=history)
        self._prepare(history, frames)
        if action in ("rewind", "play", "both"):
            self._advance(1)
        guard = self._guard()
        self._mark(
            "setAttr",
            time=guard["current_time"],
            cache=guard["cache_enabled"],
            consolidate=c.getAttr("hardwareRenderingGlobals.consolidateWorld"),
        )
        visible = action != "unchanged"
        if visible:
            for shape in self.focuses:
                c.setAttr(shape + attr, True)

        # 同じ表示変更を、時刻移動、表示だけ、再生開始の各条件で比較する
        if action in ("refresh", "show", "both"):
            self._mark("reveal_refresh")
            self._refresh()
            if action == "both":
                self.application.processEvents()
        if action == "play":
            self._mark("play")
            c.play(forward=True, wait=True)
            assert c.currentTime(query=True) == frames
        elif action != "show":
            if action not in (
                "scrub",
                "rewind",
                "refresh",
                "unchanged",
                "both",
            ):
                raise ValueError(action)
            for frame in (1, (frames + 1) // 2, frames):
                self._advance(frame)
        self._mark("transition_done")
        assert all(c.getAttr(s + attr) == visible for s in self.focuses)
        self._guard()
        if options.get("check_cache"):
            self._after(frames)
        cache._configure_cache(self, "off", "syncOnly")
        self._mark("done")

    def _scene(self, count, label=None):
        """同じ型の条件を繰り返しても比較用の画像を個別に残す。"""
        return super()._scene(count, f"case_{self.case}_{label or count}")

    def _new_shape(self, parent, mode):
        """対照実験では本体を残し、先頭に置く表示切替対象だけを変える。"""
        if self.variant == "group":
            return CubeBase._new_shape(self, parent, mode)
        if self.variant not in CONTROLS:
            return super()._new_shape(parent, mode)
        shape = self.cmds.createNode(CONTROLS[self.variant], parent=parent)
        self.cmds.setAttr(shape + ".visibility", False)
        self.focuses.append(self.cmds.ls(shape, long=True)[0])
        return CubeBase._new_shape(self, parent, mode)

    def run(self):
        """指定した条件を順に実行し、各操作を終えた条件だけを記録する。"""
        faulthandler.cancel_dump_traceback_later()
        metadata = self.config["run_metadata"]
        self.active_view_only = metadata.get("active_view_only") is True
        self.result["active_view_only"] = self.active_view_only
        self.cmds.loadPlugin("cacheEvaluator", quiet=True)
        self.result["completed"] = []
        if not metadata["transitions"]:
            raise ValueError("検証条件を指定してください")
        for index, options in enumerate(metadata["transitions"]):
            if type(options["count"]) is not int or options["count"] < 1:
                raise ValueError("正の件数を指定してください")
            self.case = index
            self._transition(options)
            self.result["completed"].append(options)
            base._write(self.output / "results.json", self.result)
        self.result["status"] = "passed"


if __name__ == "__main__":
    base.CubeBenchmark = TransitionProbe
    support.qt.QTimer.singleShot(7000, base.main)
