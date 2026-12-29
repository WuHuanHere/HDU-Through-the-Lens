"""One continuous garden. Relative directions from views A, D and E.

The south board opening is flanked by a supported broad tree and a low bank.
The northern row is high, upright, lightly branched at the bottom. These are
different habits, not claims of species identification.
"""

from math import cos, sin, tau
from random import Random

import numpy as np
import shapely as sh
from leafwork import blade
from vine_bays import BASE, EVIDENCE, FIELD, GRIT, MARK, WOOD, Site
from vine_canopy import axis_tube

HIGH_STEM = "Upright · "
LOW_SPRAY = "Creeper · "
ROOTING = "52j · 树行 | Stems"
TREES = ("Camphor ", "Tree ", "Ginkgo ", "Maple ")
WASH = "lime_base"


def broadleaf(b, r, origin, a, hue):
    last = origin
    length = r.uniform(0.33, 0.69)
    lift = r.uniform(-0.17, 0.42)
    for j in range(1, 7):
        k = j / 6
        v = a + 0.413 * sin(k * 3.04)
        point = (
            origin[0] + length * cos(v) * k,
            origin[1] + length * sin(v) * k,
            origin[2] + lift * k + 0.072 * sin(k * 4),
        )
        b.rod(last, point, 0.006 - 0.0032 * k, "bark", 4, 0.0055 - 0.0032 * k)
        for sign in (-1, 1):
            length_leaf = r.uniform(0.117, 0.169)
            blade(
                b,
                point,
                v + sign * r.uniform(0.89, 1.37),
                length_leaf,
                length_leaf * 0.141,
                r.uniform(-0.081, 0.039),
                r.uniform(-1.14, 0.69),
                0.014,
                r.choice([hue, "glossMid", "leaf", "olive"]),
                False,
            )
        last = point


def tall(kit, variant):
    r = Random(77203 + variant)
    name = HIGH_STEM + str(variant)
    with kit.mesh("MASTER", name, smooth_sprays=True) as b:
        height = r.uniform(14.2, 17.8)
        top = r.uniform(-0.283, 0.284)
        lean = r.uniform(-0.265, 0.439)
        a0 = r.uniform(0, tau)

        def centre(z):
            t = z / height
            return (
                top * t + 0.042 * sin(t * 8.24),
                lean * t + 0.075 * sin(t * 4.64),
                z,
            )

        line = [
            centre(z)
            for z in [
                -0.041,
                0,
                0.084,
                0.212,
                0.461,
                0.98,
                *np.arange(1.31, height, 0.455),
                height,
            ]
        ]
        widths = [
            0.201
            * (1 - 0.93 * q[2] / height) ** 1.063
            * (1 + 0.671 * np.exp(-q[2] * 4.917))
            for q in line
        ]
        axis_tube(b, line, widths, "cedarBark", 24)
        for j in range(7):
            a = a0 + j * tau / 7
            pt = centre(0.43)
            dist = r.uniform(0.31, 0.49)
            q = (cos(a) * dist, sin(a) * dist, -0.022)
            b.rod(pt, q, 0.101, "cedarBark", 10, 0.043)
        for k in range(9):
            z = 2.47 + k * 0.404
            a = k * 2.391 + a0
            x, y, _ = centre(z)
            b.rod(
                (x, y, z),
                (x + 0.241 * cos(a), y + 0.241 * sin(a), z + 0.119),
                0.053,
                "cedarBark",
                9,
                0.028,
            )
        for i in range(36):
            t = (i + r.uniform(0.136, 0.879)) / 36
            h = height * (0.378 + 0.607 * t)
            x, y, _ = centre(h)
            radius = r.uniform(1.68, 2.51) * (0.21 + 0.81 * (1 - t) ** 0.542)
            theta = a0 + i * 2.392 + r.uniform(-0.27, 0.31)
            amplitude = r.uniform(0.63, 1.94) * (1.05 - 0.3 * t)
            branch = []
            for j in range(9):
                u = j / 8
                a = theta + 0.097 * sin(u * 7 + i)
                branch.append(
                    (
                        x + radius * u * cos(a),
                        y + radius * u * sin(a),
                        h + amplitude * (0.35 * u + 0.66 * u * u) + 0.109 * sin(u * 5),
                    )
                )
            axis_tube(
                b,
                branch,
                [0.052 * (1 - 0.85 * j / 8) * (1 - 0.48 * t) for j in range(9)],
                "cedarBark",
                7,
            )
            hue = r.choice(["shade", "glossMid", "leaf", "spring", "pine"])
            for j in range(3, 9):
                a = theta + (-1) ** j * r.uniform(0.31, 1.172)
                p = branch[j]
                stretch = radius * r.uniform(0.239, 0.478)
                end = (
                    p[0] + stretch * cos(a),
                    p[1] + stretch * sin(a),
                    p[2] + r.uniform(0.19, 0.593),
                )
                b.rod(p, end, 0.013, "bark", 5, 0.004)
                broadleaf(b, r, end, a, hue)
                broadleaf(b, r, end, a + r.uniform(-1.285, 1.447), hue)
                broadleaf(
                    b,
                    r,
                    tuple(0.49 * x + 0.51 * y for x, y in zip(p, end, strict=True)),
                    a + 1.3,
                    hue,
                )
    return name


