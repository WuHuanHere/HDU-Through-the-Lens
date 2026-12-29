"""Read-only, native architectural photography with individual render receipts.

Use the small proofs first. A positive exit status or a denoiser diagnostic
quarantines the complete worker folder. An earlier version cannot satisfy a
new set of cameras. No re-use of images from the film or registration book.
"""

import argparse
import fcntl
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from library_views import STUDIES, VIEWS, size
from oidn_budget import MARK, checked
from produce_sky import FILES, ROOT, digest, inspect_png, render_errors, save
from vine_field import capture, read

PLATES = {key + "-" + sky: (key, sky) for key, sky in STUDIES}
SOURCES = FILES + [
    "library_views",
    "library_camera",
    "host_composite",
    "static_view",
    "vine_field",
    "library_plates",
]
META = Path("data/metadata")


def specification(v, trial, local, cpu_denoise=False):
    assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 74
    scene = Path("scenes", v + ".blend")
    assert scene.is_file() and not scene.is_symlink()
    record = read(META / (v + "-porch.json"))
    assert record["revision"] == v and not record["issues"]
    assert record["scene_sha256"] == digest(scene)
    return {
        "revision": v,
        "scene": str(scene),
        "sha256": record["scene_sha256"],
        "trial": trial,
        "edge": 1080 if trial else 3840,
        "samples": 18 if trial else 96,
        "tile_size": 4096 if trial else 1536,
        "compositor": "CPU FULL",
        "device": "OPTIX",
        "denoise_device": "CPU" if cpu_denoise else "GPU",
        "oidn_budget": checked() if local else None,
        "blender": subprocess.check_output(
            ["blender", "--version"], text=True
        ).splitlines()[0],
        "scripts": {name: digest(f"scripts/{name}.py") for name in SOURCES},
    }


def inspect(directory, spec, key, sky):
    log = directory / "blender.log"
    report = read(directory / "status.json")
    assert report["exit"] == 0 and report["log"] == digest(log)
    assert report["source"] == digest(directory.parent / "source.json")
    pose = read(directory / "pose.json")
    assert pose["revision"] == spec["revision"]
    assert (pose["camera"], pose["sky"], pose["frame"]) == (key, sky, 215)
    pos, target, focal, _ = VIEWS[key]
    assert math.dist(pos, pose["xyz"]) < 0.0001
    assert abs(math.hypot(*pose["orientation"]) - 1) < 1e-5
    distance = math.dist(pos, target)
    forward = [(q - p) / distance for p, q in zip(pos, target, strict=True)]
    assert math.dist(forward, pose["forward"]) < 0.0001
    assert abs(pose["lens"] - focal) < 0.0001 and pose["sensor"] == 36
    assert 5.5 < pose["aperture"] <= 8 and abs(pose["focus"] - distance) < 1e-4
    w, h = size(key, spec["edge"])
    assert (pose["width"], pose["height"], pose["samples"]) == (w, h, spec["samples"])
    lines = log.read_text(errors="replace").splitlines()
    assert "Blender quit" in lines and not render_errors(lines)
    assert lines.count(f"DENOISE {spec['denoise_device']}") == 1
    assert any(s.startswith("DEVICE OPTIX ") for s in lines)
    assert "TILE 4096" in lines and lines.count("COMPOSITOR CPU FULL") == 1
    assert lines.count(f"PHOTO TILE {spec['tile_size']}") == 1
    assert not spec["oidn_budget"] or lines.count(MARK) >= 3
    assert f"READING {key} {sky} {w} {h} {pose['samples']}" in lines
    (call,) = [s for s in lines if s.startswith("RENDER ")]
    assert call.rsplit(" ", 1)[0].endswith("/view.png")
    seconds = float(call.rsplit(" ", 1)[1])
    assert 0 < seconds <= report["seconds"]
    return {
        "sha256": inspect_png(directory / "view.png", pose),
        "pose": pose,
        "log_sha256": report["log"],
        "seconds": seconds,
    }


