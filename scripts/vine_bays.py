"""Wenyi, separate revision from 73. All local dimensions are estimates.

The measured quantity here is a *ratio in a photo*. See vine_fit.py. OSM
w855691224 supplies the main axis and turn, n7979233390 the
tablet area. The eastern turn appears as the open, stepped terrace in B;
there is no evidence for a second straight arcade through the inscription.
All objects, including the return, are present from every viewpoint.
"""

import itertools
from contextlib import contextmanager
from math import atan2, cos, hypot, pi, sin, sqrt, tau
from random import Random

import shapely as sh
from mesh import Side
from shapely.affinity import affine_transform

HOUSE = "52e · 藤廊寄梦 | Arcade"
FURNITURE = "52f · 石凳与桌席 | Seats"
LANDING = "52g · 木台与踏步 | Landings"
CANOPY = "52h · 老藤与盖叶 | Vines"
FIELD = "52i · 廊外林地 | Banks"
EVIDENCE = (
    "HDU 13 and winter views A–E. Inferred span, levels, timbers, branches and return."
)
BAYS = 23
# Weatherproof panels are visible behind the first open trusses in C.
# The exact panel count is an inference. Use the same spans to train vines.
COVERED = (3, 4, 9, 10, 15, 16, 17, 18)
BACK_COVER = (0, 1, 2, 3, 4)
HALF = 1.287
EDGE = 1.502
POST = 0.278
HIGH = 0.939
LOW = 0.435
SLAB = 0.099
TIMBER = 0.212
MARK = "Wenyi · "
(
    WHITE,
    BASE,
    STONE,
    GRIT,
    DECK,
    RESIN,
    DARK,
    WOOD,
    MORTAR,
    FILL,
    BARK,
    RISER,
    TREAD,
    STEEL,
) = [
    MARK + k
    for k in (
        "white",
        "slate",
        "floor",
        "granite",
        "plank",
        "table",
        "rail",
        "fibre",
        "joint",
        "cut",
        "vine",
        "riser",
        "nose",
        "iron",
    )
]


