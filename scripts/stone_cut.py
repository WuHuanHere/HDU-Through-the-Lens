"""Carve the private HDU artwork into the entrance boulder, in metres.

External Python only. HDU images 02/03/06 constrain scale and outline. Depth,
fissures, wear and the hidden surface are a sculptural reconstruction. The
letters, floor, arrises and field share vertices in a single closed mesh.
"""

from math import pi

import numpy as np
import shapely as sh
from boulder import GROUP, LOW, UP, Z, artwork, dimensions
from identity import PROPS
from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay, cKDTree

TITLE = "题名石 · 岩体"
MATERIALS = ("roundelGneiss", "roundelLip", "roundelCut", "roundelOxide")


def patina(vertices):
    """Broad mineral and moisture fields in local metres, no lighting baked in.

    The first three channels are editable masks for the pale intrusions, rain
    streaks and damp, respectively. Their fine detail is shaded in object space.
    """
    rng = np.random.default_rng(336953)
    x, y, z = vertices.astype(float).T
    y -= dimensions()[1]

    def noise(u, v, w):
        data = rng.normal(size=(48, 24, 24))
        return map_coordinates(data, [u, v, w], order=3, mode="grid-wrap")

    def ramp(u):
        f = np.clip(u, 0, 1)
        return f * f * (3 - 2 * f)

    # Leaning fissures and quartz on either end. The pale formation continues
    # over the low shoulder, with a much smaller exposure on the east end.
    split = noise(3.4 * x, 3.7 * y, 3.5 * z)
    grain = noise(12 * x, 8 * y, 7 * z)
    seam = 0.113 * split + 0.056 * grain
    u = x + 0.135 * np.cos(3.1 * z) + 0.057 * split
    west = (
        1.13
        - ((u - 0.03 + 0.41 * (z - 0.97)) / 1.496) ** 2
        - ((z - 1.13 + 0.102 * x) / 0.51) ** 2
        - (0.61 * y) ** 2
    )
    east = (
        1.04
        - ((u - 5.79 - 0.16 * (z - 1.2)) / 0.46) ** 2
        - ((z - 1.16) / 0.997) ** 2
        - (0.84 * y) ** 2
    )
    vein = 0.89 * ramp(0.42 + 0.92 * np.maximum(west, east) + seam)
    vein += 0.235 * ramp(0.22 + 0.48 * split + 0.17 * grain)
    # Scale the runout from the actual upper boundary. Stains taper at
    # different heights, without the straight edge of a UV rectangle.
    _, hi = limits(x)
    d = hi - z
    vein_x = x + 0.009 * grain + 0.021 * noise(3 * x, 4 * y, 1.76 * z)
    runs = noise(9.5 * vein_x, 2.43 * y, 0.66 * z)
    runout = noise(2.1 * vein_x, 1.11 * y, 0.53 * z)
    f = ramp(0.48 + 0.21 * runs + 0.28 * runout - 0.16 * d + 0.09 * grain)
    salt = 0.15 + f * 0.69 + 0.23 * ramp(1.1 - d * 2.2 + 0.17 * runout)
    # Oxide in the crevices and near the ground is a colour variation,
    # independent of the view and the direction of the sun.
    main = x - 5.79 + 0.49 * (z - 1.74) + 0.023 * np.sin(13 * z) + 0.007 * np.sin(41 * z)
    fault = np.exp(-((main / 0.046) ** 2) - ((z - 1.8) / 0.57) ** 2 - (y / 0.58) ** 2)
    fault += np.exp(
        -(((z - 1.44 + 0.18 * (x - 5.82) + 0.017 * np.sin(8 * x)) / 0.028) ** 2)
        - ((x - 5.85) / 0.38) ** 2
        - (y / 0.58) ** 2
    )
    fault += np.exp(
        -(((x - 3.82 - 0.58 * (z - 0.75) + 0.019 * np.sin(19 * z)) / 0.037) ** 2)
        - ((z - 0.54) / 0.35) ** 2
        - (y / 0.58) ** 2
    )
    damp = ramp((0.525 - z + 0.043 * grain + 0.076 * split) * 3.33) + 0.76 * fault
    return np.clip(np.c_[vein, salt, damp, np.ones(len(x))], 0, 1).astype("<f4")


def limits(x):
    x0, _, width, height = dimensions()
    f = np.clip(0.5 + (x - x0) / width, 0, 1)
    chips = (
        0.011 * np.sin(7.6 * x + 1.3)
        + 0.006 * np.cos(24 * x)
        + 0.003 * np.sin(53 * x - 0.46)
        + 0.002 * np.sin(79 * x + 3)
    )
    top = Z + height * (1 - UP(1000 * f) / 258) + chips
    foot = Z + height * (1 - LOW(1000 * f) / 258) - 0.84 * chips
    return foot, top


