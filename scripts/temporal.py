"""Measure and optionally attenuate isolated changes using two real, warped neighbours.

Operate inside cuts only. The target time and every pixel come from Cycles.
Bidirectional consistency, local motion edges, colour disagreement and genuine
motion all reduce the influence of nearby frames. No frame synthesis or retiming.
Use a separate environment with OpenCV and numpy, outside Blender.
"""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np

cv.setNumThreads(4)


def luma(im):
    return cv.cvtColor(im, cv.COLOR_BGR2GRAY) if im.ndim == 3 else im


def flow(a, b):
    dis = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    dis.setFinestScale(0)
    return dis.calc(a, b, None)


def grid(a):
    v, u = np.indices(a.shape[:2], dtype="f")
    return np.dstack([u, v])


def warp(img, uv):
    return cv.remap(img, uv, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT101)


def pair(a, b):
    return flow(a, b), flow(b, a)


def align(xy, im, forward, back):
    uv = xy + forward
    error = forward + warp(back, uv)
    h, w = xy.shape[:2]
    valid = (uv[:, :, 0] >= 2) & (uv[:, :, 0] < w - 2) & (uv[:, :, 1] >= 2) & (uv[:, :, 1] < h - 2)
    valid &= (error[:, :, 0] ** 2 + error[:, :, 1] ** 2) < 0.8**2
    return warp(im, uv), valid


def compare(left, centre, right, ab, bc, xy):
    prev, ok = align(xy, left, ab[1], ab[0])
    nex, ok2 = align(xy, right, bc[0], bc[1])
    valid = ok & ok2
    a, b, c = (luma(v).astype("f") for v in (prev, centre, nex))
    # Inspect patches where neighbours agree. A sudden excursion that returns
    # is different from steady motion or a progressive change of illumination.
    light = cv.blur(b - (a + c) * 0.5, (5, 5))
    stable = valid & (cv.blur(np.abs(a - c), (5, 5)) < 8)
    count = int(np.count_nonzero(stable))
    delta = np.abs(light[stable])
    if not count:
        return dict(coverage=0, p95=None, hot=None, signed=None)
    return dict(
        coverage=round(count / b.size, 5),
        p95=round(float(np.percentile(delta, 95)), 3),
        hot=round(100 * float(np.mean(delta > 5)), 5),
        signed=round(float(light[stable].mean()), 4),
    )


def read_clip(movie, width):
    cap = cv.VideoCapture(str(movie))
    if not cap.isOpened():
        raise ValueError(movie)
    try:
        while True:
            ok, im = cap.read()
            if not ok:
                return
            if width and im.shape[1] != width:
                im = cv.resize(
                    im, (width, round(width * im.shape[0] / im.shape[1])), interpolation=cv.INTER_AREA
                )
            yield luma(im)
    finally:
        cap.release()


def measure(stream, shots, output, source, trim=(0, 0)):
    report = []
    total = 0
    for idx, (name, length) in enumerate(shots):
        rows = []
        times = []
        a = b = ab = None
        for k in range(length):
            c = next(stream)
            total += 1
            if (idx == 0 and k < trim[0]) or (idx == len(shots) - 1 and k >= length - trim[1]):
                continue
            times.append(float(c.mean()))
            if b is None:
                b = c
                xy = grid(b)
                continue
            bc = pair(b, c)
            if a is not None:
                rows.append(dict(frame=total - 1, **compare(a, b, c, ab, bc, xy)))
            a, b, ab = b, c, bc
        usable = [r for r in rows if r["p95"] is not None]
        if not usable:
            raise ValueError("Insufficient consecutive coverage " + name)
        stats = {
            key: round(float(np.median([r[key] for r in usable])), 5)
            for key in ("coverage", "p95", "hot")
        }
        worst = max(usable, key=lambda r: r["hot"])
        item = dict(
            name=name,
            frames=length,
            triples=len(rows),
            median=stats,
            worst=worst,
            luma_extrema=[round(min(times), 2), round(max(times), 2)],
            max_abs_mean_d2=round(float(np.abs(np.diff(times, n=2)).max()), 4),
        )
        print(name, stats, "peak", worst["frame"], worst["hot"], flush=True)
        report.append(item)
    assert next(stream, None) is None
    data = dict(
        source=source,
        frames=total,
        wh=list(c.shape[::-1]),
        trim_frames=trim,
        method="Same-shot triples only. DIS forward/back residual <0.8 px and 5x5 previous/next mean abs difference <8 levels. p95 of absolute signed 5x5 centre residual in 0..255. hot is percent above 5 levels within accepted region. Silhouette and resampling errors may remain. Not a measure of other regions.",
        shots=report,
    )
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("movie", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--edit", choices=["65", "fpv", "sky"], required=True)
    args = parser.parse_args()
    if args.edit == "65":
        from feature import edit
    elif args.edit == "sky":
        from campus_edit import edit
    else:
        from flight_edit import edit
    measure(
        read_clip(args.movie, args.width),
        [(r["name"], r["last"] - r["first"] + 1) for r in edit()],
        args.output,
        str(args.movie),
        (0, 0) if args.edit == "sky" else (12, 24),
    )
