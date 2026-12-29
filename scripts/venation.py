"""Per-leaf coordinates and a small linear botanical texture atlas.

All shapes are generated from scratch. Pigment, venation and ageing vary
across one blade and fade smoothly to neutral outside the chart. Texture
placement follows the actual folded triangles rather than a projection
through the crown. The NPZ stores unambiguous vertex coordinates as uint16.
"""

from hashlib import sha256
from io import BytesIO

import numpy as np
from boulevard_trees import PALETTE
from leafwork import MODELS
from PIL import Image
from scipy.ndimage import gaussian_filter

SIZE = 512
MATERIALS = set(PALETTE) | {
    "leaf",
    "shade",
    "spring",
    "olive",
    "sunleaf",
    "pine",
    "willow",
    "wine",
    "bloom",
}


def cell(kind, version):
    r = np.random.default_rng(1961 + kind * 163 + version)
    u = (np.arange(SIZE, dtype=np.float32) + 0.5) / SIZE
    x, y = np.meshgrid((u - 0.5) * 2.32, (u - 0.06) / 0.88)

    def noise(length):
        field = gaussian_filter(r.normal(size=x.shape).astype("f"), length, mode="wrap")
        return field / max(1e-6, float(field.std()))

    tissue = noise(4.7)
    broad = noise(22.3)
    tooth = noise(0.77)
    base = x + 0.012 * np.sin(5 * y + version) * np.sin(np.pi * y)
    side = np.abs(base)
    a = np.arctan2(base * 0.528, np.maximum(0.01, y))
    if kind == 1:
        # Five principal veins of a lobed maple-type blade.
        rays = np.array([-0.992, -0.628, 0, 0.618, 0.977], dtype="f")
        ray = rays[np.abs(a[..., None] - rays).argmin(axis=-1)]
        side = np.abs(np.sin(a - ray)) * np.hypot(base * 0.528, y) * 1.92
    if kind == 2:
        # Successive forks of the fine, radiating veins on a fan.
        vein = np.zeros_like(y)
        for level, limit in enumerate((0, 0.226, 0.542, 0.766)):
            f = (a * 1.873 + 0.0082 * tissue + 0.015 * y) * (1 << level)
            rib = np.exp(-((np.sin(f * 7.33) * 5.21) ** 2))
            vein = np.maximum(vein, rib * np.clip((y - limit) * 42, 0, 1) * 0.74)
        edge = np.hypot(0.532 * x, y)
        bed = 0.053 * np.cos(181 * a + 0.253 * tissue)
    else:
        # Each lateral arc joins the midrib and gives off fine tertiary veins.
        extent = (1 - y * 0.61).clip(0.22, 1)
        mid = np.exp(-((side / (0.019 * extent + 0.0035)) ** 2))
        prop = y - 0.162 * side - 0.059 * side**2 + 0.0058 * tissue + 0.0061 * broad
        per = (7.63 + 0.291 * version + (3.84 if kind == 3 else 0)) * np.pi
        lateral = np.exp(-((np.sin(per * prop + 0.407 * (base > 0)) * 8.63) ** 2))
        curl = np.sin((side + 0.551 * y) * 67.0 + 0.785 * tissue)
        fine = np.exp(-((curl * 3.3) ** 2)) * np.abs(np.sin(per * prop))
        vein = np.maximum(mid, lateral * 0.62 * np.clip(1 - side * 0.812, 0.16, 1)) + 0.164 * fine
        bed = 0.025 * np.sin(2 * per * prop + 0.407 * (base > 0))
        edge = np.hypot(base * 0.97, (y - 0.524) * 1.834)
    # Pigment variation inside the blade and scattered oxide spots.
    margin = np.clip((edge - 0.799 + 0.023 * broad + 0.015 * tissue) * 4.87, 0, 1)
    spot = np.clip((0.79 * tooth + 0.72 * tissue + 0.781 * broad - 2.81) * 0.642, 0, 1)
    dry = np.clip(
        margin * (0.16 + 0.126 * version) + spot * 0.787 + 0.104 * np.maximum(0, broad - 0.328), 0, 1
    )
    value = (
        0.487
        + 0.069 * broad
        + 0.044 * tissue
        + 0.028 * tooth
        + bed
        - 0.041 * margin
        + 0.081 * vein
        + 0.061 * (version - 1.5)
    )
    wing = np.minimum(np.minimum(1.16 - np.abs(x), y + 0.067), 1.067 - y)
    fade = np.clip((wing - 0.013) * 25, 0, 1)
    return np.stack([(0.5 + (value - 0.5) * fade), vein * fade, dry * fade], axis=-1)


