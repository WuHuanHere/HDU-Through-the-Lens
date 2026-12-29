"""May Fourth square. Relative section fitted to 0214 around the flag.
Keep one hole in the common grade mesh and continue the lawn southwards.
"""

from math import ceil, cos, pi, radians, sin
from random import Random

import numpy as np
from banner import GROUP
from banner import build as flag
from mesh import segments
from shapely import LineString, Point, Polygon, box, union_all
from traffic import place

C = (232.7, 479.952)
A = -86.6
B = 66.7
R = 30.346
TOE = 19.125
UPPER = 0.099
RISE = 1.219
LOW = UPPER - RISE
BASE = -1.573
BASIS = (
    "HDU Guide 2021 images 25-27. 2024 local 0214 orbit. Relative section, estimated surface finishes."
)
OWNER = "w580675627"
REFERENCES = dict(host=OWNER, basis=BASIS)
AISLES = [(-45.41, 2.61), (-0.76, 2.519), (42.32, 2.66)]


def polar(c, r, a):
    theta = radians(a)
    return c[0] + r * sin(theta), c[1] + r * cos(theta)


def arc(c, r, a, b, n=None):
    if not r:
        return [c]
    if n is None:
        n = max(2, ceil(abs(b - a) / 1.33))
    return [polar(c, r, float(t)) for t in np.linspace(a, b, n + 1)]


def ring(c, r1, r2, a, b, n=None):
    return Polygon(arc(c, r1, a, b, n) + arc(c, r2, b, a, n))


def local(r, a):
    return polar(C, r, a)


def row(r1, r2, a=A, b=B, n=None):
    return ring(C, r1, r2, a, b, n)


def rear_border():
    return [
        local(R - 3.915 * sin(pi * (u - B) / (360 + A - B)) ** 2, u)
        for u in np.linspace(B, 360 + A, 161)
    ]


def cut():
    return Polygon(arc(C, R, A, B) + rear_border()[1:-1])


def plaza():
    # The OSM lane through the forecourt continues under the two-storey gate.
    # The surface of the lane and surrounding parking is mostly the same stone.
    return union_all(
        [
            row(R - 0.15, 50.635, -74, 65),
            box(195.43, 512.68, 272.881, 545.552),
            Polygon(
                [
                    (180.755, 485.723),
                    (206.116, 481.072),
                    (214.522, 492.824),
                    (223.673, 518.531),
                    (200.155, 528.632),
                    (182.324, 520.366),
                ]
            ),
            Polygon(
                [
                    (250.104, 489.892),
                    (263.984, 489.591),
                    (274.921, 500.912),
                    (286.112, 503.824),
                    (289.182, 511.963),
                    (282.731, 518.56),
                    (270.839, 531.373),
                    (250.332, 528.222),
                ]
            ),
        ]
    )


def exclusion():
    return union_all([cut().buffer(0.33), plaza(), box(205.58, 462.037, 273.142, 487.79)])


def low_lawn(b):
    # Bank in the southern half is intentionally grassed. The stepped area
    # is on the other side of the two radial seams only.
    back = rear_border()
    edge = arc(C, TOE, B, 360 + A, 160)
    # True horizontal floor in front of the platform with a curved joint
    # where it meets the lower lawn. Both end vertices shared with the bank.
    g = Polygon(arc(C, TOE, A, B) + edge[1:-1])
    b.solid(g, BASE, LOW, "ash", "fanPaver")
    for (p, q), (x, y) in zip(segments(edge), segments(back)):
        base = [(*p, LOW), (*q, LOW), (*y, 0.0), (*x, 0.0)]
        b.poly(base[:3], "grass")
        b.poly([base[0], base[2], base[3]], "grass")
    # A semicircular podium; the 0207 overhead view also shows the lower
    # access steps on both sides. The pole stands on its own square plinth.
    ctr = (231.879, 482.245)
    for rad, z in [(11.451, 0.107), (11.016, 0.213), (10.559, 0.323)]:
        b.solid(ring(ctr, 0, rad, -92.8, 75.2), BASE + 0.06, LOW + z, "rosegranite", "fanGranite")
    b.solid(ring(ctr, 10.551, 10.586, -92.8, 75.2), LOW + 0.228, LOW + 0.324, "oldWhite")
    b.solid(ring(ctr, 11.469, 13.702, -92.8, 75.2), LOW - 0.03, LOW + 0.004, "rosegranite")
    for a in [-73.91, 58.031]:
        for i in range(6):
            r = 11.491 + i * 0.361
            b.plane(ring(ctr, r, r + 0.192, a - 3.59, a + 3.59), LOW + 0.008, "porcelain")
    for a in (-86.13, 65.93):
        for j in range(7):
            r = 7.61 + j * 1.692
            x, y = local(r, a)
            b.box(x, y, LOW - 0.073, 1.061, 1.327, 0.396, "greycourse", -radians(a))
            b.box(x, y, LOW + 0.322, 0.944, 1.147, 0.218, "ash", -radians(a))
            b.box(x, y, LOW + 0.523, 0.831, 1.052, 0.053, "soil", -radians(a))
    for r in [14.482, 16.944, 18.795]:
        b.plane(row(r, r + 0.046, A + 1, B - 1), LOW + 0.002, "riser")
    for a in np.arange(A + 3, B, 4.9):
        b.plane(row(14.492, 18.78, a, a + 0.059), LOW + 0.003, "riser")


