"""Landscape north of the forum. External Shapely construction, no survey claim.

Two distinct spaces in local 0203/1174,1537,1609,1899: a fan of stone south
of the bike parking and a tree-covered reading walk further south. All furniture,
vegetation and step dimensions are inferred. Reserve the mapped paths at grade.
"""

from math import cos, pi, sin, tau
from random import Random

import numpy as np
import shapely as sh
from leafwork import blade
from mesh import Side, segments
from shapely import LineString, Point, Polygon, box
from shapely.affinity import rotate
from shapely.prepared import prep
from soft_edge import STRAP

GROVE = "48c · 馆前读书园 | Reading grove"
ARBOR = "52e · 文一苑藤廊 | Wisteria"
PEOPLE = "57b · 自习 | Reading"
EVIDENCE = (
    "OSM w524126181–187 / w648961904–908, local 0203, and private winter photo record "
    "nine12-library-reference-20261231. Planting and furniture inferred; spring/summer canopy is intentionally fuller."
)
CORRIDOR = "OSM w855691224, HDU photo 13 and local recollection. Inferred canopy, species and stems."


def tendrils(kit, *, trained=False):
    """Repeated timber bay with independent sprays of pinnate leaves and hanging tips."""
    for variant in range(6):
        rng = Random(67400 + variant)
        name = f"Wisteria · raised {variant}" if trained else f"Wisteria {variant}"
        with kit.mesh("MASTER", name, smooth_sprays=True) as b:
            for j in range(36):
                x = rng.uniform(-0.53, 0.51)
                y = rng.uniform(0.04, 1.83)
                z = 3.972 - 0.438 * y + rng.uniform(-0.081, 0.092)
                a = rng.uniform(-pi, pi)
                n = rng.choice([5, 6, 7])
                length = rng.uniform(0.27, 0.46)
                hanging = not trained and (j % 8 == 0 or (y > 1.27 and j % 4 == 0))
                last = (x, y, z)
                for i in range(1, n + 1):
                    t = i / n
                    u = a + sin(3 * t + j) * 0.34
                    xx = x + length * cos(u) * t
                    yy = y + length * sin(u) * t
                    zz = (
                        z + 0.061 * sin(t * pi) - t * t * (0.53 if hanging else 0.043 if trained else 0.138) - 0.32 * (yy - y)
                    )
                    p = (xx, yy, zz)
                    b.rod(last, p, 0.0036 - 0.0018 * t, "bark", 5, 0.0033 - 0.0019 * t)
                    last = p
                    for sign in (-1, 1):
                        size = rng.uniform(0.107, 0.192) * (1 - 0.34 * t**3)
                        tone = rng.choice(["leaf", "leaf", "spring", "shade", "glossMid", "glossLeaf"])
                        blade(
                            b,
                            p,
                            u + sign * (1.3 - 0.58 * t + rng.uniform(-0.3, 0.3)),
                            size,
                            size * rng.uniform(0.185, 0.312),
                            size * rng.uniform(-0.77, 0.24),
                            rng.uniform(-1.02, 1.06),
                            size * rng.uniform(0.04, 0.2),
                            tone,
                            False,
                        )
                if hanging:
                    # In the revised clump the walk by the eastern truss
                    # is higher. Keep the end of the hanging tendrils off
                    # the head line rather than moving a camera through it.
                    for j in range(9 if kit.info.get("edition", 0) >= 73 else 13):
                        p = (
                            last[0] + 0.028 * cos(j),
                            last[1] + 0.028 * sin(j),
                            last[2] - 0.028 + j * 0.0006,
                        )
                        b.rod(last, p, 0.00145, "bark", 4, 0.00127)
                        last = p


