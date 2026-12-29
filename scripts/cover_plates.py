"""Version 74 and later. One Blender process and one checked log per native cover."""

import argparse
import fcntl
import math
import re
import shutil
import subprocess
from pathlib import Path

from oidn_budget import MARK, checked
from portraits import NEW_VIEWS, VIEWS
from produce_sky import FILES, ROOT, digest, inspect_png, render_errors, save
from vine_field import capture, read

BLUE = ["Ripples", "BellLight"]
WINTER = ["WinterGarden", "WinterLibrary"]
SOURCES = FILES + [
    "portraits",
    "static_view",
    "host_composite",
    "cover_camera",
    "vine_field",
    "cover_plates",
]


def recipe(v, mode):
    assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 74
    scene = Path("scenes", v + ".blend")
    assert scene.is_file() and not scene.is_symlink()
    sha = digest(scene)
    assert sha == read(Path("data/metadata", v + "-flight.json"))["scene_sha256"]
    return {
        "revision": v,
        "scene": str(scene),
        "scene_sha256": sha,
        "sha256": sha,
        "edge": 3840,
        "width": 3840,
        "height": 2160,
        "samples": 128,
        "device": "OPTIX",
        "denoise_device": "CPU" if mode in ("CPU", "--cpu-oidn-300") else "GPU",
        "oidn_budget": checked() if mode.endswith("oidn-300") else None,
        "compositor": "CPU FULL",
        "tile_size": 1536,
        "blue": BLUE,
        "winter": WINTER,
        "winter_frame": 57338,
        "blender": subprocess.check_output(
            ["blender", "--version"], text=True
        ).splitlines()[0],
        "scripts": {name: digest(f"scripts/{name}.py") for name in SOURCES},
    }


def inspect(directory, spec, key, sky):
    status = read(directory / "status.json")
    log = directory / "blender.log"
    assert status["exit"] == 0 and status["log"] == digest(log)
    assert status["source"] == digest(directory.parent / "source.json")
    pose = read(directory / "pose.json")
    frame = spec["winter_frame"] if key in WINTER else 215
    assert sky == ("seasons" if key in WINTER else "blue")
    assert (pose["camera"], pose["sky"], pose["frame"]) == (key, sky, frame)
    assert pose["snow"] == int(key in WINTER)
    assert all(
        pose[k] == spec[k]
        for k in ("revision", "width", "height", "samples", "tile_size")
    )
    pos, aim, lens = (VIEWS | NEW_VIEWS)[key]
    direction = [(b - a) / math.dist(aim, pos) for a, b in zip(pos, aim, strict=True)]
    assert (
        math.dist(pose["xyz"], pos) < 1e-4
        and math.dist(pose["forward"], direction) < 1e-5
    )
    assert pose["sensor"] == 36 and abs(lens - pose["lens"]) < 1e-5
    lines = log.read_text(errors="replace").splitlines()
    assert "Blender quit" in lines and not render_errors(lines)
    assert lines.count(f"DENOISE {spec['denoise_device']}") == 1
    assert any(line.startswith("DEVICE OPTIX ") for line in lines)
    assert lines.count(f"COVER {key} {sky} {frame} {spec['tile_size']}") == 1
    assert lines.count("COMPOSITOR CPU FULL") == 1
    assert not spec["oidn_budget"] or lines.count(MARK) >= 3
    (call,) = [s for s in lines if s.startswith("RENDER ")]
    path, elapsed = call.rsplit(" ", 1)
    assert path.endswith("/view.png") and 0 < float(elapsed) <= status["seconds"]
    return {
        "sha256": inspect_png(directory / "view.png", spec),
        "seconds": float(elapsed),
        "log_sha256": status["log"],
        "pose": pose,
    }


def render(out, spec):
    stamp, index = out / "source.json", out / "views.json"
    if stamp.exists():
        assert read(stamp) == spec, (
            "Keep this render separately before changing the recipe."
        )
    else:
        assert not any(p.name != ".lock" for p in out.iterdir())
        save(stamp, spec)
    ledger = read(index) if index.exists() else {}
    for key in BLUE + WINTER:
        sky = "seasons" if key in WINTER else "blue"
        folder = out / key
        if not folder.exists():
            assert key not in ledger
            attempt = capture(
                out,
                spec,
                key,
                sky,
                6,
                program="cover_camera",
                validate=inspect,
                host=True,
            )
            attempt.rename(folder)
        assert folder.is_dir() and not folder.is_symlink()
        item = inspect(folder, spec, key, sky)
        if key in ledger:
            assert item == ledger[key]
        else:
            ledger[key] = item
            save(index, ledger)
        photo = out / (key + ".png")
        assert not photo.is_symlink()
        if not photo.exists():
            tmp = photo.with_suffix(".part")
            shutil.copyfile(folder / "view.png", tmp)
            assert digest(tmp) == item["sha256"]
            tmp.replace(photo)
        assert digest(photo) == item["sha256"]
        print("VERIFIED", key, item["seconds"], item["sha256"], flush=True)
    assert set(ledger) == set(BLUE + WINTER)
    assert len({r["sha256"] for r in ledger.values()}) == 4
    print("STILLS OK", digest(index))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("revision")
    args.add_argument(
        "--mode", choices=["CPU", "GPU", "--oidn-300", "--cpu-oidn-300"], default="CPU"
    )
    opts = args.parse_args()
    assert __debug__ and ROOT == Path.cwd()
    spec = recipe(opts.revision, opts.mode)
    out = Path("renders", opts.revision, "cover")
    assert out.resolve() == ROOT / out
    out.mkdir(exist_ok=True)
    with (out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        render(out, spec)
