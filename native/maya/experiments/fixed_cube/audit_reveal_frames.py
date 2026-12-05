"""再表示試験の PNG、DAG の対応表、個体別の描画コールバックを照合する。"""

import argparse
from collections import Counter
import hashlib
from itertools import groupby
import json
from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "filled_cube"))
from summarize_cadence import _digest, _outlines, _png


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _require(condition, detail):
    if not condition:
        raise ValueError(detail)


def _native(payload):
    if payload is None:
        return None
    columns = payload["columns"]
    _require(len(set(columns)) == len(columns), "Duplicate native column")
    records = {}
    for values in payload["rows"]:
        row = dict(zip(columns, values, strict=True))
        key = row.pop("shapeHash")
        _require(key not in records, f"Duplicate native shapeHash: {key}")
        records[key] = row
    return records


def _draw_sources(payload, panel, shapes, bucket):
    if not payload or "draw" not in payload:
        return None
    draw = payload["draw"]
    columns = draw["sourceColumns"]
    _require(
        len(set(columns)) == len(columns), "Duplicate drawing-source column"
    )
    by_hash = {}
    bucket["draw_frames"] += 1
    bucket["draw_dropped_callbacks_all_panels"] += draw["droppedCallbacks"]
    for callback in draw["callbacks"]:
        if not (
            callback["panel"] == panel
            and callback["viewport"]
            and callback["color"]
        ):
            continue
        bucket["target_color_callbacks"] += 1
        bucket["draw_null_items"] += callback["nullItems"]
        bucket["draw_empty_mappings"] += callback["emptyMappings"]
        for values in callback["sources"]:
            source = dict(zip(columns, values, strict=True))
            shape = shapes.get(source["shapeHash"])
            if shape is None or source["sourceDagPath"] != shape["shape"]:
                bucket["draw_unresolved_sources"] += 1
                continue
            by_hash.setdefault(shape["hash"], []).append(source)
            if source["consolidated"]:
                length = source["indexLength"]
                bucket[
                    f"draw_consolidated_index_length_{length if length is not None else 'unknown'}"
                ] += 1
            else:
                xyz = [source[name] for name in ("worldX", "worldY", "worldZ")]
                if None in xyz:
                    key = "unknown"
                elif np.allclose(
                    xyz, shape["matrix"][12:15], rtol=0, atol=1e-5
                ):
                    key = "matched"
                else:
                    key = "different"
                bucket["draw_individual_world_translation_" + key] += 1
    bucket["draw_shapes_observed"] += len(by_hash)
    # 描画callbackがない、またはパス未解決の個体を画面上の欠落件数へ含めない。
    bucket["draw_shapes_unobserved"] += len(shapes) - len(by_hash)
    return by_hash


def _frame_cells(pixels, reference, blank, boxes):
    different = np.any(pixels != reference, axis=2)
    total = int(different.sum())
    cells = []
    if total:
        for index, (ys, xs) in enumerate(boxes):
            number = int(different[ys, xs].sum())
            if number:
                cells.append(
                    dict(
                        index=index,
                        pixels=number,
                        empty=np.array_equal(pixels[ys, xs], blank[ys, xs]),
                    )
                )
    return total, cells


def _rgb_hash(rgb):
    return hashlib.sha256(rgb.tobytes()).hexdigest()


def _screen_pixels(path, screen, baseline, pixels, reference, post):
    """提示像の記録を元 PNG と照合し、観測不能だった場合は None を返す。"""
    _require(screen["panel"] == baseline["panel"], "Presented panel")
    if screen["status"] == "unobserved":
        _require(screen.get("reason"), "Unobserved screen without a reason")
        return None
    calibration = baseline["presented"]
    _require(
        screen["status"] == calibration["status"] == "compared"
        and screen["post_before"] == screen["post_after"] == post
        and all(
            screen[k] == calibration[k]
            for k in ("source", "offset", "grabbed_size", "qt_size")
        ),
        "Uncalibrated or redrawn panel",
    )
    if "image" in screen:
        shown = _png(path.with_name(screen["image"]))[:, :, :3]
    else:
        # 両画像に完全一致したときだけ、計測側は提示 PNG を省略する。
        _require(
            screen["matches_reference"] and screen["matches_readback"],
            "Missing presented PNG",
        )
        shown = pixels
    _require(
        shown.shape == pixels.shape == reference.shape, "Presented dimensions"
    )
    for name, other in (("readback", pixels), ("reference", reference)):
        difference = int(np.any(shown != other, axis=2).sum())
        _require(
            screen[name + "_rgb_sha256"] == _rgb_hash(other)
            and screen["different_from_" + name + "_rgb_pixels"] == difference
            and screen["matches_" + name] == (difference == 0),
            f"{path.name}: presented vs {name}",
        )
    _require(
        screen["presented_rgb_sha256"] == _rgb_hash(shown),
        "Presented RGB hash",
    )
    return shown


