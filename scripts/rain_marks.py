"""External, offline baking of scale UVs and architectural exposure masks.

Identify upright wall quads and rain sources in the *assembled kit* including
turned instances. Deposit drip events from nearby window corners, ledges and
metal sections. Integrate a leaky vertical flow field independently inside each
wall. It is an artistic approximation of surface exposure, not a measured map.
"""

import io
import json
from collections import defaultdict
from math import cos, sin
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.signal import lfilter
from scipy.spatial import cKDTree
from surface_classes import BRICK, GLASS, GROUND, RAIN_SOURCES, RECEIVERS

UV = "Course · metres"
RAIN = "Water · runoff"
# Offset from the image border; reserve the first texel for no exposure.
PAD = 4
WIDTH = 6144


def rotate(a):
    return np.array([[cos(a), sin(a), 0], [-sin(a), cos(a), 0], [0, 0, 1]])


def basis(xyz, offsets):
    # Use the longest horizontal projection for vertical façades. Z naturally
    # coincides across floors; never divide by width or stretched bbox size.
    p = xyz[offsets]
    n = np.cross(xyz[offsets + 1] - p, xyz[offsets + 2] - p)
    n /= np.maximum(1e-11, np.linalg.norm(n, axis=1))[:, None]
    front = np.hypot(n[:, 0], n[:, 1])
    u = np.stack([-n[:, 1], n[:, 0], np.zeros(len(n))], axis=1)
    u /= np.maximum(1e-10, front)[:, None]
    u[front < 0.005] = [1, 0, 0]
    v = np.cross(n, u)
    v[front < 0.005] = [0, 1, 0]
    return n, u, v


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def read_faces(kit):
    placements = defaultdict(list)
    for _, key, xyz, scale, a, _ in kit.info["instances"]:
        placements[key].append((xyz, scale, a))
    springs = []
    fields = []
    stats = defaultdict(int)
    geom = kit.data
    for j, (layer, label, tags, mats) in enumerate(kit.info["objects"]):
        master = layer == "MASTER"
        if not (set(mats) & (RECEIVERS | GROUND | GLASS | RAIN_SOURCES)):
            continue
        ix = str(j)
        pts, idx, off, mat = [geom[k + ix] for k in "viof"]
        nverts = np.diff(np.r_[off, len(idx)])
        xyz = pts[idx].astype("float64")
        normals, u, v = basis(xyz, off)
        # Metric coordinates for all faces including sills and turned returns.
        if set(mats) & (
            RECEIVERS | (GROUND - {"roof", "slate", "soil", "roofRepair", "rooftile", "greenroof"})
        ):
            uv = np.empty((len(idx), 2), dtype="<f4")
            for d, tan in enumerate([u, v]):
                uv[:, d] = dot(xyz, np.repeat(tan, nverts, axis=0))
            if tags.get("arc_courses"):
                from library_gallery import unwrap

                kit.info["stack_loops"] = unwrap(xyz, normals, nverts, uv)
            assert np.isfinite(uv).all()
            geom["course" + ix] = uv
            stats["objects"] += 1
            stats["loops"] += len(uv)
        if layer.startswith(("03", "04", "10", "11", "12", "13", "40", "50", "60", "80")):
            continue
        # Only planar quads whose edges are aligned vertically and horizontally.
        ids = np.nonzero((nverts == 4) & (abs(normals[:, 2]) < 0.002))[0]
        if not len(ids):
            continue
        corners = off[ids, None] + np.arange(4)
        p = xyz[corners]
        xu = dot(p, u[ids, None, :])
        zz = p[:, :, 2]
        w = np.ptp(xu, axis=1)
        h = np.ptp(zz, axis=1)
        regular = (
            np.abs(np.abs(xu - xu.mean(axis=1)[:, None]) * 2 - w[:, None]).max(axis=1) < 0.004
        ) & (np.abs(np.abs(zz - zz.mean(axis=1)[:, None]) * 2 - h[:, None]).max(axis=1) < 0.004)
        ids_material = mat[ids]

        def role(group):
            return np.array([key in group for key in mats])[ids_material]

        pane = role(GLASS) & (h > 0.35) & (w > 0.195) & (w < 9.5)
        small = role(RAIN_SOURCES) & (h > 0.042) & (h < 0.34) & (w > 0.356) & (w <= 13.531)
        metal = (
            role({"steel", "railgrey", "silver", "zinc", "alloy"})
            & (h > 0.461)
            & (w < 0.22)
            & (w > 0.032)
        )
        eligible = regular & (pane | small | metal)
        if eligible.any():
            pos = p[eligible].mean(axis=1)
            pos[:, 2] = zz[eligible].min(axis=1)
            norms = normals[ids[eligible]]
            material = np.stack([w[eligible], pane[eligible], metal[eligible]], axis=1)
            if master:
                for origin, scale, theta in placements[label]:
                    # Instances with a nonuniform scale are not ordinary bays.
                    if not np.isscalar(scale):
                        continue
                    rot = rotate(theta)
                    change = material.copy()
                    change[:, 0] *= scale
                    springs.append(np.c_[origin + scale * (pos @ rot), norms @ rot, change])
            else:
                springs.append(np.c_[pos, norms, material])
        if master:
            continue
        mask = regular & role(RECEIVERS) & (w > 0.712) & (h > 0.591) & (w * h > 1.21)
        if not mask.any():
            continue
        isbrick = role(BRICK)
        for k in np.nonzero(mask)[0]:
            # Spend more texels on the independently modelled landmarks.
            detail = (
                layer.startswith(("20", "21", "22", "23", "24", "30a", "30b", "30c", "30d", "31a"))
                or isbrick[k]
                and layer != "30 · 教研 | Faculty"
            )
            ppm = 12.25 if detail else 6.95 if w[k] * h[k] > 35 else 8.75
            fields.append(
                (j, corners[k], p[k].mean(axis=0), normals[ids[k]], u[ids[k]], w[k], h[k], ppm, master)
            )
    return np.concatenate(springs), fields, stats


