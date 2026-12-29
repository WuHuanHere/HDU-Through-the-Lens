"""Planting and paving around No 1. The lower courtyard bands and west
raised planters were traced with one ground-plane projection. No claim to an
inventory of planting species, parked vehicles or exact tree positions."""

from functools import lru_cache
from math import cos, pi, sin, tau
from random import Random

import numpy as np
from botany import BEDS, TREES
from faculty_basis import ANGLE, O, local, world
from scipy.interpolate import CubicSpline
from shapely import LineString, Point, Polygon, box, make_valid, union_all
from shapely.affinity import rotate, scale
from shapely.prepared import prep
from street import P
from traffic import place
from xinren_plan import piece, site


def curve(pts, n=47):
    xy = np.array(pts)
    d = np.r_[0, np.cumsum(np.linalg.norm(xy[1:] - xy[:-1], axis=1))]
    return CubicSpline(d, xy)(np.linspace(0, d[-1], n))


def panel(x, y, w, d, pitch=0):
    return rotate(scale(Point(x, y).buffer(1, quad_segs=28), w, d), pitch, origin=(x, y))


@lru_cache
def cobbles():
    garden = Polygon(
        np.concatenate(
            [
                curve(
                    [
                        (76.496, 181.264),
                        (82.11, 185.81),
                        (86.02, 188.1),
                        (92.01, 187.6),
                        (97.02, 182.66),
                        (97.31, 177.73),
                        (96.13, 175.101),
                    ]
                ),
                curve(
                    [
                        (96.13, 175.101),
                        (94.51, 180.216),
                        (89.54, 182.618),
                        (82.413, 181.865),
                        (76.496, 181.264),
                    ]
                ),
            ]
        )
    )
    path = LineString(
        curve(
            [
                (98.38, 173.047),
                (99.819, 176.595),
                (103.62, 177.864),
                (106.91, 178.7),
                (110.54, 178.379),
                (113.685, 180.621),
                (117.86, 180.227),
                (121.71, 177.988),
                (122.19, 175.7),
                (121.48, 173.109),
            ]
        )
    )
    return make_valid(
        union_all(
            [
                make_valid(garden),
                path.buffer(1.002),
                panel(111.716, 179.646, 3.2, 1.496, 11),
                panel(122.15, 178.887, 2.186, 2.137, -7),
            ]
        )
    )


def approach(plazas, vehicle):
    plazas.extend(
        [
            site(box(32.31, 152.955, 48.659, 191.15)),
            site(box(34.759, 182.2, 47.16, 203.187)),
            site(cobbles()),
            site(box(29.974, 146.264, 39.196, 159.827)),
        ]
    )
    # Tapered edge at the mapped north parking court. The service street
    # remains the through route. Entrances at both ends of the central aisle.
    vehicle.extend(
        [site(box(60.011, 212.976, 133.192, 229.001)), site(box(54, 217.366, 61.312, 228.966))]
    )


def blocked_edges():
    return site(
        union_all(
            [
                box(64.792, 167.25, 134.725, 177.919),
                box(31.875, 151.391, 40.624, 194.336),
                box(55.613, 216.979, 135.67, 231.04),
            ]
        )
    )