class Site:
    """Coordinates relative to the eastern end of the long row. +y points north."""

    def __init__(self, items):
        self.line = next(f.g for f in items if f.uid == "w855691224")
        point = next(f for f in items if f.uid == "n7979233390")
        assert point.name == "藤廊寄梦" and len(self.line.coords) == 5
        w, e, turn, branch, tip = self.line.coords
        self.angle = atan2(e[1] - w[1], e[0] - w[0])
        self.a, self.b = cos(self.angle), sin(self.angle)
        self.origin = e
        self.length = hypot(e[0] - w[0], e[1] - w[1])
        self.step = self.length / BAYS
        self.turn, self.branch, self.tip = (
            self.local(*pt) for pt in (turn, branch, tip)
        )
        self.cx, self.cy = self.local(*point.xy)
        # A frontage 2/5 lettering, 3/10 stairs on either side (B).
        self.stairs = self.cx - 0.78
        self.min_y = self.cy - 3.215
        self.max_y = 5.149
        self.side_deck = -3 * self.step + 0.154
        # D shows the tables close to the low railing, with clear space
        # against the columns. Leave an aisle outside the nearer bench.
        self.tables = [
            (self.side_deck + x, 3.901)
            for x in (1.251, 3.818, 6.438, 9.031, 11.883, 14.771)
        ]
        assert 2.56 < self.step < 2.76 and self.min_y - self.tip[1] > 2
        assert abs(self.turn[0]) < 0.2 and 0 > self.turn[1] > self.cy
        assert self.branch[0] > self.cx + 0.86
        # E constrains a transverse gap. Its absolute position is unknown. Use
        # open bays that fall between existing trees, before the platform.
        self.openings = (5, 10, 17)
        self.offset = -7.44
        # Terminate on the path junction, not on the lawn west of it.
        spur = next(f.g for f in items if f.uid == "w512992127")
        end = min(
            self.inverse(spur).coords,
            key=lambda p: hypot(p[0] + self.length, p[1] - self.offset),
        )
        assert abs(end[1] - self.offset) < 0.86
        self.garden_x = end[0] + 0.681
        self.court_start = self.side_deck
        self.board = sh.box(
            self.garden_x, self.offset - 1.10, self.court_start, self.offset + 1.10
        )
        self.links = [
            sh.box(
                self.x(i + 0.5) - 0.971,
                self.offset + 1.1,
                self.x(i + 0.5) + 0.971,
                -EDGE,
            )
            for i in self.openings
        ]
        self.upper = sh.union_all(
            [
                sh.box(0.191, self.min_y, self.stairs, self.max_y),
                sh.box(self.side_deck, EDGE, 0.191, self.max_y),
            ]
        )
        self.main = sh.box(-self.length - 0.19, -EDGE, 0.191, EDGE)
        # Return follows the extent of the two short legs. The wood terrace
        # covers the middle of the mapped dogleg, stairs lead down to the east.
        # The lower, covered walk in photo B is placed around its south side.
        # B shows an additional outermost bay at the low end. The observed
        # terminus of the OSM line stays on the heading, at the penultimate
        # truss. Stop the overhang at the mapped pedestrian plaza.
        court = next(
            self.inverse(f.g)
            for f in items
            if f.uid == "w545022595" and f.g.geom_type == "Polygon"
        )
        run = sh.LineString([self.tip, (self.tip[0] + 8, self.tip[1])])
        hit = court.boundary.intersection(run)
        assert (
            hit.geom_type == "Point" and 1.92 < hit.distance(sh.Point(self.tip)) < 2.52
        )
        self.apron = (hit.x, hit.y)
        self.arc = self.return_axis()
        self.arm = sh.union_all(
            [bay_plan(p, q) for p, q in itertools.pairwise(self.arc)]
        )
        p, q = self.arc[2:4]
        # Continue the visible board path towards the *outer* edge of an
        # unobstructed bay. The east termination is outside the photograph.
        lip = [between(p, q, t, -EDGE) for t in (0.16, 0.84)]
        theta = 0.5 * (p[2] + q[2])
        self.rungs = [
            [(x + sin(theta) * d, y - cos(theta) * d) for x, y in lip]
            for d in (1.038, 0.692, 0.346, 0)
        ]
        self.east_join = sh.Polygon(
            [
                (self.court_start, self.offset + 1.10),
                *self.rungs[0],
                (self.court_start, self.offset - 1.10),
            ]
        )
        self.treads = [
            sh.Polygon([*u, *v[::-1]]) for u, v in itertools.pairwise(self.rungs)
        ]
        assert all(part.is_valid and part.area > 0.65 for part in self.treads)
        self.upper = self.upper.difference(self.arm)
        self.entrance = sh.box(
            self.stairs, self.min_y - 0.55, self.cx + 0.87, self.cy + 4.61
        )
        self.features = sh.union_all(
            [
                self.main,
                self.arm,
                self.entrance,
                self.upper,
                self.board,
                *self.links,
                self.east_join,
                *self.treads,
            ]
        )
        self.facing = self.world(*self.apron)
        self.marker = point.xy

    def x(self, index):
        return (index - BAYS) * self.step

    def local(self, x, y):
        x -= self.origin[0]
        y -= self.origin[1]
        return x * self.a + y * self.b, y * self.a - x * self.b

    def world(self, x, y):
        return self.origin[0] + self.a * x - self.b * y, self.origin[
            1
        ] + self.b * x + self.a * y

    def transform(self, g):
        return affine_transform(g, [self.a, -self.b, self.b, self.a, *self.origin])

    def inverse(self, g):
        return affine_transform(g, [self.a, self.b, -self.b, self.a, *self.local(0, 0)])

    @contextmanager
    def mesh(self, kit, layer, title, **tags):
        with kit.mesh(layer, title, basis=EVIDENCE, **tags) as b:
            yield b
            b.v = [(*self.world(x, y), z) for x, y, z in b.v]

    def return_axis(self):
        # The landing replaces the intervening traces at the eastern turn.
        # Keep both access flights and the tablet clear.
        tx, ty = self.tip
        radius = 4.61
        x = self.turn[0] - 1.342
        y = ty + radius
        result = [(x, -EDGE, -pi / 2), (x, self.turn[1] - 0.65, -pi / 2)]
        for i in range(4):
            a = -pi / 2 + i * pi / 6
            result.append((x + radius * (1 + sin(a)), y - radius * cos(a), a))
        end = result[-1][0]
        for i in range(1, 5):
            result.append((end + (tx - end) * i / 4, ty, 0.0))
        result.append((*self.apron, 0.0))
        return result


