"""Xuelin St. 0203/1464,1537,1609. Actual shared OSM nodes, inferred road cross section.
The double planted verge, blue cycle surface and zebra are visible mainly on the west.
"""

from math import atan2, cos, pi, sin, tau
from random import Random

import numpy as np
import shapely as shp
from botany import BEDS, TREES
from boulevard_trees import masters
from routes import anchors
from shapely import LineString, Point, box
from street import P
from walk import trace

ROAD = "04 · 铺装 | Circulation"
STREET = "w515737240"
WEST, EAST = -260, 292
STRIP = box(WEST, 598, EAST, 643)
GROUND = "学林街 · 蓝带与步道"
PITCH = 7.52
WALK = 0.136
TABS = ("w331501403", "w331502344", "w1468616074", "w331501418", "w331502343", "w186459495")


def source(line):
    g = line.intersection(STRIP)
    return g if g.coords[-1][0] > g.coords[0][0] else g.reverse()


def section(axis, d, w=0):
    p = axis.interpolate(min(max(0, d), axis.length))
    a = axis.interpolate(max(0, d - 0.06))
    b = axis.interpolate(min(axis.length, d + 0.06))
    t = atan2(b.y - a.y, b.x - a.x)
    return p.x - sin(t) * w, p.y + cos(t) * w, t


def band(line, r0, r1):
    return line.buffer(r1, cap_style="flat").difference(line.buffer(r0, cap_style="flat"))


def add_lamp(kit):
    with kit.mesh("MASTER", "学林 · 弧灯") as b:
        b.cyl(0, 0, 0, 0.37, 0.176, "zinc", 12, 0.148)
        for i in range(6):
            b.cyl(0.156 * cos(tau * i / 6), 0.156 * sin(tau * i / 6), 0.012, 0.071, 0.028, "steel", 6)
        b.cyl(0, 0, 0.338, 8.321, 0.121, "zinc", 12, 0.058)
        b.cyl(0, 0, 0.678, 0.28, 0.127, "silver", 12)
        b.cyl(0, 0, 7.983, 0.251, 0.085, "steel", 12)
        path = [
            (0, -t, 8.176 + 0.668 * sin(min(1, t / 2.36) * pi / 2)) for t in np.linspace(0, 2.54, 13)
        ]
        for k, (p, q) in enumerate(zip(path, path[1:])):
            b.rod(p, q, 0.071 - 0.003 * k, "silver", 8, 0.068 - 0.003 * k)
        b.box(0, -2.592, 8.78, 0.353, 1.096, 0.124, "silver")
        b.box(0, -2.645, 8.743, 0.286, 0.842, 0.047, "lamp")
        b.rod((0, 0, 4.971), (0, 1.61, 5.39), 0.052, "steel", 8, 0.037)
        b.box(0, 1.61, 5.324, 0.226, 0.591, 0.089, "zinc")
        b.box(0, 1.64, 5.311, 0.182, 0.417, 0.028, "lamp")


def crossing_sign(kit):
    # Shape and paint, no text or invented destination.
    with kit.mesh("MASTER", "学林 · 过街") as b:
        b.cyl(0, 0, 0, 3.08, 0.045, "steel", 10)
        b.cyl(0, 0, 0, 0.219, 0.095, "zinc", 10)
        b.box(0, 0.066, 2.39, 0.79, 0.04, 0.79, "steel")
        b.box(0, 0.091, 2.4, 0.765, 0.018, 0.766, "stripe")
        b.box(0, 0.104, 2.42, 0.729, 0.013, 0.727, "hdublue")
        b.poly([(0.341, 0.114, 2.463), (-0.341, 0.114, 2.463), (0, 0.114, 3.109)], "stripe")
        b.rod((-0.054, 0.13, 2.899), (-0.054, 0.154, 2.899), 0.044, "black", 12)
        for u, v in [
            ((-0.049, 2.843), (0.018, 2.685)),
            ((0.018, 2.685), (0.119, 2.555)),
            ((0.018, 2.685), (-0.111, 2.55)),
            ((-0.041, 2.814), (-0.152, 2.698)),
            ((-0.042, 2.814), (0.1, 2.77)),
            ((0.1, 2.77), (0.124, 2.688)),
        ]:
            b.rod(
                (u[0], 0.136, u[1]), (v[0], 0.136, v[1]), 0.025 if u[1] == 2.843 else 0.016, "black", 7
            )
        for j in range(-2, 3):
            b.box(j * 0.091, 0.13, 2.491, 0.071, 0.009, 0.038, "black")


