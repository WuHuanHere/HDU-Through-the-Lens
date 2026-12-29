"""Woven field on the May Fourth lawn, with a common triangulation for both
colours. A repeatable small gust, with length integrated from the hoist out
to the fly instead of sliding a planar image over the support.
"""

from math import atan2, cos, pi, sin, tau

import numpy as np
import shapely as g
from shapely.geometry.polygon import orient

X, Y = 230.863, 481.172
BASE = -1.014
CAP = 15.197
PERIOD = 108
MATERIALS = ("flagCrimson", "flagYellow")
GROUP = "48b · 五四广场 | May Fourth"
SHEET = "五四广场 · 旗面"


def stars():
    result = []
    for x, y, size in [
        (5.0, 5.0, 3.0),
        (10.0, 2.0, 1.0),
        (12.0, 4.0, 1.0),
        (12.0, 7.0, 1.0),
        (10.0, 9.0, 1.0),
    ]:
        a = atan2(5 - y, 5 - x) if size == 1 else -pi * 0.5
        p = []
        for j in range(10):
            angle = a + j * pi * 0.2
            radius = size * (0.38196601125 if j % 2 else 1)
            p.append((x + cos(angle) * radius, y + sin(angle) * radius))
        result.append(g.Polygon(p))
    return g.union_all(result)


def panels():
    star = stars()
    vertices = {}
    faces = []

    def idx(x, y):
        key = round(x, 7), round(y, 7)
        return vertices.setdefault(key, len(vertices))

    w, h = 67, 47
    for j in range(h):
        for i in range(w):
            field = g.box(i * 30 / w, j * 20 / h, (i + 1) * 30 / w, (j + 1) * 20 / h)
            if j * 20 / h > 10.1 or i * 30 / w > 13.1 or not field.intersects(star):
                ring = [idx(*p) for p in field.exterior.coords[:-1]]
                faces.append((ring, 0))
                continue
            for k, patch in enumerate((field.difference(star), field.intersection(star))):
                for tri in g.constrained_delaunay_triangles(patch).geoms:
                    p = [idx(*v) for v in orient(tri).exterior.coords[:-1]]
                    assert len(p) == 3 and len(set(p)) == 3
                    faces.append((p, k))
    return np.array(list(vertices)) / [30.0, 20.0], faces


def pose(uv, phase, rev=False):
    t = phase * tau
    u, v = uv.T
    # Centreline parametrised by arc length, with small spanwise bending.
    a = np.linspace(0, 1, 213)
    yaw = (
        tau * 0.463
        + 0.18 * sin(2 * t - 0.72)
        + 0.143 * cos(t)
        + 0.61 * np.sin(12.23 * a - 4 * t + 0.74 * np.sin(t))
        + 0.26 * np.sin(20.3 * a - 7 * t)
    )
    fall = 0.165 + 0.084 * cos(t) + 0.062 * sin(2 * t) + 0.089 * np.cos(7.22 * a - 3 * t)
    if rev:
        # A travelling crest loses height towards the free lower corner.
        fall = fall + 0.156 + 0.085 * np.cos(t - 0.373)
        yaw += 0.171 * np.sin(28.3 * a - 8 * t) + 0.228 * np.cos(6.811 * a - 3 * t)
    direction = np.array([np.cos(yaw) * np.cos(fall), np.sin(yaw) * np.cos(fall), -np.sin(fall)])
    track = np.cumsum((direction[:, :-1] + direction[:, 1:]) * 0.5 * 2.88 / (len(a) - 1), axis=1)
    x, y, z = np.array([np.interp(u, a, np.r_[0, p]) for p in track])
    # Plate width 2.88 m, hoist 1.92 m. Stationary sleeve and a slight change
    # in cross-section along the sheet. The two surfaces share all vertices.
    ripple = (
        0.043 * np.sin(2.81 * v + 9.321 * u - 4 * t) + 0.023 * np.sin(8.73 * v - 16.02 * u + 6 * t)
    ) * u
    lean = 0.15 * u * np.sin(2 * t + 0.732)
    if rev:
        b = 2.352 * v + 4.213 * u + 0.516 * np.cos(3 * t)
        ripple += np.minimum(1, u * 6) * (
            0.052 * np.sin(b * 3.77 - 3 * t)
            + 0.033 * np.sin(15.711 * v + 6.11 * u - 4 * t)
            + 0.007 * np.cos(31.73 * v + 4 * t + 23.261 * u)
        )
        lean += 0.21 * u**0.8
    return np.stack(
        [
            X - 0.152 + x + 0.72 * lean * (v - 0.5),
            Y + y + ripple,
            CAP - 0.357 + z - 1.92 * v + 0.032 * u * np.sin(v * 3.11 + 9.1 * u - 2 * t),
        ],
        axis=1,
    )