def gallery(kit, items):
    if kit.info.get("edition", 0) >= 73:
        from vine_bays import arcade

        tendrils(kit)
        tendrils(kit, trained=True)
        return arcade(kit, items)
    line = next(o.g for o in items if o.uid == "w855691224")
    from arbor_detail import post_vine, training_canes, transverse_beam

    modern = kit.info.get("edition", 0) >= 68
    tendrils(kit)
    rng = Random(67013)
    count = 0
    with kit.mesh("20 · 地标 | Landmarks", "文一苑 · 藤廊", osm="w855691224", basis=CORRIDOR) as b:
        # The central axis is kept clear. Join the return bays by a single plaza polygon.
        deck = line.buffer(2.032, cap_style="flat", join_style="mitre")
        b.solid(deck, 0.068, 0.261, "ash", "galleryStone")
        posts = []
        for p, q in segments(line.coords):
            side = b.frame(p, q)
            l = side.length
            n = round(l / 3.88)
            if l < (2.0 if modern else 3.2):
                continue
            if modern:
                training_canes(b, side, l, round(2113 * l))
            for j in range(n + 1):
                u = j * l / n
                if modern:
                    transverse_beam(b, side, u)
                for sign in (-1, 1):
                    a = side.point(u, sign * 1.73)
                    if (
                        all(np.hypot(a[0] - v[0], a[1] - v[1]) > 0.73 for v in posts)
                        and line.distance(Point(a)) > 1.27
                    ):
                        posts.append(a)
                        side.box(u, sign * 1.73, 0.245, 0.531, 0.502, 0.498, "greycourse")
                        side.box(u, sign * 1.73, 0.743, 0.43, 0.43, 0.049, "hallstone")
                        side.box(u, sign * 1.73, 0.792, 0.392, 0.394, 2.361, "cloudcoat")
                        side.box(u, sign * 1.73, 3.062, 0.451, 0.447, 0.174, "limewash")
                        if modern:
                            post_vine(b, side, u, sign, j)
                        elif j % 3 != 1:
                            for strand in range(2):
                                points = []
                                for k in range(38):
                                    phi = k * 0.357 + strand * pi
                                    points.append(
                                        (
                                            *side.point(
                                                u + 0.288 * cos(phi), sign * (1.73 + 0.29 * sin(phi))
                                            ),
                                            0.244 + k * 0.081,
                                        )
                                    )
                                b.wire(points, 0.026 + 0.009 * strand, "bark", 7)
                    a1 = side.point(u, sign * 1.86)
                    a2 = side.point(u, 0)
                    if not modern:
                        b.rod((*a1, 3.105), (*a2, 3.924), 0.152, "cream", 8)
                    if j < n:
                        side.box(u + 0.5 * l / n, sign * 1.73, 3.058, l / n, 0.19, 0.173, "cream")
                        # Keep seats out of the two inside corners and beside the end access.
                        if modern and (
                            l < 5
                            or line.distance(Point(side.point(u + 0.5 * l / n, sign * 1.34))) < 1.22
                            or (j == n - 1 and l > 50)
                            or (j == 0 and l < 20)
                        ):
                            continue
                        for k in range(4):
                            side.box(
                                u + 0.5 * l / n,
                                sign * (1.341 + 0.102 * k),
                                0.643,
                                l / n - 0.41,
                                0.095,
                                0.069,
                                "timber",
                            )
                        side.box(
                            u + 0.5 * l / n, sign * 1.541, 0.551, l / n - 0.39, 0.082, 0.097, "graphite"
                        )
                        for k in (0.311, l / n - 0.311):
                            side.box(u + k, sign * 1.526, 0.261, 0.076, 0.329, 0.382, "greycourse")
            side.box(0.5 * l, 0, 3.854, l, 0.133, 0.138, "timber")
            for j in range(round(l / 0.31)):
                u = (j + 0.5) * l / round(l / 0.31)
                for sign in (-1, 1):
                    b.rod(
                        (*side.point(u, sign * 1.86), 3.145),
                        (*side.point(u, 0), 3.964),
                        0.042,
                        "timber",
                        8,
                    )
            for j in range(round(l / 0.557)):
                for sign in (-1, 1):
                    u = (j + 0.5) * l / round(l / 0.557)
                    if rng.random() < (0.211 if modern else 0.105):
                        continue
                    kit.instance(
                        ARBOR,
                        f"Wisteria {rng.randrange(6)}",
                        (*side.point(u, 0), 0),
                        [rng.uniform(0.84, 1.04), 1, 1],
                        side.a + (pi if sign < 0 else 0),
                        basis=CORRIDOR,
                        bay=count,
                    )
                    count += 1
        from botany import leaf

        for _ in range(370):
            pt = line.interpolate(rng.uniform(0, line.length))
            x = pt.x + rng.uniform(-0.17, 0.17)
            y = pt.y + rng.uniform(-1.16, 1.16)
            if deck.contains(Point(x, y).buffer(0.15)):
                leaf(
                    b,
                    (x, y, 0.263),
                    rng.uniform(0, tau),
                    rng.uniform(0.052, 0.146),
                    0.027,
                    0.006,
                    rng.choice(["olive", "timber", "sunleaf"]),
                )
    kit.info["reading_grove"] = dict(vines=count, posts=len(posts), gallery=list(line.coords))


