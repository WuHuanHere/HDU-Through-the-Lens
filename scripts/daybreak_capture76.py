"""Finite, restartable shoot of six Daybreak pickups in a separate cache.

Run via worker_buffers76.py daybreak. Renders staged PNGs in a bounded Blender service.
No process reuses a failed batch, footage from a different camera, or a
preview. The manifest signs the Blender project, camera, grade and lighting.
"""

import argparse
import fcntl
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import oidn_budget
import produce_sky as core
from daybreak_assets76 import FLIGHT as STUDY
from daybreak_assets76 import PILOT, RAW
from daybreak_edit76 import FPS, SCENE, SHA, pickups

GROUPS = pickups()
BY_FRAME = {j: t for t in GROUPS for j in range(t.first, t.last + 1)}
EXTRA = (
    "axis_edit",
    "host_composite",
    "produce_sky",
    "wind_edit76",
    "wind_stage76",
    "wind_audit76",
    "worker_memory",
    "daybreak_edit76",
    "daybreak_stage76",
    "daybreak_camera76",
    "daybreak_capture76",
    "daybreak_sequence76",
    "daybreak_assets76",
    "daybreak_audit76",
)


def picks(t, preview=False):
    if preview:
        return [t.first, (t.first + t.last) // 2, t.last]
    return list(range(t.first, t.last + 1))


def read(path):
    return json.loads(path.read_bytes())


def profile(preview, denoiser):
    proof = read(STUDY)
    assert proof["base_sha256"] == SHA and proof["scene_sha256"] == core.digest(SCENE)
    assert proof["checks"]["camera"] == 2304 and not proof["issues"]
    samples = 16 if preview else 72
    w = 960 if preview else 1920
    shots = [
        {
            "name": t.camera,
            "first": t.first,
            "last": t.last,
            "light": t.light,
            "samples": samples,
        }
        for t in GROUPS
    ]
    frames = [j for t in GROUPS for j in picks(t, preview)]
    assert sorted(set(frames)) == frames and len(frames) == (
        len(GROUPS) * 3 if preview else len(BY_FRAME)
    )
    return {
        "scene": str(SCENE),
        "sha256": proof["scene_sha256"],
        "revision": "xiasha76-daybreak-b",
        "width": w,
        "height": w * 9 // 16,
        "fps": FPS,
        "format": "RGB8 PNG",
        "sampling": "BLUE_NOISE",
        "evaluation": "Blender -f, render graph, one camera per process",
        "seed": 70070,
        "samples": samples,
        "shutter": 0.44,
        "tile_size": 4096,
        "backend": "OPTIX",
        "compositor": "CPU FULL",
        "denoise_device": denoiser,
        "oidn_budget": oidn_budget.checked(),
        "cpu_oidn": core.digest(
            oidn_budget.CORE.with_name(
                "libOpenImageDenoise_device_cpu.so." + oidn_budget.VERSION
            )
        ),
        "blender": subprocess.check_output(
            ["blender", "--version"], text=True
        ).splitlines()[0],
        "scripts": {k: core.digest(f"scripts/{k}.py") for k in (*core.FILES, *EXTRA)},
        "shots": shots,
        "frames": frames,
        "proof": core.digest(STUDY),
    }


def validate_batch(folder, spec):
    status = read(folder / "status.json")
    assert status["exit"] == 0 and status["source_sha256"] == core.digest(
        folder.parents[1] / "source.json"
    )
    indices = status["indices"]
    assert indices == sorted(set(indices)) and set(indices) <= set(spec["frames"])
    assert len({BY_FRAME[i].camera for i in indices}) == 1
    assert status["log_sha256"] == core.digest(folder / "blender.log")
    lines = (folder / "blender.log").read_text(errors="replace").splitlines()
    problems = core.render_errors(lines)
    if problems:
        raise RuntimeError((folder, problems[:4]))
    assert "Blender quit" in lines and "TBB SOFT 4000" in lines
    assert lines.count("COMPOSITOR CPU FULL") == len(indices)
    assert (
        lines.count(oidn_budget.MARK) >= 3
        and lines.count("DENOISE " + spec["denoise_device"]) == 1
    )
    assert not any(
        x.startswith("DENOISE ") and x != "DENOISE " + spec["denoise_device"]
        for x in lines
    )
    assert any(x.startswith("DEVICE OPTIX ") for x in lines) and "TILE 4096" in lines
    assert f"DAYBREAK COMPLETE {len(indices)} {spec['sha256']}" in lines
    assert [x for x in lines if x.startswith("DAYBREAK TAKE ")] == [
        f"DAYBREAK TAKE {i} {BY_FRAME[i].camera} {spec['width']} {spec['samples']} {BY_FRAME[i].light}"
        for i in indices
    ]
    assert [x for x in lines if x.startswith("DAYBREAK SHUTTER ")] == [
        f"DAYBREAK SHUTTER {i} -0.22 0 +0.22" for i in indices
    ]
    assert len(
        [line for line in lines if line.startswith("HDU SCRATCH HEAP requested")]
    ) >= 2 * len(indices)
    assert not any(
        x.startswith("HDU SCRATCH HEAP requested") and int(x.split()[-2]) for x in lines
    )
    times = {}
    for line in lines:
        if line.startswith("RENDER "):
            p, secs = line[7:].rsplit(" ", 1)
            assert Path(p).name not in times and float(secs) > 0
            times[Path(p).name] = float(secs)
    assert list(times) == [f"{i}.png" for i in indices]
    return times


def validate(out, spec, full):
    assert read(out / "source.json") == spec
    if (out / "frames.json").is_file():
        records = read(out / "frames.json")
    else:
        records = {}
    wanted = set(map(str, spec["frames"]))
    assert set(records) <= wanted and (not full or set(records) == wanted)
    assert set(records) == {p.stem for p in out.glob("*.png")}
    batches = {}
    for key, item in records.items():
        batch = item["batch"]
        assert all(p.isdigit() for p in batch.split("-")) and len(batch.split("-")) == 3
        if batch not in batches:
            batches[batch] = validate_batch(out / "batches" / batch, spec)
        p = out / (key + ".png")
        assert not p.is_symlink() and p.resolve() == out.resolve() / p.name
        assert item["seconds"] == batches[batch][p.name]
        assert (
            item["samples"] == spec["samples"]
            and item["camera"] == BY_FRAME[int(key)].camera
        )
        assert item["sha256"] == (core.inspect_png(p, spec) if full else core.digest(p))
    return records


def launch(a, out, spec, indices):
    assert indices and all(i in spec["frames"] for i in indices)
    assert len({BY_FRAME[i].camera for i in indices}) == 1
    stamp = f"{indices[0]}-{indices[-1]}-{time.time_ns()}"
    folder = out / "batches" / stamp
    folder.mkdir(parents=True)
    assert all(core.digest(f"scripts/{k}.py") == v for k, v in spec["scripts"].items())
    assert core.digest(STUDY) == spec["proof"] and core.digest(SCENE) == spec["sha256"]
    assert shutil.disk_usage(out).free > 21 * 2**30
    unit = "hdu-day-" + stamp + ".service"
    cmd = [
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
        "--setenv=MALLOC_ARENA_MAX=3",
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
        "--disable-depsgraph-on-file-load",
        spec["scene"],
        "--python-exit-code",
        "1",
        "-P",
        "scripts/host_composite.py",
        "-P",
        "scripts/daybreak_camera76.py",
        "-f",
        ",".join(map(str, indices)),
        "--",
        "--width",
        str(spec["width"]),
        "--samples",
        str(spec["samples"]),
        "--out",
        str(folder.resolve()),
        "--device",
        "OPTIX",
        "--denoise-device",
        spec["denoise_device"],
        "--tile-size",
        "4096",
        "--indices",
        *map(str, indices),
    ]
    print(
        core.utc(),
        "DAYBREAK",
        folder.name,
        spec["denoise_device"],
        len(indices),
        flush=True,
    )
    start = time.monotonic()
    info = {
        "start": core.utc(),
        "indices": indices,
        "ram_mib": a.ram,
        "swap_mib": a.swap,
        "source_sha256": core.digest(out / "source.json"),
        "peaks": {},
    }
    log = folder / "blender.log"
    with log.open("xb") as f, (folder / "telemetry.jsonl").open("x") as m:
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
        try:
            while True:
                try:
                    proc.wait(timeout=10)
                    break
                except subprocess.TimeoutExpired:
                    snap = core.telemetry(unit)
                    snap["written"] = len(list(folder.glob("*.png")))
                    print(json.dumps(snap), file=m, flush=True)
                    for key, val in snap.items():
                        if isinstance(val, int):
                            info["peaks"][key] = max(info["peaks"].get(key, 0), val)
        except BaseException:
            subprocess.run(["systemctl", "--user", "stop", unit], check=False)
            proc.wait()
            raise
    info.update(
        exit=proc.returncode,
        end=core.utc(),
        elapsed=round(time.monotonic() - start, 3),
        log_sha256=core.digest(log),
    )
    core.save(folder / "status.json", info)
    if proc.returncode:
        raise RuntimeError(f"Inspect {log}")
    return folder, validate_batch(folder, spec)


def run(a):
    out = PILOT if a.preview else RAW
    out.mkdir(parents=True, exist_ok=True)
    assert out.resolve() == core.ROOT / out
    with (out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        spec = profile(a.preview, a.denoise)
        source = out / "source.json"
        if not a.verify and not source.exists():
            assert not (out / "frames.json").exists() and not list(out.glob("*.png"))
            core.save(source, spec)
        records = validate(out, spec, a.verify)
        if a.verify:
            print("DAYBREAK VERIFIED", len(records), core.digest(out / "frames.json"))
            return
        if not a.preview:
            pilot = read(PILOT / "source.json")
            assert pilot == profile(True, a.denoise)
            assert pilot["sha256"] == spec["sha256"] and pilot["frames"] == [
                j for t in GROUPS for j in picks(t, True)
            ]
            assert len(validate(PILOT, pilot, True)) == 3 * len(GROUPS)
        groups = [picks(t, a.preview) for t in GROUPS]
        if a.only:
            allowed = {j for j, t in BY_FRAME.items() if t.key in a.only}
            groups = [[j for j in group if j in allowed] for group in groups]
        for group in groups:
            missing = [i for i in group if str(i) not in records]
            for start in range(0, len(missing), a.batch):
                chunk = missing[start : start + a.batch]
                folder, times = launch(a, out, spec, chunk)
                rows = {}
                for i in chunk:
                    p = folder / f"{i}.png"
                    rows[str(i)] = {
                        "camera": BY_FRAME[i].camera,
                        "samples": spec["samples"],
                        "sha256": core.inspect_png(p, spec),
                        "seconds": times[p.name],
                        "batch": folder.name,
                    }
                for i in chunk:
                    dst = out / f"{i}.png"
                    dst.hardlink_to(folder / dst.name)
                records.update(rows)
                core.save(out / "frames.json", records)
                print(
                    core.utc(),
                    "accepted",
                    len(records),
                    "/",
                    len(spec["frames"]),
                    flush=True,
                )
                if a.once:
                    return
        if a.only:
            assert all(str(j) in records for group in groups for j in group)
            return
        assert len(records) == len(spec["frames"])
        print("DAYBREAK READY", len(records), core.digest(out / "frames.json"))


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != core.ROOT:
        raise SystemExit("Use project root with assertions enabled")
    cli = argparse.ArgumentParser()
    cli.add_argument("--preview", action="store_true")
    cli.add_argument("--verify", action="store_true")
    cli.add_argument("--once", action="store_true")
    cli.add_argument("--denoise", choices=["GPU", "CPU"], default="GPU")
    cli.add_argument("--batch", type=int, default=12)
    cli.add_argument("--ram", type=int, default=8150)
    cli.add_argument("--swap", type=int, default=5380)
    cli.add_argument("--only", nargs="+", choices=[t.key for t in GROUPS])
    args = cli.parse_args()
    assert (
        1 <= args.batch <= 48 and 1024 <= args.ram <= 10500 and 0 <= args.swap <= 7200
    )
    run(args)
