"""Measure pixel changes between consecutive Cycles frames after local feature tracking.
Read-only. Not a stabiliser, interpolator or optical-flow denoiser. Excludes tracks
that fail a forward/back check. Silhouette motion and disocclusion still contribute.
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def check(a, b):
    p, q = [cv2.imread(str(x), cv2.IMREAD_GRAYSCALE) for x in (a, b)]
    assert p.shape == q.shape
    points = cv2.goodFeaturesToTrack(p, 9000, 0.002, 13, blockSize=7)
    options = dict(
        winSize=(17, 17),
        maxLevel=4,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
    )
    y, status, _ = cv2.calcOpticalFlowPyrLK(p, q, points, None, **options)
    z, status2, _ = cv2.calcOpticalFlowPyrLK(q, p, y, None, **options)

    def ok(u):
        xy = u.reshape(-1, 2)
        return (xy > 9).all(axis=1) & (xy < np.array(p.shape[::-1]) - 9).all(axis=1)

    keep = (
        ok(points)
        & ok(y)
        & (status.ravel() == 1)
        & (status2.ravel() == 1)
        & (np.linalg.norm((z - points).reshape(-1, 2), axis=1) < 0.19)
    )
    u = points.reshape(-1, 2)[keep]
    v = y.reshape(-1, 2)[keep]

    def tiles(img, centres):
        return np.stack([cv2.getRectSubPix(img, (11, 11), tuple(c)) for c in centres]).astype(
            np.float32
        )

    pa, pb = tiles(p, u), tiles(q, v)

    def stats(s):
        return np.quantile(s, [0.5, 0.9, 0.99]).round(4).tolist()

    return dict(
        pair=[a.name, b.name],
        wh=list(p.shape[::-1]),
        candidates=len(points),
        kept=int(sum(keep)),
        motion_px=stats(np.linalg.norm(u - v, axis=1)),
        mean_abs_luma_change_255=stats(np.abs(pa.mean((1, 2)) - pb.mean((1, 2)))),
        mean_abs_pixel_change_255=stats(np.abs(pa - pb).mean((1, 2))),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("outfile", type=Path)
    parser.add_argument("frames", type=int, nargs="+")
    args = parser.parse_args()
    cv2.setNumThreads(3)
    stats = [
        check(args.directory / f"{n:05}.png", args.directory / f"{n + 1:05}.png") for n in args.frames
    ]
    note = dict(
        source=str(args.directory),
        basis="Median, p90 and p99 for retained 11x11 patches. Forward/back threshold 0.19 px. Strong gradients only. Per-patch average luma change and mean absolute pixel differences use grey values in 0..255. Not a proof of temporal stability over the entire frame or entire film.",
        results=stats,
    )
    args.outfile.write_text(json.dumps(note, indent=2) + "\n")
    for r in stats:
        print(r["pair"], r["kept"], r["mean_abs_luma_change_255"], r["mean_abs_pixel_change_255"])
