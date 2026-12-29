"""OSM streets, park and river context, low detail out to the horizon.

Outside campus only. The separate estimated mass collection is generated from
the checked published-height comparison ledger. No fixture is camera dependent.
"""

import csv
import json
from math import hypot, radians, tau
from random import Random

import numpy as np
import shapely as shp
from botany import TREES
from mesh import rings, segments
from outer_layers import LIMIT, PLAN, PREVIOUS, STUDY, half_width, layers
from outer_trees import masters
from shapely import Point, box
from shapely.affinity import rotate
from skyline import GLASS, PANEL, span

GROUP = "12 · 外围地表 | District"
MASS = "13 · 远景估计 | Proxy volumes"


def read_rows():
    with PLAN.open() as fp:
        rows = list(csv.DictReader(fp))
    assert len(rows) == json.loads(STUDY.read_text())["retained"]
    for r in rows:
        x, y, w, d, a, h = [
            int(r[k]) for k in ("x_m", "y_m", "width_m", "depth_m", "yaw_deg", "height_m")
        ]
        shape = rotate(box(x - w / 2, y - d / 2, x + w / 2, y + d / 2), a, origin=(x, y))
        yield shape, r, h


def compact(items):
    # Reserve a quantised, two-centimetre plan only for landscape unions.
    return shp.set_precision(shp.union_all(items, grid_size=0.02), 0.02)


