"""Second teaching building. Projection onto the horizontal paving and rack roofs.
The star-shaped inlay is visible in 0070_0456, _0646 and _0772. Rack span
and spacing follow _0014, with inferred underside, plants and empty places.
"""

from math import pi, sin, tau
from random import Random

import numpy as np
from botany import BEDS, TREES
from shapely import Point, Polygon, box, union_all
from shapely.prepared import prep
from street import P
from xinyi import mesh

# Keep the entrances and all three walkways clear. Two canopies face each
# other over the north pair of rows. There is a third canopy to the south.
BAYS = ((-95.61, -71.033, 182.977, -1), (-95.61, -71.033, 183.045, 1), (-92.541, -82.157, 173.936, 1))
STAR = Polygon(
    [
        (-135.769, 159.724),
        (-134.442, 159.074),
        (-133.567, 159.561),
        (-133.64, 158.554),
        (-132.496, 157.858),
        (-133.701, 157.648),
        (-134.041, 156.662),
        (-134.661, 157.502),
        (-135.96, 157.299),
        (-135.192, 158.244),
    ]
)
PAD = box(-97.273, 173.016, -70.128, 185.779)
EXTEND = box(-107.521, 177.184, -94.913, 180.073)
GATES = box(-140.59, 152.983, -132.114, 154.211)
PAVERS = union_all(
    [
        PAD,
        STAR.buffer(0.513),
        GATES,
        Polygon(
            [
                (-139.75, 153.853),
                (-132.151, 153.728),
                (-131.784, 160.203),
                (-133.091, 163.79),
                (-135.531, 163.16),
                (-136.631, 158.641),
            ]
        ),
    ]
)
STUDS = ((-138.71, 153.687), (-137.137, 153.709), (-132.39, 153.72), (-130.78, 153.683))


def fabric(b, start, end, y, sign):
    poles = np.linspace(start, end, round((end - start) / 3.679) + 1)

    def knot(x, t, d):
        # Stretched canvas with a valley above the central drain.
        z = 2.394 + 0.393 * t + 0.332 * (t * t - t) - 0.074 * sin(pi * d) * (0.23 + 0.77 * t)
        return x, y + sign * (0.138 + t * 2.268), z

    cx = (start + end) * 0.5
    b.box(cx, y, 2.224, end - start + 0.15, 0.129, 0.128, "zinc")
    for x in poles:
        b.box(x, y, 0.093, 0.241, 0.209, 0.085, "plinth")
        b.box(x, y, 0.165, 0.113, 0.087, 2.227, "alloy")
        b.rod((x, y, 1.887), (x, y + 1.306 * sign, 2.431), 0.036, "alloy")
        path = [(x, y, 2.358)]
        for j in range(8):
            u, v, h = knot(x, j / 7, 0)
            path.append((u, v, h - 0.043))
        b.wire(path, 0.037, "zinc")
    for a, c in zip(poles, poles[1:]):
        # A single indexed mesh for the cloth. Explicit selvages read in silhouette.
        n, m = 9, 8
        offset = len(b.v)
        for i, x in enumerate(np.linspace(a, c, n)):
            for j, t in enumerate(np.linspace(0, 1, m)):
                b.v.append(knot(x, t, i / (n - 1)))
                if i and j:
                    k = offset + i * m + j
                    quad = (k - m - 1, k - 1, k, k - m)
                    b.face(quad if sign > 0 else quad[::-1], "porcelain")
        for j in (0, 1):
            line = [knot(a + (c - a) * i / 10, j, i / 10) for i in range(11)]
            b.wire(line, 0.018, "railgrey")
            if j:
                for p, q in zip(line, line[1:]):
                    b.poly([p, q, (q[0], q[1], q[2] - 0.087), (p[0], p[1], p[2] - 0.087)], "porcelain")


