"""Distinguish time spent rendering each frame from worker and retry time.

The seven original frame caches stay on the workstation. --save verifies their
PNG contents and signed receipts. --check uses only the portable reports.
No render is started and a cache being written is never opened for repair.
"""

import argparse
import fcntl
import json
import math
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path
from statistics import median

import axis_uhd
import produce_sky as core

META = Path("data/metadata")
REPORT = META / "xiasha76-render-time.json"
SOURCES = {
    "film": ("sky-1920", "production", 56001, 58304),
    "D05": ("d05-3840", "d05-uhd", 56433, 56528),
    "D13": ("axis-3840", "axis-uhd", 57153, 57344),
    "D14": ("rooms-3840", "d14-uhd", 57345, 57416),
    "D15": ("d15-3840", "d15-uhd", 57417, 57512),
    "D17": ("d17-3840", "d17-uhd", 57585, 57824),
    "D18": ("d18-3840", "lake-uhd", 57825, 57968),
}


def read(p):
    return json.loads(p.read_bytes())


def measure(rows, stages):
    """Count each accepted batch exactly once, even for multi-frame jobs."""
    accepted = defaultdict(list)
    for frame, row in rows.items():
        assert math.isfinite(row["seconds"]) and row["seconds"] > 0
        accepted[row["batch"]].append(int(frame))
    assert accepted.keys() <= stages.keys()
    ok, rejected, unfinished = [], [], 0
    for name, status in stages.items():
        if status is None:
            assert name not in accepted
            unfinished += 1
            continue
        assert math.isfinite(status["elapsed"]) and status["elapsed"] > 0
        if name not in accepted:
            rejected.append(status["elapsed"])
            continue
        assert status["exit"] == 0
        actual = sorted(accepted[name])
        assert actual == list(range(status["first"], status["last"] + 1))
        assert all(rows[str(f)]["samples"] == status["samples"] for f in actual)
        ok.append(status["elapsed"])
    costs = [r["seconds"] for r in rows.values()]
    sizes = [len(v) for v in accepted.values()]
    result = {
        "frames": len(costs),
        "accepted_batches": len(ok),
        "accepted_process_s": round(math.fsum(ok), 3),
        "accepted_render_s": round(math.fsum(costs), 3),
        "median_frame_s": round(median(costs), 3),
        "min_frame_s": min(costs),
        "max_frame_s": max(costs),
        "min_batch": min(sizes),
        "max_batch": max(sizes),
        "other_finished_batches": len(rejected),
        "other_finished_process_s": round(math.fsum(rejected), 3),
        "batches_without_status": unfinished,
    }
    assert result["accepted_render_s"] <= result["accepted_process_s"]
    return result


def receipt(key):
    return META / ("xiasha76-" + SOURCES[key][1] + ".json")


def check_row(key, row):
    _, _, a, b = SOURCES[key]
    source = receipt(key)
    reference = read(source)
    assert row["receipt_sha256"] == core.digest(source)
    assert row["scene_sha256"] == reference["scene_sha256"]
    assert row["index_sha256"] == reference["frames_sha256"]
    assert row["frames"] == b - a + 1
    assert row["min_frame_s"] <= row["median_frame_s"] <= row["max_frame_s"]
    if key == "film":
        assert row["spec_sha256"] == reference["spec_sha256"]
        assert abs(row["accepted_render_s"] - reference["accepted_render_s"]) < 0.02
        assert row["accepted_batches"] + row["other_finished_batches"] == len(
            reference["batches"]
        )
        assert (
            abs(
                row["accepted_process_s"]
                + row["other_finished_process_s"]
                - reference["batch_process_s"]
            )
            < 0.02
        )
    else:
        assert reference["range"] == [a, b] and reference["samples"] == 72
        assert row["accepted_batches"] == reference["accepted_batches"]
        assert row["accepted_process_s"] == reference["accepted_s"]
        if key != "D13":
            assert row["spec_sha256"] == reference["source_sha256"]


def inspect(key, scene):
    folder, _, a, b = SOURCES[key]
    root = Path("renders") / ("xiasha76-" + folder)
    assert not root.is_symlink() and root.resolve() == core.ROOT / root
    with (root / ".lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        spec = read(root / "source.json")
        assert spec["sha256"] == scene and spec["scene"] == "scenes/xiasha76.blend"
        assert spec["revision"] == "xiasha76" and spec["fps"] == 24
        assert (spec["width"], spec["height"]) == (
            (1920, 1080) if key == "film" else (3840, 2160)
        )
        assert all(
            core.digest("scripts/" + k + ".py") == v for k, v in spec["scripts"].items()
        )
        if key == "D13":
            assert spec == read(receipt(key))["spec"]
        with nullcontext() if key == "film" else axis_uhd.cpu_logs(core):
            rows = core.load_records(root, spec, True)
        assert sorted(map(int, rows)) == list(range(a, b + 1))
        if key != "film":
            assert {r["samples"] for r in rows.values()} == {72}
        stages = {}
        for entry in (root / "batches").iterdir():
            if entry.is_dir():
                assert not entry.is_symlink()
                status = entry / "status.json"
                stages[entry.name] = read(status) if status.is_file() else None
        row = measure(rows, stages)
        row.update(
            spec_sha256=core.digest(root / "source.json"),
            index_sha256=core.digest(root / "frames.json"),
            scene_sha256=scene,
            receipt_sha256=core.digest(receipt(key)),
            raw_png_bytes=sum((root / (f + ".png")).stat().st_size for f in rows),
        )
        check_row(key, row)
        return row


def review(rows):
    assert set(rows) == set(SOURCES)
    assert len({r["scene_sha256"] for r in rows.values()}) == 1
    for key, row in rows.items():
        check_row(key, row)
    native = [v for k, v in rows.items() if k != "film"]
    totals = {
        k: round(math.fsum(r[k] for r in native), 3)
        for k in ("accepted_render_s", "accepted_process_s", "other_finished_process_s")
    }
    for k in (
        "frames",
        "raw_png_bytes",
        "accepted_batches",
        "other_finished_batches",
        "batches_without_status",
    ):
        totals[k] = sum(v[k] for v in native)
    assert totals["frames"] == 840
    return {
        "revision": "xiasha76",
        "scope": "Workstation raw, registered frame caches. Process time includes worker setup and exit, per-frame render time is nested within it. Other completed launches have no registered output. Unfinished jobs, separate studies, downtime, post, verification and encoding are not included. Times are not project wall time.",
        "checks": core.digest(__file__),
        "per_cache": rows,
        "native_totals": totals,
    }


def main():
    if not __debug__ or Path.cwd() != core.ROOT:
        raise SystemExit("Use checked Python from the project root")
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--save", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--cache", choices=SOURCES)
    opts = parser.parse_args()
    if opts.check:
        data = read(REPORT)
        assert review(data["per_cache"]) == data
        print("PORTABLE RECEIPTS AGREE", data["native_totals"])
        return
    scene = core.digest("scenes/xiasha76.blend")
    if opts.cache:
        print(opts.cache, inspect(opts.cache, scene))
        return
    if REPORT.exists():
        raise FileExistsError(REPORT)
    rows = {}
    for key in SOURCES:
        rows[key] = inspect(key, scene)
        print("VERIFIED", key, rows[key]["frames"], flush=True)
    result = review(rows)
    with REPORT.open("x") as out:
        json.dump(result, out, indent=1, allow_nan=False)
        out.write("\n")
    print(result["native_totals"])


if __name__ == "__main__":
    main()
