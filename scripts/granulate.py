"""Aggregate model for the entire surface of both running tracks. No photo or scan.

A periodic sheet of irregular, softly bevelled coloured rubber chips over
recessed binder. This stores reflectance, height and porosity, not RGB art.
"""

import hashlib
from io import BytesIO

import numpy as np
from PIL import Image
from scipy.ndimage import (
    distance_transform_edt,
    gaussian_filter,
    maximum_filter,
    minimum_filter,
)


def bake(kit):
    n = 2048
    span = 0.486
    r = np.random.default_rng(671868)
    # Nominal centre spacing 2.6 mm. Clip out small pores at weak bonds.
    seeds = np.zeros((n, n), np.int32)
    amount = 34712
    y, x = r.integers(0, n, (2, amount))
    seeds[y, x] = np.arange(1, amount + 1)
    padded = np.pad(seeds, 64, mode="wrap")
    iy, ix = distance_transform_edt(padded == 0, return_distances=False, return_indices=True)

    def noise(radius):
        vals = gaussian_filter(r.standard_normal((n, n), dtype="f"), radius, mode="wrap")
        return vals / max(float(vals.std()), 1e-8)

    axis = np.arange(64, n + 64, dtype="i")

    def wander():
        return np.rint(0.93 * noise(3.4) + 0.39 * noise(0.8)).astype("i")

    u = axis + wander()
    v = axis[:, None] + wander()
    sx, sy = ix[v, u], iy[v, u]
    ids = padded[sy, sx]
    edge = maximum_filter(ids, 3, mode="wrap") != minimum_filter(ids, 3, mode="wrap")
    margin = distance_transform_edt(np.pad(~edge, 16, mode="wrap"))[16:-16, 16:-16].astype("f")
    dx = axis - sx
    dy = axis[:, None] - sy
    ridge = (0.5 - 0.5 * np.cos(np.pi * np.clip((margin + 0.66) / 2.56, 0, 1))).astype("f")
    tilt = r.normal(0, 0.012, (2, amount + 1)).astype("f")
    slope = np.clip(tilt[0, ids] * dx + tilt[1, ids] * dy, -0.11, 0.11)
    depth = r.uniform(0.32, 0.89, size=amount + 1).astype("f")[ids]
    voids = np.clip(noise(1.64) - 1.8, 0, 1) * 0.81
    facet = r.beta(2.1, 2.51, size=amount + 1).astype("f")[ids]
    speckle = noise(0.58)
    height = 0.106 + ridge * (depth + slope) * 0.886 - voids * 0.29 + 0.038 * speckle
    value = 0.12 + ridge * (0.21 + 0.76 * facet) - voids * 0.15 + 0.036 * speckle
    rough = 0.67 + 0.24 * (1 - ridge) + 0.117 * (1 - facet) + 0.07 * speckle + 0.11 * voids
    pixels = np.stack(
        [gaussian_filter(a, s, mode="wrap") for a, s in [(value, 0.45), (height, 0.63), (rough, 0.61)]],
        axis=2,
    )
    pixels = np.rint(np.clip(pixels, 0, 1) * 255).astype("uint8")
    png = BytesIO()
    Image.fromarray(pixels).save(png, format="PNG", compress_level=3)
    kit.data["epdm"] = np.frombuffer(png.getvalue(), dtype="uint8")
    kit.info["epdm"] = dict(
        width=n,
        height=n,
        span_m=span,
        sha256=hashlib.sha256(png.getvalue()).hexdigest(),
        cells=int(np.count_nonzero(seeds)),
        channel_percentiles=np.percentile(pixels, [5, 50, 95], axis=(0, 1)).tolist(),
        basis="Inferred rubber granules. Nominal 2.6 mm spacing. Not a measured campus material.",
    )
    print("EPDM", kit.info["epdm"], flush=True)
