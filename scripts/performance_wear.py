"""Fitted two-panel training singlet with rolled edges. Units are metres."""

import numpy as np
from scipy.sparse import coo_matrix


def boundary(faces):
    edges = np.stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()), axis=1)
    pair, idx, count = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    assert count.max() == 2
    return pair, edges[idx[count == 1]]


def adjacency(e, n):
    a, b = e.T
    g = coo_matrix((np.ones(len(e)), (a, b)), shape=(n, n)).tocsr()
    g = g + g.T
    return g.multiply(1.0 / np.maximum(1, g.sum(axis=1))).tocsr()


def directions(p):
    return p / np.maximum(1.0e-9, np.linalg.norm(p, axis=1)[:, None])


def refine(values, faces):
    """One Catmull-Clark pass with smooth armhole boundaries, also on weights."""
    order = np.stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()), axis=1)
    edge, inv, count = np.unique(
        np.sort(order, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    inv = inv.ravel()
    centers = values[faces].mean(1)
    midpoints = values[edge].mean(1)
    sides = np.zeros_like(midpoints)
    np.add.at(sides, inv, np.repeat(centers, 4, axis=0))
    sides = 0.25 * sides + 0.5 * midpoints
    sides[count == 1] = midpoints[count == 1]
    g = adjacency(edge, len(values))
    n = np.bincount(faces.ravel())[:, None]
    cell = np.zeros_like(values)
    np.add.at(cell, faces.ravel(), np.repeat(centers, 4, axis=0))
    points = ((n - 2) * values + g @ values + cell / n) / n
    seam = edge[count == 1]
    h = adjacency(seam, len(values))
    r = np.unique(seam)
    points[r] = 0.75 * values[r] + 0.25 * (h @ values)[r]
    other = len(points) + inv.reshape(-1, 4)
    ctr = len(points) + len(sides) + np.arange(len(faces))
    out = np.column_stack(
        (faces.ravel(), other.ravel(), np.repeat(ctr, 4), np.roll(other, 1, axis=1).ravel())
    )
    return np.vstack((points, sides, centers)), out


def singlet(fig):
    from student_mesh import Sewn, JOINTS, sections

    fit = fig.fitting
    a = fig.parts["visible"]
    original = a.faces
    scale = fit.height / 1.78
    x, y, z = (a.pos[original].mean(1) / scale).T
    # Chest, sides and both shoulder bridges in the hm08 rest pose. The
    # old T-shirt is discarded including its coverage mask above the belt.
    limit = np.interp(
        z, [0.24, 0.315, 0.376, 0.47, 0.54, 0.59], [0.2, 0.177, 0.138, 0.133, 0.152, 0.13]
    )
    collar = np.where(y > 0.022, 0.422, 0.489) + 0.155 * np.clip(abs(x) / 0.09, 0.0, 1.0) ** 2
    arm = sum(a.wt[:, JOINTS.index("arm." + side)] for side in ("R", "L"))
    sel = (abs(x) < limit) & (z > 0.042) & (z < collar) & (z < 0.589) & (arm[original].mean(1) < 0.499)
    cloth = fig.parts["uniform"]
    cloth.material[cloth.material == "Kit" + fit.top] = ""
    cloth.material[cloth.material == fit.trim] = fit.bottom
    # Uncover the arm completely. Keep overlapping material only under
    # the actual binding, including the opening along the side of the neck.
    a.material[(z > 0.091) & (z < 0.568) & (abs(x) < 0.378)] = (
        "StudentM" if not fit.female else "StudentF"
    )
    ids, f = np.unique(original[sel].ravel(), return_inverse=True)
    f = f.reshape(-1, 4)
    labels = sections(f, len(ids))
    mask = labels == np.bincount(labels).argmax()
    in_main = mask[f[:, 0]]
    selected = np.where(sel)[0][in_main]
    ids, f = np.unique(original[selected].ravel(), return_inverse=True)
    f = f.reshape(-1, 4)
    p = a.pos[ids].copy()
    w = a.wt[ids].copy()
    n = len(p)
    edges, seams = boundary(f)
    rim = np.unique(seams)
    border = np.isin(f, rim).any(1)
    a.material[selected[~border]] = ""
    # Vertex normals use the original surface on both sides of the seam.
    q = a.pos[original]
    fn = directions(np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]))
    norms = np.zeros_like(a.pos)
    for v in original.T:
        np.add.at(norms, v, fn)
    normals = directions(norms[ids])
    g = adjacency(edges, n)
    h = adjacency(seams, n)
    # Round the armholes and neckline without indenting the torso.
    drape = p.copy()
    for i in range(6):
        smooth = (h @ drape - drape)[rim]
        drape[rim] += 0.464 * (smooth - normals[rim] * np.sum(normals[rim] * smooth, axis=1)[:, None])
    for _ in range(4):
        movement = g @ drape - drape
        movement[rim] = 0
        drape += 0.31 * movement
    x, y, z = (p / scale).T
    ease = 0.009 + 0.019 * np.clip((0.35 - z) / 0.27, 0.0, 1.0)
    ease += 0.003 * np.sin(78 * z + 21 * x + np.sin(35 * x)) * np.clip((0.57 - z) * 3, 0, 1)
    # Guarantee a standoff even in a trough between the shoulder blades.
    inset = np.minimum(0.0, np.sum((drape - p) * normals, axis=1))
    p = drape + (ease * scale - inset)[:, None] * normals
    # A singlet hangs from the shoulders. It must not wrap the gluteal
    # cleft or inherit the translation of either individual thigh.
    for side in ("L", "R"):
        j = JOINTS.index("thigh." + side)
        w[:, JOINTS.index("hip")] += w[:, j]
        w[:, j] = 0
    for _ in range(3):
        w = 0.73 * w + 0.27 * (g @ w)
    lower = (z < 0.13) & (y < -0.005)
    p[lower, 1] = np.minimum(p[lower, 1], (-0.128 + 1.9 * x[lower] ** 2 + 0.34 * z[lower]) * scale)
    p[rim[z[rim] < 0.13], 2] = 0.046 * scale
    for _ in range(4):
        p[rim] = 0.63 * p[rim] + 0.37 * (h @ p)[rim]
    values, f = refine(np.column_stack((p, normals, w)), f)
    p, normals, w = values[:, :3], directions(values[:, 3:6]), values[:, 6:]
    n = len(p)
    edges, seams = boundary(f)
    rim = np.unique(seams)
    g = adjacency(edges, n)
    h = adjacency(seams, n)
    x, y, z = (p / scale).T
    # Bias-cut jersey wrinkles under the arm and towards the waistband.
    fold = np.sin(91 * z + 34 * x + 1.9 * np.sin(17 * x - 7 * z))
    falloff = np.clip((0.445 - z) / 0.15, 0.0, 1.0) * np.clip((z - 0.04) / 0.061, 0.0, 1.0)
    p += normals * ((0.0037 * fold + 0.00134 * np.sin(166 * z - 22 * x)) * falloff)[:, None]
    # Continuous local fabric coordinates on each side. The V coordinate
    # follows the garment, even when a runner rotates through a full lap.
    tex = np.c_[np.arctan2(x, y - 0.019) / np.pi * 0.5 + 0.5, z]
    uv = tex[f]
    wrap = np.ptp(uv[:, :, 0], axis=1) > 0.5
    uv[wrap, :, 0] += uv[wrap, :, 0] < 0.5
    # A narrow facing sits proud of the openings. Two separate edge rows
    # define the outside radius and the dark return towards the lining.
    inside = g @ p - p
    for _ in range(2):
        inside[rim] = 0.55 * inside[rim] + 0.45 * (h @ inside)[rim]
    inside = directions(inside[rim])
    inward = directions(inside - normals[rim] * np.sum(normals[rim] * inside, axis=1)[:, None])
    width = np.where(z[rim] < 0.12, 0.0032, 0.0061) * scale
    trim = p[rim] - inward * width[:, None] + normals[rim] * 0.0009
    lining = trim - normals[rim] * 0.006
    rev = np.zeros(n, int)
    rev[rim] = np.arange(len(rim))
    start, end = seams.T
    left, right = rev[start] + n, rev[end] + n
    m = len(rim)
    binding = np.column_stack((end, start, left, right))
    return_edge = np.column_stack((right, left, left + m, right + m))
    faces = np.concatenate((f, binding, return_edge))
    points = np.vstack((p, trim, lining))
    wt = np.vstack((w, w[rim], w[rim]))
    mat = np.full(len(faces), "Vest" + fit.top, dtype="<U28")
    mat[len(f) : len(f) + len(seams)] = fit.trim
    mat[len(f) + len(seams) :] = fit.bottom
    collar_uv = points[faces[len(f) :]][:, :, [0, 2]].copy()
    assert np.isfinite(points).all()
    fig.parts["racing"] = Sewn(
        points,
        wt,
        faces,
        np.concatenate((uv, collar_uv)),
        mat,
        np.zeros(len(points), int),
        np.zeros_like(a.cover),
    )
