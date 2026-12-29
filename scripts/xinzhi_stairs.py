"""Two flights, diagonal and straight. The sloping cheeks use the true
rise at every tread. Keep the stone caps distinct from the garden terraces.
Numbers of treads and temporary planting are inferred, see the study file.
"""

from math import ceil, pi
from random import Random

import numpy as np
from botany import BEDS
from mesh import polygons
from shapely import Point, Polygon, box
from street import P
from xinzhi_ground import component
from xinzhi_plan import DECK, EAST_WALL, FOOT, PLINTH, RISE, flights, section


def quad(b, v, m):
    b.poly(v, m)


def risers(b, index):
    for j, (u, v, z) in enumerate(flights()):
        x, l, h = section(index, u)
        a, p, q = section(index, v)
        g = Polygon([(a, p), (x, l), (x, h), (a, q)])
        b.solid(g, -0.049, z - 0.069, "riser")
        b.solid(g.buffer(0.016, join_style="mitre"), z - 0.071, z, "steps")
        # Recessed dark grip and a short second line at the nosing.
        for d in (0.083, 0.116):
            b.box(x - d, (l + h) / 2, z - 0.001, 0.014, h - l - 0.118, 0.003, "zinc")
        if v - u > 0.12:
            for k in range(1, 5):
                xx, m, n = section(index, u + (v - u) * k / 5)
                b.box(xx, (m + n) / 2, z - 0.002, 0.008, n - m - 0.047, 0.003, "riser")
        for side in (-1, 1):
            start = l if side == -1 else h
            end = p if side == -1 else q
            # Continuous sloping top over each run. Keep level on landings.
            t = u + 0.384 / (FOOT - EAST_WALL) if v - u > 0.12 else v
            xx, ll, hh = section(index, t)
            mid = ll if side == -1 else hh
            for x0, y0, h0, x1, y1, h1 in [(x, start, z - RISE, xx, mid, z), (xx, mid, z, a, end, z)]:
                if x0 - x1 < 0.002:
                    continue
                support(b, x0, y0, h0, x1, y1, h1, side)
            if j in (0, 10, 21, 32):
                b.box(x - 0.027, start + 0.13 * side, z - 0.039, 0.066, 0.248, 0.346, "hallstone")


def support(b, x0, y0, z0, x1, y1, z1, side):
    # Cheek and coping share mitres along the skewed staircase.
    n = len(b.v)
    if side == -1:
        y0 -= 0.297
        y1 -= 0.297
    for a, c in ((0.0, -0.037), (0.0, 0.337), (0.0, 0.412)):
        for x, y, z in ((x1, y1, z1), (x0, y0, z0)):
            b.v.extend([(x, y, z + c if c > 0 else c), (x, y + 0.297, z + c if c > 0 else c)])
    for i in range(2):
        a = n + i * 4
        for loop in ([0, 2, 6, 4], [2, 3, 7, 6], [1, 5, 7, 3], [0, 4, 5, 1], [4, 6, 7, 5]):
            b.face([a + k for k in loop], "greycourse" if not i else "forestone")


def side(index, t):
    x, p, q = section(0, t)
    if index:
        return x, q + 0.301, section(1, t)[1] - 0.302
    return x, 280.439 + 6.329 * t, p - 0.303


def field(i, t, u):
    x, p, q = side(i, t)
    a, c, d = side(i, u)
    return Polygon([(x, p), (x, q), (a, d), (a, c)])


