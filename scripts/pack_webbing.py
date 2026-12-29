"""Fit the strap path to the actual outer shirt in the rest pose.

The construction is local to the torso and cached by the fitted garment.
Offline only. No scene or camera dependencies.
"""

from math import cos, sin, tau

import numpy as np


def tailor(fig):
    """Ease the top over the belt on the standing cast before binding.

    In the CC0 casual sets the jeans and untucked hem occupy almost the
    same radius around the pelvis. Preserve sleeve, collar, shoe and hand
    positions. Scale with stature and ease into the original folds.
    """
    fit = fig.fitting
    cloth = fig.parts["uniform"]
    loose = fit.shirt in {"male_casualsuit06", "male_casualsuit05"}
    for label, amount in (
        (fit.top, 0.0152 if loose else 0.0085),
        (fit.bottom, -0.0081 if loose else -0.0045),
    ):
        ix = np.unique(cloth.faces[cloth.material == label])
        p = cloth.pos[ix] * (1.78 / fit.height)
        x, y, z = p.T
        bend = np.clip((0.185 - np.abs(z - 0.018)) / 0.121, 0, 1)
        ease = bend**2 * (3 - 2 * bend)
        dx, dy = x * 0.72, y - 0.019
        r = np.hypot(dx, dy)
        gain = ease * amount / np.maximum(0.05, r)
        x += gain * dx
        y += gain * dy
        cloth.pos[ix] = p * (fit.height / 1.78)
    fig.combine()


def unit(v):
    return v / np.linalg.norm(v)


def crossing(vertices, triangles, origin, forward):
    """Outer cloth distance along a ray, via barycentric coordinates."""
    u = np.cross(forward, (1, 0, 0))
    if u @ u < 0.1:
        u = np.cross(forward, (0, 0, 1))
    u = unit(u)
    v = np.cross(forward, u)
    local = vertices - origin
    p = (local @ u)[triangles]
    q = (local @ v)[triangles]
    ok = (p.min(axis=1) <= 0) & (p.max(axis=1) >= 0)
    ok &= (q.min(axis=1) <= 0) & (q.max(axis=1) >= 0)
    a, b, c = p[ok].T
    d, e, f = q[ok].T
    w = np.stack([b * f - c * e, c * d - a * f, a * e - b * d], axis=1)
    valid = abs(w.sum(axis=1)) > 1e-12
    w = w[valid]
    w /= w.sum(axis=1)[:, None]
    dist = np.sum(w * (local[triangles[ok][valid]] @ forward), axis=1)
    hits = dist[(dist > 0) & (w.min(axis=1) >= -1e-5)]
    if not len(hits):
        raise ValueError("missing shirt support at " + str(origin))
    return hits.max()


def strap(fig, sg, path):
    # Paths in the original satchel are scaled by stature after construction.
    top = fig.parts["uniform"]
    points = top.pos * (1.78 / fig.fitting.height)
    tris = np.vstack([top.faces[:, [0, 1, 2]], top.faces[:, [0, 2, 3]]])
    low = points[tris][:, :, 2].min(axis=1) > 0.104
    torso = np.abs(points[tris][:, :, 0]).min(axis=1) < 0.2
    tris = tris[low & torso]
    path = path.copy()
    normals = []
    for i, p in enumerate(path):
        if i <= 8:
            # Over the collarbone. Include both strap edges in the fit.
            if i >= 4:
                p[0] = sg * (0.112 + 0.005 * cos(i * 0.67))
            centre = np.array([p[0], 0, 0.367])
            across = np.array([1, 0, 0])
        else:
            # Wrap around the lower ribs below the sleeve.
            centre = np.array([0, 0, p[2]])
            across = np.array([0, 0, 1])
        direction = unit(p - centre)
        normals.append(direction)
        if i in (0, len(path) - 1):
            continue
        reach = max(
            crossing(points, tris, centre + delta * across, direction)
            for delta in (-0.015, 0, 0.015)
        )
        step = np.linalg.norm(p - centre)
        reach = np.clip(reach + (0.009 if i < 9 else 0.016), step - 0.072, step + 0.041)
        p[:] = centre + direction * reach
    # Slightly round the path while preserving tension across the shoulders.
    path[1:-1] = 0.788 * path[1:-1] + 0.106 * (path[:-2] + path[2:])
    return path, np.array(normals)


def install(b, fig, sg, pattern, cloth):
    if not hasattr(fig, "webbing"):
        fig.webbing = {}
    if sg not in fig.webbing:
        fig.webbing[sg] = strap(fig, sg, pattern)
    pts, outward = fig.webbing[sg]
    previous = None
    for j, point in enumerate(pts):
        tangent = unit(pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)])
        w = unit(np.cross(tangent, outward[j]))
        depth = np.cross(tangent, w)
        start = len(b.v)
        width = 0.022 if j <= 9 else 0.014
        for k in range(8):
            x, y = width * cos(tau * k / 8), 0.0056 * sin(tau * k / 8)
            b.v.append(point + w * x + depth * y)
        if j:
            for k in range(8):
                a, c = previous + k, previous + (k + 1) % 8
                # The four buckle bars add separate vertices after ring 9.
                b.face(
                    (a, c, start + (k + 1) % 8, start + k), "Tape" if j > 9 else cloth
                )
        previous = start
        if j == 9:
            buckle = point - depth * 0.005
            for offset in (-0.014, 0.014):
                centre = buckle + offset * tangent
                b.rod(centre - w * 0.023, centre + w * 0.023, 0.0037, "Tape", 6)
            for offset in (-0.023, 0.023):
                centre = buckle + offset * w
                b.rod(
                    centre - tangent * 0.014,
                    centre + tangent * 0.014,
                    0.0037,
                    "Tape",
                    6,
                )