def profile(n=366):
    cx, _, w, _ = dimensions()
    x = np.linspace(cx - 0.5 * w, cx + 0.5 * w, n + 1)
    lo, hi = limits(x)

    def end(i, a, b):
        z = np.linspace(a, b, 8)[1:-1]
        return np.c_[np.full(len(z), x[i]), z]

    return np.vstack(
        (
            np.c_[x, lo],
            end(-1, lo[-1], hi[-1]),
            np.c_[x, hi][::-1],
            end(0, hi[0], lo[0]),
        )
    )


def skin(x, z):
    """A continuous sloping stone front. No rectangular lettering mask."""
    from numpy import cos, exp, sin

    cx, cy, width, _ = dimensions()
    foot, top = limits(x)
    u = (x - cx) / width
    # Round each shoulder independently. The crest and wet foot never
    # meet in a box or share a single clipping plane.
    shoulder = exp(-(((u + 0.5) / 0.114) ** 2)) + 0.91 * exp(-(((u - 0.5) / 0.087) ** 2))
    roll = exp(-(((top - z) / (0.25 + 0.046 * cos(2.3 * x))) ** 2))
    toe = exp(-(((z - foot) / (0.38 + 0.089 * sin(3.4 * x))) ** 2))
    dome = 0.059 * sin(0.95 * x + 0.71 * z) + 0.029 * cos(2.31 * x - 0.89 * z) + 0.034 * (z - 1.29)
    shelf = (
        0.020 * sin(3.91 * x + 2.6 * z)
        + 0.018 * cos(6.1 * x - 2.67 * z)
        + 0.012 * sin(6.9 * x + 6.8 * z)
    )
    grit = 0.0058 * sin(17.32 * x + 8.4 * z) * cos(9.4 * x - 14.91 * z) + 0.0027 * cos(
        36 * x + 11 * z
    ) * sin(7 * x - 26 * z)
    # Millimetre-scale fracture, sampled continuously at both edges of the
    # lettering to keep the tool bed exactly registered with the surface.
    rng = np.random.default_rng(69693)
    rough = map_coordinates(
        rng.normal(size=(60, 48)), [13.6 * x + 1.33 * z, 10.7 * z], mode="grid-wrap"
    )
    sheet = map_coordinates(
        rng.normal(size=(64, 48)), [4.8 * x + 0.15 * z, 3.7 * z - 0.49 * x], mode="grid-wrap"
    )
    d = cy + dome + shelf + grit + 0.0037 * rough + 0.012 * sheet
    d += 0.228 * shoulder + 0.203 * roll + 0.155 * toe
    d += (
        0.045 * sin(5.22 * x + 3 * z)
        + 0.027 * cos(11.31 * x - 6.43 * z)
        + 0.014 * sin(19 * x + 7 * z)
    ) * (shoulder + roll + toe)
    # Right shoulder fracture and its shorter branch, plus exposed pale
    # quartz at the low west end. Features inferred from HDU 03.
    main = x - 5.79 + 0.49 * (z - 1.74) + 0.023 * sin(13 * z) + 0.007 * sin(41 * z)
    d += 0.063 * exp(-((main / 0.045) ** 2) - ((z - 1.8) / 0.49) ** 2)
    d += 0.024 * exp(
        -(((z - 1.44 + 0.18 * (x - 5.82) + 0.017 * sin(8 * x)) / 0.025) ** 2)
        - ((x - 5.85) / 0.38) ** 2
    )
    d += 0.043 * exp(
        -(((x + 0.98 - 0.17 * (z - 0.8) + 0.021 * cos(11 * z)) / 0.039) ** 2)
        - ((z - 1.08) / 0.36) ** 2
    )
    d -= 0.061 * exp(-(((x + 0.89) / 0.89) ** 2) - ((z - 1.03) / 0.45) ** 2)
    d += 0.027 * exp(
        -(((x - 3.82 - 0.58 * (z - 0.75) + 0.019 * sin(19 * z)) / 0.03) ** 2)
        - ((z - 0.54) / 0.35) ** 2
    )
    return d


def cloud(poly, step, seed):
    rng = np.random.default_rng(seed)
    x0, z0, x1, z1 = poly.bounds
    z, x = np.mgrid[z0:z1:step, x0:x1:step]
    q = np.c_[x.ravel(), z.ravel()]
    q += rng.uniform(-0.33 * step, 0.33 * step, q.shape)
    return q[sh.contains_xy(poly.buffer(-step * 0.42), *q.T)]


def loops(poly):
    for p in sh.get_parts(poly):
        for r in sh.get_rings(p):
            yield sh.get_coordinates(r)[:-1]