def compose(kit, roads, paths, water, solids):
    r = Random(159842)
    metadata = dict(
        trees=[],
        cycles=[],
        park=[],
        planters=[],
        basis="0140, 0056, ground-plane readings and OSM w649184337. Occluded areas and furnishings inferred.",
    )
    kerbs = site(box(22.0, 109.0, 157.0, 233.0))

    def localmap(region):
        return rotate(region.intersection(kerbs), -ANGLE, origin=O, use_radians=True)

    lanes = localmap(roads)
    paving = localmap(paths)
    wet = localmap(water)
    fac = localmap(solids)
    untouchable = union_all(
        [
            lanes.buffer(0.773),
            wet.buffer(0.487),
            fac.buffer(1.134),
            paving.buffer(0.285),
            box(102.412, 160.671, 110.317, 184.711),
            box(55.18, 121.532, 66.688, 136.558),
            LineString(
                curve(
                    [
                        (70.436, 132.79),
                        (77.21, 132.335),
                        (82.99, 135.35),
                        (88.32, 138.46),
                        (91.45, 139.45),
                        (95.71, 140.1),
                        (99.66, 139.891),
                    ]
                )
            ).buffer(1.41),
        ]
    )
    safety = prep(untouchable)
    pos = []
    for group, k, xyz, sz, ang, props in kit.info["instances"]:
        if (
            k.startswith(("Tree ", "Maple ", "Ginkgo ", "Camphor "))
            and 14 < xyz[0] < 166
            and 95 < xyz[1] < 238
        ):
            pos.append(local(*xyz[:2]))

    def scatter(group, k, x, y, z, sc, tag, theta=None):
        kit.instance(
            group,
            k,
            (*world(x, y), z),
            sc,
            r.uniform(0, tau) if theta is None else theta + ANGLE,
            xinren=tag,
            basis="Scale and planting inferred from 0140 and 0056",
        )

    def tree(x, y, sz, kind="Camphor", z=0, priority=False):
        if not priority and (
            safety.intersects(Point(x, y)) or any((x - u) ** 2 + (y - v) ** 2 < 4.31**2 for u, v in pos)
        ):
            return
        pos.append((x, y))
        k = kind + " " + str(r.randrange(2 if kind != "Tree" else 4))
        if kit.info.get("edition", 0) >= 46:
            # Keep a mature crown off the open sides of the bridge stairs.
            gap = (max(105.0 - x, x - 107.75, 0) ** 2 + max(162.0 - y, y - 183.25, 0) ** 2) ** 0.5
            sz = min(sz, max(0.25, gap / 6.69))
        metadata["trees"].append([round(x, 3), round(y, 3), round(z, 3), k])
        scatter(
            TREES, k, x, y, z, [sz, sz * r.uniform(0.865, 1.176), sz * r.uniform(0.876, 1.172)], "tree"
        )

    def bushes(x, y, sz, nm="Laurel", z=0.009, a=0.77):
        scatter(BEDS, nm, x, y, z, [sz, sz * r.uniform(0.837, 1.131), a * sz], "bush")

    with piece(kit, "一教 · 廊下庭园、曲径、树池与石凳", estimate=metadata["basis"]) as b:
        g = make_valid(cobbles()).intersection(paving.buffer(-0.015))
        b.solid(g, 0.078, 0.104, "fanPaver")
        b.solid(g.boundary.buffer(0.067, quad_segs=2), 0.079, 0.121, "greycourse")

        def drum(x, y, r0, z, sz):
            b.cyl(x, y, 0.065, z - 0.098, r0, "greycourse", 48)
            b.ring(x, y, z - 0.084, r0 + 0.069, 0.302, 0.083, "pale", 72)
            b.cyl(x, y, z - 0.14, 0.108, r0 - 0.274, "soil", 40)
            tree(x, y, sz, "Maple", z - 0.053, True)

        drum(90.78, 184.79, 1.071, 0.571, 0.661)
        for x, y, rad in [
            (84.78, 187.181, 0.606),
            (92.639, 186.57, 0.318),
            (95.274, 183.332, 0.409),
            (111.385, 178.686, 0.387),
            (113.598, 179.657, 0.409),
            (122.631, 180.225, 0.448),
            (123.121, 178.966, 0.322),
        ]:
            b.cyl(x, y, 0.071, 0.377, rad, "greycourse", 24, rad * 0.913)
            b.cyl(x, y, 0.431, 0.086, rad + 0.038, "granite", 36)
        for i in range(8):
            theta = -0.27 + i * 0.413
            b.cyl(
                90.78 + 1.081 * cos(theta), 184.79 + 1.081 * sin(theta), 0.421, 0.143, 0.014, "zinc", 8
            )
        for sign in (-1, 1):
            b.beam(
                local(74.87, 172.86 + sign * 2.356),
                local(132.367, 172.86 + sign * 2.356),
                0.072,
                0.107,
                0.006,
                "stripe",
            )
            for i in range(7):
                x = 77.1 + i * 8.2
                y = 172.861 + sign * 2.17
                scatter(P, "Drain", *local(x, y), 0.073, 1, "inlet", -ANGLE)
        for x, y, d in [(38.685, 164.767, 5.235), (38.81, 184.327, 3.02)]:
            # Tree surrounds never interrupt the door to street line.
            pl = panel(x, y, 3.751, d, -13 if y < 170 else 15)
            pl = (
                pl.intersection(paving.buffer(-0.042))
                .difference(lanes.buffer(0.204))
                .difference(fac.buffer(0.647))
            )
            if pl.geom_type != "Polygon":
                pl = max([p for p in pl.geoms if p.geom_type == "Polygon"], key=lambda p: p.area)
            b.solid(pl, 0.084, 0.342, "greycourse")
            b.solid(pl.buffer(-0.15), 0.331, 0.374, "soil")
            b.solid(pl.boundary.buffer(0.123), 0.293, 0.412, "pale")
            metadata["planters"].append([x, y])
            for j in (-1, 1):
                tree(
                    x + 0.45 * j, y + j * d * 0.397, 1.202 if j == 1 else 0.993, "Camphor", 0.364, True
                )
            for j in range(24):
                p = pl.exterior.interpolate((0.39 + j) / 24, normalized=True)
                x1, y1 = p.x * 0.74 + x * 0.26, p.y * 0.74 + y * 0.26
                if pl.covers(Point(x1, y1)):
                    bushes(
                        x1,
                        y1,
                        r.uniform(0.363, 0.714),
                        "Pittosporum" if j % 4 else "Photinia",
                        0.347,
                        0.721,
                    )
        centre = box(32, 153.754, 48.274, 188.792).intersection(paving).difference(fac.buffer(0.012))
        b.solid(centre, 0.073, 0.107, "xindaPave")
        for x, y, a in [(37.343, 170.653, pi), (41.921, 181.018, 0), (37.86, 180.643, 0)]:
            scatter(P, "Seat", x, y, 0.107, 1, "bench", a)
        for x, y, n, a in [
            (42.172, 161.874, 6, 1.667),
            (38.493, 154.501, 8, 0.215),
            (43.252, 185.772, 5, 1.417),
        ]:
            for j in range(n):
                u = x + 0.74 * j * sin(a)
                v = y - 0.74 * j * cos(a)
                # Keep both axles and the kickstand completely on pavement.
                if not centre.covers(
                    LineString(
                        [(u - 0.92 * cos(a), v - 0.92 * sin(a)), (u + 0.92 * cos(a), v + 0.92 * sin(a))]
                    ).buffer(0.217)
                ):
                    continue
                if any(
                    pl.distance(Point(u, v)) < 1.0
                    for pl in [
                        panel(38.685, 164.767, 3.751, 5.235, -13),
                        panel(38.81, 184.327, 3.751, 3.02, 15),
                    ]
                ):
                    continue
                scatter(P, "Bike", u, v, 0.107, 1, "bike", a + r.uniform(-0.078, 0.071))
                metadata["cycles"].append([round(u, 3), round(v, 3)])
        # Parking-bay outlines are inside w649184337. Spaces and occupancy
        # are a visual estimate; no number plates are reproduced.
        for start, n in [(63.724, 8), (89.13, 6), (109.88, 7)]:
            for i in range(n + 1):
                x = start + i * 2.701
                b.box(x, 216.568, 0.072, 0.096, 5.248, 0.006, "stripe")
                if i == n:
                    continue
                b.box(x + 1.35, 213.944, 0.072, 2.69, 0.098, 0.006, "stripe")
                for j in (-1, 1):
                    b.box(x + 1.35 + 0.647 * j, 214.227, 0.07, 0.671, 0.192, 0.155, "cap")
                if r.random() < 0.568:
                    u = x + 1.381 + r.uniform(-0.083, 0.09)
                    v = 216.925 + r.uniform(-0.21, 0.169)
                    place(
                        kit,
                        r.choice([1, 2, 3, 4, 6, 7]),
                        *world(u, v),
                        0.074,
                        ANGLE + pi * r.randrange(2) + r.uniform(-0.037, 0.036),
                        source="OSM w649184337, capacity and cars illustrative",
                        xinren="park",
                    )
                    metadata["park"].append([round(u, 3), round(v, 3)])
        for x in (89.2, 109.912, 123.007):
            b.box(x, 223.597, 0.072, 4.001, 0.149, 0.006, "stripe")
            for k in (-1, 1):
                b.box(x + 1.718, 223.591 + k * 0.166, 0.072, 0.893, 0.135, 0.006, "stripe", -0.495 * k)
    for x, y, sz, kind in [
        (72.25, 167.036, 0.99, "Tree"),
        (78.834, 178.771, 0.716, "Camphor"),
        (83.487, 167.42, 0.834, "Camphor"),
        (95.837, 167.876, 0.862, "Tree"),
        (117.193, 177.723, 0.793, "Tree"),
        (116.407, 167.106, 0.883, "Camphor"),
        (123.173, 163.455, 1.061, "Camphor"),
        (131.572, 162.438, 1.121, "Tree"),
        (120.351, 137.754, 0.946, "Camphor"),
        (76.55, 128.836, 1.09, "Tree"),
        (82.433, 130.055, 0.986, "Camphor"),
        (66.983, 127.11, 0.91, "Ginkgo"),
        (51.781, 128.847, 0.987, "Camphor"),
        (56.374, 122.744, 1.123, "Tree"),
        (116.399, 203.727, 0.711, "Maple"),
    ]:
        tree(x, y, sz, kind)
    for x0, x1, y0, y1, n in [
        (29.36, 44.0, 120, 206, 152),
        (46.0, 111.0, 114.0, 140.0, 234),
        (111.0, 152.0, 151.0, 219.0, 164),
        (66.0, 133.0, 162.0, 190.0, 49),
    ]:
        for j in range(n):
            x = r.uniform(x0, x1)
            y = r.uniform(y0, y1)
            tree(
                x,
                y,
                r.uniform(0.748, 1.222),
                r.choice(["Camphor", "Tree", "Tree", "Camphor", "Ginkgo"]),
            )
    for x, y, z, k in metadata["trees"]:
        if z > 0.19:
            continue
        for j in range(9):
            a = tau * (j + r.random()) / 9
            d = r.uniform(0.618, 3.86)
            u, v = x + d * cos(a), y + d * sin(a)
            if not safety.intersects(Point(u, v).buffer(0.467)):
                bushes(
                    u,
                    v,
                    r.uniform(0.483, 1.09),
                    r.choice(["Laurel", "Laurel", "Azalea", "Photinia", "Pittosporum"]),
                )
    print("XINREN beds", {k: len(v) for k, v in metadata.items() if type(v) == list}, flush=True)
    kit.info["xinren_garden"] = metadata
