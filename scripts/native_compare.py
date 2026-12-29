"""Measure small native trials with both directions of registration.

All input images come from the same saved Blender scene and the same camera
as their HD control. Only the centre frame in each triple undergoes temporal
filtering, matching the original post exactly. D15 is compared before the
fixed display curve, which is applied during the separate insert encode.
"""

import argparse
import fcntl
from pathlib import Path

import cv2 as cv
import native_pass as take
import numpy as np
import rooms_detail as detail
import temporal
from axis_uhd import FEATURE, META, doc
from produce_sky import ROOT, digest, save

# Common windows at HD. The middle of the lake is kept below the far bank.
# They are illustrative tonal and spatial measurements, not truth masks.
WINDOWS = {
    5: {"facade": (170, 185, 1480, 806)},
    15: {"vault": (580, 146, 1330, 754), "sides": (85, 116, 487, 903)},
    17: {"shoulder": (175, 284, 911, 1052), "track": (1132, 580, 1718, 1022)},
    18: {
        "water": (140, 859, 1780, 1050),
        "sky": (60, 18, 560, 116),
        "trees": (372, 182, 815, 642),
    },
}
METHOD = (
    "One or two three-frame native trials per shot. Exact HD frame replay. "
    "Same HD temporal pass after kernel reduction. Compare only centre "
    "frames with raw neighbours. LK at 1920 in both directions and DIS at "
    "640 with independent tracking. Windows at 1920, xyxy half-open. "
    "Fine and broad RMS are greyscale difference-of-Gaussian bands with "
    "sigma 0.65/1.4 and 1.4/4.0 px. Includes remaining noise. "
    "Occlusion, moving details and real reflected light can affect the result."
)


def bands(frame, number):
    y = temporal.luma(frame)
    out = {}
    for tag, (x0, y0, x1, y1) in WINDOWS[number].items():
        assert 0 < x0 < x1 < 1920 and 0 < y0 < y1 < 1080
        roi = y[y0:y1, x0:x1].astype("f")
        low, mid, broad = [cv.GaussianBlur(roi, (0, 0), s) for s in (0.65, 1.4, 4.0)]

        def rms(x):
            return round(float(np.sqrt(np.mean(x * x, dtype="f8"))), 6)

        out[tag] = {
            "mean": round(float(roi.mean()), 6),
            "fine": rms(low - mid),
            "broad": rms(mid - broad),
        }
    return out


def sources(number, pilot):
    spec = take.recipe(number)
    native = take.validate(number, spec, pilot)
    if not pilot:
        take.check_trial(number, native)
    shot = take.SHOTS[number - 1]
    first, last = shot["first"], shot["last"]
    master = doc(META / "film-xiasha76-1920.json")
    assert master["scene_sha256"] == spec["sha256"]
    assert master["frames_sha256"] == digest(FEATURE / "frames.json")
    assert master["spec_sha256"] == digest(FEATURE / "source.json")
    hd = detail.HD / f"{first}-{last}.json"
    assert digest(hd) == master["post"][number - 1]["receipt_sha256"]
    post = doc(hd)
    assert post["input"]["shot"] == shot["name"]
    assert post["input"]["range"] == [first, last]
    rows = {str(r["frame"]): r for r in post["frames"]}
    raw = doc(FEATURE / "frames.json")
    indices = take.pilot_frames(number) if pilot else range(first, last + 1)
    return {
        n: {
            k: mapping[str(n)]["sha256"]
            for k, mapping in (("raw", raw), ("native", native), ("post", rows))
        }
        for n in indices
    }


def triple(number, centre, inputs):
    a, b = centre - 1, centre + 1
    before = detail.clean(list(detail.read_frames(FEATURE, inputs, "raw", a, b)))
    expected = next(detail.read_frames(detail.HD, inputs, "post", centre, centre))
    if not np.array_equal(before[1], expected):
        raise ValueError(f"Cannot replay original {centre}")
    row = {
        "centre": centre,
        "original": detail.motion(before),
        "windows": {"hd": bands(expected, number)},
    }
    native = list(detail.read_frames(take.folder(number), inputs, "native", a, b))
    for kernel in detail.FILTERS:
        after = detail.clean([detail.reduce_frame(im, kernel) for im in native])
        row[kernel] = detail.compare(before, after)
        row["windows"][kernel] = bands(after[1], number)
    return row


def compare(number):
    inputs = sources(number, True)
    rows = [triple(number, f, inputs) for f in take.CENTRES[number]]
    data = {
        "method": METHOD,
        "shot": take.SHOTS[number - 1]["name"],
        "recipe_sha256": digest(take.folder(number) / "source.json"),
        "frames": {str(k): v for k, v in inputs.items()},
        "tools": {"opencv": cv.__version__, "numpy": np.__version__},
        "scripts": {
            n: digest(f"scripts/{n}.py")
            for n in (
                "native_pass",
                "native_compare",
                "rooms_detail",
                "compare_light",
                "verify_detail",
                "temporal",
                "stabilize_light",
            )
        },
        "windows": {key: list(value) for key, value in WINDOWS[number].items()},
        "rows": rows,
        "summary": detail.summarize(rows),
    }
    path = take.report(number)
    if path.exists():
        assert not path.is_symlink() and data == doc(path)
    else:
        save(path, data)
    print("VERIFIED", path, data["summary"], flush=True)


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Keep assertions enabled and use the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("number", type=int, choices=sorted(take.CENTRES))
    opts = cli.parse_args()
    cv.setNumThreads(2)
    with (take.folder(opts.number) / ".lock").open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        compare(opts.number)