def grooves():
    # Shoulder width, exposed arris, inset to the tool bed, depth of the cut.
    # Use finer tools on the seal and the hairlines of the English capitals.
    for k, (name, _, outlines) in enumerate(artwork(), 1):
        emblem = k == 1
        a, b, c, h = (
            (0.00044, 0.0001, 0.00069, 0.0027)
            if emblem
            else (
                (0.00165, 0.00054, 0.0023, 0.0076)
                if k == 10
                else (0.0029, 0.00106, 0.00385, 0.0125)
            )
        )
        g = sh.union_all(outlines)
        seq = []
        for offset in (a, b, -c):
            shape = g.buffer(offset, quad_segs=3, join_style="round").simplify(
                0.000055 if emblem else 0.00021
            )
            shape = sh.set_precision(shape, 0.000004)
            assert shape.is_valid and not shape.is_empty
            if seq:
                assert seq[-1].contains_properly(shape), name
            shape = shape.segmentize(0.0043 if emblem else 0.0085)
            seq.append(shape)
        yield k, name, h, seq


def triangulate(outer, fields, cloud_points):
    """Recover every contour edge by bisection. Never approximate a counter
    with an unconstrained triangle, even in the 1956 numerals of the seal.
    """
    runs = [outer]
    depth = [0.0]
    for k, name, h, steps in fields:
        for weight, shape in zip((0, 0.148, 1), steps, strict=True):
            for ring in loops(shape):
                runs.append(ring)
                depth.append(h * weight)
    length = np.cumsum([0] + [len(r) for r in runs])
    edge = np.arange(length[-1], dtype=np.int32)
    succ = edge + 1
    succ[length[1:] - 1] = length[:-1]
    border = np.stack([edge, succ], axis=1)
    pts = np.concatenate(runs)
    y = np.repeat(depth, np.diff(length))
    q, values = cloud_points
    spacing = cKDTree(pts).query(q)[0]
    ok = spacing > 0.0015
    points = np.vstack([pts, q[ok]])
    y = np.r_[y, values[ok]]
    rim = np.arange(len(outer), dtype=np.int32)
    for _ in range(18):
        tri = Delaunay(points)
        assert not len(tri.coplanar)
        faces = tri.simplices

        size = len(points)

        def encode(edges, count=size):
            a, b = edges.T
            return np.minimum(a, b).astype(np.int64) * count + np.maximum(a, b)

        keys = encode(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]))
        missing = ~np.isin(encode(border), keys, kind="sort")
        if not missing.any():
            keep = sh.contains_xy(sh.Polygon(outer), *points[faces].mean(axis=1).T)
            return points, faces[keep], y, rim
        a, b = border[missing].T
        new = np.arange(len(points), len(points) + len(a), dtype=np.int32)
        on_edge = np.flatnonzero(missing[: len(rim)])
        if len(on_edge):
            rim = np.insert(rim, on_edge + 1, new[: len(on_edge)])
        points = np.vstack((points, (points[a] + points[b]) * 0.5))
        y = np.r_[y, (y[a] + y[b]) * 0.5]
        mid = np.flatnonzero(missing)
        border[missing, 1] = new
        border = np.insert(border, mid + 1, np.c_[new, b], axis=0)
    raise RuntimeError("Contour recovery did not converge")


def region(points, poly):
    x, z = points.T
    x0, z0, x1, z1 = poly.bounds
    inside = np.flatnonzero((x > x0) & (x < x1) & (z > z0) & (z < z1))
    return inside[sh.contains_xy(poly, x[inside], z[inside])]


