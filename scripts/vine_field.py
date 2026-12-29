"""Verify and render the six independent viewpoints in a complete campus.

One fresh Blender process per image. Only a successful, verified directory
can become part of the plate set. Point this at a new revision after edits.
No photographic input. Memory limits belong to the caller.
"""

import argparse
import fcntl
import json
import math
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from oidn_budget import MARK, checked, environment
from produce_sky import FILES, ROOT, digest, inspect_png, render_errors, save

CAMERAS = (
    "VineNorthEast",
    "VineEast",
    "VineInside",
    "VinePlatform",
    "VineSouth",
    "VineScript",
)
SKIES = ("bare", "cloud", "dapple")
CODES = FILES + ["static_view", "vine_camera", "vine_views"]


def read(path):
    return json.loads(path.read_text())


def root(v, trial=False):
    assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 73
    return Path("scratch" if trial else "renders") / (
        v + "-vine-" + ("trial" if trial else "2048-s96")
    )


def spec_for(v, trial, local):
    master = Path("scenes", v + ".blend")
    assert master.is_file() and not master.is_symlink()
    proof = read(Path("data/metadata", v + "-vine.json"))
    assert proof["revision"] == v and not proof["issues"]
    assert proof["photos"] == list(CAMERAS)
    assert proof["scene_sha256"] == digest(master)
    return {
        "revision": v,
        "scene": str(master),
        "sha256": proof["scene_sha256"],
        "construction": proof["construction_sha256"],
        "device": "OPTIX",
        "denoise_device": "GPU",
        "oidn_budget": checked() if local else None,
        "edge": 896 if trial else 2048,
        "samples": 12 if trial else 96,
        "seed": 70070,
        "trial": trial,
        "lights": list(SKIES),
        "cameras": list(CAMERAS),
        "scripts": {name: digest(f"scripts/{name}.py") for name in CODES},
        "blender": subprocess.check_output(
            ["blender", "--version"], text=True
        ).splitlines()[0],
    }


def check_item(path, spec, key, sky):
    proof = read(path / "status.json")
    assert proof["exit"] == 0 and proof["log"] == digest(path / "blender.log")
    pose = read(path / "pose.json")
    assert (
        pose["revision"] == spec["revision"]
        and pose["sky"] == sky
        and pose["camera"] == key
    )
    assert pose["frame"] == 215 and pose["sensor"] == 36 and 12 <= pose["lens"] <= 50
    assert all(
        math.isfinite(x) for x in (*pose["xyz"], *pose["orientation"], pose["exposure"])
    )
    assert abs(math.hypot(*pose["orientation"]) - 1) < 0.00001
    assert abs(math.hypot(*pose["forward"]) - 1) < 0.00001
    season = pose["calendar"]
    assert season["Snow"] == season["New leaves"] == 0
    assert season["Key"] == season["Shed"] == season["Autumn"] == int(sky == "bare")
    long = spec["edge"]
    w, h = long, long * 3 // 4
    if key in ("VineInside", "VinePlatform", "VineSouth"):
        w, h = h, w
    assert (w, h, spec["samples"]) == (pose["width"], pose["height"], pose["samples"])
    log = (path / "blender.log").read_text(errors="replace").splitlines()
    assert not render_errors(log) and "Blender quit" in log
    assert any(s.startswith("DEVICE OPTIX ") for s in log)
    assert "DENOISE GPU" in log and "TILE 4096" in log
    assert not spec["oidn_budget"] or log.count(MARK) >= 3
    assert f"VINE {key} {sky} {w} {h} {spec['samples']}" in log
    calls = [l for l in log if l.startswith("RENDER ")]
    assert len(calls) == 1 and calls[0].rsplit(" ", 1)[0].endswith("/view.png")
    seconds = float(calls[0].rsplit(" ", 1)[1])
    assert seconds > 0
    row = {
        "png": inspect_png(path / "view.png", pose),
        "pose": digest(path / "pose.json"),
        "log": proof["log"],
        "seconds": seconds,
    }
    return row, pose


