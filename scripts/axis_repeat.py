"""Measure the reproducibility of D13 when shot in independent Blender batches.

Compare like-for-like 72-sample originals, before post-production. This can
catch frame reuse, batch-dependent lighting and a misaligned shutter. It says
nothing about motion between *different* frames. Keep the pilot separate.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops
from produce_sky import clean_times, digest, save

TRIAL = Path("scratch/xiasha76-shutter-study")
RAW = Path("renders/xiasha76-sky-1920")
PILOT = Path("data/metadata/xiasha76-pilot.json")
REPORT = PILOT.with_name("xiasha76-repeat.json")
WH = (1920, 1080)


def read(path):
    return json.loads(path.read_bytes())


def difference(left, right):
    with Image.open(left) as a, Image.open(right) as b:
        assert a.size == b.size == WH and a.mode == b.mode == "RGB"
        delta = np.asarray(ImageChops.difference(a, b))
    peak = delta.max(axis=2)
    return {
        "max_channel": int(peak.max()),
        "changed_pixels": int(np.count_nonzero(peak)),
        "over_one_pixels": int(np.count_nonzero(peak > 1)),
        "mean_channel_delta": round(float(delta.mean()), 8),
    }


def inspect(stage, frame, info, spec, cache):
    image, folder = stage / f"{frame}.png", stage / "batches" / info["batch"]
    assert folder.resolve().parent == (stage / "batches").resolve()
    if folder not in cache:
        cache[folder] = clean_times(folder, spec)
    assert info["samples"] == 72 and cache[folder][frame] == info["seconds"]
    assert not image.is_symlink() and digest(image) == info["sha256"]
    return image


def compare(partial=False):
    pilot = read(PILOT)
    trial, feature = [read(p / "source.json") for p in (TRIAL, RAW)]
    assert trial["ranges"] == pilot["windows"] and feature["ranges"] == [[56001, 58304]]
    assert trial == dict(feature, ranges=trial["ranges"])
    assert feature["sha256"] == pilot["scene_sha256"] == digest(feature["scene"])
    assert pilot["source_sha256"] == digest(TRIAL / "source.json")
    assert pilot["frames_sha256"] == digest(TRIAL / "frames.json")
    refs, frames = [read(p / "frames.json") for p in (TRIAL, RAW)]
    assert refs.keys() == pilot["observations"].keys() and len(refs) == 14
    cache, stats = {}, {}
    for f in sorted(refs):
        if partial and f not in frames:
            continue
        a, b = refs[f], frames[f]
        assert a["sha256"] == pilot["observations"][f]["sha256"]
        assert a["batch"] != b["batch"]
        left = inspect(TRIAL, f, a, trial, cache)
        right = inspect(RAW, f, b, feature, cache)
        assert not left.samefile(right)
        stats[f] = {
            "pilot_batch": a["batch"],
            "film_batch": b["batch"],
            "film_sha256": b["sha256"],
            **difference(left, right),
        }
    assert stats and (partial or len(stats) == 14)
    return {
        "revision": "xiasha76",
        "scene_sha256": feature["sha256"],
        "source_sha256": digest(RAW / "source.json"),
        "pilot_sha256": digest(PILOT),
        "method": "Absolute channel differences, raw RGB8 PNG, same frame and recipe, distinct batches. No temporal filtering or registration.",
        "pixels_per_image": WH[0] * WH[1],
        "frames": stats,
    }


def check_export(spec_hash, frames):
    """Bind the independent comparison to the archived film receipt."""
    doc = read(REPORT)
    pilot = read(PILOT)
    assert doc["source_sha256"] == spec_hash and doc["pilot_sha256"] == digest(PILOT)
    assert doc["scene_sha256"] == pilot["scene_sha256"]
    assert doc["frames"].keys() == pilot["observations"].keys()
    for key, row in doc["frames"].items():
        assert frames[key]["sha256"] == row["film_sha256"]
        assert frames[key]["batch"] == row["film_batch"] != row["pilot_batch"]
        assert 0 <= row["over_one_pixels"] <= row["changed_pixels"] <= WH[0] * WH[1]
        assert 0 <= row["mean_channel_delta"] <= row["max_channel"] <= 255


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled")
    cli = argparse.ArgumentParser(description=__doc__)
    opt = cli.add_mutually_exclusive_group()
    opt.add_argument(
        "--partial", action="store_true", help="read accepted overlaps only"
    )
    opt.add_argument(
        "--save", action="store_true", help="retain all 14 comparisons once"
    )
    args = cli.parse_args()
    result = compare(args.partial)
    if args.save:
        if REPORT.exists():
            raise FileExistsError(REPORT)
        save(REPORT, result)
    if not args.partial:
        assert result == read(REPORT)
        check_export(digest(RAW / "source.json"), read(RAW / "frames.json"))
    for n, entry in result["frames"].items():
        print(
            n,
            entry["max_channel"],
            entry["over_one_pixels"],
            entry["mean_channel_delta"],
        )
