"""Repeat the local diagnostics for the finished 72 edit, without running Cycles.

The external post environment needs NumPy, Pillow and OpenCV. No photographs,
archival directories, scene edits or GPU are used. Only a complete local copy
of the three PNG sequences can reproduce the comparison with edition 68.
"""

import argparse
import bisect
import hashlib
import itertools
import math
import statistics
from pathlib import Path

import campus_edit as film
import cv2 as cv
import flight_edit as historic
import numpy as np
from compare_light import digest, doc, layout, match, patches, save, triple
from loop_tiles import H, W, shoulder
from PIL import Image
from verify_detail import image

RAW = Path("renders/xiasha72-sky-3840")
POST = Path("renders/xiasha72-post-3840")
OLD = Path("renders/xiasha68-flight-1920-s24")
META = Path("data/metadata")
# Canonical sorted sha256sum records for the 185 individual selected PNGs
# from the preserved 68 edit. Other input paths are checked against the
# production receipts, whose digests are bound to the whole-edit report.
OLD_HASH = "e33556e30fb4d1794374416a69c095fe4ca10fd13b4d78ef35e49ad586f73c59"


def luminance(im):
    """8-bit gamma-coded R'G'B' values, common 1920 x 1080 reference area."""
    if im.size == (3840, 2160):
        im = im.reduce(2)
    assert im.mode == "RGB" and im.size == (1920, 1080)
    hist = im.convert("L", (0.2126, 0.7152, 0.0722, 0)).histogram()
    a = list(itertools.accumulate(hist))
    assert a[-1] == 2073600
    return {
        **{f"low{n}_pct": round(100 * a[n - 1] / a[-1], 5) for n in (6, 12, 24)},
        "high249_pct": round(100 * (1 - a[249] / a[-1]), 5),
        **{
            f"p{p:02}": bisect.bisect_left(a, (p / 100) * a[-1])
            for p in (1, 10, 50, 90, 99)
        },
    }


def vec(pose):
    start, end, _ = pose
    ray = [t - s for s, t in zip(start, end, strict=True)]
    return [x / math.hypot(*ray) for x in ray]


def pairings(label):
    before = next(s for s in historic.edit() if s["name"].endswith(label))
    after = next(s for s in film.edit() if s["name"].endswith(label))
    assert before["lens"] == after["lens"]
    previous = {
        i: historic.pose(before, i) for i in range(before["first"], before["last"] + 1)
    }
    for k in range(after["first"], after["last"] + 1):
        q = film.pose(after, k)
        d, j = min((math.dist(q[0], r[0]), i) for i, r in previous.items())
        r = previous[j]
        turn = math.degrees(2 * math.asin(0.5 * math.dist(vec(q), vec(r))))
        roll = math.degrees(abs(q[2] - r[2]))
        yield {
            "now": k,
            "other": j,
            "position_delta_m": round(d, 6),
            "view_delta_deg": round(turn, 6),
            "roll_delta_deg": round(roll, 6),
        }


def checked_sources():
    evidence = doc(META / "xiasha72-detail.json")
    assert digest(RAW / "frames.json") == evidence["frames_sha256"]
    assert evidence["revision"] == "xiasha72" and evidence["wh"] == [3840, 2160]
    raw = doc(RAW / "frames.json")
    checks = {}
    for shot in evidence["shots"]:
        a, b = shot["first"], shot["last"]
        path = POST / f"{a}-{b}.json"
        assert digest(path) == shot["receipt_sha256"]
        receipt = doc(path)
        assert receipt["input"]["shot"] == shot["name"]
        for k, before, row in zip(
            range(a, b + 1), receipt["input"]["source"], receipt["frames"], strict=True
        ):
            assert (
                row["frame"] == k
                and raw[str(k)]["sha256"] == before
                and k not in checks
            )
            checks[k] = (before, row["sha256"])
    assert len(checks) == film.TOTAL
    return checks


def read_pair(k, checks):
    result = tuple(
        image(d / f"{k}.png", sha)
        for d, sha in zip((RAW, POST), checks[k], strict=True)
    )
    assert all(im.shape == (2160, 3840, 3) for im in result)
    return result


def shades(checks):
    rows = {name: list(pairings(name)) for name in ("East", "Arbor")}
    hashes = {}
    prior = {}
    for j in sorted({r["other"] for line in rows.values() for r in line}):
        path = OLD / f"{j}.png"
        hashes[path.as_posix()] = digest(path)
        with Image.open(path) as im:
            assert im.size == (1920, 1080)
            prior[j] = luminance(im)
    checksum = "".join(f"{hashes[p]}  {p}\n" for p in sorted(hashes))
    if hashlib.sha256(checksum.encode()).hexdigest() != OLD_HASH:
        raise ValueError("edition 68 frame selection or source changed")
    summary = {}
    for name, line in rows.items():
        for row in line:
            k = row["now"]
            row["older"] = prior[row["other"]]
            for stage, im in zip(("raw", "post"), read_pair(k, checks), strict=True):
                row[stage] = luminance(
                    Image.fromarray(cv.cvtColor(im, cv.COLOR_BGR2RGB))
                )
        result = {
            "count": len(line),
            "unique_68": len({r["other"] for r in line}),
            **{
                key: max(r[key] for r in line)
                for key in ("position_delta_m", "view_delta_deg", "roll_delta_deg")
            },
        }
        for v in ("older", "raw", "post"):
            maximum = max(line, key=lambda r: r[v]["low6_pct"])
            result[v] = {
                "median": {
                    k: round(statistics.median(r[v][k] for r in line), 5)
                    for k in line[0][v]
                },
                "max_low6_pct": maximum[v]["low6_pct"],
                "max_low6_frame": maximum["other" if v == "older" else "now"],
            }
        print(
            name,
            result["count"],
            result["older"]["median"]["low6_pct"],
            result["post"]["median"]["low6_pct"],
            flush=True,
        )
        summary[name] = result
    return {"summary": summary, "rows": rows, "edition_68_list_sha256": OLD_HASH}