def floor(index):
    # A low sill from the lawn. A sequence of small changes in level seen in
    # HDU 13, C and E. Count and exact positions cannot be surveyed from them.
    return 0.258 + 0.128 * sum(index >= i for i in (3, 8, 14, 20))


def footing(b, x, y, z, angle):
    b.box(x, y, z, 0.347, 0.347, 0.344, MORTAR, angle)
    for axis in range(4):
        a = angle + axis * pi / 2
        for k in range(3):
            split = 0.043 * (-1 if (axis + k) % 2 else 1)
            for u, v in ((-0.176, split), (split, 0.176)):
                c = (u + v) / 2
                b.box(
                    x + c * cos(a) + 0.175 * sin(a),
                    y + c * sin(a) - 0.175 * cos(a),
                    z + 0.114 * k + 0.001,
                    v - u - 0.003,
                    0.009,
                    0.111,
                    BASE,
                    a,
                )
    b.box(x, y, z + 0.342, 0.357, 0.357, 0.012, BASE, angle)
    b.box(x, y, z + 0.353, POST, POST, 2.184, WHITE, angle)
    b.box(x, y, z + 2.537, 0.199, 0.199, 0.172, WHITE, angle)


def roof(b, p, z):
    """Extrude a single folded beam. Keep the ridge welded for bevels."""
    x, y, theta = p

    def world(u, v, h):
        return (
            x + u * cos(theta) - v * sin(theta),
            y + u * sin(theta) + v * cos(theta),
            z + h,
        )

    profile = [
        (0, 3.215),
        (1.13, 2.678),
        (1.61, 2.678),
        (1.61, 2.944),
        (1.19, 2.944),
        (0, 3.485),
        (-1.19, 2.944),
        (-1.61, 2.944),
        (-1.61, 2.678),
        (-1.13, 2.678),
    ]
    n = len(profile)
    u = len(b.v)
    for along in (-0.13, 0.13):
        b.v.extend(world(along, v, h) for v, h in profile)
    b.face(range(u + n - 1, u - 1, -1), WHITE)
    b.face(range(u + n, u + n * 2), WHITE)
    for i in range(n):
        j = (i + 1) % n
        b.face((u + i, u + j, u + j + n, u + i + n), WHITE)


def pendant(b, x, y, z, r=0.145):
    # Visible woven shade with its own silhouette over a frosted core. Night
    # mode is driven by the same lamp material as the other outdoor fixtures.
    b.cyl(x, y, z + 3.168, 0.102, 0.073, STEEL, 16)
    b.cyl(x, y, z + 2.719, 0.451, 0.008, STEEL, 8)
    b.cyl(x, y, z + 2.691, 0.068, 0.036, STEEL, 12)
    z += 2.574
    for i in range(10):
        a = -1.501 + 0.3 * i
        b.cyl(
            x,
            y,
            z + 0.812 * r * sin(a),
            0.812 * r * (sin(a + 0.3) - sin(a)),
            0.812 * r * cos(a),
            "lamp",
            16,
            0.812 * r * cos(a + 0.3),
        )
    for i in range(19):
        a = tau * i / 19
        b.wire(
            [
                (
                    x + r * cos(a + t * 0.24) * cos(t),
                    y + r * sin(a + t * 0.24) * cos(t),
                    z + r * sin(t),
                )
                for t in [-1.334 + j * 0.2224 for j in range(13)]
            ],
            0.0032,
            WOOD,
            4,
        )
    for i in range(8):
        b.ring(
            x,
            y,
            z - 0.122 + 0.034 * i,
            sqrt(r * r - (-0.12 + 0.034 * i) ** 2),
            0.006,
            0.005,
            WOOD,
            n=24,
        )


