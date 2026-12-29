"""Conservative three-frame filtering of rendered PNGs, never across an edit.

Use the OpenCV environment outside Blender. All frames and timing are original.
Estimate bidirectional optical flow at reduced resolution, then sample the colour
at full resolution. Compute only from the original frames. First/last frames in
every shot, occlusions, disagreements and hard edges keep the centre pixel.
Output in a new directory. A valid receipt allows interrupted shots to resume.
"""

import argparse
import json
import time
from hashlib import sha256
from pathlib import Path

import cv2 as cv
import numpy as np
from temporal import grid, luma, pair, warp

HERE = Path(__file__).parent


def digest(path):
    with open(path, "rb") as f:
        h = sha256()
        while b := f.read(1024 * 1024):
            h.update(b)
    return h.hexdigest()


def plane(im, limit):
    mono = luma(im)
    h, w = mono.shape
    if w <= limit:
        return mono
    return cv.resize(mono, (limit, round(h * limit / w)), interpolation=cv.INTER_AREA)


def ramp(x, a, b):
    # Cubic shoulder with zero slope at the two cutoffs.
    y = np.clip((b - x) / (b - a), 0, 1)
    return y * y * (3 - 2 * y)


def confidence(forward, back, mapping, dims):
    uv = mapping + forward
    h, w = mapping.shape[:2]
    error = forward + warp(back, uv)
    cycle = cv.magnitude(*cv.split(error))
    x, y = cv.split(uv)
    ok = (x >= 2) & (x <= w - 3) & (y >= 2) & (y <= h - 3)
    # Reject different motions within the same support, notably foreground
    # against distant architecture and near the edges of an emerging figure.
    d = forward - cv.blur(forward, (5, 5))
    grad = cv.magnitude(*cv.split(d))
    weight = ok * ramp(cycle, 0.22, 1.15) * ramp(grad, 0.32, 1.9)
    weight = cv.erode(weight, np.ones((3, 3), "u1"))
    if dims != (w, h):
        weight = cv.resize(weight, dims)
    return weight


def sample(im, forward, xy):
    h, w = xy.shape[:2]
    fh, fw = forward.shape[:2]
    if (w, h) == (fw, fh):
        return warp(im, xy + forward)
    uv = cv.resize(forward, (w, h))
    uv[:, :, 0] *= w / fw
    uv[:, :, 1] *= h / fh
    uv += xy
    return warp(im, uv)


def correction_strip(l, b, r, wt, strength):
    # Both independent observations should agree in colour and in context.
    delta = cv.absdiff(l, r)
    disagree = np.maximum.reduce(cv.split(delta)).astype("f")
    wt *= ramp(disagree, 6, 22) * ramp(cv.blur(disagree, (5, 5)), 5, 16)
    residual = cv.addWeighted(l, 0.5, r, 0.5, 0, dtype=cv.CV_32F)
    residual -= b
    peak = np.maximum.reduce(cv.split(np.abs(residual)))
    wt *= ramp(peak, 11, 28) * ramp(cv.blur(peak, (3, 3)), 9, 21)
    # Keep fine edges and highlights (inscriptions, ripples, snow, leaves).
    contrast = cv.morphologyEx(luma(b), cv.MORPH_GRADIENT, np.ones((3, 3), "u1"))
    wt *= ramp(contrast.astype("f"), 12, 60)
    wt *= strength
    return np.rint(np.clip(residual, -12, 12) * wt[:, :, None]).astype("i2")


def clean(a, b, c, ab, bc, xy, mapping, strength):
    dims = b.shape[1::-1]
    wt = confidence(ab[1], ab[0], mapping, dims)
    np.minimum(wt, confidence(bc[0], bc[1], mapping, dims), out=wt)
    left = sample(a, ab[1], xy)
    right = sample(c, bc[0], xy)
    # Motion is sampled over the full image. Limit the larger floating-point
    # colour buffers to strips. Read a two-row halo for the 5x5 box filter,
    # write only disjoint interiors, never feed corrected pixels back.
    out = np.empty_like(b)
    total_weight = 0.0
    max_change = total_change = 0
    height = len(b)
    for start in range(0, height, 96):
        stop = min(start + 96, height)
        lo = max(start - 2, 0)
        rows = slice(lo, min(stop + 2, height))
        core = slice(start - lo, stop - lo)
        weights = wt[rows].copy()
        correction = correction_strip(
            left[rows], b[rows], right[rows], weights, strength
        )[core]
        out[start:stop] = b[start:stop] + correction
        total_weight += float(weights[core].sum(dtype=np.float64))
        diff = np.abs(correction)
        total_change += int(diff.sum())
        max_change = max(max_change, int(diff.max()))
    return out, {
        "mean_weight": round(total_weight / wt.size, 6),
        "mean_change": round(total_change / b.size, 6),
        "max_change": max_change,
    }


