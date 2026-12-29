"""Print cover. Reuse a real camera in the exploration file at a higher sample count.

Write a clean plate, the typography composite and a record tying the two
to the original scene and type sources. Do not silently re-use another scene.
"""

import argparse
import re
import subprocess
from pathlib import Path

from feature_master import digest, dump, read
from PIL import Image

CAMERA = "CoverLow"
WEATHER = "after"
WIDTH, SAMPLES = 3840, 128
TITLES = Path("docs/poster.ass")
FAMILIES = ["Noto Serif Display", "Noto Serif CJK SC", "Noto Sans"]


def fonts():
    info = {}
    for family in FAMILIES:
        match = subprocess.check_output(
            ["fc-match", "-f", "%{family}\n%{file}", family], text=True
        ).splitlines()
        assert family in match[0].split(","), (family, match)
        font = Path(match[1])
        info[family] = [font.name, digest(font)]
    return info


def check_png(path):
    with Image.open(path) as im:
        assert im.format == "PNG" and im.size == (WIDTH, WIDTH * 9 // 16) and im.mode == "RGB"
        im.verify()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("revision")
    opt = cli.parse_args()
    v = opt.revision
    assert re.fullmatch(r"xiasha[0-9]+", v) and int(v[6:]) >= 65
    scene = Path("scenes") / (v + "-explore.blend")
    plate = Path("renders") / v / "cover-4k" / (CAMERA + ".png")
    plate.parent.mkdir(parents=True, exist_ok=True)
    out = Path("output") / f"HDU Through the Lens - {v} - cover.png"
    out.parent.mkdir(exist_ok=True)
    record = Path("data/metadata") / (v + "-cover.json")
    raw = plate.parent / "source.json"
    deps = [
        scene,
        *(
            Path("scripts") / (name + ".py")
            for name in ["render", "weather", "daylight", "radiance", "air"]
        ),
    ]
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
        "scripts/render.py",
        "--",
        "--out",
        str(plate.parent),
        "--width",
        str(WIDTH),
        "--samples",
        str(SAMPLES),
        "--weather",
        WEATHER,
        "--cameras",
        CAMERA,
    ]
    inputs = dict(inputs={str(p): digest(p) for p in deps}, command=cmd)
    if raw.exists():
        assert read(raw) == inputs, "Use a new version for a changed scene or render."
    else:
        assert not plate.exists()
        dump(raw, inputs)
    if not plate.exists():
        subprocess.run(cmd, check=True)
    check_png(plate)
    provenance = dict(**inputs, fonts=fonts(), title=digest(TITLES), plate=digest(plate))
    if record.exists():
        check_png(out)
        assert read(record) == dict(**provenance, cover=digest(out))
        print("COVER VERIFIED", out)
        return
    assert not out.exists()
    temp = out.with_suffix(".part.png")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-y",
            "-i",
            str(plate),
            "-vf",
            f"ass={TITLES},format=rgb24",
            "-frames:v",
            "1",
            "-update",
            "1",
            str(temp),
        ],
        check=True,
    )
    check_png(temp)
    temp.rename(out)
    dump(record, dict(**provenance, cover=digest(out)))
    print("COVER", out, digest(out), flush=True)


if __name__ == "__main__":
    main()