def bench(b, x, y, z, angle, length):
    # Grey stone slab, two supporters, reveal beneath the overhang.
    b.box(x, y, z + 0.337, length - 0.042, 0.351, 0.013, BASE, angle)
    b.box(x, y, z + 0.35, length, 0.389, 0.089, GRIT, angle)
    for d in (-0.338, 0.338):
        u = x + cos(angle) * length * d
        v = y + sin(angle) * length * d
        b.box(u, v, z, 0.202, 0.316, 0.332, GRIT, angle)
        b.box(u, v, z + 0.332, 0.222, 0.333, 0.009, BASE, angle)


def longitudinal(kit, site):
    with site.mesh(kit, HOUSE, "藤廊 · 分段铺地", osm="w855691224", bevel=0.0028) as b:
        for i in range(BAYS):
            lo = site.x(i) - (0.19 if i == 0 else 0)
            hi = site.x(i + 1) + (0.191 if i == BAYS - 1 else 0)
            z = floor(i)
            b.box(
                (lo + hi) * 0.5, 0, -0.015, hi - lo, 2 * EDGE - 0.016, z - 0.017, MORTAR
            )
            for k in range(4):
                for col in range(5):
                    b.box(
                        lo + (k + 0.5) * (hi - lo) / 4,
                        EDGE * (0.4 * col - 0.8),
                        z - 0.033,
                        (hi - lo) / 4 - 0.003,
                        EDGE * 0.4 - 0.003,
                        0.033,
                        STONE,
                    )
            for sign in (-1, 1):
                for k in range(5):
                    b.box(
                        lo + (k + 0.5) * (hi - lo) / 5,
                        sign * (EDGE - 0.008),
                        0.021,
                        (hi - lo) / 5 - 0.003,
                        0.012,
                        z - 0.055,
                        BASE,
                    )
        # West connection to the mapped footpath. A single low riser.
        b.box(-site.length - 0.353, 0, 0.003, 0.326, 2 * EDGE, 0.129, TREAD)
    with site.mesh(kit, HOUSE, "藤廊 · 白柱折梁", bevel=0.0054) as b:
        for i in range(BAYS + 1):
            z = floor(i)
            x = site.x(i)
            for sign in (-1, 1):
                if i and z > floor(i - 1):
                    b.box(
                        x - 0.089,
                        sign * HALF,
                        floor(i - 1) - 0.006,
                        0.178,
                        0.351,
                        z - floor(i - 1) + 0.008,
                        BASE,
                    )
                footing(b, x, sign * HALF, z, 0)
            roof(b, (x, 0, 0), z)
    with site.mesh(kit, FURNITURE, "藤廊 · 花岗石条凳", bevel=0.006) as b:
        for i in range(BAYS):
            x = site.x(i + 0.5)
            for sign in (-1, 1):
                if i in (0, 3, 7, 12, 15, 19, 22) or (sign < 0 and i in site.openings):
                    continue
                if (sign < 0 and i % 5 == 1 and i != 21) or (sign > 0 and i % 4 == 2):
                    continue
                bench(b, x, sign * 1.245, floor(i), 0, 1.924)
        bench(b, -0.082, 0, floor(BAYS), pi / 2, 1.888)
    with site.mesh(kit, HOUSE, "藤廊 · 盖板与格栅", bevel=0.0029) as b:
        for i in range(BAYS):
            trellis(
                b,
                (site.x(i), 0, 0),
                (site.x(i + 1), 0, 0),
                floor(i),
                floor(i + 1),
                i in COVERED,
            )
    with site.mesh(kit, HOUSE, "藤廊 · 编织吊灯") as b:
        for i in (3, 8, 10, 14, 16, 18):
            pendant(b, site.x(i + 0.5), 0, floor(i))
        # Small, supported rectangular light on the easternmost folded beam.
        x = 0.238
        z = floor(BAYS) + 2.695
        b.box(0.154, 1.336, z, 0.048, 0.209, 0.065, STEEL)
        b.box(x, 1.336, z - 0.061, 0.078, 0.408, 0.267, STEEL)
        b.box(x + 0.042, 1.336, z - 0.038, 0.011, 0.367, 0.219, "lamp")
        b.box(x + 0.048, 1.336, z - 0.038, 0.003, 0.367, 0.024, STEEL)


