"""Clipped fans, berry circles and the paired bands of the reflecting garden.
Centres are approximate. The greeting is the temporary 2024 installation
visible from both directions. No crowd, characters or sponsor boards copied.
"""

from math import atan2, ceil, sin, tau

import numpy as np
from botany import BEDS, TREES
from letterpress import emit
from mesh import polygons
from parterre import ROW, TOP
from reflecting_garden import BASIS, GROUP
from rill_planting import COVERS
from shapely import LineString, Point, Polygon, box
from shapely.affinity import scale
from shapely.prepared import prep

CENTRE = 2.58
BALLS = [
    # Distance to axis, distance north, radius, height, dark cultivar
    (11.977, 169.311, 1.95, 1.342, False),
    (12.421, 178.597, 1.778, 1.985, True),
    (12.734, 185.834, 1.872, 1.428, False),
    (12.17, 193.171, 2.048, 2.27, True),
    (12.502, 202.596, 1.827, 1.748, False),
    (12.029, 211.436, 1.936, 2.354, True),
    (11.95, 217.886, 2.108, 2.076, False),
    (11.847, 224.871, 1.886, 2.382, True),
    (12.172, 232.721, 2.113, 1.986, False),
    (11.953, 236.924, 1.923, 2.279, True),
    (12.275, 248.248, 1.934, 1.947, False),
    (12.382, 255.782, 1.799, 1.843, True),
    (12.256, 261.769, 1.989, 1.703, False),
    (11.96, 267.05, 1.973, 2.124, True),
]


def ellipse(x, y, w, d):
    return scale(Point(x, y).buffer(1, quad_segs=24), w, d)


def ribbons(s):
    def at(points):
        return [(CENTRE + s * u, v) for u, v in points]

    def stripe(points, thickness):
        return LineString(at(points)).buffer(thickness, quad_segs=10, join_style="round")

    def fan(points):
        return Polygon(at(points)).buffer(0.393).buffer(-0.189)

    # Long chains of scallops run on the inside of each straight path.
    hedge = box(15.589, 162.523, 17.934, 268.855)
    for y in np.arange(168.87, 271.91, 5.68):
        hedge = hedge.difference(ellipse(15.294, y, 1.013, 1.725))
    hedge = scale(hedge, s, 1, origin=(0, 0))
    from shapely.affinity import translate

    yield translate(hedge, CENTRE, 0), 0, 0.916
    for y in [165.52, 189.735, 205.945, 225.304, 250.39, 262.846]:
        yield stripe([(15.345, y), (17.416, y)], 0.474), 0, 0.754
    yield (
        fan([(14.93, 164.768), (9.12, 173.272), (8.746, 175.77), (13.216, 173.653), (15.02, 169.315)]),
        1,
        0.846,
    )
    yield (
        fan(
            [(14.716, 175.174), (12.597, 178.702), (4.711, 188.223), (5.769, 182.981), (9.397, 177.298)]
        ),
        1,
        0.839,
    )
    yield (
        fan(
            [
                (13.359, 180.712),
                (11.986, 185.557),
                (4.426, 189.411),
                (4.726, 186.338),
                (10.216, 181.237),
            ]
        ),
        0,
        1.044,
    )
    yield (
        fan(
            [
                (14.689, 191.75),
                (15.379, 198.136),
                (13.62, 209.153),
                (7.926, 224.226),
                (2.029, 229.549),
                (3.91, 224.151),
                (9.31, 207.219),
                (7.524, 201.075),
                (9.27, 197.879),
            ]
        ),
        0,
        0.928,
    )
    yield (
        fan(
            [
                (14.069, 205.784),
                (10.263, 216.228),
                (4.777, 227.33),
                (3.968, 232.635),
                (1.39, 227.52),
                (6.477, 219.935),
                (10.922, 203.178),
            ]
        ),
        1,
        0.93,
    )
    yield stripe([(7.906, 202.412), (7.917, 209.637), (5.242, 217.929)], 0.802), 1, 0.758
    yield stripe([(4.715, 225.825), (5.821, 230.645), (8.794, 236.614)], 0.766), 2, 0.745
    yield stripe([(9.924, 247.8), (8.717, 251.689), (5.913, 257.579)], 1.124), 1, 1.05
    yield stripe([(12.321, 251.173), (10.918, 254.368), (7.194, 258.337)], 1.24), 0, 0.84
    yield stripe([(8.736, 258.983), (6.178, 259.182), (2.68, 259.531)], 1.421), 0, 0.883
    yield stripe([(8.118, 257.689), (9.797, 256.303), (11.082, 253.552)], 0.723), 1, 1.16


