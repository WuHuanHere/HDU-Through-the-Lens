"""Gutter seams, tactile paving, iron covers, evergreen litter and cycle bays.
Placement is illustrative. The measured road junctions have priority over all fixtures.
"""

from math import cos, pi, sin, tau
from random import Random

import numpy as np
import shapely as shp
from shapely import LineString, Point
from street import P


def hatch(kit):
    with kit.mesh("MASTER", "雨水 · 铸铁") as b:
        b.cyl(0, 0, -0.029, 0.029, 0.399, "mastic", 36)
        b.ring(0, 0, 0, 0.344, 0.023, 0.006, "zinc", 36)
        b.cyl(0, 0, 0, 0.004, 0.319, "zinc", 36)
        b.ring(0, 0, 0.004, 0.288, 0.01, 0.004, "steel", 36)
        for n in range(-10, 11):
            y = 0.0243 * n
            W = (0.261**2 - y * y) ** 0.5
            for x in np.arange(-W + 0.012, W - 0.01, 0.053):
                if abs(x) < 0.13 and abs(y) < 0.08:
                    continue
                b.box(x, y, 0.0039, 0.032, 0.005, 0.003, "steel", (-1) ** n * 0.53)
        for s in [-1, 1]:
            b.box(0.234 * s, 0, 0.004, 0.027, 0.056, 0.002, "black")
        for n in range(3):
            b.box(0, 0.043 * (n - 1), 0.004, 0.167, 0.014, 0.008, "steel")


def dry_leaf(b, x, y, z, size, a, bend, shade):
    # Narrow asymmetric curved leaf. Fold supported by two low corners and the stem.
    start = len(b.v)
    for u, v, t in (
        (-0.49, 0, 0.017),
        (-0.115, -0.18, 0.053),
        (0.177, -0.13, 0),
        (0.56, 0, 0.126),
        (0.18, 0.12, 0.027),
        (-0.18, 0.177, 0.096),
        (-0.117, 0, bend),
        (0.15, 0, 0.086),
    ):
        b.v.append(
            (x + size * (u * cos(a) - v * sin(a)), y + size * (v * cos(a) + u * sin(a)), z + size * t)
        )
    for face in [(0, 1, 6), (1, 2, 7, 6), (2, 3, 7), (7, 3, 4), (5, 6, 7, 4), (0, 6, 5)]:
        b.face([start + i for i in face], shade)


