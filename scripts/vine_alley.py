"""Concrete service lane w512992124 beside the north edge of Wenyi.

Its mapped centre and surface are retained. Dimensions, tiles, bollard-free
turns, tree pits, rubber hump and arrow position are readings of winter A
at an *estimated* scale. No direction of travel is inferred for routing.
"""

from itertools import pairwise
from math import atan2, cos, hypot, pi, sin
from random import Random

import shapely as sh
from shapely.affinity import affine_transform
from vine_bays import DARK, EVIDENCE, GRIT, MARK, MORTAR, STEEL, Site

LANE = "52k · 文一苑树行与步道 | Avenue"
RUN = "w512992124"
TERRAZZO = MARK + "ceramic"
ROAD = MARK + "concrete"
CURB = MARK + "coping"
CAUTION = MARK + "rubber"
YELLOW = MARK + "ochre"
SOIL = MARK + "earth"
PIT = 0.449
PIT_AT = -3.144
STREET = 2.45
INNER = -5.041
OUTER = -2.45
LEVEL = 0.186
ROAD_Z = 0.074


class Verge:
    """Road-relative coordinates. A setback for circulation follows the actual line."""

    def __init__(self, items):
        obj = next(o for o in items if o.uid == RUN)
        assert obj["surface"] == "concrete" and obj["highway"] == "service"
        self.start, self.finish, *_ = obj.g.coords
        self.length = hypot(
            self.finish[0] - self.start[0], self.finish[1] - self.start[1]
        )
        assert self.finish[0] > self.start[0] and 71 < self.length < 72
        self.angle = atan2(
            self.finish[1] - self.start[1], self.finish[0] - self.start[0]
        )
        self.c, self.s = cos(self.angle), sin(self.angle)
        self.first = -0.51
        self.last = self.length - 1.60
        # Twin lights on this road are 30.3 m apart. Weave between those
        # placements instead of removing them, including their footings.
        self.positions = [
            3.16,
            9.71,
            16.89,
            23.57,
            30.46,
            37.42,
            45.12,
            51.735,
            58.68,
            65.322,
        ]
        self.sockets = [
            sh.box(x - PIT, PIT_AT - PIT, x + PIT, PIT_AT + PIT) for x in self.positions
        ]
        self.plan = sh.box(self.first, INNER, self.last, OUTER)
        self.walk = self.transform(self.plan)
        self.cement = self.transform(
            sh.box(2.489, -STREET - 0.05, self.length - 0.54, STREET + 0.05)
        )
        self.approach = Site(items)
        self.hump = self.length - 9.642
        self.hump_mark = self.hump - 3.464
        self.hatch = self.approach.world(8.43, 6.117)
        self.service = sh.Point(self.hatch).buffer(0.848)

    def point(self, x, y):
        return (
            self.start[0] + self.c * x - self.s * y,
            self.start[1] + self.s * x + self.c * y,
        )

    def transform(self, geometry):
        return affine_transform(
            geometry, [self.c, -self.s, self.s, self.c, *self.start]
        )

    def local(self, pos):
        x, y = pos[0] - self.start[0], pos[1] - self.start[1]
        return (self.c * x + self.s * y, self.c * y - self.s * x)

    def height(self, x):
        distance = min(x - self.first, self.last - x)
        return 0.1015 + (LEVEL - 0.1015) * min(1.0, max(0.0, distance / 1.365))

    def to_world(self, b, grade=False):
        b.v = [
            (
                *self.point(x, y),
                self.height(x) + z - LEVEL if grade and z > 0.011 else z,
            )
            for x, y, z in b.v
        ]


def sidewalk(kit, row):
    # A drained base, true sunken soil and small outward-facing border stones.
    # The inward half stays clear for passing between the pits and planting.
    with kit.mesh(LANE, "文一苑 · 小砖人行道", osm=RUN, basis=EVIDENCE) as b:
        holes = sh.union_all(row.sockets)
        step = (row.last - row.first) / 96
        surface = row.plan.difference(holes)
        strips = [INNER, -4.366, -3.692, -3.105, -2.619]
        for a, c in pairwise(strips):
            for i in range(96):
                x = row.first + i * step
                slab = sh.box(x + 0.0015, a + 0.0015, x + step - 0.0015, c - 0.0015)
                b.solid(slab.difference(holes), 0.046, LEVEL, MORTAR, TERRAZZO)
        for i in range(75):
            span = (row.last - row.first) / 75
            x = row.first + (i + 0.5) * span
            b.box(x, -2.534, -0.013, span - 0.004, 0.166, LEVEL + 0.015, CURB)
        # Form individual short base pieces so the two low ends meet the
        # crossing at +99 mm. Do not stretch one flat cap over both slopes.
        for i in range(96):
            x = row.first + i * step
            footprint = sh.box(x, INNER + 0.006, x + step, -2.583)
            part = surface.intersection(footprint)
            b.solid(part, -0.012, LEVEL - 0.007, MORTAR)
        for u, hole in zip(row.positions, row.sockets, strict=True):
            soil = hole.buffer(-0.062, join_style="mitre")
            b.solid(soil, -0.015, LEVEL - 0.014, SOIL)
            for side in (-1, 1):
                b.box(
                    u,
                    PIT_AT + side * (PIT - 0.035),
                    0.053,
                    2 * PIT - 0.005,
                    0.066,
                    0.195,
                    CURB,
                )
                b.box(
                    u + side * (PIT - 0.035),
                    PIT_AT,
                    0.053,
                    0.066,
                    2 * PIT - 0.14,
                    0.195,
                    CURB,
                )
        row.to_world(b, True)