def process(base, spec, requested, verify, threads):
    stamp, index = base / "source.json", base / "views.json"
    if stamp.exists():
        if read(stamp) != spec:
            raise ValueError(
                "Scene or photographic recipe changed. Retain the old folder separately."
            )
    else:
        assert not verify and not any(p.name != ".lock" for p in base.iterdir())
        save(stamp, spec)
    ledger = read(index) if index.exists() else {}
    assert ledger.keys() <= PLATES.keys()
    poses, lighting = {}, {}
    for name, (key, sky) in PLATES.items():
        if name not in ledger and name not in requested:
            continue
        dest = base / name
        if name not in ledger:
            if verify:
                raise FileNotFoundError("Missing receipt for " + name)
            if not dest.exists():
                attempt = capture(
                    base,
                    spec,
                    key,
                    sky,
                    threads,
                    program="library_camera",
                    validate=inspect,
                    host=True,
                )
                attempt.rename(dest)
        assert dest.is_dir() and not dest.is_symlink()
        receipt = inspect(dest, spec, key, sky)
        pose = receipt["pose"]
        angle = [pose[k] for k in ("xyz", "orientation", "lens", "aperture", "focus")]
        light = [pose[k] for k in ("exposure", "sun")]
        assert (
            poses.setdefault(key, angle) == angle
            and lighting.setdefault(sky, light) == light
        )
        if name in ledger:
            assert receipt == ledger[name]
        else:
            ledger[name] = receipt
            save(index, ledger)
            print("VERIFIED", name, len(ledger), flush=True)
    assert set(requested) <= ledger.keys()
    assert len({row["sha256"] for row in ledger.values()}) == len(ledger)
    print("SOUTH HALL", len(ledger), digest(index), flush=True)
    return ledger


def publish(base, spec, ledger):
    """Copy just the pictures with a portable measurement record. Never replace a prior release."""
    assert not spec["trial"] and ledger.keys() == PLATES.keys()
    rev = spec["revision"]
    out = Path("output", rev + "-library")
    receipt = META / (rev + "-library.json")
    summary = {"source": spec, "plates": ledger}
    if out.exists():
        if receipt.exists():
            assert summary == read(receipt)
        for name, plate in ledger.items():
            path = out / (name + ".png")
            assert not path.is_symlink() and digest(path) == plate["sha256"]
    else:
        assert not receipt.exists()
        out.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            stage = Path(tmp, "verified")
            stage.mkdir()
            for name, plate in ledger.items():
                image = stage / (name + ".png")
                shutil.copyfile(base / name / "view.png", image)
                assert digest(image) == plate["sha256"]
            stage.rename(out)
    if not receipt.exists():
        save(receipt, summary)
    print("PUBLISHED", out, digest(receipt))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("--trial", action="store_true")
    parser.add_argument("--oidn-300", action="store_true")
    parser.add_argument(
        "--cpu-denoise", action="store_true",
        help="Keep the OptiX path tracer and run Open Image Denoise on the host.",
    )
    parser.add_argument("--threads", type=int, default=3)
    parser.add_argument("--plates", choices=PLATES, nargs="+")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    assert Path.cwd() == ROOT and 1 <= args.threads <= 32
    if args.publish and (not args.verify or args.plates or args.trial):
        parser.error("publish only with a full final --verify")
    v = args.revision
    spec = specification(v, args.trial, args.oidn_300, args.cpu_denoise)
    if not args.trial and (not args.verify or args.publish):
        subprocess.run(
            [sys.executable, "scripts/verify_stage.py", "--study", v], check=True
        )
    base = Path("scratch" if args.trial else "renders") / (
        v + "-library-" + ("trial" if args.trial else "3840-s96")
    )
    if not args.verify:
        base.mkdir(exist_ok=True)
    assert base.resolve().parent.parent == ROOT and not base.is_symlink()
    with (base / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = process(base, spec, args.plates or PLATES, args.verify, args.threads)
        if args.publish:
            publish(base, spec, ledger)


if __name__ == "__main__":
    main()
