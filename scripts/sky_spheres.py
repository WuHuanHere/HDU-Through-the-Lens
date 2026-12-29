"""Finite observations from xiasha72. Run in a bounded user scope, serially.

A renderer failure never installs a plate. Only the production set can go into
a delivery. The small trial uses a separate directory and source record.
"""

import argparse
import fcntl
import json
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

from oidn_budget import MARK, checked, environment
from produce_sky import FILES, ROOT, digest, inspect_png, render_errors, save
from sky_walk import PLATES, STATIONS

VERSION = "xiasha72"
MASTER = Path("scenes") / f"{VERSION}.blend"
CODES = FILES + ["sky_walk", "pano_views", "sphere_camera", "static_view"]
FINAL = Path(f"renders/{VERSION}-spheres-4096-s64-single")
TEST = Path(f"scratch/{VERSION}-sphere-trial-1536-s8-single")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def configuration(trial, bounded):
    w, n = (1536, 8) if trial else (4096, 64)
    signature = digest(MASTER)
    assert (
        signature == read(Path(f"data/metadata/{VERSION}-flight.json"))["scene_sha256"]
    )
    return {
        "revision": VERSION,
        "scene": str(MASTER),
        "sha256": signature,
        "trial": trial,
        "width": w,
        "height": w // 2,
        "samples": n,
        "device": "OPTIX",
        "denoise_device": "GPU",
        "tile_size": 4096,
        "oidn_budget": checked() if bounded else None,
        "projection": "EQUIRECTANGULAR",
        "seed": 70070,
        "load": "render graph only, one fixed view per process",
        "blender": subprocess.check_output(
            ["blender", "--version"], text=True
        ).splitlines()[0],
        "scripts": {name: digest(f"scripts/{name}.py") for name in CODES},
        "stations": STATIONS,
    }


def source(folder, spec, verify):
    stamp = folder / "source.json"
    if stamp.is_file():
        assert read(stamp) == spec, (
            "Retain the old sphere cache and use a fresh directory"
        )
    else:
        assert not verify and not any(f for f in folder.iterdir() if f.name != ".lock")
        save(stamp, spec)


def validate_batch(folder, name, spec):
    assert re.fullmatch(r"[0-9]+", name)
    p = folder / "batches" / name
    proof = read(p / "status.json")
    assert (
        proof["exit"] == 0
        and proof["keys"]
        and len(proof["keys"]) == len(set(proof["keys"]))
    )
    assert proof["configuration"] == digest(folder / "source.json")
    assert proof["log"] == digest(p / "blender.log")
    lines = (p / "blender.log").read_text(errors="replace").splitlines()
    assert not render_errors(lines), p
    assert "Blender quit" in lines and "DENOISE GPU" in lines and "TILE 4096" in lines
    assert any(s.startswith("DEVICE OPTIX ") for s in lines)
    if spec["oidn_budget"]:
        assert lines.count(MARK) >= 3
    keys = proof["keys"]
    assert [s for s in lines if s.startswith("SPHERE ")] == [
        f"SPHERE {k} {PLATES[k]['frame']} {PLATES[k]['light']}" for k in keys
    ]
    times = {}
    for s in lines:
        if s.startswith("RENDER "):
            path, seconds = s[7:].rsplit(" ", 1)
            key = Path(path).stem
            assert key not in times and float(seconds) > 0
            times[key] = float(seconds)
    assert list(times) == keys
    return proof, times


def record(p, name, key, seconds, spec, log):
    metadata = p / (key + ".json")
    pose = read(metadata)
    assert all(pose[k] == v for k, v in PLATES[key].items())
    assert all(pose[k] == spec[k] for k in ("width", "samples", "revision"))
    assert all(
        math.isfinite(v)
        for v in [
            *pose["xyz"],
            pose["yaw"],
            pose["tilt"],
            pose["lens_mm"],
            pose["sensor_mm"],
        ]
    )
    assert -90 <= pose["tilt"] <= 90 and -180 <= pose["yaw"] <= 180
    for axis in ("right", "forward", "up"):
        assert abs(math.hypot(*pose[axis]) - 1) < 1e-5
    return {
        "png": inspect_png(p / (key + ".png"), spec),
        "pose": digest(metadata),
        "batch": name,
        "seconds": seconds,
        "log": log,
    }


