"""Inspect the native, ungraded Cycles pilot for D13 after pilot-verify.

Use the OpenCV environment. Nothing here writes into the production cache.
Reading a percentile within motion-compensated regions measures local
variation, not the absence of flicker in an entire film.
"""

import json
from pathlib import Path

import cv2 as cv
import numpy as np
from produce_sky import clean_times, digest, inspect_png, save
from temporal import compare, grid, luma, pair

ROOT = Path("scratch/xiasha76-shutter-study")
TARGET = Path("data/metadata/xiasha76-pilot.json")
RANGES = [[57153, 57153], [57233, 57241], [57280, 57280], [57335, 57337]]


def review():
    spec = json.loads((ROOT / "source.json").read_text())
    records = json.loads((ROOT / "frames.json").read_text())
    assert spec["revision"] == "xiasha76" and spec["ranges"] == RANGES
    assert spec["sha256"] == digest(spec["scene"])
    assert [spec[k] for k in ("width", "height", "fps")] == [1920, 1080, 24]
    result = {
        "revision": spec["revision"],
        "scene_sha256": spec["sha256"],
        "source_sha256": digest(ROOT / "source.json"),
        "frames_sha256": digest(ROOT / "frames.json"),
        "samples": 72,
        "method": (
            "Native RGB8 PNG, OpenCV grayscale percentiles and tails. "
            "Triple: temporal.compare at 960x540 for contiguous centres only. "
            "The winter rectangle includes windows and stone, not a colour target."
        ),
        "windows": RANGES,
        "observations": {},
        "triples": {},
    }
    for first, last in RANGES:
        a = b = ab = None
        for f in range(first, last + 1):
            p = ROOT / f"{f}.png"
            rec = records[str(f)]
            assert rec["samples"] == 72 and inspect_png(p, spec) == rec["sha256"]
            batch = ROOT / "batches" / rec["batch"]
            assert clean_times(batch, spec)[str(f)] == rec["seconds"]
            im = cv.imread(str(p), cv.IMREAD_COLOR)
            y = luma(im)
            row = {
                "sha256": rec["sha256"],
                "mean": round(float(y.mean()), 3),
                "p01_p10_p50_p90_p99": np.percentile(y, [1, 10, 50, 90, 99]).tolist(),
                "at_or_below_4": int(np.count_nonzero(y <= 4)),
                "at_or_above_251": int(np.count_nonzero(y >= 251)),
            }
            if f >= 57335:
                roi = im[225:680, 733:1190, ::-1]
                row["winter_portion_mean_rgb"] = np.round(roi.mean((0, 1)), 2).tolist()
            result["observations"][str(f)] = row
            c = cv.resize(y, (960, 540), interpolation=cv.INTER_AREA)
            bc = None if b is None else pair(b, c)
            if a is not None:
                result["triples"][str(f - 1)] = compare(a, b, c, ab, bc, grid(c))
            a, b, ab = b, c, bc
    assert len(result["observations"]) == len(records) == 14
    assert len(result["triples"]) == 8
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions")
    cv.setNumThreads(2)
    data = review()
    if TARGET.exists():
        assert json.loads(TARGET.read_text()) == data, "Keep distinct pilots separate"
    else:
        save(TARGET, data)
    print("PILOT", len(data["observations"]), "frames", data["triples"], flush=True)
