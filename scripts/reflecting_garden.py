"""Wending southern garden. The mapped U-shaped pool is retained below
the stone overhangs. Modelled islands, stairs and small features are local
interpretations of 0053, 0054, 0056 and 0197. No temporary character displays.
"""

from math import atan2, cos, sin, tau
from random import Random

import numpy as np
from shapely import LineString, Polygon, box, union_all
from shapely.ops import substring

WATER = "w546241384"
GRASS = "w524126180"
RIM = "w331501414"
CROSS = ("w512993527", "w512993525")
SPAN = ("w331501413", "w512993528", "w331501412", "w512993526")
GROUP = "48b · 中轴花园 | Reflecting garden"
WET = -0.281
STEPS = (178.329, 195.341, 212.376, 229.379, 246.321, 263.375)
BASIS = "OSM pool, paths and lawn. 0053 / 0054, 0056_0727, 0197-42.4. Terrace, landscaping, sprays and furniture inferred."


def arc(u, v, s, depth=1.87, half=5.39):
    """Solid between the outer straight wall and a circle segment."""
    r = (half**2 + depth**2) / (2 * depth)
    yy = np.linspace(-half, half, 49)
    d = np.sqrt(np.maximum(0, r * r - yy * yy)) - r + depth
    return Polygon([(u + s * dx, v + y) for dx, y in zip(d, yy)])


def side(v, west, outer=True):
    if west:
        return (-22.5256 if outer else -17.024) + 0.000086 * (v - 164.22)
    return (28.61386 if outer else 22.00622) + 0.000085 * (v - 164.26)


