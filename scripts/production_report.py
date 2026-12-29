"""Inspect finite render progress or archive whole-shot telemetry after verification.

No worker is launched. A live batch is counted separately from frames already
validated and installed. Paths and logs stay local. Numbers describe wall
time under the current hardware load, not a predictive benchmark.
"""

import argparse
import json
import re
import subprocess
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import mean, median

from campus_edit import FIRST, LAST, TOTAL, edit
from produce_sky import SHUTDOWN, clean_times, digest, save


def doc(p):
    return p.read_text() if p.suffix != ".json" else json.loads(p.read_text())


def largest(snaps):
    return {
        key: max(r[key] for r in snaps if key in r)
        for key in (
            "MemoryPeak",
            "MemorySwapCurrent",
            "vram_mib",
            "gpu_percent",
            "celsius",
        )
        if any(key in r for r in snaps)
    }


def rows(path):
    if path.exists():
        for line in path.read_text().splitlines():
            if line.endswith("}"):
                yield json.loads(line)


def running(base, stage):
    """Observe the local render without touching its lock, GPU or cache."""
    if stage and re.fullmatch(r"\d+-\d+-\d+", stage.name):
        try:
            state = subprocess.run(
                [
                    "systemctl",
                    "--user",
                    "show",
                    "hdu-cycles-" + stage.name + ".service",
                    "-p",
                    "ActiveState",
                    "-p",
                    "MainPID",
                ],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            )
            fields = dict(
                line.split("=", 1) for line in state.stdout.splitlines() if "=" in line
            )
            if (
                fields.get("ActiveState") == "active"
                and int(fields.get("MainPID", 0)) > 0
            ):
                return "Blender 正在运行，进程 " + fields["MainPID"]
        except (OSError, subprocess.TimeoutExpired, ValueError):
            pass
    try:
        locks = subprocess.run(
            ["lslocks", "--noheadings", "--notruncate", "--output", "PID,PATH"],
            capture_output=True,
            text=True,
            timeout=4,
            check=True,
        )
        target = str((base / ".lock").resolve())
        for line in locks.stdout.splitlines():
            if line.split(maxsplit=1)[1:] == [target]:
                return "制作程序仍在运行，当前可能在加载、核对成帧或切换批次"
        return "未发现本地制作进程持有此序列的写锁"
    except (OSError, subprocess.SubprocessError):
        return "无法确认本机进程，以下记录仅供回看"


def status(base):
    spec, index, stages = progress(base)
    count = sum(b - a + 1 for a, b in spec["ranges"])
    if len(index) == count:
        print(f"已登记全部 {count} 帧。完整性复验另用 verify。")
        return
    stage = stages[-1] if stages else None
    print(running(base, stage))
    print(
        f"已登记 {len(index)} / {count} 帧（{100 * len(index) / count:.1f}%），还差 {count - len(index)} 帧。"
    )
    if not stage:
        return
    event = stage / "status.json"
    if event.is_file():
        if doc(event)["exit"]:
            print("上个批次异常退出，临时图片不计入已登记帧。")
        return
    log = stage / "blender.log"
    if log.is_file():
        saved = [
            line
            for line in log.read_text(errors="replace").splitlines()
            if line.startswith("RENDER ")
        ]
        if saved:
            # These are never added to 'index'. A later OIDN error can reject them all.
            frame = Path(saved[-1][7:].rsplit(" ", 1)[0]).stem
            print(
                f"本批已写 {len(saved)} 张，最近第 {frame} 帧，整批退出并核验后才会登记。"
            )
        else:
            print("本批尚未写出第一帧。")
    readings = list(rows(stage / "telemetry.jsonl"))
    if readings:
        snap = readings[-1]
        ago = max(
            0, round(time.time() - datetime.fromisoformat(snap["time"]).timestamp())
        )
        print(
            f"最近记录距今 {ago} 秒。加载场景、降噪、存图和切换批次时 GPU 负载会变化。"
        )


def progress(base):
    spec = doc(base / "source.json")
    index = doc(base / "frames.json") if (base / "frames.json").exists() else {}
    count = sum(b - a + 1 for a, b in spec["ranges"])
    print(
        spec["revision"],
        spec["width"],
        "x",
        spec["height"],
        len(index),
        "/",
        count,
        "registered",
    )
    whole = []
    for n, s in enumerate(spec["shots"], 1):
        if all(str(f) in index for f in range(s["first"], s["last"] + 1)):
            whole.append(n)
    print("complete shots", *whole)
    stages = sorted(
        (
            p
            for p in (base / "batches").glob("*")
            if re.fullmatch(r"\d+-\d+-\d+", p.name)
        ),
        key=lambda p: int(p.name.split("-")[-1]),
    )
    t = [a["seconds"] for a in index.values()]
    if t:
        print(
            "accepted mean",
            round(mean(t), 2),
            "median",
            round(median(t), 2),
            "recent",
            round(mean(t[-48:]), 2),
        )
    if stages:
        latest = stages[-1]
        state = list(rows(latest / "telemetry.jsonl"))
        print(
            "latest",
            latest.name,
            "batch status",
            "returned" if (latest / "status.json").exists() else "open",
        )
        if state:
            print(state[-1])
    return spec, index, stages


