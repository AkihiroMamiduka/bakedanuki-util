"""塗りつぶし Cube の実描画・選択・親操作・行列再生を同一条件で比較する。"""

import ctypes
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import time


def main():
    from PySide6 import QtCore, QtGui

    config = json.loads(
        Path(os.environ["BD_FIXED_CUBE_CONFIG"]).read_text(encoding="utf-8")
    )
    root = (
        Path(config["repository_directory"])
        / "native/maya/experiments/fixed_cube"
    )
    output = Path(config["output_directory"])

    def load(name, source=None):
        archive = output / ("support_" + name + ".py")
        archive.write_bytes(((source or root) / (name + ".py")).read_bytes())
        spec = importlib.util.spec_from_file_location(
            "filled_" + name, archive
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    base, cache = load("benchmark"), load("cached_playback_probe")
    base.__file__ = __file__
    meta = config["run_metadata"]
    simple_comparison = meta.get("simple_comparison", False)
    cube_style = meta.get("cube_style")
    if cube_style not in (None, "Line", "Fill", "Mixed"):
        raise ValueError(f"Unsupported Cube style: {cube_style}")
    normal_case = meta.get("normal_case")
    cadence = (normal_case or {}).get("cadence")
    first_redraw = (normal_case or {}).get("first_redraw", "forced")
    snapshot_first = (normal_case or {}).get("snapshot_first_frame", False)
    inspect_frames = (normal_case or {}).get("inspect_reveal_frames", False)
    inspect_presented = (normal_case or {}).get(
        "inspect_presented_pixels", False
    )
    native_trace = (normal_case or {}).get("native_frame_trace", False)
    native_progress = (normal_case or {}).get("native_progress", False)
    if any(
        type(value) is not bool
        for value in (
            inspect_frames,
            inspect_presented,
            native_trace,
            native_progress,
        )
    ):
        raise ValueError("Frame inspection options must be JSON booleans")
    if inspect_presented and not inspect_frames:
        raise ValueError("Presented pixel inspection requires reveal frames")
    if native_trace and not inspect_frames:
        raise ValueError("Native tracing requires frame inspection")
    if native_progress and not native_trace:
        raise ValueError("Native progress requires native frame tracing")
    if "visibility_group_count" in (normal_case or {}) and not inspect_frames:
        raise ValueError(
            "Partial visibility requires frame and background inspection"
        )
    if inspect_frames and (
        cadence not in ("idle", "rapid")
        or snapshot_first
        or normal_case["appearance"] != "line"
    ):
        raise ValueError(
            "Frame inspection requires a static line reference and two redraws"
        )
    if type(snapshot_first) is not bool or (
        snapshot_first and (cadence != "idle" or first_redraw != "idle")
    ):
        raise ValueError(f"Invalid first-frame snapshot: {snapshot_first}")
    if first_redraw not in ("forced", "idle") or (
        first_redraw == "idle" and not cadence
    ):
        raise ValueError(f"Invalid first redraw: {first_redraw}")
    if cadence is not None and (
        meta["phase"] != "SameScene"
        or cadence not in ("rapid", "idle", "orbit")
    ):
        raise ValueError(f"Invalid visibility cadence: {cadence}")
    panel_gate = meta["phase"] == "PanelGate"
    relaxed_visibility = normal_case is not None and meta["phase"] in (
        "Visibility",
        "SameScene",
        "Refresh",
    )
    research = (
        normal_case.get("research", False)
        if normal_case
        else meta["phase"] != "Product"
    )
    if normal_case and normal_case.get("line_reference"):
        os.environ["BD_FILLED_CUBE_L_REFERENCE"] = normal_case[
            "line_reference"
        ]
    if research:
        for key, value in {
            "BACKEND": meta["backend"],
            "MATRIX": int(meta["matrix"]),
            "WIRE_EDGES": int(meta["edges"]),
            "REPLACE_ITEM": int(meta.get("replace_item", False)),
        }.items():
            os.environ["BD_FILLED_CUBE_" + key] = str(value)

    def is_deformable(node_type):
        return node_type.endswith(("DeformableCube", "DeformableSimpleCube"))

    def is_unified(node_type):
        return node_type in ("bdCtrlShp_Cube", "bdCtrlShp_DeformableCube")

    def reference_type(node_type, fill):
        family = "F" if fill else "L"
        kind = "DeformableCube" if is_deformable(node_type) else "Cube"
        return f"bdCtrlShp{family}_{kind}"

    class FillBenchmark(base.CubeBenchmark):
        def _journal(self, status, label, trial=None, **details):
            if normal_case is not None:
                with (output / "attempts.jsonl").open(
                    "a", encoding="utf-8"
                ) as stream:
                    stream.write(
                        json.dumps(
                            {
                                "time": time.time(),
                                **(
                                    {"monotonic": time.monotonic()}
                                    if cadence
                                    else {}
                                ),
                                "status": status,
                                "label": label,
                                "trial": trial,
                                **details,
                            }
                        )
                        + "\n"
                    )

        def _guard(self, check=True):
            if not (relaxed_visibility or panel_gate):
                return super()._guard(check)
            record = super()._guard(check=False)
            record["visible_window"] = (
                self.widget.isVisible() and not self.widget.isMinimized()
            )
            if check:
                assert (
                    record["visible_window"] and record["active_view"]
                ), record
                assert (
                    record["viewport"] == [956, 676]
                    and record["evaluation"][0] == "parallel"
                ), record
                assert not any(
                    record[key]
                    for key in (
                        "cache_enabled",
                        "msaa",
                        "line_aa",
                        "profiler",
                        "hud",
                        "origin_axis",
                    )
                ), record
            return record

        def _activate(self):
            if (relaxed_visibility and not inspect_presented) or panel_gate:
                self.cmds.modelEditor(self.panel, edit=True, activeView=True)
                self.cmds.setFocus(self.panel)
                self.application.processEvents()
                record = self._guard()
                if panel_gate:
                    self.result.setdefault(
                        "panel_gate_activations", []
                    ).append(record)
                return
            # Windows の前面遷移は独立プロセスで行い、標準 runner で pid と active view を照合する。
            if self._guard(check=False)["foreground_valid"]:
                return super()._activate()
            helper = subprocess.Popen(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    "(New-Object -ComObject WScript.Shell).AppActivate("
                    + str(os.getpid())
                    + ")",
                ],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                super()._activate()
            finally:
                if helper.poll() is None:
                    helper.terminate()
                helper.wait(timeout=5)

        def _new_shape(self, parent, mode):
            c = self.cmds
            node_type = self.node_type
            fill = cube_style == "Fill" or (
                cube_style == "Mixed" and len(self.shapes) % 2 == 1
            )
            if cube_style == "Mixed" and not is_unified(node_type):
                node_type = reference_type(node_type, fill)
            shape = (
                super()._new_shape(parent, "curve")
                if node_type == "nurbsCurve"
                else c.createNode(node_type, parent=parent)
            )
            if fill and is_unified(node_type):
                c.setAttr(shape + ".drawStyle", 1)
            c.setAttr(shape + ".overrideEnabled", True)
            c.setAttr(shape + ".overrideRGBColors", True)
            c.setAttr(shape + ".overrideColorRGB", 0.8, 0.25, 0.1)
            return c.ls(shape, long=True)[0]

        def _scene(self, count, label=None):
            self._journal("started", "create_scene", scene=label, count=count)
            scene = super()._scene(count, label)
            if normal_case is not None:
                scene["node_type"] = self.node_type
                scene["mode"] = normal_case["backend"]
                assert (
                    len(set(self.cmds.ls(type=self.node_type, uuid=True)))
                    == count
                )
                if self.node_type == "locator":
                    for key in (
                        "curve_degree",
                        "curve_cvs",
                        "curve_segments",
                        "unique_cube_edges",
                        "curve_history",
                    ):
                        scene[key] = None
            self._journal("finished", "create_scene", scene=label, count=count)
            return scene

        def _pixels(self, label="", view=None):
            view = self.view if view is None else view
            image = self.om.MImage()
            view.readColorBuffer(image, True)
            width, height = image.getSize()
            if label:
                image.writeToFile(str(output / (label + ".png")), "png")
            return ctypes.string_at(image.pixels(), width * height * 4)

        def _record_scene_controls(self, stage):
            super()._record_scene_controls(stage)
            if (
                inspect_frames
                and cadence == "idle"
                and stage == "before_reveal"
                and self.visibility_cycle["cycle"] == 0
            ):
                self._cadence_wait(0, "reference_hidden_wait", 5.0)

        def _refresh(self):
            if inspect_frames:
                self.view.refresh(False, True)
            else:
                super()._refresh()

        def _check_cadence_pixels(
            self, trial, label, reference, changed=False, saved_digest=None
        ):
            digest = saved_digest or hashlib.sha256(self._pixels()).hexdigest()
            matches = (
                (digest != reference) if changed else (digest == reference)
            )
            self._journal(
                "checked",
                label,
                trial,
                hash=digest,
                expected=reference,
                expect_change=changed,
                matches=matches,
            )
            if not matches:
                if saved_digest is None:
                    self._pixels(f"repeat_{trial:02d}_{label}_failed")
                if not changed:
                    try:
                        self._record_recovery(trial, reference)
                    except Exception as error:
                        self._journal(
                            "failed",
                            "recovery_check",
                            trial,
                            error=repr(error),
                        )
                raise AssertionError(
                    f"{label} trial {trial}: {digest}, reference {reference}"
                )

        def _same_scene_reveal(self, trial):
            if cadence:
                self._journal("started", "show", trial)
                before_show = self.posts
            self.cmds.setAttr(self.group + ".visibility", True)
            if cadence:
                self._journal("started", "first_refresh", trial)
                previous_posts = self.posts
            if first_redraw == "idle":
                previous_posts = before_show
                self._wait_for_idle_redraw(before_show, trial)
            else:
                self._refresh()
            if cadence:
                draws = self.posts - previous_posts
                self._journal("finished", "first_refresh", trial, draws=draws)
                assert draws > 0, "No redraw after setting visibility"
            if cadence and not snapshot_first:
                self._check_cadence_pixels(
                    trial, "reveal_pixels", self.result["initial_reveal"]
                )
            visible = self._capture(
                f"repeat_{trial:02d}_visible",
                drawn_since=previous_posts if snapshot_first else None,
            )
            if cadence:
                self._check_cadence_pixels(
                    trial,
                    (
                        "reveal_pixels"
                        if snapshot_first
                        else "visible_capture_pixels"
                    ),
                    self.result["initial_reveal"],
                    saved_digest=visible["rgba_sha256"],
                )
            return visible

        def _record_recovery(self, trial, reference):
            started = time.monotonic()
            for label in ("recovery_next_draw", "recovery_after_1s"):
                if label == "recovery_after_1s":
                    self._cadence_wait(trial, "recovery_wait", 1.0)
                name = f"repeat_{trial:02d}_{label}"
                self._journal("started", label, trial)
                posts = self.posts
                pixels = self._image(name)
                draws = self.posts - posts
                digest = hashlib.sha256(pixels).hexdigest()
                self._journal(
                    "checked",
                    label,
                    trial,
                    hash=digest,
                    expected=reference,
                    matches=digest == reference,
                    draws=draws,
                    elapsed_seconds=time.monotonic() - started,
                    image=name + ".png",
                )
                assert draws > 0, f"No redraw during {label}"

        def _cadence_wait(self, trial, label, seconds, orbit=False):
            self._journal("started", label, trial)
            start = time.monotonic()
            next_orbit = start
            updates = 0
            peak = 0.0
            checked_motion = False
            while True:
                now = time.monotonic()
                elapsed = now - start
                if elapsed >= seconds:
                    break
                if orbit and now >= next_orbit:
                    angle = 12.0 * math.sin(math.pi * elapsed / seconds)
                    self._orbit(angle)
                    self.view.refresh(False, True)
                    updates += 1
                    peak = max(peak, angle)
                    if not checked_motion and elapsed >= seconds / 2:
                        self._check_cadence_pixels(
                            trial,
                            "camera_moved_pixels",
                            self.result["initial_reveal"],
                            changed=True,
                        )
                        checked_motion = True
                    next_orbit = now + 0.10
                self.application.processEvents()
                time.sleep(
                    min(0.016, max(0, seconds - (time.monotonic() - start)))
                )
            if orbit:
                assert checked_motion, "Camera motion was not sampled"
                self._orbit(0)
            if label == "visible_wait":
                self._journal(
                    "observed",
                    "wait_end_buffer",
                    trial,
                    hash=hashlib.sha256(self._pixels()).hexdigest(),
                )
                self._journal("started", "restored_view_refresh", trial)
                posts = self.posts
                self.view.refresh(False, True)
                draws = self.posts - posts
                self._journal(
                    "finished",
                    "restored_view_refresh",
                    trial,
                    draws=draws,
                    panel=self.panel,
                )
                assert draws > 0, "No target-panel redraw after visible wait"
            self._journal(
                "finished",
                label,
                trial,
                seconds=time.monotonic() - start,
                camera_updates=updates,
                peak_degrees=peak,
            )

        def _capture(self, name, blank=False, drawn_since=None):
            state = getattr(self, "visibility_cycle", None)
            if state is not None:
                state["phase"] = (
                    "capturing_blank" if blank else "capturing_visible"
                )
                base._write(output / "visibility_progress.json", state)
            self._journal("started", name)
            if drawn_since is None:
                posts = self.posts
                pixels = self._image(name)
            else:
                # 自然に描かれた対象パネルの同じ MImage を PNG とハッシュに使う。
                posts = drawn_since
                pixels = self._pixels(name)
            interior = None
            if normal_case:
                assert self.posts > posts and [
                    self.view.portWidth(),
                    self.view.portHeight(),
                ] == [956, 676], name
                if blank:
                    # 部分群の空画像は基準像と組にして各個体の画素を照合する。
                    if not getattr(self, "background_group", None) and not (
                        inspect_presented and name.startswith("repeat_")
                    ):
                        assert all(
                            pixels[channel::4]
                            == pixels[channel : channel + 1]
                            * (len(pixels) // 4)
                            for channel in range(3)
                        ), name
                elif normal_case["appearance"] in ("line", "fill"):
                    target = self.transforms[len(self.transforms) // 2]
                    x, y, _ = self.cmds.xform(
                        target, query=True, worldSpace=True, translation=True
                    )
                    interior = self._sample(pixels, x + 0.12, y + 0.17)
                    assert (interior != pixels[:3].hex()) == (
                        normal_case["appearance"] == "fill"
                    ), (name, interior, pixels[:3].hex(), normal_case)
            if blank:
                self.blank_pixels = pixels
            if inspect_frames and name == "initial_scene_initial":
                self.inspection_reference = pixels
            matches_blank = pixels == self.blank_pixels
            if not blank and matches_blank:
                if meta["timing"]:
                    raise RuntimeError("Visible scene is empty: " + name)
                self.result["failures"].append(
                    name + "/visible_scene_is_empty"
                )
            if state is not None:
                state["phase"] = (
                    "blank_captured_waiting_for_reveal"
                    if blank
                    else "visible_captured"
                )
                base._write(output / "visibility_progress.json", state)
            self._journal(
                "finished",
                name,
                draws=self.posts - posts,
                hash=(
                    hashlib.sha256(pixels).hexdigest() if normal_case else None
                ),
                interior=interior,
                background=pixels[:3].hex(),
            )
            return {
                "rgba_sha256": hashlib.sha256(pixels).hexdigest(),
                "size": [self.view.portWidth(), self.view.portHeight()],
                "matches_blank": matches_blank,
            }

        def _image(self, label="", view=None):
            view = self.view if view is None else view
            if panel_gate:
                panel = self._gate_panel(view)
                widget = self.wrap(int(view.widget()), self.QtWidgets.QWidget)
                assert (
                    widget.isVisible() and not widget.window().isMinimized()
                ), panel
                draws = []
                callback = self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                    panel, lambda *_: draws.append(True)
                )
                try:
                    self.application.processEvents()
                    draws.clear()
                    view.refresh(False, True)
                finally:
                    self.om.MMessage.removeCallback(callback)
                assert (
                    draws and view.portWidth() > 0 and view.portHeight() > 0
                ), panel
                self.result.setdefault("panel_gate_draws", []).append(
                    dict(
                        panel=panel,
                        label=label,
                        size=[view.portWidth(), view.portHeight()],
                        draws=len(draws),
                    )
                )
                return self._pixels(label, view)
            self.application.processEvents()
            view.refresh(False, True)
            return self._pixels(label, view)

        def _sample(self, pixels, x, y, view=None):
            view = self.view if view is None else view
            column, row, visible = view.worldToView(self.om.MPoint(x, y, 0))
            assert visible, (x, y)
            index = 4 * (row * view.portWidth() + column)
            return pixels[index : index + 3].hex()

        def _event(self, kind, point, button, buttons):
            widget = self.wrap(int(self.view.widget()), self.QtWidgets.QWidget)
            local = QtCore.QPoint(*point)
            event = QtGui.QMouseEvent(
                kind,
                QtCore.QPointF(local),
                QtCore.QPointF(widget.mapToGlobal(local)),
                button,
                buttons,
                QtCore.Qt.NoModifier,
            )
            self.application.sendEvent(widget, event)
            self.application.processEvents()

        def _point(self, point):
            widget = self.wrap(int(self.view.widget()), self.QtWidgets.QWidget)
            x, y, visible = self.view.worldToView(self.om.MPoint(*point))
            assert visible
            dpr = widget.devicePixelRatioF()
            return round(x / dpr), round(
                (self.view.portHeight() - 1 - y) / dpr
            )

        def _wait_for_idle_redraw(self, before_show, trial):
            # 各イベント処理の直後に対象パネルの postRender を照合する。
            start = time.monotonic()
            source = "setAttr"
            while self.posts == before_show and time.monotonic() - start < 3:
                source = "qt_events"
                self.application.processEvents()
                if self.posts != before_show:
                    break
                source = "maya_idle"
                self.utils.processIdleEvents()
                if self.posts == before_show:
                    time.sleep(0.002)
            draws = self.posts - before_show
            self._journal(
                "observed" if draws == 1 else "invalid",
                "idle_redraw",
                trial,
                draws=draws,
                seconds=time.monotonic() - start,
                source=source,
            )
            if draws != 1:
                # 0回は未描画、2回以上は最初の画像を識別できない。
                self.result["cadence_invalid"] = dict(
                    trial=trial, stage="idle_redraw", draws=draws
                )
                raise RuntimeError(
                    f"Unmeasured first idle frame: {draws} postRender events"
                )

        def _gate_panel(self, view):
            if getattr(self, "gate_aux_widget", None) == int(view.widget()):
                return self.gate_aux_panel
            return self.panel

        def _click(self, x, y, refresh=True):
            self.cmds.select(clear=True)
            if panel_gate:
                panel = self._gate_panel(self.view)
                target = self.wrap(
                    int(self.view.widget()), self.QtWidgets.QWidget
                )
                if int(self.omui.M3dView.active3dView().widget()) != int(
                    self.view.widget()
                ):
                    self.cmds.modelEditor(panel, edit=True, activeView=True)
                    self.cmds.setFocus(panel)
                record = self._guard(check=False)
                assert (
                    record["active_view"]
                    and target.isVisible()
                    and not target.window().isMinimized()
                ), record
                self.result.setdefault("panel_gate_clicks", []).append(
                    dict(panel=panel, x=x, y=y, guard=record)
                )
            if refresh:
                self._refresh()
            point = self._point((x, y, 0))
            self._event(
                QtCore.QEvent.MouseButtonPress,
                point,
                QtCore.Qt.LeftButton,
                QtCore.Qt.LeftButton,
            )
            self._event(
                QtCore.QEvent.MouseButtonRelease,
                point,
                QtCore.Qt.LeftButton,
                QtCore.Qt.NoButton,
            )
            self.utils.processIdleEvents()
            return (
                self.cmds.ls(selection=True, objectsOnly=True, long=True) or []
            )

        def _gate_unified(self):
            c = self.cmds
            name = self.node_type
            self._scene(1, name)
            parent, shape = self.transforms[0], self.shapes[0]
            reference_checks = None
            references = []
            reference_results = meta.get("unified_reference_results")
            if reference_results:
                reference_file = (
                    Path(config["repository_directory"]) / reference_results
                )
                baseline = json.loads(
                    reference_file.read_text(encoding="utf-8")
                )
                if baseline["status"] != "passed":
                    raise ValueError(f"Reference checks failed: {reference_file}")
                reference_checks = baseline["checks"][name]
            else:
                references = [
                    c.createNode(
                        reference_type(name, fill),
                        parent=parent,
                        skipSelect=True,
                    )
                    for fill in (False, True)
                ]
            c.selectMode(object=True)
            c.selectType(allObjects=True)
            c.modelEditor(
                self.panel,
                edit=True,
                manipulators=False,
                displayAppearance="smoothShaded",
            )
            checks = self.result["checks"][name] = {}

            def check(label, actual, expected):
                checks[label] = dict(
                    value=actual,
                    expected=expected,
                    **{"pass": actual == expected},
                )
                if actual != expected:
                    self.result["failures"].append(name + "/" + label)

            for reference in references:
                c.setAttr(reference + ".overrideEnabled", True)
                c.setAttr(reference + ".overrideRGBColors", True)
                c.setAttr(reference + ".overrideColorRGB", 0.8, 0.25, 0.1)
                c.setAttr(reference + ".visibility", False)

            def show_node(node):
                for candidate in [shape, *references]:
                    c.setAttr(candidate + ".visibility", candidate == node)
                c.select(clear=True)

            def capture(label):
                return hashlib.sha256(
                    self._image(f"{name}_{label}")
                ).hexdigest()

            def compare_modes(label):
                expected = []
                for mode, reference in enumerate(references):
                    show_node(reference)
                    # 既存 F 型では透明な面と線の初回合成順が、非表示からの復帰後と異なる場合がある。
                    self._image()
                    c.setAttr(parent + ".visibility", False)
                    self._image()
                    c.setAttr(parent + ".visibility", True)
                    self._image()
                    expected.append(
                        (
                            capture(f"{label}_reference_{mode}"),
                            c.exactWorldBoundingBox(reference),
                        )
                    )
                show_node(shape)
                # 各方向のモード変更で、切り替え前の形状が表示に残らないことを照合する。
                for sequence, mode in enumerate((0, 1, 0, 1)):
                    c.setAttr(shape + ".drawStyle", mode)
                    key = f"{label}_{sequence}"
                    image_key, bounds_key = key + "_image", key + "_bounds"
                    if reference_checks is None:
                        reference_image, reference_bounds = expected[mode]
                    else:
                        reference_image = reference_checks[image_key]["value"]
                        reference_bounds = reference_checks[bounds_key][
                            "value"
                        ]
                    check(image_key, capture(key), reference_image)
                    box = c.exactWorldBoundingBox(shape)
                    check(
                        bounds_key,
                        [round(v, 8) for v in box],
                        [round(v, 8) for v in reference_bounds],
                    )

            check("default_style", c.getAttr(shape + ".drawStyle"), 0)
            compare_modes("default")
            for appearance in ("wireframe", "smoothShaded"):
                c.modelEditor(
                    self.panel, edit=True, displayAppearance=appearance
                )
                for mode in (0, 1):
                    c.setAttr(shape + ".drawStyle", mode)
                    check(
                        f"{appearance}_{mode}_center_pick",
                        self._click(0.14, 0.21),
                        [parent] if mode else [],
                    )
                    check(
                        f"{appearance}_{mode}_edge_pick",
                        self._click(0.5, 0.17),
                        [parent],
                    )
            c.select(clear=True)

            c.setAttr(shape + ".drawStyle", 0)
            line_pixels = capture("before_undo")
            c.undoInfo(stateWithoutFlush=True)
            try:
                c.setAttr(shape + ".drawStyle", 1)
                fill_pixels = capture("before_redo")
                c.undo()
                check("undo_image", capture("undo"), line_pixels)
                c.redo()
                check("redo_image", capture("redo"), fill_pixels)
            finally:
                c.undoInfo(stateWithoutFlush=False)

            for node in [shape, *references]:
                for attribute, value in {
                    "wide": True,
                    "wideWidth": 0.15,
                    "part": True,
                    "partShape": 6,
                    "fin": True,
                    "finOffsetH": 0.7,
                    "guideLine": True,
                    "offsetLine": True,
                    "geoOffsetX": 0.5,
                    "offset1P": 0.8,
                    "drawOnTop": True,
                    "transparency": 0.35,
                }.items():
                    c.setAttr(node + "." + attribute, value)
                # 線幅の値を変えても、塗りつぶしの補助線は既存の固定幅を使う。
                if c.attributeQuery("drawWidth", node=node, exists=True):
                    c.setAttr(node + ".drawWidth", 2.5)
                if is_deformable(name):
                    c.setAttr(
                        node + ".deformMatrix",
                        -1.2,
                        0,
                        0,
                        0,
                        0,
                        1.3,
                        0,
                        0,
                        0,
                        0,
                        1,
                        0,
                        0.25,
                        0,
                        0,
                        1,
                        type="matrix",
                    )
            compare_modes("adjusted")
            c.setAttr(parent + ".visibility", False)
            hidden = capture("hidden")
            c.setAttr(shape + ".drawStyle", 0)
            check("hidden_switch", capture("hidden_switch"), hidden)
            c.setAttr(parent + ".visibility", True)
            compare_modes("revealed")

        def _gate(self):
            c = self.cmds
            prefix = self.node_type
            self._scene(1, prefix)
            parent, shape = self.transforms[0], self.shapes[0]
            c.selectMode(object=True)
            c.selectType(allObjects=True)
            c.modelEditor(self.panel, edit=True, manipulators=False)
            observations = self.result["checks"][prefix] = {}

            def check(label, value, expected):
                observations[label] = {
                    "value": value,
                    "expected": expected,
                    "pass": value == expected,
                }
                if value != expected:
                    self.result["failures"].append(prefix + "/" + label)

            check(
                "deformMatrix",
                c.attributeQuery("deformMatrix", node=shape, exists=True),
                meta["matrix"] and is_deformable(self.node_type),
            )
            for appearance in ("smoothShaded", "wireframe"):
                c.select(clear=True)
                c.modelEditor(
                    self.panel, edit=True, displayAppearance=appearance
                )
                pixels = self._image(prefix + "_" + appearance)
                bg = self._sample(pixels, -1, -1)
                center = self._sample(pixels, 0.14, 0.21)
                edges_only = meta["edges"] and appearance == "wireframe"
                check(
                    appearance + "_center_is_surface",
                    center != bg,
                    not edges_only,
                )
                check(
                    appearance + "_center_pick",
                    self._click(0.14, 0.21),
                    [] if edges_only else [parent],
                )
                check(
                    appearance + "_outside_pick", self._click(0.75, 0.25), []
                )
                if edges_only:
                    check(
                        "wire_edge_pick",
                        self._click(0.5, 0.17),
                        [parent],
                    )
                c.select(clear=True)
                c.setAttr(parent + ".scaleX", -1)
                mirrored = self._image(prefix + "_" + appearance + "_mirrored")
                check(
                    appearance + "_mirrored_color",
                    self._sample(mirrored, 0.14, 0.21),
                    center,
                )
                c.setAttr(parent + ".scaleX", 1)
            c.modelEditor(
                self.panel,
                edit=True,
                displayAppearance="smoothShaded",
                polymeshes=True,
            )
            c.select(clear=True)
            reference = self._image()
            normal = self._sample(reference, 0, 0)
            for direction, rotation in (
                ("front", (0, 0, 0)),
                ("back", (0, 180, 0)),
                ("left", (0, 90, 0)),
                ("right", (0, -90, 0)),
                ("top", (90, 0, 0)),
                ("bottom", (-90, 0, 0)),
            ):
                c.setAttr(parent + ".rotate", *rotation)
                pixels = self._image()
                check(
                    "face_" + direction,
                    self._sample(pixels, 0.14, 0.21),
                    normal,
                )
            c.setAttr(parent + ".rotate", 0, 0, 0)
            camera_shape = self.view.getCamera().fullPathName()
            c.setAttr(camera_shape + ".orthographic", False)
            c.setAttr(self.camera + ".translate", 0, 0, 0)
            for sign in (1, -1):
                c.setAttr(parent + ".scaleX", sign)
                inside = self._image(prefix + "_inside_" + str(sign))
                check(
                    "inside_empty_" + str(sign),
                    inside[0::4].count(inside[0]) == len(inside) // 4
                    and inside[1::4].count(inside[1]) == len(inside) // 4
                    and inside[2::4].count(inside[2]) == len(inside) // 4
                    and inside[:3].hex() == bg,
                    True,
                )
            c.setAttr(parent + ".scaleX", 1)
            c.setAttr(camera_shape + ".orthographic", True)
            self._orbit(0)
            c.setAttr(shape + ".overrideColorRGB", 0.1, 0.7, 0.25)
            check(
                "override_color_changed",
                self._sample(self._image(), 0, 0) != normal,
                True,
            )
            c.setAttr(shape + ".overrideColorRGB", 0.8, 0.25, 0.1)
            c.select(parent)
            selected = self._sample(self._image(), 0, 0)
            check("selected_changes_color", selected != normal, True)
            second_window = c.window(widthHeight=(470, 360))
            c.paneLayout()
            other = c.modelPanel(camera=self.camera, menuBarVisible=False)
            c.modelEditor(
                other,
                edit=True,
                rendererName="vp2Renderer",
                allObjects=False,
                pluginShapes=True,
                locators=True,
                displayAppearance="smoothShaded",
                grid=False,
                headsUpDisplay=False,
                manipulators=False,
                selectionHiliteDisplay=False,
            )
            c.showWindow(second_window)
            other_view = self.omui.M3dView.getM3dViewFromModelPanel(other)
            if panel_gate:
                self.gate_aux_panel = other
                self.gate_aux_widget = int(other_view.widget())
            for turn in range(2):
                check(
                    "highlight_off_panel_" + str(turn),
                    self._sample(
                        self._image(view=other_view), 0, 0, other_view
                    ),
                    normal,
                )
                check(
                    "highlight_on_panel_" + str(turn),
                    self._sample(self._image(), 0, 0),
                    selected,
                )
            c.select(clear=True)
            c.modelEditor(other, edit=True, displayAppearance="wireframe")
            main_view = self.view
            for turn in range(2):
                shaded = self._image()
                wired = self._image(view=other_view)
                check(
                    "two_shaded_face_" + str(turn),
                    self._sample(shaded, 0.14, 0.21),
                    normal,
                )
                check(
                    "two_wire_face_" + str(turn),
                    self._sample(wired, 0.14, 0.21, other_view)
                    != self._sample(wired, -1, -1, other_view),
                    not meta["edges"],
                )
                c.setFocus(self.panel)
                check(
                    "two_shaded_pick_" + str(turn),
                    self._click(0.14, 0.21, refresh=False),
                    [parent],
                )
                self._image()
                c.setFocus(other)
                self.view = other_view
                try:
                    check(
                        "two_wire_pick_" + str(turn),
                        self._click(0.14, 0.21, refresh=False),
                        [] if meta["edges"] else [parent],
                    )
                finally:
                    self.view = main_view
                c.select(clear=True)
            c.deleteUI(second_window, window=True)
            if panel_gate:
                self.gate_aux_widget = None
            self._activate()
            c.select(clear=True)
            plate = c.polyCube(
                width=2, height=2, depth=0.1, constructionHistory=False
            )[0]
            c.setAttr(plate + ".translateZ", 2)
            c.select(clear=True)
            c.setAttr(shape + ".visibility", False)
            plate_color = self._sample(self._image(), 0, 0)
            c.setAttr(shape + ".visibility", True)
            check(
                "occluded_by_mesh",
                self._sample(self._image(), 0, 0),
                plate_color,
            )
            c.setAttr(plate + ".translateZ", -2)
            check(
                "in_front_of_mesh", self._sample(self._image(), 0, 0), normal
            )
            c.delete(plate)
            if c.attributeQuery("deformMatrix", node=shape, exists=True):
                matrix_plug = shape + ".deformMatrix"
                selection = self.om.MSelectionList()
                selection.add(shape)
                dag = self.om.MFnDagNode(selection.getDagPath(0))

                def local_x_bounds():
                    bounds = dag.boundingBox
                    return [round(bounds.min.x, 4), round(bounds.max.x, 4)]

                unconnected = self._image()
                local = self.om.MTransformationMatrix()
                local.setTranslation(
                    self.om.MVector(1.1, 0, 0), self.om.MSpace.kTransform
                )
                c.setAttr(matrix_plug, *local.asMatrix(), type="matrix")
                direct = self._image()
                check(
                    "matrix_direct_face",
                    self._sample(direct, 1.1, 0),
                    normal,
                )
                check(
                    "matrix_direct_cleared_old_face",
                    self._sample(direct, 0, 0),
                    self._sample(unconnected, -1, -1),
                )
                check("matrix_direct_bounds", local_x_bounds(), [0.6, 1.6])
                c.undo()
                check("matrix_undo_image", self._image() == unconnected, True)
                check("matrix_undo_bounds", local_x_bounds(), [-0.5, 0.5])

                driver = c.createNode("transform")
                c.connectAttr(driver + ".matrix", matrix_plug)
                c.setAttr(driver + ".translateX", 1.1)
                c.select(clear=True)
                moved = self._image(prefix + "_moved")
                check("matrix_moved_face", self._sample(moved, 1.1, 0), normal)
                check(
                    "matrix_cleared_old_face",
                    self._sample(moved, 0, 0),
                    self._sample(moved, -1, -1),
                )
                check(
                    "matrix_moved_pick",
                    self._click(1.1, 0),
                    [parent],
                )
                check("matrix_old_pick", self._click(0, 0), [])
                check(
                    "matrix_local_bounds",
                    local_x_bounds(),
                    [0.6, 1.6],
                )
                width_plug = camera_shape + ".orthographicWidth"
                old_width = c.getAttr(width_plug)
                c.select(parent)
                c.viewFit(self.camera, fitFactor=0.7, animate=False)
                self._image()
                px, py, visible = self.view.worldToView(
                    self.om.MPoint(1.1, 0.0, 0.0)
                )
                check(
                    "matrix_frame_center",
                    visible
                    and abs(px - self.view.portWidth() / 2) < 3
                    and abs(py - self.view.portHeight() / 2) < 3,
                    True,
                )
                c.select(clear=True)
                c.setAttr(width_plug, old_width)
                self._orbit(0)
                c.setAttr(driver + ".translateX", 0)
                c.setAttr(camera_shape + ".orthographic", False)
                c.setAttr(self.camera + ".translate", 0, 0, 0)
                for local, world in ((-1, 1), (-1, -1), (1, -1)):
                    c.setAttr(driver + ".scaleX", local)
                    c.setAttr(parent + ".scaleX", world)
                    pixels = self._image()
                    check(
                        f"inside_matrix_{local}_parent_{world}",
                        all(
                            pixels[channel::4]
                            == bytes(
                                [int(bg[2 * channel : 2 * channel + 2], 16)]
                            )
                            * (len(pixels) // 4)
                            for channel in range(3)
                        ),
                        True,
                    )
                c.setAttr(parent + ".scaleX", 1)
                c.setAttr(camera_shape + ".orthographic", True)
                self._orbit(0)
                c.disconnectAttr(driver + ".matrix", matrix_plug)
            if meta["phase"] == "Product" and c.attributeQuery(
                "geoOffsetX", node=shape, exists=True
            ):
                self._gate_static_shapes(parent, shape, check)
            if meta["phase"] == "Product":
                draw_settings = {
                    name
                    for name in ("drawOnTop", "transparency")
                    if c.attributeQuery(name, node=shape, exists=True)
                }
                expected = meta.get("expected_draw_settings")
                if expected is not None:
                    check(
                        "registered_draw_settings",
                        sorted(draw_settings),
                        [] if "SimpleCube" in prefix else sorted(expected),
                    )
                if "drawOnTop" in draw_settings:
                    self._gate_display_settings(
                        parent, shape, check, "transparency" in draw_settings
                    )
            self._mixed_culling(parent, normal, check)
            base._write(output / "results.json", self.result)

        def _gate_static_shapes(self, parent, shape, check):
            c = self.cmds

            def set_shape(attribute, value):
                c.setAttr(f"{shape}.{attribute}", value)

            def paint():
                c.select(clear=True)
                return self._image()

            def check_pixel(label, pixels, x, y, color):
                check(label, self._sample(pixels, x, y), color)

            def has_stroke(pixels, x, y):
                # 1px 線を探す範囲は、投影座標の丸め誤差を含む。
                px, py, visible = self.view.worldToView(
                    self.om.MPoint(x, y, 0)
                )
                assert visible
                width = self.view.portWidth()
                offsets = (
                    4 * (row * width + col)
                    for row in range(py - 2, py + 3)
                    for col in range(px - 2, px + 3)
                )
                return any(pixels[i : i + 3] == normal_rgb for i in offsets)

            initial = paint()
            normal = self._sample(initial, 0, 0)
            normal_rgb = bytes.fromhex(normal)
            background = self._sample(initial, -1.3, -1.3)
            set_shape("geoOffsetX", 1.1)
            offset = paint()
            check_pixel("static_offset_face", offset, 1.1, 0, normal)
            check_pixel("static_offset_old_face", offset, 0, 0, background)
            check("static_offset_pick", self._click(1.1, 0.2), [parent])
            check("static_offset_old_pick", self._click(0, 0.2), [])

            set_shape("offsetLine", True)
            check("offset_line_visible", has_stroke(paint(), 0.26, 0), True)
            check("offset_line_pick", self._click(0.26, 0), [parent])
            if c.attributeQuery("deformMatrix", node=shape, exists=True):
                driver = c.createNode("transform", skipSelect=True)
                matrix = f"{shape}.deformMatrix"
                frame = c.currentTime(query=True)
                c.connectAttr(f"{driver}.matrix", matrix)
                c.setKeyframe(
                    driver, attribute="translateY", time=frame, value=0
                )
                c.setKeyframe(
                    driver, attribute="translateY", time=frame + 5, value=0.65
                )
                c.currentTime(frame + 5)
                deformed = paint()
                check_pixel(
                    "static_deformed_face", deformed, 1.1, 0.65, normal
                )
                check(
                    "static_deformed_line",
                    has_stroke(deformed, 0.26, 0.65),
                    True,
                )
                check(
                    "static_deformed_pick", self._click(0.26, 0.65), [parent]
                )
                c.currentTime(frame)
                c.disconnectAttr(f"{driver}.matrix", matrix)
                c.delete(driver)
            set_shape("offsetLine", False)
            set_shape("geoOffsetX", 0)
            check("static_offset_restore", paint() == initial, True)

            set_shape("wide", True)
            set_shape("wideWidth", 0.4)
            wide = paint()
            check_pixel("wide_hole", wide, 0.12, 0.16, background)
            check("wide_hole_pick", self._click(0.12, 0.16), [])
            check_pixel("wide_band", wide, 0.44, 0.16, normal)
            check("wide_band_pick", self._click(0.44, 0.16), [parent])
            set_shape("guideLine", True)
            check("wide_guide_line", has_stroke(paint(), 0.12, 0), True)
            set_shape("guideLine", False)
            set_shape("wideWidth", 0)
            edges = paint()
            check_pixel("wide_zero_hole", edges, 0.44, 0.16, background)
            check("wide_zero_edge", has_stroke(edges, 0.5, 0.16), True)
            check("wide_zero_edge_pick", self._click(0.5, 0.16), [parent])
            set_shape("wideWidth", 1.1)
            check_pixel("wide_closed_hole", paint(), 0.12, 0.16, normal)
            set_shape("wide", False)
            set_shape("wideWidth", 0.05)

            set_shape("fin", True)
            fin_front = paint()
            check_pixel("fin_front", fin_front, 0.13, 0.75, normal)
            check_pixel("fin_front_side", fin_front, -0.36, 0.85, normal)
            check("fin_pick", self._click(0.13, 0.75), [parent])
            c.setAttr(f"{parent}.rotateY", 180)
            check_pixel("fin_back", paint(), 0.13, 0.75, normal)
            c.setAttr(f"{parent}.rotateY", 0)
            set_shape("finScaleW", 0)
            check("fin_collapsed_line", has_stroke(paint(), 0, 0.75), True)
            set_shape("finScaleW", 1)
            set_shape("fin", False)

            c.setAttr(f"{parent}.rotate", 12, -18, 0)
            body = paint()
            set_shape("part", True)
            set_shape("partOffset", 0.45)
            set_shape("partSize", 2)
            for part in range(11):
                set_shape("partShape", part)
                check(f"part_{part}_visible", paint() != body, True)
            c.setAttr(f"{parent}.rotate", 0, 0, 0)
            set_shape("partShape", 6)
            check_pixel("part_cube_face", paint(), 0.95, 0, normal)
            check("part_cube_pick", self._click(0.95, 0), [parent])
            set_shape("wide", True)
            set_shape("wideWidth", 0.4)
            wide_part = paint()
            check_pixel("wide_part_hole", wide_part, 0.12, 0.16, background)
            check_pixel("wide_part_cube_face", wide_part, 0.95, 0, normal)
            check("wide_part_cube_pick", self._click(0.95, 0), [parent])
            set_shape("wide", False)
            set_shape("wideWidth", 0.05)
            set_shape("part", False)
            set_shape("partOffset", 0)
            set_shape("partSize", 1)
            set_shape("partShape", 0)
            check("static_restore_default", paint() == initial, True)

        def _gate_display_settings(
            self, parent, shape, check, has_transparency
        ):
            c = self.cmds
            on_top = shape + ".drawOnTop"
            transparency = shape + ".transparency"
            face = (0.95, 0.17)
            line = (0.23, 0.0)
            initial_time = c.currentTime(query=True)
            plate = c.ls(
                c.polyCube(
                    width=3.6, height=2.4, depth=0.1, constructionHistory=False
                )[0],
                long=True,
            )[0]

            def paint(label=None):
                c.select(clear=True)
                return self._image(label and f"{self.node_type}_{label}")

            def color(pixels):
                return self._sample(pixels, *face)

            def distance(first, second):
                return sum(
                    abs(a - b)
                    for a, b in zip(
                        bytes.fromhex(first), bytes.fromhex(second)
                    )
                )

            def fades(colors, background):
                contrast = [distance(sample, background) for sample in colors]
                return all(a > b + 2 for a, b in zip(contrast, contrast[1:]))

            def line_pixels(pixels):
                x, y, visible = self.view.worldToView(self.om.MPoint(*line, 0))
                assert visible, line
                width = self.view.portWidth()
                return {
                    pixels[i : i + 3]
                    for i in (
                        4 * (row * width + x) for row in range(y - 2, y + 3)
                    )
                }

            try:
                check("draw_on_top_default", c.getAttr(on_top), False)
                c.setAttr(shape + ".geoOffsetX", 0.95)
                c.setAttr(shape + ".offsetLine", True)
                c.setAttr(plate + ".translateZ", 2)
                c.setAttr(parent + ".translateZ", 3)
                front = paint("display_physical_front")
                c.select(parent)
                selected_front = color(self._image())
                c.setAttr(parent + ".translateZ", 0)
                bounds = c.exactWorldBoundingBox(shape)
                c.setAttr(shape + ".visibility", False)
                mesh = paint("display_mesh_only")
                c.setAttr(shape + ".visibility", True)
                ordinary = paint()
                check("draw_on_top_off_face", color(ordinary), color(mesh))
                check(
                    "draw_on_top_off_line",
                    line_pixels(ordinary) == line_pixels(mesh),
                    True,
                )
                check(
                    "draw_on_top_front_reference",
                    color(front) != color(mesh),
                    True,
                )
                check(
                    "draw_on_top_line_reference",
                    bool(line_pixels(front) - line_pixels(mesh)),
                    True,
                )

                c.setAttr(on_top, True)
                top = paint("display_on_top")
                check("draw_on_top_face", color(top), color(front))
                check(
                    "draw_on_top_line",
                    line_pixels(top) == line_pixels(front),
                    True,
                )
                c.select(parent)
                check(
                    "draw_on_top_highlight",
                    color(self._image()),
                    selected_front,
                )
                check("draw_on_top_occluded_pick", self._click(*face), [plate])
                check(
                    "draw_on_top_occluded_line_pick",
                    self._click(*line),
                    [plate],
                )
                c.setAttr(plate + ".visibility", False)
                check("draw_on_top_clear_pick", self._click(*face), [parent])
                check(
                    "draw_on_top_clear_line_pick", self._click(*line), [parent]
                )
                c.setAttr(plate + ".visibility", True)
                check(
                    "draw_on_top_bounds",
                    c.exactWorldBoundingBox(shape),
                    bounds,
                )
                c.setAttr(on_top, False)
                check("draw_on_top_restore", color(paint()), color(mesh))
                self._gate_draw_animation(
                    parent,
                    on_top,
                    face,
                    (0, 1, 0),
                    (color(mesh), color(front), color(mesh)),
                    check,
                )

                if not has_transparency:
                    return
                check("transparency_default", c.getAttr(transparency), 0.0)
                c.setAttr(parent + ".translateZ", 3)
                amounts = (0.0, 0.25, 0.5, 0.75, 1.0)
                ramp = {}
                for amount in amounts:
                    c.setAttr(transparency, amount)
                    ramp[amount] = paint()
                display_samples = self.result.setdefault(
                    "display_samples", {}
                )[self.node_type] = {
                    "mesh": color(mesh),
                    "transparency_on_mesh": {
                        amount: color(image) for amount, image in ramp.items()
                    },
                }
                # VP2 の色管理を含めた実画素が、順に背面メッシュの色へ近づくことを確認する。
                check(
                    "transparency_ramp",
                    fades(
                        display_samples["transparency_on_mesh"].values(),
                        color(mesh),
                    ),
                    True,
                )
                check("transparency_one_face", color(ramp[1.0]), color(mesh))
                check(
                    "transparency_one_line",
                    line_pixels(ramp[1.0]) == line_pixels(mesh),
                    True,
                )
                check(
                    "transparency_half_line",
                    line_pixels(ramp[0.5])
                    not in (line_pixels(mesh), line_pixels(front)),
                    True,
                )
                c.setAttr(transparency, 0.5)
                check("transparency_half_pick", self._click(*face), [parent])
                check(
                    "transparency_half_line_pick", self._click(*line), [parent]
                )
                c.setAttr(transparency, 1.0)
                c.select(parent)
                check(
                    "transparency_one_selected",
                    color(self._image()),
                    color(mesh),
                )
                check("transparency_one_pick", self._click(*face), [plate])
                check(
                    "transparency_one_line_pick", self._click(*line), [plate]
                )
                c.setAttr(plate + ".visibility", False)
                check("transparency_one_empty_pick", self._click(*face), [])
                empty = color(paint())
                c.setAttr(transparency, 0.5)
                half_on_empty = color(paint())
                display_samples.update(
                    empty=empty, half_on_empty=half_on_empty
                )
                check(
                    "transparency_two_backgrounds", empty != color(mesh), True
                )
                check(
                    "transparency_half_blends_over_empty",
                    2
                    < distance(half_on_empty, empty)
                    < distance(color(front), empty) - 2,
                    True,
                )
                check(
                    "transparency_half_uses_background",
                    half_on_empty != color(ramp[0.5]),
                    True,
                )
                c.setAttr(plate + ".visibility", True)

                c.setAttr(parent + ".translateZ", 0)
                c.setAttr(transparency, 0.5)
                check(
                    "transparency_half_occluded", color(paint()), color(mesh)
                )
                c.setAttr(on_top, True)
                top_ramps = {}
                half_lines = {}
                for pose, z in (("front", 3), ("behind", 0)):
                    c.setAttr(parent + ".translateZ", z)
                    samples = top_ramps[pose] = {}
                    for amount in amounts:
                        c.setAttr(transparency, amount)
                        is_behind_half = pose == "behind" and amount == 0.5
                        pixels = paint(
                            "display_transparent_on_top"
                            if is_behind_half
                            else None
                        )
                        samples[amount] = color(pixels)
                        if amount == 0.5:
                            half_lines[pose] = line_pixels(pixels)
                    check(
                        f"transparency_on_top_{pose}_ramp",
                        fades(samples.values(), color(mesh)),
                        True,
                    )
                    check(
                        f"transparency_on_top_{pose}_opaque",
                        samples[0.0],
                        color(front),
                    )
                    check(
                        f"transparency_on_top_{pose}_invisible",
                        samples[1.0],
                        color(mesh),
                    )
                display_samples["transparency_on_top_mesh"] = top_ramps
                top_behind = top_ramps["behind"]
                display_samples["half_on_top"] = top_behind[0.5]
                check(
                    "transparency_on_top_front_behind_parity",
                    top_behind,
                    top_ramps["front"],
                )
                check(
                    "transparency_on_top_line_front_behind_parity",
                    half_lines["behind"] == half_lines["front"],
                    True,
                )
                check(
                    "transparency_half_on_top",
                    top_behind[0.5],
                    color(ramp[0.5]),
                )
                check(
                    "transparency_half_on_top_line",
                    half_lines["behind"] == line_pixels(ramp[0.5]),
                    True,
                )
                c.setAttr(transparency, 0.5)
                check(
                    "transparency_half_on_top_occluded_pick",
                    self._click(*face),
                    [plate],
                )
                c.setAttr(transparency, 1.0)
                check("transparency_one_on_top", color(paint()), color(mesh))
                check(
                    "transparency_one_on_top_pick", self._click(*face), [plate]
                )
                check(
                    "transparency_bounds",
                    c.exactWorldBoundingBox(shape),
                    bounds,
                )
                c.setAttr(transparency, 0.0)
                self._gate_draw_animation(
                    parent,
                    transparency,
                    face,
                    (0.0, 1.0, 0.5),
                    (top_behind[0.0], top_behind[1.0], top_behind[0.5]),
                    check,
                )
                c.setAttr(on_top, False)
                c.setAttr(parent + ".translateZ", 3)
                check("transparency_restore", color(paint()), color(front))
                c.setAttr(transparency, 0.5)
                c.setAttr(shape + ".fin", True)
                fin_front = self._sample(paint(), 1.08, 0.75)
                c.setAttr(parent + ".rotateY", 180)
                fin_back = self._sample(paint(), -1.08, 0.75)
                display_samples.update(fin_front=fin_front, fin_back=fin_back)
                body_rgb = bytes.fromhex(color(ramp[0.5]))
                for side, fin_color in (
                    ("front", fin_front),
                    ("back", fin_back),
                ):
                    fin_rgb = bytes.fromhex(fin_color)
                    # Maya 2026 の 8 bit 出力で観測した差に合わせ、各成分に 1 階調を許容する。
                    check(
                        f"transparency_fin_{side}",
                        all(
                            abs(a - b) <= 1 for a, b in zip(fin_rgb, body_rgb)
                        ),
                        True,
                    )
            finally:
                c.setAttr(on_top, False)
                if has_transparency:
                    c.setAttr(transparency, 0.0)
                    c.setAttr(shape + ".fin", False)
                    c.setAttr(parent + ".rotateY", 0)
                c.setAttr(parent + ".translateZ", 0)
                c.setAttr(shape + ".offsetLine", False)
                c.setAttr(shape + ".geoOffsetX", 0)
                c.setAttr(shape + ".visibility", True)
                c.delete(plate)
                c.currentTime(initial_time)
                c.select(clear=True)

        def _gate_draw_animation(
            self, parent, plug, point, values, colors, check
        ):
            c = self.cmds
            name = plug.rsplit(".", 1)[1]
            translate = parent + ".translateY"
            cache._playback_range(c, 4)
            # 画素サンプルは面の内側のまま、親の移動も同時にキャッシュさせる。
            for frame, value in ((1, 0), (3, 0.02), (4, 0)):
                c.setKeyframe(
                    translate, time=frame, value=value, outTangentType="step"
                )
            frames = (2, 3, 4)
            expected = dict(zip(frames, colors))
            try:
                for source in ("direct", "connected"):
                    driver = None
                    target = plug
                    if source == "connected":
                        driver = c.createNode("network", skipSelect=True)
                        kind = "bool" if name == "drawOnTop" else "float"
                        c.addAttr(
                            driver,
                            longName="value",
                            attributeType=kind,
                            keyable=True,
                        )
                        target = driver + ".value"
                        c.connectAttr(target, plug)
                    try:
                        for frame, value in zip((1, 3, 4), values):
                            c.setKeyframe(
                                target,
                                time=frame,
                                value=value,
                                outTangentType="step",
                            )
                        c.select(clear=True)
                        for mode in ("off", "evaluation"):
                            label = f"{name}_{source}_{mode}"
                            cache._configure_cache(self, mode, "syncOnly")
                            self._activate()
                            if mode == "evaluation":
                                c.currentTime(1)
                                self._refresh()
                                c.play(forward=True, wait=True)
                            c.currentTime(1)
                            self._refresh()
                            if mode == "evaluation":
                                check(
                                    label + "_covered",
                                    cache._covered(
                                        cache._cache_state(self), frames
                                    ),
                                    True,
                                )
                            observed = {}

                            def posted(*_):
                                frame = int(c.currentTime(query=True))
                                if frame in expected:
                                    observed[frame] = self._sample(
                                        self._pixels(), *point
                                    )

                            callback = self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                                self.panel, posted
                            )
                            try:
                                c.play(forward=True, wait=True)
                            finally:
                                self.om.MMessage.removeCallback(callback)
                            check(label + "_pixels", observed, expected)
                    finally:
                        cache._configure_cache(self, "off", "syncOnly")
                        curves = (
                            c.listConnections(
                                target,
                                source=True,
                                destination=False,
                                type="animCurve",
                            )
                            or []
                        )
                        for node in [*curves, driver]:
                            if node and c.objExists(node):
                                c.delete(node)
                        c.setAttr(plug, values[0])
            finally:
                curves = (
                    c.listConnections(
                        translate,
                        source=True,
                        destination=False,
                        type="animCurve",
                    )
                    or []
                )
                for curve in curves:
                    if c.objExists(curve):
                        c.delete(curve)
                c.setAttr(translate, 0)

        def _mixed_culling(self, parent, normal, check):
            c = self.cmds
            other = c.createNode(
                "transform", parent=self.group, skipSelect=True
            )
            self._new_shape(other, self.config["mode"])
            c.setAttr(parent + ".translateX", -1.4)
            c.setAttr(other + ".translateX", 1.4)
            c.setAttr(other + ".scaleX", -1)
            c.select(clear=True)
            outside = self._image()
            bg = bytes.fromhex(self._sample(outside, 0, 0))
            for x in (-1.4, 1.4):
                check(
                    f"mixed_outside_{x}", self._sample(outside, x, 0), normal
                )
            camera = self.view.getCamera().fullPathName()
            c.setAttr(camera + ".orthographic", False)
            try:
                for turn, x in enumerate((-1.4, 1.4, -1.4, 0.0)):
                    if x == 0.0:
                        # 逆向きの両個体が同じ画角を覆い、同じバッチになり得る状態で描く。
                        c.setAttr(parent + ".translateX", -0.1)
                        c.setAttr(other + ".translateX", 0.1)
                    c.setAttr(self.camera + ".translate", x, 0, 0)
                    pixels = self._image(
                        self.node_type + f"_mixed_inside_{turn}"
                    )
                    check(
                        f"mixed_inside_{turn}",
                        all(
                            pixels[channel::4]
                            == bytes([value]) * (len(pixels) // 4)
                            for channel, value in enumerate(bg)
                        ),
                        True,
                    )
            finally:
                c.setAttr(camera + ".orthographic", True)
                self._orbit(0)
                c.setAttr(parent + ".translateX", 0)
                c.delete(other)

        def _drag(self, target, label, *, immediate=False):
            c = self.cmds
            c.select(target)
            c.setToolTo("moveSuperContext")
            c.manipMoveContext("Move", edit=True, mode=2)
            c.modelEditor(self.panel, edit=True, manipulators=True)
            self._activate()
            self._refresh()
            pivot = self._point(
                c.xform(target, query=True, worldSpace=True, rotatePivot=True)
            )
            initial = tuple(c.getAttr(target + ".translate")[0])
            left, no = QtCore.Qt.LeftButton, QtCore.Qt.NoButton
            event = QtCore.QEvent

            def move(start, positions):
                self._event(event.MouseButtonPress, start, left, left)
                posts = self.posts
                begin = time.perf_counter()
                for position in positions:
                    self._event(event.MouseMove, position, no, left)
                elapsed = time.perf_counter() - begin
                drawn = self.posts - posts
                self._event(event.MouseButtonRelease, positions[-1], left, no)
                delta = [
                    v - i
                    for v, i in zip(
                        c.getAttr(target + ".translate")[0], initial
                    )
                ]
                c.setAttr(target + ".translate", *initial)
                c.select(target)
                self._refresh()
                return elapsed, drawn, delta

            for offset in (25, 18, 34, 12, 45, 55):
                handle = (pivot[0] + offset, pivot[1])
                _, _, delta = move(handle, [(handle[0] + 40, handle[1])])
                if (
                    abs(delta[0]) > 0.1
                    and max(abs(v) for v in delta[1:]) < 1e-7
                ):
                    break
            else:
                raise RuntimeError("X Move handle: " + label)
            positions = [
                (handle[0] + round(50 * math.sin(i * 0.15)), handle[1])
                for i in range(1, self.config["frames"] + 1)
            ]
            samples = []
            move(handle, positions)
            for trial in range(1, self.config["trials"] + 1):
                self._journal("started", label, trial)
                if immediate:
                    c.currentTime(1)
                    self._refresh()
                    c.play(forward=True, wait=True)
                before = self._guard()
                elapsed, drawn, delta = move(handle, positions)
                after = self._guard()
                assert (
                    drawn == len(positions)
                    and abs(delta[0]) > 0.1
                    and max(map(abs, delta[1:])) < 1e-7
                ), (label, drawn, delta)
                assert before["selection"] == after["selection"] == [target]
                samples.append(
                    {
                        "ms": 1000 * elapsed / len(positions),
                        "draws": drawn,
                        "delta": delta,
                    }
                )
                self._journal("finished", label, trial, sample=samples[-1])
            c.select(clear=True)
            c.modelEditor(self.panel, edit=True, manipulators=False)
            c.setToolTo("selectSuperContext")
            self._refresh()
            self._record(
                label,
                samples,
                {"pivot": pivot, "handle": handle, "moves": len(positions)},
            )

        def _record(self, label, samples, details):
            self.result["measurements"][label] = {
                "viewport": [self.view.portWidth(), self.view.portHeight()],
                "median_ms": statistics.median(s["ms"] for s in samples),
                "samples": samples,
                **details,
            }
            if getattr(self, "wire_reference", None):
                self.result["measurements"][label][
                    "wire_reference"
                ] = self.wire_reference
            base._write(output / "results.json", self.result)

        def _play(self, label, mode, condition):
            c = self.cmds
            frames = list(range(2, config["frames"] + 1))
            sample_frames = [2, config["frames"] // 2, config["frames"]]
            expected = {}
            for frame in sample_frames:
                c.currentTime(frame)
                pixels = self._image()
                expected[frame] = hashlib.sha256(pixels).hexdigest()
                if (
                    isinstance(condition, int)
                    and frame == frames[-1]
                    and self.appearance == "smoothShaded"
                    and cube_style not in ("Line", "Mixed")
                ):
                    # 親の移動とは別に、変形を受けた個体の面幅が増えたことを検出する。
                    for index in sorted(
                        {
                            0,
                            len(self.transforms) - 1,
                            max(0, condition - 1),
                            min(condition, len(self.transforms) - 1),
                        }
                    ):
                        x, y, _ = c.xform(
                            self.transforms[index],
                            query=True,
                            worldSpace=True,
                            translation=True,
                        )
                        background = pixels[:3].hex()
                        assert self._sample(pixels, x, y) != background, (
                            label,
                            index,
                            "missing",
                        )
                        assert (
                            self._sample(pixels, x + 0.635, y) != background
                        ) == (index < condition), (
                            label,
                            index,
                            "deformed extent",
                        )
            assert len(set(expected.values())) == 3, (label, expected)
            cache._configure_cache(self, mode, "syncOnly")
            c.currentTime(1)
            self._refresh()
            c.play(forward=True, wait=True)

            def capture(images):
                c.currentTime(1)
                self._refresh()
                if mode != "off":
                    assert cache._covered(
                        cache._cache_state(self), frames
                    ), label
                before = self._guard()
                drawn, actual = [], {}

                def post(*_):
                    frame = int(c.currentTime(query=True))
                    drawn.append(frame)
                    if images and frame in expected:
                        actual[frame] = hashlib.sha256(
                            self._pixels()
                        ).hexdigest()

                callback = (
                    self.omui.MUiMessage.add3dViewPostRenderMsgCallback(
                        self.panel, post
                    )
                    if images
                    else None
                )
                posts = self.posts
                try:
                    begin = time.perf_counter()
                    c.play(forward=True, wait=True)
                    elapsed = time.perf_counter() - begin
                finally:
                    if callback is not None:
                        self.om.MMessage.removeCallback(callback)
                count = self.posts - posts
                after = self._guard()
                assert (
                    count == len(frames)
                    and after["current_time"] == frames[-1]
                ), (label, count, after)
                assert all(
                    before[key] == after[key]
                    for key in (
                        "viewport",
                        "selection",
                        "camera",
                        "cache_enabled",
                    )
                ), (before, after)
                if images:
                    assert drawn == frames, (label, drawn)
                    assert actual == expected, (label, actual, expected)
                return {"ms": elapsed * 1000 / count, "draws": count}

            samples = []
            for trial in range(1, config["trials"] + 1):
                self._journal("started", label + "/" + mode, trial)
                samples.append(capture(False))
                self._journal(
                    "finished", label + "/" + mode, trial, sample=samples[-1]
                )
            capture(True)
            self._record(label + "/" + mode, samples, {"images": expected})

        def _timing(self, count, view_case):
            c = self.cmds
            deform = meta["matrix"] and is_deformable(self.node_type)
            self.expected_cache_enabled = False
            prefix = self.node_type + "/" + str(count)
            if view_case is not None:
                prefix += "/" + view_case
            self.appearance = (
                ("wireframe" if view_case == "Wireframe" else "smoothShaded")
                if view_case
                else meta["appearance"]
            )
            self._scene(count, prefix.replace("/", "_"))
            camera = self.view.getCamera().fullPathName()
            width = c.getAttr(camera + ".orthographicWidth")
            c.setAttr(camera + ".orthographicWidth", max(12.0, width))
            if cube_style == "Mixed" and not is_unified(self.node_type):
                assert len(self.shapes) == count
                for fill, expected in (
                    (False, (count + 1) // 2),
                    (True, count // 2),
                ):
                    assert (
                        len(
                            c.ls(
                                type=reference_type(self.node_type, fill),
                                uuid=True,
                            )
                        )
                        == expected
                    )
            else:
                assert len(set(c.ls(type=self.node_type, uuid=True))) == count
            if view_case == "ShadedAfterWire" or meta.get("wire_history"):
                c.modelEditor(
                    self.panel,
                    edit=True,
                    displayAppearance="wireframe",
                    manipulators=False,
                )
                self._image(prefix.replace("/", "_") + "_wire_history")
            c.modelEditor(
                self.panel,
                edit=True,
                displayAppearance=self.appearance,
                manipulators=False,
            )
            c.select(clear=True)
            cache._playback_range(c, config["frames"])
            c.autoKeyframe(state=False)

            def key(plug, value1, value2):
                c.setKeyframe(plug, time=1, value=value1)
                c.setKeyframe(plug, time=config["frames"], value=value2)
                c.keyTangent(
                    plug, inTangentType="linear", outTangentType="linear"
                )

            chosen = (
                self.transforms[count // 2]
                if count < 4
                else self.transforms[
                    min(
                        count - 1,
                        (math.ceil(math.sqrt(count)) // 2)
                        * math.ceil(math.sqrt(count))
                        + math.ceil(math.sqrt(count)) // 2,
                    )
                ]
            )
            self.wire_reference = None
            if view_case:
                px = self._image(prefix.replace("/", "_") + "_appearance")
                tx, ty, _ = c.xform(
                    chosen, query=True, worldSpace=True, translation=True
                )
                interior = self._sample(px, tx + 0.1, ty + 0.15)
                assert (interior != px[:3].hex()) == (
                    not meta["edges"] or self.appearance != "wireframe"
                ), (prefix, interior)
                self.wire_reference = hashlib.sha256(px).hexdigest()
            if not simple_comparison and (not view_case or not deform):
                for target, label in (
                    (self.group, "parent_drag"),
                    (chosen, "one_drag"),
                ):
                    self._drag(target, prefix + "/" + label)
            key(self.group + ".translateX", 0, 3)
            conditions = ["unconnected"]
            if deform:
                if simple_comparison:
                    conditions.append(count)
                else:
                    conditions.extend(
                        dict.fromkeys((0, min(100, count), count))
                    )
            if view_case and deform:
                conditions = [count]
            drivers = []
            modes = (
                ("evaluation", "off")
                if meta["reverse"]
                else ("off", "evaluation")
            )
            for condition in conditions:
                c.currentTime(1)
                if isinstance(condition, int):
                    if not drivers:
                        for shape in self.shapes:
                            driver = c.createNode("transform", skipSelect=True)
                            c.connectAttr(
                                driver + ".matrix", shape + ".deformMatrix"
                            )
                            drivers.append(driver)
                    for driver in drivers[:condition]:
                        key(driver + ".scaleX", 1, 1.5)
                        key(driver + ".scaleY", 1, 1.3)
                key_label = prefix + "/play_" + str(condition)
                for mode in modes:
                    self._play(key_label, mode, condition)
                    if (
                        not simple_comparison
                        and not view_case
                        and deform
                        and condition == count
                    ):
                        self._drag(
                            chosen,
                            prefix + "/after_stop/" + mode,
                            immediate=True,
                        )
                    cache._configure_cache(self, "off", "syncOnly")
                c.currentTime(1)

        def run(self):
            self.cmds.loadPlugin("cacheEvaluator", quiet=True)
            if self.cmds.workspaceControl(
                "ChannelBoxLayerEditor", exists=True
            ):
                self.cmds.workspaceControl(
                    "ChannelBoxLayerEditor", edit=True, visible=False
                )
            self.result.update(
                checks={},
                measurements={},
                failures=[],
                backend=meta,
                registrations={},
            )
            for self.node_type in meta["types"]:
                classifications = (
                    self.cmds.getClassification(self.node_type) or []
                )
                matrix = self.cmds.attributeQuery(
                    "deformMatrix", type=self.node_type, exists=True
                )
                self.result["registrations"][self.node_type] = {
                    "classifications": classifications,
                    "deformMatrix": matrix,
                }
                assert matrix == (
                    meta["matrix"] and is_deformable(self.node_type)
                ), self.result["registrations"]
                if meta["phase"] == "Product":
                    section = (
                        "subscene"
                        if is_deformable(self.node_type)
                        else "geometry"
                    )
                    expected = f"drawdb/{section}/{self.node_type}"
                    assert expected in classifications, classifications
                if normal_case:
                    if meta["backend"] != "Native":
                        prefix = (
                            "drawdb/subscene/"
                            if meta["backend"] == "SubScene"
                            else "drawdb/geometry/"
                        )
                        assert any(
                            cls.startswith(prefix) for cls in classifications
                        ), (normal_case, classifications)
                    self._journal(
                        "registered",
                        self.node_type,
                        classifications=classifications,
                        case=normal_case,
                    )
                if normal_case and normal_case.get("line_reference"):
                    runtime = ctypes.CDLL("ucrtbase")
                    runtime.getenv.argtypes = [ctypes.c_char_p]
                    runtime.getenv.restype = ctypes.c_char_p
                    setting = runtime.getenv(b"BD_FILLED_CUBE_L_REFERENCE")
                    assert (
                        setting == normal_case["line_reference"].encode()
                    ), setting
                    self.result["registrations"][self.node_type][
                        "ucrt_line_reference"
                    ] = setting.decode()
                if research:
                    section = (
                        "subscene"
                        if meta["backend"] == "SubScene"
                        else "geometry"
                    )
                    assert any(
                        "drawdb/" + section + "/" + self.node_type in s
                        for s in classifications
                    ), self.result["registrations"]
                    runtime = ctypes.CDLL("ucrtbase")
                    runtime.getenv.argtypes = [ctypes.c_char_p]
                    runtime.getenv.restype = ctypes.c_char_p
                    setting = runtime.getenv(b"BD_FILLED_CUBE_BACKEND")
                    self.result["registrations"][self.node_type][
                        "ucrt_backend"
                    ] = (setting.decode() if setting else None)
                    assert setting == meta["backend"].encode(), self.result[
                        "registrations"
                    ]
                if meta["gate"]:
                    if meta.get("unified_gate"):
                        self._gate_unified()
                    else:
                        self._gate()
                if meta["timing"]:
                    for count in config["counts"]:
                        for view_case in meta.get("wire_views", [None]):
                            self._timing(count, view_case)
            if meta["phase"] == "Refresh":
                self.node_type = meta["types"][0]
                self._scene(config["counts"][0], "initial_scene")
                helper = load("normal_refresh", root.parent / "filled_cube")
                self.result["transform_refresh"] = (
                    helper.measure_transform_refresh(
                        self,
                        config["frames"],
                        config["trials"],
                        meta["reverse"],
                    )
                )
                self.result["final_guard"] = self._guard()
            if meta["phase"] == "SameScene":
                count = config["counts"][0]
                self.node_type = meta["types"][0]
                self.visibility_cycle = {
                    "type": self.node_type,
                    "count": count,
                    "cycle": 0,
                    "phase": "creating_scene",
                }
                self._journal("started", "initial_scene", 0)
                initial = self._scene(count, "initial_scene")
                assert (
                    len(set(self.cmds.ls(type=self.node_type, uuid=True)))
                    == count
                )
                assert not initial["image"]["matches_blank"]
                rows = self.result["same_scene_reveals"] = []
                self.result["initial_reveal"] = initial["image"]["rgba_sha256"]
                self._journal("finished", "initial_scene", 0)
                base._write(output / "results.json", self.result)
                inspector = None
                if inspect_frames:
                    helper = load("reveal_frames", root.parent / "filled_cube")
                    screen = None
                    if inspect_presented:
                        screen = load(
                            "presented", root.parent / "filled_cube"
                        ).PresentedPixels()
                    inspector = helper.RevealFrames(
                        self,
                        self.inspection_reference,
                        native_trace,
                        native_progress,
                        screen,
                    )
                for trial in range(1, config["trials"] + 1):
                    self.visibility_cycle["cycle"] = trial
                    self._journal("started", "same_scene_reveal", trial)
                    if cadence:
                        self._journal("started", "hide", trial)
                    self.cmds.setAttr(self.group + ".visibility", False)
                    hidden = self._capture(
                        f"repeat_{trial:02d}_blank", blank=True
                    )
                    if inspect_presented:
                        hidden_outcome = inspector.check_hidden(
                            trial, self.posts
                        )
                    if cadence in ("idle", "orbit"):
                        self._cadence_wait(trial, "hidden_wait", 5.0)
                    self._record_scene_controls("before_reveal")
                    if inspector is not None:
                        visible = inspector.observe(trial, first_redraw)
                    else:
                        visible = self._same_scene_reveal(trial)
                    if inspect_presented:
                        if hidden_outcome not in (
                            "matched",
                            "readback_differs",
                        ):
                            raise AssertionError(
                                f"Hidden presented pixel check at trial {trial}: {hidden_outcome}"
                            )
                    else:
                        assert (
                            hidden["rgba_sha256"]
                            == initial["blank_image"]["rgba_sha256"]
                        )
                        assert (
                            visible["rgba_sha256"]
                            == self.result["initial_reveal"]
                        )
                    if cadence in ("idle", "orbit"):
                        self._cadence_wait(
                            trial,
                            "visible_wait",
                            10.0,
                            orbit=cadence == "orbit",
                        )
                        if inspect_presented:
                            inspector.check_after_wait(trial)
                        else:
                            self._check_cadence_pixels(
                                trial,
                                "restored_pixels",
                                self.result["initial_reveal"],
                            )
                    row = dict(
                        trial=trial,
                        visible=visible["rgba_sha256"],
                        guard=self._guard(),
                    )
                    if inspect_presented:
                        row["observation"] = visible["observation"]
                    rows.append(row)
                    self._journal("finished", "same_scene_reveal", trial)
                    base._write(output / "results.json", self.result)
            if meta["phase"] == "Visibility":
                rows = self.result["visibility_cycles"] = []
                for cycle in range(1, config["trials"] + 1):
                    for self.node_type in meta["types"]:
                        for count in config["counts"]:
                            self.visibility_cycle = {
                                "type": self.node_type,
                                "count": count,
                                "cycle": cycle,
                                "phase": "creating_scene",
                            }
                            base._write(
                                output / "visibility_progress.json",
                                self.visibility_cycle,
                            )
                            self._journal("started", "cold_scene", cycle)
                            scene = self._scene(
                                count, f"{cycle:02d}_{self.node_type}_{count}"
                            )
                            blank, visible = (
                                scene["blank_image"],
                                scene["image"],
                            )
                            assert (
                                blank["matches_blank"]
                                and not visible["matches_blank"]
                            )
                            assert (
                                len(
                                    set(
                                        self.cmds.ls(
                                            type=self.node_type, uuid=True
                                        )
                                    )
                                )
                                == count
                            )
                            rows.append(
                                dict(
                                    self.visibility_cycle,
                                    blank=blank["rgba_sha256"],
                                    visible=visible["rgba_sha256"],
                                )
                            )
                            self._journal("finished", "cold_scene", cycle)
                            base._write(output / "results.json", self.result)
            if meta["gate"]:
                c = self.cmds
                self._remove_callbacks()
                c.file(new=True, force=True)
                self.utils.processIdleEvents()
                c.refresh(force=True)
                plugin = Path(config["plugin_path"])
                types = set(meta["types"])
                report = self.result["plugin_lifecycle"] = {
                    "before_unload": sorted(types & set(c.allNodeTypes()))
                }
                base._write(output / "results.json", self.result)
                c.unloadPlugin(plugin.stem)
                report["after_unload"] = sorted(types & set(c.allNodeTypes()))
                assert (
                    not c.pluginInfo(plugin.stem, query=True, loaded=True)
                    and not report["after_unload"]
                ), report
                loaded = c.loadPlugin(str(plugin), quiet=True)[0]
                report["after_reload"] = sorted(
                    types
                    & set(
                        c.pluginInfo(loaded, query=True, dependNode=True) or ()
                    )
                )
                assert (
                    set(report["before_unload"])
                    == set(report["after_reload"])
                    == types
                ), report
                for node_type in sorted(types):
                    node = c.createNode(node_type)
                    assert c.nodeType(node) == node_type
                c.refresh(force=True)
                base._write(output / "results.json", self.result)
            self.result["status"] = (
                "failed" if self.result["failures"] else "passed"
            )
            if self.result["failures"]:
                raise RuntimeError(str(self.result["failures"]))

    base.CubeBenchmark = FillBenchmark
    QtCore.QTimer.singleShot(6000, base.main)


if __name__ == "__main__":
    main()
