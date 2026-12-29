"""Grow continuous, fluted trunks on the instanced Xiasha trees.

Preserve the fitted branch axes and all instancing transforms. Each template
is warped as a whole, including its branch junctions and the veins' vertices.
Only trunk geometry is replaced. The compact public kit stays independent.
"""

from math import cos, sin, pi, tau
import numpy as np
from scipy.interpolate import PchipInterpolator
from mesh import Builder

SPECIES = {
    "Willow": "willowBark",
    "Ginkgo": "cedarBark",
    "Camphor": "kamBark",
    "Maple": "planeBark",
    "Tree 0": "planeBark",
    "Tree 1": "kamBark",
    "Tree 2": "cedarBark",
    "Tree 3": "kamBark",
}


def key(name):
    return SPECIES.get(name, SPECIES.get(name.split(" ")[0]))


def old_stem(v, n, row, group):
    """First rings are non-interleaved rods in the original local template."""
    rings = v[row : row + 2 * group * n].reshape(group, n, 2, 3)
    centre = rings.mean(axis=1)
    r = np.linalg.norm(rings - centre[:, None], axis=-1).mean(axis=1)
    assert np.max(np.abs(centre[1:, 0] - centre[:-1, 1])) < 0.0001
    axis = np.vstack([centre[:, 0], centre[-1, 1]])
    width = np.r_[r[:, 0], r[-1, 1]]
    assert 0.1 < width[0] < 0.32 and np.all(np.diff(axis[:, 2]) > 0)
    return axis, width


def ridged(b, axis, r, mat, rng):
    """Vary curvature at the root collar. Relief continues through the buttress."""
    z = axis[:, 2]
    h = PchipInterpolator(z, np.column_stack((axis[:, :2], r)))
    grid = np.unique(np.r_[z, np.arange(0.0, 0.566, 0.067), np.arange(0.66, z[-1], 0.178)])
    lr = h(grid)
    a0 = rng.uniform(0.0, tau)
    lobes = int(rng.integers(5, 9))
    order = 40
    scars = []
    for i in range(3):
        z0 = rng.uniform(0.69, 2.67)
        scars.append((z0, rng.uniform(0, tau), rng.uniform(0.024, 0.063)))
    points = []
    for level, (x, y, width) in zip(grid, lr):
        u = max(0.0, level)
        root = np.exp(-u * 5.63)
        flute = np.exp(-u * 0.862) * 0.071 + 0.0215
        for j in range(order):
            a = tau * j / order
            lobe = max(0.0, cos(a * lobes + a0 - 0.38 * u + 0.42 * sin(a * 3.0))) ** 2.28
            d = 1.0 + 0.046 * cos(2.0 * a + a0 + 0.556 * u) + 0.036 * sin(a * 3.0 + 0.27 * u)
            d += root * (0.063 + 0.716 * lobe) + flute * cos(a * lobes - 0.55 * u)
            d += 0.024 * sin(11 * a + 0.66 * u) + 0.011 * sin(17 * a - 0.423 * u + a0)
            for z0, ang, size in scars:
                dz = (level - z0) / (size * 1.86)
                arc = np.sin(0.5 * (a - ang)) * 2.0 * width / size
                d += 0.097 * np.exp(-0.5 * (arc**2 + dz**2))
            distance = d * width
            points.append((x + cos(a) * distance, y + sin(a) * distance, level))
    b.v.extend(points)
    for i in range(len(grid) - 1):
        for j in range(order):
            a = i * order + j
            k = i * order + (j + 1) % order
            b.face((a, k, k + order, a + order), mat)
    smooth = len(b.f)
    b.face(range(order - 1, -1, -1), mat)
    b.face(range(len(points) - order, len(points)), mat)
    # Short old pruning scars instead of regular pairs of perfectly flat cuts.
    for z0, a, size in scars:
        x, y, r0 = h(z0)
        side = np.array((cos(a), sin(a), 0.0))
        d = np.array((x, y, z0))
        src = d + side * r0 * 0.76
        end = d + side * r0 * 1.128 + [0, 0, size * 0.522]
        b.rod(src, end, size * 1.24, mat, 14, size)
        b.rod(end - side * 0.002, end + side * 0.003, size * 0.891, "timber", 12, size * 0.714)
    return smooth