def between(p, q, k, side=0):
    def at(a):
        return a[0] - side * sin(a[2]), a[1] + side * cos(a[2])

    x, y = at(p)
    u, v = at(q)
    return x + k * (u - x), y + k * (v - y)


def bay_plan(p, q):
    return sh.Polygon(
        [between(p, q, i, v) for v, i in ((-EDGE, 0), (-EDGE, 1), (EDGE, 1), (EDGE, 0))]
    )


def trellis(b, p, q, z, w, solid):
    # Each roof panel is stretched between actual supports, including the fan
    # at the turn. The open spans have no hidden sheet under the vine leaves.
    for sign in (-1, 1):
        for d in (0.219, 0.641, 1.085, 1.485):
            h = 3.456 - max(0, d - 0.087) * 0.439
            b.rod(
                (*between(p, q, 0, d * sign), z + h),
                (*between(p, q, 1, d * sign), w + h),
                0.031,
                WOOD,
                8,
            )
        if not solid:
            for j in range(8):
                t = (j + 1) / 9
                h = z + (w - z) * t
                a = (*between(p, q, t), h + 3.478)
                c = (*between(p, q, t, sign * 1.595), h + 2.909)
                b.rod(a, c, 0.032, WOOD, 8)
    if solid:
        # Both faces of the return, including the short edge of the fan,
        # sit inside the folded rafters. Seal the gables and both eaves.
        n = len(b.v)
        for depth in (0, 0.072):
            for t in (0.027, 0.973):
                for d, h in ((-1.28, 2.687), (0, 3.234), (1.28, 2.687)):
                    b.v.append((*between(p, q, t, d), z + (w - z) * t + h + depth))
        for i in (0, 1):
            b.face([n + i, n + i + 1, n + i + 4, n + i + 3], WHITE)
            b.face([n + i + 6, n + i + 9, n + i + 10, n + i + 7], WHITE)
        for a, c in itertools.pairwise((0, 3, 4, 5, 2, 1, 0)):
            b.face((n + a, n + c, n + c + 6, n + a + 6), WHITE)


def returning(kit, site):
    axis = site.arc

    def alt(j):
        return LOW + 0.1675 * ((j < 5) + (j < 3))

    with site.mesh(kit, HOUSE, "藤廊 · 南侧回廊与挑檐", bevel=0.004) as b:
        # The first pair is carried by the last two posts of the main row.
        roof(b, axis[0], alt(0))
        for j, p in enumerate(axis[1:], 1):
            x, y, a = p
            for sign in (-1, 1):
                # A descending step conceals the uphill half of the dark
                # plinth. The lower half sits on the next paving course.
                footing(
                    b, x - sign * HALF * sin(a), y + sign * HALF * cos(a), alt(j), a
                )
            roof(b, p, alt(j))
        for j, (p, q) in enumerate(itertools.pairwise(axis)):
            z = alt(j)
            tile = bay_plan(p, q)
            b.solid(tile, -0.017, z - 0.027, MORTAR)
            # Keep the return outside the raised woodwork.
            for i in range(4):
                for k in range(4):
                    a = -EDGE + EDGE * 0.5 * k
                    c = a + EDGE * 0.5
                    u, v = i * 0.25, (i + 1) * 0.25
                    pts = [
                        between(p, q, j, w) for w, j in ((a, u), (a, v), (c, v), (c, u))
                    ]
                    b.solid(sh.Polygon(pts).buffer(-0.0018), z - 0.029, z, BASE, STONE)
            trellis(b, p, q, z, alt(j + 1), j in BACK_COVER)
        b.box(site.apron[0] + 0.166, site.apron[1], SLAB, 0.331, EDGE * 2, 0.168, TREAD)
    with site.mesh(kit, FURNITURE, "藤廊 · 弯廊坐席", bevel=0.005) as b:
        for j in (1, 4, 6, 8):
            p, q = axis[j], axis[j + 1]
            a = Side(b, between(p, q, 0, -HALF), between(p, q, 1, -HALF))
            bench(
                b, *a.point(a.length * 0.5, 0), alt(j), a.a, min(1.89, a.length - 0.476)
            )
    return alt


