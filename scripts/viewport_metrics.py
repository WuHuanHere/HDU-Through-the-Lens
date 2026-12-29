"""Local optical-flow readout for a *specific* F09 viewport study.

Compares consecutive frozen 24-sample viewports only. No registration
to a render and no claim about live performance or perceptual quality.
Input pixels remain unchanged. The rectangles are in the 1048x665 UI.
"""

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np


def analyse(a, b, zone):
    left, top, w, h = zone
    selection = np.zeros_like(a)
    selection[top : top + h, left : left + w] = 255
    pts = cv2.goodFeaturesToTrack(a, 1400, 0.022, 5, mask=selection, blockSize=5)
    assert len(pts) >= 8
    settings = dict(
        winSize=(17, 17),
        maxLevel=3,
        criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01),
    )
    moved, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, **settings)
    back, good, _ = cv2.calcOpticalFlowPyrLK(b, a, moved, None, **settings)
    retain = (
        (ok.ravel() > 0)
        & (good.ravel() > 0)
        & (np.linalg.norm((pts - back).reshape((-1, 2)), axis=1) < 0.2)
    )
    src = pts.reshape((-1, 2))[retain]
    dst = moved.reshape((-1, 2))[retain]

    def patches(im, at):
        return np.stack([cv2.getRectSubPix(im, (9, 9), tuple(p)) for p in at]).astype(float)

    delta = patches(a, src) - patches(b, dst)

    def stats(x):
        return np.round(np.quantile(x, [0.5, 0.9, 0.99]), 3).tolist()

    return dict(
        xywh=zone,
        points=len(pts),
        paired=len(src),
        motion_px=stats(np.linalg.norm(src - dst, axis=1)),
        patch_luma_change=stats(abs(delta.mean((1, 2)))),
        patch_pixel_delta=stats(abs(delta).mean((1, 2))),
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("revision")
    p.add_argument("--directory", type=Path)
    p.add_argument("--log", type=Path)
    opt = p.parse_args()
    v = opt.revision
    raw = opt.directory or (Path("renders") / v / "viewport")
    events = (opt.log or Path(f"scratch/{v}-viewport.log")).read_text(errors="replace")
    assert "Type: DLSS" in events and "RR-DONE" in events and "ENABLED GPU DLSS QUALITY" in events
    assert "standalone RR" in events
    paths = [raw / f"rr-{v}-explore-{i + 48654}-{i}.png" for i in (1, 2, 3)]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    imgs = [cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in paths]
    assert all(x.shape == (665, 1048) for x in imgs)
    assert len(set(hashes.values())) == 3
    zones = dict(plaque=(225, 179, 116, 106), brick=(70, 366, 445, 198), guard=(605, 228, 255, 165))
    results = [
        dict(frames=[a.name, b.name], **{k: analyse(x, y, q) for k, q in zones.items()})
        for a, b, x, y in zip(paths, paths[1:], imgs, imgs[1:])
    ]
    meta = dict(
        revision=v,
        study="F09 Sill, 48655–48657, Cycles preview, native DLSS Ray Reconstruction in Quality mode, 24 samples, Blender 5.3.1, Vulkan / OptiX, RTX 4060 Laptop",
        hashes=hashes,
        unit="p50, p90, p99 over matched corners with forward/back return error <0.2 px. 9×9 patches, 8-bit luma. Three settled views only. No claims about real-time playback, identity to reference or DLSS 5.",
        results=results,
    )
    Path(f"data/metadata/{v}-viewport.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    )
    for rec in results:
        print(
            rec["frames"],
            [(k, rec[k]["paired"], rec[k]["points"], rec[k]["patch_luma_change"]) for k in zones],
        )


if __name__ == "__main__":
    main()
