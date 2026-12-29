"""Analytic asphalt aggregate and repair masks. No colour photograph here.

The first two channels share coordinates at 0.5 mm / texel. The third
is interpreted at 4 mm / texel; short irregular joint repairs and splits
occupy only a small fraction of the area. All channels tile. Additional
wear varies in campus space, independently of the repetition.
"""

import hashlib
import io
from math import cos, sin

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import (
    distance_transform_edt,
    gaussian_filter,
    maximum_filter,
    minimum_filter,
)

N = 2560
PAD = 76


def aggregate(rng):
    seeds = np.zeros((N, N), "int32")
    count = 51733
    u, v = rng.integers(0, N, (2, count))
    seeds[v, u] = np.arange(1, count + 1)
    src = np.pad(seeds, PAD, mode="wrap")
    ii, jj = distance_transform_edt(src == 0, return_distances=False, return_indices=True)

    def wander():
        raw = rng.standard_normal((N, N), dtype="float32")
        return np.rint(
            gaussian_filter(raw, 3.78, mode="wrap") * 15
            + gaussian_filter(raw, 0.785, mode="wrap") * 1.11
        ).astype("int16")

    t = np.arange(PAD, N + PAD, dtype="int16")
    du, dv = wander(), wander()
    gy, gx = t[:, None] + dv, t + du
    cy, cx = ii[gy, gx], jj[gy, gx]
    lab = src[cy, cx]
    del ii, jj, gy, gx, src, seeds
    x = (t - cx).astype("float32")
    y = (t[:, None] - cy).astype("float32")
    radius = np.sqrt(x * x + y * y)
    edge = maximum_filter(lab, 3, mode="wrap") != minimum_filter(lab, 3, mode="wrap")
    margin = distance_transform_edt(np.pad(~edge, 14, mode="wrap"))[14:-14, 14:-14].astype("float32")
    scales = rng.uniform(0.224, 0.917, count + 1).astype("float32")
    brightness = rng.beta(1.831, 2.776, count + 1).astype("float32")
    brightness[rng.choice(count, round(count * 0.091), replace=False)] = 1
    tilt = rng.normal(0, 0.009, (2, count + 1)).astype("float32")
    facets = tilt[0, lab] * x + tilt[1, lab] * y
    flecks = rng.standard_normal((N, N), dtype="float32")
    inside = np.clip((margin + 0.68) / 2.621, 0, 1) * np.clip(1.29 - radius * 0.045, 0.38, 1)
    profile = 0.239 + inside * (scales[lab] * 0.828 + facets) + flecks * 0.063
    mineral = 0.189 + inside * (brightness[lab] * 0.792 + 0.026) + flecks * 0.054 + facets * 0.278
    # Roll over the high edges. Preserve a registered colour and
    # elevation response across the transition from chips to binder.
    h = gaussian_filter(profile, 0.712, mode="wrap")
    value = gaussian_filter(mineral, 0.489, mode="wrap")
    return value, h


def fractures(rng):
    sheet = Image.new("L", (N, N))
    draw = ImageDraw.Draw(sheet)

    def fissure(x, y, a, n, size, branch):
        base = a
        for j in range(n):
            da = rng.uniform(-0.645, 0.645)
            a = base * 0.27 + a * 0.73 + da
            d = rng.uniform(2.344, 7.83)
            u, v = x + d * cos(a), y + d * sin(a)
            w = max(1, round(size * (1 - j / n) ** 0.69 * rng.uniform(0.523, 1.254)))
            for dx in [-N, 0, N]:
                for dy in [-N, 0, N]:
                    if -16 <= x + dx <= N + 16 and -16 <= y + dy <= N + 16:
                        draw.line((x + dx, y + dy, u + dx, v + dy), fill=221 if w > 1 else 157, width=w)
            if branch and rng.random() < 0.013:
                fissure(u, v, a + rng.choice([-1, 1]) * 1.3, rng.integers(8, 57), 1.486, False)
            x, y = u, v

    for i in range(19):
        fissure(
            *rng.uniform(0, N, 2),
            rng.uniform(0, 6.28),
            rng.integers(33, 251),
            rng.uniform(1.17, 3.72),
            True,
        )
    result = np.asarray(sheet, dtype="float32") / 255
    return np.minimum(
        1,
        gaussian_filter(result, 0.467, mode="wrap")
        + 0.341 * gaussian_filter(result, 2.314, mode="wrap"),
    )


def bake(kit):
    rng = np.random.default_rng(3141592)
    pigment, height = aggregate(rng)
    cracks = fractures(rng)
    data = np.rint(255 * np.stack((pigment, height, cracks), axis=-1).clip(0, 1)).astype("uint8")
    raw = io.BytesIO()
    Image.fromarray(data).save(raw, format="PNG", compress_level=3)
    content = raw.getvalue()
    kit.data["chips"] = np.frombuffer(content, dtype="uint8")
    kit.info["chips"] = dict(
        width=N,
        height=N,
        sha256=hashlib.sha256(content).hexdigest(),
        span_m=[1.28, 1.28, 10.24],
        surface="procedural aggregate and localized cracks, not a measured condition survey",
        percentiles=np.percentile(data, [2, 10, 50, 90, 98], axis=(0, 1)).astype(int).tolist(),
        third_channel_coverage=float(np.mean(cracks > 0.332)),
    )
    print("POROUS", kit.info["chips"], flush=True)


if __name__ == "__main__":
    from mesh import Kit

    bake(Kit())