def capture(parent, spec, key, sky, threads, *, program="vine_camera", validate=check_item, host=False):
    folder = Path(tempfile.mkdtemp(prefix="attempt-", dir=parent))
    assert digest(spec["scene"]) == spec["sha256"]
    assert all(
        digest("scripts/" + k + ".py") == sha for k, sha in spec["scripts"].items()
    )
    assert shutil.disk_usage(parent).free > 3 * 1024**3
    command = environment(spec["oidn_budget"]) if spec["oidn_budget"] else []
    command += [
        "blender",
        "-b",
        "--factory-startup",
        "-t",
        str(threads),
        "--disable-depsgraph-on-file-load",
        spec["scene"],
        "--python-exit-code",
        "1",
        "-P",
        *(["scripts/host_composite.py", "-P"] if host else []),
        f"scripts/{program}.py",
        "--",
        "--check",
        "--out",
        str(folder),
        "--device",
        spec["device"],
        "--denoise-device",
        spec["denoise_device"],
        "--tile-size",
        "4096",
        "--width",
        str(spec["edge"]),
        "--samples",
        str(spec["samples"]),
        "--weather",
        sky,
        "--cameras",
        key,
    ]
    print("FIELD", key, sky, folder, flush=True)
    start = time.monotonic()
    with (folder / "blender.log").open("xb") as log:
        p = subprocess.run(command, check=False, stdout=log, stderr=subprocess.STDOUT)
    save(
        folder / "status.json",
        {
            "exit": p.returncode,
            "threads": threads,
            "log": digest(folder / "blender.log"),
            "seconds": round(time.monotonic() - start, 3),
            "source": digest(parent / "source.json"),
        },
    )
    if p.returncode:
        raise RuntimeError(f"See {folder}/blender.log")
    validate(folder, spec, key, sky)
    return folder


def process(base, spec, requested, verify, threads):
    stamp = base / "source.json"
    if stamp.exists():
        if read(stamp) != spec:
            raise ValueError(
                f"Retain unchanged plates in {base}. Check the .blend, scripts and backend."
            )
    else:
        assert not verify and not any(p.name != ".lock" for p in base.iterdir())
        save(stamp, spec)
    source = digest(stamp)
    index = base / "views.json"
    ledger = read(index) if index.exists() else {}
    assert set(ledger) <= {k + "-" + m for k in CAMERAS for m in SKIES}
    angles = {}
    skies = {}
    for sky in SKIES:
        for key in CAMERAS:
            name = key + "-" + sky
            dest = base / name
            if name not in ledger and name not in requested:
                continue
            if name not in ledger:
                if verify:
                    raise ValueError("unregistered plate " + name)
                if not dest.exists():
                    attempt = capture(base, spec, key, sky, threads)
                    attempt.rename(dest)
            assert dest.is_dir() and not dest.is_symlink()
            assert read(dest / "status.json")["source"] == source
            row, pose = check_item(dest, spec, key, sky)
            frustum = tuple(
                pose[k]
                for k in ("xyz", "forward", "orientation", "lens", "width", "height")
            )
            light = tuple(pose[k] for k in ("exposure", "calendar"))
            assert angles.setdefault(key, frustum) == frustum
            assert skies.setdefault(sky, light) == light
            if name in ledger:
                assert ledger[name] == row
            else:
                assert not verify
                ledger[name] = row
                save(index, ledger)
                print("VERIFIED", name, len(ledger), flush=True)
    assert len({r["png"] for r in ledger.values()}) == len(ledger)
    if "bare" in skies and "cloud" in skies:
        assert skies["bare"][0] == skies["cloud"][0]
    assert requested <= set(ledger)
    print("WENYI VIEWS", len(ledger), digest(index), flush=True)
    return ledger


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("--trial", action="store_true")
    p.add_argument("--oidn-300", action="store_true")
    p.add_argument("--verify", action="store_true")
    p.add_argument("--cameras", nargs="+", choices=CAMERAS, default=CAMERAS)
    p.add_argument("--sky", nargs="+", choices=SKIES, default=SKIES)
    p.add_argument("--threads", type=int, default=3)
    opts = p.parse_args()
    assert 1 <= opts.threads <= 32 and Path.cwd() == ROOT
    folder = root(opts.revision, opts.trial)
    if not opts.verify:
        folder.mkdir(exist_ok=True)
    assert not folder.is_symlink() and folder.resolve().parent.parent == ROOT
    with (folder / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        spec = spec_for(opts.revision, opts.trial, opts.oidn_300)
        names = {k + "-" + s for k in opts.cameras for s in opts.sky}
        process(folder, spec, names, opts.verify, opts.threads)


if __name__ == "__main__":
    main()