def _frame_observation(
    directory, frame, baseline, pixels, reference, blank, boxes
):
    """パネル描画中・描画後の PNG と提示像から保存済みの判定を検算する。"""
    path = directory / frame["image"]
    reference = reference[:, :, :3]
    screen = frame["presented"]
    shown = _screen_pixels(
        path,
        screen,
        baseline,
        pixels[:, :, :3],
        reference,
        frame["post_after"],
    )
    captured = frame["target_post"]
    target = None
    if captured["status"] == "captured":
        target = _png(path.with_name(captured["image"]))[:, :, :3]
        _require(
            target.shape == reference.shape
            and captured["rgb_sha256"] == _rgb_hash(target)
            and captured["matches_reference"]
            == np.array_equal(target, reference),
            "Post-render capture",
        )
        if shown is not None:
            _require(
                captured["matches_presented"] == np.array_equal(target, shown),
                "Post-render vs screen",
            )
    else:
        _require(
            captured["status"] == "unobserved" and captured.get("reason"),
            "Unobserved post-render",
        )
    cells = []
    if shown is None:
        outcome = "unobserved"
    elif not screen["matches_reference"]:
        _, cells = _frame_cells(shown, reference, blank[:, :, :3], boxes)
        _require(cells == screen["cells"], "Presented DAG boxes")
        outcome = "presented_differs"
    elif target is None:
        outcome = "target_post_unobserved"
    elif not captured["matches_presented"]:
        outcome = "target_post_differs"
    elif frame["different_pixels"] or not screen["matches_readback"]:
        outcome = "readback_differs"
    else:
        outcome = "matched"
    _require(frame["observation"] == outcome, "Frame observation")
    return cells


def _expected_frames(frames):
    # 最初の2枚中の差でのみ3枚の追跡保存を開始する。
    extend = any(
        f["different_pixels"]
        or f.get("observation") in ("presented_differs", "target_post_differs")
        for f in frames[:2]
    )
    return 5 if extend else 2


