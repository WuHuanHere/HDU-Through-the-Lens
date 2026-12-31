"""Additional shade trees on level grass and irregular low planting.
Grouped silhouettes inferred from 0056/0057/0207 and school images 2, 6,
18. Each placement is a design estimate. Existing OSM trees stay put.
"""

from collections import Counter, defaultdict
from math import cos, hypot, sin, tau
from random import Random

from east_plan import exclusion as corridor
from shapely import Point, box, union_all
from shapely.prepared import prep

CROWN = "52d · 校园树群 | Shade"
BEDS = "53d · 林缘 | Understorey"
ESTIMATE = (
    "Photo-guided grouping, including private winter record nine12-library-reference-20261231. "
    "Crown height, species, counts and positions estimated; winter sparsity is not copied into spring/summer."
)
# Preserve open lawns and setbacks rather than filling the entire parcel.
POCKETS = [
    ("东区南缘", (174, 194, 407, 269), 89, "0056 / 0057"),
    ("东区渠畔", (158, 264, 412, 402), 65, "0057 / 0207"),
    ("西区入校", (-201, -10, -43, 110), 46, "HDU 02 / 06"),
    ("月雅湖岸", (51, 11, 149, 104), 22, "HDU 02 / 06"),
    ("文一苑北", (-171, 771, -12, 855), 39, "0203"),
    ("体育场外缘", (-401, 689, -209, 845), 31, "HDU 18 / 0203"),
]


