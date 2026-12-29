"""Resolve ambiguous motion outliers in the Wenyi residence shot.

Use one shared registration image per frame and an equal endpoint test for
the three candidate sources. A denser grid checks the tail of the distribution
when the original 48-pixel sample has only a few hundred correspondences.
This is a diagnostic. It does not filter or modify any image.
"""

import argparse
import json
from collections import deque
from pathlib import Path
from statistics import median

import compare_light as lk
import cv2 as cv
import numpy as np
import resolve_shot
import rooms_detail as detail
import temporal
from axis_uhd import META, doc
from produce_sky import ROOT, digest
from verify_detail import image

KEYS = ("original", "quarter", "tent")
REPORT = META / "xiasha76-d14-motion.json"
METHOD = (
    "D14 pre-encode HD RGB, central samples every 16 px. Fit forward/backward "
    "LK on the equal-weight mean of all three luma frames at each instant. "
    "Reject positions failing either 0.45 px round trip or any candidate's "
    "9x9 endpoint mean absolute difference < 10. Report absolute excursions of "
    "the matched 9x9 average versus the two-sided linear prediction. "
    "Medians over time, image halves by centre position, no subject masks. "
    "Occlusions and real changes in reflected light can still contribute."
)


def rolling(items):
    queue = deque(maxlen=3)
    for i, frames in items:
        if queue and queue[-1][0] + 1 != i:
            raise ValueError("missing frame")
        mean = np.rint(np.mean(frames, axis=0, dtype="f")).astype("u1")
        queue.append((i, frames, mean))
        if len(queue) == 3:
            yield i - 1, list(queue)


def measure(group):
    (_, old, a), (_, now, b), (_, new, c) = group
    h, w = b.shape
    points = np.mgrid[8:h:16, 8:w:16][::-1].reshape(2, -1).T.copy().astype("f")
    left, ok = lk.match(b, a, points)
    right, good = lk.match(b, c, points)
    valid = ok & good
    xy = points[valid]
    if not len(xy):
        raise ValueError("no valid motion")
    errors = []
    stable = np.ones(len(xy), bool)
    for before, centre, after in zip(old, now, new, strict=True):
        f = lk.patches(before, left[valid])
        t = lk.patches(after, right[valid])
        stable &= np.mean(np.abs(f - t), axis=1) < 10
        errors.append(np.abs((lk.patches(centre, xy) - 0.5 * (f + t)).mean(axis=1)))
    result = {}
    for area, mask in (
        ("full", stable),
        ("top", stable & (xy[:, 1] < h // 2)),
        ("bottom", stable & (xy[:, 1] >= h // 2)),
    ):
        if not mask.any():
            raise ValueError(f"empty region: {area}")
        row = {"n": int(mask.sum())}
        for key, values in zip(KEYS, errors, strict=True):
            err = values[mask]
            row[key] = {
                "p95": round(float(np.percentile(err, 95)), 5),
                "mean": round(float(err.mean()), 5),
                "over5_pct": round(float((err > 5).mean() * 100), 5),
            }
        result[area] = row
    return result


def sources():
    folders = [detail.HD] + [resolve_shot.paths(14, k) / "post" for k in KEYS[1:]]
    stamps = {}
    for key, folder in zip(KEYS, folders, strict=True):
        receipt = folder / f"{detail.FROM}-{detail.TO}.json"
        if key == "original":
            film = doc(META / "film-xiasha76-1920.json")
            stamp = film["post"][13]["receipt_sha256"]
        else:
            info = doc(folder.parent / "quality.json")
            stamp = info["checks"][f"post/{receipt.name}"]
        assert digest(receipt) == stamp and not receipt.is_symlink()
        stamps[str(receipt)] = stamp
    return stamps


def frames(stamps):
    sources = {Path(p).parent: doc(Path(p))["frames"] for p in stamps}
    for i, rows in enumerate(zip(*sources.values(), strict=True), detail.FROM):
        inputs = []
        for folder, entry in zip(sources, rows, strict=True):
            assert i == entry["frame"]
            rgb = image(folder / f"{i}.png", entry["sha256"])
            assert rgb.shape == (1080, 1920, 3)
            inputs.append(temporal.luma(rgb))
        yield i, inputs


def summarize(rows):
    return {
        area: {
            "matched": sum(row[area]["n"] for row in rows),
            **{
                k: {
                    field: round(median(row[area][k][field] for row in rows), 5)
                    for field in ("p95", "mean", "over5_pct")
                }
                for k in KEYS
            },
        }
        for area in ("full", "top", "bottom")
    }


def run(save):
    stamps = sources()
    rows = [{"frame": i, **measure(triad)} for i, triad in rolling(frames(stamps))]
    assert [r["frame"] for r in rows] == list(range(detail.FROM + 1, detail.TO))
    report = {
        "method": METHOD,
        "opencv": cv.__version__,
        "numpy": np.__version__,
        "scripts": {
            n: digest(f"scripts/{n}.py")
            for n in ("room_motion", "compare_light", "temporal", "verify_detail")
        },
        "receipts": stamps,
        "summary": summarize(rows),
        "triples": rows,
    }
    if save and not REPORT.exists():
        with REPORT.open("x") as output:
            json.dump(report, output, indent=1)
            output.write("\n")
    assert doc(REPORT) == report
    print("Common tracks", report["summary"]["full"], flush=True)
    print("57409", next(r["full"] for r in rows if r["frame"] == 57409))


if __name__ == "__main__":
    if not __debug__ or Path.cwd() != ROOT:
        raise SystemExit("Use checked Python at the project root")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--save", action="store_true")
    cv.setNumThreads(2)
    run(cli.parse_args().save)
