"""Jinsha East between the student centre and the teaching wings. Preserve
the original asphalt and pedestrian axes. The offsets, hedges and tree positions
are approximate readings of 0134; they do not describe present-day traffic rules.
"""

from math import ceil, cos, pi, sin, tau
from random import Random

import numpy as np
from botany import BEDS, TREES
from kerb import dry_leaf
from roundgarden import build as flower
from shapely import LineString, MultiPoint, Point, Polygon, box, union_all
from shapely.affinity import rotate, translate
from shapely.ops import substring
from street import P
from student_lawn import plaza
from xuelin import ROAD, section

RING = "w331501407"
LINE = "w331501408"
WALK = "w1491806081"
OUTER = "w580675624"
GATE = "w545022483"
LOWER = "w331501406"
EAST = "w331501386"
BASIS = "OSM / 0134_1634 and 2560. Widths, strips, greenery and cycling bays inferred."


def crown_clearance(kit):
    """Keep all low faces of median trees out of the traffic corridor.

    Include the *entire* face if any of its vertices is low, then use its
    footprint's convex hull against the unsimplified road line. Turn the
    tree about its planted base before considering a modest change in spread.
    """
    avenue = kit.info["jinsha"]
    line = LineString(avenue["axis"])
    masters = {
        row[1]: str(i)
        for i, row in enumerate(kit.info["objects"])
        if row[0] == "MASTER"
    }
    limit, width = 3.42, 2.985
    report = []
    for item in kit.info["instances"]:
        _, title, (x, y, z), scale, heading, tags = item
        if tags.get("jinsha") != "median":
            continue
        key = masters[title]
        xyz = kit.data["v" + key].astype("f8") * scale
        corners = kit.data["i" + key]
        offsets = kit.data["o" + key]
        low = np.minimum.reduceat(xyz[corners, 2], offsets) + z < limit
        ids = corners[np.repeat(low, np.diff(np.append(offsets, len(corners))))]
        cap = MultiPoint(xyz[np.unique(ids), :2]).convex_hull
        xy = np.array(cap.exterior.coords)[:-1]

        def distance(angle, spread, xy=xy, centre=(x, y)):
            c, s = cos(angle), sin(angle)
            footprint = Polygon(xy @ np.array([[c, s], [-s, c]]) * spread + centre)
            return line.distance(footprint)

        gap = distance(heading, 1)
        if gap >= width:
            continue
        # Prefer full size, then the smallest turn. Preserve stem position,
        # tree height, prototype topology, and the shared weather response.
        for step in range(16):
            ratio = 1 - step * 0.01
            for turn in [0, *(i * sign for i in range(1, 25) for sign in (1, -1))]:
                angle = heading + turn * tau / 48
                after = distance(angle, ratio)
                if after >= width:
                    break
            else:
                continue
            break
        else:
            raise ValueError(("tree low over Jinsha", title, x, y, gap))
        item[3] = [scale[0] * ratio, scale[1] * ratio, scale[2]]
        item[4] = angle
        report.append(
            dict(
                tree=title,
                base_xy=[x, y],
                before_m=gap,
                after_m=after,
                spread=ratio,
                turn_deg=turn * 7.5,
            )
        )
    avenue["low_crowns"] = dict(height_m=limit, half_width_m=width, adjustments=report)


def strip(axis, start, end, inside, outside, round_ends=False):
    line = substring(axis, start, end)
    lo = min(inside, outside)
    hi = max(inside, outside)
    a = line.offset_curve(lo, join_style="mitre") if lo else line
    b = line.offset_curve(hi, join_style="mitre") if hi else line
    g = Polygon([*a.coords, *b.coords[::-1]])
    if round_ends:
        w = (hi - lo) * 0.46
        g = g.buffer(-w).buffer(w)
    return g


def at(axis, d, lateral, w, h):
    x, y, a = section(axis, d, lateral)
    return translate(rotate(box(-w / 2, -h / 2, w / 2, h / 2), a, use_radians=True), x, y)


