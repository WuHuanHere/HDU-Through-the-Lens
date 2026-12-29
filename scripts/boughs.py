"""Curved scaffold limbs and lateral shoots for the trees on Xuelin Street.

Replace two straight, independently capped sections with a single tapered
sweep. Child branches sample the very same polyline. Their final surface
rings are also the supports for the winter deposits, after cambium.fit.
"""

from math import pi
import numpy as np


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-8)


class Crown:
    def __init__(self, b, kind, variant):
        from cambium import SPECIES

        self.b = b
        self.bark = SPECIES[kind]
        self.rng = np.random.default_rng(19531 + sum(map(ord, kind)) + variant * 365)
        if not hasattr(b.kit, "boughs"):
            b.kit.boughs = {}
        self.refs = b.kit.boughs[b.item[1]] = []

    def sweep(self, p, knee, end, widths, large=False):
        parts, n = (6, 11) if large else (3, 7)
        rng, b = self.rng, self.b
        p, q, r = np.asarray([p, knee, end], float)
        # C1 through the elbow with two small bends (tropism, self-weight).
        t = np.linspace(0, 2, 2 * parts + 1)
        ca = 0.5 * (2.0 - t) * (1.0 - t)
        cb = t * (2.0 - t)
        cc = 1.0 - ca - cb
        path = ca[:, None] * p + cb[:, None] * q + cc[:, None] * r
        forward = unit(r - p)
        cross = unit(np.array([-forward[1], forward[0], 0.0]))
        rise = np.cross(forward, cross)
        phi = rng.uniform(-pi, pi)
        bow = (
            np.sin(t * pi) * rng.uniform(0.015, 0.06)
            + np.sin(2 * pi * t + phi) * np.sin(0.5 * pi * t) * 0.014
        )
        bend = np.sin(1.5 * pi * t) * rng.uniform(-0.042, 0.001) + np.sin(t * pi * 2) * 0.013
        scale = min(1.6, np.linalg.norm(r - p))
        path += scale * (bow[:, None] * cross + bend[:, None] * rise)
        radius = np.interp(t, (0.0, 1.0, 2.0), widths)
        radius *= 1.0 + 0.37 * np.exp(-t * 6) + 0.072 * np.sin(t * 6 + phi) + 0.033 * np.sin(t * 11.28)
        axis = unit(np.gradient(path, axis=0))
        v = unit(np.cross(axis, cross))
        u = unit(np.cross(v, axis))
        spin = rng.uniform(0.0, pi) + np.arange(n) * 2 * pi / n
        turns = spin[None, :] + t[:, None] * 0.227
        shape = (
            1.0
            + 0.073 * np.cos(3.0 * turns + t[:, None])
            + 0.029 * np.sin(5.0 * turns - t[:, None] * 1.71)
        )
        normal = u[:, None] * np.cos(turns)[:, :, None] + v[:, None] * np.sin(turns)[:, :, None]
        rings = path[:, None] + (radius[:, None] * shape)[:, :, None] * normal
        start = len(b.v)
        b.v.extend(rings.reshape(-1, 3))
        finish = len(b.v) - n
        material = self.bark if large else "bark"
        b.face(range(start + n - 1, start - 1, -1), material)
        b.face(range(finish, finish + n), material)
        for base in range(start, finish, n):
            for j in range(n):
                a = base + j
                c = base + (j + 1) % n
                b.face((a, c, c + n, a + n), material)
        self.refs.append((large, start, n, len(t)))

        def anchor(position):
            k = parts + min(1.0, max(0.0, position)) * parts
            j = min(int(k), len(t) - 2)
            return tuple(path[j] + (k - j) * (path[j + 1] - path[j]))

        return anchor


def after_warp(kit, name, verts, delta):
    """Read actual ring centres and radii after final crown deformation."""
    if not hasattr(kit, "limbs"):
        kit.limbs = {}
    out = kit.limbs[name] = []
    for large, start, n, count in kit.boughs[name]:
        a = start + delta
        rings = verts[a : a + count * n].astype(float).reshape(count, n, 3)
        path = rings.mean(axis=1)
        width = np.linalg.norm(rings - path[:, None], axis=-1).mean(axis=1)
        assert np.all((width > 0.003) & (width < 0.195))
        out.append((large, path, width))