def foliage(kit, b, g, h, r, lamps):
    # Slope is carried by the stone courses. Each shrub grows on a
    # level shelf. Leaves use the same physical size as the south garden.
    for cut in polygons(g):
        stem = cut.buffer(-0.099, join_style="mitre")
        if stem.is_empty:
            continue
        group = BEDS
        if kit.info.get("edition", 0) >= 57:
            from heliotrope import HEDGE as group

            with kit.mesh(group, "四教 · 低花带", xinzhi="hedge") as bed:
                bed.solid(stem, h - 0.057, h + 0.214, "plumDark", "plumLeaf")
        else:
            b.solid(stem, h - 0.057, h + 0.214, "plumDark", "plumLeaf")
        edge = stem.exterior
        n = ceil(edge.length / 0.924)
        for j in range(n):
            u = edge.length * (j + 0.5) / n
            p = edge.interpolate(u)
            a = edge.interpolate(u - 0.027)
            c = edge.interpolate(u + 0.027)
            theta = np.arctan2(c.y - a.y, c.x - a.x)
            kit.instance(
                group,
                "Loropetalum skirt",
                (p.x, p.y, h - 0.014),
                (0.983, 0.875, 0.337),
                theta,
                xinzhi="skirt",
            )
        x, y, a, c = stem.bounds
        for x0 in np.arange(x + 0.327, a + 0.044, 0.809):
            for t in np.arange(y + 0.201, c + 0.123, 0.922):
                p = Point(x0, t)
                if not cut.covers(p) or p.distance(cut.boundary) < 0.192:
                    continue
                kit.instance(
                    group,
                    "Loropetalum top",
                    (x0, t, h + r.uniform(0.224, 0.264)),
                    (0.791, 0.801, 0.729),
                    r.uniform(-0.16, 0.23),
                    xinzhi="leaves",
                )
        if lamps:
            mid = 0.5 * (x + a)
            for y in np.arange(y + 1.71, c - 1.23, 6.126):
                if not stem.contains(Point(mid, y)):
                    continue
                b.cyl(mid, y, h, 0.285, 0.069, "zinc", 10)
                b.cyl(mid, y, h + 0.284, 0.033, 0.188, "steel", 13)
                b.cyl(mid, y, h + 0.315, 0.016, 0.154, "luminaire", 12)


def terraces(kit, b, index):
    r = Random(5820 + index)
    for j in range(7):
        # A shallow parapet around the upper landing, six planted risers
        # below it, and a low return at the pool side.
        t, u = j / 7, (j + 1) / 7
        x, p, q = side(index, t)
        a, c, d = side(index, u)
        z = PLINTH + (DECK - PLINTH) * (j + 0.452) / 7
        g = field(index, t, u)
        b.solid(g, -0.044, z - 0.074, "hallstone")
        b.solid(g.buffer(-0.137, join_style="mitre"), z - 0.075, z, "soil", "greenroof")
        b.solid(g.difference(g.buffer(-0.139, join_style="mitre")), z - 0.075, z + 0.046, "forestone")
        rim = field(index, t, t + 0.057)
        if not index:
            rim = rim.union(Polygon([(x, p), (x, p + 1.113), (a, c + 1.123), (a, c)]))
        area = rim.buffer(-0.122, join_style="mitre")
        b.solid(area, z - 0.162, z + 0.039, "soil")
        foliage(kit, b, area, z + 0.047, r, j % 2 == 0)
        if j == 6 and index:
            y = 0.5 * (c + d)
            b.box(a + 0.137, y, z - 0.112, 0.282, d - c, 0.945, "hallstone")
            b.box(a + 0.138, y, z + 0.814, 0.312, d - c + 0.066, 0.137, "forestone")
            for x0 in (a + 0.236,):
                b.box(x0, y, z + 0.933, 0.056, d - c - 0.177, 0.188, "zinc")
    if index:
        # Retaining return ends before the two upper paths meet.
        x, c, d = side(index, 1.0)
        for y in (c + 0.372, d - 0.351):
            b.cyl(x - 0.107, y, DECK, 0.873, 0.027, "railgrey", 8)
        b.rod(
            (x - 0.107, c + 0.372, DECK + 0.853),
            (x - 0.107, d - 0.351, DECK + 0.853),
            0.033,
            "steel",
            9,
        )
    else:
        g = box(EAST_WALL, 286.493, EAST_WALL + 0.172, 312.036)
        b.solid(g, DECK - 0.677, DECK + 0.117, "forestone")


def garden(kit):
    for i, title in enumerate(("斜向台阶与西南花圃", "北梯和中段花带")):
        with component(kit, title) as b:
            risers(b, i)
            terraces(kit, b, i)
    with component(kit, "路侧 · 草坪、引导灯和休息椅") as b:
        for y in (290.611, 315.483, 348.369, 359.325):
            x = -51.326
            b.box(x, y, -0.045, 1.367, 2.113, 0.16, "forestone")
            kit.instance(P, "Seat", (x, y, 0.115), 1, pi / 2, xinzhi="seat")
        for y in (282.316, 295.796, 311.513, 329.106, 344.289, 362.875):
            x = -50.377
            b.cyl(x, y, -0.037, 2.146, 0.058, "porcelain", 10, 0.032)
            b.cyl(x, y, 2.091, 0.142, 0.05, "alloy", 10, 0.228)
            b.cyl(x, y, 2.236, 0.037, 0.252, "luminaire", 14)
            b.cyl(x, y, 2.269, 0.061, 0.319, "porcelain", 16, 0.149)
