"""配布 L Cube と標準カーブ対照の表示切替ログと PNG を mayapy で照合する。"""

import argparse
import hashlib
import json
from pathlib import Path
import statistics

import numpy as np
from PySide6.QtGui import QImage

import summarize_normal as normal


def _png(path):
    image = QImage(str(path)).convertToFormat(QImage.Format.Format_RGBA8888)
    if image.isNull():
        raise ValueError(f"Cannot read {path}")
    return (
        np.frombuffer(image.constBits(), dtype=np.uint8)
        .reshape(image.height(), image.width(), 4)
        .copy()
    )


def _digest(pixels):
    # MImage に合わせ、PNG の最下行から順に全 RGBA を照合する。
    return hashlib.sha256(pixels[::-1].tobytes()).hexdigest()


def _outlines(image, blank):
    # 正面から見た等間隔の輪郭を X・Y の空白帯で分離する。
    mask = np.any(image != blank, axis=2)

    def spans(projection):
        locations = np.flatnonzero(projection)
        return [
            slice(group[0], group[-1] + 1)
            for group in np.split(
                locations, np.where(np.diff(locations) > 1)[0] + 1
            )
            if group.size
        ]

    boxes = []
    for ys in spans(mask.any(axis=1)):
        for xs in spans(mask.any(axis=0)):
            crop = mask[ys, xs]
            if not crop.any():
                continue
            if (
                min(crop.shape) < 3
                or crop[1:-1, 1:-1].any()
                or not all(
                    edge.any()
                    for edge in (crop[0], crop[-1], crop[:, 0], crop[:, -1])
                )
            ):
                raise ValueError(
                    f"Unexpected outline at ({xs.start}, {ys.start})"
                )
            boxes.append((ys, xs))
    return boxes


def _stats(values):
    if not values:
        return None
    return [
        round(v, 3)
        for v in (min(values), statistics.median(values), max(values))
    ]


def _panel_observations(path, case, planned, events, errors):
    directory = path / "reveal_frames"
    baseline = normal._read(directory / "baseline.json")
    calibration = baseline.get("presented", {})
    rows = {}
    readback_only = set()
    if calibration.get("status") != "compared":
        errors.append(
            "Presented baseline: " + calibration.get("reason", "missing")
        )
    hidden_events = {
        e["trial"]: e.get("observation")
        for e in events
        if e["label"] == "hidden_presented_pixels" and e["status"] == "checked"
    }
    for trial in range(1, planned + 1):
        prefix = f"repeat_{trial:02d}_"
        stages = {"blank": directory / (prefix + "blank.json")}
        frames = directory.glob(f"frame_{trial:02d}_*.json")
        numbers = {1, 2} | {int(p.stem.rsplit("_", 1)[1]) for p in frames}
        for number in sorted(numbers):
            stages[f"frame_{number}"] = (
                directory / f"frame_{trial:02d}_{number:02d}.json"
            )
        if case["cadence"] != "rapid":
            stages["restored_pixels"] = directory / (
                prefix + "restored_pixels.json"
            )
        row = rows[trial] = {}
        for stage, file in stages.items():
            sample = normal._read(file)
            screen = sample.get("presented", {})
            post = sample.get("target_post", {})
            outcome = sample.get("observation", "unobserved")
            on_screen = (
                screen.get(
                    "matches_hidden_reference"
                    if stage == "blank"
                    else "matches_reference"
                )
                if screen.get("status") == "compared"
                else None
            )
            post_matches = (
                post.get("matches_reference")
                if post.get("status") == "captured"
                else None
            )
            # 画面を取得できなかった場合も、保存済みの後読みは独立して記録する。
            after_hash = sample.get("sha256")
            after_matches = (
                after_hash == baseline["reference"]
                if after_hash and baseline.get("reference")
                else None
            )
            if stage == "blank":
                blank_image = path / (prefix + "blank.png")
                hidden_hash = baseline.get("hidden_reference_rgb_sha256")
                if hidden_hash and blank_image.is_file():
                    rgb = np.ascontiguousarray(_png(blank_image)[:, :, :3])
                    after_matches = (
                        hashlib.sha256(rgb).hexdigest() == hidden_hash
                    )
            item = row[stage] = dict(
                observation=outcome,
                presented_matches_reference=on_screen,
                readback_matches_reference=after_matches,
            )
            is_frame = stage.startswith("frame_")
            if is_frame:
                item["target_post_matches_reference"] = post_matches
            if screen.get("reason"):
                item["presented_reason"] = screen["reason"]
            if post.get("reason"):
                item["target_post_reason"] = post["reason"]
            if stage == "blank" and hidden_events.get(trial) != outcome:
                errors.append(
                    f"trial {trial}: hidden presented journal and sidecar differ"
                )
            if (
                outcome not in ("matched", "readback_differs")
                or on_screen is not True
                or (is_frame and post_matches is not True)
                or after_matches != (outcome == "matched")
            ):
                errors.append(f"trial {trial}: {stage} {outcome}")
            elif outcome == "readback_differs":
                readback_only.add((trial, stage))
    return rows, readback_only


