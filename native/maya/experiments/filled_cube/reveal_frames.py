"""共通親を戻した後の同一パネルの各描画を DAG の個体に照合する。"""

import ctypes
import hashlib
import json
import mmap
import time
from contextlib import ExitStack

import numpy as np


def _bands(mask):
    # 見えている列または行を、連続する輪郭の区間に分ける。
    indices = np.flatnonzero(mask)
    return [
        (int(part[0]), int(part[-1]) + 1)
        for part in np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1)
        if len(part)
    ]


class _Checkpoints:
    def __init__(self, stream, panel, trial):
        self.stream = stream
        self.panel = panel
        self.trial = trial
        self.frame = 0
        self.native_path = None

    def mark(self, stage, **values):
        event = dict(
            trial=self.trial,
            frame=self.frame,
            panel=self.panel,
            stage=stage,
            monotonic=time.monotonic(),
            **values,
        )
        self.stream.write(json.dumps(event) + "\n")
        self.stream.flush()

    def mark_with_counts(self, stage):
        values = {}
        if self.native_path is not None:
            try:
                # 書き手と同じローカルファイルのマッピングを読み、描画中の値を観測する。
                with self.native_path.open("rb") as source:
                    with mmap.mmap(
                        source.fileno(), 0, access=mmap.ACCESS_READ
                    ) as view:
                        raw = view[:]
            except (OSError, ValueError) as error:
                values["native_snapshot_error"] = str(error)
            else:
                if len(raw) == 32:
                    values["native_snapshot_hex"] = raw.hex()
                else:
                    values["native_snapshot_error"] = (
                        f"Expected 32 bytes, got {len(raw)}"
                    )
        self.mark(stage, **values)


