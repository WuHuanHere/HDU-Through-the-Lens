"""Native UHD photography for two missing shots in the 76 B edit.

Run via worker_buffers76.py daybreak-uhd on the validated production machine.
Each Blender exits before the next exposure. Only complete, checked batches
enter a resumable manifest. W16 and H15 must not use D16 or D15 footage.
"""

import argparse
import fcntl
import json
import math
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import daybreak_capture76 as hd
import numpy as np
import oidn_budget
import produce_sky as core
from daybreak_assets76 import EDIT, FLIGHT, PRINT, RAW
from daybreak_edit76 import FPS, SCENE, TOTAL, timeline
from daybreak_low_memory76 import memory
from daybreak_sources76 import doc, save_new, sha
from PIL import Image

# Target the three-frame windows of largest tracked excursion in the HD cut.
CENTRE = {"H15": 57447, "W16": 57613}
TAKES = {t.key: t for t in timeline() if t.key in CENTRE}
MOTION = EDIT.with_name("xiasha76-daybreak-motion.json")
RAW_HD = {"H15": RAW, "W16": Path("renders/xiasha76-wind-1920")}
EXTRA = ("daybreak_uhd_camera76", "daybreak_uhd76", "worker_buffers76", "oidn_budget")
PROOF = "f58947d1cc652f0d99f21917c48f68d1145537ca303a9d2d375047235cc27265"
LOCK = "b9d9b1835d1774323b5a4ebcf3c0c4bbc409140698ca4e7c7107bf6f34a8c3fb"


def target(key):
    if key not in TAKES:
        raise ValueError(key)
    return Path("renders") / f"xiasha76-daybreak-{key.lower()}-3840"


def pilot(key):
    return list(range(CENTRE[key] - 1, CENTRE[key] + 2))


def recipe(key):
    t = TAKES[key]
    entry = doc(EDIT)
    record = doc(PRINT)
    assert entry["scene_sha256"] == record["scene_sha256"] == sha(SCENE) == PROOF
    assert sha(EDIT) == record["edl_sha256"] == LOCK
    assert entry["flight_sha256"] == sha(FLIGHT)
    data = hd.profile(False, "GPU")
    assert data == doc(RAW / "source.json")
    assert data["fps"] == FPS == 24 and data["samples"] == 72
    assert data["width"] == 1920 and len(data["frames"]) == 575
    sheet = next(x for x in entry["shots"] if x["key"] == key)
    assert sheet["camera"] == t.camera and sheet["stage"] == [t.first, t.last]
    assert sheet["edit_1based"] == [t.start + 1, t.stop]
    assert entry["frames"] == TOTAL and 0 < t.size == sheet["frames"]
    assert set(pilot(key)) <= set(range(t.first, t.last + 1))
    assert doc(MOTION)["edl_sha256"] == LOCK
    excursion = next(x for x in doc(MOTION)["shots"] if x["name"] == t.camera)
    assert excursion["worst"]["source_frame"] == CENTRE[key]
    old = RAW_HD[key] / "frames.json"
    raw = doc(old)
    history = doc(Path(sheet["receipt"]))
    assert sha(Path(sheet["receipt"])) == sheet["receipt_sha256"]
    assert history["input"]["shot"] == t.camera
    for i in range(t.first, t.last + 1):
        j = i - history["input"]["range"][0]
        assert raw[str(i)]["sha256"] == history["input"]["source"][j]
        assert raw[str(i)]["camera"] == t.camera
    data["scripts"].update({k: sha(Path(f"scripts/{k}.py")) for k in EXTRA})
    data.update(
        width=3840,
        height=2160,
        tile_size=2048,
        denoise_device="CPU",
        take=key,
        camera=t.camera,
        edl_sha256=LOCK,
        shots=[
            {
                "name": t.camera,
                "first": t.first,
                "last": t.last,
                "light": t.light,
                "samples": 72,
            }
        ],
        frames=list(range(t.first, t.last + 1)),
        pilot=pilot(key),
        source_hd_sha256=sha(old),
        shot_receipt=sheet["receipt_sha256"],
        revision="xiasha76-daybreak-b-uhd",
    )
    return data