def mark(b, axis, d, lateral, direction):
    # Straights. Direction follows the right hand lane in local section coordinates.
    x, y, a = section(axis, d, lateral)
    a += pi if direction < 0 else 0
    b.box(x - 0.31 * cos(a), y - 0.31 * sin(a), 0.0758, 2.512, 0.153, 0.003, "stripe", a)
    b.poly(
        [
            (x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a), 0.0797)
            for u, v in [(0.62, -0.417), (1.938, 0), (0.62, 0.417), (0.871, 0)]
        ],
        "stripe",
    )


def bikemark(b, axis, d, side):
    x, y, a = section(axis, d, side * 8.094)
    if side == 1:
        a += pi

    def p(u, v):
        return (x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a))

    def line(u, v):
        b.beam(p(*u), p(*v), 0.089, 0.048, 0.0027, "stripe")

    for u in (-0.55, 0.55):
        b.ring(*p(u, -0.21), 0.089, 0.315, 0.048, 0.003, "stripe", 24)
    for u, v in [
        ((-0.55, -0.21), (-0.249, 0.266)),
        ((-0.249, 0.266), (0.392, 0.266)),
        ((0.392, 0.266), (-0.064, -0.211)),
        ((-0.064, -0.211), (-0.55, -0.21)),
        ((-0.064, -0.211), (-0.273, 0.357)),
        ((0.55, -0.21), (0.351, 0.419)),
        ((0.351, 0.419), (0.5, 0.512)),
        ((-0.401, 0.376), (-0.136, 0.376)),
    ]:
        line(u, v)