def production(base):
    spec, index, stages = progress(base)
    v = spec["revision"]
    assert base.parent == Path("renders") and base.name.startswith(v + "-")
    assert spec["ranges"] == [[FIRST, LAST]]
    assert set(index) == {str(f) for f in range(FIRST, LAST + 1)}
    assert spec["sha256"] == digest(spec["scene"])
    assert all(digest(f"scripts/{name}.py") == h for name, h in spec["scripts"].items())
    batches = {
        p.name: doc(p / "status.json") for p in stages if (p / "status.json").is_file()
    }
    events = []
    by_stage = Counter(r["batch"] for r in index.values())
    for p in stages:
        if p.name not in batches:
            assert by_stage[p.name] == 0
            continue
        event = batches[p.name]
        if by_stage[p.name]:
            accepted_times = clean_times(p, spec)
            assert all(
                accepted_times.get(idx) == row["seconds"]
                for idx, row in index.items()
                if row["batch"] == p.name
            )
        readings = list(rows(p / "telemetry.jsonl"))
        events.append(
            {
                "batch": p.name,
                "start": event["start"],
                "end": event["end"],
                "elapsed": event["elapsed"],
                "samples": event["samples"],
                "range": [event["first"], event["last"]],
                "accepted": by_stage[p.name],
                "exit": event["exit"],
                "peaks": largest([event["peaks"], *readings]),
                "telemetry_samples": len(readings),
                "shutdown_32_bytes": SHUTDOWN
                in (p / "blender.log").read_text(errors="replace"),
                "log_sha256": digest(p / "blender.log"),
                "telemetry_sha256": digest(p / "telemetry.jsonl"),
            }
        )
    assert sum(x["accepted"] for x in events) == TOTAL
    start = min(datetime.fromisoformat(r["start"]) for r in events)
    end = max(datetime.fromisoformat(r["end"]) for r in events)
    shots = []
    for shot, locked in zip(edit(), spec["shots"], strict=True):
        a, b = shot["first"], shot["last"]
        assert (a, b, shot["name"]) == (locked["first"], locked["last"], locked["name"])
        times = []
        for f in range(a, b + 1):
            row = index[str(f)]
            item = batches[row["batch"]]
            assert a <= item["first"] <= f <= item["last"] <= b
            assert locked["samples"] == row["samples"] == item["samples"]
            assert len(row["sha256"]) == 64 and row["seconds"] > 0
            times.append(row["seconds"])
        shots.append(
            {
                **locked,
                "frames": len(times),
                "sum_s": round(sum(times), 2),
                "mean_s": round(mean(times), 3),
                "median_s": round(median(times), 3),
                "longest_s": max(times),
            }
        )
    assert sum(s["frames"] for s in shots) == TOTAL
    summary = {
        "revision": v,
        "source": str(base),
        "scene_sha256": spec["sha256"],
        "spec_sha256": digest(base / "source.json"),
        "frames_sha256": digest(base / "frames.json"),
        "accepted": len(index),
        "width": spec["width"],
        "denoise_device": spec["denoise_device"],
        "oidn_budget": spec.get("oidn_budget"),
        "tile_size": spec.get("tile_size"),
        "worker_log_policy": spec["worker_log_policy"],
        "height": spec["height"],
        "fps": spec["fps"],
        "first_batch_utc": start.isoformat(),
        "last_batch_utc": end.isoformat(),
        "elapsed_s": (end - start).total_seconds(),
        "batch_process_s": round(sum(x["elapsed"] for x in events), 2),
        "accepted_render_s": round(sum(x["sum_s"] for x in shots), 2),
        "peaks": largest([x["peaks"] for x in events]),
        "finished_batches": len(events),
        "nonzero_exits": sum(x["exit"] != 0 for x in events),
        "incomplete_events": [p.name for p in stages if p.name not in batches],
        "notes": "Elapsed time includes all pauses between first and last completed batch. Frame times exclude process start and external validation. MemoryPeak (bytes) includes file cache under systemd. MemorySwapCurrent is sampled swap in bytes, not an allocation limit. GPU values are device totals sampled every 12 seconds, not maxima guaranteed at every instant. Temperature omitted when unsupported. No script output includes user home paths.",
        "shots": shots,
        "batches": events,
    }
    dest = Path(f"data/metadata/{v}-production.json")
    assert not dest.exists() or doc(dest) == summary
    save(dest, summary)
    print(dest, summary["elapsed_s"], summary["peaks"], summary["nonzero_exits"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument(
        "--archive",
        action="store_true",
        help="require all 2304 entries and record statistics",
    )
    args = p.parse_args()
    (production if args.archive else status)(args.source)