def gradient(im):
    y = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    return cv.magnitude(cv.Sobel(y, cv.CV_32F, 0, 1), cv.Sobel(y, cv.CV_32F, 1, 0))


def response(before, after):
    a, b = gradient(before), gradient(after)
    delta = cv.absdiff(before, after)
    strong = a >= 140
    ratio = (
        np.linalg.norm(b[strong]) / np.linalg.norm(a[strong])
        if strong.sum() > 128
        else None
    )
    return {
        "mean": round(float(delta.mean()), 5),
        "q99": int(np.quantile(delta, 0.99)),
        "high": int(delta.max()),
        "same_pct": round(float((delta == 0).mean()) * 100, 4),
        "above5_pct": round(float((delta > 5).mean()) * 100, 5),
        "edges": int(strong.sum()),
        "ratio": round(float(ratio), 6) if ratio is not None else None,
    }


def sprint(checks):
    rows = {}
    for k, (x, y) in enumerate(shoulder(57685, 48), 57685):
        pair = read_pair(k, checks)
        windows = {"runner": (x, y, W, H), "track": (2280, 1348, 792, 486)}
        if k <= 57712:
            windows["feet"] = (max(0, x - 359), min(1176, y + 47), 1184, 968)
        samples = {}
        for name, (u, v, w, h) in windows.items():
            p, q = [im[v : v + h, u : u + w] for im in pair]
            assert p.shape == q.shape == (h, w, 3)
            samples[name] = {"x": u, "y": v, "w": w, "h": h, **response(p, q)}
        rows[str(k)] = samples
    summary = {}
    for name in ("runner", "feet", "track"):
        data = [r[name] for r in rows.values() if name in r]
        values = [r["ratio"] for r in data if r["ratio"] is not None]
        summary[name] = {
            "count": len(data),
            "eligible": len(values),
            "median_ratio": statistics.median(values),
            "min_ratio": min(values),
            "max_change": max(r["high"] for r in data),
        }
    print("D17", summary, flush=True)
    return {"summary": summary, "rows": rows}


def worst(checks):
    report = doc(META / "xiasha72-matched.json")
    assert report["frames_sha256"] == digest(RAW / "frames.json")
    row = report["summary"]["worst_post_p95"]
    f = row["frame"]
    assert 58065 < f < 58160
    a, b, c = [
        tuple(cv.cvtColor(x, cv.COLOR_BGR2GRAY) for x in read_pair(i, checks))
        for i in (f - 1, f, f + 1)
    ]
    p = layout(b[0].shape)
    assert row == {"frame": f, **triple(a, b, c, p)}
    l, u = match(b[0], a[0], p)
    h, v = match(b[0], c[0], p)
    xyz = np.stack([l, p, h])[:, u & v]
    values = np.asarray(
        [
            [patches(im[j], xy) for im, xy in zip([a, b, c], xyz, strict=True)]
            for j in [0, 1]
        ]
    )
    mask = np.abs(values[0, 0] - values[0, -1]).mean(axis=1) < 10
    positions = xyz[:, mask]
    q = values[:, :, mask]
    residual = np.abs((q[:, 1] - 0.5 * (q[:, 0] + q[:, 2])).mean(axis=-1))
    # Space the inspection centres to avoid reporting the same highlight repeatedly.
    chosen = []
    for i in residual[1].argsort()[::-1]:
        if any(math.dist(positions[1, i], p["xy"]) < 200 for p in chosen):
            continue
        chosen.append(
            {
                "xy": positions[1, i].astype(int).tolist(),
                "raw": round(float(residual[0, i]), 4),
                "post": round(float(residual[1, i]), 4),
            }
        )
        if len(chosen) == 6:
            break
    assert residual.shape == (2, row["matched"])
    result = {
        "triple": row,
        "over5_raw_post": (residual > 5).sum(axis=1).tolist(),
        "worse_by_over_one": int((residual[1] - residual[0] > 1).sum()),
        "spread_samples": chosen,
    }
    print("D20", f, result["over5_raw_post"], chosen[0], flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=Path, help="new or identical check report under scratch"
    )
    opts = parser.parse_args()
    path = opts.output
    if (
        path.suffix != ".json"
        or not path.resolve().is_relative_to(Path("scratch").resolve())
        or path.is_symlink()
    ):
        parser.error("expected a scratch JSON file")
    cv.setNumThreads(1)
    checks = checked_sources()
    report = {
        "revision": "xiasha72",
        "version": cv.__version__,
        "script_sha256": digest(Path(__file__)),
        "detail_sha256": digest(META / "xiasha72-detail.json"),
        "matched_sha256": digest(META / "xiasha72-matched.json"),
        "method": [
            "D20 uses the exact tracks and units of the full matched report. Residuals include motion and genuine light changes.",
            "D17 compares native same-coordinate Sobel norms on raw gradients >= 140. Moving crops also include background.",
            "D08 and D15 use nearest camera centres of edition 68 and script poses. Percentage below 6/255 in gamma-coded Rec.709-weighted RGB, box-reduced to 1920. The light, scene and motion differ.",
        ],
        "halo": worst(checks),
        "sprint": sprint(checks),
        "shadows": shades(checks),
    }
    if path.exists():
        if doc(path) != report:
            raise ValueError(f"existing report differs: {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        save(path, report)
    print(path, digest(path), flush=True)


if __name__ == "__main__":
    main()