def boards(b, shape, z, across=False):
    # Individual planks, real joints and short fastening rows. Clip the planks
    # to the circular return so no raised corner projects into a lower walk.
    shape = sh.set_precision(shape, 0.0005)
    b.solid(shape.buffer(-0.01, join_style="mitre"), -0.018, z - 0.031, BASE, MORTAR)
    if across:
        shape = affine_transform(shape, [0, 1, 1, 0, 0, 0])
    x0, y0, x1, y1 = shape.bounds
    n = round((x1 - x0) / 0.139)
    width = (x1 - x0) / n
    plank = MARK + ("cross" if across else "plank")
    for i in range(n):
        x = x0 + (i + 0.5) * width
        # Boards on outdoor deck are spliced at the supporting cross-pieces.
        count = max(1, round((y1 - y0) / 2.7))
        for j in range(count):
            a = y0 + (y1 - y0) * j / count + 0.0019
            h = y0 + (y1 - y0) * (j + 1) / count - 0.0019
            clip = shape.intersection(
                sh.box(x - width * 0.5 + 0.0022, a, x + width * 0.5 - 0.0022, h)
            )
            if clip.area < 0.004:
                continue
            if across:
                clip = affine_transform(clip, [0, 1, 1, 0, 0, 0])
            b.solid(clip, z - 0.032, z, plank)
            for y in (a + 0.098, h - 0.098):
                for t in (-0.031, 0.031):
                    p = (y, x + t) if across else (x + t, y)
                    if clip.contains(sh.Point(p)):
                        b.cyl(*p, z - 0.002, 0.0024, 0.0039, STEEL, 6)


def desk(b, x, y):
    # Outdoor joined trestle and seat. Separate east and west seating planks.
    z = HIGH
    for i in range(5):
        b.box(x + (i - 2) * 0.14, y, z + 0.720, 0.135, 1.674, 0.052, RESIN)
    for sign in (-1, 1):
        for i in (-1, 1):
            b.box(
                x + 0.612 * sign + i * 0.068, y, z + 0.411, 0.131, 1.675, 0.045, RESIN
            )
        for end in (-0.592, 0.592):
            v = y + end
            a = x + 0.19 * sign
            c = x + 0.448 * sign
            # Rectangular inclined trestles.
            start = len(b.v)
            b.box(a, v, z, 0.084, 0.102, 0.729, RESIN)
            for j in range(start, start + 4):
                b.v[j] = (b.v[j][0] + c - a, b.v[j][1], z)
            b.box(c, v, z, 0.102, 0.127, 0.019, STEEL)
            b.rod(
                (x + sign * 0.697, v + 0.047, z + 0.354),
                (x + sign * 0.697, v + 0.127, z + 0.354),
                0.012,
                STEEL,
                8,
            )
    for end in (-0.592, 0.592):
        b.box(x, y + end, z + 0.63, 0.62, 0.087, 0.091, RESIN)
        b.box(x, y + end + 0.083, z + 0.305, 1.482, 0.073, 0.108, RESIN)
        b.rod((x, y + end, z + 0.637), (x, y + end * 0.29, z + 0.34), 0.025, RESIN, 7)
    b.box(x, y, z + 0.317, 0.081, 1.4, 0.081, DARK)


def rail(b, p, q):
    s = Side(b, p, q)
    count = max(1, round(s.length / 1.31))
    width = s.length / count
    for i in range(count + 1):
        u = i * width
        s.box(u, 0, HIGH, 0.167, 0.167, 0.702, DARK)
        s.box(u, 0, HIGH + 0.702, 0.119, 0.119, 0.102, DARK)
        s.box(u, 0, HIGH + 0.804, 0.186, 0.186, 0.154, DARK)
        if i < count:
            s.box(u + 0.5 * width, 0, HIGH + 0.324, width - 0.161, 0.102, 0.132, DARK)


