"""Sixth building, exterior shade and service areas.

The line west of the arc is visible in 0064. Offsets are constrained to
the existing carriageway. Parking, plant counts and positions are estimates.
"""

from math import atan2, pi, tau
from random import Random

import numpy as np
from botany import BEDS, TREES
from shapely import Point, box, union_all
from shapely.prepared import prep
from street import P as STREET
from traffic import place
from xincheng_plan import BASIS, BRIDGES, GROUP, NOSE, STEPS, THROUGH


def setback():
    return union_all(
        [
            box(-172.311, 460.942, -159.348, 470.511),
            box(-209.364, 439.952, -187.541, 446.511),
            box(-187.749, 431.612, -149.161, 464.728),
        ]
    )


def zebra(b, network):
    road = next(g for k, g, w in network if k == "w331501403")
    p = road.interpolate(road.project(Point(-201.23, 443.367)))
    a = road.interpolate(road.project(p) - 2.14)
    c = road.interpolate(road.project(p) + 2.14)
    ang = atan2(c.y - a.y, c.x - a.x)
    for j in range(9):
        q = road.interpolate(road.project(p) + (j - 4) * 0.793)
        b.box(q.x, q.y, 0.073, 3.434, 0.409, 0.004, "stripe", ang + pi * 0.5)
    return (p.x, p.y)


def approach(kit, r, b, paving, roads):
    vehicles = []
    # Separate anonymous vehicles and actual tyre patches from the south
    # drive, where the cleared centreline instead remains free throughout.
    for y, x0, sign in [(476.269, -149.445, 1), (415.42, -162.094, -1)]:
        for i in range(5):
            x = x0 + i * 3.015
            rect = box(x - 1.44, y - 2.685, x + 1.44, y + 2.685)
            if not paving.covers(rect):
                continue
            for d in [-1, 1]:
                b.box(x + d * 1.293, y, 0.098, 0.065, 5.331, 0.006, "stripe")
                b.box(x + d * 0.726, y + sign * 1.779, 0.097, 0.757, 0.167, 0.118, "rubber")
                b.box(x + d * 0.726, y + sign * 1.779, 0.212, 0.292, 0.171, 0.01, "yellow")
            b.box(x, y + sign * 2.638, 0.097, 2.638, 0.088, 0.007, "stripe")
            if i in ((0, 2, 3) if sign == 1 else (1, 4)):
                k = r.choice([1, 2, 3, 7])
                place(
                    kit,
                    k,
                    x,
                    y,
                    0.101,
                    (pi if sign > 0 else 0) + r.uniform(-0.023, 0.024),
                    source="0064, illustrative campus vehicles",
                    xincheng="parked",
                )
                vehicles.append((round(x, 3), round(y, 3)))
    for n in range(6):
        x = -153.941 + 1.023 * n
        y = 481.787
        if not paving.covers(box(x - 0.4, y - 1.139, x + 0.4, y + 1.139)):
            continue
        kit.instance(
            STREET,
            "Bike",
            (x, y, 0.103),
            r.uniform(0.969, 1.046),
            r.uniform(-0.29, 0.16),
            xincheng="cycles",
        )
    return vehicles


