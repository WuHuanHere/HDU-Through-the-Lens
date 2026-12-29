"""Lan Ting. The hill's existence is documented, its profile is an explicit estimate.

Use the shelter centroid as the only plan anchor. Keep the datum at the edge,
use the same surface for paving, planting, lights, and furniture. All relative.
"""

from math import cos, hypot, sin, tau
from random import Random

import numpy as np
import shapely as sg
from mesh import polygons, segments
from shapely.geometry import Point, box

GROUP = "23 · 兰亭春晓 | Orchid pavilion"
RISE = 4.32
BASIS = "HDU 十景 and 16 · inferred shape, no DTM or architectural drawings"


class Hill:
    def __init__(self, items):
        self.anchor = next(f for f in items if f.uid == "w649459022")
        self.x, self.y = self.anchor.xy
        self.region = box(self.x - 48, self.y - 39, self.x + 48, self.y + 39)
        self.steps = 0

    def at(self, x, y):
        dx, dy = x - self.x, y - self.y
        r = hypot(dx / (45 if dx > 0 else 42), dy / (35 if dy > 0 else 37))
        if r >= 1:
            return 0.0
        t = max(0, (r - 0.187) / 0.813)
        fall = t * t * (3 - 2 * t)
        return RISE * (1 - fall) + fall * (1 - fall) * (
            0.63 * sin(dx * 0.185) + 0.67 * cos(0.25 * dy + 0.07 * dx)
        )

    def ground(self, kit, water, asphalt, paving, solids):
        """Clip the actual path against cells. Disabled outside the local hillslope."""
        assert (
            water.distance(Point(self.x, self.y)) > 49 and asphalt.distance(Point(self.x, self.y)) > 48
        )
        paths = paving.intersection(self.region)
        cells = [
            box(self.x - 48 + i, self.y - 39 + j, self.x - 47 + i, self.y - 38 + j)
            for i in range(96)
            for j in range(78)
        ]
        with kit.mesh(
            GROUP, "逸凡坡 · 兰亭台地", basis=BASIS, anchor=self.anchor.uid, relative_rise=RISE
        ) as b:
            for c in cells:
                a, d, e, f = c.bounds
                corners = [(x, y, self.at(x, y)) for x, y in [(a, d), (e, d), (e, f), (a, f)]]
                b.poly([corners[0], corners[1], corners[2]], "grass")
                b.poly([corners[0], corners[2], corners[3]], "grass")
        with kit.mesh(GROUP, "兰亭 · 随坡石径", basis=BASIS) as b:
            for cell in sg.intersection(cells, paths):
                if not cell.is_empty:
                    b.plane(cell, 0.099, "path")
            for p in polygons(paths):
                for a, c in segments(p.exterior.segmentize(0.69).coords):
                    b.poly([(*a, -0.074), (*c, -0.074), (*c, 0.099), (*a, 0.099)], "cap")
            b.v = [(x, y, z + self.at(x, y)) for x, y, z in b.v]

    def scatter(self, kit, clear):
        from botany import BEDS, TREES

        r = Random(3496)
        trees = [
            p[:2]
            for group, name, p, *_ in kit.info["instances"]
            if group == TREES and self.at(*p[:2]) > 0
        ]
        shrubs = []
        for i in range(1350):
            x, y = self.x + r.uniform(-43, 43), self.y + r.uniform(-35, 35)
            if sg.intersects_xy(clear, x, y) or self.at(x, y) < 0.025:
                continue
            if min((hypot(x - u, y - v) for u, v in trees), default=10) < 0.71:
                continue
            if (
                i < 180
                and min((hypot(x - u, y - v) for u, v in trees), default=10) > 5.21
                and hypot(x - self.x, y - self.y) > 10
            ):
                size = r.uniform(0.63, 1.12)
                kit.instance(
                    TREES,
                    "Tree " + str(r.randrange(4)),
                    (x, y, 0),
                    (size, size, size * r.uniform(0.89, 1.16)),
                    r.random() * tau,
                    basis=BASIS,
                )
                trees.append((x, y))
            elif min((hypot(x - u, y - v) for u, v in shrubs), default=10) > 1.96 and i < 790:
                name = r.choices(["Laurel", "Photinia", "Azalea"], weights=[6, 3, 2])[0]
                s = r.uniform(0.76, 1.89)
                kit.instance(
                    BEDS,
                    name,
                    (x, y, 0),
                    (s, s, s * r.uniform(0.69, 1.21)),
                    r.random() * tau,
                    basis=BASIS,
                )
                shrubs.append((x, y))
            else:
                kit.instance("54 · 草丛", "Verge", (x, y, 0), r.uniform(0.52, 1.32), r.random() * tau)
        for row in kit.info["instances"]:
            x, y, z = row[2]
            dz = self.at(x, y)
            if dz:
                assert (
                    row[1]
                    in ["Twin light", "Seat", "Verge", "Wayfinder", "Laurel", "Photinia", "Azalea"]
                    or row[0] == TREES
                ), row
                row[2] = (x, y, z + dz - (0.085 if row[0] in (TREES, BEDS) else 0))
        for point in kit.info["lights"]:
            point[2] += self.at(*point[:2])