def fit(kit):
    changed = []
    for idx, (layer, name, tags, mats) in enumerate(kit.info["objects"]):
        mat = key(name)
        if not mat or layer != "MASTER":
            continue
        ident = str(idx)
        v, i, o, f = [kit.data[letter + ident] for letter in "viof"]
        # Root rods on the avenue are replaced by broad, tapering flutes.
        street = name.startswith(("Maple ", "Ginkgo ", "Camphor "))
        n, stacks = (14, 11) if street else (16, 4)
        start = 9 * (10 + 8) * 2 if street else 0
        cut = stacks * (n + 2) + (9 * (10 + 8 + 4) if street else 0)
        remove = start + n * stacks * 2
        assert (f[:cut] == mats.index("bark")).all()
        assert i[o[cut] :].min() == remove and i[: o[cut]].max() == remove - 1
        centres, radii = old_stem(v, n, start, stacks)
        seed = 1711 + sum((k + 2) * ord(l) for k, l in enumerate(name))
        rng = np.random.default_rng(seed)
        b = Builder(kit, layer, name, tags)
        b.ma = {m: k for k, m in enumerate(mats)}
        count = ridged(b, centres, radii, mat, rng)
        mats[:] = list(b.ma)
        verts = np.concatenate((np.asarray(b.v, dtype="f"), v[remove:]))
        old = i[o[cut] :] + (len(b.v) - remove)
        loops = np.concatenate((np.asarray(b.i, dtype="i"), old))
        off = np.r_[np.asarray(b.off, dtype="i"), o[cut:] - o[cut] + len(b.i)]
        faces = np.r_[np.asarray(b.f, dtype="i"), f[cut:]]
        # Large scaffold limbs share the trunk's bark, not the cost of
        # triplanar displacement on every 2 mm terminal branch.
        sz = np.diff(np.r_[off, len(loops)])
        candidates = np.flatnonzero((faces == b.ma["bark"]) & (sz >= 6))
        curved = name in getattr(kit, "boughs", {})
        if len(candidates) and not curved:
            stem = verts[loops[off[candidates]]]
            axis = verts[loops[off[candidates] + sz[candidates] // 2]]
            caps = candidates[np.linalg.norm(stem - axis, axis=1) > 0.057]
            first = caps[np.isin(caps + 1, caps) & ~np.isin(caps - 1, caps)]
            for a in first:
                stop = a + 2 + sz[a]
                if np.all(faces[a:stop] == b.ma["bark"]):
                    faces[a:stop] = b.ma[mat]
        x, y, z = verts.T
        strength = 0.883 if street else 0.532
        angle = rng.uniform(0.0, tau)
        k = np.maximum(0.0, z)
        phase = rng.uniform(-0.65, 0.65)
        wx = strength * (0.057 * np.sin(k * 1.938) + 0.089 * np.sin(k * 0.691) + 0.018 * k)
        wy = strength * 0.089 * (np.sin(1.26 * k + phase) - np.sin(phase))
        x += wx * cos(angle) - wy * sin(angle)
        y += wx * sin(angle) + wy * cos(angle)
        # An uneven crown profile. Limit high-frequency bending near grade.
        if street:
            rise = np.clip((z - 3.1) * 0.242, 0.0, 1.0)
            z += rise * (0.134 * np.sin(x * 2.0 + angle) + 0.148 * np.cos(y * 1.87 - angle))
            x += rise * 0.127 * np.sin(0.713 * y + 0.24 * z)
        if curved:
            from boughs import after_warp

            after_warp(kit, name, verts, len(b.v) - remove)
            tags["curved_limb"] = True
        assert loops.min() == 0 and loops.max() + 1 == len(verts) and len(faces) == len(off)
        for letter, data in zip("viof", (verts, loops, off, faces)):
            kit.data[letter + ident] = data
        tags["smooth_stem"] = count
        changed.append(name)
    assert len(changed) == 11, changed
    kit.info["cortex"] = changed
    print("STEMS", len(changed), changed, flush=True)