def filter_shot(source, dest, first, last, strength=0.59, limit=1280, tag=None):
    if not (0 <= strength <= 0.66 and last > first and limit >= 320):
        raise ValueError("strength, frame range or flow width")
    src, dst = Path(source), Path(dest)
    if src.resolve() == dst.resolve():
        raise ValueError("source frames must remain untouched")
    dst.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    ins = [src / f"{i:05d}.png" for i in range(first, last + 1)]
    spec = {
        "shot": tag,
        "range": [first, last],
        "strength": strength,
        "flow_width": limit,
        "opencv": cv.__version__,
        "numpy": np.__version__,
        "code": [digest(p) for p in (Path(__file__), HERE / "temporal.py")],
        "source": [digest(p) for p in ins],
    }
    receipt = dst / f"{first}-{last}.json"
    if receipt.exists():
        done = json.loads(receipt.read_text())
        if done["input"] != spec:
            raise ValueError(f"Refusing mixed recipes or frame sources in {receipt}")
        if len(done["frames"]) == len(ins) and all(
            (dst / p.name).is_file() and digest(dst / p.name) == row["sha256"]
            for row, p in zip(done["frames"], ins)
        ):
            print("verified", first, last, flush=True)
            return done
    records = []

    def put(i, img, stats=None):
        path = dst / f"{i:05d}.png"
        tmp = path.with_suffix(".tmp.png")
        if stats is None:
            tmp.write_bytes((src / path.name).read_bytes())
        else:
            if not cv.imwrite(str(tmp), img, [cv.IMWRITE_PNG_COMPRESSION, 1]):
                raise OSError(tmp)
        tmp.replace(path)
        records.append({"frame": i, "sha256": digest(path), **(stats or {})})

    a = b = mono = ab = None
    for i, path in enumerate(ins, first):
        c = cv.imread(str(path), cv.IMREAD_UNCHANGED)
        if c is None or c.dtype != np.uint8 or c.ndim != 3 or c.shape[2] != 3:
            raise ValueError(path)
        small = plane(c, limit)
        if b is None:
            xy, mapping = grid(c), grid(small)
            put(i, c)
            b, mono = c, small
            continue
        if c.shape != b.shape:
            raise ValueError(f"inconsistent frame dimensions at {i}")
        bc = pair(mono, small)
        if a is not None:
            out, stats = clean(a, b, c, ab, bc, xy, mapping, strength)
            put(i - 1, out, stats)
        a, b, mono, ab = b, c, small, bc
    put(last, b)
    seconds = round(time.monotonic() - start, 3)
    doc = {"input": spec, "frames": records, "seconds": seconds}
    tmp = receipt.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    tmp.replace(receipt)
    print("stabilized", first, last, seconds, "sec", flush=True)
    return doc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument(
        "--shots", nargs="+", type=int, help="1-based shot numbers from campus_edit"
    )
    p.add_argument("--flow-width", default=1280, type=int)
    p.add_argument("--strength", default=0.59, type=float)
    p.add_argument("--threads", type=int, default=4)
    args = p.parse_args()
    from campus_edit import edit

    cv.setNumThreads(args.threads)
    shots = list(edit())
    numbers = args.shots or list(range(1, len(shots) + 1))
    assert all(1 <= n <= len(shots) for n in numbers)
    for n in numbers:
        s = shots[n - 1]
        filter_shot(
            args.source,
            args.dest,
            s["first"],
            s["last"],
            args.strength,
            args.flow_width,
            s["name"],
        )


if __name__ == "__main__":
    main()
