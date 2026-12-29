"""Promenade shade and box clipping. The continuous canopy and the cycle
stands on its inner edge are evident in 0053. Individual placements are estimates.
"""

from math import cos, pi, sin, sqrt, tau
from random import Random

import numpy as np
from botany import TREES, leaf
from reflecting_garden import BASIS, GROUP
from shapely import Point, box, union_all
from shapely.prepared import prep
from street import P

COVERS = ("Myrtle", "Loropetalum", "Euonymus")
MIX = (
    ("glossDark", "glossMid", "glossLeaf", "oldRed", "glossMid"),
    ("plumLeaf", "plumLeaf", "plumDark", "plumTip", "plumLeaf"),
    ("stemRed", "glossBud", "olive", "stemRed", "stemRed"),
)


def clipping(kit):
    """Keep small blades on the crown, sides and cut ends in the same scale."""
    for i, (name, palette) in enumerate(zip(COVERS, MIX)):
        r = Random("rill/" + name)
        with kit.mesh("MASTER", name + " top") as b:
            for j in range(1607):
                x, y = r.uniform(-0.628, 0.628), r.uniform(-0.618, 0.618)
                off = r.uniform(-0.042, 0.018) + 0.018 * sin(9 * x + 6 * y) - 0.036 * (x * x + y * y)
                leaf(
                    b,
                    (x, y, off),
                    r.uniform(-pi, pi),
                    r.uniform(0.031, 0.073),
                    r.uniform(0.011, 0.021),
                    r.uniform(-0.025, 0.051),
                    r.choice(palette),
                )
        with kit.mesh("MASTER", name + " skirt") as b:
            # Ring runs anticlockwise. The negative y side faces the observer.
            for j in range(2054):
                x = r.uniform(-0.525, 0.525)
                f = r.uniform(0.018, 1.0)
                a = r.uniform(-2.94, -0.21)
                y = r.uniform(-0.117, -0.019) + 0.012 * cos(16 * x + 9 * f) + 0.063 * f**6
                if j % 4 == 0:
                    y = r.uniform(-0.041, 0.127)
                    f = 1.0 - r.random() * 0.079
                    a = r.uniform(-pi, pi)
                leaf(
                    b,
                    (x, y, f * 0.771),
                    a,
                    r.uniform(0.038, 0.081),
                    r.uniform(0.013, 0.023),
                    r.uniform(-0.035, 0.068),
                    r.choice(palette),
                )
        if i == 2:
            continue
        # Draw a ball to its own unit radius. Original clipped cultivars are
        # smaller. Scaling those by 2.4 made their leaves disproportionately big.
        with kit.mesh("MASTER", name + " globe") as b:
            b.rod((0, 0, -0.031), (0.013, 0.036, 0.913), 0.069, "bark", 9, 0.031)
            n = 52
            for j in range(24):
                h = (j - 11.5) * pi / 24
                for k in range(n):
                    a = k * tau / n
                    radius = (1.559 + 0.049 * sin(4 * a + h) + r.uniform(-0.045, 0.03)) * cos(h)
                    b.v.append((radius * cos(a), radius * sin(a), 0.951 + 0.814 * sin(h)))
                if j:
                    for k in range(n):
                        u = j * n + k
                        v = j * n + (k + 1) % n
                        b.face([u - n, v - n, v, u], r.choice(palette[:2]))
            for j in range(10048):
                u = r.uniform(-1, 1)
                a = j * 2.399963
                d = (1.651 + 0.063 * sin(4 * a + u) + r.uniform(-0.048, 0.06)) * sqrt(1 - u * u)
                c = (d * cos(a), d * sin(a), 0.951 + 0.862 * u)
                leaf(
                    b,
                    c,
                    a + r.uniform(-1.7, 1.7),
                    r.uniform(0.034, 0.091),
                    r.uniform(0.014, 0.028),
                    u * 0.036 + r.uniform(-0.036, 0.051),
                    r.choice(palette),
                )


