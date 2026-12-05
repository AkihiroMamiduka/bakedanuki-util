"""通常型比較の計画・試行開始・描画結果・プロセス終了を照合する。"""

import argparse
import collections
import hashlib
import json
from pathlib import Path
import statistics


def _read(path):
    return (
        json.loads(path.read_text(encoding="utf-8-sig"))
        if path.is_file()
        else {}
    )


def _run(root, plan, run, completed):
    directory = root / run["label"]
    status = completed.get("state", "pending")
    metadata = _read(root / "inputs" / (run["label"] + ".json"))
    spec = metadata["normal_case"]
    result = _read(directory / "results.json")
    process = _read(directory / "process_exit.json")
    launcher = _read(directory / "launcher_exit.json")
    attempts = directory / "attempts.jsonl"
    events = (
        [
            json.loads(line)
            for line in attempts.read_text(encoding="utf-8").splitlines()
        ]
        if attempts.is_file()
        else []
    )
    phase = plan["phase"]
    scenes = result.get("scenes", [])
    entered = collections.Counter(
        e["label"] for e in events if e["status"] == "started"
    )
    finished = collections.Counter(
        e["label"] for e in events if e["status"] == "finished"
    )
    audit = []
    row = dict(
        case=run["case_name"],
        appearance=spec["appearance"],
        phase=phase,
        order=run["pass"],
        status=status,
        native_exit=process.get("actual_exit_code"),
        timeout=process.get("timed_out"),
        requested_exit=result.get("requested_exit_code"),
        result_status=result.get("status"),
        last_event=events[-1] if events else None,
        cold=[finished["cold_scene"], entered["cold_scene"]],
        initial=[finished["initial_scene"], entered["initial_scene"]],
        repeat=[finished["same_scene_reveal"], entered["same_scene_reveal"]],
        visible_images=sorted({s["image"]["rgba_sha256"] for s in scenes}),
        foreground=sorted(
            {s["initial_guard"]["foreground_valid"] for s in scenes}
        ),
        measurements={},
        errors=audit,
    )
    if status != "passed":
        row["failure"] = result.get("error") or completed.get("launch_error")
        progress = _read(directory / "progress.json")
        row["last_stage"] = (
            _read(directory / "visibility_progress.json") or progress
        )
        if status == "test_failed" and "前面状態を確認できません" in (
            row["failure"] or ""
        ):
            row["failure_kind"] = "foreground_precondition"
        elif (
            status == "exited_without_results"
            and (process.get("actual_exit_code") or 0) < 0
        ):
            row["failure_kind"] = "abnormal_process_exit"
        else:
            row["failure_kind"] = status
        return row
    if (
        process.get("actual_exit_code") != 0
        or process.get("timed_out")
        or launcher.get("exit_code") != 0
        or result.get("requested_exit_code") != 0
        or result.get("status") != "passed"
    ):
        audit.append("exit")
    if result.get("backend") != metadata or run["node_type"] not in result.get(
        "registrations", {}
    ):
        audit.append("metadata/registration")
    config = _read(directory / "config.json")
    if run["plugin"]:
        actual = result.get("runtime", {}).get("plugin") or {}
        expected = plan["hashes"][run["plugin"]]
        if expected != actual.get("sha256") or expected != actual.get(
            "archive_sha256"
        ):
            audit.append("loaded DLL")
    if phase == "Refresh":
        helper = directory / "support_normal_refresh.py"
        expected = next(
            (
                value
                for path, value in plan["hashes"].items()
                if Path(path).name == "normal_refresh.py"
            ),
            None,
        )
        if (
            not helper.is_file()
            or hashlib.sha256(helper.read_bytes()).hexdigest() != expected
        ):
            audit.append("refresh helper")
    if (
        config.get("counts") != plan["counts"]
        or config.get("frames") != plan["frames"]
        or config.get("trials") != plan["trials"]
    ):
        audit.append("launch config")
    required = plan["trials"] if phase == "Visibility" else 1
    if len(scenes) != required or len(row["visible_images"]) != 1:
        audit.append("scene/image count")
    for scene in scenes:
        guard = scene["initial_guard"]
        if (
            scene["count"] != plan["counts"][0]
            or scene["independent_shapes"] != plan["counts"][0]
            or scene["independent_transforms"] != plan["counts"][0]
            or scene["image"]["matches_blank"]
            or not scene["blank_image"]["matches_blank"]
        ):
            audit.append("scene contents")
        if (
            guard["viewport"] != [956, 676]
            or not guard["active_view"]
            or phase == "Timing"
            and not guard["foreground_valid"]
        ):
            audit.append("view")
    if phase == "Visibility":
        if (
            row["cold"] != [required, required]
            or len(result["visibility_cycles"]) != required
        ):
            audit.append("cold trials")
    elif phase == "SameScene":
        if (
            row["initial"] != [1, 1]
            or row["repeat"] != [plan["trials"]] * 2
            or len(result["same_scene_reveals"]) != plan["trials"]
        ):
            audit.append("same-scene trials")
    else:
        raw = (
            result["measurements"]
            if phase == "Timing"
            else result.get("transform_refresh", {})
        )
        if len(raw) != (4 if phase == "Timing" else 2):
            audit.append("measurement coverage")
        for name, record in raw.items():
            display = name.split("/", 2)[-1] if phase == "Timing" else name
            samples = record["samples"]
            target = plan["frames"] - int(display.startswith("play_"))
            if len(samples) != plan["trials"] or any(
                s["draws"] != target for s in samples
            ):
                audit.append(name + "/draws")
            if phase == "Timing" and (
                entered[name] != plan["trials"]
                or finished[name] != plan["trials"]
            ):
                audit.append(name + "/attempts")
            row["measurements"][display] = statistics.median(
                s["ms"] for s in samples
            )
    if audit:
        row["status"] = "audit_failed"
    return row


def main():
    """指定した計画の全起動を集計し、未完・失敗を終了コードに反映する。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", type=Path, nargs="+")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows = []
    for root in args.directories:
        plan = _read(root / "plan.json")
        completed = {
            r["run"]: r for r in _read(root / "completed.json").get("runs", [])
        }
        for run in plan["runs"]:
            rows.append(_run(root, plan, run, completed.get(run["label"], {})))
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for row in rows:
            cases = " ".join(
                f"{k}={v:.3f}" for k, v in row["measurements"].items()
            )
            print(
                f'{row["case"]:15} {row["phase"]:10} {row["order"]:8} {row["status"]:18} '
                f'cold={row["cold"]} initial={row["initial"]} repeat={row["repeat"]} {cases}'
            )
            if row.get("failure_kind") != row["status"] and row.get(
                "failure_kind"
            ):
                print("  " + row["failure_kind"])
            if row["errors"]:
                print("  " + ", ".join(row["errors"]))
    return int(any(r["status"] != "passed" for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