def carpeting(kit, j):
    name = LOW_SPRAY + str(j)
    r = Random(75311 + j)
    with kit.mesh("MASTER", name, smooth_sprays=True) as b:
        # Groundcover rosettes. Share each patch and use independent disc
        # offsets to avoid a visible border between identical square mats.
        for i in range(186):
            a = i * 2.39996
            length = 0.503 * r.random() ** 0.5
            x, y = cos(a) * length, sin(a) * length
            z = r.uniform(0.039, 0.102)
            b.rod(
                (x, y, -0.001),
                (x + 0.015, y + 0.004, z),
                0.0023,
                MARK + "stem",
                3,
                0.0016,
            )
            for k in range(3):
                size = r.uniform(0.029, 0.057)
                blade(
                    b,
                    (x + 0.015, y + 0.004, z),
                    a + k * tau / 3 + r.uniform(-0.21, 0.218),
                    size,
                    size * 0.36,
                    r.uniform(-0.014, 0.024),
                    r.uniform(-0.41, 0.39),
                    size * 0.18,
                    r.choice(["spring", "leaf", "sunleaf", "glossMid", "olive"]),
                    False,
                )
    return name


def support(b, x, y):
    """Three bamboo spars, with collars, nodes and two binding turns."""
    for a in (-0.257, 1.712, 3.685):
        lo = (x + 1.529 * cos(a), y + 1.529 * sin(a), 0.008)
        hi = (x + 0.146 * cos(a), y + 0.146 * sin(a), 2.829)
        b.rod(lo, hi, 0.038, MARK + "reed", 9, 0.026)

        def joint(t, lo=lo, hi=hi):
            return tuple(p + (q - p) * t for p, q in zip(lo, hi, strict=True))

        for j in range(13):
            t = j * 0.078 + 0.029
            b.rod(joint(t), joint(t + 0.005), 0.042 - 0.011 * t, WOOD, 9)
        for t in (0.058, 0.842, 0.889, 0.915):
            b.rod(joint(t), joint(t + 0.018), 0.046, BASE, 10)
    for z in (2.541, 2.616):
        b.ring(x, y, z, 0.261, 0.026, 0.024, BASE, n=25)


