"""Shade between the north wing, the library and the square.

0197_1296 and 0064 show staggered crowns of mixed heights and isolated
benches on the path, not a census of the trees or their species. Use the
actual paved and planted limits, including the two revised approaches.
"""

from math import pi, tau
from random import Random

import numpy as np
from botany import TREES
from shapely import Point, box, union_all
from shapely.prepared import prep
from street import P
from xinli_plan import BASIS, GROUP


def plant(kit, roads, paving, water, solids, network):
    area = box(30, 227, 151, 377)
    avoid = prep(
        union_all(
            [g.buffer(w * 0.5 + 1.359, quad_segs=4) for _, g, w in network if g.intersects(area)]
            + [
                roads.intersection(area).buffer(1.522),
                water.intersection(area).buffer(1.487),
                solids.intersection(area).buffer(3.982),
                box(32.193, 264.33, 48, 287.472),
                box(76.68, 296, 103.613, 313.921),
                box(48.017, 314.364, 62.191, 320.014),
                box(30.033, 244.771, 47, 255.897),
            ]
        )
    )
    hard = prep(paving.intersection(area).buffer(0.601))
    plants = []
    fittings = []
    for _, k, (x, y, z), sz, angle, p in kit.info["instances"]:
        if not (26 < x < 155 and 225 < y < 382):
            continue
        if k.startswith(("Tree ", "Camphor ", "Willow", "Maple ", "Ginkgo ")):
            plants.append((x, y))
        elif k in ("Wayfinder", "Twin light", "Seat", "Bike") or k.startswith("City cycle "):
            fittings.append((x, y))

    def gap(x, y, pts):
        return min(((x - u) ** 2 + (y - v) ** 2 for u, v in pts), default=1e6) ** 0.5

    benches = []
    r = Random("north of Xinli/lantern")
    with kit.mesh(GROUP, "林下 · 靠背椅基础与树穴", basis=BASIS) as b:
        for x, y in [(41.390, 322.049), (41.802, 338.217), (41.012, 306.268), (48.459, 351.236)]:
            p = Point(x, y)
            if (
                gap(x, y, fittings) < 2.97
                or gap(x, y, plants) < 1.99
                or avoid.intersects(p)
                or hard.contains(p)
            ):
                continue
            b.box(x, y, -0.047, 1.171, 2.316, 0.128, "gardenCap")
            kit.instance(P, "Seat", (x, y, 0.081), 1, -pi / 2, xinli="bench")
            fittings.append((x, y))
            benches.append([x, y])
        stats = []
        # Avenue in front, a belt following the arc and an irregular copse
        # broken into small gardens by the mapped lanes.
        centres = [(41.045, y) for y in np.arange(301.797, 361.914, 6.064)]
        centres.extend(
            (x, y)
            for y in (305.627, 321.591, 327.216, 341.552, 350.188, 358.669)
            for x in np.arange(46.014, 134.982, 6.01)
        )
        centres.extend((x, y) for y in (258.846, 263.163, 287.119) for x in (37.426, 40.667))
        centres.extend((x, 220.397 + y) for x in (132.533, 139.937) for y in (74.0, 81.886, 86.639))
        for u, v in centres:
            for j in range(27):
                d = 0.814 + j * 0.114
                x, y = u + r.uniform(-d, d), v + r.uniform(-d, d)
                pt = Point(x, y)
                if avoid.intersects(pt) or gap(x, y, plants) < 4.987 or gap(x, y, fittings) < 1.813:
                    continue
                apron = hard.contains(pt)
                if apron and (x > 44 or y > 287 or not paving.covers(pt.buffer(0.998))):
                    continue
                z = 0.004
                if apron:
                    z = 0.137
                    b.box(x, y, -0.044, 1.428, 1.428, 0.181, "soil")
                    for side in (-1, 1):
                        b.box(x + 0.712 * side, y, 0.069, 0.102, 1.526, 0.099, "gardenCap")
                        b.box(x, y + 0.712 * side, 0.069, 1.322, 0.102, 0.099, "gardenCap")
                k = r.choice(
                    (
                        "Camphor 1",
                        "Camphor 0",
                        "Tree 1",
                        "Tree 3",
                        "Tree 0",
                        "Ginkgo 0",
                        "Camphor 0",
                        "Camphor 1",
                        "Willow",
                    )
                )
                if kit.info["edition"] >= 54 and k == "Willow":
                    # Keep the pendant foliage of willows off paths on both
                    # sides. The alternative broadleaf has a high clear bole.
                    if any(
                        (g.distance(pt) < w * 0.5 + 4.56) for _, g, w in network if g.intersects(area)
                    ):
                        k = "Camphor 1"
                if x < 43.517 and y < 288:
                    k = r.choice(("Camphor 1", "Camphor 0"))
                    scale = (0.768, 0.739, 0.898)
                else:
                    a = r.uniform(0.978, 1.332)
                    scale = (a, a * r.uniform(0.814, 1.111), r.uniform(1.01, 1.393))
                kit.instance(TREES, k, (x, y, z), scale, r.random() * tau, xinli="shade")
                plants.append((x, y))
                stats.append([round(x, 3), round(y, 3), k])
                break
    kit.info["xinli_planting"] = dict(estimated_trees=stats, estimated_benches=benches)
    print("XINLI GREEN", len(stats), len(benches), flush=True)
