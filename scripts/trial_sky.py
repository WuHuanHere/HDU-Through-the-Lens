"""Review actual 3-frame Cycles pilots. No pilot output is allowed into the film.

Run with the separate post environment. Each triple is checked both before and
after the real filter. Neighbours, motion and acceptance masks are held fixed.
The registration resolution is stated in the report. Full-size edge statistics
are computed separately to check for inadvertent damage to small details.
"""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from campus_edit import edit
from stabilize_light import digest, filter_shot, plane
from temporal import compare, grid, luma, pair


def read(folder, number):
    im = cv.imread(str(folder / f"{number}.png"))
    if im is None:
        raise ValueError(f"{folder}/{number}.png")
    return im


def edges(a, b):
    """RMS Sobel magnitude on fixed, raw-image bands, using row halos."""
    x, y = luma(a), luma(b)
    quantity = np.zeros((2, 3), dtype="f8")
    for j in range(0, len(x), 128):
        start = max(j - 1, 0)
        end = min(j + 128, len(x))

        def magnitude(im, start=start, end=end, j=j):
            block = im[start : end + 1]
            q = (
                cv.Sobel(block, cv.CV_32F, 1, 0) ** 2
                + cv.Sobel(block, cv.CV_32F, 0, 1) ** 2
            )
            return q[j - start : end - start]

        g, h = magnitude(x), magnitude(y)
        for k, ok in enumerate((g >= 224**2, (g >= 70**2) & (g < 224**2))):
            quantity[k] += (ok.sum(), g[ok].sum(dtype="f8"), h[ok].sum(dtype="f8"))
    return {
        level: {
            "pixels": int(n),
            "rms_ratio": round(float((j / i) ** 0.5), 7) if i else None,
        }
        for level, (n, i, j) in zip(("strong", "middle"), quantity, strict=True)
    }


def probe(src, dst, shot, a, b, width):
    assert shot["first"] <= a < b <= shot["last"] and b - a == 2
    proof = filter_shot(src, dst, a, b, tag=shot["name"])
    sha = proof["input"]["source"]
    for i in (0, 2):
        assert proof["frames"][i]["sha256"] == sha[i]
    row = proof["frames"][1]
    raw, post = read(src, a + 1), read(dst, a + 1)
    middle, other = plane(raw, width), plane(post, width)
    left, right = (plane(read(src, i), width) for i in (a, b))
    xy, ab, bc = grid(middle), pair(left, middle), pair(middle, right)
    stats = [compare(left, y, right, ab, bc, xy) for y in (middle, other)]
    assert stats[0]["coverage"] == stats[1]["coverage"] > 0
    delta = cv.absdiff(raw, post)
    assert raw.shape == post.shape and delta.max() == row["max_change"] <= 7
    l = luma(raw)
    return {
        "shot": shot["name"],
        "centre": a + 1,
        "max_rgb_change": row["max_change"],
        "mean_rgb_change": row["mean_change"],
        "luma_percentiles_01_05_50_95_99": np.percentile(l, [1, 5, 50, 95, 99])
        .round(5)
        .tolist(),
        "black_below_6_fraction": round(float((l < 6).mean()), 6),
        "white_above_249_fraction": round(float((l > 249).mean()), 6),
        "edges": edges(raw, post),
        "before": stats[0],
        "after": stats[1],
        "analysis_px": list(middle.shape[::-1]),
        "receipt_sha256": digest(dst / f"{a}-{b}.json"),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--threads", type=int, default=3)
    opts = p.parse_args()
    cv.setNumThreads(opts.threads)
    src = opts.source
    assert src.resolve().is_relative_to(Path("scratch").resolve())
    dst = src.with_name(src.name + "-DIS1280")
    info = json.loads((src / "source.json").read_text())
    frames = json.loads((src / "frames.json").read_text())
    assert info["sha256"] == digest(info["scene"])
    assert all(digest(f"scripts/{k}.py") == v for k, v in info["scripts"].items())
    assert set(frames) == {str(i) for a, b in info["ranges"] for i in range(a, b + 1)}
    tests = []
    batches = {}
    for a, b in info["ranges"]:
        (shot,) = [s for s in edit() if s["first"] <= a <= s["last"]]
        seconds = []
        for i in range(a, b + 1):
            entry = frames[str(i)]
            assert digest(src / f"{i}.png") == entry["sha256"]
            seconds.append(entry["seconds"])
            batch = entry["batch"]
            batches[batch] = json.loads(
                (src / "batches" / batch / "status.json").read_text()
            )
        row = probe(src, dst, shot, a, b, opts.width)
        row.update(seconds=seconds, samples=entry["samples"])
        print(
            shot["name"], seconds, row["before"], row["after"], row["edges"], flush=True
        )
        tests.append(row)
    report = {
        "trial": {k: v for k, v in info.items() if k not in ("scripts", "shots")},
        "file_sha256": {
            key: digest(src / key) for key in ("source.json", "frames.json")
        },
        "batches": list(batches.values()),
        "evidence": tests,
        "notes": "Each comparison is a single triple. Filtered centre versus original using one fixed DIS flow and acceptance mask estimated from the original triple. Aligned 5x5 mean luma residuals in 8-bit levels, on the analysis grid only. Hot = percent >5 levels inside the mask. Sobel RMS ratio on native strong (>=224) and middle (70 to <224) edges. No reference truth. These pilot PNGs never enter the timeline.",
    }
    target = Path("data/metadata") / (info["revision"] + "-trial.json")
    assert not target.exists() or json.loads(target.read_text()) == report
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print("PILOT", target, digest(target))


if __name__ == "__main__":
    main()