def _audit(root, plan, run, completed, references):
    raw = normal._run(root, plan, run, completed)
    case = normal._read(root / "inputs" / (run["label"] + ".json"))[
        "normal_case"
    ]
    count = plan["counts"][0]
    inspect_presented = case.get("inspect_presented_pixels", False)
    if plan["phase"] != "SameScene" or not (
        run["node_type"] == "bdCtrlShpL_Cube"
        or (inspect_presented and run["node_type"] == "nurbsCurve")
    ):
        raise ValueError(
            "Expected a SameScene L Cube study or a presented NURBS control"
        )
    path = root / run["label"]
    journal = path / "attempts.jsonl"
    events = (
        [
            json.loads(line)
            for line in journal.read_text(encoding="utf-8").splitlines()
        ]
        if journal.exists()
        else []
    )
    last = events[-1] if events else {}
    hides = [e["monotonic"] for e in events if e["label"] == "hide"]
    shows = [e["monotonic"] for e in events if e["label"] == "show"]
    row = dict(
        run=str(path),
        case=run["case_name"],
        count=count,
        cadence=case.get("cadence"),
        first_redraw=case.get("first_redraw", "forced"),
        snapshot_first_frame=case.get("snapshot_first_frame", False),
        status=raw["status"],
        initial=raw["initial"],
        repeat=raw["repeat"],
        planned=plan["trials"],
        last=[last.get(k) for k in ("trial", "label", "status")],
        errors=raw["errors"],
        hide_interval_s=_stats([b - a for a, b in zip(hides, hides[1:])]),
        hide_to_show_s=_stats(
            [show - hide for hide, show in zip(hides, shows)]
        ),
        show_to_next_hide_s=_stats(
            [hide - show for show, hide in zip(shows, hides[1:])]
        ),
        saved_blank=0,
        saved_visible=0,
        first_redraw_matches=0,
        final_pose_matches=0,
        camera_motion_checks=0,
    )
    readback_only = set()
    if inspect_presented:
        row["panel_observations"], readback_only = _panel_observations(
            path, case, plan["trials"], events, row["errors"]
        )
        # このイベントの観測対象は提示画面だけで、従来の RGBA hash を持たない。
        events = [e for e in events if e["label"] != "hidden_presented_pixels"]
    if row["first_redraw"] == "idle":
        attempts = {
            e["trial"]
            for e in events
            if e["label"] == "first_refresh" and e["status"] == "started"
        }
        draws = [e for e in events if e["label"] == "idle_redraw"]
        measured = {
            e["trial"]
            for e in draws
            if e["status"] == "observed" and e["draws"] == 1
        }
        row["natural_redraw"] = {
            "exactly_one": len(measured),
            "attempted": len(attempts),
            "invalid": {
                e["trial"]: e["draws"]
                for e in draws
                if e["trial"] not in measured
            },
            "unobserved": sorted(attempts - {e["trial"] for e in draws}),
        }
        if raw["status"] == "passed" and len(measured) != plan["trials"]:
            row["errors"].append("Natural redraw coverage")
    for label in ("hidden_wait", "visible_wait"):
        waits = [
            e
            for e in events
            if e["label"] == label and e["status"] == "finished"
        ]
        row[label + "_s"] = _stats([e["seconds"] for e in waits])
    initial_path = path / "initial_scene_initial.png"
    if not initial_path.exists():
        if raw["initial"][0] or raw["status"] == "passed":
            row["errors"].append("Missing initial image")
        return row
    blank = _png(path / "initial_scene_blank.png")
    initial = _png(initial_path)
    group_count = case.get("visibility_group_count", count)
    partial = inspect_presented and group_count < count
    if not partial and np.any(blank != blank[0, 0]):
        row["errors"].append("Nonuniform blank")
    boxes = _outlines(initial, blank[0, 0] if partial else blank)
    if partial and len(_outlines(initial, blank)) != group_count:
        row["errors"].append("Hidden group outline count")
    row["initial_outlines"] = len(boxes)
    if len(boxes) != count:
        row["errors"].append("Initial outline count")
    initial_hash, blank_hash = _digest(initial), _digest(blank)
    row["initial_hash"] = initial_hash
    reference_key = (
        (run["node_type"], count, group_count) if inspect_presented else count
    )
    if references.setdefault(reference_key, (initial_hash, blank_hash)) != (
        initial_hash,
        blank_hash,
    ):
        row["errors"].append(
            "Initial/blank hash differs across runs of the same count"
        )
    captures = {
        e["label"]: e["hash"]
        for e in events
        if "hash" in e and e["status"] == "finished"
    }
    for event in events:
        saved_visible = event["label"] == "visible_capture_pixels" or (
            row["snapshot_first_frame"] and event["label"] == "reveal_pixels"
        )
        if event["status"] == "checked" and saved_visible:
            name = f"repeat_{event['trial']:02d}_visible"
            if captures.get(name) != event["hash"]:
                row["errors"].append(f"{name}: saved capture and check differ")
            continue
        if (
            event["status"] == "checked"
            and not event["matches"]
            and not event.get("image")
        ):
            name = f"repeat_{event['trial']:02d}_{event['label']}_failed"
            captures[name] = event["hash"]
        if event.get("image") and event["status"] == "checked":
            captures[Path(event["image"]).stem] = event["hash"]
            row.setdefault("recovery", {})[event["label"]] = dict(
                matches=event["matches"],
                draws=event["draws"],
                seconds=round(event["elapsed_seconds"], 3),
            )
    for file in sorted(path.glob("*.png")):
        label = file.stem
        pixels = _png(file)
        digest = _digest(pixels)
        if label in captures and digest != captures[label]:
            row["errors"].append(f"{label}: PNG and captured RGBA differ")
        if label.startswith("repeat_") and label.endswith(
            ("_blank", "_visible")
        ):
            hidden = label.endswith("_blank")
            row["saved_blank" if hidden else "saved_visible"] += 1
            stage = "blank" if hidden else "frame_2"
            if (
                digest != (blank_hash if hidden else initial_hash)
                and (int(label.split("_")[1]), stage) not in readback_only
            ):
                row["errors"].append(
                    f"{label}: different from initial reference"
                )
        if (
            label.endswith("_failed")
            or "_recovery_" in label
            or (label.endswith("_visible") and digest != initial_hash)
        ):
            row.setdefault("image_differences", {})[label] = dict(
                different_pixels=int(np.any(pixels != initial, axis=2).sum()),
                empty_initial_cells=sum(
                    np.array_equal(pixels[y, x], blank[y, x]) for y, x in boxes
                ),
            )
    for label in captures:
        if not (path / (label + ".png")).is_file():
            row["errors"].append(f"{label}: missing PNG")
    checked_readback_only = set()
    for e in events:
        if e["status"] != "checked":
            continue
        moving = e["label"] == "camera_moved_pixels"
        matches = (
            e["hash"] not in (initial_hash, blank_hash)
            if moving
            else e["hash"] == initial_hash
        )
        stage = {
            "reveal_pixels": "frame_1",
            "visible_capture_pixels": "frame_2",
        }.get(e["label"], e["label"])
        if (
            (e["trial"], stage) in readback_only
            and not matches
            and e["matches"] is False
            and e["expected"] == initial_hash
        ):
            checked_readback_only.add((e["trial"], stage))
            continue
        if not e["matches"] or not matches or e["expected"] != initial_hash:
            row["errors"].append(f"trial {e['trial']}: {e['label']}")
        elif e["label"] == "reveal_pixels":
            row["first_redraw_matches"] += 1
        elif e["label"] == "restored_pixels":
            row["final_pose_matches"] += 1
        elif moving:
            row["camera_motion_checks"] += 1
    if raw["status"] == "passed" and case.get("cadence"):
        expected = plan["trials"]
        if (
            row["first_redraw_matches"]
            + sum(k == "frame_1" for _, k in checked_readback_only)
            != expected
            or row["saved_visible"] != expected
            or row["saved_blank"] != expected
        ):
            row["errors"].append("Redraw/PNG coverage")
        if (
            case["cadence"] != "rapid"
            and row["final_pose_matches"]
            + sum(k == "restored_pixels" for _, k in checked_readback_only)
            != expected
        ):
            row["errors"].append("Restored camera coverage")
        if (
            case["cadence"] == "orbit"
            and row["camera_motion_checks"] != expected
        ):
            row["errors"].append("Camera motion coverage")
    return row


def main():
    """同じ個数の初回像と各反復を照合し、完了・停止した試行を JSON で表示する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    rows, references = [], {}
    for root in args.directories:
        plan = normal._read(root / "plan.json")
        completed = {
            r["run"]: r
            for r in normal._read(root / "completed.json").get("runs", [])
        }
        rows.extend(
            _audit(root, plan, r, completed.get(r["label"], {}), references)
            for r in plan["runs"]
        )
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return int(any(row["errors"] or row["status"] != "passed" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