def relax(uv, faces, phases=36, rev=False):
    """Project the moving gust targets onto a cloth with stretch and shear
    constraints. Factor the spatial system once. Pin the full hoist, including
    corners. The result is a periodic kinematic cloth study, not measured wind.
    """
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import splu

    sample = uv
    # Regular solve lattice. Sub-millimetre edges at the seams inherit
    # deformation from the same cell as the cloth around them.
    W, H = 67, 47
    index = np.arange((W + 1) * (H + 1)).reshape((H + 1, W + 1))
    uv = np.array([[x / W, y / H] for y in range(H + 1) for x in range(W + 1)])
    faces = [
        ([index[j, i], index[j, i + 1], index[j + 1, i + 1], index[j + 1, i]], 0)
        for j in range(H)
        for i in range(W)
    ]
    x0, y0 = (sample * [W, H]).T
    u0 = np.minimum(np.floor(x0).astype(int), W - 1)
    v0 = np.minimum(np.floor(y0).astype(int), H - 1)
    tx = (x0 - u0)[:, None]
    ty = (y0 - v0)[:, None]
    edges = {}
    for ring, _ in faces:
        for p, q in zip(ring, ring[1:] + ring[:1]):
            edges[tuple(sorted((p, q)))] = 1.0
        if len(ring) == 4:
            for p, q in zip(ring[:2], ring[2:]):
                edges[tuple(sorted((p, q)))] = 0.65
    x, y = np.array(list(edges)).T
    rest = uv * [2.88, 1.92]
    length = np.linalg.norm(rest[x] - rest[y], axis=1)
    w = np.sqrt(np.array(list(edges.values())) / np.maximum(length, 0.0013))
    ii = np.arange(len(x))
    A = coo_matrix((np.r_[w, -w], (np.r_[ii, ii], np.r_[x, y])), shape=(len(x), len(rest))).tocsr()
    fixed = uv[:, 0] == 0
    free = ~fixed
    AA = A[:, free]
    bias = 0.0016
    solve = splu((AA.T @ AA + diags(np.full(free.sum(), bias))).tocsc())
    for frame in range(phases):
        target = pose(uv, frame / phases, rev)
        moving = target.copy()
        point = bias * target[free] - AA.T @ (A[:, fixed] @ moving[fixed])
        velocity = np.zeros_like(moving[free])
        for k in range(107 if rev else 66):
            before = moving[free]
            delta = moving[x] - moving[y]
            direction = delta * ((length * w / np.linalg.norm(delta, axis=1))[:, None])
            value = solve.solve(point + AA.T @ direction)
            velocity = 0.57 * velocity + (value - before)
            moving[free] = before + velocity
            if rev:
                moving[:, 0] = np.minimum(X - 0.124, moving[:, 0])
        assert np.isfinite(moving).all()
        grid = moving.reshape((H + 1, W + 1, 3))
        a = grid[v0, u0] * (1 - tx) + grid[v0, u0 + 1] * tx
        b = grid[v0 + 1, u0] * (1 - tx) + grid[v0 + 1, u0 + 1] * tx
        yield a * (1 - ty) + b * ty


def build(kit):
    with kit.mesh(
        GROUP, "五四广场 · 升旗台", basis="HDU 2021 guide 27, 0207 / 0214. Approximate dimensions."
    ) as b:
        b.box(X, Y, BASE - 0.183, 2.963, 2.775, 0.276, "rosegranite")
        b.box(X, Y, BASE + 0.092, 1.945, 1.789, 0.097, "oldWhite")
        b.box(X, Y, BASE + 0.181, 0.792, 0.736, 0.619, "coachInk")
        b.box(X, Y, BASE + 0.791, 0.863, 0.824, 0.126, "railgrey")
        b.cyl(X, Y, BASE + 0.871, CAP - BASE - 1.074, 0.124, "silver", 32, 0.069)
        b.cyl(X, Y, CAP - 0.228, 0.132, 0.102, "oldgold", 24)
        for i in range(10):
            a = -1.48 + 0.296 * i
            b.cyl(
                X,
                Y,
                CAP - 0.121 + 0.119 * sin(a),
                0.119 * (sin(a + 0.296) - sin(a)),
                0.119 * cos(a),
                "silver",
                24,
                0.119 * cos(a + 0.296),
            )
        b.cyl(X + 0.104, Y + 0.02, BASE + 1.023, CAP - BASE - 1.212, 0.006, "porcelain", 6)
        for z in (CAP - 0.352, CAP - 2.266):
            b.rod((X, Y, z), (X - 0.174, Y, z), 0.021, "railgrey", 8)
        b.cyl(X - 0.151, Y, CAP - 2.283, 1.946, 0.014, "flagCrimson", 8)
    uv, faces = panels()
    loops = list(relax(uv, faces, rev=kit.info.get("edition", 0) >= 37))
    with kit.mesh(
        GROUP,
        SHEET,
        flag_action="flag_motion",
        basis="30 × 20 construction, 2.88 m fly, wind and timing estimated",
    ) as b:
        b.v.extend(loops[0])
        for ring, key in faces:
            b.face(ring, MATERIALS[key])
    kit.data["flag_motion"] = np.array(loops[1:] + loops[:1], dtype=np.float32)
    kit.info["flag"] = [SHEET, PERIOD]


if __name__ == "__main__":
    from collections import Counter

    uv, faces = panels()
    edges = Counter(
        tuple(sorted([p, q])) for ring, k in faces for p, q in zip(ring, ring[1:] + ring[:1])
    )
    for (p, q), n in edges.items():
        if n == 1:
            assert any(uv[p, i] == uv[q, i] and uv[p, i] in [0.0, 1.0] for i in (0, 1))
        else:
            assert n == 2
    print(len(uv), len(faces), len(edges))
    p, q = np.array(list(edges)).T
    m = uv * [2.88, 1.92]
    length = np.linalg.norm(m[p] - m[q], axis=1)
    assert np.min(length) > 0.000002
    ratios = []
    import sys

    for xyz in relax(uv, faces, rev="--gust" in sys.argv):
        ratios.extend(np.linalg.norm(xyz[p] - xyz[q], axis=1) / length)
    print(np.quantile(ratios, [0, 0.01, 0.5, 0.99, 1]))