def plant(kit, roads, paving, water, solids, sports, reserved):
    rng = Random(542313716)
    existing = defaultdict(list)
    brush = defaultdict(list)

    def slot(x, y):
        return int(x // 6), int(y // 6)

    def near(table, x, y, radius):
        a, b = slot(x, y)
        return any(
            hypot(x - u, y - v) < radius
            for i in range(a - 1, a + 2)
            for j in range(b - 1, b + 2)
            for u, v in table.get((i, j), ())
        )

    def put(table, x, y):
        table[slot(x, y)].append((x, y))

    for group, key, xyz, _, _, tags in kit.info["instances"]:
        x, y = xyz[:2]
        if key.startswith(("Tree ", "Maple ", "Camphor ", "Ginkgo ", "Willow")):
            put(existing, x, y)
        elif key in ("Laurel", "Photinia", "Azalea", "Hedgerow", "Pittosporum"):
            put(brush, x, y)
    heights = {}
    for i, (group, name, t, _) in enumerate(kit.info["objects"]):
        if group == "MASTER" and name.startswith(("Tree ", "Camphor ", "Ginkgo ", "Maple ")):
            heights[name] = float(kit.data["v" + str(i)][:, 2].max())
    assert all(v in heights for v in ("Tree 1", "Camphor 0"))
    avoid = prep(
        union_all(
            [
                kit.hill.region.buffer(1.397),
                corridor().buffer(1.18),
                box(-406, 727, -359, 840),
                box(177, 393, 191, 416),
                box(244, 380, 259, 390),
                box(199, 336, 225, 357),
                box(-339, 665, -227, 677),
                box(-160, 763, 5, 786),
            ]
        )
    )
    barrier = prep(reserved)
    structures = prep(solids)
    asphalt = prep(roads)
    pavement = prep(paving)
    shore = prep(water)
    pitches = prep(sports)
    metadata = []

    def free(x, y, r):
        foot = box(x - r, y - r, x + r, y + r)
        return not any(
            q.intersects(foot) for q in (asphalt, pavement, structures, shore, pitches, avoid)
        )

    for serial, (label, bounds, limit, guide) in enumerate(POCKETS):
        a, c, d, e = bounds
        cell = box(*bounds)
        centres = [(x, y) for points in existing.values() for x, y in points if a < x < d and c < y < e]
        initial = len(centres)
        counts = Counter()
        growth = []
        for _ in range(limit * 104):
            if len(growth) >= limit:
                break
            if centres and rng.random() < 0.55:
                u, v = rng.choice(centres)
                theta = rng.random() * tau
                rad = rng.uniform(5.372, 10.623)
                x, y = u + cos(theta) * rad, v + sin(theta) * rad
            else:
                x, y = rng.uniform(a, d), rng.uniform(c, e)
            if not (a < x < d and c < y < e) or near(existing, x, y, 5.69) or near(brush, x, y, 1.06):
                continue
            p = Point(x, y)
            if barrier.intersects(p) or avoid.intersects(p) or not free(x, y, 1.473):
                continue
            scale = rng.uniform(0.737, 1.037) if serial >= 2 else rng.uniform(0.887, 1.249)
            # Keep high crowns clear of the actual masonry. At the stream
            # and road the canopy can overhang, roots stay on soil.
            if structures.intersects(p.buffer(scale * 4.951, quad_segs=7)):
                continue
            if pitches.intersects(p.buffer(scale * 4.959, quad_segs=7)):
                continue
            key = rng.choice(("Camphor 0", "Camphor 1", "Tree 0", "Tree 2", "Tree 3"))
            zscale = scale * rng.uniform(1.05, 1.331)
            if serial == 1:
                zscale = min(zscale, 1.111)
            kit.instance(
                CROWN,
                key,
                (x, y, 0),
                [scale, scale * rng.uniform(0.84, 1.08), zscale],
                rng.uniform(0, tau),
                basis=ESTIMATE,
                grove=label,
            )
            counts["trees"] += 1
            put(existing, x, y)
            growth.append([x, y, heights[key] * zscale])
            centres.append((x, y))
        rng.shuffle(centres)
        for u, v in centres[: min(84, limit)]:
            if avoid.intersects(Point(u, v)) or rng.random() > 0.743:
                continue
            theta = rng.uniform(0, tau)
            spread = rng.uniform(1.051, 3.668)
            name = rng.choice(("Laurel", "Laurel", "Pittosporum", "Photinia", "Azalea"))
            width = rng.uniform(0.419, 0.861)
            for j in range(rng.randint(5, 12)):
                angle = theta + 0.301 * j
                radius = spread + rng.uniform(-0.449, 0.572)
                x, y = u + radius * cos(angle), v + radius * sin(angle)
                if (
                    not cell.contains(Point(x, y))
                    or not free(x, y, 1.206)
                    or near(existing, x, y, 0.694)
                ):
                    continue
                if j % 3 == 2 or rng.random() < 0.238:
                    for _ in range(3):
                        px = x + rng.uniform(-0.548, 0.548)
                        py = y + rng.uniform(-0.548, 0.548)
                        kit.instance(
                            BEDS,
                            "Verge",
                            (px, py, -0.003),
                            rng.uniform(0.67, 1.155),
                            rng.uniform(0, tau),
                            basis=ESTIMATE,
                            grove=label,
                        )
                        counts["tufts"] += 1
                elif not near(brush, x, y, width * 1.177):
                    size = width * rng.uniform(0.819, 1.141)
                    kit.instance(
                        BEDS,
                        name,
                        (x, y, -0.003),
                        [size, size * 0.939, size * rng.uniform(0.657, 1.394)],
                        rng.uniform(0, tau),
                        basis=ESTIMATE,
                        grove=label,
                    )
                    put(brush, x, y)
                    counts["shrubs"] += 1
        metadata.append(
            dict(
                name=label,
                guide=guide,
                bounds=bounds,
                counts=dict(counts),
                prior=initial,
                trees_xyh=growth,
            )
        )
        print("VERGE", label, initial, counts, flush=True)
    if kit.info.get("edition", 0) >= 64:
        from soft_edge import sides

        metadata.append(
            sides(kit, BEDS, ESTIMATE, roads, paving, solids, water, sports, near, brush, existing, put)
        )
    if kit.info.get("edition", 0) >= 74:
        # Independent stream, after the earlier sites. The two eastern studies
        # include a wooded foreground well south of the canal. The old south
        # pocket started at y=194 and did not cover the near side of this grove.
        from east_copse import plant as copse

        metadata.append(copse(kit, existing, brush, near, put, free, barrier, heights, structures, pitches))
    kit.info["green_edge"] = dict(note=ESTIMATE, regions=metadata)