def fan(items):
    # The source semicircle is slightly asymmetric. Close only its northern chord.
    curve = next(f.g for f in items if f.uid == "w648961908")
    return Polygon(curve.coords).buffer(0.91, quad_segs=8)


def rosette(kit, items):
    shape = fan(items)
    walk = sh.union_all([f.g for f in items if f.uid in ("w524126181", "w524126182", "w524126183")])
    with kit.mesh(GROVE, "馆前 · 半圆铺地与放射嵌缝", basis=EVIDENCE) as b:
        # Follow the paving at +99 mm. A 2 mm flush inlay avoids coplanar surfaces.
        centre = Point(2.56, 496.54)
        for radius, width in [
            (4.56, 0.18),
            (5.18, 0.075),
            (10.99, 0.055),
            (12.157, 0.372),
            (13.18, 0.047),
        ]:
            line = centre.buffer(radius, quad_segs=60).boundary.buffer(width / 2)
            b.plane(shape.intersection(line), 0.1012, "greycourse")
        for j in range(15):
            a = pi + pi * (j + 0.5) / 15
            pts = []
            for i in range(40):
                t = i / 39
                d = 5.39 + 5.51 * t
                u = a + 0.079 * sin(t * pi)
                pts.append((centre.x + d * cos(u), centre.y + d * sin(u)))
            b.plane(LineString(pts).buffer(0.027).intersection(shape), 0.1014, "ash")
        for x in (-10.8, 14.87):
            for k in range(3):
                b.box(x, 494.62 + k * 0.34, 0.1018, 0.62, 0.204, 0.0024, "galleryStone")
        for x in (-16.5, 21.46):
            for k in range(4):
                b.box(x, 487.4 + k * 0.37, 0.0995, 3.6, 0.052, 0.0022, "rosegranite")
        for side in (-1, 1):
            for j in range(8):
                x = centre.x + side * (2.64 + (j % 4) * 0.91)
                y = centre.y - 2.18 - 0.83 * (j // 4)
                if shape.boundary.distance(Point(x, y)) < 0.49 or walk.distance(Point(x, y)) < 1.56:
                    continue
                b.cyl(x, y, 0.096, 0.154, 0.235, "bronzed", 18, 0.201)
                b.cyl(x, y, 0.25, 0.162, 0.191, "bronzed", 18, 0.237)
                b.cyl(x, y, 0.41, 0.043, 0.252, "hallstone", 24)


def grow(kit, items, roads, paving, water, solids):
    from readers import modules, stations
    from routes import anchors
    from walk import trace

    rng = Random(67345)
    line = next(o.g for o in items if o.uid == "w855691224")
    spine = Side(None, *list(line.coords)[:2])
    zone = box(-23, 360, 29, 485).union(box(-74, 765, 4, 790))
    avoid = sh.union_all(
        [sh.set_precision(g, 0).intersection(zone.buffer(2)) for g in (roads, paving, water, solids)]
        + [trace(items, k)[0].buffer(1.13) for k in (None, anchors)]
    )
    allowed = zone.difference(avoid.buffer(0.173))
    slots = []
    trees = []
    shrubs = []
    desks = []
    nearby = prep(zone.buffer(4))
    for group, name, p, scale, angle, props in kit.info["instances"]:
        if p[0] < -80 or p[0] > 35 or not nearby.contains(Point(*p[:2])) or p[2] > 2.1:
            continue
        if name.startswith(("Tree ", "Camphor ", "Ginkgo ", "Maple ")):
            trees.append(p[:2])
            slots.append((p[0], p[1], 0.68))
        elif name.startswith(("Seat", "Twin light", "Laurel", "Photinia", "Wayfinder", "Azalea")):
            slots.append((p[0], p[1], 0.69 if name == "Twin light" else 1.23))
    meta = kit.info["reading_grove"]
    meta.update(tables=[], trees=[], rows=[[], []], basis=EVIDENCE)
    modules(kit)
    for serial, (x, y, angle) in enumerate(stations):
        region = rotate(box(x - 1.13, y - 1.28, x + 1.13, y + 1.28), angle, use_radians=True)
        assert allowed.contains(region), (serial, x, y, region.difference(allowed).area)
        assert all(Point(p, q).distance(region) > r for p, q, r in slots), (x, y, "contact")
        desks.append(region)
        slots.append((x, y, 1.63))
        meta["tables"].append([x, y, angle])
    from readers import place

    meta["readers"] = place(kit, GROVE, PEOPLE, EVIDENCE)
    rosette(kit, items)

    # Preserve the open part of the lawn and the two existing strips of cycle parking.
    def clear(x, y, d):
        return all((x - u) ** 2 + (y - v) ** 2 > (d + r) ** 2 for u, v, r in slots)

    def tree(x, y, row=None):
        if not allowed.contains(Point(x, y).buffer(0.62)) or not clear(x, y, 0.86):
            return False
        if any((x - u) ** 2 + (y - v) ** 2 < 4.49**2 for u, v in trees):
            return False
        if row is None:
            name = rng.choice(["Tree 0", "Tree 2", "Camphor 0", "Camphor 1", "Ginkgo 1", "Tree 3"])
            width = rng.uniform(0.696, 1.027)
            height = rng.uniform(0.79, 1.29)
        else:
            name = rng.choice(["Tree 0", "Tree 1", "Camphor 0", "Camphor 1"])
            width = rng.uniform(0.731, 0.874)
            height = rng.uniform(0.91, 1.166)
            meta["rows"][row].append([x, y])
        kit.instance(
            ARBOR if row != None else GROVE,
            name,
            (x, y, 0),
            [width, width * 0.956, height],
            rng.uniform(0, tau),
            basis=CORRIDOR if row != None else EVIDENCE,
            reading_plant="row" if row != None else "canopy",
        )
        trees.append((x, y))
        slots.append((x, y, 0.42))
        meta["trees"].append([x, y, name])
        return True

    for row, sign in enumerate((-1, 1)):
        for u in np.arange(5.6, spine.length - 1, 6.41):
            for v in [0, 0.46, -0.61, 1.36, -1.5, 2.38]:
                x, y = spine.point(float(u) + v, sign * rng.uniform(4.52, 5.27))
                if tree(x, y, row):
                    break
    if kit.info.get("edition", 0) >= 68:
        # Fill an open gap along the north verge where an earlier tree would otherwise
        # force a whole bay to be skipped. Retain all existing lamps and trees.
        for u in (11.7, 26.0, 49.9, 57.4):
            for offset in (5.2, 5.88, 6.23):
                if tree(*spine.point(u, -offset), 0):
                    break
    for x, y in [(-14.6, 451.4), (-10.34, 462.71), (8.8, 452.55), (-9, 419), (15, 423)]:
        tree(x, y)
    for _ in range(745):
        x = rng.uniform(-21.5, 27.4)
        y = rng.uniform(362, 483.8)
        # Uninterrupted main approach and broad open turf pockets.
        if (
            abs(x - 3.23) < 6.28
            or (-8.7 < x < -3.4 and 428 < y < 459)
            or (-1 < x < 17 and 406 < y < 429)
        ):
            continue
        if len(meta["trees"]) - sum(map(len, meta["rows"])) >= 41:
            break
        tree(x, y)
    plantable = prep(allowed.difference(sh.union_all(desks).buffer(0.22)))
    for x, y, name in meta["trees"]:
        base = rng.uniform(0, tau)
        for j in range(rng.randint(3, 8)):
            a = base + j * 0.49
            r = rng.uniform(1.04, 1.95)
            u = x + r * cos(a)
            v = y + r * sin(a)
            size = rng.uniform(0.401, 0.72)
            if not plantable.contains(Point(u, v).buffer(size * 1.29)) or not clear(u, v, 0.47):
                continue
            tone = rng.choice(["Laurel", "Photinia", "Azalea", "Pittosporum", "Laurel"])
            kit.instance(
                ARBOR if y > 750 else GROVE,
                tone,
                (u, v, -0.002),
                [size, size * 0.92, size * rng.uniform(0.7, 1.1)],
                rng.uniform(0, tau),
                reading_plant="bush",
                basis=CORRIDOR if y > 750 else EVIDENCE,
            )
            shrubs.append((u, v))
            slots.append((u, v, size * 0.72))
    meta["shrubs"] = len(shrubs)
    count = 0
    for x, y in shrubs:
        base = rng.uniform(0, tau)
        for j in range(rng.randrange(2, 7)):
            a = base + j * 0.521
            d = rng.uniform(0.62, 0.999)
            u = x + cos(a) * d
            v = y + sin(a) * d
            if plantable.contains(Point(u, v).buffer(0.32)) and clear(u, v, 0.21):
                kit.instance(
                    ARBOR if y > 750 else GROVE,
                    STRAP + str(rng.randrange(3)),
                    (u, v, -0.001),
                    rng.uniform(0.62, 1.013),
                    a,
                    reading_plant="edge",
                    basis=CORRIDOR if y > 750 else EVIDENCE,
                )
                count += 1
    meta["grasses"] = count
    count = 0
    for x in np.arange(-21, 28, 0.865):
        for y in np.arange(372, 484, 0.86):
            if rng.random() > (0.903 if 432 < y < 464 and x < 0 else 0.223):
                continue
            u = float(x) + rng.uniform(-0.21, 0.21)
            v = float(y) + rng.uniform(-0.21, 0.21)
            if plantable.contains(box(u - 0.56, v - 0.56, u + 0.56, v + 0.56)) and clear(u, v, 0.166):
                kit.instance(
                    GROVE,
                    f"Bentgrass {rng.randrange(7)}",
                    (u, v, 0.001),
                    [0.99, 0.99, rng.uniform(0.75, 1.47)],
                    rng.randrange(4) * pi / 2,
                    reading_plant="turf",
                    basis=EVIDENCE,
                )
                count += 1
    meta["tufts"] = count
    if kit.info.get("edition", 0) >= 73:
        from vine_park import plant

        plant(kit, items, *kit.wenyi.actual, water, solids)
    print(
        "GROVE",
        len(meta["trees"]),
        list(map(len, meta["rows"])),
        meta["shrubs"],
        count,
        meta["readers"],
        flush=True,
    )
