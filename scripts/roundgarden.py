"""Five lobed planting at the Jinsha junction, seen in 0134_2560.
Continuous shaped meshes support three reusable leafy surface sprays.
"""

from math import cos, pi, sin, tau
from random import Random

import numpy as np
from botany import BEDS
from leafwork import blade
from shapely import Point, Polygon
from shapely.affinity import rotate, scale, translate


def sprigs(kit):
    for i, tone in enumerate(
        (
            ("glossLeaf", "glossBud", "glossMid"),
            ("glossMid", "glossDark", "glossLeaf"),
            ("oldRed", "leafRed", "stemRed"),
        )
    ):
        r = Random(663024 + i)
        u = r.uniform
        with kit.mesh("MASTER", f"Spring flush {i}", smooth_sprays=True) as b:
            for k in range(12):
                a = k * 2.39996
                d = u(0.06, 0.167)
                h = u(0.026, 0.095)
                p = (d * cos(a), d * sin(a), h)
                b.rod((p[0] * 0.41, p[1] * 0.41, -0.096), p, 0.00288, "bark", 4, 0.00161)
                for j in range(5):
                    origin = (p[0] * (0.72 + 0.07 * j), p[1] * (0.72 + 0.07 * j), h - 0.079 + j * 0.017)
                    blade(
                        b,
                        origin,
                        a + 2.39996 * j + u(-0.3, 0.33),
                        u(0.047, 0.093),
                        u(0.014, 0.029),
                        u(0.014, 0.067),
                        u(-0.64, 0.64),
                        u(0.003, 0.009),
                        r.choice(tone),
                        False,
                    )


def bed(kit, b, p, high, purple=False):
    r = Random(round(p.centroid.y * 1000 + 100 * p.area))
    u = r.uniform
    start = list(p.exterior.coords)[:-1]
    m = "oldRed" if purple else "glossMid"
    lo = 0.19
    centre = np.array(p.centroid.coords[0])
    # Gently domed sheared surface over shadowed lower branches.
    first = len(b.v)
    n = len(start)
    samp = np.array(start) - centre
    cuts = [
        (0.768, lo),
        (0.925, lo + 0.123),
        (0.997, high - 0.157),
        (0.939, high - 0.036),
        (0.778, high),
        (0.273, high + 0.022),
    ]
    for i, (relative, z) in enumerate(cuts):
        for x, y in centre + samp * relative:
            b.v.append((x, y, z + u(-0.024, 0.023)))
        if i:
            for j in range(n):
                k = first + (i - 1) * n
                u0, v0 = k + j, k + (j + 1) % n
                b.face((u0, v0, v0 + n, u0 + n), m)
    k = first + (len(cuts) - 1) * n
    b.v.append((*centre, high + 0.051))
    for j in range(n):
        b.face((k + j, k + (j + 1) % n, k + n), m)
    b.face(range(first + n - 1, first - 1, -1), m)
    line = p.exterior
    a, c, d, e = p.bounds
    density = 0.268

    def add(x, y, z, scale):
        k = 2 if purple else (0 if r.random() > 0.52 else 1)
        kit.instance(
            BEDS,
            f"Spring flush {k}",
            (x, y, z),
            scale,
            u(0, tau),
            bed="0134 / colour and plan estimated",
        )

    inner = p.buffer(-0.088)
    for j, y in enumerate(np.arange(c, e, density)):
        for x in np.arange(a + (j % 2) * 0.139, d, density):
            q = Point(x + u(-0.059, 0.047), y + u(-0.048, 0.049))
            if inner.contains(q):
                add(q.x, q.y, high + u(-0.033, 0.019), u(0.817, 1.171))
    for d in np.arange(0, line.length, 0.229):
        q = line.interpolate(d)
        add(q.x, q.y, high + u(-0.158, -0.102), u(0.846, 1.165))
        if not purple:
            add(q.x, q.y, high + u(-0.493, -0.345), u(0.791, 1.04))


def build(kit, centre, radius):
    sprigs(kit)
    x, y = centre
    c = Point(x, y)
    with kit.mesh(
        "48 · 花坛 | Beds", "金沙东路 · 五瓣绿岛", basis="w331501407 + 0134_2560. Plants inferred."
    ) as b:
        b.cyl(x, y, -0.186, 0.325, radius + 0.04, "kerb", 144)
        b.cyl(x, y, 0.109, 0.071, radius - 0.183, "grass", 144)
        b.ring(x, y, 0.121, radius - 0.065, 0.113, 0.119, "cap", 144)
        b.ring(x, y, 0.239, radius - 0.061, 0.106, 0.012, "stripe", 144)

        def corner(a):
            w = 4.086 + 0.842 * cos(5 * (a - 0.295))
            return (x + w * cos(a), y + w * sin(a))

        flower = Polygon([corner(i * tau / 170) for i in range(170)])
        bed(kit, b, flower, 0.993)
        for k in range(5):
            a = 0.295 + k * tau / 5
            t = a + pi / 5
            # Moon-shaped border plantings at the tips and round leaf clusters in the gaps.
            patch = scale(Point(0, 0).buffer(1.0, quad_segs=12), 1.489, 3.297)
            patch = translate(
                rotate(patch, a, use_radians=True), x + 9.612 * cos(a), y + 9.612 * sin(a)
            )
            shape = c.buffer(radius - 0.334, quad_segs=44).intersection(patch)
            from shapely.geometry.polygon import orient

            bed(kit, b, orient(shape), 0.558, True)
            mid = Point(x + 6.781 * cos(t), y + 6.781 * sin(t))
            ball = mid.buffer(1.547 if k % 2 else 1.658, quad_segs=16)
            cut = Point(x + 8.689 * cos(t + 0.063), y + 8.689 * sin(t + 0.063)).buffer(
                0.844, quad_segs=12
            )
            bed(kit, b, orient(ball.difference(cut)), 0.873)
