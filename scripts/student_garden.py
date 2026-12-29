"""Decorative stone, margins and cycles in 0214. No person, personal data,
photographic texture, or asserted reading for the indistinct red marks."""

from math import cos, radians, sin
from random import Random

from shapely import Polygon, box
from student import BASIS, GROUP, OWNER, TAGS
from student_lawn import local
from traffic import place


def stone(kit):
    angle = 0.398
    p = 206.797, 521.095

    def pos(x, y, z):
        return p[0] + x * cos(angle) - y * sin(angle), p[1] + x * sin(angle) + y * cos(angle), z

    def front(x, z):
        return -0.636 + 0.035 * x * x + 0.032 * sin(x * 3.6 + z * 1.603)

    outline = [
        (-1.873, 0.238),
        (-1.795, 0.94),
        (-1.418, 1.169),
        (-1.035, 1.556),
        (-0.619, 1.674),
        (-0.503, 1.809),
        (0.121, 1.897),
        (0.742, 1.752),
        (1.419, 1.431),
        (1.833, 1.061),
        (1.876, 0.514),
        (1.834, 0.195),
    ]
    with kit.mesh(
        GROUP, "学活 · 西侧题名石", reading="Red marks in 0214, ambiguous wording", **TAGS
    ) as b:
        # Triangulate the boulder skin with irregular four-centimetre relief.
        g = Polygon(outline)
        for x in range(-19, 19):
            for z in range(1, 19):
                part = box(x * 0.1, z * 0.1, (x + 1) * 0.1, (z + 1) * 0.1).intersection(g)
                if part.area < 0.000001:
                    continue
                pts = [pos(u, front(u, v), v) for u, v in list(part.exterior.coords)[:-1]]
                if not part.exterior.is_ccw:
                    pts.reverse()
                for k in range(1, len(pts) - 1):
                    b.poly([pts[0], pts[k], pts[k + 1]], "veinrock")
        last = [pos(x, front(x, z), z) for x, z in outline]
        # Subdivide the visible rim to match the sampled front.
        line = []
        for (x, y), (u, v) in zip(outline, outline[1:] + outline[:1]):
            div = {0}
            for start, end in [(x, u), (y, v)]:
                if start != end:
                    div.update(
                        [
                            (k * 0.1 - start) / (end - start)
                            for k in range(-19, 20)
                            if 0 < (k * 0.1 - start) / (end - start) < 1
                        ]
                    )
            line.extend([(x + (u - x) * i, y + (v - y) * i) for i in sorted(div)])
        last = [pos(x, front(x, z), z) for x, z in line]
        for width, y, scale in [
            (1.029, -0.273, 1.042),
            (0.901, 0.425, 0.925),
            (0.619, 0.757, 0.853),
            (0.298, 0.866, 0.707),
        ]:
            edge = [
                pos(x * width, y + 0.021 * sin(z * 7 + x), 0.213 + (z - 0.213) * scale) for x, z in line
            ]
            for n in range(len(last)):
                b.poly([last[n - 1], last[n], edge[n], edge[n - 1]], "veinrock")
            last = edge
        for i in range(len(last)):
            b.poly([last[i - 1], last[i], pos(0.055, 0.927, 0.722)], "veinrock")
        # Only isolated red fragments can be distinguished. Store separate geometry
        # for future replacement once an unambiguous photograph is available.
    with kit.mesh(GROUP, "学活 · 石面可见红痕", reading="incomplete / 0214 0326 and 0430", **TAGS) as b:
        groups = [
            [
                [(-0.101, 0.159), (-0.009, 0.194), (0.062, 0.157)],
                [(-0.115, 0.071), (0.096, 0.138), (0.028, 0.049), (-0.019, -0.011)],
                [(-0.031, 0.066), (0.069, -0.082), (0.116, -0.101)],
                [(-0.155, -0.103), (0.185, -0.106)],
            ],
            [
                [(0.047, 0.165), (-0.026, 0.063), (-0.094, -0.013), (0.094, 0.026)],
                [(-0.048, 0.063), (-0.015, -0.103), (0.012, -0.064)],
                [(-0.121, -0.081), (0.118, -0.041)],
                [(0.019, 0.027), (0.171, -0.082)],
            ],
            [
                [(0.027, 0.121), (-0.037, -0.003), (-0.088, -0.069)],
                [(-0.145, 0.052), (0.122, 0.054)],
                [(0.023, 0.069), (0.036, -0.011), (0.161, -0.093)],
                [(-0.048, -0.096), (0.121, -0.069)],
            ],
            [
                [(-0.079, 0.212), (0.07, 0.167), (0.076, 0.101), (-0.124, 0.056), (0.114, 0.021)],
                [(-0.072, 0.05), (-0.126, -0.157), (0.038, -0.168), (0.111, -0.13)],
                [(0.019, 0.079), (-0.035, -0.106), (0.065, -0.116), (0.112, -0.155)],
                [(0.015, 0.173), (-0.074, 0.003), (0.085, -0.06)],
            ],
        ]
        for k, paths in enumerate(groups):
            x0 = [-0.625, -0.151, 0.342, 0.816][k]
            z0 = [1.116, 1.019, 1.004, 0.956][k]
            for path in paths:
                pts = [pos(x + x0, front(x + x0, z + z0) - 0.006, z + z0) for x, z in path]
                for a, c in zip(pts, pts[1:]):
                    b.rod(a, c, 0.024, "stoneink", 6, 0.012)
        b.box(*pos(-1.124, front(-1.124, 0.956) - 0.012, 0.837), 0.131, 0.025, 0.137, "stoneink", angle)


