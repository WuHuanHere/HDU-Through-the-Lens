"""Pack positions, material indices and instance transforms from the saved model."""

import base64
import hashlib
import io
import json
import time
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from roam_floor import ARBOUR, SCHOOL, Floor
from roam_leaves import HEDGES, SHOOTS, avenue, folded, hedge, willow
from roam_sun import Light
from scipy.spatial import ConvexHull, QhullError, cKDTree
from surface_classes import BRICK, CLADDING, PLASTER

LEAVES = {
    "sunleaf",
    "spring",
    "shade",
    "olive",
    "leaf",
    "willow",
    "glossDark",
    "glossLeaf",
    "glossMid",
    "glossBud",
    "leafRed",
    "rimRed",
    "stemRed",
    "oldRed",
    "pine",
    "wine",
    "bloom",
    "petal",
}
LEAVES.update(
    [
        "spruce",
        "plumLeaf",
        "plumDark",
        "plumTip",
        "leafFan",
        "rimFan",
        "violet",
        "flax",
        "peony",
    ]
)
BARK = {"bark", "timber", "kamBark", "planeBark", "willowBark", "cedarBark"}
GLASS = {
    "glass",
    "glass2",
    "glass3",
    "bayglass",
    "reflect",
    "loggiaGlass",
    "lit",
    "panes",
    "blinds",
    "window",
    "inkWindow",
    "mistWindow",
    "glassBlue",
    "glassFrost",
}
GRASS = {
    "verge",
    "green",
    "grass",
    "turf",
    "needles",
    "grass1",
    "grass2",
    "hedge",
    "herb",
    "lawn",
    "meadow",
    "greenroof",
    "matchGrass",
    "fanTurf",
}
WATER = {"lake", "water", "pool", "pond", "basinwater"}
WAY = {
    "road",
    "yellow",
    "stripe",
    "cycle",
    "grout",
    "kerb",
    "path",
    "darkpave",
    "pale",
    "track",
    "court",
    "tarmac",
    "grass",
    "verge",
    "turf",
}
NAMES = (
    "Tree ",
    "Laurel",
    "Camphor ",
    "Photinia",
    "Azalea",
    "Pittosporum",
    "Willow",
    "Maple ",
    "Ginkgo ",
    "Hedgerow",
    "Myrtle ",
    "Upright · ",
    "Creeper · ",
    "Wisteria ",
    "Twining · ",
    "Windward · ",
    "Loropetalum ",
)
NAMES += (
    "Grass ",
    "Claret",
    "Bentgrass",
    "Goldtip",
    "Chartreuse",
    "Helianthus",
    "Phlox",
    "Verge",
    "Spring flush",
)


def short(a):
    return [round(float(x), 6) for x in a]


def reorder(vertices, triangles):
    """Number positions by first use, preserving every index corner and winding."""
    used, first = np.unique(triangles.ravel(), return_index=True)
    assert len(used) == len(vertices)
    order = used[np.argsort(first)]
    lookup = np.empty(len(vertices), dtype="<u2" if len(vertices) < 65536 else "<u4")
    lookup[order] = np.arange(len(order), dtype=lookup.dtype)
    return vertices[order], lookup[triangles]


def planar(matrix):
    """Integer differences modulo 2^16 or 2^32, byte planes before DEFLATE."""
    assert matrix.ndim == 2 and matrix.dtype.str in ("<u2", "<u4")
    diffs = np.empty_like(matrix)
    diffs[0] = matrix[0]
    np.subtract(matrix[1:], matrix[:-1], out=diffs[1:])
    return diffs.view("u1").T.tobytes()


def unplanar(data, offset, count, cols, dtype):
    """Decoder used to check the delivered packets outside a browser."""
    size = np.dtype(dtype).itemsize * cols * count
    plane = np.frombuffer(data, dtype="u1", count=size, offset=offset).reshape(
        -1, count
    )
    rows = plane.T.copy().view(dtype)
    np.cumsum(rows, axis=0, dtype=dtype, out=rows)
    return rows, offset + size


def mat_name(p):
    return p["name"].split(" · ")[-1].removesuffix(" / base")


