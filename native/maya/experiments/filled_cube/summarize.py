"""起動条件・実描画の一致を検査し、独立起動ごとの中央値を集計する。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def expected_measurements(config, meta):
    expected = set()
    if not meta["timing"]:
        return expected
    for node_type in meta["types"]:
        deform = meta["matrix"] and node_type.endswith("DeformableCube")
        for count in config["counts"]:
            for view in meta.get("wire_views", [None]):
                name = f"{node_type}/{count}/" + (view + "/" if view else "")
                if not view or not deform:
                    expected.update((name + "parent_drag", name + "one_drag"))
                conditions = {count} if view and deform else {"unconnected"}
                if deform and not view:
                    conditions.update((0, min(100, count), count))
                for mode in ("off", "evaluation"):
                    for condition in conditions:
                        expected.add(name + f"play_{condition}/{mode}")
                    if deform and not view:
                        expected.add(name + "after_stop/" + mode)
    return expected


def summarize(root: Path, included: set[str] | None = None) -> dict:
    runs = []
    comparisons = {}
    failures = []
    for directory in sorted(path.parent for path in root.rglob("config.json")):
        run_id = directory.relative_to(root).as_posix()
        if included and run_id not in included:
            continue
        config = load(directory / "config.json")
        if "phase" not in config.get("run_metadata", {}):
            continue
        meta = config["run_metadata"]
        raw = directory / "results.json"
        exit_file = directory / "launcher_exit.json"
        completed = raw.is_file() and exit_file.is_file()
        result = load(raw) if raw.is_file() else {}
        cycles = result.get("visibility_cycles")
        wanted = (
            set()
            if cycles is not None
            else expected_measurements(config, meta)
        )
        measured = set(result.get("measurements", {}))
        mismatched_samples = []
        for name, row in result.get("measurements", {}).items():
            target_draws = (
                config["frames"] - 1 if "/play_" in name else config["frames"]
            )
            if len(row["samples"]) != config["trials"] or any(
                s["draws"] != target_draws for s in row["samples"]
            ):
                mismatched_samples.append(name)
        passed = (
            completed
            and load(exit_file)["exit_code"] == 0
            and result.get("status") == "passed"
            and measured == wanted
            and not mismatched_samples
            and (
                cycles is None
                or (
                    len(cycles)
                    == config["trials"]
                    * len(meta["types"])
                    * len(config["counts"])
                    and all(row["blank"] != row["visible"] for row in cycles)
                )
            )
        )
        runs.append(
            {
                "directory": run_id,
                "plugin": config["plugin_sha256"],
                "probe": config["benchmark_sha256"],
                "phase": (
                    meta["phase"] if cycles is None else "scene_visibility"
                ),
                "backend": meta["backend"],
                "matrix": meta["matrix"],
                "edges": meta["edges"],
                "appearance": meta["appearance"],
                "reverse": meta["reverse"],
                "passed": passed,
                "errors": result.get("failures", []),
                "missing_conditions": sorted(wanted - measured),
                "unexpected_conditions": sorted(measured - wanted),
                "incorrect_trial_or_draw_count": mismatched_samples,
            }
        )
        if not passed:
            failures.append(run_id)
            continue
        for name, record in result.get("measurements", {}).items():
            view = name.split("/")[2]
            appearance = (
                "wireframe" if view == "Wireframe" else meta["appearance"]
            )
            used_wire = view == "ShadedAfterWire" or meta.get("wire_history")
            group = "/".join(
                (
                    config["maya_version"],
                    str(config["frames"]),
                    meta["phase"],
                    appearance,
                    "wire-used" if used_wire else "fresh",
                    name,
                )
            )
            backend = (
                meta["backend"]
                + ("-replace" if meta.get("replace_item") else "")
                + ("/edges" if meta["edges"] else "/faces")
            )
            rows = comparisons.setdefault(group, {})
            rows.setdefault(backend, []).append(
                {
                    "directory": run_id,
                    "reverse": meta["reverse"],
                    "ms": record["median_ms"],
                    "trials": len(record["samples"]),
                    "draws": sorted({s["draws"] for s in record["samples"]}),
                    "images": record.get("images"),
                    "wire_reference": record.get("wire_reference"),
                    "handle": record.get("handle"),
                    "delta": record["samples"][0].get("delta"),
                    "size": record["viewport"],
                }
            )
    checks = {}
    for group, variants in comparisons.items():
        records = [record for rows in variants.values() for record in rows]
        # 輪郭と面の比較では意図的に画素が異なる。全ケースで入力と描画回数を照合する。
        invariant = ("size", "handle", "draws", "delta")
        checks[group] = {
            key: len(
                {json.dumps(record[key], sort_keys=True) for record in records}
            )
            == 1
            for key in invariant
        }
        checks[group]["independent_reverse_pair"] = all(
            {row["reverse"] for row in rows} == {False, True}
            for rows in variants.values()
        )
        checks[group]["compared_variants"] = len(variants)
        for appearance in ("faces", "edges"):
            images = [
                row["images"]
                for variant, rows in variants.items()
                if variant.endswith("/" + appearance)
                for row in rows
                if row["images"] is not None
            ]
            if images:
                checks[group]["images_" + appearance] = (
                    len(
                        {json.dumps(image, sort_keys=True) for image in images}
                    )
                    == 1
                )
        if any(row["wire_reference"] for row in records):
            if group.split("/")[3] == "smoothShaded":
                checks[group]["same_shaded_surface"] = (
                    len({row["wire_reference"] for row in records}) == 1
                )
                poses = [row["images"] for row in records if row["images"]]
                if poses:
                    checks[group]["same_shaded_playback"] = (
                        len(
                            {
                                json.dumps(value, sort_keys=True)
                                for value in poses
                            }
                        )
                        == 1
                    )
            else:
                for style in ("faces", "edges"):
                    refs = [
                        row["wire_reference"]
                        for variant, rows in variants.items()
                        if variant.endswith("/" + style)
                        for row in rows
                    ]
                    if refs:
                        checks[group]["wire_display_" + style] = (
                            len(set(refs)) == 1
                        )
    missing = sorted((included or set()) - {run["directory"] for run in runs})
    return {
        "runs": runs,
        "missing": missing,
        "failed_or_incomplete": failures,
        "measurements": comparisons,
        "same_inputs_and_images": checks,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--runs",
        nargs="+",
        help="Include only these relative launch directories",
    )
    parser.add_argument(
        "--table",
        action="store_true",
        help="Print launch medians and paired coverage",
    )
    args = parser.parse_args()
    report = summarize(args.directory, set(args.runs) if args.runs else None)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        f"{len(report['runs'])} launches, {len(report['measurements'])} comparison conditions."
    )
    if report["missing"] or report["failed_or_incomplete"]:
        print(
            "Missing:",
            report["missing"],
            "Failed or incomplete:",
            report["failed_or_incomplete"],
        )
    if args.table:
        print("condition\tbackend\tforward_ms\treverse_ms\tmatch")
        for condition, variants in sorted(report["measurements"].items()):
            checks = report["same_inputs_and_images"][condition]
            matches = (
                all(
                    value
                    for key, value in checks.items()
                    if key != "compared_variants"
                )
                and checks["compared_variants"] >= 2
            )
            for variant, rows in sorted(variants.items()):
                values = [
                    ", ".join(
                        f"{row['ms']:.3f}"
                        for row in rows
                        if row["reverse"] == reverse
                    )
                    or "-"
                    for reverse in (False, True)
                ]
                print("\t".join([condition, variant, *values, str(matches)]))