def plant(kit, roads, paths, water, solids, network):
    r = Random(470123)
    cycles = []
    saplings = []
    summary = dict(
        source="0070 · 2024-10-29. Rack geometry, seating and canopy sizes approximate.",
        cycles=cycles,
        trees=saplings,
        studs=STUDS,
    )
    kit.info["second_court"] = summary
    with mesh(kit, "西院 · 石材嵌花与路桩", xinyi="star") as b:
        assert paths.buffer(0.024).covers(STAR)
        b.solid(STAR.buffer(0.042).difference(STAR.buffer(-0.042)), 0.087, 0.105, "greycourse")
        b.plane(STAR.buffer(-0.042), 0.101, "forestone")
        for x, y in STUDS:
            b.cyl(x, y, 0.08, 0.059, 0.139, "grilleIron", 12)
            b.cyl(x, y, 0.122, 0.605, 0.064, "orange", 12, 0.051)
            for z in (0.397, 0.588):
                b.cyl(x, y, z, 0.068, 0.062, "porcelain", 12)
    wheel = prep(paths.buffer(-0.019))
    with mesh(kit, "南院 · 双坡白篷、檩条及排水", xinyi="shelter") as b:
        for start, end, y, d in BAYS:
            fabric(b, start, end, y, d)
            for u in np.arange(start + 0.524, end - 0.26, 0.905):
                if r.random() < 0.213:
                    continue
                x = u + r.uniform(-0.041, 0.041)
                v = y + d * r.uniform(1.212, 1.359)
                a = -d * pi / 2 + r.uniform(-0.093, 0.087)
                if not wheel.covers(box(x - 0.363, v - 0.928, x + 0.363, v + 0.928)):
                    continue
                kit.instance(
                    P,
                    "City cycle " + str(r.choice([0, 1, 2, 3, 3, 3, 3, 4, 5])),
                    (x, v, 0.099),
                    1,
                    a,
                    xinyi="cycle",
                )
                cycles.append((round(x, 3), round(v, 3)))
    # One deep stand of trees to the west, smaller trees behind the wing
    # and ground cover along the curved path and along both sides of the sheds.
    site = box(-174.14, 141.91, -67.191, 238.01)
    lanes = union_all(
        [g.intersection(site).buffer(w / 2 + 0.391) for k, g, w in network if g.intersects(site)]
    )
    hard = union_all(
        [
            roads.intersection(site).buffer(0.84),
            water.intersection(site),
            paths.intersection(site).buffer(0.341),
            solids.intersection(site).buffer(1.293),
            lanes,
            PAD.buffer(1.06),
            EXTEND.buffer(0.547),
            box(-114, 160, -99, 212),
            box(-163, 175, -150, 196),
        ]
    )
    blocked = prep(hard)
    obstacles = [
        (x, y)
        for g, name, (x, y, _), *rst in kit.info["instances"]
        if -181 < x < -65
        and 132 < y < 243
        and name.startswith(("Camphor", "Tree ", "Seat", "Twin light", "Ginkgo", "Maple", "Wayfinder"))
    ]
    for x0, y0, scale in [
        (-144.59, 168.88, 1.654),
        (-139.589, 173.59, 1.465),
        (-151.692, 172.116, 1.276),
        (-142.936, 159.149, 1.147),
        (-149.662, 157.301, 1.071),
        (-137.5, 164.791, 1.163),
        (-129.619, 173.853, 1.007),
        (-120.629, 166.365, 1.132),
        (-115.699, 175.864, 1.077),
        (-99.751, 184.887, 1.194),
        (-95.761, 167.115, 1.165),
        (-79.39, 166.795, 1.212),
        (-85.79, 187.668, 0.998),
        (-75.93, 187.702, 0.925),
        (-164.691, 194.378, 1.311),
        (-161.997, 201.618, 1.581),
        (-156.882, 211.885, 1.377),
        (-149.029, 213.707, 1.125),
        (-154.735, 222.715, 1.161),
        (-99.63, 214.811, 0.865),
        (-91.48, 214.774, 0.964),
        (-79.182, 215.012, 0.919),
        (-72.879, 229.231, 1.159),
        (-144.786, 231.837, 1.213),
        (-137.343, 232.89, 1.237),
        (-113.882, 231.108, 0.883),
        (-99.219, 232.116, 0.972),
    ]:
        for i in range(51):
            x = x0 + r.uniform(-1, 1) * i * 0.063
            y = y0 + r.uniform(-1, 1) * i * 0.064
            p = Point(x, y)
            if (
                blocked.contains(p)
                or min(((x - u) ** 2 + (y - v) ** 2 for u, v in obstacles), default=100) <= 4.271**2
            ):
                continue
            dist = solids.distance(p)
            if dist < 2.875:
                continue
            k = r.choice(["Tree 3", "Camphor 1", "Camphor 0", "Tree 1", "Tree 1"])
            w = min(scale, dist / 4.213)
            kit.instance(
                TREES,
                k,
                (x, y, 0.005),
                (w, w * r.uniform(0.879, 1.129), scale * r.uniform(0.972, 1.246)),
                r.uniform(0, tau),
                xinyi="tree",
            )
            saplings.append((round(x, 3), round(y, 3), k))
            obstacles.append((x, y))
            break
    areas = union_all(
        [
            box(-152, 154, -127, 175),
            box(-133, 160, -116, 176),
            box(-101.12, 165, -72, 188),
            box(-155, 204, -132, 220),
        ]
    ).difference(hard)
    small = prep(areas.buffer(-0.292))
    for _ in range(71):
        x, y = r.uniform(-154, -72), r.uniform(152, 189)
        if not small.contains(Point(x, y)):
            continue
        typ = r.choice(["Laurel", "Azalea", "Laurel", "Photinia"])
        for k in range(14):
            a = x + r.gauss(0, 1.389)
            c = y + r.gauss(0, 0.976)
            if not small.contains(Point(a, c)):
                continue
            d = r.uniform(0.611, 1.166)
            kit.instance(
                BEDS,
                typ,
                (a, c, 0.001),
                (d, d * r.uniform(0.817, 1.251), d * r.uniform(0.647, 1.01)),
                r.uniform(0, tau),
                xinyi="bush",
            )
    summary["shrub_count"] = sum(1 for row in kit.info["instances"] if row[-1].get("xinyi") == "bush")