def rubber(kit, row):
    """Small interlocking hump. Pigment in the sloping panels, separate pins."""
    with kit.mesh(LANE, "文一苑 · 减速带", basis=EVIDENCE, bevel=0.0019) as b:
        x = row.hump
        for j in range(17):
            y = (j - 8) * 0.259
            width = 0.255
            profile = [
                (-0.173, 0),
                (0.173, 0),
                (0.173, 0.009),
                (0.118, 0.024),
                (0.058, 0.036),
                (0.0, 0.038),
                (-0.058, 0.036),
                (-0.118, 0.024),
                (-0.173, 0.009),
            ]
            k = len(b.v)
            n = len(profile)
            for d in (-0.5, 0.5):
                b.v.extend(
                    (x + u, y + width * d, ROAD_Z - 0.001 + z) for u, z in profile
                )
            b.face(range(k, k + n), CAUTION)
            b.face(range(k + 2 * n - 1, k + n - 1, -1), CAUTION)
            for t in range(n):
                v = (t + 1) % n
                b.face([k + v, k + t, k + t + n, k + v + n], CAUTION)
            for side in (-1, 1):
                b.cyl(
                    x + 0.127 * side, y - 0.074, ROAD_Z + 0.018, 0.006, 0.013, STEEL, 8
                )
                if j % 2 == 0:
                    for i in (2, 3, 4):
                        u, z = profile[i]
                        v, w = profile[i + 1]
                        pts = [
                            (x + side * a, y + d, ROAD_Z + 0.0008 + h)
                            for a, h, d in (
                                (u, z, -0.043),
                                (u, z, 0.098),
                                (v, w, 0.098),
                                (v, w, -0.043),
                            )
                        ]
                        b.poly(pts if side > 0 else pts[::-1], YELLOW)
            for side in (-1, 1):
                b.box(
                    x + side * 0.042,
                    y,
                    ROAD_Z + 0.034,
                    0.018,
                    width - 0.023,
                    0.005,
                    CAUTION,
                )
        for side in (-1, 1):
            b.cyl(x, side * 2.2, ROAD_Z - 0.002, 0.026, 0.145, CAUTION, 16, 0.124)
        row.to_world(b)
    with kit.mesh(LANE, "文一苑 · 旧白箭头", basis=EVIDENCE) as b:
        u = row.hump_mark
        arrow = sh.Polygon(
            [
                (u + 0.912, -0.093),
                (u + 0.912, 0.093),
                (u - 0.212, 0.093),
                (u - 0.212, 0.297),
                (u - 0.915, 0),
                (u - 0.212, -0.297),
                (u - 0.212, -0.093),
            ]
        )
        # Chips cut through the thin coat to the concrete below.
        r = Random(7314)
        chips = sh.union_all(
            [
                sh.Point(r.uniform(u - 0.91, u + 0.91), r.uniform(-0.18, 0.18)).buffer(
                    r.uniform(0.003, 0.019), quad_segs=3
                )
                for _ in range(58)
            ]
        )
        b.solid(
            arrow.difference(chips), ROAD_Z - 0.001, ROAD_Z + 0.0018, MARK + "paint"
        )
        row.to_world(b)


def cabinet(kit, row):
    """Unlabelled utility box, indicated in A. No invented nameplate."""
    x, y = row.approach.local(*row.hatch)
    shell = MARK + "cabinet"
    with row.approach.mesh(kit, LANE, "文一苑 · 配电箱", bevel=0.0021) as b:
        b.box(x, y, -0.006, 0.49, 1.015, 0.166, GRIT)
        b.box(x, y, 0.159, 0.417, 0.948, 1.115, shell)
        for side in (-1, 1):
            b.box(x + 0.209, y + 0.232 * side, 0.172, 0.011, 0.461, 1.087, DARK)
            b.box(x + 0.218, y + 0.232 * side, 0.175, 0.012, 0.457, 1.079, shell)
            b.box(x + 0.232, y + 0.043 * side, 0.671, 0.018, 0.014, 0.093, STEEL)
            for i in range(7):
                b.box(
                    x, y + 0.477 * side, 0.245 + i * 0.026, 0.137, 0.017, 0.012, MORTAR
                )
        b.box(x, y, 1.268, 0.453, 0.977, 0.032, shell)
        b.box(x, y, 1.300, 0.438, 0.966, 0.007, shell)