def validate_batch(folder, spec):
    status = doc(folder / "status.json")
    frame = status["frame"]
    assert re.fullmatch(rf"{frame}-[0-9]+", folder.name) and frame in spec["frames"]
    assert status["exit"] == 0 and status["scene_sha256"] == PROOF
    assert status["source_sha256"] == sha(folder.parents[1] / "source.json")
    log = folder / "blender.log"
    assert sha(log) == status["log_sha256"]
    lines = log.read_text(errors="replace").splitlines()
    failed = core.render_errors(lines)
    if failed:
        raise RuntimeError((folder, failed[:4]))
    light = spec["shots"][0]["light"]
    for text in (
        "Blender quit",
        "TBB SOFT 4000",
        "TILE 2048",
        "DENOISE CPU",
        "COMPOSITOR CPU FULL",
        "HDU RENDER BUFFERS 12884901888",
        f"UHD TAKE {frame} {spec['camera']} 3840 72 {light}",
        f"UHD SHUTTER {frame} -0.22 0 +0.22",
        f"UHD COMPLETE {frame} {PROOF}",
    ):
        assert lines.count(text) == 1, (log, text)
    assert "DENOISE GPU" not in lines and lines.count(oidn_budget.MARK) >= 3
    assert any(x.startswith("DEVICE OPTIX ") for x in lines)
    heaps = [x.split() for x in lines if x.startswith("HDU SCRATCH HEAP requested")]
    assert len(heaps) >= 3 and all(int(x[-2]) == 0 for x in heaps)
    timing = [x for x in lines if x.startswith("RENDER ")]
    assert (
        len(timing) == 1
        and Path(timing[0][7:].rsplit(" ", 1)[0]) == folder.resolve() / f"{frame}.png"
    )
    seconds = float(timing[0].rsplit(" ", 1)[1])
    assert 0 < seconds <= status["elapsed"]
    return seconds


def verify(folder, spec, *, complete=False, images=False):
    assert folder.resolve(strict=True) == core.ROOT / target(spec["take"])
    assert doc(folder / "source.json") == spec
    path = folder / "frames.json"
    seen = doc(path) if path.is_file() else {}
    assert set(seen) == {x.stem for x in folder.glob("*.png")}
    assert set(seen) <= set(map(str, spec["frames"]))
    if complete:
        assert set(seen) == set(map(str, spec["frames"]))
    for name, record in seen.items():
        batch = record["batch"]
        assert re.fullmatch(rf"{name}-[0-9]+", batch)
        p = folder / (name + ".png")
        assert p.resolve() == core.ROOT / p and p.is_file()
        parent = folder / "batches" / batch
        assert parent.resolve() == core.ROOT / parent
        assert record["seconds"] == validate_batch(parent, spec)
        assert record["samples"] == 72 and record["camera"] == spec["camera"]
        assert record["sha256"] == (core.inspect_png(p, spec) if images else sha(p))
    return seen


def command(a, spec, frame, unit, directory):
    return [
        "systemd-run",
        "--user",
        "--wait",
        "--pipe",
        "--collect",
        "--quiet",
        "--working-directory=" + str(core.ROOT),
        "--unit=" + unit,
        "--setenv=PATH=" + os.environ["PATH"],
        "--setenv=OPENBLAS_NUM_THREADS=1",
        "--setenv=OMP_NUM_THREADS=4",
        "--setenv=MALLOC_ARENA_MAX=2",
        "-p",
        "Nice=7",
        "-p",
        f"MemoryMax={a.ram}M",
        "-p",
        f"MemorySwapMax={a.swap}M",
        "-p",
        "LimitCORE=0",
        *oidn_budget.environment(spec["oidn_budget"]),
        "blender",
        "-b",
        "--factory-startup",
        "-t",
        "4",
        "--disable-autoexec",
        "--disable-depsgraph-on-file-load",
        spec["scene"],
        "--python-exit-code",
        "1",
        "-P",
        "scripts/host_composite.py",
        "-P",
        "scripts/daybreak_uhd_camera76.py",
        "-f",
        str(frame),
        "--",
        "--width",
        "3840",
        "--samples",
        "72",
        "--out",
        str(directory.resolve()),
        "--device",
        "OPTIX",
        "--denoise-device",
        "CPU",
        "--tile-size",
        "2048",
        "--indices",
        str(frame),
    ]