def seating(kit):
    from verge import strip, tufts

    rev = kit.info.get("edition", 0) >= 37
    if rev:
        tufts(kit)
        lawn_rng = Random(733)
    grass = "fanTurf" if rev else "turf"
    with kit.mesh(GROUP, "五四广场 · 下沉铺地和半圆台", **REFERENCES) as b:
        low_lawn(b)
    with kit.mesh(GROUP, "五四广场 · 五道草阶与石座", **REFERENCES) as b:
        left = A
        # Each tread has a narrow stone seat, grass and a back gutter.
        for right, next_left in [(a - half, a + half) for a, half in AISLES] + [(B, None)]:
            for j in range(5):
                r = TOE + 2.13 * j
                z = LOW + (j + 1) * RISE / 6
                b.solid(row(r, r + 2.131, left, right), BASE, z - 0.036, "greycourse", grass)
                b.solid(row(r - 0.014, r + 0.642, left, right), z - 0.214, z, "fanGranite")
                b.solid(row(r + 0.675, r + 1.747, left, right), z - 0.052, z - 0.011, "soil", grass)
                if rev:
                    strip(kit, left, right, r + 1.211, z - 0.011, lawn_rng)
                b.solid(row(r + 1.792, r + 2.132, left, right), z - 0.087, z - 0.017, "fanBase")
                b.plane(row(r + 0.553, r + 0.588, left, right), z + 0.002, "riser")
                for a in np.arange(left + 0.173, right - 0.051, 3.261):
                    b.plane(row(r, r + 0.639, a, a + 0.051), z + 0.0021, "riser")
                for a in (left + 0.067, right - 0.107):
                    b.solid(row(r, r + 2.106, a, a + 0.116), z - 0.041, z + 0.011, "greycourse")
            b.solid(row(TOE + 10.65, R + 0.014, left, right), BASE, UPPER, "fanGranite")
            left = next_left
        for j, (a, h) in enumerate(AISLES):
            for k in range(12):
                r1 = TOE + (R - TOE) * (k / 12)
                r2 = TOE + (R - TOE) * ((k + 1) / 12)
                z = LOW + (k + 1) * RISE / 12
                b.solid(row(r1 - 0.009, r2 + 0.006, a - h, a + h), BASE, z, "fanBase")
                b.plane(row(r1, r1 + 0.137, a - h + 0.018, a + h - 0.018), z + 0.002, "fanGranite")
                for e in (0.045, 0.079):
                    b.plane(row(r1 + e, r1 + e + 0.011, a - h + 0.02, a + h - 0.02), z + 0.003, "riser")
            # Only the western entry has double stainless railings in 0214.
            if j == 0:
                for u in [a - h + 0.202, a + h - 0.202]:
                    for t in np.linspace(0.021, 1.01, 10):
                        r = TOE + (R - TOE) * t
                        x, y = local(r, u)
                        z = LOW + RISE * min(1, t)
                        b.cyl(x, y, z - 0.267, 1.201, 0.036, "rampTin", 10)
                    for top in [0.316, 0.608, 0.913]:
                        pts = [
                            (*local(TOE + (R - TOE) * t, u), LOW + RISE * max(0, min(1, t)) + top)
                            for t in [-0.035, 0, 1, 1.067]
                        ]
                        b.wire(pts, 0.033 if top < 0.75 else 0.046, "rampTin", 10)
        for a in (A + 0.19, B - 0.14):
            # Long exposed stone end wall of the last seat against the sloping grass.
            for k in range(6):
                z = LOW + (k + 1) * RISE / 6
                r = TOE + 2.13 * k
                b.solid(row(r, min(r + 2.131, R), a - 0.25, a + 0.22), BASE, z + 0.012, "greycourse")
    with kit.mesh(GROUP, "五四广场 · 格栅地灯", **REFERENCES) as b:
        for a in [-69.742, -23.18, 19.771, 54.86]:
            x, y = local(18.831, a)
            b.cyl(x, y, LOW - 0.103, 3.573, 0.123, "graphite", 16)
            b.cyl(x, y, LOW, 0.155, 0.183, "railgrey", 16, 0.155)
            b.cyl(x, y, LOW + 3.455, 1.423, 0.148, "lamp", 18)
            for i in range(27):
                b.cyl(x, y, LOW + 3.472 + 0.054 * i, 0.021, 0.184, "lampLouvre", 18)
            for dx in (-0.138, 0.138):
                b.box(x + dx, y, LOW + 3.451, 0.023, 0.073, 1.464, "railgrey")
            b.cyl(x, y, LOW + 4.894, 0.112, 0.188, "graphite", 16, 0.176)
        for a in np.arange(A + 0.78, B - 0.89, 2.95):
            if any(abs(a - centre) < 3.3 for centre, _ in AISLES):
                continue
            x, y = local(18.494, a)
            b.cyl(x, y, LOW - 0.003, 0.02, 0.103, "steel", 10)
            b.cyl(x, y, LOW + 0.011, 0.013, 0.074, "frosted", 10)
    flag(kit)