def pavilion(kit, f, t):
    """Single apex, bracketed eaves, rising hips and tile courses. Open E/W approaches."""
    cx, cy = f.xy
    with kit.mesh(GROUP, "兰亭 · 石基与坐凳", **t, basis=BASIS) as b:
        b.solid(f.g, RISE - 0.028, RISE + 0.257, "plinth", "forestone")
        for i in (-1, 1):
            b.box(cx + 3.695 * i, cy, RISE + 0.09, 0.422, 2.31, 0.09, "steps")
        for side in (-1, 1):
            y = cy + side * 2.235
            for x in (-1.31, 1.31):
                b.box(cx + x, y, RISE + 0.624, 2.45, 0.421, 0.102, "timber")
                b.box(cx + x, y + side * 0.202, RISE + 1.153, 2.48, 0.108, 0.094, "timber")
                for i in (-1, 1):
                    b.box(cx + x + i * 0.83, y, RISE + 0.253, 0.12, 0.198, 0.414, "timber")
                for i in range(11):
                    b.box(
                        cx + x + (i - 5) * 0.205,
                        y + side * 0.198,
                        RISE + 0.709,
                        0.049,
                        0.067,
                        0.45,
                        "timber",
                    )

    def points(k, rx, ry):
        a = tau * (k + 0.5) / 8
        return cx + cos(a) * rx, cy + sin(a) * ry

    def v(i, u, r):
        a, b = points(i, 4.554, 3.642)
        c, d = points(i + 1, 4.554, 3.642)
        z = RISE + 3.499 + 1.869 * (1 - r) ** 1.92 + 0.515 * r**3 * (2 * u - 1) ** 4
        return (
            cx + ((a - cx) * (1 - u) + (c - cx) * u) * r,
            cy + ((b - cy) * (1 - u) + (d - cy) * u) * r,
            z,
        )

    with kit.mesh(GROUP, "兰亭 · 木构及斗拱", basis=BASIS) as b:
        for i in range(8):
            x, y = points(i, 3.17, 2.53)
            q = points(i + 1, 3.17, 2.53)
            z = RISE + 0.257
            for dz, h, r, m in [
                (0, 0.107, 0.242, "plinth"),
                (0.1, 0.133, 0.194, "granite"),
                (0.21, 2.961, 0.144, "lacquer"),
                (2.976, 0.194, 0.167, "timber"),
            ]:
                b.cyl(x, y, z + dz, h, r, m, 18)
            b.beam((x, y), q, z + 2.79, 0.195, 0.319, "lacquer")
            for k in range(3):
                theta = tau * (i + 0.5) / 8
                b.box(
                    x,
                    y,
                    z + 2.718 + k * 0.147,
                    0.61 + k * 0.34,
                    0.222,
                    0.154,
                    "timber",
                    theta if k % 2 == 0 else theta + tau / 4,
                )
            b.rod((x, y, z + 2.841), v(i, 0, 0.994), 0.128, "lacquer", 10)
            for j in range(11):
                path = []
                for r in np.linspace(0.04, 1, 10):
                    a, d, h = v(i, j / 11, r)
                    path.append((a, d, h - 0.083))
                b.wire(path, 0.054, "timber", 6)
    with kit.mesh(GROUP, "兰亭 · 攒尖屋面与翘角", basis=BASIS) as b:
        for i in range(8):
            for j in range(18):
                u, w = j / 18, (j + 1) / 18
                for k in range(10):
                    a, d = 0.025 + k * 0.0975, 0.025 + (k + 1) * 0.0975
                    b.poly(
                        [v(i, u, a), v(i, u, d), v(i, w, d), v(i, w, a)],
                        "slate" if (i + j) % 4 else "zinc",
                    )
                    b.rod(
                        v(i, u, a),
                        v(i, u, d),
                        0.078 if j == 0 else (0.018 + 0.022 * d),
                        "glazedtile" if j else "slate",
                        7,
                    )
                b.rod(v(i, u, 1), v(i, w, 1), 0.069, "lacquer", 8)
            x, y, z = v(i, 0, 1)
            b.rod(
                (x, y, z),
                (x + (x - cx) * 0.062, y + (y - cy) * 0.062, z + 0.375),
                0.104,
                "slate",
                12,
                0.021,
            )
        for dz, h, r, s in [
            (5.23, 0.129, 0.31, 0.31),
            (5.359, 0.226, 0.221, 0.099),
            (5.584, 0.15, 0.159, 0.202),
            (5.734, 0.224, 0.202, 0.011),
        ]:
            b.cyl(cx, cy, RISE + dz, h, r, "glazedtile", 24, s)


def stations(hill, items):
    result = {}
    for f in items:
        if f["highway"] not in ("path", "footway") or f.g.geom_type != "LineString":
            continue
        if not f.g.intersects(hill.region):
            continue
        rows = []
        for p in f.g.segmentize(0.284).coords:
            if hill.at(*p) < 0.002 or hill.anchor.g.distance(sg.Point(p)) < 0.11:
                continue
            rows.append([*p, hill.at(*p)])
        if rows:
            result[f.uid] = rows
    return result


if __name__ == "__main__":
    import json
    from pathlib import Path

    from site_data import read

    items = list(read())
    Path("scratch").mkdir(exist_ok=True)
    Path("scratch/hill17.json").write_text(json.dumps(stations(Hill(items), items)))