def atlas(kit):
    canvas = np.empty((4 * SIZE, 4 * SIZE, 3), dtype="uint8")
    for k in range(4):
        for i in range(4):
            a = cell(k, i)
            canvas[k * SIZE : (k + 1) * SIZE, i * SIZE : (i + 1) * SIZE] = np.rint(
                255 * a.clip(0, 1)
            ).astype("uint8")
    stream = BytesIO()
    Image.fromarray(canvas[::-1]).save(stream, format="PNG", compress_level=3)
    raw = stream.getvalue()
    kit.data["leafMap" if kit.info.get("edition", 0) >= 48 else "veins"] = np.frombuffer(
        raw, dtype="uint8"
    )
    return dict(
        width=4 * SIZE,
        height=4 * SIZE,
        sha256=sha256(raw).hexdigest(),
        channels=["pigment", "venation", "age"],
        rows=["broadleaf", "palmate", "fan", "linear"],
    )


def fan(n):
    return [[i, (i + 1) % n, n] for i in range(n)]


def simple(n):
    return [[0, i, i + 1] for i in range(1, n - 1)]


def fork():
    # Same vertex order as leafwork.blade. The tip is shared by both sides.
    coords = [(0, 0)]
    for row, w in ((0.145, 0.53), (0.349, 0.894), (0.586, 1), (0.775, 0.72), (0.922, 0.287)):
        coords.extend([(k * w, row) for k in (-1, 0, 1)])
    coords.append((0, 1))
    index = []
    for k in (1, 2):
        index.append([0, k, k + 1])
        for i in range(k, k + 12, 3):
            index.append([i, i + 3, i + 4, i + 1])
        index.append([k + 12, 16, k + 13])
    return coords, index


FOLDED = [(0, 0), (-1, 0.49), (0, 1), (1, 0.47)]
CREASE = [[0, 2, 1], [0, 3, 2]]
TIP = [(-0.672, 0.181), (-0.669, 0.762), (0.672, 0.181), (0.669, 0.762)]
BLADE = [[0, 2, 1], [0, 1, 4], [1, 2, 5], [0, 3, 2], [0, 6, 3], [3, 7, 2]]


def patterns(title):
    if title.startswith("Helianthus "):
        from heliotrope import topology

        grid = [(0, 0)]
        for u, spread in ((0.086, 0.71), (0.309, 1), (0.49, 0.85), (0.702, 0.47), (0.808, 0.321)):
            grid.extend([(j * spread, u) for j in (-1, 0, 1)])
        yield 0, [*grid, (0, 1)], list(topology())
    elif title.startswith("Bentgrass "):
        yield (
            3,
            [(-0.86, 0), (0.86, 0), (0.476, 0.68), (-0.449, 0.69), (0, 1)],
            [[0, 1, 2, 3], [2, 4, 3]],
        )
    elif title in MODELS or title.startswith(("Wisteria ", "Upright · ", "Creeper · ", "Windward · ")):
        yield 0, *fork()
    elif title.startswith("Ginkgo "):
        yield 2, [(0, 0), (-0.99, 0.821), (-0.129, 1), (0.235, 0.989), (0.961, 0.77)], simple(5)
    elif title.startswith("Maple "):
        yield (
            1,
            [
                (0, 0),
                (-0.74, 0.229),
                (-0.539, 0.411),
                (-1, 0.631),
                (-0.315, 0.584),
                (0, 1),
                (0.346, 0.617),
                (0.968, 0.597),
                (0.498, 0.404),
                (0.755, 0.261),
                (0, 0.398),
            ],
            fan(10),
        )
        yield (
            1,
            [(0, 0), (-0.956, 0.447), (-0.295, 0.611), (0, 1), (0.313, 0.592), (0.946, 0.474)],
            simple(6),
        )
    elif title.startswith("Camphor "):
        yield (
            0,
            [(0, 0), (-0.821, 0.291), (-1, 0.627), (0, 1), (0.981, 0.546), (0.745, 0.284), (0, 0.521)],
            fan(6),
        )
        yield 0, FOLDED, CREASE
    elif title in ("Tree 0", "Tree 1", "Tree 2", "Tree 3", "Willow"):
        yield (3 if title == "Willow" else 0), FOLDED + TIP, BLADE
    elif title == "Verge":
        yield 3, [(-0.79, 0), (0.79, 0), (0, 1)], [[0, 1, 2]]
    elif title in (
        "Standard laurel",
        "Box",
        "Fringe",
        "Chartreuse",
        "Claret",
        "Goldtip",
    ) or title.startswith(
        ("Phlox ", "Tree line ", "Spring flush ", "Myrtle ", "Loropetalum ", "Euonymus ")
    ):
        yield 0, FOLDED, CREASE