def pack(fields):
    def cell(f):
        return np.ceil(np.array(f[5:7]) * f[7]).astype(int) + 2 * PAD

    rects = [cell(f) for f in fields]
    order = sorted(range(len(fields)), key=lambda k: (-rects[k][1], -rects[k][0]))
    ledges = []
    loc = [None] * len(fields)
    total = 2
    for k in order:
        w, h = rects[k]
        assert w < WIDTH - 2
        for r in ledges:
            if r[0] + w <= WIDTH and h <= r[2]:
                break
        else:
            r = [2, total, h]
            ledges.append(r)
            total += h
        loc[k] = (r[0] + PAD, r[1] + PAD, w - 2 * PAD, h - 2 * PAD)
        r[0] += w
    return loc, int(np.ceil(total / 32) * 32)


def paint(kit):
    springs, fields, stats = read_faces(kit)
    tree = cKDTree(springs[:, :3])
    rng = np.random.default_rng(210812)
    events = []
    # Store one pair per corner of a wall, zero area at a shared clean texel
    # everywhere else. Sparse representation avoids an extra campus-sized NPZ.
    corners = defaultdict(list)
    coords = defaultdict(list)
    for index, field in enumerate(fields):
        j, loops, centre, normal, tangent, w, h, ppm, master = field
        nx, ny = np.ceil(np.array([w, h]) * ppm).astype(int)
        sample = springs[
            tree.query_ball_point(
                centre, np.hypot(w * 0.5 + 3.1, h * 0.5 + 1.8) + 0.3, return_sorted=True
            )
        ]
        if not len(sample):
            continue
        rel = sample[:, :3] - centre
        a = rel @ tangent + w * 0.5
        b = rel[:, 2] + h * 0.5
        setback = rel @ normal
        # Reject inside faces and neighbouring blocks. Slightly recessed panes
        # can lie behind the edge of a real reveal.
        valid = (
            ((sample[:, 3:6] @ normal) > 0.971)
            & (a > -0.5 * sample[:, 6])
            & (a < w + 0.5 * sample[:, 6])
            & (b > 0.06)
            & (b < h + 1.276)
            & (setback > -0.094)
            & (setback < 0.949)
        )
        if not valid.any():
            continue
        a, b = a[valid], b[valid]
        span, pane, iron = sample[valid, 6:].T
        strength = rng.uniform(0.43, 1.52, len(span)) * (0.71 + 0.41 * pane + iron * 0.315)
        px = np.r_[(a - span * 0.467), (a + span * 0.467)]
        py = np.tile(b, 2)
        scale = (
            np.tile(strength, 2) * rng.uniform(0.313, 1.341, len(px)) * np.exp(-np.maximum(py - h, 0))
        )
        ok = (px >= 0) & (px <= w)
        if not ok.any():
            continue
        ix = np.floor(px[ok] * (nx / w)).astype(int).clip(0, nx - 1)
        iy = np.floor(py[ok] * (ny / h)).astype(int).clip(0, ny - 1)
        amplitude = scale[ok]
        events.append((index, ppm, ix, iy, amplitude, np.tile(iron, 2)[ok]))
    active = [fields[e[0]] for e in events]
    loc, height = pack(active)
    assert height < 12288, height
    print("WALLS", len(fields), len(springs), WIDTH, height, flush=True)
    sheet = np.zeros((height, WIDTH, 3), dtype=np.uint8)
    # Every receiver has its own gravity pass. Padding prevents dark streaks
    # from a different wall when Cycles bilinearly samples the packed sheet.
    for (x, y, nx, ny), (index, ppm, ix, iy, amp, metal) in zip(loc, events):
        j, loops = fields[index][:2]
        four = kit.data["course" + str(j)][loops].astype(float)
        assert np.all(np.ptp(four, axis=0) > 0.001)
        unit = (four - np.min(four, axis=0)) / np.ptp(four, axis=0)
        corners[j].extend(loops)
        coords[j].extend((unit * (nx, ny) + (x, y)) / (WIDTH, height))
        layer = np.zeros((ny, nx, 3), dtype=np.float32)
        np.add.at(layer[:, :, 0], (iy, ix), amp)
        np.add.at(layer[:, :, 1], (iy, ix), amp * (metal * 0.81 + 0.13))
        np.add.at(layer[:, :, 2], (iy, ix), amp)
        # causal exponential kernels for runoff, iron bloom and contact shade
        for k, reach in enumerate((1.089, 1.75, 0.211)):
            decay = np.exp(-1 / (reach * ppm))
            layer[::-1, :, k] = lfilter([1], [1, -decay], layer[::-1, :, k], axis=0)
        layer = gaussian_filter(layer, (0.56, 0.48, 0), mode="nearest")
        layer[:, :, 2] = gaussian_filter(layer[:, :, 2], (0.86, 1.47))
        sheet[y : y + ny, x : x + nx] = np.uint8(
            np.rint(255 * (1 - np.exp(-layer * [1.03, 0.865, 2.8])))
        )
    for j in coords:
        kit.data["rainLoop" + str(j)] = np.array(corners[j], dtype="<i4")
        kit.data["rainCoord" + str(j)] = np.array(coords[j], dtype="<f4")
    buf = io.BytesIO()
    # First scanline of a PNG is at the top, UV origin is at the bottom.
    Image.fromarray(sheet[::-1]).save(buf, format="PNG", compress_level=2)
    kit.data["runoff"] = np.frombuffer(buf.getvalue(), dtype="uint8")
    kit.info["runoff"] = dict(
        stats,
        width=WIDTH,
        height=height,
        receivers=len(fields),
        exposed=len(events),
        events=sum(len(e[2]) for e in events),
        mask_bytes=buf.tell(),
        exposed_m2=round(float(sum(q[5] * q[6] for q in active)), 2),
    )
    print("RUNOFF", kit.info["runoff"], flush=True)
    return kit.info["runoff"]


if __name__ == "__main__":
    import sys

    from mesh import Kit

    k = Kit()
    with np.load(Path("scratch") / (sys.argv[1] + ".npz"), allow_pickle=False) as f:
        k.info = json.loads(f["manifest"].tobytes())
        k.data = {key: f[key] for key in f.files if key != "manifest"}
    paint(k)
    Path("scratch/runoff-check.png").write_bytes(k.data["runoff"].tobytes())