def confirm(folder, spec, index):
    assert index.keys() <= PLATES.keys()
    logs = {}
    for key, row in index.items():
        name = row["batch"]
        if name not in logs:
            logs[name] = validate_batch(folder, name, spec)
        proof, times = logs[name]
        assert record(folder, name, key, times[key], spec, proof["log"]) == row, key
    assert len({r["png"] for r in index.values()}) == len(index)
    for station in STATIONS:
        poses = [
            read(folder / (v["plate"] + ".json"))
            for v in station["variants"]
            if v["plate"] in index
        ]
        for pose in poses[1:]:
            assert all(
                poses[0][k] == pose[k]
                for k in ("xyz", "yaw", "tilt", "right", "up", "forward")
            )
    return logs


def capture(folder, spec, keys, threads):
    name = str(time.time_ns())
    path = folder / "batches" / name
    path.mkdir(parents=True)
    cmd = (environment(spec["oidn_budget"]) if spec["oidn_budget"] else []) + [
        "blender",
        "-b",
        "--factory-startup",
        "-t",
        str(threads),
        "--disable-depsgraph-on-file-load",
        str(MASTER),
        "--python-exit-code",
        "1",
        "-P",
        "scripts/sphere_camera.py",
        "--",
        "--check",
        "--out",
        str(path),
        "--device",
        "OPTIX",
        "--denoise-device",
        "GPU",
        "--tile-size",
        "4096",
        "--width",
        str(spec["width"]),
        "--samples",
        str(spec["samples"]),
        "--cameras",
        *keys,
    ]
    print("RENDERING SPHERES", path, " ".join(keys), flush=True)
    start = time.monotonic()
    with (path / "blender.log").open("wb") as log:
        result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=False)
    proof = {
        "exit": result.returncode,
        "threads": threads,
        "keys": keys,
        "log": digest(path / "blender.log"),
        "seconds": round(time.monotonic() - start, 3),
        "configuration": digest(folder / "source.json"),
    }
    save(path / "status.json", proof)
    if result.returncode:
        raise RuntimeError(f"Failed batch. See {path}/blender.log")
    _, elapsed = validate_batch(folder, name, spec)
    return path, {
        key: record(path, name, key, elapsed[key], spec, proof["log"]) for key in keys
    }


def execute(folder, spec, requested, verify, batch, threads):
    source(folder, spec, verify)
    ledger = folder / "plates.json"
    index = read(ledger) if ledger.exists() else {}
    assert requested and len(set(requested)) == len(requested)
    assert set(requested) <= PLATES.keys()
    confirm(folder, spec, index)
    assert not any(p.stem not in PLATES for p in folder.glob("*.png"))
    todo = [key for key in requested if key not in index]
    if todo and verify:
        raise ValueError(("missing", todo))
    # Only collect new results in an empty batch. No copying across projects.
    for begin in range(0, len(todo), batch):
        assert shutil.disk_usage(folder).free > 4 * 1024**3
        assert digest(MASTER) == spec["sha256"]
        assert all(digest(f"scripts/{k}.py") == v for k, v in spec["scripts"].items())
        keys = todo[begin : begin + batch]
        path, new = capture(folder, spec, keys, threads)
        for key in keys:
            for ext in (".png", ".json"):
                file = folder / (key + ext)
                if file.exists():
                    # Interrupted promotion of an unregistered pair.
                    save_as = (
                        folder
                        / "unregistered"
                        / (key + "-" + str(time.time_ns()) + ext)
                    )
                    save_as.parent.mkdir(exist_ok=True)
                    file.rename(save_as)
                (path / file.name).rename(file)
        index.update(new)
        save(ledger, index)
        print("ACCEPTED SPHERES", len(index), len(PLATES), flush=True)
    if todo:
        confirm(folder, spec, index)
    assert set(requested) <= index.keys()
    if set(requested) == PLATES.keys():
        assert len(index) == len(list(folder.glob("*.png"))) == len(PLATES)
    print("VERIFIED SPHERES", folder, len(index), digest(ledger), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", action="store_true")
    parser.add_argument("--only", nargs="+", choices=tuple(PLATES))
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--oidn-300", action="store_true")
    parser.add_argument("--batch", type=int, choices=[1], default=1)
    parser.add_argument("--threads", type=int, default=3)
    args = parser.parse_args()
    assert ROOT == Path.cwd() and 1 <= args.threads <= 32
    folder = TEST if args.trial else FINAL
    if not args.verify:
        folder.mkdir(exist_ok=True, parents=True)
    with (folder / ".lock").open("a") as fp:
        fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        execute(
            folder,
            configuration(args.trial, args.oidn_300),
            args.only or list(PLATES),
            args.verify,
            args.batch,
            args.threads,
        )


if __name__ == "__main__":
    main()
