"""Did temporal stabilization preserve native edges? No conversions on disk.

After compare_light, verify every PNG pair and measure the gradient response
at the same selected edges. File contents, never rescaled proxies. This
cannot establish texture fidelity to the real world or detect all ghosting.
"""

import argparse
import hashlib
import math
from pathlib import Path

import cv2 as cv
import numpy as np
from campus_edit import TOTAL, edit
from compare_light import digest, doc, save

METHOD = (
    "Check raw and filtered PNGs by SHA-256. Byte-identical cut endpoints. "
    "For each interior frame, bytewise channel deltas and 3x3 unnormalized "
    "OpenCV Sobel on COLOR_BGR2GRAY 8-bit luminance. Select raw gradient "
    "magnitude >=224 (strong), [70,224) (medium). Use precisely those pixels "
    "in the output. Ratio of pooled RMS gradient magnitudes after/before, "
    "and minimum frame ratio with at least 1000 pixels. Measures preservation "
    "of local contrast, not perceived sharpness or physical correctness."
)


def image(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"unexpected frame content: {path}")
    im = cv.imdecode(np.frombuffer(raw, "u1"), cv.IMREAD_UNCHANGED)
    assert im is not None and im.dtype == np.uint8 and im.ndim == 3 and im.shape[2] == 3
    return im


def power(im):
    y = cv.cvtColor(im, cv.COLOR_BGR2GRAY)
    dx = cv.Sobel(y, cv.CV_32F, 1, 0, ksize=3)
    dy = cv.Sobel(y, cv.CV_32F, 0, 1, ksize=3)
    cv.multiply(dx, dx, dst=dx)
    cv.multiply(dy, dy, dst=dy)
    return cv.add(dx, dy, dst=dx)


def measure(before, after):
    assert before.shape == after.shape
    delta = cv.absdiff(before, after)
    stats = {
        "mean_change": round(int(delta.sum()) / delta.size, 6),
        "max_change": int(delta.max()),
    }
    del delta
    a, b = power(before), power(after)
    for key, low, high in [
        ("strong", 224**2, 2 * 1020**2),
        ("medium", 70**2, 224**2 - 1),
    ]:
        mask = cv.inRange(a, low, high)
        count = cv.countNonZero(mask)
        # All squared coefficients are integers in the exact Float32 range.
        stats[key] = [
            count,
            round(cv.mean(a, mask)[0] * count),
            round(cv.mean(b, mask)[0] * count),
        ]
    return stats


def report(rows):
    assert rows
    out = {
        "interior_frames": len(rows),
        "mean_abs_change": round(sum(r["mean_change"] for r in rows) / len(rows), 6),
        "max_abs_change": max(r["max_change"] for r in rows),
    }
    for key in ("strong", "medium"):
        count, a, b = map(sum, zip(*(r[key] for r in rows), strict=True))
        ratios = [
            (round(math.sqrt(r[key][2] / r[key][1]), 7), r["frame"])
            for r in rows
            if r[key][0] >= 1000
        ]
        out[key] = {
            "pixels": count,
            "pooled": round(math.sqrt(b / a), 7) if a else None,
            "eligible": len(ratios),
            "minimum": list(min(ratios)) if ratios else None,
        }
    return out


def check(shot, raw, post, out, source, frames):
    start, stop = shot["first"], shot["last"]
    receipt = post / f"{start}-{stop}.json"
    proof = doc(receipt)
    indices = range(start, stop + 1)
    assert proof["input"]["range"] == [start, stop]
    assert proof["input"]["source"] == [frames[str(i)]["sha256"] for i in indices]
    assert proof["input"]["shot"] == shot["name"]
    for i in (start, stop):
        f = f"{i}.png"
        assert digest(raw / f) == digest(post / f) == frames[str(i)]["sha256"]
    key = {
        "name": shot["name"],
        "first": start,
        "last": stop,
        "receipt_sha256": digest(receipt),
        "spec_sha256": digest(raw / "source.json"),
        "script_sha256": digest(Path(__file__)),
        "opencv": cv.__version__,
        "numpy": np.__version__,
    }
    target = out / receipt.name
    if target.exists():
        cached = doc(target)
        assert cached["inputs"] == key
        assert [r["frame"] for r in cached["rows"]] == list(indices)[1:-1]
        assert cached["summary"] == report(cached["rows"])
        return cached
    rows = []
    for i, record in zip(indices, proof["frames"], strict=True):
        assert record["frame"] == i
        expected = frames[str(i)]["sha256"]
        if i in (start, stop):
            assert record["sha256"] == expected
            continue
        a = image(raw / f"{i}.png", expected)
        b = image(post / f"{i}.png", record["sha256"])
        assert a.shape == b.shape == (source["height"], source["width"], 3)
        r = measure(a, b)
        assert r["max_change"] == record["max_change"] <= 7, i
        assert abs(r["mean_change"] - record["mean_change"]) < 1.1e-6, i
        rows.append({"frame": i, **r})
        del a, b
    result = {"inputs": key, "summary": report(rows), "rows": rows}
    save(target, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("post", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--shots", nargs="+", type=int)
    parser.add_argument("--archive", action="store_true")
    opts = parser.parse_args()
    cv.setNumThreads(2)
    assert not (opts.shots and opts.archive)
    assert opts.output.resolve().is_relative_to(Path("scratch").resolve())
    opts.output.mkdir(exist_ok=True, parents=True)
    source = doc(opts.raw / "source.json")
    records = doc(opts.raw / "frames.json")
    shots = list(edit())
    indices = opts.shots or range(1, len(shots) + 1)
    assert all(1 <= i <= len(shots) for i in indices) and len(indices) == len(
        set(indices)
    )
    parts, rows = [], []
    for i in indices:
        r = check(shots[i - 1], opts.raw, opts.post, opts.output, source, records)
        item = {**r["inputs"], **r["summary"]}
        parts.append(item)
        rows.extend(r["rows"])
        print(
            item["name"],
            item["strong"]["pooled"],
            item["medium"]["pooled"],
            item["max_abs_change"],
            flush=True,
        )
    if opts.archive:
        assert len(records) == TOTAL and len(rows) == TOTAL - 2 * len(shots)
        assert source["revision"] == Path(source["scene"]).stem
        data = {
            "revision": source["revision"],
            "method": METHOD,
            "frames_sha256": digest(opts.raw / "frames.json"),
            "wh": [source["width"], source["height"]],
            "shots": parts,
            "summary": report(rows),
        }
        target = Path("data/metadata") / (source["revision"] + "-detail.json")
        assert not target.exists() or doc(target) == data
        save(target, data)
        print(target, data["summary"])


if __name__ == "__main__":
    main()
