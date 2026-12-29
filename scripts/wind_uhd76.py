"""Native 4K coverage of newly timed camera moves from the saved Wind stage.

The earlier locked 4K pass is on D cameras. Do not reuse any D11/D16
frame here. This process never changes a saved scene or the original edit.
Use the same bounded Linux memory and 300 MB CPU OIDN environment as D12.
Each complete, cleanly exited batch is a checkpoint. A three-image pilot
must pass before the remainder of a take is exposed.
"""

import argparse
import fcntl
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from wind_edit76 import SCENE, SHA, timeline

STUDY = Path("data/metadata/xiasha76-wind-flight.json")
EDL = STUDY.with_name("xiasha76-wind-edl.json")
HD = Path("renders/xiasha76-wind-1920")
ACTS = (11, 16)


def take(number):
    if number not in ACTS:
        raise ValueError(number)
    t = timeline()[number - 1]
    assert t.camera.startswith(f"W{number} ")
    return t


def folder(n):
    return Path("renders") / ("xiasha76-wind-" + take(n).camera[:3].lower() + "-3840")


def trial(n):
    t = take(n)
    mid = (t.first + t.last) // 2
    return mid - 1, mid + 1


def expose():
    """Blender side. Match the true shutter and the original camera samples."""
    import json
    import runpy

    import bpy
    from wind_stage76 import open_stage, orientation, sha

    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("number", type=int)
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 2 :])
    t = take(args.number)
    dest = args.output
    assert dest.is_absolute() and dest.resolve(strict=True) == dest
    assert dest.parent.parent == ROOT / folder(args.number)
    assert t.first <= args.first <= args.last <= t.last
    assert not list(dest.glob("*.png"))
    spec = json.loads((dest.parent.parent / "source.json").read_bytes())
    assert spec["proof"] == sha(STUDY) and spec["sha256"] == sha(SCENE)
    assert spec["base"] == SHA and spec["camera"] == t.camera
    assert spec["scripts"]["wind_uhd76"] == sha(Path(__file__))
    s = open_stage()
    assert (
        s.render.compositor_device == "CPU" and s.render.compositor_precision == "FULL"
    )
    for marker in list(s.timeline_markers):
        if marker.camera:
            s.timeline_markers.remove(marker)
    cam = s.objects[t.camera]
    s.camera = cam
    s.timeline_markers.new(t.camera, frame=t.first).camera = cam
    s.render.image_settings.color_depth = "8"
    indices = list(range(args.first, args.last + 1))
    complete = []

    def check(scene, *_):
        i = scene.frame_current
        assert scene == s and i == indices[len(complete)]
        assert scene.camera == cam and cam["wind_take"] == t.number
        assert cam["weather"] == "sun" and s.objects["Rain"].hide_render
        assert abs(s.objects["Sun"].data.energy - 5.9) < 1e-4
        xyz, q, d, _angle = orientation(t, i)
        assert (cam.matrix_world.translation - xyz).length < 1e-4
        assert abs(cam.matrix_world.to_quaternion().dot(q)) > 0.999999
        assert abs(cam.data.dof.focus_distance - d) < 1e-4
        r = s.render
        c = s.cycles
        assert (r.resolution_x, r.resolution_y, r.resolution_percentage) == (
            3840,
            2160,
            100,
        )
        assert r.use_compositing and not r.use_sequencer and not r.use_stamp
        assert r.use_motion_blur and abs(r.motion_blur_shutter - 0.44) < 1e-6
        assert c.device == "GPU" and c.samples == 72 and c.tile_size == 2048
        assert not c.denoising_use_gpu and c.denoising_quality == "HIGH"
        assert not c.use_animated_seed and c.seed == 70070
        print("WIND UHD", i, t.camera, 3840, c.samples, flush=True)
        complete.append(i)

    bpy.app.handlers.render_pre.append(check)
    sys.argv[sys.argv.index("--") + 1 :] = [
        "--width",
        "3840",
        "--samples",
        "72",
        "--device",
        "OPTIX",
        "--denoise-device",
        "CPU",
        "--tile-size",
        "2048",
        "--out",
        str(dest),
        "--indices",
        *map(str, indices),
    ]
    runpy.run_path(str(ROOT / "scripts/render.py"), run_name="__main__")
    assert complete == indices
    print("WIND UHD FINISHED", len(complete), spec["sha256"], flush=True)