def courtyard(kit, roads, paving, water, solids, network):
    r = Random(452016)
    site = box(-201.591, 383.541, -72.611, 500.112)
    lanes = union_all(
        [g.intersection(site).buffer(w / 2 + 1.034) for k, g, w in network if g.intersects(site)]
    )
    clear = union_all(
        [
            lanes,
            roads.intersection(site).buffer(1.772),
            water.intersection(site),
            THROUGH.buffer(2.131),
            STEPS.buffer(1.872),
            NOSE.buffer(5.252),
            box(-173.368, 461.13, -156.615, 469.804),
            box(-206.393, 440.68, -183.68, 446.528),
            *[g.buffer(2.364) for g in BRIDGES],
        ]
    )
    no_trees = prep(union_all([solids.intersection(site).buffer(3.226), clear]))
    path = prep(paving.intersection(site).buffer(0.526))
    trunks = []
    fittings = []
    for col, name, (x, y, z), *rest in kit.info["instances"]:
        if not (-209 < x < -65 and 371 < y < 520):
            continue
        if col == TREES or name.startswith(("Camphor", "Tree ", "Ginkgo", "Maple", "Willow")):
            trunks.append((x, y))
        elif name.startswith(("Wayfinder", "Twin light", "Seat", "Bike")):
            fittings.append((x, y))

    def far(points, x, y, dist):
        return all((u - x) ** 2 + (v - y) ** 2 > dist**2 for u, v in points)

    # Inferred masses around the corners and along the far side of each lane.
    centres = []
    for lo, hi, y in [
        (-192, -147, 392.563),
        (-191, -177, 406.221),
        (-190, -158, 428.459),
        (-169, -79, 430.856),
        (-158, -78, 463.997),
        (-172, -78, 478.858),
        (-188, -155, 472.971),
        (-190, -179, 487.784),
        (-117, -83, 414.061),
    ]:
        centres.extend((x, y) for x in np.arange(lo, hi, 6.389))
    centres.extend(
        [
            (-181.9, 437.869),
            (-182.1, 433.627),
            (-166.681, 432.468),
            (-189.29, 455.691),
            (-188.754, 460.529),
            (-179.334, 465.747),
            (-154.276, 461.281),
            (-161.047, 479.227),
        ]
    )
    planted = []
    scrub = []
    with kit.mesh(GROUP, "信诚楼 · 西侧过街、车位与院落树池", basis=BASIS) as b:
        at = zebra(b, network)
        cars = approach(kit, r, b, paving, roads)
        for x0, y0 in centres:
            for j in range(51):
                d = 0.966 + j * 0.079
                x = r.uniform(x0 - d, x0 + d)
                y = r.uniform(y0 - d, y0 + d)
                p = Point(x, y)
                if not site.contains(p) or no_trees.intersects(p):
                    continue
                if not far(trunks, x, y, 5.126) or not far(fittings, x, y, 2.066):
                    continue
                if not far(cars, x, y, 5.047):
                    continue
                hard = path.intersects(p)
                if hard and (x > -151.7 or not paving.covers(p.buffer(1.153))):
                    continue
                z = 0.009
                if hard:
                    z = 0.138
                    b.box(x, y, -0.114, 1.668, 1.675, 0.252, "soil")
                    for d in [-1, 1]:
                        b.box(x + d * 0.83, y, 0.055, 0.096, 1.722, 0.117, "gardenCap")
                        b.box(x, y + d * 0.83, 0.055, 1.612, 0.106, 0.117, "gardenCap")
                key = r.choice(("Camphor 0", "Camphor 1", "Tree 1", "Tree 3", "Camphor 0"))
                # Leave headroom below the western crowns, including delivery access.
                spread = min(
                    r.uniform(1.047, 1.623), solids.distance(p) / 4.77, roads.distance(p) / 3.842
                )
                if kit.info.get("edition", 0) >= 60:
                    # Include the longest projecting limb in the bridge
                    # setback. Preserve the trunk and the canopy height.
                    spread = min(spread, (min(g.distance(p) for g in BRIDGES) - 0.299) / 4.778)
                kit.instance(
                    TREES,
                    key,
                    (x, y, z),
                    (spread, spread * r.uniform(0.927, 1.096), r.uniform(1.168, 1.547)),
                    r.random() * tau,
                    xincheng="mature",
                )
                trunks.append((x, y))
                planted.append((round(x, 3), round(y, 3), key))
                break
        allowed = prep(
            union_all(
                [
                    box(-162.94, 425.382, -81.318, 435.213),
                    box(-184.464, 457.815, -79.543, 481.685),
                    box(-187.87, 387.942, -166.145, 435.151),
                ]
            )
            .difference(clear)
            .difference(paving.intersection(site).buffer(0.82))
            .difference(solids.intersection(site).buffer(1.258))
            .buffer(-0.337)
        )
        for x, t, key in planted:
            group = r.choice(("Laurel", "Photinia", "Azalea"))
            for i in range(11):
                p = Point(x + r.uniform(-3.86, 3.86), t + r.uniform(-3.07, 3.07))
                if (
                    not allowed.contains(p)
                    or not far(scrub, p.x, p.y, 0.875)
                    or not far(fittings, p.x, p.y, 1.271)
                ):
                    continue
                a = r.uniform(0.452, 0.927)
                kit.instance(
                    BEDS,
                    group,
                    (p.x, p.y, 0.011),
                    (a, 0.893 * a, a * r.uniform(0.593, 1.034)),
                    r.uniform(0, tau),
                    xincheng="understorey",
                )
                scrub.append((p.x, p.y))
        for x, y in [(-179.962, 451.303), (-179.962, 443.722)]:
            b.cyl(x, y, 0.099, 0.493, 0.315, "slate", 24, 0.414)
            b.cyl(x, y, 0.586, 0.081, 0.439, "greycourse", 24)
            b.cyl(x, y, 0.662, 0.046, 0.363, "soil", 24)
            kit.instance(BEDS, "Sago palm", (x, y, 0.681), 0.946, r.uniform(0, tau), xincheng="pot")
    kit.info["xincheng_garden"] = dict(trees=planted, cars=cars, scrub=len(scrub), crosswalk=at)
    print("SIX GARDEN", len(planted), len(scrub), len(cars), flush=True)