def build(kit, items, network, roads, paving, water, solids):
    rand = Random(123103)
    u = rand.uniform
    lines = {uid: (g, w) for uid, g, w in network}
    line = source(lines[STREET][0])
    if kit.info.get("edition",0) >= 70:
        kit.info["xuelin_profile"] = list(line.coords)
    assert abs(lines[STREET][1] - 9) < 0.1
    cuts = []
    for uid in TABS:
        g, w = lines[uid]
        pt = line.intersection(g)
        assert pt.geom_type == "Point", uid
        cuts.append((line.project(pt), w / 2, uid))
    protect = shp.union_all([trace(items, m)[0].buffer(1.373) for m in (None, anchors)])

    # Only relocate inferred street objects, retaining the independent mapped trees and drains.
    def old(row):
        _, kind, (x, y, z), _, _, tags = row
        return (
            WEST < x < EAST
            and 600 < y < 640
            and line.distance(Point(x, y)) < 18.21
            and (
                kind in ("Twin light", "Seat")
                or kind.startswith("Tree ")
                and tags.get("basis") == "inferred"
            )
        )

    kit.info["instances"] = [i for i in kit.info["instances"] if not old(i)]
    kit.info["lights"] = [p for p in kit.info["lights"] if not old((0, "Twin light", p, 0, 0, {}))]
    compound = shp.union_all([solids, water, paving, roads]).intersection(STRIP)
    prohibited = shp.union_all([compound.buffer(0.512), protect])
    shp.prepare(prohibited)
    reserved = shp.union_all(
        [g.buffer(w / 2 + 0.26) for uid, g, w in network if uid != STREET and g.intersects(STRIP)]
    )
    omit = shp.union_all([water, solids, reserved, paving]).intersection(STRIP)
    crossings = [(d - (r + 3.977), uid) for d, r, uid in cuts]
    revised = kit.info.get("edition", 0) >= 27
    if revised:
        # Crossing cutbacks are wider than the source road. Keep these buffers
        # only for furniture. Use the asphalt itself as the limit of the blue path.
        omit = shp.union_all([water, solids, paving, roads.buffer(-0.013)]).intersection(STRIP)
        # Two north approaches enter obliquely. Shift along the source line until
        # the full crossing lies beyond the junction, with space for the ramp.
        crossings = []
        for d, r, uid in cuts:
            offsets = np.arange(r + 3.977, r + 19, 0.312)
            for shift in np.r_[offsets, -offsets]:
                stroke = LineString([section(line, d - shift, w)[:2] for w in (-13.1, 13.1)])
                if reserved.distance(stroke) > 3.35:
                    crossings.append((d - shift, uid))
                    break
            else:
                raise ValueError("no clear crossing for " + uid)
    ramps = shp.union_all(
        [
            LineString([section(line, d, -11)[:2], section(line, d, 11)[:2]]).buffer(
                2.42, cap_style="flat"
            )
            for d, _ in crossings
        ]
    )
    # Drop the raised strips at actual junctions. Preserve a continuous flush route across the paint.
    ends = shp.union_all(
        [
            reserved.buffer(0.42),
            ramps,
            protect,
            box(WEST, 590, WEST + 1.36, 650),
            box(EAST - 1.36, 590, EAST, 650),
        ]
    )
    island = band(line, 4.52, 6.667).difference(omit).difference(ends)
    cycle = band(line, 4.463, 9.49).difference(omit)
    sidewalk = band(line, 9.47, 13.806).difference(omit)
    kit.xuelin_walk = sidewalk.buffer(-0.324)
    kerb = band(line, 9.36, 9.539).difference(omit).difference(ends)
    opening = band(line, 9.475, 10.237).intersection(ramps).difference(omit)
    kit.xuelin_walk = kit.xuelin_walk.difference(opening.buffer(0.38))
    masters(kit)
    add_lamp(kit)
    crossing_sign(kit)
    pits = []
    planted = []
    counts = {}

    def tree_at(x, y, a, kind, mul, level, tag):
        var = rand.randrange(2)
        size = mul * u(0.879, 1.085)
        kit.instance(
            TREES,
            f"{kind} {var}",
            (x, y, level),
            [size, size * u(0.928, 1.217), size * u(0.915, 1.081)],
            a + rand.random() * tau,
            basis="0203 / inference",
            verge=tag,
        )
        counts[kind] = counts.get(kind, 0) + 1
        planted.append((x, y))

    shp.prepare(island)

    def too_close(x, y, r):
        return any((x - j) ** 2 + (y - k) ** 2 < r * r for j, k in planted)

    with kit.mesh(ROAD, "学林街 · 树池与侧石", basis="0203 / inferred plan") as b:
        for sign in [1, -1]:
            for i, d in enumerate(np.arange(3.84 if sign == 1 else 7.25, line.length - 1.47, PITCH)):
                x, y, a = section(line, d + u(-0.22, 0.22), 5.596 * sign)
                if not island.covers(Point(x, y).buffer(1.021)) or shp.intersects_xy(prohibited, x, y):
                    continue
                pit = shp.geometry.Polygon(
                    [
                        (x + c * cos(a) - v * sin(a), y + c * sin(a) + v * cos(a))
                        for c, v in [(-0.711, -0.673), (0.711, -0.673), (0.711, 0.673), (-0.711, 0.673)]
                    ]
                )
                pits.append(pit)
                b.solid(pit, -0.031, 0.116, "soil", bottom=False)
                b.solid(pit.buffer(0.064, join_style="mitre").difference(pit), 0.105, 0.177, "kerb")
                tree_at(
                    x,
                    y,
                    a,
                    "Maple" if sign > 0 else "Camphor",
                    0.977 if sign > 0 else 0.991,
                    0.109,
                    "north" if sign == 1 else "south",
                )
            for i, d in enumerate(np.arange(7.18 if sign == 1 else 10.16, line.length - 2, 30.08)):
                x, y, a = section(line, d, sign * 5.61)
                if not island.covers(Point(x, y).buffer(0.4)) or too_close(x, y, 2.25):
                    continue
                angle = a + (0 if sign > 0 else pi)
                kit.instance(P, "学林 · 弧灯", (x, y, 0.164), 1, angle, verge="luminaire")
                kit.info["lights"].append([x + 2.622 * sin(angle), y - 2.622 * cos(angle), 8.759])
            for d, _ in crossings:
                x, y, a = section(line, d - 3.12 * sign, sign * 5.59)
                if island.covers(Point(x, y).buffer(0.25)) and not too_close(x, y, 1.31):
                    kit.instance(
                        P, "学林 · 过街", (x, y, 0.164), 1, a + sign * pi / 2, verge="crossing"
                    )
            # Taller layer behind the walking surface, interrupted at entries.
            for i, d in enumerate(np.arange(4, line.length - 2, 6.58)):
                x, y, a = section(line, d + u(-1.31, 1.31), u(14.47, 15.523) * sign)
                if shp.intersects_xy(prohibited, x, y) or too_close(x, y, 4.146):
                    continue
                if reserved.distance(Point(x, y)) < 1.4 or solids.distance(Point(x, y)) < 3.97:
                    continue
                tree_at(
                    x,
                    y,
                    a,
                    "Camphor" if sign > 0 or i % 4 == 0 else "Ginkgo",
                    1.112 if sign > 0 else 1.024,
                    0.003,
                    "outer",
                )
                for j in range(7):
                    xx, yy = section(line, d + u(-3, 3), sign * u(14.48, 15.79))[:2]
                    if not shp.intersects_xy(prohibited, xx, yy) and not too_close(xx, yy, 0.43):
                        kit.instance(
                            BEDS,
                            rand.choice(["Laurel", "Laurel", "Photinia"]),
                            (xx, yy, 0.008),
                            u(0.673, 1.263),
                            u(0, tau),
                            basis="inferred",
                        )
        # Frequent narrow saw cuts divide the kerb. Drop the kerb fully by the crossing.
        b.solid(kerb, -0.029, 0.159, "kerb", bottom=False)
        for side in (1, -1):
            for d in np.arange(0.57, line.length, 1.234):
                x, y, a = section(line, d, side * 9.443)
                if kerb.covers(Point(x, y)):
                    b.box(x, y, 0.159, 0.011, 0.17, 0.0013, "grout", a)
    with kit.mesh(ROAD, GROUND, basis="OSM w515737240, local 0203; inferred widths") as b:
        b.solid(cycle.difference(shp.union_all(pits)), -0.027, 0.086, "cycle", bottom=False)
        b.solid(island.difference(shp.union_all(pits)), 0.082, 0.164, "islet", bottom=False)
        b.solid(sidewalk.difference(opening), -0.036, WALK, "foot", bottom=False)
        b.solid(opening, -0.036, 0.102, "foot", bottom=False)
        b.solid(
            sidewalk.difference(ends).intersection(band(line, 9.931, 10.201)),
            0.133,
            0.14,
            "border",
            bottom=False,
        )
    with kit.mesh(
        ROAD, "学林街 · 斑马线与分道", basis="0203 / inferred placement relative to OSM junctions"
    ) as b:
        for d, _ in crossings:
            for k in range(-11, 12):
                x, y, a = section(line, d, k * 0.799)
                b.box(
                    x,
                    y,
                    0.0748,
                    4.058,
                    0.387,
                    0.0145 if abs(k) >= 6 else 0.0057,
                    "coldpaint" if revised else "stripe",
                    a,
                )
            for side in [-1, 1]:
                x, y, a = section(line, d + side * 3.12, side * 2.245)
                b.box(x, y, 0.075, 0.316, 4.11, 0.004, "stripe", a)
        for d in np.arange(2, line.length - 2, 5.839):
            if any(abs(d - k) < 2.204 + r for k, r, _ in cuts) or any(
                abs(d - k) < 4.527 for k, _ in crossings
            ):
                continue
            x, y, a = section(line, d)
            b.box(x, y, 0.075, 2.701, 0.126, 0.004, "yellow", a)
        for side in [-1, 1]:
            for d in np.arange(1.2, line.length - 1.2, 2.19):
                if any(abs(d - k) < 1.38 + r for k, r, _ in cuts) or any(
                    abs(d - k) < 3.201 for k, _ in crossings
                ):
                    continue
                for off in [3.975, 9.086]:
                    x, y, a = section(line, d, off * side)
                    if not shp.intersects_xy(omit, x, y):
                        b.box(x, y, 0.0744 if off < 4 else 0.0867, 2.19, 0.112, 0.004, "stripe", a)
            for d in np.arange(17, line.length - 3, 53.66):
                if any(abs(d - k) < 8.91 + r for k, r, _ in cuts) or any(
                    abs(d - k) < 6.42 for k, _ in crossings
                ):
                    continue
                mark(b, line, d, 2.26 * side, -side)
                bikemark(b, line, d, side)
    if revised:
        from kerb import edge_details

        edge_details(kit, line, section, cuts, crossings, island, cycle, sidewalk, ends, protect, pits)
    if kit.info.get("edition",0)>=70:
        kit.winter_site=(line,island,cycle.difference(island),sidewalk.difference(opening),cuts,pits)
    print("XUELIN", len(cuts), "shared junctions", len(pits), "tree wells", counts, flush=True)