def launch(a, folder, spec, frame):
    assert frame in spec["frames"] and sha(FLIGHT) == spec["proof"]
    assert all(sha(Path(f"scripts/{k}.py")) == v for k, v in spec["scripts"].items())
    assert sha(SCENE) == PROOF and sha(EDIT) == LOCK
    assert Path(shutil.which("blender")).parent.name.startswith("allocator-")
    assert not subprocess.run(
        ["pgrep", "-x", "blender"], check=False, capture_output=True
    ).stdout
    ram, swap, vram = memory()
    disk = shutil.disk_usage(".").free // 2**20
    print(core.utc(), "FREE MiB", ram, swap, vram, disk, flush=True)
    if ram < 6000 or swap < a.swap + 1800 or vram < 5500 or disk < 25 * 1024:
        raise RuntimeError("Check system headroom before the next exposure")
    batch = folder / "batches" / f"{frame}-{time.time_ns()}"
    batch.mkdir(parents=True)
    assert batch.resolve() == core.ROOT / batch
    unit = "hdu-day-uhd-" + batch.name + ".service"
    cmd = command(a, spec, frame, unit, batch)
    log = batch / "blender.log"
    report = {
        "frame": frame,
        "scene_sha256": PROOF,
        "start": core.utc(),
        "source_sha256": sha(folder / "source.json"),
        "ram_mib": a.ram,
        "swap_mib": a.swap,
        "peaks": {},
    }
    start = time.monotonic()
    with log.open("xb") as stream, (batch / "telemetry.jsonl").open("x") as stats:
        print(core.utc(), spec["camera"], frame, flush=True)
        job = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT)
        try:
            while job.poll() is None:
                try:
                    job.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    row = core.telemetry(unit)
                    print(json.dumps(row), file=stats, flush=True)
                    for k, v in row.items():
                        if isinstance(v, int):
                            report["peaks"][k] = max(v, report["peaks"].get(k, 0))
        except BaseException:
            subprocess.run(["systemctl", "--user", "stop", unit], check=False)
            job.wait()
            raise
    report.update(
        end=core.utc(),
        elapsed=round(time.monotonic() - start, 3),
        exit=job.returncode,
        log_sha256=sha(log),
    )
    core.save(batch / "status.json", report)
    if job.returncode:
        raise RuntimeError(f"Inspect {log}")
    seconds = validate_batch(batch, spec)
    path = batch / f"{frame}.png"
    digest = core.inspect_png(path, spec)
    return path, {
        "samples": 72,
        "seconds": seconds,
        "sha256": digest,
        "camera": spec["camera"],
        "batch": batch.name,
    }


def study(spec, seen):
    key = spec["take"]
    take = TAKES[key]
    raw = RAW_HD[key]
    cache = doc(raw / "frames.json")
    results = []

    def reduced(path):
        with Image.open(path) as im:
            return np.array(
                im.convert("L").resize((480, 270), Image.Resampling.LANCZOS), dtype="f"
            )

    for frame in pilot(key):
        src = target(key) / f"{frame}.png"
        assert sha(src) == seen[str(frame)]["sha256"]
        low = reduced(src)
        errors = {}
        for j in range(max(frame - 1, take.first), min(frame + 1, take.last) + 1):
            high = raw / f"{j}.png"
            assert sha(high) == cache[str(j)]["sha256"]
            diff = low - reduced(high)
            errors[str(j)] = round(float(np.mean(abs(diff))), 5)
            if j == frame:
                psnr = round(
                    10 * math.log10(255**2 / max(1e-8, float(np.mean(diff**2)))), 4
                )
                offset = round(float(np.mean(diff)), 5)
        assert min(errors, key=errors.get) == str(frame), (frame, errors)
        assert abs(offset) < 2.0 and psnr > 31, (frame, offset, psnr)
        results.append(
            {
                "frame": frame,
                "luma_mae": errors,
                "mean_delta": offset,
                "psnr": psnr,
                "sha256": seen[str(frame)]["sha256"],
            }
        )
    evidence = {
        "key": key,
        "method": "480x270 Lanczos luma vs signed HD raw and in-shot neighbours",
        "trials": results,
        "source_sha256": sha(target(key) / "source.json"),
    }
    save_new(target(key) / "study.json", evidence)
    print("PILOT", key, results, flush=True)


def run(a, key):
    spec = recipe(key)
    out = target(key)
    if a.mode == "plan":
        print(spec["camera"], len(spec["frames"]), pilot(key))
        return
    if a.mode == "pilot":
        out.mkdir(exist_ok=True)
    assert out.resolve(strict=True) == core.ROOT / out
    with (out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        source = out / "source.json"
        if not source.exists():
            assert (
                a.mode == "pilot"
                and not list(out.glob("*.png"))
                and not (out / "frames.json").exists()
            )
            core.save(source, spec)
        data = verify(out, spec, complete=a.mode == "verify", images=True)
        if a.mode != "pilot":
            assert (out / "study.json").is_file()
            study(spec, data)
        if a.mode == "verify":
            print("VERIFIED", key, len(data), sha(out / "frames.json"))
            return
        for i in pilot(key) if a.mode == "pilot" else spec["frames"]:
            if str(i) in data:
                continue
            image, rec = launch(a, out, spec, i)
            (out / image.name).hardlink_to(image)
            data[str(i)] = rec
            core.save(out / "frames.json", data)
            print(
                core.utc(),
                "ACCEPTED",
                key,
                len(data),
                "/",
                len(spec["frames"]),
                flush=True,
            )
            if a.once:
                return
        if a.mode == "pilot":
            study(spec, data)
        else:
            verify(out, spec, complete=True)


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == core.ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "pilot", "render", "verify"])
    parser.add_argument("keys", nargs="+", choices=sorted(TAKES))
    parser.add_argument("--ram", type=int, default=8750)
    parser.add_argument("--swap", type=int, default=3500)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    assert 7100 <= args.ram <= 9400 and 1200 <= args.swap <= 5000
    assert not args.once or len(args.keys) == 1
    for key in args.keys:
        run(args, key)
