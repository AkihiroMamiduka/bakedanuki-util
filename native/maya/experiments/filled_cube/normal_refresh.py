"""通常型の親移動と、指定ビューポートの再描画にかかる時間を計測する。"""

import hashlib
import statistics
import time


def measure_transform_refresh(bench, frames, trials, reverse=False):
    """作成済みのシーンで共通親と単体を移動し、パネルの実描画数と画像を照合する。"""
    c = bench.cmds
    view = bench.view
    c.modelEditor(bench.panel, edit=True, manipulators=False)
    targets = [
        ("group", bench.group),
        ("one", bench.transforms[len(bench.transforms) // 2]),
    ]
    if reverse:
        targets.reverse()
    observations = {}

    def pose(plug, value):
        c.setAttr(plug, value)
        view.refresh(False, True)

    def signature():
        return hashlib.sha256(bench._pixels()).hexdigest()

    for name, target in targets:
        plug = target + ".translateX"
        original = c.getAttr(plug)
        shifted = original + 0.75
        c.select(target, replace=True)
        bench.application.processEvents()
        try:
            pose(plug, original)
            initial = signature()
            pose(plug, shifted)
            displaced = signature()
            assert initial != displaced, (name, "movement is not visible")
            pose(plug, original)
            assert signature() == initial, (name, "restored viewport differs")
            samples = []
            for _ in range(trials):
                pose(plug, original)
                before = bench.posts
                started = time.perf_counter()
                for step in range(frames):
                    pose(plug, shifted if step % 2 == 0 else original)
                duration = time.perf_counter() - started
                draws = bench.posts - before
                assert draws == frames, (name, draws, frames)
                assert signature() == (displaced if frames % 2 else initial)
                samples.append(
                    {"ms": duration * 1000 / frames, "draws": draws}
                )
            observations[name] = {
                "median_ms_per_move_and_refresh": statistics.median(
                    s["ms"] for s in samples
                ),
                "original_sha256": initial,
                "shifted_sha256": displaced,
                "samples": samples,
            }
        finally:
            pose(plug, original)
    c.select(clear=True)
    return observations
