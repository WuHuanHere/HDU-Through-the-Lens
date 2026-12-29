"""Measure short excursions of light on identical raw-frame tracks, before encoding.

This is an *independent* registration algorithm: sparse pyramidal Lucas-Kanade,
no DIS / filter confidence data. Compute tracks only on raw native frames. Use
the same grid, coordinates and rejection mask on the two PNG sequences. This
can diagnose local brightness changes. It cannot classify all motion as genuine
or all residuals as flicker. Run with the external OpenCV post environment.
"""

import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

import cv2 as cv
import numpy as np
from campus_edit import FIRST, LAST, TOTAL, edit

OFFSETS = np.mgrid[-4:5, -4:5][::-1].reshape(2, -1).T.astype("f")
METHOD = (
    "Native BGR to OpenCV grayscale, 0..255. One grid point per 48x48 px cell. "
    "21x21 pyramidal LK both ways to each adjacent raw frame. Both return errors "
    "<0.45 native px, patches in bounds, 9x9 neighbour mean absolute difference "
    "<10 levels. Sample all three raw and all three filtered frames at exactly "
    "these positions. Measure absolute centre-minus-neighbour-average difference "
    "of 9x9 patch means. P95, >5 percent and mean per triple, then shot medians. "
    "Lower is quieter only for matched points. Rejected cells, fast motion, "
    "occlusion and true light changes limit interpretation. No reference truth."
)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def doc(p):
    return json.loads(p.read_text())


def save(p, data):
    temp = p.with_suffix(".part")
    temp.write_text(
        json.dumps(data, indent=1, ensure_ascii=False, allow_nan=False) + "\n"
    )
    temp.replace(p)


def layout(shape):
    h, w = shape
    return np.mgrid[24:h:48, 24:w:48][::-1].reshape(2, -1).T.copy().astype("f")


def match(centre, side, xy):
    kw = {
        "winSize": (21, 21),
        "maxLevel": 4,
        "criteria": (cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 25, 0.01),
    }
    pts, one, _ = cv.calcOpticalFlowPyrLK(centre, side, xy, None, **kw)
    back, two, _ = cv.calcOpticalFlowPyrLK(side, centre, pts, None, **kw)
    ok = (one.ravel() == 1) & (two.ravel() == 1)
    ok &= np.linalg.norm(back - xy, axis=1) < 0.45
    ok &= ((pts >= 6) & (pts < np.asarray(side.shape[::-1]) - 6)).all(axis=1)
    return pts, ok


def patches(im, points):
    coords = points[:, None, :] + OFFSETS[None, :, :]
    return cv.remap(im, coords, None, cv.INTER_LINEAR).astype("f")


def metrics(a, b, c):
    d = np.abs((b - 0.5 * (a + c)).mean(axis=1))
    return {
        "p95": round(float(np.percentile(d, 95)), 4),
        "over5_pct": round(float((d > 5).mean() * 100), 5),
        "mean": round(float(d.mean()), 5),
    }


def triple(a, b, c, xy):
    left, ok1 = match(b[0], a[0], xy)
    right, ok2 = match(b[0], c[0], xy)
    row = {"grid": len(xy), "matched": 0}
    ok = ok1 & ok2
    if not ok.any():
        return row
    positions = [z[ok] for z in (left, xy, right)]
    raw = [patches(im[0], p) for im, p in zip((a, b, c), positions, strict=True)]
    stable = np.abs(raw[0] - raw[2]).mean(axis=1) < 10
    if not stable.any():
        return row
    post = [
        patches(im[1], p[stable]) for im, p in zip((a, b, c), positions, strict=True)
    ]
    return {
        **row,
        "matched": int(stable.sum()),
        "raw": metrics(*(q[stable] for q in raw)),
        "post": metrics(*post),
    }


def summary(rows):
    good = [r for r in rows if r["matched"]]
    if not good:
        raise ValueError("no valid correspondences")
    return {
        "triples": len(rows),
        "valid_triples": len(good),
        "matched": sum(r["matched"] for r in rows),
        "grid": sum(r["grid"] for r in rows),
        "medians": {
            stage: {
                field: round(median(r[stage][field] for r in good), 5)
                for field in ("p95", "mean", "over5_pct")
            }
            for stage in ("raw", "post")
        },
        "worst_post_p95": max(good, key=lambda r: r["post"]["p95"]),
    }