def carve(kit):
    cx, cy, _, _ = dimensions()
    outer = profile()
    field = sh.Polygon(outer)
    marks = list(grooves())
    cover = sh.union_all([parts[0] for _, _, _, parts in marks])
    assert field.contains_properly(cover)
    assert abs(sum(p[0].area for _, _, _, p in marks) - cover.area) < 1e-10
    points = cloud(field, 0.021, 3669)
    points = points[~sh.contains_xy(cover.buffer(0.0027), *points.T)]
    more = [points]
    values = [np.zeros(len(points))]
    for k, name, h, steps in marks:
        if k == 1:
            continue
        centre = cloud(steps[-1], 0.0098, 3140 + k)
        more.append(centre)
        values.append(np.full(len(centre), h))
    # Back first so any extra perimeter samples are retained at the front.
    rear = cloud(field, 0.037, 916)
    r, back, _, rim = triangulate(outer, [], (rear, np.zeros(len(rear))))
    xz, tri, incise, face_ring = triangulate(
        r[rim], marks, (np.vstack(more), np.concatenate(values))
    )
    assert len(face_ring) == len(rim)
    centre = xz[tri].mean(axis=1)
    layers = np.zeros(len(tri), dtype=np.uint8)
    groups = np.zeros_like(layers)
    names = []
    for k, name, h, steps in marks:
        names.append(name)
        for layer, shape in enumerate(steps, 1):
            idx = region(centre, shape)
            layers[idx] = layer
            groups[idx] = k
    # Vary tool pressure along the recess, keeping all the lip vertices flush.
    x, z = xz.T
    incise *= 1 + 0.057 * np.sin(28.6 * x + 13.11 * z) + 0.031 * np.sin(48.4 * z - 9.81 * x)
    face = np.c_[x, skin(x, z) + incise, z]
    x, z = r.T
    lo, hi = limits(x)
    edge = np.exp(-(((hi - z) / 0.24) ** 2)) + np.exp(-(((z - lo) / 0.32) ** 2))
    rear = np.c_[
        cx + 0.939 * (x - cx) + 0.051 * np.sin(3 * z),
        cy
        + 1.45
        + 0.206 * np.cos(1.81 * x - z)
        + 0.139 * np.sin(3.92 * x + 1.21 * z)
        + 0.035 * np.cos(8.6 * x + 7.2 * z)
        - 0.16 * edge,
        Z + 0.89 * (z - Z) + 0.026 * np.sin(4 * x),
    ]
    key = str(len(kit.info["objects"]))
    with kit.mesh(
        GROUP,
        TITLE,
        **PROPS,
        reference="HDU 02, 03, 06",
        basis="Recesses, weathering and back inferred",
        font_basis="Noto Sans CJK Bold, capitals fitted to HDU 03",
        incised=True,
    ) as b:
        b.v.extend(face.tolist())
        b.v.extend(rear.tolist())
        for ids, m in zip(tri.tolist(), layers, strict=True):
            b.face(ids, MATERIALS[m])
        for ids in (back[:, ::-1] + len(face)).tolist():
            b.face(ids, MATERIALS[0])
        prior = face_ring
        for u in (0.054, 0.143, 0.286, 0.466, 0.67, 0.82, 0.93, 1.0):
            if u == 1:
                ring = rim + len(face)
            else:
                a = face[face_ring] * (1 - u) + rear[rim] * u
                t = np.sin(u * pi) ** 0.63
                x, y, z = a.T
                a[:, 0] += t * (x - cx) * (0.035 + 0.005 * np.cos(3.2 * z + x))
                a[:, 2] += t * ((z - 1.25) * 0.067 + 0.028 * np.cos(6.29 * x + 2.27 * y))
                ring = np.arange(len(b.v), len(b.v) + len(a))
                b.v.extend(a.tolist())
            for ids in np.c_[np.roll(prior, 1), np.roll(ring, 1), ring, prior].tolist():
                b.face(ids, MATERIALS[0])
            prior = ring
    # Assign a face attribute and ten named vertex groups on import. The
    # rough field, the two sloping bands and all 33 glyphs remain editable.
    kit.data["incision" + key] = np.pad(groups, (0, len(b.f) - len(tri)))
    kit.data["depth" + key] = np.pad(incise.astype("<f4"), (0, len(b.v) - len(incise)))
    kit.data["patina" + key] = patina(kit.data["v" + key])
    kit.info["name_stone"] = {
        "index": int(key),
        "groups": names,
        "materials": list(MATERIALS),
        "face_vertices": len(face),
        "body_vertices": len(b.v),
        "polygons": len(b.f),
        "layers": np.bincount(layers).tolist(),
        "provenance": "HDU 03. Modelled depths in metres, not surveyed.",
    }
    check(kit.data, key)
    print("INTAGLIO", kit.info["name_stone"], flush=True)


def check(data, key):
    v, i, o, f = (data[c + key] for c in "viof")
    assert np.isfinite(v).all() and np.unique(i).size == len(v)
    j = np.roll(i, -1)
    j[np.roll(o, -1) - 1] = i[o]
    assert np.all(i != j)
    directed = i.astype("i8") * len(v) + j
    assert np.unique(directed).size == len(i)
    assert np.array_equal(np.sort(directed), np.sort(j.astype("i8") * len(v) + i))
    assert len(v) - len(i) // 2 + len(f) == 2
    g = data["incision" + key]
    assert set(np.unique(g)) == set(range(11))
    a, b, c = (v[i[o + k]].astype("f8") for k in range(3))
    normal = np.cross(b - a, c - a)
    assert np.all(normal[g != 0, 1] < 0)
    assert np.linalg.norm(normal, axis=1).min() > 1e-12


if __name__ == "__main__":
    import sys

    from mesh import Kit

    k = Kit()
    k.info["edition"] = 69
    carve(k)
    if len(sys.argv) > 1:
        k.write(sys.argv[1])
