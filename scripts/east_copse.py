"""An inferred outer belt to the southeast grove, independent of the old seed.

Local 0056 frame 14 and 0057 frames 14/515. The large change of baseline
constrains the side of the road and relative canopy height, not individual
tree locations. The two viewing rays intersect *bands* of possible crowns.
Map and planting constraints decide which soil patches can support a trunk.
"""

from collections import Counter
from math import cos, sin, tau
from random import Random

from green_edge import BEDS, CROWN, ESTIMATE
from shapely import Point, Polygon

ZONE = Polygon(
    [
        (111, 116),
        (161, 114),
        (225, 128),
        (300, 169),
        (335, 225),
        (270, 246),
        (211, 253),
        (168, 223),
        (135, 184),
        (105, 145),
    ]
)
NAME = "东南林地"


def plant(kit, existing, brush, near, put, free, barrier, heights, structures, pitches):
    rng = Random(74414515)
    forest = []
    counts = Counter()
    prior = sum(
        ZONE.contains(Point(x, y)) for items in existing.values() for x, y in items
    )
    widths = {}
    for i, (group, name, _, _) in enumerate(kit.info["objects"]):
        if group == "MASTER" and name in heights:
            v = kit.data["v" + str(i)]
            widths[name] = float((v[:, :2] ** 2).sum(axis=1).max() ** 0.5)
    prototypes = ["Camphor 0", "Camphor 1", "Tree 0", "Tree 1", "Tree 2", "Tree 3"]
    # Sample a coarse upper tier first, then fill unoccupied roots. Taller
    # trees occur in groups with a slowly changing height along the slope.
    x0, y0, x1, y1 = ZONE.bounds
    for tier in (0, 1):
        for _ in range(8500):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if near(existing, x, y, 5.89 if tier == 0 else 4.16) or near(
                brush, x, y, 0.92
            ):
                continue
            p = Point(x, y)
            if not ZONE.contains(p) or barrier.intersects(p) or not free(x, y, 1.512):
                continue
            key = rng.choice(prototypes)
            h = rng.uniform(12.5, 15.6) if tier == 0 else rng.uniform(8.7, 12.8)
            h += 1.02 * sin(x * 0.103 + y * 0.071)
            z = min(1.75, h / heights[key])
            w = min(
                z * 1.045,
                rng.uniform(1.09, 1.48) if tier == 0 else rng.uniform(0.87, 1.18),
            )
            crown = p.buffer(w * widths[key] + 0.494, quad_segs=12)
            if structures.intersects(crown) or pitches.intersects(crown):
                continue
            kit.instance(
                CROWN,
                key,
                (x, y, 0),
                [w, w * rng.uniform(0.82, 1), z],
                rng.uniform(0, tau),
                basis=ESTIMATE,
                grove=NAME,
            )
            counts["trees"] += 1
            forest.append([x, y, z * heights[key]])
            put(existing, x, y)
    for x, y, h in forest:
        if h < 9 or rng.random() > 0.39:
            continue
        base = rng.uniform(0, tau)
        kind = rng.choice(("Laurel", "Photinia", "Pittosporum"))
        for j in range(4):
            a = base + j * rng.uniform(0.21, 0.68)
            u, v = x + cos(a) * 1.97, y + sin(a) * 1.97
            if (
                not free(u, v, 1.024)
                or near(existing, u, v, 1.1)
                or near(brush, u, v, 0.737)
            ):
                continue
            if barrier.intersects(Point(u, v)):
                continue
            scale = rng.uniform(0.44, 0.74)
            kit.instance(
                BEDS,
                kind,
                (u, v, -0.002),
                [scale, 0.96 * scale, scale * rng.uniform(0.8, 1.1)],
                rng.uniform(0, tau),
                basis=ESTIMATE,
                grove=NAME,
            )
            put(brush, u, v)
            counts["shrubs"] += 1
    print("EAST COPSE", prior, counts, flush=True)
    return {
        "name": NAME,
        "guide": "0056_0014 / 0057_0014,0515. Area only, no measured tree locations.",
        "prior": prior,
        "counts": dict(counts),
        "bounds": list(ZONE.bounds),
        "trees_xyh": forest,
    }