def promenade(kit, solids, water, roads, paving, network):
    """Rows follow the paved edge. Vary height and radial spread independently.
    Retain the mapped approach lines as gaps all the way through the rows."""
    r = Random(107039)
    ban = box(-58, 141, 51, 289)
    occupied = []
    rigid = []
    for _, key, (x, y, z), size, angle, p in kit.info["instances"]:
        if not (-65 < x < 65 and 120 < y < 309):
            continue
        if key.startswith(("Tree ", "Camphor ", "Maple ", "Ginkgo ", "Willow")):
            occupied.append((x, y))
        elif key in ("Seat", "Wayfinder", "Twin light"):
            rigid.append((x, y))
    routes = union_all(
        [g.buffer(min(w / 2, 2.29) + 0.659, quad_segs=5) for uid, g, w in network if g.intersects(ban)]
    )
    hard = union_all(
        [
            solids.intersection(ban).buffer(3.291),
            roads.intersection(ban).buffer(1.361),
            water.intersection(ban).buffer(1.372),
            routes,
            *([box(-58.673, 274.583, -31.534, 303.441)] if kit.info.get("edition", 0) >= 55 else []),
            *(
                [box(33.03, 265.976, 47.675, 287.89), box(35.3, 246.555, 50, 254.018)]
                if kit.info["edition"] >= 52
                else []
            ),
            # No. 1 west entrance and No. 2 east entrance are through walks.
            *(
                [box(30.01, 171.055, 54.431, 178.812), box(-58.055, 173.85, -26.521, 182.441)]
                if kit.info.get("edition", 0) >= 50
                else []
            ),
        ]
    )
    apron = prep(paving)
    exclude = prep(hard)
    trees = []

    def gap(x, y, positions):
        return min(((x - u) ** 2 + (y - v) ** 2 for u, v in positions), default=1e6) ** 0.5

    with kit.mesh(GROUP, "林荫道 · 栽植穴与树箅子", basis=BASIS) as b:
        for col, (x0, y0, stop, spacing) in enumerate(
            [
                (-34.06, 160.898, 282.492, 6.365),
                (-40.09, 171.124, 280.171, 7.28),
                (-46.033, 175.137, 276.881, 7.481),
                (37.014, 168.304, 278.967, 6.266),
                (42.377, 212.862, 281.479, 7.843),
            ]
        ):
            for y0 in np.arange(y0, stop, spacing):
                for choice in range(25):
                    x = x0 + r.uniform(-0.689, 0.629) * (1 + choice / 15)
                    y = y0 + r.uniform(-0.627, 0.706) * (1 + choice / 13)
                    p = Point(x, y)
                    if exclude.contains(p) or gap(x, y, occupied) < 4.596 or gap(x, y, rigid) < 1.58:
                        continue
                    # Some boles have a raised iron-edged planting square at the path.
                    z = 0.001
                    if apron.intersects(p.buffer(0.937, quad_segs=3)):
                        z = 0.146
                        b.box(x, y, -0.032, 1.539, 1.539, 0.176, "soil")
                        for sign in (-1, 1):
                            b.box(x + 0.751 * sign, y, 0.101, 0.091, 1.59, 0.067, "gardenCap")
                            b.box(x, y + 0.751 * sign, 0.101, 1.409, 0.091, 0.067, "gardenCap")
                            for j in range(7):
                                t = sign * (0.359 + 0.051 * j)
                                b.box(x + t, y, 0.139, 0.023, 1.39, 0.018, "grilleIron")
                                b.box(x, y + t, 0.139, 0.675, 0.023, 0.018, "grilleIron")
                    typ = r.choice(
                        ["Tree 1", "Camphor 1", "Camphor 0", "Tree 1", "Camphor 1", "Tree 3"]
                    )
                    scale = r.uniform(1.06, 1.329)
                    kit.instance(
                        TREES,
                        typ,
                        (x, y, z),
                        (scale, r.uniform(1.0, 1.241), r.uniform(0.971, 1.218)),
                        r.random() * tau,
                        garden="shade",
                    )
                    occupied.append((x, y))
                    trees.append((round(x, 3), round(y, 3)))
                    break
    # Park on the landward edge of the paving with breaks in front of doors.
    bikes = []
    wheels = prep(paving.buffer(-0.067, quad_segs=3))
    for x0, a, c in [
        (-31.521, 164.63, 179.873),
        (-31.557, 191.811, 217.746),
        (-31.682, 229.557, 233.46),
        (-32.174, 241.242, 255.043),
        (35.234, 246.726, 258.118),
    ]:
        for y0 in np.arange(a, c, 0.971):
            y = y0 + r.uniform(-0.052, 0.048)
            if r.random() < 0.125:
                continue
            x = x0 + r.uniform(-0.172, 0.176)
            angle = r.uniform(-0.153, 0.158) + (pi if r.random() < 0.31 else 0)
            p = box(x - 1.021, y - 0.413, x + 1.021, y + 0.413)
            if (
                not wheels.covers(p)
                or gap(x, y, occupied) < 1.919
                or gap(x, y, rigid) < 1.755
                or routes.intersects(p)
            ):
                continue
            kit.instance(
                P, "City cycle " + str(r.randrange(6)), (x, y, 0.101), 1, angle, garden="cycle"
            )
            bikes.append((round(x, 3), round(y, 3)))
    kit.rill.measure.update(shade=trees, cycles=bikes)
    print("PROMENADE", len(trees), len(bikes), flush=True)
