"""Optional local study. Evaluate plane-induced warps near hand-selected pixels.

No metric scale is inferred here. Use a registered ViewSet. Scores describe
local image agreement, not a probability or an independent accuracy estimate.
Images and pose files are not dependencies of the campus generator.
"""

from pathlib import Path

import numpy as np
from PIL import Image


def grayscale(clip, ids):
    root = Path("references/survey/study")
    result = {}
    for i in ids:
        with Image.open(root / f"{clip}_{i:04}.jpg") as im:
            result[i] = np.array(im.convert("L"))
    assert all(a.shape == (2160, 3840) for a in result.values())
    return result


def sample(im, uv):
    a, b = im.shape
    x, y = (uv.reshape(-1, 2) - 0.5).T
    i = np.clip(x.astype(np.int32), 0, b - 2)
    j = np.clip(y.astype(np.int32), 0, a - 2)
    dx = np.clip(x - i, 0, 1)
    dy = np.clip(y - j, 0, 1)
    values = (1 - dy) * ((1 - dx) * im[j, i] + dx * im[j, i + 1]) + dy * (
        (1 - dx) * im[j + 1, i] + dx * im[j + 1, i + 1]
    )
    return values.reshape(uv.shape[:-1])


def centered(im, v):
    a = sample(im, v)
    a -= a.mean(axis=-1, keepdims=True)
    s = np.sqrt((a * a).sum(axis=-1, keepdims=True))
    return a / np.maximum(1.0, s)


def support(q, images, ref, pick, height_range, plane=2, radius=12, step=0.068, keep=0.74):
    """Sweep depths at a point with a horizontal or vertical tangent plane.
    Reject extremely oblique views. Discard a fraction of the least matching
    views to limit occlusions. Record spread and a separated second optimum.
    """
    side = np.linspace(-radius, radius, 9)
    offsets = np.dstack(np.meshgrid(side, side)).reshape(-1, 2)
    patch = np.array(pick) + offsets
    width = images[ref].shape[1]
    origin, ray = q.ray(ref, pick, width)
    vec = np.array([q.ray(ref, p, width)[1] for p in patch])
    pivot = centered(images[ref], patch)
    z = np.arange(*height_range, step)
    points = origin + (z[:, None] - origin[2]) / ray[2] * ray
    assert min(abs(vec[:, plane])) > 0.015
    world = origin + (points[:, plane, None, None] - origin[plane]) * vec / vec[:, plane, None]
    scores = []
    ids = []
    for i, im in images.items():
        if i == ref or np.linalg.norm(q.pos[q.ids.index(i)] - origin) < 2.2:
            continue
        view = q.pos[q.ids.index(i)] - points[len(points) // 2]
        if (view[plane] / np.linalg.norm(view)) * np.sign(ray[plane]) > -0.077:
            continue
        uv = q.project(i, world, width)
        inside = (uv[..., 0] > 0) & (uv[..., 0] < width) & (uv[..., 1] > 0) & (uv[..., 1] < im.shape[0])
        if not inside.all(axis=-1).any():
            continue
        score = np.sum(pivot * centered(im, uv), axis=-1)
        scores.append(np.where(inside.all(axis=-1), score, -1.0))
        ids.append(i)
    scores = np.array(scores)
    k = max(4, int(len(scores) * keep + 0.5))
    if len(scores) < k:
        raise ValueError("insufficient visible views")
    mean = np.mean(np.sort(scores, axis=0)[-k:], axis=0)
    peak = mean.argmax()
    other = abs(z - z[peak]) > 0.775
    best = mean[peak]
    idx = np.argsort(scores[:, peak])[-k:]
    spread = z[np.flatnonzero(mean >= best - 0.045)[[0, -1]]]
    return dict(
        estimate=points[peak].round(3).tolist(),
        score=round(float(best), 3),
        separation=round(float(best - max(mean[other])), 3),
        interval=spread.round(3).tolist(),
        supported=sum(bool(s > 0.6) for s in scores[:, peak]),
        views=len(scores),
        selected=sorted(int(ids[i]) for i in idx),
    )
