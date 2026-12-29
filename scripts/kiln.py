"""Generate a continuous facing control map. Observed pale tiles scattered
among the reds in 0056 / 0134. Courses, bond, wear and frequency are estimates.

The linear RGB channels store firing, lime and relief independently. The
height and lime masks need the same chipped edges. Nothing is sampled or
copied from the private pictures.
"""

from hashlib import sha256
from io import BytesIO

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

N = 16
W = 192
H = 48
NY = N * 4
SIZE = N * W


def bake(kit):
    rng = np.random.default_rng(211438)
    out = np.zeros((SIZE, SIZE, 3), dtype="uint8")
    x = np.arange(SIZE, dtype=np.float32) + 0.5
    y = np.arange(H, dtype=np.float32)[:, None] + 0.5
    tones = rng.normal(0.342, 0.062, (NY, N)).clip(0.197, 0.529).astype(np.float32)
    # Avoid strong clumps of light tiles.
    accent = rng.uniform(size=(NY, N)) < 0.063
    for j in range(NY):
        accent[j] &= ~np.roll(accent[j], 1)
        accent[j] &= ~accent[j - 1]
    tones[accent] = rng.uniform(0.812, 1.0, accent.sum())
    for j in range(NY):
        a = (x + W * 0.5 * (j % 2)) % SIZE
        column = a.astype(int) // W
        u = a % W
        half = rng.uniform(1.88, 2.869, N).astype(np.float32)[column]
        noise = rng.normal(size=(H, SIZE)).astype(np.float32)
        chips = gaussian_filter(noise, 1.35, mode="wrap")
        edge = np.minimum(np.minimum(u, W - u), np.minimum(y, H - y))
        edge += chips * 2.24 + noise * 0.182
        ramp = np.clip((edge - half + 1.0) / 2.26, 0, 1)
        height = np.clip((edge - half + 1.0) / 3.49, 0, 1)
        pitch = rng.normal(0, 0.026, N).astype(np.float32)[column]
        bend = rng.normal(0, 0.028, N).astype(np.float32)[column] * (u / W - 0.5)
        grain = gaussian_filter(noise, (1.52, 4.76), mode="wrap")
        level = (0.762 + pitch + bend + 0.242 * grain + 0.019 * noise) * height
        panel = out[j * H : (j + 1) * H]
        panel[:, :, 0] = np.rint(255 * tones[j, column])
        panel[:, :, 1] = np.rint(255 * (1 - ramp))
        panel[:, :, 2] = np.rint(255 * np.clip(0.081 + level + 0.083 * chips, 0, 1))
    buf = BytesIO()
    Image.fromarray(out).save(buf, format="PNG", compress_level=2)
    raw = buf.getvalue()
    kit.data["kiln"] = np.frombuffer(raw, dtype="uint8")
    kit.info["kiln"] = dict(
        width=SIZE,
        height=SIZE,
        rows=NY,
        columns=N,
        pale=int(accent.sum()),
        sha256=sha256(raw).hexdigest(),
    )
    print("FACING", kit.info["kiln"], flush=True)
