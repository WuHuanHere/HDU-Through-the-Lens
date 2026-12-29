"""Preserve four independent Cycles stills without resampling or typography."""

import argparse
import json
import re
import shutil
from pathlib import Path

from PIL import Image
from produce_sky import digest, save


def select(revision, primary, winter):
    root = Path("renders") / revision / "cover"
    dst = Path("output") / f"{revision}-sky"
    source = root / "source.json"
    spec = json.loads(source.read_text())
    assert spec["revision"] == revision
    assert spec["scene_sha256"] == digest(Path("scenes") / (revision + ".blend"))
    assert spec["width"] == 3840 and spec["samples"] == 128
    assert spec["winter_frame"] == 57338
    assert primary in spec["blue"] and winter in spec["winter"]
    pictures = {}
    images = {}
    checks = {}
    if int(revision[6:]) >= 74:
        from cover_plates import inspect

        checks = json.loads((root / "views.json").read_text())
        assert set(checks) == set(spec["blue"] + spec["winter"])
        assert all(digest(f"scripts/{k}.py") == s for k, s in spec["scripts"].items())
    for k in ("blue", "winter"):
        for name in spec[k]:
            filename = (
                "cover.png"
                if name == primary
                else (
                    "winter-library.png"
                    if name == winter
                    else (
                        "lake-alternate.png" if k == "blue" else "winter-alternate.png"
                    )
                )
            )
            raw = root / (name + ".png")
            if checks:
                sky = "blue" if k == "blue" else "seasons"
                assert inspect(root / name, spec, name, sky) == checks[name]
                assert digest(raw) == checks[name]["sha256"]
            with Image.open(raw) as image:
                assert image.mode == "RGB" and image.format == "PNG"
                assert image.size == (3840, 2160)
                image.load()
                assert all(hi - lo > 60 for lo, hi in image.getextrema())
            assert filename not in pictures
            images[filename] = raw
            pictures[filename] = {
                "camera": name,
                "light": k,
                "calendar_frame": spec["winter_frame"] if k == "winter" else None,
                "sha256": digest(raw),
                "size": raw.stat().st_size,
            }
    assert len({v["sha256"] for v in pictures.values()}) == len(images) == 4
    record = {
        **spec,
        "height": 2160,
        "source_sha256": digest(source),
        "pictures": pictures,
    }
    if checks:
        record["views"] = checks
    meta = Path("data/metadata") / f"{revision}-covers.json"
    assert not meta.exists() or json.loads(meta.read_text()) == record
    dst.mkdir(exist_ok=True, parents=True)
    for filename, raw in images.items():
        out = dst / filename
        if not out.exists():
            tmp = out.with_suffix(".part")
            shutil.copyfile(raw, tmp)
            assert digest(tmp) == pictures[filename]["sha256"]
            tmp.replace(out)
        assert digest(out) == pictures[filename]["sha256"]
        print("UNMODIFIED STILL", raw, out, digest(out))
    save(meta, record)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("revision")
    p.add_argument("--primary", required=True, choices=("BellLight", "Ripples"))
    p.add_argument("--winter", required=True, choices=("WinterGarden", "WinterLibrary"))
    opts = p.parse_args()
    assert re.fullmatch("xiasha[0-9]+", opts.revision)
    select(opts.revision, opts.primary, opts.winter)