def build(kit, items):
    row = Verge(items)
    sidewalk(kit, row)
    rubber(kit, row)
    cabinet(kit, row)
    kit.info["wenyi_bays"]["alley"] = {
        "road": RUN,
        "centre": [row.start, row.finish],
        "width_m": STREET * 2,
        "surface": "concrete",
        "sockets": [(*row.point(u, PIT_AT), LEVEL - 0.014) for u in row.positions],
        "clear_width": abs(INNER - (PIT_AT - PIT)),
        "cabinet": row.hatch,
        "hump": row.point(row.hump, 0.0),
        "basis": "A. Geometry beyond road axis and surface is inferred.",
    }
    return row


def shade(kit, row):
    # Trees on the pavement in A have low canopies. A second, much taller
    # habit shades the tables from the planted bed, behind this row.
    r = Random(73107)
    crown = Random(73653)
    for j, u in enumerate(row.positions):
        x, y = row.point(u, PIT_AT)
        kit.instance(
            LANE,
            r.choice(("Camphor 0", "Camphor 1", "Tree 1", "Tree 3")),
            (x, y, LEVEL - 0.014),
            [
                r.uniform(0.595, 0.784),
                crown.uniform(0.622, 0.936),
                r.uniform(0.817, 1.263),
            ],
            r.uniform(0, 2 * pi),
            basis=EVIDENCE,
            lime_base=True,
            wenyi_pit=j + 1,
        )
    for i in range(252):
        u = row.first + 1 + i * 0.269
        x, y = row.point(u, INNER - r.uniform(0.136, 0.277))
        if row.approach.features.distance(sh.Point(row.approach.local(x, y))) < 0.252:
            continue
        if (
            row.service.distance(sh.Point(x, y)) < 0.241
            or abs(u) < 2.25
            or u > row.length - 2.65
        ):
            continue
        kit.instance(
            LANE,
            "Grass · 麦冬" + str(i % 3),
            (x, y, -0.002),
            [0.813, r.uniform(0.918, 1.156), r.uniform(0.966, 1.253)],
            r.uniform(0, 2 * pi),
            basis=EVIDENCE,
        )


def opposite(kit, row, roads, paving, water, solids):
    """Keep clear of the inferred dorm doors, service road and mapped crossings."""
    from vine_park import HIGH_STEM, TREES

    r = Random(731028)
    patch = row.transform(sh.box(0.7, 2.451, row.length - 2.007, 7.174))
    gap = patch.difference(
        sh.union_all(
            [
                sh.set_precision(g, 0).intersection(patch)
                for g in (roads, paving, water, solids)
            ]
        )
    )
    stems = []
    reserve = []
    for group, name, p, scale, rotation, tags in kit.info["instances"]:
        if p[2] > 0.35 or not (-69 < p[0] < 15 and 793 < p[1] < 805):
            continue
        u, v = row.local(p)
        if name.startswith(TREES):
            stems.append((u, v))
            reserve.append((u, v, 0.49))
            tags["lime_base"] = True
        elif name.startswith(
            ("Seat", "Twin light", "Wayfinder", "Laurel", "Photinia", "Azalea")
        ):
            reserve.append((u, v, 1.76 if name.startswith("Seat") else 0.875))

    def clear(u, v, radius):
        return all(
            hypot(x - u, y - v) > radius + m for x, y, m in reserve
        ) and gap.contains(sh.Point(row.point(u, v)).buffer(radius, quad_segs=4))

    planted = []
    for i in range(12):
        for v in (4.787, 4.136, 3.719):
            u = 4.316 + i * 5.709
            if not clear(u, v, 0.64) or any(
                hypot(x - u, y - v) < 3.96 for x, y in stems
            ):
                continue
            stems.append((u, v))
            reserve.append((u, v, 0.419))
            name = HIGH_STEM + str(i % 3)
            p = row.point(u, v)
            kit.instance(
                LANE,
                name,
                (*p, 0),
                [0.926, 0.947, r.uniform(0.827, 1.02)],
                r.uniform(0, 2 * pi),
                basis=EVIDENCE,
                lime_base=True,
            )
            planted.append(p)
            break
    bushes = 0
    for i in range(99):
        u = 1.767 + 0.676 * i
        v = 3.363 + r.uniform(-0.051, 0.149)
        if not clear(u, v, 0.43):
            continue
        x, y = row.point(u, v)
        source = r.choice(("Laurel", "Laurel", "Pittosporum", "Photinia"))
        kit.instance(
            LANE,
            source,
            (x, y, -0.003),
            [r.uniform(0.484, 0.663), 0.549, r.uniform(0.36, 0.583)],
            r.uniform(0, 2 * pi),
            basis=EVIDENCE,
        )
        bushes += 1
    for i in range(241):
        u = 1.991 + i * 0.276
        v = r.uniform(2.724, 2.865)
        if not clear(u, v, 0.162):
            continue
        x, y = row.point(u, v)
        kit.instance(
            LANE,
            "Grass · 麦冬" + str(i % 3),
            (x, y, -0.002),
            [0.932, 1.135, r.uniform(0.891, 1.191)],
            r.uniform(0, 2 * pi),
            basis=EVIDENCE,
        )
    kit.info["wenyi_bays"]["alley"].update(opposite_row=planted, hedge=bushes)