def recipe(n):
    import produce_sky as core
    import wind_capture76 as cap

    t = take(n)
    base = cap.read(HD / "source.json")
    assert base == cap.profile(False, "GPU")
    assert base["width"] == 1920 and base["samples"] == 72
    proof = cap.read(EDL)
    assert proof["scene_sha256"] == base["sha256"]
    assert proof["base_sha256"] == SHA and proof["new_frames"] == 486
    entry = proof["shots"][n - 1]
    assert entry["camera"] == t.camera and entry["stage"] == [t.first, t.last]
    keys = (
        "scene",
        "sha256",
        "revision",
        "fps",
        "format",
        "sampling",
        "seed",
        "samples",
        "shutter",
        "backend",
        "compositor",
        "oidn_budget",
        "cpu_oidn",
        "blender",
        "proof",
    )
    spec = {k: base[k] for k in keys}
    spec.update(
        width=3840,
        height=2160,
        tile_size=2048,
        denoise_device="CPU",
        base=SHA,
        edl=core.digest(EDL),
        hd=core.digest(HD / "source.json"),
        camera=t.camera,
        take=n,
        first=t.first,
        last=t.last,
        pilot=list(trial(n)),
        scripts={**base["scripts"], "wind_uhd76": core.digest(__file__)},
    )
    assert spec["oidn_budget"]["maxMemoryMB"] == 300
    return spec


def clean(stage, spec):
    import oidn_budget
    import produce_sky as core
    from wind_capture76 import read

    report = read(stage / "status.json")
    a, b = report["first"], report["last"]
    assert spec["first"] <= a <= b <= spec["last"]
    assert report["source"] == core.digest(stage.parent.parent / "source.json")
    assert report["log"] == core.digest(stage / "blender.log")
    assert report["exit"] == 0 and report["samples"] == 72
    assert stage.name.startswith(f"{a}-{b}-")
    lines = (stage / "blender.log").read_text(errors="replace").splitlines()
    assert "TBB SOFT 4000" in lines and "Blender quit" in lines
    assert lines.count("DENOISE CPU") == 1 and lines.count(oidn_budget.MARK) >= 3
    assert "DENOISE GPU" not in lines
    assert any(row.startswith("DEVICE OPTIX ") for row in lines)
    assert f"WIND UHD FINISHED {b - a + 1} {spec['sha256']}" in lines
    assert [x for x in lines if x.startswith("WIND UHD ") and "FINISHED" not in x] == [
        f"WIND UHD {j} {spec['camera']} 3840 72" for j in range(a, b + 1)
    ]
    assert not any(
        x.startswith("HDU SCRATCH HEAP requested") and int(x.split()[-2]) for x in lines
    )
    # The original common cleaner's optional RT check expects GPU denoise.
    # CPU RT creation, worker identity and the budget are checked above.
    times = core.clean_times(
        stage, {k: v for k, v in spec.items() if k != "oidn_budget"}
    )
    assert list(times) == list(map(str, range(a, b + 1)))
    return times


def validate(n, spec, *, full=False, done=False):
    import produce_sky as core
    from wind_capture76 import read

    out = folder(n)
    assert out.resolve(strict=True) == ROOT / out and read(out / "source.json") == spec
    data = read(out / "frames.json") if (out / "frames.json").exists() else {}
    assert set(data) == {x.stem for x in out.glob("*.png")}
    assert set(data) <= set(map(str, range(spec["first"], spec["last"] + 1)))
    if done:
        assert len(data) == take(n).size
    logs = {}
    for key, item in data.items():
        batch = item["batch"]
        assert re.fullmatch(r"[0-9]+-[0-9]+-[0-9]+", batch)
        stage = out / "batches" / batch
        if batch not in logs:
            logs[batch] = clean(stage, spec)
        path = out / (key + ".png")
        assert not path.is_symlink() and path.resolve() == ROOT / path
        assert item["camera"] == spec["camera"] and item["seconds"] == logs[batch][key]
        assert item["sha256"] == (
            core.inspect_png(path, spec) if full else core.digest(path)
        )
    assert sum(map(len, logs.values())) == len(data)
    return data