def porch(kit):
    stone(kit)
    new = kit.info.get("edition", 0) >= 37
    r = Random(304)
    with kit.mesh(GROUP, "学活 · 入口绿化与矮墙", **TAGS) as b:
        g = Polygon(
            [
                (199.617, 520.149),
                (202.175, 517.062),
                (214.771, 523.197),
                (213.356, 529.639),
                (201.114, 522.117),
            ]
        )
        b.solid(g, 0.053, 0.343, "greycourse", "turf")
        b.solid(g.boundary.buffer(0.076), 0.076, 0.369, "oldWhite")
        # Entry verge comes to a point at the outer tower.
        h = Polygon([(216.886, 524.981), (220.613, 523.017), (220.268, 529.064), (219.823, 529.713)])
        b.solid(h, 0.072, 0.309, "ash", "soil")
        for a in range(7):
            u = 219.712 + 0.214 * r.random()
            kit.instance(
                "53 · 灌木 | Understorey",
                "Laurel",
                (u, 524.247 + a * 0.707, 0.276),
                1.177,
                a * 0.347,
                basis=BASIS,
            )
        for x, y, z in [(202.628, 519.421, 0.806), (210.315, 523.18, 0.834), (211.757, 524.107, 0.894)]:
            kit.instance(
                "53 · 灌木 | Understorey",
                "Box",
                (x, y, 0.329),
                (1.113, 1.249, z),
                r.random() * 3.1,
                basis=BASIS,
            )
        for i in range(8):
            if new:
                p = 194.865 + i * 0.507, 494.933 + i * 1.821
            else:
                p = 197.014 + i * 0.274, 498.356 + i * 1.873
            b.cyl(*p, 0.077, 0.57, 0.362, "rosegranite", 10, 0.473)
            b.cyl(*p, 0.626, 0.056, 0.496, "greycourse", 12)
            b.cyl(*p, 0.673, 0.039, 0.424, "soil", 12)
            kit.instance(
                "53 · 灌木 | Understorey", "Photinia", (*p, 0.709), 1.189, i * 0.547, basis=BASIS
            )
        for x, y in [(192.45, 487.679), (196.535, 490.879), (191.96, 495.848), (193.401, 500.933)]:
            b.box(x, y, 0.077, 6.26, 1.466, 0.311, "ash", -0.055)
            b.box(x, y, 0.38, 6.121, 1.345, 0.023, "soil", -0.055)
            for j in range(9):
                kit.instance(
                    "53 · 灌木 | Understorey",
                    "Laurel",
                    (x + (j - 4) * 0.624, y - (j - 4) * 0.036, 0.382),
                    r.uniform(0.87, 1.124),
                    j * 0.733,
                    basis=BASIS,
                )
        for i in range(5):
            xy = local(32.88, 44 + i * 2.913)
            kit.instance(
                "42 · 道路设施 | Street", "Seat", (*xy, 0.099), 1, -radians(44 + i * 2.913), basis=BASIS
            )
        for j in range(7):
            for x, y, a in [
                (213.061 + j * 0.778, 523.658 + j * 0.363, -0.984),
                (251.05 + j * 0.636, 521.649 - j * 0.334, -0.49)
                if new
                else (248.02 + j * 0.704, 519.605 - j * 0.403, 1.104),
            ]:
                if x < 217 and x > 214.284:
                    continue
                kit.instance(
                    "61 · 路上 | Travel",
                    "City cycle " + str(j % 6),
                    (x, y, 0.099),
                    0.979,
                    a + r.uniform(-0.04, 0.04),
                    basis=BASIS,
                )
        for i in range(3):
            x, y = 202.257 + i * 3.218, 515.09 + i * 1.349
            b.box(x, y, 0.097, 2.362, 4.87, 0.003, "riser", 0.391)
            if i != 1:
                place(kit, 2 if i == 0 else 3, x, y, 0.101, 0.371, source=BASIS, forecourt=OWNER)