def _audit(run):
    directory = run / "reveal_frames"
    config = _read(run / "config.json")
    baseline = _read(directory / "baseline.json")
    shapes = baseline["shapes"]
    _require(config["counts"] == [len(shapes)], "Configured shape count")
    reference = _png(run / "initial_scene_initial.png")
    hidden = _png(run / "initial_scene_blank.png")
    blank = np.broadcast_to(reference[0, 0], reference.shape)
    group_count = config["run_metadata"]["normal_case"].get(
        "visibility_group_count", len(shapes)
    )
    _require(
        reference.shape == hidden.shape
        and 1 <= group_count <= len(shapes)
        and baseline.get("visibility_group_count", len(shapes)) == group_count,
        "Initial group configuration",
    )
    _require(
        _digest(reference) == baseline["reference"], "Reference hash mismatch"
    )
    height = reference.shape[0]
    outlines = {
        (x.start, height - y.stop, x.stop, height - y.start): (y, x)
        for y, x in _outlines(reference, blank)
    }
    extents = [tuple(s["box_bottom_left"]) for s in shapes]
    hashes = {s["hash"] for s in shapes}
    shapes_by_hash = {s["hash"]: s for s in shapes}
    _require(
        set(extents) == set(outlines), "DAG boxes differ from PNG outlines"
    )
    # シーンは左下から右へ各行を作る。正面カメラの画像内の並びでも作成番号を検算する。
    _require(
        sorted(extents, key=lambda box: (box[1], box[0])) == extents,
        "Shape creation order differs from outline positions",
    )
    _require(
        len(extents)
        == len(outlines)
        == len(hashes)
        == len({s["shape"] for s in shapes})
        and [s["index"] for s in shapes] == list(range(len(shapes))),
        "Ambiguous shape identity",
    )
    boxes = [outlines[extent] for extent in extents]
    expected_hidden = reference.copy()
    for ys, xs in boxes[:group_count]:
        expected_hidden[ys, xs] = blank[0, 0]
    _require(
        np.array_equal(hidden, expected_hidden), "Initial group visibility"
    )
    inspect_presented = config["run_metadata"]["normal_case"].get(
        "inspect_presented_pixels", False
    )
    if inspect_presented:
        calibration = baseline["calibration"]
        path = run / calibration["image"]
        _require(
            calibration["post_after"] == calibration["post_before"] + 1
            and np.array_equal(_png(path), reference)
            and calibration["rgba_sha256"] == baseline["reference"]
            and calibration["rgb_sha256"] == _rgb_hash(reference[:, :, :3])
            and baseline["hidden_reference_rgb_sha256"]
            == _rgb_hash(hidden[:, :, :3]),
            "Calibration PNG and visibility references",
        )
        _screen_pixels(
            path,
            baseline["presented"],
            baseline,
            reference[:, :, :3],
            reference[:, :, :3],
            calibration["post_after"],
        )
    hidden_images = set(run.glob("repeat_*_blank.png"))
    hidden_outcomes = Counter()
    for image_path in hidden_images:
        image = _png(image_path)
        if inspect_presented:
            hidden_report = directory / (image_path.stem + ".json")
            if not hidden_report.is_file():
                trial = int(image_path.stem.split("_")[1])
                _require(
                    not (directory / f"trial_{trial:02d}.json").exists(),
                    "Missing hidden observation",
                )
                hidden_outcomes["unobserved"] += 1
                continue
            report = _read(hidden_report)
            screen = report["presented"]
            _require(
                report["readback"] == image_path.name
                and report["hidden_reference_rgb_sha256"]
                == baseline["hidden_reference_rgb_sha256"],
                "Hidden frame reference",
            )
            shown = _screen_pixels(
                image_path,
                screen,
                baseline,
                image[:, :, :3],
                reference[:, :, :3],
                screen["post_before"],
            )
            outcome = "unobserved"
            if shown is not None:
                hidden_matches = np.array_equal(
                    shown, expected_hidden[:, :, :3]
                )
                _require(
                    screen["matches_hidden_reference"] == hidden_matches,
                    "Hidden screen",
                )
                if not hidden_matches:
                    outcome = "presented_differs"
                elif not screen["matches_readback"]:
                    outcome = "readback_differs"
                else:
                    outcome = "matched"
            _require(report["observation"] == outcome, "Hidden observation")
            hidden_outcomes[outcome] += 1
        else:
            _require(np.array_equal(image, expected_hidden), image_path.name)
    counts = Counter(trials=0)
    prefix = "readback_" if inspect_presented else ""
    counts.update({prefix + "matched": 0, prefix + "different": 0})
    by_frame = {}
    update_scopes = {}
    affected = []
    files = sorted(
        directory.glob("trial_*.json"), key=lambda p: int(p.stem[6:])
    )
    for trial_number, file in enumerate(files, 1):
        _require(
            int(file.stem[6:]) == trial_number
            and (run / f"repeat_{trial_number:02d}_blank.png")
            in hidden_images,
            "Gap in saved trial sequence or missing hidden image",
        )
        trial = _read(file)
        _require(
            all(trial[k] == baseline[k] for k in ("reference", "panel")),
            file.name,
        )
        seen = set()
        history = []
        previous_post = None
        previous_records = {}
        previous_draw_ids = {}
        for number, frame in enumerate(trial["frames"], 1):
            _require(
                frame["frame"] == number
                and frame["post_after"] == frame["post_before"] + 1
                and previous_post in (None, frame["post_before"]),
                f"{file.name} frame {number}: panel draw sequence",
            )
            previous_post = frame["post_after"]
            pixels = _png(directory / frame["image"])
            _require(pixels.shape == reference.shape, frame["image"])
            total, cells = _frame_cells(pixels, reference, blank, boxes)
            _require(
                _digest(pixels) == frame["sha256"]
                and (total, cells)
                == (frame["different_pixels"], frame["cells"]),
                f"{frame['image']}: PNG differs from capture",
            )
            seen.update(c["index"] for c in cells)
            if inspect_presented:
                shown_cells = _frame_observation(
                    directory, frame, baseline, pixels, reference, blank, boxes
                )
                seen.update(c["index"] for c in shown_cells)
                counts["observation_" + frame["observation"]] += 1
                captured = frame["target_post"]
                post_outcome = (
                    "unobserved"
                    if captured["status"] == "unobserved"
                    else (
                        "matched"
                        if captured["matches_reference"]
                        else "different"
                    )
                )
                counts["target_post_" + post_outcome] += 1
            dag = {s["index"]: s for s in frame["dag"]}
            _require(
                set(dag) == seen and len(dag) == len(frame["dag"]),
                "DAG coverage",
            )
            records = _native(frame["native"])
            counts[prefix + ("different" if total else "matched")] += 1
            bucket = by_frame.setdefault(number, Counter())
            bucket["frames"] += 1
            sources = _draw_sources(
                frame["native"], baseline["panel"], shapes_by_hash, bucket
            )
            if sources is not None:
                draw_ids = {}
                for key, items in sources.items():
                    ids = {item["sourceItemId"] for item in items}
                    if len(ids) != 1 or 0 in ids:
                        continue
                    item_id = ids.pop()
                    draw_ids[key] = item_id
                    output_id = records.get(key, {}).get("outputItemId")
                    if output_id:
                        bucket[
                            (
                                "draw_update_id_match"
                                if item_id == output_id
                                else "draw_update_id_different"
                            )
                        ] += 1
                    if key in previous_draw_ids:
                        bucket[
                            (
                                "draw_previous_id_match"
                                if item_id == previous_draw_ids[key]
                                else "draw_previous_id_different"
                            )
                        ] += 1
                previous_draw_ids = draw_ids
            if records is not None:
                used = hashes.intersection(records)
                if group_count < len(shapes):
                    scopes = update_scopes.setdefault(number, {})
                    for key in used:
                        cohort = (
                            "toggled"
                            if shapes_by_hash[key]["index"] < group_count
                            else "always_visible"
                        )
                        scope = scopes.setdefault(cohort, Counter())
                        scope["shape_samples"] += 1
                        for name in (
                            "updateDG",
                            "itemUpdates",
                            "outputEnabled",
                            "populate",
                        ):
                            scope[name] += records[key][name]
                bucket["native_frames"] += 1
                bucket["known_shape_rows"] += len(used)
                bucket["shapes_without_trace"] += len(hashes - used)
                bucket["unmapped_native_rows"] += len(records.keys() - used)
                for key in used:
                    for metric, value in records[key].items():
                        if metric in ("pendingBefore", "pendingAfter"):
                            bucket[f"{metric}_mask_{value}"] += 1
                        elif metric not in (
                            "inputItemId",
                            "outputItemId",
                            "overrideId",
                        ):
                            bucket[metric] += value
                    if records[key]["itemUpdates"]:
                        bucket["shapes_with_item_update"] += 1
                    if key in previous_records:
                        same = (
                            records[key]["overrideId"]
                            == previous_records[key]["overrideId"]
                        )
                        bucket[
                            "same_override" if same else "changed_override"
                        ] += 1
                previous_records = records
            history.append((frame, total, cells, dag, records, sources))
        _require(len(history) == _expected_frames(trial["frames"]), file.name)
        counts["trials"] += 1
        if _expected_frames(trial["frames"]) == 5:
            frames = []
            for frame, total, cells, dag, records, sources in history:
                sample = []
                for index in sorted(seen):
                    shape = shapes[index]
                    state = dag.get(index)
                    sample.append(
                        dict(
                            index=index,
                            shape=shape["shape"],
                            shape_hash=shape["hash"],
                            dag_changes=(
                                {
                                    k: v
                                    for k, v in state.items()
                                    if v != shape[k]
                                }
                                if state is not None
                                else None
                            ),
                            native=(
                                records.get(shape["hash"])
                                if records is not None
                                else None
                            ),
                            draw_sources=(
                                sources.get(shape["hash"], [])
                                if sources is not None
                                else None
                            ),
                        )
                    )
                frames.append(
                    dict(
                        frame=frame["frame"],
                        cells=cells,
                        outside=total - sum(c["pixels"] for c in cells),
                        samples=sample,
                    )
                )
                if inspect_presented:
                    screen = frame["presented"]
                    frames[-1].update(
                        observation=frame["observation"],
                        presented_cells=screen.get("cells"),
                        presented_different_pixels=screen.get(
                            "different_from_reference_rgb_pixels"
                        ),
                    )
            affected.append(dict(trial=file.stem, frames=frames))
    _require(counts["trials"], "No complete saved trials")
    return dict(
        run=str(run),
        shapes=len(shapes),
        visibility_group_count=group_count,
        verified_repeat_hidden_images=len(hidden_images),
        planned_trials=config["trials"],
        counts=counts,
        by_frame=by_frame,
        update_scopes=update_scopes,
        affected=affected,
        **(
            {"hidden_observations": hidden_outcomes}
            if inspect_presented
            else {}
        ),
    )