def chips(materials):
    texture = []
    for p in materials:
        n = mat_name(p)
        fg = 0
        if n in LEAVES or p.get("leaf"):
            fg = 4
        elif n in GLASS or n in ("blueWindow", "clearview") or "glass" in n.lower():
            fg = 1
        elif n in WATER:
            fg = 2
        elif n in ("plank", "cross", "table", "timber"):
            fg = 10
        elif n in BARK or n.endswith("Bark"):
            fg = 3 if "/ base" not in p["name"] else 8
        elif n in GRASS:
            fg = 5
        elif n in ("road", "tarmac", "patch", "cycle", "mastic", "tar"):
            fg = 11
        elif n in ("laneRed", "laneChalk", "cinder", "runOff", "track"):
            fg = 12
        elif n in (
            "peachstone",
            "rosegranite",
            "hallstone",
            "galleryStone",
            "granite",
            "fanGranite",
            "sandstone",
            "plinth",
            "greycourse",
            "forestone",
        ):
            fg = 13
        elif n in PLASTER or n in ("dirtyWhite", "oldWhite"):
            fg = 14
        elif (
            n in WAY
            or n in CLADDING
            or n
            in (
                "plazaslab",
                "fanPaver",
                "foot",
                "yardstone",
                "xindaPave",
                "sett",
                "tread",
                "floor",
                "concrete",
                "joint",
                "nose",
                "slate",
                "stone2",
                "roof",
                "stripe",
            )
        ):
            fg = 6
        elif n in BRICK or n in ("clay", "brickRed", "redClay"):
            fg = 7
        elif n in ("lamp", "lit", "luminaire", "lantern"):
            fg = 9
        colour = np.clip(np.array(p["rgb"])[:3], 0, 1) ** (1 / 2.2)
        if fg == 4:
            colour = colour * 0.88 + [0.057, 0.058, 0.043]
        elif fg == 5:
            colour *= [0.905, 0.938, 0.93]
        elif fg == 7:
            colour = colour * [0.79, 0.78, 0.79] + [0.059, 0.043, 0.066]
        elif fg == 11:
            colour *= [0.78, 0.80, 0.82]
        elif n == "peachstone":
            colour *= [0.935, 0.94, 0.957]
        elif n == "incision":
            colour *= [0.705, 0.76, 0.83]
        texture.extend([*np.rint(colour * 255).astype(int).tolist(), fg])
    return texture


def palette(materials):
    """Solid folded blades use the same tint without a second cutout test."""
    colors = chips(materials)
    blade = np.arange(len(materials), dtype="u2")
    for j, kind in enumerate(colors[3::4]):
        if kind == 4:
            blade[j] = len(colors) // 4
            colors.extend([*colors[j * 4 : j * 4 + 3], 15])
    assert len(colors) < 65536 * 4
    return colors, blade


def expand(v, t, m):
    return (
        np.ascontiguousarray(v, "f"),
        np.ascontiguousarray(t, "u4"),
        np.ascontiguousarray(m, "u2"),
    )


def mash(parts):
    offsets = np.cumsum([0] + [len(x) for x, _, _ in parts])[:-1]
    return expand(
        np.concatenate([x for x, _, _ in parts]),
        np.concatenate(
            [t + int(k) for (_, t, _), k in zip(parts, offsets, strict=True)]
        ),
        np.concatenate([c for _, _, c in parts]),
    )


def body(v, t, m, gran):
    # Drop collapsed triangles after local position clustering. Centre
    # each occupied cell on existing geometry. Preserve material slots.
    bins = np.floor((v - v.min(axis=0)) / gran + 0.5).astype("i8")
    keys = bins[:, 0] + (bins[:, 1] << 20) + (bins[:, 2] << 40)
    _, which, counts = np.unique(keys, return_inverse=True, return_counts=True)
    points = np.stack([np.bincount(which, weights=a) / counts for a in v.T], axis=1)
    ind = which[t]
    ok = (ind[:, 0] != ind[:, 1]) & (ind[:, 1] != ind[:, 2]) & (ind[:, 0] != ind[:, 2])
    indices = np.flatnonzero(ok)
    sorted_faces = np.sort(ind[indices], axis=1)
    value = sorted_faces[:, 0] + (sorted_faces[:, 1] << 20) + (sorted_faces[:, 2] << 40)
    indices = indices[np.unique(value, return_index=True)[1]]
    return expand(points, ind[indices], m[indices])