def openings(kit, site):
    from vine_letter import plaque

    plaque(kit, site)
    y = site.cy
    with site.mesh(kit, LANDING, "东口 · 花池与双跑石阶", bevel=0.0033) as b:
        for sign in (-1, 1):
            for j in range(4):
                z = SLAB + (j + 1) * 0.168
                # Rise to the deck itself is the fifth.
                x = site.stairs + (3 - j) * 0.405
                # A continuous mortar bed closes the vertical seam between
                # the two halves. The upper cap still shows a narrow joint.
                b.box(
                    x + 0.204,
                    y + sign * 2.252,
                    SLAB - 0.009,
                    0.397,
                    1.916,
                    z - SLAB + 0.004,
                    MORTAR,
                )
                for k in (-1, 1):
                    yc = y + sign * 2.252 + 0.481 * k
                    b.box(x + 0.204, yc, SLAB, 0.404, 0.959, z - SLAB - 0.018, RISER)
                    b.box(x + 0.214, yc, z - 0.021, 0.421, 0.958, 0.021, TREAD)
            front = site.cx + 0.85
            rear = site.stairs
            span = front - rear
            w = 0.556 if sign < 0 else 1.349
            near = y + sign * 3.215
            b.box(front - 0.059, near + sign * w / 2, -0.02, 0.118, w, 0.624, GRIT)
            for v in (0.058, w - 0.058):
                start = len(b.v)
                b.box(
                    (front + rear) * 0.5,
                    near + sign * v,
                    -0.007,
                    span,
                    0.116,
                    0.609,
                    GRIT,
                )
                for k in (start + 4, start + 7):
                    a, c, _ = b.v[k]
                    b.v[k] = (a, c, HIGH)
            b.box(
                0.5 * (rear + front) - 0.061,
                near + sign * w / 2,
                0.024,
                span - 0.119,
                w - 0.231,
                0.535,
                MARK + "earth",
            )
            # B shows arching ribbons above the front cap of both beds.
            # Use the existing seasonal tuft, with roots below the soil
            # and an irregular outline that clears the walking line.
            rng = Random(70694 + sign)
            rows = 1 if sign < 0 else 3
            for row in range(rows):
                for i in range(6):
                    u = (
                        rear
                        + 0.198
                        + i * (span - 0.537) / 5
                        + rng.uniform(-0.039, 0.039)
                    )
                    v = (
                        0.5 * w
                        + (row - (rows - 1) / 2) * 0.321
                        + rng.uniform(-0.019, 0.019)
                    )
                    scale = (
                        rng.uniform(1.116, 1.349)
                        if sign > 0
                        else rng.uniform(0.93, 1.052)
                    )
                    kit.instance(
                        FIELD,
                        "Grass · 麦冬" + str(rng.randrange(3)),
                        (*site.world(u, near + sign * v), 0.558),
                        [scale, scale, rng.uniform(1.445, 2.248)],
                        site.angle + rng.uniform(-pi, pi),
                        wenyi_border=sign,
                        basis=EVIDENCE,
                    )
    with site.mesh(kit, LANDING, "东口 · 木平台", bevel=0.0022) as b:
        # The long seams cross the sightline in C and D.
        boards(b, site.upper, HIGH)
    with site.mesh(kit, FURNITURE, "木台 · 连体桌与低栏", bevel=0.0041) as b:
        rail(
            b,
            (site.side_deck + 0.112, EDGE + 0.151),
            (site.side_deck + 0.112, site.max_y - 0.119),
        )
        rail(
            b,
            (site.side_deck + 0.334, site.max_y - 0.119),
            (site.stairs - 0.146, site.max_y - 0.119),
        )
        for x, y in site.tables:
            desk(b, x, y)
    # The board trail and the three short links are artistic continuations of E.
    # Leave an opening across the full width of each connecting bay.
    with site.mesh(kit, LANDING, "南侧 · 木步道与横向接入", bevel=0.0018) as b:
        boards(b, site.board.union(site.east_join), TIMBER)
        for k, tread in enumerate(site.treads, 1):
            z = TIMBER + k * (floor(BAYS) - TIMBER) / 4
            b.solid(tread.buffer(-0.001, join_style="mitre"), 0.048, z - 0.017, BASE)
            b.solid(tread.buffer(-0.0006, join_style="mitre"), z - 0.018, z, TREAD)
        for i, link in zip(site.openings, site.links, strict=True):
            # The perpendicular link in E shows a low sill, not a staircase.
            # Distribute the change of level over the approach itself.
            z0 = len(b.v)
            boards(b, link, TIMBER, True)
            rise = floor(i) - 0.128 - TIMBER
            slope = rise / (link.bounds[3] - link.bounds[1])
            assert 0 <= slope < 0.07
            for j in range(z0, len(b.v)):
                x, y, z = b.v[j]
                if z > 0:
                    b.v[j] = (x, y, z + slope * (y - link.bounds[1]))
        # The west end lands on the mapped path at +99 mm.
        b.box(site.garden_x - 0.112, site.offset, 0.096, 0.221, 2.2, 0.061, BASE)
        b.box(site.garden_x - 0.112, site.offset, 0.154, 0.223, 2.2, 0.014, DECK)