def _journal(path):
    # 改行まで保存されたイベントだけを使う。壊れた中間行は読み飛ばさない。
    if not path.is_file():
        return [], False
    lines = path.read_bytes().splitlines(keepends=True)
    partial = bool(lines and not lines[-1].endswith(b"\n"))
    if partial:
        lines.pop()
    return [json.loads(line) for line in lines], partial


def _native_counts(data):
    if len(data) != 32 or data[:8] != b"BDCP0001":
        return None
    metrics = (
        "updateDG",
        "itemUpdates",
        "outputEnabled",
        "outputDisabled",
        "outputAbsent",
        "populate",
    )
    return dict(zip(metrics, struct.unpack_from("<6I", data, 8)))


def _native_progress(path, frame):
    totals = _native_counts(path.read_bytes())
    if totals is None:
        _require(
            frame is None,
            f"Incomplete native header for saved frame {path.name}",
        )
        return {"state": "header_unconfirmed"}
    if frame is not None:
        records = _native(frame["native"])
        _require(
            records is not None
            and all(
                sum(record[k] for record in records.values()) == total
                for k, total in totals.items()
            ),
            f"Native checkpoint differs from saved frame {path.name}",
        )
    return dict(
        state="readable",
        counters=totals,
        checked_against_frame=frame is not None,
    )