class Avenue:
    def __init__(self, network):
        a = {k: v for k, v, _ in network}
        self.refs = a
        self.axis = line = a[LINE]
        self.ring = ring = a[RING]
        assert ring.is_ring and ring.distance(ring.centroid) > 13.69
        self.centre = ring.centroid.coords[0]
        self.radius = ring.distance(ring.centroid) - 3.793
        self.island = ring.centroid.buffer(self.radius, quad_segs=44)
        self.road = ring.centroid.buffer(16.653, quad_segs=44).difference(self.island)
        p = line.intersection(a[GATE])
        q = line.intersection(a[OUTER])
        assert p.geom_type == q.geom_type == "Point"
        self.shop = line.project(p)
        self.side = line.project(Point(158.0, 493.4))
        self.north = line.project(q)
        self.zebras = [(self.shop, 6.71), (self.side, 5.81), (self.north - 1.29, 8.81)]
        self.old = union_all(
            [
                substring(line, 0, self.north + 7.45).buffer(14.633),
                ring.centroid.buffer(23.311),
                box(155.15, 440.32, 171.221, 510.721),
            ]
        )
        self.paths = union_all(
            [
                strip(line, 2.55, self.north + 6.78, 3.52, 12.269),
                strip(line, 4.44, self.north + 6.78, -3.53, -9.312),
                strip(line, self.shop - 3.261, self.shop + 3.682, 9.304, 16.751),
                strip(line, self.side - 3.083, self.side + 3.303, 10.051, 20.841),
                strip(line, self.north - 5.766, self.north + 4.213, 10.032, 17.724),
                ring.centroid.buffer(20.486).difference(self.island),
                strip(a[LOWER], a[LOWER].length - 20, a[LOWER].length - 2, 3.529, 8.13),
                strip(a[LOWER], a[LOWER].length - 20, a[LOWER].length - 2, -3.533, -8.13),
            ]
        )
        self.well = union_all([at(line, d, 9.343, w, 9.93) for d, w in self.zebras])
        self.verges = []
        # The surveyed path runs to the east of this divider, unlike a
        # fixed-offset interpretation which would send it through the bushes.
        for d0, d1, lo, hi in [
            (8.104, self.shop - 3.463, 6.091, 7.941),
            (self.shop + 3.864, self.side - 3.667, 6.677, 8.465),
            (self.side + 3.724, self.north - 6.693, 7.274, 9.028),
            (7.441, self.north - 7.376, -5.879, -3.705),
        ]:
            self.verges.append(
                (strip(line, d0, d1, lo, hi, True), d0, d1, (lo + hi) * 0.5, abs(hi - lo))
            )
        self.edges = union_all([q[0] for q in self.verges])
        assert self.edges.distance(a[WALK]) > 0.63 and self.edges.distance(a[GATE]) > 0.73

    def street(self, kit):
        line = self.axis
        centres = []
        r = Random(374102)
        u = r.uniform

        # Replace only procedurally distributed furniture in this section.
        def stale(row):
            layer, name, (x, y, _), _, _, tags = row
            return self.old.intersects(Point(x, y)) and (
                name in ("Twin light", "Drain", "Seat")
                or (name.startswith("Tree ") and tags.get("basis") == "inferred")
            )

        kit.info["instances"] = [o for o in kit.info["instances"] if not stale(o)]

        def tree(x, y, z, h, kind="Camphor", road="walk"):
            kit.instance(
                TREES,
                f"{kind} {r.randrange(2)}",
                (x, y, z),
                [h, h * u(0.91, 1.078), h * u(0.92, 1.061)],
                u(0, tau),
                jinsha=road,
                basis=BASIS,
            )
            centres.append([round(x, 4), round(y, 4), round(z, 4), kind])

        flower(kit, self.centre, self.radius)
        with kit.mesh(ROAD, "金沙东路 · 七教侧慢行带和树池", basis=BASIS) as b:
            # A secondary path outside the clipped divider, crossing to both entries.
            flank = strip(line, 6.528, self.north - 0.483, 7.813, 11.097)
            flank = flank.difference(self.edges).difference(self.road)
            b.solid(flank, 0.068, 0.104, "road")
            for g, d0, d1, l, w in self.verges:
                b.solid(g, 0.052, 0.192, "kerb")
                b.solid(g.buffer(-0.12), 0.189, 0.209, "soil")
                b.solid(g.boundary.buffer(0.023), 0.183, 0.199, "porcelain")
                n = ceil((d1 - d0 - 1.676) / 0.981)
                m = (d1 - d0 - 1.676) / n
                for i in range(n + 1):
                    d = d0 + 0.838 + i * m
                    x, y, a = section(line, d, l)
                    kit.instance(
                        BEDS,
                        "Hedgerow",
                        (x, y, 0.206),
                        [m, 1.575 if l > 0 else 1.821, u(0.968, 1.131)],
                        a,
                        jinsha="hedge",
                    )
                for d in np.arange(d0 + 2.513, d1 - 1.856, 6.35):
                    x, y, a = section(line, d, l)
                    if l < 0 or d > 30:
                        tree(
                            x,
                            y,
                            0.206,
                            u(0.551, 0.779),
                            "Ginkgo" if (l > 0 or d < 25) else "Maple",
                            "median",
                        )
                for d in np.arange(d0 + 1.348, d1 - 1.083, 28.941):
                    x, y, a = section(line, d, l)
                    kit.instance(P, "Twin light", (x, y, 0.201), 1, a, jinsha="post")
                    kit.info["lights"].append([x, y, 5.871])
                for d in np.arange(d0 + 1.451, d1 - 2.016, 1.031):
                    for sign in [-1, 1]:
                        x, y, a = section(line, d, l + sign * (w * 0.5 - 0.054))
                        b.box(x, y, 0.189, 0.016, 0.131, 0.013, "zinc", a)
            for d in np.arange(9.732, self.north - 4, 5.769):
                if any(abs(d - t) < w * 0.5 + 1.375 for t, w in self.zebras):
                    continue
                # The first camphor at the press had grown into the high sign.
                # Realign its tree well towards the immediately preceding bay.
                if kit.info.get("edition", 0) >= 42 and d < self.shop:
                    # Distribute the two wells across this short section, leave
                    # more room for the turnaround and use smaller street stock.
                    d -= 3.066 if d > 13.1 else 1.821
                elif kit.info.get("edition", 0) >= 41 and 13.1 < d < self.shop:
                    d -= 2.311
                x, y, a = section(line, d, 11.637)
                if (
                    Point(x, y).distance(self.refs[GATE]) < 2.43
                    or Point(x, y).distance(self.refs[WALK]) < 1.742
                ):
                    continue
                b.box(x, y, 0.087, 1.747, 1.329, 0.122, "kerb", a)
                b.box(x, y, 0.187, 1.51, 1.133, 0.042, "soil", a)
                young = kit.info.get("edition", 0) >= 42 and d < self.shop
                tree(x, y, 0.226, u(0.749, 0.833) if young else u(0.87, 1.129))
                for sign in (-1, 1):
                    b.box(
                        x + cos(a) * 0.824 * sign,
                        y + sin(a) * 0.824 * sign,
                        0.206,
                        0.101,
                        1.345,
                        0.019,
                        "porcelain",
                        a,
                    )
            for d in np.arange(12.865, self.north - 8.148, 7.512):
                x, y, a = section(line, d, -8.464)
                if plaza().intersects(Point(x, y).buffer(1.571)):
                    continue
                b.box(x, y, 0.079, 1.361, 1.342, 0.062, "kerb", a)
                b.box(x, y, 0.133, 1.266, 1.242, 0.021, "soil", a)
                tree(x, y, 0.152, u(0.695, 0.982), "Maple")
            # White paint on the lowest trunk sections on both sides of the path.
            for x, y, z, kind in centres:
                b.cyl(
                    x,
                    y,
                    z,
                    0.669,
                    0.121 if kind == "Camphor" else 0.099,
                    "dirtyWhite",
                    11,
                    0.105 if kind == "Camphor" else 0.088,
                )
            # The city cycles have individual baskets and correct wheel height.
            slots = []
            for d in np.arange(30.851, self.side - 5.77, 0.826):
                if any(
                    abs(d - line.project(Point(x, y))) < 1.31
                    for x, y, z, k in centres
                    if k == "Camphor"
                ):
                    continue
                if r.random() < 0.161:
                    continue
                x, y, a = section(line, d, 11.802)
                b.box(x, y, 0.081, 0.824, 2.019, 0.027, "forestone", a)
                kit.instance(
                    P,
                    "Bike",
                    (x, y, 0.106),
                    u(0.911, 0.98),
                    a + pi / 2 + u(-0.093, 0.094),
                    jinsha="cycle",
                )
                slots.append([round(x, 3), round(y, 3)])
            # Keep the south west curve of the gardens off the pavement.
            for t in np.arange(-2.751, 2.84, 0.232):
                x = self.centre[0] + 19.241 * cos(t)
                y = self.centre[1] + 19.241 * sin(t)
                pt = Point(x, y)
                if min(pt.distance(self.refs[k]) for k in (LINE, LOWER, EAST, WALK, GATE)) > 5.45:
                    b.box(x, y, 0.087, 1.453, 1.27, 0.075, "kerb", t)
                    b.box(x, y, 0.146, 1.253, 1.103, 0.026, "soil", t)
                    tree(x, y, 0.166, u(0.682, 0.93))
        self.draw(kit, flank, r)
        kit.info["jinsha"] = dict(
            basis=BASIS,
            centre=self.centre,
            radius=self.radius,
            trees=centres,
            parking=slots,
            sections=[self.shop, self.side, self.north],
            axis=[list(t) for t in self.axis.coords[:5]],
        )
        print("JINSHA", self.centre, self.radius, len(centres), len(slots), flush=True)

    def draw(self, kit, flank, r):
        line = self.axis
        u = r.uniform

        def point(d, l):
            return section(line, d, l)[:2]

        with kit.mesh(ROAD, "金沙东路 · 过街与导向", basis=BASIS) as b:
            # Crossings across the vehicle lanes and independent shorter crossings
            # across the slow path. Compare 0134 frames 1634 and 2560.
            for axis, d in [
                (line, 6.137),
                (line, self.north - 6.882),
                (self.refs[LOWER], self.refs[LOWER].length - 6.787),
                (self.refs[EAST], 6.11),
            ]:
                for l in np.linspace(-3.143, 3.143, 9):
                    x, y, a = section(axis, d, l)
                    b.box(x, y, 0.0736, 3.721, 0.386, 0.0046, "coldpaint", a)
            for d, w in self.zebras:
                for h in np.linspace(d - w / 2 + 0.23, d + w / 2 - 0.23, round(w / 0.754)):
                    g = at(line, h, 9.456, 0.372, 3.316).intersection(flank.buffer(-0.015))
                    b.solid(g, 0.1039, 0.108, "coldpaint")
            for d0, d1 in [(8.633, self.shop - 2.17), (self.shop + 2.2, self.north - 9.81)]:
                for d in np.arange(d0, d1, 0.894):
                    for l in (-3.386, 3.392):
                        b.beam(
                            point(d, l), point(min(d + 0.891, d1), l), 0.0739, 0.105, 0.0039, "stripe"
                        )
                for d in np.arange(d0, d1 - 1.3, 6.126):
                    length = min(3.087, d1 - d)
                    x, y, a = section(line, d + length * 0.5, 0)
                    b.box(x, y, 0.0739, length, 0.107, 0.0037, "yellow", a)
            for d, side in [(11.61, 1), (self.north - 10.794, -1)]:
                x, y, a = section(line, d, side * 1.797)
                theta = a + (pi if side > 0 else 0)
                q = lambda dx, dy: (
                    x + cos(theta) * dx - sin(theta) * dy,
                    y + sin(theta) * dx + cos(theta) * dy,
                )
                b.box(
                    x - 0.413 * cos(theta),
                    y - 0.413 * sin(theta),
                    0.0739,
                    2.186,
                    0.144,
                    0.004,
                    "coldpaint",
                    theta,
                )
                b.solid(
                    Polygon([q(0.51, -0.335), q(1.871, 0), q(0.51, 0.335), q(0.653, 0)]),
                    0.0739,
                    0.0783,
                    "coldpaint",
                )
                b.box(*point(d - 2.128 * side, side * 1.799), 0.0739, 0.228, 3.206, 0.0036, "stripe", a)
            for d, sign in [(26.424, 1), (62.793, -1), (80.692, -1)]:
                a = sign * 1.879
                seq = [(d - 1.546, a), (d, a - 0.603), (d + 1.546, a), (d, a + 0.603), (d - 1.546, a)]
                for p, q in zip(seq, seq[1:]):
                    b.beam(point(*p), point(*q), 0.0739, 0.113, 0.0038, "stripe")
            for d in [18.07, 42.815, 72.368, 94.08]:
                for k in (-1, 1):
                    kit.instance(
                        P,
                        "雨水 · 铸铁",
                        (*point(d, k * 2.937), 0.074),
                        u(0.733, 0.861),
                        u(0, tau),
                        jinsha="manhole",
                    )
            for d in np.arange(8.66, self.north - 9, 13.354):
                for t in (-1, 1):
                    x, y, a = section(line, d, t * 3.099)
                    kit.instance(P, "Drain", (x, y, 0.071), 1, a, jinsha="drain")
            for j in range(469):
                d = u(8.65, 84.131)
                l = r.choice([-1, 1]) * u(3.046, 3.556)
                xy = point(d, l)
                dry_leaf(
                    b,
                    *xy,
                    0.075,
                    u(0.039, 0.129),
                    u(0, tau),
                    0.078,
                    r.choice(["soil", "olive", "stemFan", "oldRed"]),
                )
            # Pavers crossing the secondary path at two locations. Covers sit
            # flush in the slow path, isolated from the road crown.
            for d in np.arange(9.17, self.north - 3.92, 1.776):
                for a, c in [(-8.096, -5.891), (4.235, 5.963)]:
                    if self.edges.intersects(at(line, d, (a + c) * 0.5, 0.032, abs(c - a))):
                        continue
                    b.beam(point(d, a), point(d, c), 0.0987, 0.012, 0.0026, "grout")
            for d in [12.477, 37.13, 58.964, 76.399]:
                kit.instance(
                    P, "雨水 · 铸铁", (*point(d, 9.687), 0.104), 0.832, u(0, tau), jinsha="manhole"
                )