def arcade(kit, items):
    from vine_canopy import grow
    from vine_court import paving
    from vine_fall import scatter

    s = Site(items)
    longitudinal(kit, s)
    alt = returning(kit, s)
    openings(kit, s)
    leaves = grow(kit, s, alt)
    scatter(kit, s)
    kit.info["reading_grove"] = {
        "vines": leaves,
        "posts": 2 * (BAYS + len(s.arc)),
        "gallery": list(s.line.coords),
    }
    kit.info["wenyi_bays"] = {
        "basis": EVIDENCE,
        "supports": kit.info.pop("vine_support"),
        "axis": "w855691224",
        "tablet": "n7979233390",
        "centre": s.marker,
        "spine_angle": s.angle,
        "spine": [s.world(s.x(i), 0) for i in range(BAYS + 1)],
        "pitch": s.step,
        "width": HALF * 2,
        "tables": [(*s.world(x, y), HIGH) for x, y in s.tables],
        "openings": [s.world(s.x(i + 0.5), -EDGE) for i in s.openings],
        "crossings": [
            [
                (*s.world(s.x(i + 0.5), y), z)
                for y, z in (
                    (s.offset, TIMBER),
                    (link.bounds[1], TIMBER),
                    (-EDGE, floor(i) - 0.128),
                    (-0.62, floor(i)),
                )
            ]
            for i, link in zip(s.openings, s.links, strict=True)
        ],
        "south_walk": [
            (*s.world(x, s.offset), TIMBER) for x in (s.garden_x, s.court_start)
        ],
        "outer_steps": [
            (
                *s.world(*poly.centroid.coords[0]),
                TIMBER + k * (floor(BAYS) - TIMBER) / 4,
            )
            for k, poly in enumerate(s.treads, 1)
        ],
        "floor": [floor(i) for i in range(BAYS)],
        "return_axis": [s.world(x, y) for x, y, a in s.arc],
        "return_tangent": [s.angle + a for x, y, a in s.arc],
        "return_floor": [alt(i) for i in range(len(s.arc) - 1)],
        "plaza_overhang": round(s.apron[0] - s.tip[0], 3),
        "stairs": [
            [
                (
                    *s.world(s.stairs + (3.5 - j) * 0.405, s.cy + 2.252 * sign),
                    SLAB + (j + 1) * 0.168,
                )
                for j in range(5)
            ]
            for sign in (-1, 1)
        ],
        "marker_to_nearest_pier_m": min(
            hypot(s.cx - x + sign * HALF * sin(a), s.cy - y - sign * HALF * cos(a))
            for x, y, a in s.arc[1:]
            for sign in (-1, 1)
        ),
        "source_to_model_max_m": round(
            sh.hausdorff_distance(
                s.line,
                s.transform(
                    sh.union_all(
                        [
                            sh.LineString([(-s.length, 0), (0, 0)]),
                            sh.LineString([p[:2] for p in s.arc]),
                        ]
                    )
                ),
                densify=1 / 128,
            ),
            3,
        ),
    }
    paving(kit, s)