def edge_details(kit, axis, section, cuts, crossings, islet, cycle, sidewalk, ends, protection, pits):
    r = Random(27027)
    u = r.uniform
    homes = shp.union_all(pits)
    verge = islet.difference(homes.buffer(0.107)).buffer(-0.093)
    track = cycle.difference(islet).difference(ends).buffer(-0.086)
    path = sidewalk.difference(ends).buffer(-0.153)
    for o in [path, track, verge]:
        shp.prepare(o)
    hatch(kit)

    def clear(d, w):
        return all(abs(d - s) > w + radius for s, radius, _ in cuts) and all(
            abs(d - s) > 3 + w for s, _ in crossings
        )

    def along(d, dx):
        return section(axis, d, dx)[:2]

    with kit.mesh("04 · 铺装 | Circulation", "学林 · 接缝与缘带", basis="illustrative") as b:
        for side in (1, -1):
            for d in np.arange(1.28, axis.length - 1, 1.794):
                if not clear(d, 1):
                    continue
                x, y, a = section(axis, d, side * 4.29)
                b.box(x, y, 0.073, 1.791, 0.358, 0.005, "mastic", a)
                x, y, a = section(axis, d, side * 4.504)
                if verge.intersects(Point(*along(d, side * 4.683))):
                    b.box(x, y, 0.086, 1.783, 0.046, 0.076, "kerb", a)
            for d in np.arange(1.07, axis.length - 1, 0.534):
                x, y, a = section(axis, d, side * 10.066)
                if not path.covers(Point(x, y).buffer(0.232)):
                    continue
                for n in range(-2, 3):
                    b.box(
                        x - sin(a) * n * 0.053,
                        y + cos(a) * n * 0.053,
                        0.139,
                        0.466,
                        0.019,
                        0.005,
                        "kerb",
                        a,
                    )
            # Thin irregular bituminous seals on a few road cuts.
            for _ in range(24):
                d = u(8, axis.length - 8)
                if not clear(d, 5.6):
                    continue
                centre = u(1.97, 3.39) * side
                last = along(d, centre)
                jitter = u(-0.09, 0.09)
                for j in range(r.randrange(8, 24)):
                    centre = max(-3.8, min(3.8, centre + u(-0.16, 0.15) + jitter))
                    cur = along(d + 0.231 * (j + 1), centre)
                    b.beam(last, cur, 0.0741, u(0.013, 0.038), 0.0016, "mastic")
                    last = cur
            for d in np.arange(12.86, axis.length - 3, 38.532):
                if not clear(d, 6):
                    continue
                x, y, a = section(axis, d, side * u(1.18, 1.677))
                kit.instance(
                    P, "雨水 · 铸铁", (x, y, 0.0745), 1, a + u(-0.61, 0.61), basis="illustrative"
                )
    # Keep a scattering layer in summer too. This is dry leaf litter, not a seasonal decal.
    with kit.mesh("54 · 草丛", "学林 · 风积叶与树池", basis="illustrative") as b:
        shades = ("oldRed", "stemFan", "soil", "olive", "timber", "bark")
        for side in [-1, 1]:
            for j in range(566):
                d = u(3, axis.length - 3)
                where = r.choice([6.81, 6.93, 9.21, 9.28, 9.813, 13.53, 4.78, 5.34, 5.51, 6.212])
                for k in range(r.randint(2, 11)):
                    x, y, a = section(axis, d + r.gauss(0, 0.39), side * (where + r.gauss(0, 0.164)))
                    layer = next(
                        (
                            z
                            for g, z in [(verge, 0.164), (track, 0.086), (path, 0.136)]
                            if shp.intersects_xy(g, x, y)
                        ),
                        None,
                    )
                    if layer is None:
                        continue
                    dry_leaf(
                        b,
                        x,
                        y,
                        layer + 0.0004,
                        u(0.067, 0.167),
                        u(0, tau),
                        u(-0.022, 0.089),
                        r.choice(shades),
                    )
        for pit in pits:
            c = pit.centroid
            for _ in range(21):
                x, y = u(-0.615, 0.615), u(-0.569, 0.569)
                if x * x + y * y > 0.111:
                    dry_leaf(
                        b, c.x + x, c.y + y, 0.116, u(0.049, 0.139), u(0, tau), 0.117, r.choice(shades)
                    )
    # Side-by-side parking stays on the outer side of the walkway. Exact locations unverified.
    available = sidewalk.difference(ends).difference(protection)
    occupied = []
    for row, side in [
        (-209, 1),
        (-186, 1),
        (-150, 1),
        (-103, -1),
        (-62, 1),
        (-8, -1),
        (14, -1),
        (39, 1),
        (70, 1),
        (110, 1),
        (119, -1),
        (148, 1),
        (188, 1),
        (227, -1),
    ]:
        for j in range(r.randrange(5, 15)):
            d = axis.project(Point(row, 620)) + j * 0.793
            if not clear(d, 2.92) or r.random() < 0.175:
                continue
            x, y, a = section(axis, d, side * u(12.667, 12.721))
            theta = a + pi / 2 * side + u(-0.076, 0.091)
            envelope = LineString(
                [(x + s * 0.649 * cos(theta), y + s * 0.649 * sin(theta)) for s in (-1, 1)]
            ).buffer(0.358)
            if not available.covers(envelope) or any(envelope.intersects(g) for g in occupied):
                continue
            occupied.append(envelope)
            kit.instance(P, "Bike", (x, y, 0.135), u(0.946, 1.054), theta, basis="staged parking")
    print("CYCLE BAYS", len(occupied), flush=True)