def capture(out, spec, a, b, args):
    import oidn_budget
    import produce_sky as core

    assert a <= b and b - a < args.batch
    assert all(h == core.digest(f"scripts/{k}.py") for k, h in spec["scripts"].items())
    assert core.digest(STUDY) == spec["proof"] and core.digest(SCENE) == spec["sha256"]
    if shutil.disk_usage(out).free < 22 * 2**30:
        raise OSError("Insufficient working space for UHD")
    stage = (out / "batches" / f"{a}-{b}-{time.time_ns()}").resolve()
    stage.mkdir(parents=True)
    assert stage.parent.parent == ROOT / out
    unit = "hdu-wind-uhd-" + stage.name + ".service"
    cmd = [
        "systemd-run",
        "--user",
        "--wait",
        "--pipe",
        "--collect",
        "--quiet",
        "--working-directory=" + str(ROOT),
        "--unit=" + unit,
        "--setenv=PATH=" + os.environ["PATH"],
        "--setenv=OPENBLAS_NUM_THREADS=1",
        "--setenv=OMP_NUM_THREADS=4",
        "--setenv=MALLOC_ARENA_MAX=3",
        "-p",
        "Nice=7",
        "-p",
        f"MemoryMax={args.ram}M",
        "-p",
        f"MemorySwapMax={args.swap}M",
        "-p",
        "LimitCORE=0",
        *oidn_budget.environment(spec["oidn_budget"]),
        "blender",
        "-b",
        "--factory-startup",
        "-t",
        "4",
        spec["scene"],
        "--python-exit-code",
        "1",
        "-P",
        "scripts/host_composite.py",
        "-P",
        "scripts/wind_uhd76.py",
        "--",
        "picture",
        str(spec["take"]),
        str(a),
        str(b),
        str(stage),
    ]
    print(core.utc(), "EXPOSE", stage.name, spec["camera"], flush=True)
    report = {
        "first": a,
        "last": b,
        "samples": 72,
        "start": core.utc(),
        "ram_mib": args.ram,
        "swap_mib": args.swap,
        "source": core.digest(out / "source.json"),
        "peaks": {},
    }
    t0 = time.monotonic()
    log = stage / "blender.log"
    with log.open("xb") as f, (stage / "telemetry.jsonl").open("x") as stats:
        proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT)
        try:
            while True:
                try:
                    proc.wait(timeout=12)
                    break
                except subprocess.TimeoutExpired:
                    import json

                    row = core.telemetry(unit)
                    row["written"] = len(list(stage.glob("*.png")))
                    print(json.dumps(row), file=stats, flush=True)
                    for k, v in row.items():
                        if isinstance(v, int):
                            report["peaks"][k] = max(report["peaks"].get(k, 0), v)
        except BaseException:
            subprocess.run(["systemctl", "--user", "stop", unit], check=False)
            proc.wait()
            raise
    report.update(
        exit=proc.returncode,
        log=core.digest(log),
        end=core.utc(),
        elapsed=round(time.monotonic() - t0, 3),
    )
    core.save(stage / "status.json", report)
    if proc.returncode:
        raise RuntimeError(f"Inspect {log}")
    times = clean(stage, spec)
    rows = {
        k: {
            "batch": stage.name,
            "camera": spec["camera"],
            "seconds": v,
            "sha256": core.inspect_png(stage / (k + ".png"), spec),
        }
        for k, v in times.items()
    }
    return stage, rows


def run(args):
    import produce_sky as core

    n = args.take
    t = take(n)
    out = folder(n)
    spec = recipe(n)
    if args.action == "plan":
        print(spec["camera"], n, t.size, trial(n))
        return
    if args.action == "pilot":
        out.mkdir(exist_ok=True)
    assert out.is_dir() and out.resolve() == ROOT / out
    with (out / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        source = out / "source.json"
        if not source.exists():
            assert args.action == "pilot" and not list(out.glob("*.png"))
            assert not (out / "frames.json").exists()
            core.save(source, spec)
        data = validate(n, spec, full=True, done=args.action == "verify")
        lo, hi = trial(n)
        if args.action != "pilot":
            assert all(str(i) in data for i in range(lo, hi + 1))
        if args.action == "verify":
            print("VERIFIED UHD", t.camera, len(data), core.digest(out / "frames.json"))
            return
        if args.action == "render":
            lo, hi = t.first, t.last
        for first, last in list(core.gaps(lo, hi, data)):
            for i in range(first, last + 1, args.batch):
                stage, rows = capture(out, spec, i, min(i + args.batch - 1, last), args)
                for k in rows:
                    dest = out / (k + ".png")
                    dest.hardlink_to(stage / dest.name)
                data.update(rows)
                core.save(out / "frames.json", data)
                print(core.utc(), "ACCEPTED", len(data), "/", t.size, flush=True)
                if args.once:
                    return
        assert all(str(i) in data for i in range(lo, hi + 1))
        print("UHD FINISHED", t.camera, len(data), core.digest(out / "frames.json"))


if __name__ == "__main__":
    assert __debug__ and Path.cwd() == ROOT
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1 :][:1] == ["picture"]:
        expose()
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("action", choices=["plan", "pilot", "render", "verify"])
        cli.add_argument("take", type=int, choices=ACTS)
        cli.add_argument("--batch", type=int, default=1)
        cli.add_argument("--ram", type=int, default=8100)
        cli.add_argument("--swap", type=int, default=4750)
        cli.add_argument("--once", action="store_true")
        o = cli.parse_args()
        assert 1 <= o.batch <= 12 and 1024 <= o.ram <= 9500 and 0 < o.swap <= 5500
        run(o)
