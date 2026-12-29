"""Repeatable panoramic observations. No UI is needed. Source keys are saved cameras."""

import argparse
import fcntl
import os
import re
import subprocess
import time
from pathlib import Path

from feature_master import digest, dump, read
from pano_views import VIEWS
from PIL import Image


def folder(v, w, n):
    return Path("renders") / f"{v}-sphere-{w}-s{n}"


def run(v, w, n, keys, verify):
    assert re.fullmatch("xiasha[0-9]+", v) and int(v[6:]) >= 65
    assert w >= 1024 and w % 32 == 0 and n >= 1
    directory = folder(v, w, n)
    directory.mkdir(exist_ok=True, parents=True)
    lock = (directory / ".lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    names = {k: weather for k, title, weather, *_ in VIEWS}
    assert keys and all(key in names for key in keys)
    scene = Path("scenes") / (v + "-explore.blend")
    sources = [
        scene,
        *(
            Path("scripts") / (name + ".py")
            for name in ["pano_render", "render", "weather", "daylight", "radiance", "air"]
        ),
    ]
    spec = dict(
        width=w,
        samples=n,
        inputs={str(p): digest(p) for p in sources},
        weather=names,
        blender=subprocess.check_output(["blender", "-v"], text=True).splitlines()[0],
    )
    file = directory / "source.json"
    if file.exists():
        assert spec == read(file), "Retain the old cache, render the new scene with a new version"
    else:
        assert not verify and not list(directory.glob("*.png"))
        dump(file, spec)
    book = directory / "plates.json"
    hashes = read(book) if book.exists() else {}

    def scan():
        for k in names:
            path = directory / (k + ".png")
            pose = path.with_suffix(".json")
            if k in hashes:
                assert hashes[k]["png"] == digest(path) and hashes[k]["pose"] == digest(pose)
            elif path.is_file():
                try:
                    with Image.open(path) as img:
                        assert img.size == (w, w // 2) and img.mode == "RGB" and img.format == "PNG"
                        img.verify()
                except (SyntaxError, OSError, ValueError):
                    if verify:
                        raise
                    path.rename(path.with_suffix(".interrupted-" + str(time.time_ns())))
                    continue
                assert not verify
                info = read(pose)
                assert (
                    info["revision"] == v + "-explore"
                    and info["key"] == k
                    and info["weather"] == names[k]
                )
                hashes[k] = dict(png=digest(path), pose=digest(pose))
                dump(book, hashes)
        return [k for k in keys if k not in hashes]

    pending = scan()
    if pending and not verify:
        env = dict(os.environ, HDU_PANO_SCENE=v + "-explore")
        pending.sort(key=lambda k: names[k])
        step = 6 if w >= 5000 else len(pending)
        for first in range(0, len(pending), step):
            block = pending[first : first + step]
            cmd = [
                "blender",
                "-b",
                "--factory-startup",
                "-t",
                "6",
                str(scene),
                "--python-exit-code",
                "1",
                "-P",
                "scripts/pano_render.py",
                "--",
                "--check",
                "--out",
                str(directory),
                "--width",
                str(w),
                "--samples",
                str(n),
                "--cameras",
                *block,
            ]
            subprocess.run(cmd, check=True, env=env)
            scan()
        pending = scan()
    assert not pending, pending
    print("PANORAMAS VERIFIED", directory, len(hashes), flush=True)
    lock.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("version")
    cli.add_argument("--width", type=int, default=6144)
    cli.add_argument("--samples", type=int, default=48)
    cli.add_argument("--check", action="store_true")
    cli.add_argument("--only", nargs="+")
    args = cli.parse_args()
    run(args.version, args.width, args.samples, args.only or [k for k, *_ in VIEWS], args.check)
