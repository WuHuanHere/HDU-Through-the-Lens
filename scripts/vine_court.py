"""Inferred paving pattern, bike strip and planting pocket at the east entrance.

B shows green parked bikes beyond the lower colonnade, light
rectangular slabs with short runs of darker setts, and a liana at the end
pier that grows directly out of soil. Only one bike strip is visible enough
to place. Geometry and positions below are not surveyed infrastructure.
"""

from math import pi
from random import Random

import shapely as sh
from vine_bays import EDGE, EVIDENCE, HALF, LANDING, MARK, SLAB

BAY = "52l · 廊侧单车 | Cycles"
FLOOR = MARK + "flag"
SETT = MARK + "sett"


def strip(site):
    return sh.box(
        0.561, site.tip[1] - 5.261, site.apron[0] + 0.337, site.tip[1] - EDGE + 0.025
    )


def bike_row(kit, site):
    r = Random(59673)
    deck = strip(site)
    slots = []
    for j in range(13):
        if j in (3, 8, 9):
            continue
        x = site.apron[0] - 2.208 - 0.841 * j + r.uniform(-0.074, 0.067)
        y = site.tip[1] - 3.708 + r.uniform(-0.107, 0.13)
        assert deck.contains(sh.box(x - 0.38, y - 0.95, x + 0.38, y + 0.95))
        xp, yp = site.world(x, y)
        # Reuse the editable 3D bicycle with spokes, basket and kickstand.
        kit.instance(
            BAY,
            "City cycle 1",
            (xp, yp, SLAB),
            r.uniform(0.939, 1.006),
            site.angle + 0.5 * pi + r.uniform(-0.115, 0.151),
            basis=EVIDENCE,
        )
        slots.append((xp, yp))
    return slots


def paving(kit, site):
    left = site.cx + 0.877
    x0 = left + 0.004
    low = site.tip[1] - EDGE - 0.014
    # Stay inside the mapped pedestrian court, including the change in
    # width at the return. Leave two gaps for the side step and the stem.
    h = site.cy + 4.357 - low
    n = 12
    d = 9.293 / n
    t = site.cy - 3.21
    root = (site.apron[0] + 0.005, site.apron[1] + HALF + 0.539)
    socket = sh.Point(root).buffer(0.518, quad_segs=9)
    entry = sh.box(
        site.apron[0] - 0.203,
        low - 0.18,
        site.apron[0] + 0.46,
        site.tip[1] + EDGE + 0.011,
    )
    facade = sh.box(x0, low, x0 + n * d, low + h)
    inside = sh.box(x0, low, site.apron[0] + 0.405, site.tip[1] + EDGE - 0.073)
    # One continuous finish. Joint strips and slabs subtract the same shapes.
    bed = facade.difference(sh.union_all([socket, entry, inside]))
    seams = sh.union_all(
        [
            sh.box(x0, y - 0.118, x0 + d * n, y + 0.118)
            for y in (t - 0.844, t + 0.82, t + 5.805, t + 7.397)
        ]
    ).intersection(bed)
    slabs = bed.difference(seams)
    with site.mesh(kit, LANDING, "藤廊东口 · 大板与青灰石条") as b:
        b.solid(bed, SLAB - 0.009, SLAB + 0.0009, MARK + "slate")
        for j in range(n):
            u = x0 + j * d
            for i in range(20):
                v = low + h * i / 20
                tile = slabs.intersection(sh.box(u, v, u + d, v + h / 20))
                if tile.area > 0.002:
                    b.solid(
                        tile.buffer(-0.0027, join_style="mitre"),
                        SLAB - 0.006,
                        SLAB + 0.0042,
                        FLOOR,
                    )
        for obj in sh.get_parts(seams):
            a, bottom, c, top = obj.bounds
            for j in range(3):
                w = (top - bottom) / 3
                for i in range(62):
                    length = (c - a) / 62
                    start = a + length * i
                    p = sh.box(
                        start + 0.0015,
                        bottom + j * w + 0.0015,
                        start + length - 0.0015,
                        bottom + (j + 1) * w - 0.0015,
                    )
                    segment = p.intersection(obj)
                    if segment.area > 0.0008:
                        b.solid(segment, SLAB - 0.004, SLAB + 0.004, SETT)
        b.solid(socket.buffer(-0.009), SLAB - 0.002, SLAB + 0.008, MARK + "earth")
    for j in range(7):
        x, y = root
        kit.instance(
            BAY,
            "Grass · 麦冬" + str(j % 3),
            (
                *site.world(x + 0.193 * (j % 3 - 1), y + 0.203 * (j // 3 - 1)),
                SLAB + 0.008,
            ),
            0.621,
            site.angle + j * 2.395,
            basis=EVIDENCE,
        )
    kit.info["wenyi_bays"].update(
        bicycles=bike_row(kit, site), pocket=site.world(*root)
    )