class District:
    def __init__(self, items):
        self.features = list(layers())
        self.core = next(f.g for f in items if f.uid == "r9347156")
        self.zone = LIMIT.difference(self.core.buffer(7))
        self.additions = list(read_rows())
        self.solid = [g for g, r, h in self.additions] + [
            f.g
            for f in self.features
            if f["building"] and f["building"] != "train_station" and f.g.area > 5
        ]
        self.water = []
        self.parks = []
        self.developed = []
        self.streets = []
        self.bridges = []
        self.elevated = []
        for f in self.features:
            if f["building"]:
                continue
            if f["highway"] and f.g.geom_type == "LineString" and (radius := half_width(f)) > 0:
                self.streets.append((f.g, radius))
                if f.name == "德胜快速路" and f["highway"] == "trunk":
                    self.elevated.append(f.g)
                if f["bridge"] in ("yes", "viaduct"):
                    self.bridges.append(f.g.buffer(radius + 0.48, quad_segs=3))
            elif f.g.area > 10:
                if f["water"] or f["natural"] == "water":
                    self.water.append(f.g)
                elif f["landuse"] in ("residential", "commercial", "retail", "industrial"):
                    self.developed.append(f.g)
                elif (
                    f["natural"] == "wood"
                    or f["landuse"] in ("grass", "forest")
                    or f["leisure"] in ("park", "garden")
                ):
                    self.parks.append(f.g)
        # Only extend hydrology outside the original study window. All near banks
        # and the original shoreline components are unchanged.
        self.extend = LIMIT.difference(PREVIOUS)
        self.wet = compact(self.water).intersection(self.extend)
        self.bridge = compact(self.bridges)
        # Raster and vector supplements never supersede an actual lake.
        assert all(not g.intersects(self.core.buffer(85)) for g, r, h in self.additions)
        self.built = compact(self.developed).intersection(self.zone)
        self.park = compact(self.parks).intersection(self.zone)
        self.street_shapes = [g.buffer(radius, quad_segs=2) for g, radius in self.streets]
        self.tarmac = compact([g for g in self.street_shapes if not PREVIOUS.covers(g)]).intersection(
            self.extend
        )
        self.tarmac = self.tarmac.difference(self.wet.difference(self.bridge))
        print("EXTENT", len(self.streets), len(self.additions), len(self.elevated), flush=True)

    def proxies(self, kit):
        for g, r, h in self.additions:
            rand = Random(int(r["row"]))
            n = max(1, int(round(h / 3.29)))
            glass = rand.choice(GLASS)
            panel = rand.choice(PANEL)
            with kit.mesh(
                MASS,
                "估计 · " + r["row"],
                tier="off-campus approximation",
                source="Che 2020 v3 2434 / rounded envelope",
                support=r["support"],
                grid_index=int(r["row"]),
                base_height=h,
            ) as b:
                b.solid(g, -0.14, h, panel, "roof", bottom=False)
                for ring in rings(g):
                    for p, q in segments(ring.coords):
                        L = hypot(q[0] - p[0], q[1] - p[1])
                        wall = b.frame(p, q)
                        for j in range(n):
                            z = (j + 0.277) * h / n
                            span(b, p, q, L, z, h / n * 0.553, glass, (min(1.163, L * 0.117), 0.11))
                        for j in range(1, int(L / 5)):
                            wall.box(j * L / int(L / 5), 0.083, 0, 0.93, 0.163, h, panel)
                        wall.box(L / 2, 0.02, h - 0.162, L, 0.283, 0.34, "stoneCity")
                if n >= 6:
                    c = g.centroid
                    b.box(c.x, c.y, h, 4.12, 3.36, 2.457, "ashCity", radians(int(r["yaw_deg"])))

    def desheng(self, kit):
        # Visible elevated profile in 0203. Continuous paired centre-lines,
        # assumed deck height, span length, furniture and section.
        with kit.mesh(GROUP, "德胜快速路 · 高架示意", basis="OSM + 0203 / inferred spans") as b:
            for g in self.elevated:
                pieces = shp.get_parts(g.intersection(LIMIT))
                for line in pieces:
                    if line.length < 2.7:
                        continue
                    for p, q in segments(line.coords):
                        dx, dy = q[0] - p[0], q[1] - p[1]
                        length = hypot(dx, dy)
                        if length < 0.01:
                            continue

                        def at(p, k):
                            return p[0] - k * dy / length, p[1] + k * dx / length

                        b.beam(p, q, 8.87, 11.56, 1.15, "concrete")
                        b.beam(p, q, 9.998, 11.59, 0.185, "road")
                        for s in [-1, 1]:
                            b.beam(at(p, 5.66 * s), at(q, 5.66 * s), 10.16, 0.331, 0.72, "cap")
                            b.beam(at(p, 5.12 * s), at(q, 5.12 * s), 10.181, 0.14, 0.008, "stripe")
                    for d in np.arange(13, line.length - 1.18, 31.33):
                        p = line.interpolate(d)
                        a = line.interpolate(d - 1)
                        q = line.interpolate(d + 1)
                        dx, dy = q.x - a.x, q.y - a.y
                        b.cyl(p.x, p.y, -0.31, 9.188, 1.068, "concrete", 9, 0.811)
                        b.beam(
                            (p.x - dy * 2, p.y + dx * 2),
                            (p.x + dy * 2, p.y - dx * 2),
                            8.18,
                            1.92,
                            0.702,
                            "concrete",
                        )
                        norm = 5.66 / hypot(dx, dy)
                        x, y = p.x + dy * norm, p.y - dx * norm
                        b.cyl(x, y, 10.164, 7.45, 0.096, "steel", 6, 0.045)
                        b.rod((x, y, 17.4), (x - dy, y + dx, 17.69), 0.052, "steel", 5)
                        b.box(x - dy, y + dx, 17.63, 0.611, 0.323, 0.096, "lamp")

    def build(self, kit, water):
        self.proxies(kit)
        self.desheng(kit)
        masters(kit)
        forms = compact(self.solid)
        extra = self.tarmac.difference(forms)
        # No road intersections or campus walk surfaces are inferred from a raster.
        edge = (
            self.built.difference(self.park).difference(water).difference(forms).difference(self.tarmac)
        )
        with kit.mesh(GROUP, "外围道路及水系衔接", basis="OSM, inferred section") as b:
            b.solid(extra, -0.066, 0.069, "road", bottom=False)
            b.solid(
                self.bridge.intersection(self.wet).intersection(self.tarmac.buffer(0.02)),
                -0.113,
                0.058,
                "concrete",
                bottom=False,
            )
        for idx, mask in enumerate([box(-4000, -3100, 0, 4500), box(0, -3100, 4350, 4500)]):
            with kit.mesh(
                GROUP, "周边用地 · " + str(idx), basis="OSM land use, inferred materials"
            ) as b:
                b.plane(edge.intersection(mask).simplify(0.227), 0.016, "forestone")
                b.plane(self.park.difference(water).intersection(mask).simplify(0.196), 0.013, "turf")
                apron = compact(
                    [g.buffer(4.82, quad_segs=2) for g in self.solid if g.intersects(mask)]
                ).difference(forms)
                b.plane(
                    apron.intersection(mask).intersection(self.zone).difference(water).simplify(0.224),
                    0.029,
                    "darkpave",
                )
        rand = Random(733425)
        u = rand.uniform
        # Enforce setbacks via the original individual surfaces. Avoid a
        # campus-wide union of buffers at every tree sample.
        # The primary surface uses more than the centreline widths, including
        # forecourts, pavement, private crossings and curbs. Preserve clearance
        # to both dated hydrography masks at their common edges.
        near = getattr(kit, "district_exclusion", [])
        tree = shp.STRtree(self.solid + self.street_shapes + [water, self.core] + near)
        growth = {}
        placed = 0
        extra_shapes = shp.STRtree([g for g, r, h in self.additions])
        retained = []
        for row in kit.info["instances"]:
            label = row[1]
            x, y, z = row[2]
            if label.startswith("Tree ") and row[5].get("basis") == "inferred":
                if len(extra_shapes.query(Point(x, y), predicate="dwithin", distance=2.73)):
                    continue
                growth.setdefault((int(x // 7), int(y // 7)), []).append((x, y))
            retained.append(row)
        kit.info["instances"] = retained
        shp.prepare(self.built)
        shp.prepare(self.park)
        shp.prepare(self.zone)

        margin = self.core.buffer(180) if kit.info["edition"] >= 31 else None
        if margin is not None:
            shp.prepare(margin)

        def plant(x, y, s, park=False):
            nonlocal placed
            if not shp.intersects_xy(self.zone, x, y):
                return
            if (x / 3597) ** 2 + ((y - 501) / 3029) ** 2 > 1.13:
                return
            i, j = int(x // 7), int(y // 7)
            for a in range(i - 1, i + 2):
                for b in range(j - 1, j + 2):
                    if any((x - u) ** 2 + (y - v) ** 2 < 5.28**2 for u, v in growth.get((a, b), [])):
                        return
            pt = Point(x, y)
            if len(tree.query(pt, predicate="dwithin", distance=1.83 if near else 1.8)):
                return
            growth.setdefault((i, j), []).append((x, y))
            z = 0.014 if park else 0.016 if shp.intersects_xy(self.built, x, y) else 0.003
            if kit.info["edition"] >= 33:
                from nursery import ground_seed

                rng = ground_seed("regional", x, y)
            else:
                rng = rand
            shape = rng.uniform
            form = rng.choices(range(7), [5, 5, 3, 4, 3, 2, 1])[0]
            close = margin is not None and shp.intersects_xy(margin, x, y)
            if close:
                s = min(s, 1.079) * 0.868
            kit.instance(
                TREES,
                f"Tree {form % 4}" if close else f"Tree line {form}",
                (x, y, z),
                [s, s * shape(0.853, 1.168), s * shape(0.893, 1.167)],
                shape(0, tau),
                basis="regional inferred",
            )
            placed += 1

        for g, w in self.streets:
            if w < 3.5 or g.length < 24:
                continue
            spacing = 11.53 if g.distance(self.core) < 453 else 17.6
            for d in np.arange(3.74, g.length - 1, spacing):
                p, q = g.interpolate(d), g.interpolate(d + 1)
                for side in (-1, 1):
                    if rand.random() < 0.272:
                        continue
                    n = side * (w + u(2.448, 5.121))
                    plant(p.x - n * (q.y - p.y), p.y + n * (q.x - p.x), u(0.764, 1.495))
        for g in self.parks:
            a, b, c, d = g.bounds
            count = min(255, int(g.area / 92))
            for j in range(count):
                x, y = u(a, c), u(b, d)
                if shp.intersects_xy(g, x, y):
                    plant(x, y, u(0.848, 1.69), True)
        print("REGIONAL TREES", placed, flush=True)