def covers(kit, b, g, style, h, r):
    """Inset solid stem and soil core with a linked leaf layer on top and sides."""
    if g.area < 0.39:
        return 0
    center = g.buffer(-0.137, quad_segs=4)
    if center.is_empty:
        return 0
    compact = kit.info.get("edition", 0) >= 49
    row = COVERS[style] if compact else ROW[style]
    if compact:
        h = h * 0.769
    skin = ("glossMid", "plumLeaf", "stemRed") if compact else ("spring", "wine", "olive")
    b.solid(g.buffer(-0.034), -0.022, 0.024, "soil")
    b.solid(
        center,
        0.018,
        h - 0.063,
        skin[style] if compact else ("shade", "wine", "olive")[style],
        skin[style],
    )
    b.solid(center.buffer(-0.043), h - 0.065, h - 0.034 if compact else h + 0.012, skin[style])
    count = 0
    for p in polygons(center):
        ring = p.exterior
        length = ring.length
        n = ceil(length / 0.897)
        for j in range(n):
            t = (j + 0.5) * length / n
            spot = ring.interpolate(t)
            a = ring.interpolate(max(0.0, t - 0.041))
            c = ring.interpolate(min(length, t + 0.041))
            angle = atan2(c.y - a.y, c.x - a.x)
            size = r.uniform(0.898, 1.049)
            kit.instance(
                BEDS,
                row + " skirt" if compact else row,
                (spot.x, spot.y, 0.021),
                (size, 1.061, (h - 0.013) / 0.771) if compact else (size, 0.422, h * 0.97 / 0.329),
                angle,
                garden="skirt",
            )
            count += 1
        a, b0, c, d = p.bounds
        mask = prep(p)
        for i, x in enumerate(np.arange(a + 0.463, c - 0.139, 0.953)):
            for y in np.arange(b0 + 0.182 + (i % 2) * 0.488, d, 0.934):
                pt = Point(x, y)
                if not mask.covers(pt):
                    continue
                kit.instance(
                    BEDS,
                    row + " top" if compact else row,
                    (x, y, h if compact else h - 0.268),
                    (r.uniform(0.875, 1.14), r.uniform(0.895, 1.196), r.uniform(0.918, 1.169)),
                    r.uniform(-0.33, 0.33),
                    garden="top",
                )
                count += 1
    return count


def plant(garden, kit):
    compact = kit.info.get("edition", 0) >= 49
    if compact:
        from rill_planting import clipping

        clipping(kit)
    r = garden.r
    fields = 0
    palisade = garden.paths.buffer(1.678, quad_segs=5)
    turf = garden.grass.difference(palisade)
    if compact:
        turf = turf.difference(box(-2.821, 186.893, 7.767, 191.85).buffer(0.926))
    with kit.mesh(GROUP, "中轴 · 绿篱和灌木带", basis=BASIS, osm="w524126180") as b:
        for s in (-1, 1):
            used = Point().buffer(0.3)
            rows = []
            for g, i, h in ribbons(s):
                # Higher borders own any overlap at joints.
                rows.append((h, g.intersection(turf), i))
            for h, g, i in sorted(rows, key=lambda p: -p[0]):
                geom = g.difference(used).simplify(0.046, preserve_topology=True)
                if geom.area < 0.58:
                    continue
                fields += covers(kit, b, geom, i, h, r)
                used = used.union(g.buffer(0.063))
            for j, (u, v, rad, h, wine) in enumerate(BALLS):
                x = CENTRE + u * s
                p = Point(x, v)
                gap = garden.paths.distance(p)
                radius = min(gap - 1.114, rad)
                if radius < 0.941:
                    continue
                if compact:
                    k = COVERS[int(wine)] + " globe"
                    kit.instance(
                        BEDS,
                        k,
                        (x, v, 0.016),
                        (radius / 1.68, radius / 1.774, h / 1.963),
                        r.random() * tau,
                        garden="ball",
                        arc=j,
                    )
                    kit.instance(
                        BEDS,
                        k,
                        (x + 0.063, v - 0.088, 0.006),
                        (radius / 1.791, radius / 1.711, h / 2.119),
                        r.random() * tau,
                        garden="infill",
                    )
                    continue
                k = TOP[2 if wine else 1]
                kit.instance(
                    BEDS,
                    k,
                    (x, v, 0.016),
                    (radius / 0.837, radius / 0.905, h / 1.563),
                    r.random() * tau,
                    garden="ball",
                    arc=j,
                )
                kit.instance(
                    BEDS,
                    k,
                    (x + 0.083, v - 0.096, 0.026),
                    (radius / 0.879, radius / 0.951, h / 1.637),
                    r.random() * tau,
                    garden="infill",
                )
            for j, v in enumerate((236.8,)):
                x = CENTRE + s * 4.418
                g = ellipse(x, v, 2.143, 2.306)
                fields += covers(kit, b, g, 1, 0.942, r)
    # Plant each crescent with one of the two alternating treatments.
    for west, j, v, g in garden.bowls:
        a, c, d, e = g.bounds
        for row, x in enumerate(np.arange(a + 0.186, d, 0.42)):
            for y in np.arange(c + 0.227 + (row % 2) * 0.217, e, 0.482):
                pt = Point(x, y)
                if not g.buffer(-0.059).covers(pt):
                    continue
                if j % 2 == 0:
                    k = "Phlox " + str(r.randrange(2))
                    z = 0.117
                    size = r.uniform(0.858, 1.248)
                    kit.instance(
                        BEDS,
                        k,
                        (x, y, z),
                        (size, size, r.uniform(0.613, 0.872)),
                        r.random() * tau,
                        garden="flower",
                    )
                else:
                    kit.instance(
                        BEDS,
                        "Bentgrass " + str(r.randrange(7)),
                        (x, y, 0.119),
                        (0.536, 0.538, 1.41),
                        r.random() * tau,
                        garden="sod",
                    )
    # Trimmed lawn meets granite without a dark trench.
    with kit.mesh(GROUP, "中轴 · 草沿与射灯", basis=BASIS) as b:
        for s in (-1, 1):
            for y in (167.137, 175.446, 198.122, 208.84, 219.62, 231.655, 253.77, 264.21):
                x = CENTRE + 14.891 * s
                if garden.paths.distance(Point(x, y)) < 1.424:
                    continue
                b.cyl(x, y, 0.0, 0.283, 0.035, "steel", 8)
                b.cyl(x, y, 0.213, 0.166, 0.063, "enamel", 12)
                b.cyl(x, y, 0.334, 0.07, 0.093, "railgrey", 16)
                b.cyl(x, y, 0.305, 0.061, 0.071, "lamp", 16)
    garden.measure["leaf_patches"] = fields