def _checkpoint_trial(
    directory, baseline, trial, events, expect_native_progress
):
    _require(events[0]["stage"] == "trial_started", f"Trial {trial} start")
    _require(all(e["panel"] == baseline["panel"] for e in events), "Panel")
    saved, images, boundaries, snapshots = [], {}, {}, {}
    show_snapshot = None
    if "presented" in baseline:
        reference = _png(directory.parent / "initial_scene_initial.png")
        blank = np.broadcast_to(reference[0, 0], reference.shape)
        height = reference.shape[0]
        boxes = []
        for shape in baseline["shapes"]:
            x0, y0, x1, y1 = shape["box_bottom_left"]
            boxes.append((slice(height - y1, height - y0), slice(x0, x1)))
    for event in events:
        number, stage = event["frame"], event["stage"]
        if stage in ("panel_pre_render", "panel_post_render"):
            boundaries.setdefault(number, []).append(stage)
            if "native_snapshot_hex" in event:
                counts = _native_counts(
                    bytes.fromhex(event["native_snapshot_hex"])
                )
                snapshots.setdefault(number, {})[stage] = counts
            elif "native_snapshot_error" in event:
                snapshots.setdefault(number, {})[stage] = None
        if stage == "show_returned" and "native_snapshot_hex" in event:
            show_snapshot = _native_counts(
                bytes.fromhex(event["native_snapshot_hex"])
            )
        image = f"trial_{trial:02d}_frame_{number}.png"
        if stage == "image_committed":
            _require(
                number == len(images) + 1
                and event["image"] == image
                and _digest(_png(directory / image)) == event["sha256"],
                f"Image checkpoint evidence {trial}/{number}",
            )
            images[number] = event["sha256"]
        if stage != "frame_committed":
            continue
        _require(number == len(saved) + 1, "Frame checkpoint sequence")
        sidecar = f"frame_{trial:02d}_{number:02d}.json"
        _require(
            event["sidecar"] == sidecar and event["image"] == image,
            "Frame checkpoint files",
        )
        frame = _read(directory / sidecar)
        _require(
            frame["image"] == image
            and frame["frame"] == number
            and frame["sha256"] == event["sha256"]
            and images.get(number) == frame["sha256"]
            and frame["post_after"] == frame["post_before"] + 1
            and boundaries.get(number)
            == ["panel_pre_render", "panel_post_render"],
            f"Frame checkpoint evidence {trial}/{number}",
        )
        if "presented" in baseline:
            pixels = _png(directory / image)
            _require(
                _frame_cells(pixels, reference, blank, boxes)
                == (frame["different_pixels"], frame["cells"]),
                "Readback checkpoint cells",
            )
            _frame_observation(
                directory, frame, baseline, pixels, reference, blank, boxes
            )
        saved.append(frame)
    last = events[-1]
    committed = last["stage"] == "trial_committed"
    matched = all(frame["sha256"] == baseline["reference"] for frame in saved)
    if committed:
        trial_record = _read(directory / f"trial_{trial:02d}.json")
        _require(
            trial_record["frames"] == saved
            and trial_record["panel"] == baseline["panel"]
            and trial_record["reference"] == baseline["reference"]
            and len(saved) == _expected_frames(saved)
            and last["matches"] == matched,
            f"Trial checkpoint evidence {trial}",
        )
        if "presented" in baseline:
            _require(
                last["observations"] == [f["observation"] for f in saved]
                and last["readback_matches"] == matched,
                "Committed observations",
            )
    native = {}
    for event in events:
        if event["stage"] != "frame_started":
            continue
        number = event["frame"]
        path = directory / f"native_{trial:02d}_{number:02d}.bin"
        frame = saved[number - 1] if 0 < number <= len(saved) else None
        if path.is_file():
            native[number] = _native_progress(path, frame)
            if frame is not None:
                samples = list(snapshots.get(number, {}).values())
                if number == 1:
                    samples.append(show_snapshot)
                final = native[number]["counters"]
                _require(
                    all(
                        sample[k] <= final[k]
                        for sample in samples
                        if sample
                        for k in final
                    ),
                    f"Native checkpoint exceeds completed frame {trial}/{number}",
                )
        elif expect_native_progress:
            _require(frame is None, f"Missing native progress {path.name}")
            native[number] = {"state": "file_unobserved"}
    return dict(
        trial=trial,
        capture_committed=committed,
        last_frame=last["frame"],
        last_checkpoint=last["stage"],
        panel_boundaries=boundaries,
        native_progress=native,
        native_at_panel_boundaries=snapshots,
        native_at_show_returned=show_snapshot,
        verified_images=len(images),
        verified_frame_records=len(saved),
        matching_images=sum(
            digest == baseline["reference"] for digest in images.values()
        ),
        **(
            {"frame_observations": [f["observation"] for f in saved]}
            if "presented" in baseline
            else {}
        ),
    )