def chart(name, mats, idx, kit):
    templates = list(patterns(name))
    if not templates:
        return
    key = str(idx)
    vert, loop, off, face = (kit.data[c + key] for c in "viof")
    length = np.diff(np.r_[off, len(loop)])
    mask = np.isin(face, [j for j, m in enumerate(mats) if m in MATERIALS])
    uv = np.full((len(vert), 2), 137, dtype=np.uint16)
    counts = [0, 0, 0, 0]
    r = np.random.default_rng(int.from_bytes(sha256(name.encode()).digest()[:4], "little"))
    for species, points, template in templates:
        coords = np.asarray(points, dtype=np.float32)
        layout = np.concatenate(template)
        n = len(template)
        # Only match a complete polygon fan with a single material. The larger
        # crowns store the extra four shoulders in a second index range.
        candidates = np.flatnonzero(mask & (length == len(template[0])))
        candidates = candidates[
            (candidates <= len(off) - n) & (off[candidates] + len(layout) <= len(loop))
        ]
        if not len(candidates):
            continue
        start = off[candidates]
        anchors = loop[start]
        ok = (loop[start + 1] == anchors + layout[1]) & (loop[start + 2] == anchors + layout[2])
        candidates = candidates[ok]
        start = off[candidates]
        if not len(start):
            continue
        raw = loop[start[:, None] + np.arange(len(layout))]
        ids = raw[:, np.unique(layout, return_index=True)[1]]
        ok = np.all(ids[:, layout] == raw, axis=1)
        ok &= np.all(length[candidates[:, None] + np.arange(n)] == list(map(len, template)), axis=1)
        ok &= np.all(face[candidates[:, None] + np.arange(n)] == face[candidates, None], axis=1)
        ids = ids[ok]
        if not len(ids):
            continue
        hits = candidates[ok, None] + np.arange(n)
        assert mask[hits].all() and len(np.unique(hits)) == hits.size, name
        mask[hits] = False
        counts[species] += len(ids)
        variant = r.integers(0, 4, size=(len(ids), 1))
        uv[ids, 0] = np.rint((0.5 + coords[:, 0] / 2.32 + variant) * 65535 / 4).astype("uint16")
        uv[ids, 1] = np.rint((0.06 + coords[:, 1] * 0.88 + species) * 65535 / 4).astype("uint16")
    if sum(counts):
        kit.data["botany" + key] = uv
        return dict(blades=counts, unmapped_faces=int(mask.sum()), vertices=len(uv))


def install(kit):
    m = atlas(kit)
    entries = {}
    for idx, (layer, title, _, materials) in enumerate(kit.info["objects"]):
        if layer == "MASTER":
            t = chart(title, materials, idx, kit)
            if t:
                entries[title] = t
    m["masters"] = entries
    m["total_blades"] = sum(sum(t["blades"]) for t in entries.values())
    assert m["total_blades"] > 200000
    kit.info["veins"] = m
    print("FOLIAGE", m["total_blades"], len(entries), m["sha256"], flush=True)