def crown(v, t, m, div, seed=54):
    """Hull of existing leaf points in local groups. No cutout or billboard."""
    rng = np.random.default_rng(seed)
    ids = t[:, [0, 2]].ravel()
    pos = v[ids].astype("f")
    span = np.ptp(pos, axis=0)
    width = float(max(np.mean(span), 0.04)) / div
    key = (pos - pos.mean(axis=0)) / width
    # A non-axis-aligned lattice breaks up square edges in dense hedges.
    rot = np.array(
        [[0.8215, -0.386, 0.419], [0.55, 0.765, -0.33], [-0.2, 0.512, 0.828]], "f"
    )
    key = key @ rot.T
    ijk = np.floor(key + np.sin(key[:, [1, 2, 0]] * 1.75) * 0.125).astype("i4")
    packed = ijk[:, 0] + (ijk[:, 1] << 9) + (ijk[:, 2] << 18)
    order = packed.argsort(kind="stable")
    chunks = np.split(order, np.flatnonzero(np.diff(packed[order])) + 1)
    samples = []
    vecs = rng.normal(size=(3, 16)).astype("f")
    vecs /= np.maximum(np.linalg.norm(vecs, axis=0), 1.0e-5)
    for part in chunks:
        if len(part) < 5:
            continue
        q = pos[part]
        # Support from measured vertices only, using extra directions for
        # the silhouettes and small leaves on the outer edges.
        if len(part) > 19:
            use = np.unique(np.argmax(q @ vecs, axis=0))
            q = q[use]
        if len(q) < 4:
            continue
        try:
            h = ConvexHull(q)
        except QhullError:
            continue
        col = m[part // 2]
        ink = rng.choice(col)
        colors = np.full(len(h.simplices), ink, "u2")
        colors[::6] = rng.choice(col, len(colors[::6]))
        samples.append((q, h.simplices, colors))
    if not samples:
        return expand(v, t, m)
    return mash(samples)


def support(cloud, samples):
    """Select only exported support vertices. Return indices into the original set."""
    t = (np.arange(samples) + 0.5) / samples
    lat = 1.0 - 2 * t
    ang = t * samples * 2.399963229728653
    cos = np.sqrt(1.0 - lat**2)
    normals = np.column_stack((np.cos(ang) * cos, np.sin(ang) * cos, lat)).astype("f")
    if len(cloud) > samples:
        idx = np.unique(np.argmax(cloud @ normals.T, axis=0))
    else:
        idx = np.arange(len(cloud))
    if len(idx) > 3:
        try:
            return idx, ConvexHull(cloud[idx]).simplices
        except QhullError:
            pass
    return None


def compact(v, t, m, n, rng):
    if not len(t):
        return None
    indices = t.ravel()
    cloud = v[indices]
    h = support(cloud, n)
    if h is None:
        return None
    p, faces = h
    color = m[p // 3]
    return expand(
        cloud[p],
        faces,
        color[faces[np.arange(len(faces)), rng.integers(0, 3, len(faces))]],
    )


def lobes(vertices, triangles, colors, rng, count=18, directions=8, trim=0.0):
    """Approximate separate boughs using support points on actual leaves.

    A single far hull closes even the big gaps at the bottom of the crown.
    Partition on leaf centres, never on camera distance or a view direction.
    Use a bounded, deterministic subset to find clusters. Near the camera,
    isolated tips can otherwise close an entire gap between two boughs.
    """
    if len(triangles) < count * 6:
        return None
    xyz = vertices[triangles].mean(axis=1)
    seeds = xyz[np.linspace(0, len(xyz) - 1, min(4096, len(xyz)), dtype=int)].astype(
        "f8"
    )
    # Begin at the mean and spread the other sites over the remaining
    # canopy. Every chosen point remains a candidate through relaxation.
    sites = np.empty((count, 3), dtype="f8")
    sites[0] = seeds.mean(axis=0)
    residual = np.full(len(seeds), np.inf)
    for i in range(1, count):
        vec = seeds - sites[i - 1]
        dist = np.einsum("ij,ij->i", vec, vec)
        residual = np.minimum(residual, dist)
        if residual.max() < 1.0e-8:
            return None
        sites[i] = seeds[np.argmax(residual)]
    for _ in range(4):
        _, group = cKDTree(sites).query(seeds)
        sizes = np.bincount(group, minlength=count)
        used = sizes > 0
        for axis in range(3):
            total = np.bincount(group, weights=seeds[:, axis], minlength=count)
            sites[used, axis] = total[used] / sizes[used]
    _, group = cKDTree(sites).query(xyz)
    parts = []
    order = group.argsort(kind="stable")
    ends = np.flatnonzero(np.diff(group[order])) + 1
    for selected in np.split(order, ends):
        if trim and len(selected) > directions * 3:
            dif = xyz[selected] - sites[group[selected[0]]]
            d2 = np.einsum("ij,ij->i", dif, dif)
            keep = int(len(d2) * (1 - trim))
            threshold = np.partition(d2, keep)[keep]
            selected = selected[d2 <= threshold]
        shape = compact(
            vertices, triangles[selected], colors[selected], directions, rng
        )
        if shape is not None:
            parts.append(shape)
    if len(parts) < count // 2:
        return None
    return mash(parts)


def inside(v, t, m, grain, cut):
    if cut is not None:
        ok = np.min(v[t, 2], axis=1) <= cut
        if not ok.any():
            return None
        t = t[ok]
        m = m[ok]
    selected, idx = np.unique(t.ravel(), return_inverse=True)
    return body(v[selected], idx.reshape(-1, 3), m, grain)


def split_litter(v, foliage, base):
    """Keep a detached patch of leaves at the foot out of a tree hull.

    Some tree assets share the very same leaf material on the ground. Do
    not use a fixed canopy height: a hanging willow can reach the surface.
    """
    z = v[foliage, 2] - base
    ground = z.max(axis=1) < 0.23
    if (
        not ground.any()
        or ground.mean() > 0.14
        or z[~ground].min() - z[ground].max() < 0.46
    ):
        ground.fill(False)
    return ground


def tree(v, t, m, leaf, name="", blade=None):
    sp = np.ptp(v, axis=0)
    wide = float(max(sp))
    height = float(sp[2])
    wood = ~leaf[m]
    if np.count_nonzero(~wood) < 12:
        return None
    tall = height > 2.5
    low = float(v[:, 2].min())
    rng = np.random.default_rng(35)
    foliage = t[~wood]
    paint = m[~wood]
    ground = split_litter(v, foliage, low) if tall else np.zeros(len(foliage), bool)
    litter = None
    if ground.any():
        litter = crown(v, foliage[ground], paint[ground], 1.85)
        foliage, paint = foliage[~ground], paint[~ground]
    levels = [6.8, 3.28] if tall else ([2.48, 1.31] if wide < 1.4 else [3.44, 1.8])
    versions = []
    rows = name.startswith("Upright · ")
    mat = name.startswith("Creeper · ")
    fine = name.startswith(SHOOTS)
    drape = name == "Willow"
    for level in (0, 1, 2):
        shape = None
        if fine:
            shape = folded(v, foliage, paint, level, row=rows, mat=mat)
        elif drape:
            shape = willow(v, foliage, paint, level)
        elif level == 0:
            if name in HEDGES:
                shape = hedge(v, foliage, paint)
            else:
                shape = avenue(v, foliage, paint, name)
        single = shape is not None and level == 0
        if shape is not None:
            if level < 2 and (level == 0 or not drape):
                verts, faces, ink = shape
                assert blade is not None and leaf[ink].all()
                shape = verts, faces, blade[ink]
        elif tall:
            args = [(332, 9, 0.06), (118, 8, 0.07), (18, 8, 0.0)][level]
            shape = lobes(v, foliage, paint, rng, *args)
        elif fine and not mat:
            shape = lobes(v, foliage, paint, rng, 10, 8, 0.0)
        if shape is None:
            if level == 2:
                shape = compact(
                    v, foliage, paint, 26 if tall else (11 if wide < 1.4 else 16), rng
                )
            if shape is None:
                shape = crown(v, foliage, paint, levels[level] if level < 2 else 0.61)
        branch = None
        if wood.any():
            p = t[wood]
            b = m[wood]
            if rows or drape:
                # Sparse shoots expose the central leader and the high forks.
                branch = inside(v, p, b, (0.022, 0.058, 0.107)[level], None)
            elif fine and not mat and level == 0:
                branch = v, p, b
            elif single and tall:
                branch = inside(v, p, b, 0.024, None)
            elif single and name in HEDGES:
                branch = inside(v, p, b, 0.017, None)
            elif level == 0:
                branch = inside(v, p, b, 0.069 if tall else 0.049, None)
            elif level == 1 and (tall or wide > 1.6):
                branch = inside(v, p, b, 0.16 if tall else 0.083, low + height * 0.36)
            elif level == 2 and tall:
                # Cluster only stem points below the crown. Resting on the
                # exported foot, with the same bark and basal paint.
                trunk = v[np.unique(p)]
                profile = trunk[trunk[:, 2] < low + min(0.42, height * 0.13)]
                if len(profile) > 3:
                    xy = np.median(profile[:, :2], axis=0)
                    distance = np.linalg.norm(profile[:, :2] - xy, axis=1)
                    r = np.quantile(distance, 0.9)
                    center = np.linalg.norm(v[:, :2] - xy, axis=1)
                    keep = (center <= max(0.06, r * 1.26)) & (
                        v[:, 2] < low + height * 0.57
                    )
                    good = keep[p].all(axis=1)
                    branch = compact(v, p[good], b[good], 19, rng)
                if branch is None:
                    branch = inside(v, p, b, 0.21, low + height * 0.31)
        if branch is not None and len(branch[1]):
            shape = mash([shape, branch])
        if level == 0 and litter:
            shape = mash([shape, litter])
        versions.append(shape)
    return versions


def bounds(p):
    mx = p.max(axis=0)
    mn = p.min(axis=0)
    return (mn + mx) * 0.5, float(np.linalg.norm(mx - mn) * 0.5)


def index(v, t, m, quant):
    # Bitwise welding merges only vertices with the same material.
    # Independent scales retain fine pavement and corner elevations.
    low = v.min(axis=0)
    stop = v.max(axis=0)
    step = 2 ** np.maximum(
        np.ceil(np.log2(np.maximum((stop - low) / 65530, 1.0e-8))),
        np.log2(np.asarray(quant)),
    )
    origin = np.floor(low / step) * step
    vt = np.rint((v - origin) / step)
    assert vt.min() >= 0 and vt.max() < 65536
    buff = np.empty((len(t), 3, 4), "<u2")
    buff[:, :, :3] = vt.astype("<u2")[t]
    buff[:, :, 3] = m[:, None]
    p = buff.view("<u8").reshape(-1, 3)
    valid = (p[:, 0] != p[:, 1]) & (p[:, 1] != p[:, 2]) & (p[:, 0] != p[:, 2])
    if not valid.any():
        return None
    raw, idx = np.unique(p[valid].ravel(), return_inverse=True)
    return (
        raw.view("<u2").reshape(-1, 4),
        idx.reshape(-1, 3).astype("<u4"),
        origin,
        step,
    )


def sorted_faces(verts, ind, step, importance):
    """One index buffer, five nested draw ranges. Never applied to plant
    crowns, people, the name stone or geometric lettering. Keep long edges
    and the silhouette of small frames longer than their area implies.
    """
    tri = verts[ind, :3].astype("f")
    a = (tri[:, 1] - tri[:, 0]) * step
    b = (tri[:, 2] - tri[:, 0]) * step
    area = np.linalg.norm(np.cross(a, b), axis=1)
    span = np.sqrt(np.maximum(np.sum(a * a, axis=1), np.sum(b * b, axis=1)))
    effect = np.maximum(area, span * 0.021) * importance[verts[ind[:, 0], 3]]
    cut = np.array([0.012, 0.094, 0.54, 2.8])
    tier = len(cut) - np.searchsorted(cut, effect)
    counts = np.cumsum(np.bincount(tier, minlength=5))[::-1]
    return ind[np.argsort(tier, kind="stable")], counts.tolist()


def truss_components(v, t, m):
    """Find the original, separately capped solids from Mesh.rod.

    Each part occupies a continuous vertex range. No centreline is inferred
    from a picture or from the point of view of the observing camera.
    """
    left = t.min(axis=1).astype(np.int64)
    right = t.max(axis=1)
    delta = np.bincount(left, minlength=len(v)) - np.bincount(right, minlength=len(v))
    ends = np.flatnonzero(np.cumsum(delta) == 0) + 1
    starts = np.r_[0, ends[:-1]]
    size = ends - starts
    part = np.searchsorted(ends, left, side="right")
    assert np.all(right < ends[part]) and np.array_equal(
        np.bincount(part), 2 * size - 4
    )
    assert np.isin(size, [14, 16, 24, 32, 40]).all()
    _, idx = np.unique(part, return_index=True)
    ink = m[idx]
    assert np.array_equal(ink[part], m)
    return starts, size, ink


def prisms(length, detail):
    """Indices for a reduced ring pair, including both end caps."""
    tri = []
    for j in range(length):
        a = 2 * j
        b = 2 * ((j + 1) % length)
        tri.extend(((a, b, b + 1), (a, b + 1, a + 1)))
    for j in range(1, length - 1):
        tri.extend(((0, 2 * j + 2, 2 * j), (1, 2 * j + 1, 2 * j + 3)))
    faces = np.array(tri, "u4")
    return (
        faces[None, ...] + (np.arange(detail, dtype="u4") * 2 * length)[:, None, None]
    ).reshape(-1, 3)


def south_lattice(v, t, m):
    """Keep the red members even when their individual faces are subpixel.

    Screen-area clipping would erase the entire deep truss and leave two
    disconnected piers. Keep the full near model. At distance, reduce only
    ring azimuth count and faceting of the little round couplers.
    """
    start, size, ink = truss_components(v, t, m)
    assert np.count_nonzero(size == 14) == 2964
    bands = []
    for division in (0, 1):
        parts = []
        for n in (7, 8, 12, 16, 20):
            chosen = size == 2 * n
            pts = v[start[chosen, None] + np.arange(2 * n)].reshape(-1, n, 2, 3)
            color = ink[chosen]
            if n == 8:
                # Four vertically consecutive bands make each coupler.
                rings = pts.reshape(-1, 4, n, 2, 3)
                assert np.max(np.abs(np.diff(rings[:, :, :, 0, 2], axis=1))) < 0.135
                assert np.max(np.abs(rings[:, 1:, :, 0] - rings[:, :-1, :, 1])) < 0.0001
                assert np.equal(color.reshape(-1, 4), color[::4, None]).all()
                low = rings[:, 0, :, 0].mean(axis=1)
                high = rings[:, -1, :, 1].mean(axis=1)
                equator = rings[:, 2, :: (1 + division), 0]
                nodes = np.concatenate((low[:, None], high[:, None], equator), axis=1)
                tri = []
                s = len(equator[0])
                for i in range(s):
                    a = 2 + i
                    b = 2 + (i + 1) % s
                    tri.extend(((0, b, a), (1, a, b)))
                faces = (
                    np.array(tri)[None, ...]
                    + (np.arange(len(nodes)) * (s + 2))[:, None, None]
                )
                parts.append(
                    expand(
                        nodes.reshape(-1, 3),
                        faces.reshape(-1, 3),
                        np.repeat(color[::4], 2 * s),
                    )
                )
                continue
            # Original points in alternating rings. Re-sample the circle in
            # its own plane. This keeps each end and radius on the same axis.
            sides = (5, 3)[division] if n == 7 else (9, 6)[division]
            ctr = pts.mean(axis=1, dtype="f8")
            dx = pts[:, 0] - ctr
            theta = 2 * np.pi / n
            dy = (pts[:, 1] - ctr - dx * np.cos(theta)) / np.sin(theta)
            angle = (2 * np.pi * np.arange(sides) / sides)[:, None, None]
            out = (
                ctr[:, None] + dx[:, None] * np.cos(angle) + dy[:, None] * np.sin(angle)
            )
            assert np.max(np.abs(out.mean(axis=1) - ctr)) < 1e-5
            parts.append(
                expand(
                    out.reshape(-1, 3),
                    prisms(sides, len(out)),
                    np.repeat(color, 4 * sides - 4),
                )
            )
        bands.append(mash(parts))
    return [(v, t, m), *bands]


def sculpt(name, group, faces):
    """Give small triangulated solids their own LOD. Area filtering would
    erase people, lettering, and rocks long before they become subpixel.
    """
    if group.startswith(("57 ", "57b ", "38b ")) and faces > 1200:
        return (0.015, 0.044, 0.099)
    if (
        " · 校名 " in name
        or "校徽" in name
        or name.startswith(("车库题字 · ", "门楣 · ", "藤廊寄梦 · 凹刻"))
    ):
        return (0.004, 0.012, 0.028)
    if name.startswith("题名石 · 岩体"):
        return (0.014, 0.044, 0.095)
    return None


class Scene:
    """Compile already evaluated triangles. All transformations are in metres."""

    def __init__(self, folder, source, library):
        self.folder = Path(folder)
        self.src = source
        self.meta = json.loads(source["manifest"].tobytes())
        materials = self.meta["materials"]
        colors, self.blade = palette(materials)
        self.info = {
            "format": "planes-1",
            "name": self.meta["revision"],
            "sha256": self.meta["sha256"],
            "colors": colors,
            "bundles": [],
        }
        self.leaf = np.array(
            [mat_name(p) in LEAVES or p.get("leaf", False) for p in materials], bool
        )
        self.weight = np.ones(len(materials), dtype="f")
        for i, p in enumerate(materials):
            name = mat_name(p)
            if name in WATER | {
                "grass",
                "path",
                "road",
                "track",
                "court",
                "turf",
                "cycle",
                "verge",
                "pale",
            }:
                self.weight[i] = 35.0
            elif (
                name in GLASS
                or "glass" in name.lower()
                or name
                in {"brick", "brick2", "peachstone", "bookmetal", "red", "redSlip"}
            ):
                self.weight[i] = 3.0
        self.floor = Floor(materials, SCHOOL, library)
        self.deck = Floor(materials, ARBOUR, library)
        self.sun = Light(self.meta["sun"], library)
        self.buffer = io.BytesIO()
        self.rows = []
        self.frozen = defaultdict(list)
        self.stats = Counter()
        self.labels = []
        self.key = ""
        self.folder.mkdir(parents=True, exist_ok=True)
        self.first = True
        self.block = hashlib.sha256()

    def spill(self):
        if not self.rows:
            return
        blob = self.buffer.getvalue()
        packed = zlib.compress(blob, 5)
        with (self.folder / "base.txt").open("wb" if self.first else "ab") as f:
            f.write(base64.b64encode(packed) + b"\n")
        self.first = False
        self.info["bundles"].append((len(blob), self.rows, self.block.hexdigest()))
        self.block = hashlib.sha256()
        self.stats.update(
            raw_bytes=len(blob), compressed_bytes=len(packed), groups=len(self.rows)
        )
        self.rows = []
        self.buffer = io.BytesIO()

    def add(self, v, t, m, instances=None, level=-1, rough=False, sphere=None):
        if not len(t):
            return False
        quant = (
            (1 / 128, 1 / 128, 1 / 512)
            if rough
            else (
                (1 / 512, 1 / 512, 1 / 1024) if instances is None else (1 / 1024,) * 3
            )
        )
        code = index(v, t, m, quant)
        if code is None:
            return False
        xyz, ind, start, step = code
        if level == -1:
            ind, lods = sorted_faces(xyz, ind, step, self.weight)
        else:
            lods = [len(ind)] * 5
        center, radius = sphere or bounds(xyz[:, :3] * step + start)
        n = len(instances) if instances is not None else 0
        self.rows.append(
            [
                len(xyz),
                lods,
                n,
                short(start),
                step.astype(float).tolist(),
                short(center),
                round(radius, 5),
                level,
            ]
        )
        self.labels.append(self.key)
        xyz, ind = reorder(xyz, ind)
        for matrix in (xyz, ind):
            self.block.update(memoryview(matrix).cast("B"))
            self.buffer.write(planar(matrix))
        if ind.nbytes % 4:
            self.buffer.write(b"\0\0")
        if n:
            data = instances.astype("<f4").tobytes()
            self.buffer.write(data)
            self.block.update(data)
        if self.buffer.tell() > 2000000:
            self.spill()
        self.stats.update(vertices=len(xyz), triangles=len(ind))
        for j in range(5):
            if level < 0 or level % 3 == min(2, j):
                self.stats["lod" + str(j)] += lods[j] * max(1, n)
        return True

    def stationary(self, v, t, m, offset, group):
        p = v @ offset[:, :3].T + offset[:, 3]
        h = p[t]
        centers = h.mean(axis=1)
        sz = np.sort(np.ptp(h, axis=1), axis=1)
        include = sz[:, 2] >= 0.012
        context = group.startswith(("10 ", "11 ", "13 ", "12 "))
        if context:
            include &= (sz[:, 2] >= 0.31) & (sz[:, 1] > 0.039)
        # Architectural cells are separate from ground and water. A long
        # roadway crossing multiple cells must not promote every lamp, bush
        # and roof along its path to the closest resolution.
        scale = 24 if not context else 112
        if group.startswith(("01 ", "03 ", "04 ")):
            scale = 60
        levels = np.full(len(t), scale, dtype="i8")
        far = np.maximum.reduce(
            (
                -480 - centers[:, 0],
                centers[:, 0] - 2260,
                -108 - centers[:, 1],
                centers[:, 1] - 1004,
            )
        )
        levels[far > 60] = 184
        levels[far > 450] = 476
        while (expand_cell := sz[:, 2] > levels * 1.10).any():
            levels[expand_cell] *= 4
        tile = np.floor(centers[:, :2] / levels[:, None]).astype("i8")
        keys = tile[:, 0] + tile[:, 1] * 10000 + levels * 100000000
        order = np.argsort(keys, kind="stable")
        order = order[include[order]]
        for part in np.split(order, np.flatnonzero(np.diff(keys[order])) + 1):
            if not len(part):
                continue
            ids, reidx = np.unique(t[part].ravel(), return_inverse=True)
            self.frozen[int(keys[part[0]])].append(
                (p[ids], reidx.reshape(-1, 3), m[part])
            )

    def go(self):
        start = time.monotonic()
        instances = self.src["instances"]
        members = defaultdict(list)
        for x in instances:
            members[int(x[0])].append(x[1:].reshape(3, 4))
        assert len(instances) == self.meta["instances"] and len(members) == len(
            self.meta["geometry"]
        )
        for j, g in enumerate(self.meta["geometry"]):
            v, t, m = (self.src[k + str(j)] for k in "vtm")
            name = g["name"]
            group = g["group"]
            trans = np.array(members[j], "f")
            self.key = name
            assert len(v) == g["vertices"] and len(t) == len(m) == g["triangles"]
            if j % 300 == 0:
                print("MESH", j, round(time.monotonic() - start, 1), name, flush=True)
            # Movement uses the original low-level faces including trunk
            # footprints, never a coarse convex envelope of an entire canopy.
            self.floor.batch(v, t, m, group, name, trans, self.leaf)
            self.deck.batch(v, t, m, group, name, trans, self.leaf)
            self.sun.batch(v, t, m, trans, self.leaf)
            grades = None
            layer = 0
            if name == "长虹揽月 · 红色空间网架":
                grades = south_lattice(v, t, m)
                layer = 6
                self.stats["lattice_members"] += 2964
            elif name.startswith(NAMES) and len(t) > 360 and self.leaf[m].any():
                grades = tree(v, t, m, self.leaf, name, self.blade)
            if not grades and name.startswith(("老藤", "Twining · ", "藤梢 · ")):
                v, t, m = body(v, t, m, 0.026)
            fine = sculpt(name, group, len(t))
            if grades is None and fine:
                layer = 3
                grades = [body(v, t, m, r) for r in fine]
                if min(len(b) for _, b, _ in grades) < 4:
                    grades = None
            if grades:
                sphere = bounds(v)
                for k, buf in enumerate(grades):
                    assert self.add(*buf, trans, layer + k, sphere=sphere)
                self.stats[
                    {
                        0: "plant_instances",
                        3: "sculpt_instances",
                        6: "lattice_instances",
                    }[layer]
                ] += len(trans)
            elif len(trans) > 4:
                self.add(v, t, m, trans)
            else:
                for transform in trans:
                    self.stationary(v, t, m, transform, group)
        self.floor.finish(self.folder)
        self.deck.finish(self.folder, "deck")
        self.sun.finish(self.folder)
        for key in sorted(self.frozen):
            buf = mash(self.frozen.pop(key))
            self.key = f"Area {key}"
            self.add(*buf, rough=key >= 10000000000)
        self.spill()
        self.stats["source_instances"] = len(instances)
        self.stats["source_meshes"] = len(members)
        self.info["counts"] = dict(self.stats)
        (self.folder / "view.json").write_text(
            json.dumps(self.info, separators=(",", ":"), allow_nan=False)
        )
        (self.folder / "index.json").write_text(
            json.dumps(self.labels, ensure_ascii=False)
        )
        print("STATS", self.stats, round(time.monotonic() - start, 1), flush=True)