def measure(source, post, output, setup, shot, start, end, records):
    shotname = shot["name"]
    receipt = post / f"{start}-{end}.json"
    proof = doc(receipt)
    assert proof["input"]["shot"] == shotname
    assert proof["input"]["range"] == [start, end]
    target = output / receipt.name
    sig = {
        "name": shotname,
        "first": start,
        "last": end,
        "spec_sha256": digest(source / "source.json"),
        "receipt_sha256": digest(receipt),
        "script_sha256": digest(Path(__file__)),
        "opencv": cv.__version__,
        "numpy": np.__version__,
    }
    sources = proof["input"]["source"]
    assert sources == [records[str(i)]["sha256"] for i in range(start, end + 1)]
    if target.exists():
        existing = doc(target)
        assert existing["inputs"] == sig
        assert [v["frame"] for v in existing["rows"]] == list(range(start + 1, end))
        assert existing["summary"] == summary(existing["rows"])
        return existing

    def read(path, expected):
        contents = path.read_bytes()
        if hashlib.sha256(contents).hexdigest() != expected:
            raise ValueError(f"unexpected image: {path}")
        im = cv.imdecode(np.frombuffer(contents, np.uint8), cv.IMREAD_COLOR)
        assert im is not None and im.shape == (setup["height"], setup["width"], 3)
        return cv.cvtColor(im, cv.COLOR_BGR2GRAY)

    xy = layout((setup["height"], setup["width"]))
    a = b = None
    rows = []
    for f, raw, item in zip(
        range(start, end + 1), sources, proof["frames"], strict=True
    ):
        assert item["frame"] == f
        name = f"{f}.png"
        c = read(source / name, raw), read(post / name, item["sha256"])
        if a is not None:
            rows.append({"frame": f - 1, **triple(a, b, c, xy)})
        a, b = b, c
    result = {"inputs": sig, "summary": summary(rows), "rows": rows}
    save(target, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("post", type=Path)
    parser.add_argument("output", type=Path, help="scratch folder for per-shot tracks")
    parser.add_argument("--shots", type=int, nargs="+")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--pilot", action="store_true", help="use source trial ranges")
    parser.add_argument(
        "--archive", action="store_true", help="also save full edit summary"
    )
    opts = parser.parse_args()
    cv.setNumThreads(opts.threads)
    info = doc(opts.source / "source.json")
    records = doc(opts.source / "frames.json")
    shots = list(edit())
    if not opts.output.resolve().is_relative_to(Path("scratch").resolve()):
        parser.error("write work files under scratch")
    opts.output.mkdir(exist_ok=True, parents=True)
    if opts.pilot:
        assert not opts.archive and not opts.shots
        assert opts.source.resolve().is_relative_to(Path("scratch").resolve())
        work = [
            (next(s for s in shots if s["first"] <= a < b <= s["last"]), a, b)
            for a, b in info["ranges"]
        ]
    else:
        assert info["ranges"] == [[FIRST, LAST]]
        numbers = opts.shots or range(1, len(shots) + 1)
        assert all(1 <= i <= len(shots) for i in numbers)
        work = [
            (s, s["first"], s["last"]) for i, s in enumerate(shots, 1) if i in numbers
        ]
    items = []
    rows = []
    for shot, a, b in work:
        result = measure(opts.source, opts.post, opts.output, info, shot, a, b, records)
        part = {**result["inputs"], **result["summary"]}
        print(shot["name"], part["matched"], part["grid"], part["medians"], flush=True)
        items.append(part)
        rows.extend(result["rows"])
    if opts.archive:
        assert len(items) == len(shots)
        assert len(rows) == TOTAL - 2 * len(shots)
        assert len(records) == TOTAL and info["revision"] == Path(info["scene"]).stem
        report = {
            "revision": info["revision"],
            "spec_sha256": digest(opts.source / "source.json"),
            "frames_sha256": digest(opts.source / "frames.json"),
            "method": METHOD,
            "wh": [info["width"], info["height"]],
            "shots": items,
            "summary": summary(rows),
        }
        dst = Path("data/metadata") / f"{info['revision']}-matched.json"
        assert not dst.exists() or doc(dst) == report
        save(dst, report)
        print(dst, report["summary"])


if __name__ == "__main__":
    main()