def stone(b, x, y, r, seed):
    from math import pi

    rng = Random(seed)
    up = rng.uniform(0.53, 1.178)
    drift = rng.uniform(-0.217, 0.419)
    n = 13
    first = len(b.v)
    for i in range(5):
        t = pi * (i / 4.9) * 0.632 - 0.083
        row = len(b.v)
        for j in range(n):
            a = tau * j / n
            q = r * (
                1 + 0.092 * sin(4 * a + t + 0.25 * seed) + 0.079 * sin(a * 3 - 0.21 * i)
            )
            b.v.append(
                (
                    x + q * (cos(a) * cos(t) + drift * sin(t)),
                    y + 0.684 * q * sin(a) * cos(t),
                    q * up * sin(t),
                )
            )
            if i:
                c = row + j
                d = row + (j + 1) % n
                b.face([c - n, d - n, d, c], GRIT)
    b.face(range(first + n - 1, first - 1, -1), GRIT)
    b.face(range(len(b.v) - n, len(b.v)), GRIT)


def plant(kit, items, roads, paving, water, solids):
    from green_edge import ESTIMATE
    from vine_alley import build, opposite, shade
    from vine_court import strip
    from vine_fork import frame

    s = Site(items)
    lane = build(kit, items)
    fork = (s.x(s.openings[-1] + 0.5) - 3.056, -4.101)
    guide = sh.Point(*fork)
    guide_world = sh.Point(*s.world(*fork))
    assert s.features.distance(guide) > 1.83
    for i in range(3):
        tall(kit, i)
    for j in range(4):
        carpeting(kit, j)
    rng = Random(73613)
    # Preserve the mapped paths and both walking routes. Work on a local
    # patch to avoid robustness issues on the distant multi-polygons.
    zone = sh.box(-78, 761, 8, 798)
    masked = sh.union_all(
        [
            sh.set_precision(g, 0).intersection(zone)
            for g in (roads, paving, water, solids)
        ]
    )
    local = (
        s.inverse(masked)
        .union(s.features)
        .union(s.inverse(lane.walk.union(lane.service)))
    )
    existing = [(*fork, 1.59)]
    adjusted = []
    kept = []
    discarded = []
    replaced = []
    active = []
    groups = {g["name"]: g for g in kit.info.get("green_edge", {}).get("regions", [])}
    changes = s.transform(s.features).union(lane.walk).union(lane.service)
    # The line of crowns behind the cycles in B is below the dorm eaves.
    # Apply a single height envelope to the inferred planting strip.
    bx0, by0, bx1, _ = strip(s).bounds
    trimmed = []
    for record in kit.info["instances"]:
        _, name, p, _scale, _rot, tag = record
        if name.startswith(TREES) and tag.get("basis") == "inferred":
            x, y = s.local(*p[:2])
            if bx0 < x < bx1 and by0 - 1.85 < y < by0 and p[2] < 0.15:
                a, b, h = np.broadcast_to(_scale, (3,))
                scale = min(1, 0.658 / h)
                record[3] = [
                    float(1.13 * a * scale),
                    float(b * scale),
                    float(h * scale),
                ]
                tag["wenyi_crown"] = "cycle court"
                trimmed.append([name, *p[:2], _scale, record[3]])
        if tag.get("wenyi_proposal"):
            assert name in ("Twin light", "Seat")
            replaced.append([name, *p[:2]])
            continue
        if (
            tag.get("grove")
            and -82 < p[0] < 22
            and 758 < p[1] < 809
            and p[2] < 0.23
            and changes.distance(sh.Point(*p[:2])) < 1.206
        ):
            # Only inferred understorey and crowns. Counts in the general
            # planting audit describe actual instances in the final mesh.
            assert tag.get("basis") == ESTIMATE and tag["grove"] == "文一苑北"
            group = groups[tag["grove"]]
            if name.startswith(TREES):
                kind = "trees"
                old = group["trees_xyh"]
                group["trees_xyh"] = [q for q in old if tuple(q[:2]) != tuple(p[:2])]
                assert len(group["trees_xyh"]) == len(old) - 1
            else:
                kind = "tufts" if name == "Verge" else "shrubs"
            group["counts"][kind] -= 1
            replaced.append([name, *p[:2]])
            continue
        if -80 < p[0] < 11 and 764 < p[1] < 791 and p[2] < 0.23:
            x, y = s.local(*p[:2])
            if name.startswith(TREES):
                pos = sh.Point(*p[:2])
                # Only replace estimated vegetation, never a mapped tree.
                # The separate north lane has its own row of tree sockets.
                conflict = (
                    s.features.distance(sh.Point(x, y)) < 0.623
                    or guide_world.distance(pos) < 3.45
                    or lane.walk.distance(pos) < 0.523
                    or lane.service.distance(pos) < 0.42
                )
                if conflict:
                    assert not tag.get("grove"), (name, p, "mapped garden conflict")
                    assert (
                        tag.get("basis") == "inferred"
                        or tag.get("reading_plant") == "row"
                    )
                    discarded.append([name, *p[:2]])
                    continue
                tag[WASH] = True
                existing.append((x, y, 0.49))
                if tag.get("reading_plant") == "row":
                    if y > 0:
                        record[1] = HIGH_STEM + str(len(adjusted) % 3)
                        record[3] = [0.956, 1, rng.uniform(0.859, 1.049)]
                        adjusted.append([*p[:2], record[1]])
                    else:
                        tag["wenyi_crown"] = "timber path"
                        active.append((x, y, record))
            elif name.startswith(("Twin light", "Seat", "Wayfinder")):
                existing.append((x, y, 0.65))
            elif tag.get("reading_plant") in ("bush", "edge") and (
                y < 0 or changes.distance(sh.Point(*p[:2])) < 0.836
            ):
                discarded.append([name, *p[:2]])
                continue
        kept.append(record)
    kit.info["instances"] = kept
    info = kit.info["reading_grove"]
    changes = {tuple(row[:2]): row[2] for row in adjusted}
    removed = {(x, y) for name, x, y in discarded if name.startswith(TREES)}
    for row in info["rows"]:
        row[:] = [[x, y] for x, y in row if (x, y) not in removed]
    info["trees"] = [
        [x, y, changes.get((x, y), name)]
        for x, y, name in info["trees"]
        if (x, y) not in removed
    ]
    info["shrubs"] -= sum(
        k in ("Azalea", "Pittosporum", "Laurel", "Photinia") for k, x, y in discarded
    )
    info["grasses"] -= sum(k.startswith("Grass · ") for k, x, y in discarded)
    assert info["shrubs"] >= 0 and info["grasses"] >= 0

    def clear(x, y, r):
        return local.distance(sh.Point(x, y)) > r and all(
            (x - u) ** 2 + (y - v) ** 2 > (d + r) ** 2 for u, v, d in existing
        )

    row = []
    # Interleave a higher, slimmer row with the existing trees. Preserve
    # gaps where planting conflicts with street furniture or circulation.
    for i in range(17):
        for x in (-59.84 + i * 4.419, -60.581 + i * 4.419):
            y = rng.uniform(6.276, 7.087)
            if not clear(x, y, 0.494) or any(
                (x - u) ** 2 + (y - v) ** 2 < 2.866**2 for u, v, d in existing
            ):
                continue
            name = HIGH_STEM + str(rng.randrange(3))
            centre = s.world(x, y)
            kit.instance(
                ROOTING,
                name,
                (*centre, 0),
                [0.863, 0.92, rng.uniform(0.889, 1.13)],
                rng.uniform(0, tau),
                basis=EVIDENCE,
                lime_base=True,
            )
            row.append([*centre, name])
            existing.append((x, y, 0.51))
            break

    # D shows a second group of high stems just past the timber deck.
    # Positions are inferred, outside both aisles and the table clearances.
    grove = Random(73274)
    for u, v in ((1.04, 3.46), (3.967, 4.37), (6.625, 3.31), (9.251, 4.06)):
        x, y = s.side_deck - u, v
        if not clear(x, y, 0.61) or any(
            (x - a) ** 2 + (y - b) ** 2 < 2.19**2 for a, b, _ in existing
        ):
            continue
        name = HIGH_STEM + str(grove.randrange(3))
        centre = s.world(x, y)
        kit.instance(
            ROOTING,
            name,
            (*centre, 0),
            [0.858, 0.867, grove.uniform(0.937, 1.142)],
            grove.uniform(0, tau),
            basis=EVIDENCE,
            lime_base=True,
        )
        row.append([*centre, name])
        existing.append((x, y, 0.52))

    shade(kit, lane)
    opposite(kit, lane, roads, paving, water, solids)
    frame(kit, s, *fork)
    brace = [fork]
    with s.mesh(kit, FIELD, "南侧 · 竹撑", smooth_sprays=True) as b:
        for entry in s.openings[:-1]:
            x0 = s.x(entry + 0.5) - 2.785
            for x, y, record in sorted(active, key=lambda t: abs(t[0] - x0)):
                if abs(x - x0) > 2.9 or local.distance(sh.Point(x, y)) < 1.575:
                    continue
                if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < 4.98**2 for q in brace):
                    continue
                support(b, x, y)
                brace.append((x, y))
                record[3] = [1.232, 1.194, 1.233]
                break

    # In E the lower limbs clear the eave. Lift the crowns of the
    # existing south row and leave light wells between adjacent trees.
    for _x, _y, tree in active:
        a, b, h = np.broadcast_to(tree[3], (3,))
        tree[3] = [float(a * 0.817), float(b * 0.779), float(h * 1.121)]

    before = len(kit.info["instances"])
    # The braces kept other trunks clear. Allow low ground cover all
    # the way to the root flare, including between the stakes.
    existing[0] = (*fork, 0.199)
    south = sh.box(s.garden_x + 0.41, s.offset + 1.081, -2.79, -1.04).difference(local)
    north = sh.box(-s.length + 1.48, 2.06, s.stairs, 9.64).difference(local)
    region = sh.union_all([south, north])
    with s.mesh(kit, FIELD, "树下 · 低地被") as b:
        b.solid(region.buffer(-0.021), -0.017, 0.003, MARK + "verge")
    with s.mesh(kit, FIELD, "树下 · 卵石", smooth_sprays=True) as b:
        for j in range(38):
            r = rng.uniform(0.082, 0.313)
            x = rng.uniform(1.76 - s.length, -4.92)
            y = rng.uniform(-5.968, -2.032)
            if clear(x, y, r + 0.24):
                stone(b, x, y, r, 73 + j)
                existing.append((x, y, r))
    for area, chance in ((south, 0.925), (north, 0.368)):
        x0, y0, x1, y1 = area.bounds
        for x in np.arange(x0 + 0.23, x1, 0.647):
            for y in np.arange(y0 + 0.28, y1, 0.627):
                if rng.random() > chance:
                    continue
                u = float(x + rng.uniform(-0.176, 0.176))
                v = float(y + rng.uniform(-0.153, 0.153))
                if not area.contains(sh.Point(u, v)) or not clear(u, v, 0.179):
                    continue
                size = rng.uniform(0.81, 1.223)
                kit.instance(
                    FIELD,
                    LOW_SPRAY + str(rng.randrange(4)),
                    (*s.world(u, v), 0.002),
                    [size, 1.027 * size, rng.uniform(0.753, 1.387)],
                    rng.uniform(0, tau),
                    basis=EVIDENCE,
                )
    props = kit.info["wenyi_bays"]
    props.update(
        north_trees=row,
        cycle_crowns=trimmed,
        converted=adjusted,
        fork=s.world(*fork),
        braces=[s.world(*q) for q in brace],
        displaced_understorey=discarded,
        replaced_proposals=replaced,
        patches=len(kit.info["instances"]) - before,
    )
    print("PERGOLA", len(row), len(adjusted), len(brace), props["patches"], flush=True)