def parking(kit, stone):
    r = Random(5736)
    with kit.mesh(GROUP, "五四广场 · 弧形停车区与禁停线", **REFERENCES) as b:
        for rad in (30.667, 36.36, 39.614, 42.839):
            b.plane(row(rad, rad + 0.121, -62.16, 58.76).intersection(stone), 0.101, "rosegranite")
        for a in [-23.5, -18.7, -13.9, -9.1, 8.41, 13.21, 18.01, 22.81, 27.61, 32.41]:
            for r0 in [30.991, 34.132]:
                for left in [a - 2.236, a + 2.236]:
                    b.plane(
                        row(r0, r0 + 1.021, left - 0.083, left + 0.083).intersection(stone),
                        0.103,
                        "stripe",
                    )
            b.plane(row(35.489, 35.588, a - 1.573, a + 1.573).intersection(stone), 0.103, "stripe")
        for lo, hi in [(-7.0, 3.547), (35.114, 39.944)]:
            bed = row(30.671, 35.432, lo, hi, 15)
            b.plane(bed.boundary.buffer(0.063).intersection(stone), 0.102, "plateHoney")
            for a, c in [(lo, hi), (hi, lo)]:
                diag = LineString([local(30.75, a), local(35.334, c)])
                b.plane(diag.buffer(0.055).intersection(stone), 0.103, "plateHoney")
        for j, (a, index) in enumerate(
            [(-23.5, 1), (-18.7, 2), (-13.9, 6), (8.41, 2), (18.01, 5), (22.81, 4), (32.41, 3)]
        ):
            x, y = local(33.174 + r.uniform(-0.13, 0.13), a)
            assert stone.buffer(0.49).covers(Point(x, y))
            place(
                kit,
                index,
                x,
                y,
                0.099,
                -radians(a) + pi * (j % 3 == 0) + r.uniform(-0.046, 0.046),
                source=BASIS,
                court=OWNER,
            )
        # Short remaining kerb segments with dark hedges, interrupted at the radial routes.
        for a1, a2 in [(-69, -61), (-59, -49), (-41, -32), (42, 54)]:
            g = row(30.842, 32.481, a1, a2)
            b.solid(g, 0.066, 0.385, "ash", "soil")
            for d in (31.256, 32.007):
                for angle in np.arange(a1 + 0.5, a2, 0.857):
                    kit.instance(
                        "53 · 灌木 | Understorey",
                        "Laurel",
                        (*local(d, angle), 0.353),
                        r.uniform(0.804, 1.122),
                        angle,
                        basis=BASIS,
                    )
        for a in (A + 0.78, B - 1.1):
            for j in range(7):
                p = local(7.61 + j * 1.692, a + (-0.96 if a < 0 else 1.02))
                kit.instance(
                    "53 · 灌木 | Understorey",
                    "Photinia",
                    (*p, LOW + 0.539),
                    0.643,
                    j * 0.773,
                    basis=BASIS,
                )


def paving(kit, paved):
    stone = paved.intersection(plaza())
    with kit.mesh(GROUP, "五四广场 · 门前车道", **REFERENCES) as b:
        b.solid(stone, -0.032, 0.099, "fanPaver", bottom=False)
    parking(kit, stone)
    seating(kit)
    return paved.difference(plaza())