class Garden:
    def __init__(self, items):
        self.g = {f.uid: f.g for f in items if f.uid in (WATER, GRASS, RIM, *CROSS, *SPAN)}
        self.water = self.g[WATER]
        self.grass = self.g[GRASS]
        self.aprons = [f.g for f in items if f.uid in ("w546241380", "w546241382")]
        self.bands = [self.g[a] for a in CROSS]
        self.paths = union_all([self.g[k] for k in [RIM, *CROSS, *SPAN]])
        self.links = []
        for code in SPAN:
            line = self.g[code]
            clip = LineString(line.intersection(self.water).coords)
            self.links.append((code, line, clip))
        self.tread = []
        self.bowls = []
        for west in (True, False):
            s = 1 if west else -1
            x = side(216, west)
            strips = []
            colour = []
            for j, v in enumerate(STEPS):
                outer = arc(x - s * 0.036, v, s)
                colour.append(outer.buffer(-0.221, quad_segs=3))
                self.bowls.append((west, j, v, colour[-1]))
                strips.append(outer)
            xmin, xmax = sorted((x - s * 0.173, x + s * 0.291))
            straight = box(xmin, 164.223, xmax, 281.127)
            g = union_all([*strips, straight])
            self.tread.append((west, g, union_all(colour)))
        # Existing road centrelines remain in the navigation graph. The two
        # edges of the pool are laid in stone, continuous with the square.
        self.edge = union_all(
            [
                box(-34.87, 158.27, -21.9, 282.06),
                box(28.28, 159.316, 37.194, 283.781),
                box(-29.027, 280.011, 32.642, 285.571),
                box(-26.749, 154.181, 33.383, 160.071),
                box(-4.259, 126.821, 9.498, 158.516),
            ]
        )
        self.border = box(-23.3, 163.9, 29.5, 282.1)
        self.manual = box(-21.882, 161.0, 26.638, 272.933)
        self.measure = dict(
            pool=WATER,
            grass=GRASS,
            cross=CROSS,
            spans=SPAN,
            steps=STEPS,
            observed=BASIS,
            water_m2=round(self.water.area, 3),
            lawn_m2=round(self.grass.area, 3),
        )
        self.r = Random(17507)

    def pavement(self, plazas):
        plazas.append(self.edge)
        # Keep a continuous edge next to the longitudinal path.
        plazas.extend([box(-18.2, 159.676, -15.935, 271.714), box(20.942, 160.068, 22.614, 271.758)])

    def basin(self, b):
        w = self.water
        b.solid(w, -1.534, -0.816, "stone2", "riverbed")
        b.plane(w, WET, "rill")
        # Upstands and the aggregate band at the water line.
        b.solid(w.boundary.buffer(0.091, quad_segs=3), -0.894, 0.037, "greycourse", "ash")
        b.solid(w.boundary.buffer(0.099, quad_segs=3), -0.322, -0.249, "oxide")
        for west, vault, planter in self.tread:
            f = vault
            for i in range(3):
                # Each inner nosing overhangs the face below by 23 mm.
                top = 0.11 - 0.123 * i
                edge = vault.buffer(0.343 * i, quad_segs=4, join_style="mitre", mitre_limit=1.2)
                edge = edge.intersection(w.buffer(0.054))
                band = edge.difference(f.buffer(-0.011)) if i else edge.difference(planter)
                nosing = band.buffer(0.004).intersection(edge.boundary.buffer(0.057))
                b.solid(band, -0.832, top, "greycourse", "gardenCap")
                b.solid(nosing, top - 0.042, top + 0.003, "ash", "gardenCap")
                f = edge
            # Section joints on each riser and radial paving joint.
            for v in np.arange(164.482, 280.947, 0.967):
                s = 1 if west else -1
                x = side(v, west)
                for j in range(3):
                    layer = vault.buffer(0.343 * j, quad_segs=2)
                    axis = LineString([(x - s * 0.067, v), (x + s * 3.2, v)])
                    span = axis.intersection(layer)
                    if span.geom_type != "LineString" or span.is_empty:
                        continue
                    along = span.length
                    d = min(0.298, along - 0.07)
                    if d < 0.05:
                        continue
                    a = substring(span, max(0.01, along - d), along - 0.018)
                    z = 0.111 - 0.123 * j
                    b.beam(a.coords[0], a.coords[-1], z, 0.011, 0.002, "greycourse")
        for west, j, v, g in self.bowls:
            b.solid(g, -0.773, 0.119, "soil", "grass" if j % 2 else "soil")
        for west in (True, False):
            u = side(210, west, False)
            s = 1 if west else -1
            # Granite overhang. Continuous underbed below the joints.
            b.box(u - 0.586 * s, 217.547, -0.104, 1.454, 106.692, 0.186, "greycourse")
            for j in range(100):
                y = 164.254 + (j + 0.5) * 1.066
                b.box(u - 0.349 * s, y, -0.84, 0.842, 1.065, 0.916, "greycourse")
                b.box(u - 0.638 * s, y, 0.033, 1.425, 1.057, 0.072, "ash")
                b.box(u - 1.274 * s, y, -0.076, 0.159, 1.057, 0.159, "plinth")
                b.box(u + 0.042 * s, y, 0.082, 0.187, 1.057, 0.034, "gardenCap")
        # Three courses on the long north side. No cut across the ends of
        # the side rills. Bedded stone ties the two banks together.
        for j in range(3):
            x0, x1 = -22.48 + 0.339 * j, 28.574 - 0.339 * j
            y = 281.041 - 0.339 * j
            b.box((x0 + x1) / 2, y, -0.802, x1 - x0, 0.354, 0.907 - 0.122 * j, "greycourse")
            for k in range(48):
                b.box(
                    x0 + (x1 - x0) * (k + 0.5) / 48,
                    y,
                    0.069 - 0.122 * j,
                    (x1 - x0) / 48 - 0.008,
                    0.357,
                    0.043,
                    "gardenCap",
                )
        b.box(2.517, 270.988, -0.814, 41.73, 0.642, 0.915, "ash")
        b.box(2.517, 270.997, 0.07, 41.81, 0.697, 0.044, "gardenCap")
        for x in (-19.718, 25.337):
            b.box(x, 164.282, -0.623, 5.83 if x < 0 else 6.68, 0.338, 0.719, "ash")

    def crossings(self, kit):
        for uid, line, clip in self.links:
            length = clip.length
            a, c = clip.coords
            axis = atan2(c[1] - a[1], c[0] - a[0])
            with kit.mesh(GROUP, "中轴 · 过水短桥 " + uid, osm=uid, basis=BASIS) as b:
                f = b.frame(a, c)
                f.box(length * 0.5, 0, -0.107, length + 0.889, 2.17, 0.19, "greycourse")
                for s in (-1, 1):
                    f.box(length * 0.5, s * 1.048, -0.087, length + 0.836, 0.147, 0.165, "ash")
                    f.box(length * 0.5, s * 1.041, 0.077, length + 0.821, 0.142, 0.041, "gardenCap")
                    f.box(length * 0.5, s * 0.684, -0.195, length + 0.384, 0.183, 0.106, "stone2")
                n = max(5, round(length / 0.838))
                for i in range(n):
                    for j in range(3):
                        x = (length + 0.819) / n
                        f.box(
                            -0.4095 + (i + 0.5) * x,
                            (j - 1) * 0.647,
                            0.081,
                            x - 0.006,
                            0.642,
                            0.029,
                            self.r.choice(["ash", "greycourse", "greycourse", "greycourse"]),
                        )
            self.measure.setdefault("decks", []).append([uid, round(length, 3), round(axis, 5)])

    def fittings(self, b):
        """Inactive fountain heads. Individual nozzles, joint rings, and tubing."""
        r = self.r
        for west in (True, False):
            s = 1 if west else -1
            u = side(219, west, False)
            mid = u - s * (3.01 if west else 3.174)
            b.rod((mid, 164.368, -0.581), (mid, 271.056, -0.581), 0.041, "grilleIron", 8)
            for y in np.arange(167.7, 269.84, 4.31):
                if min(abs(v - y) for v in (187.115, 237.909)) < 1.91:
                    continue
                b.cyl(mid, y, -0.581, 0.492, 0.026, "grilleIron", 10)
                b.cyl(mid, y, -0.114, 0.051, 0.044, "brushed", 10, 0.031)
                b.cyl(mid, y, -0.071, 0.012, 0.018, "black", 10)
                b.cyl(mid, y, -0.318, 0.078, 0.044, "oxide", 10)
            for j in range(9):
                y = 172.9 + j * 11.36
                if min(abs(v - y) for v in (187.115, 237.909)) < 2.47:
                    continue
                # Star-shaped fixtures along the low wall. No assumption of operation.
                x = u - 1.227 * s
                b.cyl(x, y, 0.103, 0.961, 0.026, "steel", 12)
                b.cyl(x, y, 0.108, 0.116, 0.097, "steel", 12, 0.071)
                for a in np.arange(0, tau - 0.01, tau / 24):
                    dy, dz = cos(a) * 0.499, sin(a) * 0.503
                    b.rod(
                        (x, y, 0.996),
                        (x + r.uniform(-0.039, 0.028), y + dy, 0.996 + dz),
                        0.0071,
                        "zinc",
                        5,
                    )
                    b.cyl(x, y + dy, 0.982 + dz, 0.029, 0.013, "enamel", 6)
                b.rod((x - 0.055, y, 0.996), (x + 0.055, y, 0.996), 0.058, "railgrey", 12)

    def add(self, kit):
        from boxwood import letters, plant

        with kit.mesh(GROUP, "中轴 · 台池、弧岸与漆缝", osm=WATER, basis=BASIS) as b:
            self.basin(b)
        with kit.mesh(GROUP, "中轴 · 侧渠喷口与星芒灯架", basis=BASIS) as b:
            self.fittings(b)
        self.crossings(kit)
        plant(self, kit)
        letters(kit)
        self.measure["paths"] = {k: list(self.g[k].coords) for k in (RIM, *CROSS, *SPAN)}
        self.measure["passages"] = {k: list(v.coords) for k, _, v in self.links}
        kit.info["reflecting_garden"] = self.measure
        print("GARDEN", self.measure, flush=True)