def letters(kit):
    # Temporary freestanding lettering. Model the staggered bases physically.
    xs = (-2.26, -1.052, -0.335, 0.777, 2.105, 4.113, 5.301, 6.567)
    ys = (192.24, 192.893, 192.027, 192.84, 193.39, 193.193, 192.48, 191.563)
    colors = (
        "porcelain",
        "helloSky",
        "helloOchre",
        "porcelain",
        "helloRose",
        "helloSky",
        "porcelain",
        "helloGreen",
    )
    for j, (x, y, a, m) in enumerate(zip(xs, ys, "HELLOHDU", colors)):
        if kit.info.get("edition", 0) >= 49:
            x = (-1.602, -0.594, 0.315, 1.28, 2.418, 4.196, 5.205, 6.231)[j]
            y = (189.96, 190.456, 190.878, 191.083, 191.29, 191.054, 190.609, 190.181)[j]
        else:
            y -= 1.646
        h = 0.934 if a != "O" else 1.153
        w = 0.753 if a != "O" else 1.137
        with kit.mesh(
            GROUP,
            "中轴 · 2024 临时字景 " + str(j + 1) + " " + a,
            basis="0053 and 0197. Temporary, estimated. No evidence of permanent installation.",
            garden="letter",
        ) as b:
            emit(b, a, (x, y, h * 0.5 + 0.085), w, h, m, 0.031 * sin(j * 0.84), depth=0.158)
            b.box(x, y - 0.061, 0.004, w + 0.038, 0.344, 0.088, "railgrey")
            for u in (-0.21, 0.21):
                b.cyl(x + u, y - 0.211, 0.083, 0.018, 0.018, "zinc", 8)


def grove(garden, kit, land, water, solids):
    """Rows of tall trees flank the bare promenade. No new geodetic points."""
    r = garden.r
    stems = []
    for _, key, p, _, _, _ in kit.info["instances"]:
        if (
            key.startswith(("Camphor ", "Maple ", "Tree ", "Ginkgo ", "Willow"))
            and -56 < p[0] < 60
            and 106 < p[1] < 310
        ):
            stems.append(p[:2])
    n = 0
    for a in garden.aprons:
        district = a.difference(water.buffer(0.117)).difference(land.buffer(0.214))
        if district.is_empty:
            continue
        with kit.mesh(GROUP, "中轴 · 疏林树阵", basis=BASIS) as b:
            b.solid(district, -0.049, 0.125, "greycourse", "grass")
            b.solid(district.boundary.buffer(0.091), 0.052, 0.151, "greycourse", "gardenCap")
        plot = prep(district.buffer(-1.207))
        for i in range(168):
            p = Point(r.uniform(a.bounds[0], a.bounds[2]), r.uniform(a.bounds[1], a.bounds[3]))
            x, y = p.x, p.y
            if (
                not plot.contains(p)
                or min(((x - u) ** 2 + (y - v) ** 2 for u, v in stems), default=101) < 4.88**2
            ):
                continue
            stems.append((x, y))
            v = r.uniform(0.858, 1.211)
            k = r.choice(["Tree 1", "Tree 3", "Tree 0", "Camphor 0", "Camphor 1", "Ginkgo 0"])
            kit.instance(
                TREES,
                k,
                (x, y, 0.108),
                (v, v * r.uniform(0.921, 1.034), v * r.uniform(0.911, 1.21)),
                r.uniform(0, tau),
                garden="grove",
            )
            n += 1
    garden.measure["grove"] = n