class RevealFrames:
    """初回像の各輪郭に DAG パスを対応付けて同じカメラの再描画を追跡する。"""

    def __init__(
        self, bench, reference, native, native_progress=False, presented=None
    ):
        self.bench = bench
        self.native = native
        self.native_progress = native_progress
        self.presented = presented
        self.post_image = None
        self.post_error = None
        self.directory = bench.output / "reveal_frames"
        self.directory.mkdir()
        self.size = (bench.view.portHeight(), bench.view.portWidth(), 4)
        self.reference = np.frombuffer(reference, dtype=np.uint8).reshape(
            self.size
        )
        hidden = np.frombuffer(bench.blank_pixels, dtype=np.uint8).reshape(
            self.size
        )
        self.background = self.reference[0, 0]
        self.group_count = getattr(
            bench, "visibility_group_count", None
        ) or len(bench.shapes)
        expected_hidden = self.reference.copy()
        self.reference_hash = hashlib.sha256(reference).hexdigest()
        mask = np.any(self.reference != self.background, axis=2)
        xs = _bands(mask.any(axis=0))
        ys = _bands(mask.any(axis=1))
        self.paths = []
        self.baseline = []
        self.boxes = []
        used = set()
        covered = 0
        for shape in bench.shapes:
            selection = bench.om.MSelectionList()
            selection.add(shape)
            path = selection.getDagPath(0)
            index = len(self.paths)
            self.paths.append(path)
            state = self._state(index)
            column, row, visible = bench.view.worldToView(
                bench.om.MPoint(*state["matrix"][12:15])
            )
            if not visible:
                raise ValueError(f"Cube center outside target panel: {shape}")
            x0, x1 = next((a, b) for a, b in xs if a <= column < b)
            y0, y1 = next((a, b) for a, b in ys if a <= row < b)
            box = (x0, y0, x1, y1)
            crop = mask[y0:y1, x0:x1]
            if (
                box in used
                or min(crop.shape) < 3
                or crop[1:-1, 1:-1].any()
                or not all(
                    e.any()
                    for e in (crop[0], crop[-1], crop[:, 0], crop[:, -1])
                )
            ):
                raise ValueError(
                    f"Ambiguous reference outline: {shape}, {box}"
                )
            covered += int(crop.sum())
            used.add(box)
            self.boxes.append(box)
            self.baseline.append(dict(state, box_bottom_left=box))
            if index < self.group_count:
                expected_hidden[y0:y1, x0:x1] = self.background
        if covered != int(mask.sum()) or len(
            {s["hash"] for s in self.baseline}
        ) != len(self.paths):
            raise ValueError(
                "Reference outline or DAG hash coverage is incomplete"
            )
        if not np.array_equal(hidden, expected_hidden):
            raise ValueError(
                "Hidden reference does not match the target group's outlines"
            )
        baseline = dict(
            panel=bench.panel,
            reference=self.reference_hash,
            visibility_group_count=self.group_count,
            shapes=self.baseline,
        )
        if self.presented:
            hidden_rgb = self.presented.read_rgb(
                bench.output / "initial_scene_blank.png"
            )
            self.hidden_hash = hashlib.sha256(hidden_rgb).hexdigest()
            baseline["hidden_reference_rgb_sha256"] = self.hidden_hash
            # 静止した基準シーンについて対象パネルだけを一度描き、同じ描画で校正する。
            before = bench.posts
            bench.view.refresh(False, True)
            post = bench.posts
            name = "presented_calibration"
            pixels = bench._pixels(name)
            digest = hashlib.sha256(pixels).hexdigest()
            if post != before + 1 or digest != self.reference_hash:
                raise RuntimeError("Target-panel calibration frame changed")
            visible_rgb = self.presented.read_rgb(
                bench.output / (name + ".png")
            )
            self.visible_rgb_hash = hashlib.sha256(visible_rgb).hexdigest()
            baseline["calibration"] = dict(
                post_before=before,
                post_after=post,
                image=name + ".png",
                rgba_sha256=digest,
                rgb_sha256=self.visible_rgb_hash,
            )
            baseline["presented"] = self.presented.capture(
                bench,
                bench.output / (name + ".png"),
                post,
                calibrate=True,
            )
        self._write("baseline", baseline)

    def _write(self, name, data):
        target = self.directory / (name + ".json")
        temporary = target.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(data), encoding="utf-8")
        temporary.replace(target)

    def _state(self, index):
        b = self.bench
        p = self.paths[index]
        shape = p.fullPathName()
        group = b.group if index < self.group_count else b.background_group
        return dict(
            index=index,
            shape=shape,
            hash=b.om.MObjectHandle(p.node()).hashCode(),
            dag_visible=p.isVisible(),
            group_visibility=bool(b.cmds.getAttr(group + ".visibility")),
            transform_visibility=bool(
                b.cmds.getAttr(b.transforms[index] + ".visibility")
            ),
            shape_visibility=bool(b.cmds.getAttr(shape + ".visibility")),
            matrix=list(p.inclusiveMatrix()),
        )

    def _differences(self, pixels):
        image = np.frombuffer(pixels, dtype=np.uint8).reshape(self.size)
        return self._cell_differences(image, self.reference)

    def _cell_differences(self, image, reference):
        different = np.any(image != reference, axis=2)
        rows = []
        for index, (x0, y0, x1, y1) in enumerate(self.boxes):
            count = int(different[y0:y1, x0:x1].sum())
            if count:
                rows.append(
                    dict(
                        index=index,
                        pixels=count,
                        empty=bool(
                            np.all(image[y0:y1, x0:x1] == reference[0, 0])
                        ),
                    )
                )
        return rows, int(different.sum())

    def _read_at_post(self, *_):
        # 対象パネルの描画中は所有する MImage にコピーし、保存・解析は描画後に行う。
        try:
            image = self.bench.om.MImage()
            self.bench.view.readColorBuffer(image, True)
            self.post_image = image
        except Exception as error:
            self.post_error = repr(error)

    def _save_post(self, target):
        if self.post_error or self.post_image is None:
            return dict(
                status="unobserved",
                reason=self.post_error or "missing_callback",
            )
        if self.post_image.getSize() != [self.size[1], self.size[0]]:
            return dict(status="unobserved", reason="dimensions_changed")
        path = target.with_name(target.stem + "_target_post.png")
        temporary = path.with_suffix(".tmp.png")
        self.post_image.writeToFile(str(temporary), "png")
        temporary.replace(path)
        rgb = self.presented.read_rgb(path)
        digest = hashlib.sha256(rgb).hexdigest()
        return dict(
            status="captured",
            image=path.name,
            rgb_sha256=digest,
            matches_reference=digest == self.visible_rgb_hash,
        )

    def _compare_presented(self, target, post, changed, target_post=None):
        screen = self.presented.capture(self.bench, target, post)
        if screen["status"] != "compared":
            return screen, "unobserved"
        if target_post is not None and target_post["status"] == "captured":
            target_post["matches_presented"] = (
                target_post["rgb_sha256"] == screen["presented_rgb_sha256"]
            )
        if not screen["matches_reference"]:
            # Maya 側が正常像を返しても、提示画面の差分を DAG の範囲へ対応付ける。
            shown = self.presented.read_rgb(target.with_name(screen["image"]))
            screen["cells"], _ = self._cell_differences(
                shown[::-1], self.presented.reference[::-1]
            )
            return screen, "presented_differs"
        if target_post is not None:
            if target_post["status"] != "captured":
                return screen, "target_post_unobserved"
            if not target_post["matches_presented"]:
                return screen, "target_post_differs"
        if changed or not screen["matches_readback"]:
            return screen, "readback_differs"
        return screen, "matched"

    def check_hidden(self, trial, post):
        """親を隠した直後、画面でも対象群だけが消えていることを確認する。"""
        b = self.bench
        label = f"repeat_{trial:02d}_blank"
        path = b.output / (label + ".png")
        screen = self.presented.capture(b, path, post)
        outcome = "unobserved"
        if screen["status"] == "compared":
            screen["matches_hidden_reference"] = (
                screen["presented_rgb_sha256"] == self.hidden_hash
            )
            if not screen["matches_hidden_reference"]:
                outcome = "presented_differs"
            elif not screen["matches_readback"]:
                outcome = "readback_differs"
            else:
                outcome = "matched"
        self._write(
            label,
            dict(
                observation=outcome,
                readback=path.name,
                hidden_reference_rgb_sha256=self.hidden_hash,
                presented=screen,
            ),
        )
        b._journal(
            "checked", "hidden_presented_pixels", trial, observation=outcome
        )
        return outcome

    def check_after_wait(self, trial):
        """静止待機後の同一フレームで提示像と後読みの成否を個別に記録する。"""
        b = self.bench
        label = f"repeat_{trial:02d}_restored_pixels"
        post = b.posts
        pixels = b._pixels(label)
        digest = hashlib.sha256(pixels).hexdigest()
        path = b.output / (label + ".png")
        changed = digest != self.reference_hash
        if changed:
            path = path.rename(path.with_name(label + "_failed.png"))
        screen, outcome = self._compare_presented(path, post, changed)
        report = dict(
            observation=outcome,
            image=path.name,
            sha256=digest,
            presented=screen,
        )
        self._write(label, report)
        b._journal(
            "checked",
            "restored_pixels",
            trial,
            hash=digest,
            expected=self.reference_hash,
            matches=not changed,
            observation=outcome,
        )
        if outcome not in ("matched", "readback_differs"):
            raise AssertionError(
                f"Presented pixel check at trial {trial}: {outcome}"
            )

    def observe(self, trial, first_redraw):
        """親の表示を戻し、同じ視点の2フレームと欠落直後の3フレームを記録する。"""
        b = self.bench
        with ExitStack() as stack:
            stream = stack.enter_context(
                (self.directory / "checkpoints.jsonl").open(
                    "a", encoding="utf-8"
                )
            )
            points = _Checkpoints(stream, b.panel, trial)
            points.mark("trial_started")
            # パネル固有の通知では記録だけ行い、DG や描画状態を照会しない。
            messages = b.omui.MUiMessage
            for register, stage in (
                (messages.add3dViewPreRenderMsgCallback, "panel_pre_render"),
                (messages.add3dViewPostRenderMsgCallback, "panel_post_render"),
            ):
                callback = register(
                    b.panel,
                    lambda *_, stage=stage: points.mark_with_counts(stage),
                )
                stack.callback(b.om.MMessage.removeCallback, callback)
            if self.presented:
                callback = messages.add3dViewPostRenderMsgCallback(
                    b.panel, self._read_at_post
                )
                stack.callback(b.om.MMessage.removeCallback, callback)
            return self._capture_frames(trial, first_redraw, points)

    def _capture_frames(self, trial, first_redraw, points):
        b = self.bench
        frames, known = [], set()
        prefix = f"trial_{trial:02d}"
        previous_posts = b.posts
        for number in range(1, 6):
            before = b.posts
            if before != previous_posts:
                raise RuntimeError(
                    "Unexpected target-panel draw between observations"
                )
            points.frame = number
            points.mark("frame_started", post_before=before)
            if self.presented:
                self.post_image = self.post_error = None
            if self.native_progress:
                path = self.directory / f"native_{trial:02d}_{number:02d}.bin"
                b.cmds.bdCubeFrameTrace(reset=True, progressFile=str(path))
                points.native_path = path
            elif self.native:
                b.cmds.bdCubeFrameTrace(reset=True)
            if number == 1:
                b._journal("started", "show", trial)
                b.cmds.setAttr(b.group + ".visibility", True)
                points.mark_with_counts("show_returned")
                b._journal("started", "first_refresh", trial)
            mode = (
                "idle" if number == 1 and first_redraw == "idle" else "forced"
            )
            points.mark("redraw_requested", mode=mode)
            if mode == "idle":
                b._wait_for_idle_redraw(before, trial)
            else:
                b.view.refresh(False, True)
            posts = b.posts
            points.mark("redraw_returned", mode=mode, post_after=posts)
            if posts - before != 1:
                raise RuntimeError(
                    f"Expected one target-panel draw, got {posts - before}"
                )
            observed = time.monotonic()
            image = b.om.MImage()
            b.view.readColorBuffer(image, True)
            points.mark("readback_returned")
            if image.getSize() != [self.size[1], self.size[0]]:
                raise RuntimeError("Target-panel dimensions changed")
            pixels = ctypes.string_at(image.pixels(), self.reference.nbytes)
            digest = hashlib.sha256(pixels).hexdigest()
            trace = (
                json.loads(b.cmds.bdCubeFrameTrace()) if self.native else None
            )
            if self.native:
                points.mark("trace_returned")
            if b.posts != posts:
                raise RuntimeError(
                    "Unexpected target-panel draw during capture"
                )
            previous_posts = posts
            changed, total = (
                ([], 0)
                if digest == self.reference_hash
                else self._differences(pixels)
            )
            known.update(row["index"] for row in changed)
            frame = dict(
                frame=number,
                post_before=before,
                post_after=posts,
                monotonic=observed,
                sha256=digest,
                different_pixels=total,
                cells=changed,
                dag=[self._state(index) for index in sorted(known)],
                native=trace,
            )
            # 次の描画を始める前に、画像とそのフレームだけの記録を確定する。
            filename = f"{prefix}_frame_{number}.png"
            target = self.directory / filename
            temporary = target.with_suffix(".tmp.png")
            image.writeToFile(str(temporary), "png")
            temporary.replace(target)
            frame["image"] = filename
            points.mark("image_committed", image=filename, sha256=digest)
            if self.presented:
                target_post = self._save_post(target)
                screen, outcome = self._compare_presented(
                    target, posts, bool(total), target_post
                )
                frame.update(
                    presented=screen,
                    target_post=target_post,
                    observation=outcome,
                )
                known.update(row["index"] for row in screen.get("cells", []))
                frame["dag"] = [self._state(index) for index in sorted(known)]
            sidecar = f"frame_{trial:02d}_{number:02d}"
            self._write(sidecar, frame)
            points.mark(
                "frame_committed",
                image=filename,
                sidecar=sidecar + ".json",
                sha256=digest,
            )
            frames.append(frame)
            matched = digest == self.reference_hash
            if number == 1:
                b._journal("finished", "first_refresh", trial, draws=1)
                label = "reveal_pixels"
                if not matched:
                    image.writeToFile(
                        str(
                            b.output / f"repeat_{trial:02d}_{label}_failed.png"
                        ),
                        "png",
                    )
            elif number == 2:
                name = f"repeat_{trial:02d}_visible"
                image.writeToFile(str(b.output / (name + ".png")), "png")
                b._journal("finished", name, draws=1, hash=digest)
                label = "visible_capture_pixels"
            if number <= 2:
                b._journal(
                    "checked",
                    label,
                    trial,
                    hash=digest,
                    expected=self.reference_hash,
                    matches=matched,
                )
            mismatch = any(f["different_pixels"] for f in frames)
            extra_frames = mismatch or (
                self.presented
                and any(
                    f["observation"]
                    in ("presented_differs", "target_post_differs")
                    for f in frames
                )
            )
            if number == 2 and not extra_frames:
                break
        self._write(
            prefix,
            dict(panel=b.panel, reference=self.reference_hash, frames=frames),
        )
        points.frame = 0
        if self.presented:
            outcomes = [f["observation"] for f in frames]
            good = all(
                value in ("matched", "readback_differs") for value in outcomes
            )
            points.mark(
                "trial_committed",
                matches=not mismatch,
                readback_matches=not mismatch,
                observations=outcomes,
            )
            if not good:
                raise AssertionError(
                    f"Presented pixel check at trial {trial}: {outcomes}"
                )
            return {
                "rgba_sha256": frames[1]["sha256"],
                "observation": outcomes,
            }
        points.mark("trial_committed", matches=not mismatch)
        if mismatch:
            raise AssertionError(
                f"Visibility image mismatch at trial {trial}, see reveal_frames"
            )
        return {"rgba_sha256": frames[1]["sha256"]}