def _progress(run):
    directory = run / "reveal_frames"
    config = _read(run / "config.json")
    planned = config["trials"]
    path = directory / "checkpoints.jsonl"
    if not path.is_file():
        events, partial = _journal(run / "attempts.jsonl")
        counts = (
            _audit(run)["counts"]
            if any(directory.glob("trial_*.json"))
            else {}
        )
        last = events[-1] if events else {}
        return dict(
            run=str(run),
            evidence="attempts",
            planned_trials=planned,
            completed_captures=counts.get("trials", 0),
            all_planned_captures_committed=counts.get("trials", 0) == planned,
            verified_images=sum(
                counts.get(k, 0)
                for k in (
                    "matched",
                    "different",
                    "readback_matched",
                    "readback_different",
                )
            ),
            last_attempt={
                k: last.get(k) for k in ("trial", "status", "label")
            },
            partial_last_line=partial,
        )
    events, partial = _journal(path)
    baseline = _read(directory / "baseline.json")
    _require(
        _digest(_png(run / "initial_scene_initial.png"))
        == baseline["reference"],
        "Baseline",
    )
    trials = []
    for trial, records in groupby(events, key=lambda e: e["trial"]):
        _require(
            trial == len(trials) + 1 and trial <= planned, "Trial sequence"
        )
        _require(
            not trials or trials[-1]["capture_committed"],
            "Previous trial is incomplete",
        )
        trials.append(
            _checkpoint_trial(
                directory,
                baseline,
                trial,
                list(records),
                config["run_metadata"]["normal_case"].get(
                    "native_progress", False
                ),
            )
        )
    completed = sum(t["capture_committed"] for t in trials)
    return dict(
        run=str(run),
        evidence="checkpoints",
        planned_trials=planned,
        completed_captures=completed,
        all_planned_captures_committed=completed == planned,
        verified_images=sum(t["verified_images"] for t in trials),
        partial_last_line=partial,
        trials=trials,
    )


def main():
    """指定した各起動のフレーム集計と、欠落した個体の各フレームの観測値を出力する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--progress",
        action="store_true",
        help="途中までの記録を含めて、パネルの通過段階と保存済み画像を照合する",
    )
    parser.add_argument(
        "runs",
        type=Path,
        nargs="+",
        help="reveal_frames を含む起動ディレクトリ",
    )
    args = parser.parse_args()
    audit = _progress if args.progress else _audit
    rows = [audit(run) for run in args.runs]
    print(json.dumps(rows, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
