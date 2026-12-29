"""Student Activity Centre. Fan in plan, open west arcade, split staircase and
two exposed side entries. 0214 supplies the swept face. 0207 shows the tall
circular roof, clerestory and side bays. Back-of-house positions are inferred.
"""

from dataclasses import replace
from math import atan2, cos, pi, sin
from random import Random

import numpy as np
from academic_parts import (
    DARK,
    WHITE,
    chiller,
    cornice,
    gutter,
    ladder,
    vent,
    window,
)
from mesh import Side, segments
from shapely import Point, Polygon, box
from student_lawn import arc, polar, ring

OWNER = "w502268395"
GROUP = "30c · 学活 | Student Centre"
BASIS = "OSM w502268395 / 0214 / 0207 / HDU 2021 25-27. Rear rooms and services inferred."
TAGS = dict(host=OWNER, basis=BASIS)
RED = "redBlocks"
CENTRE = (233.236, 491.334)
RW = 45.246
WEST = -47.38
EAST = 63.43
NORTH = (203.35727, 590.27519)
L, R = -17.38, 16.38
EAVE = 15.014
STAGE = 3.016
DECK = 14.066
EDGE = (215.756, 498.173)
WR = 28.034


def mainarc(t, r=RW):
    return polar(CENTRE, r, t)


def facade(a, b, r=RW, n=None):
    return arc(CENTRE, r, a, b, n)


def strip(a, b, r=RW, d=0.41):
    return ring(CENTRE, r, r + d, a, b)


def roofline(g):
    # Close the roof independently of the deep ground-level entrance. Keep
    # surveyed map ends on the north and east. The far right screen stands clear.
    pts = list(g.exterior.coords)
    assert abs(pts[0][0] - 199.944) < 0.02 and abs(pts[6][0] - 273.694) < 0.02
    contour = facade(WEST, 29.93)
    contour[0] = pts[0]
    upper = Polygon([*contour, (263.611, 535.442), (275.335, 528.761), pts[7], *pts[8:-1]])
    assert upper.is_valid and upper.area > 4700
    return upper


def tag(f, t):
    g = roofline(f.g)
    t.update(
        height_m=EAVE,
        storeys=3,
        height_basis="Three front storeys, 0214. Central pylon about 21.4 m. Rear gallery four levels and curved theatre roof height estimated.",
        reference="0214 orbit / 0207 overhead / guide21 25 26 27",
        status="保留北、东转角。弧墙、独立景墙、门塔、坡道和草阶来自相对影像。背侧、设备和屋顶高度待核。",
        area_removed_m2=round(f.g.area - g.area, 3),
        correction="Recess and eastern open passage. Count primary roof projection separately from freestanding curved screens, stairs, gate and ramps.",
    )
    return replace(f, g=g)


def aperture(kit):
    """The opening in the eastern wall is open air. Continuity across the ramp."""
    with kit.mesh(GROUP, "学活 · 东侧景墙与透空窗", **TAGS) as b:
        wall = strip(29.667, EAST, RW, 0.691)
        opening = strip(51.168, 56.321, RW - 0.883, 2.021)
        b.solid(wall, -0.105, 3.926, RED)
        b.solid(wall.difference(opening), 3.924, 11.217, RED)
        b.solid(wall, 11.215, EAVE - 0.148, RED)
        b.solid(strip(29.713, EAST, RW - 0.055, 0.793), 12.991, 13.826, WHITE)
        b.solid(strip(29.672, EAST, RW - 0.112, 0.903), EAVE - 0.164, EAVE - 0.001, "parapet", RED)
        b.solid(strip(51.123, 56.369, RW - 0.091, 0.812), 3.896, 3.958, "oldWhite")
        for a in [51.211, 56.281]:
            for r in [RW - 0.002, RW + 0.69]:
                b.cyl(*mainarc(a, r), 3.943, 7.282, 0.024, "silver", 7)
        for r in [RW + 0.641]:
            for a in np.linspace(32.12, 61.12, 5):
                if 51 < a < 57:
                    continue
                b.cyl(*mainarc(a, r), 0.183, EAVE - 0.231, 0.163, "parapet", 9)
    with kit.mesh(GROUP, "学活 · 西侧三跨门廊", **TAGS) as b:
        # West gate has two tall piers, an open middle bay for vehicles and
        # a lower pedestrian tie on each side.
        def line(x, y, r, d):
            return ring(EDGE, r, r + d, x, y)

        start, end = -88.441, -31.481
        b.solid(line(start, end, WR, 0.861), 8.327, 9.607, RED)
        b.solid(line(-79.561, end, WR - 0.014, 0.887), 7.613, 8.331, WHITE)
        b.solid(line(start, end, WR - 0.029, 0.927), 9.594, 9.684, RED, "alloy")
        b.solid(line(start, -79.487, WR - 0.005, 0.895), -0.109, 8.338, RED)
        for a in [-64.67, -42.391]:
            s = b.frame(polar(EDGE, WR, a - 2.341), polar(EDGE, WR, a + 2.341))
            s.box(s.length * 0.5, -0.632, -0.137, 1.635, 1.37, 7.822, WHITE)
            s.box(s.length * 0.5, -0.632, 0.085, 1.666, 1.405, 0.391, "greycourse")
            s.box(s.length * 0.5, 0.063, 0.893, 1.002, 0.132, 1.352, "cobaltTab")
            s.box(s.length * 0.5, 0.141, 1.277, 0.704, 0.032, 0.764, "frosted")
            for i in range(3):
                s.box(s.length * 0.5, 0.171, 1.493 + i * 0.11, 0.548, 0.041, 0.028, "porcelain")
        b.solid(line(-79.66, -64.61, WR + 0.46, 0.494), 3.287, 4.061, WHITE)
        b.solid(line(-42.53, -31.468, WR + 0.46, 0.494), 3.287, 4.061, WHITE)
        # The straight wing starts a few centimetres behind the far support.
        b.solid(
            Polygon(
                [
                    polar(EDGE, WR, -34.7),
                    polar(EDGE, WR + 0.87, -34.7),
                    (201.614, 524.21),
                    (200.033, 522.246),
                ]
            ).convex_hull,
            7.622,
            9.611,
            RED,
        )
        for a in (-65, -41.814):
            for i in range(5):
                p = polar(EDGE, WR - 2.1 + i * 1.059, a + 4.056 * (1 if a < -50 else -1))
                b.cyl(*p, 0.072, 0.943, 0.079, "graphite", 10)
                for j in range(2):
                    b.cyl(*p, 0.67 + j * 0.157, 0.072, 0.083, "porcelain", 10)
                b.cyl(*p, 1.01, 0.064, 0.084, "plumEnamel", 10, 0.036)


def pylon(kit):
    # Open inverted U at top. A separate red mass sits between two tall window slots.
    p = (214.414, 524.022)
    q = (220.885, 526.647)
    s = Side(None, p, q)
    g = Polygon([p, q, s.point(s.length, -6.831), s.point(0, -6.314)])
    W = s.length
    with kit.mesh(GROUP, "学活 · 砖塔与挑空横梁", **TAGS) as b:
        b.solid(g, -0.265, 0.892, "fanWall")
        b.solid(g, 0.89, 18.346, RED)
        a = b.frame(p, q)
        a.box(W * 0.5, 0.189, 0.837, W * 0.513, 0.604, 17.463, RED)
        for i in range(5):
            for sign in (-1, 1):
                u = W * 0.5 + sign * W * 0.338
                z = 1.543 + i * 3.315
                a.box(u, 0.062, z - 0.679, 1.588, 0.195, 0.755, WHITE)
                window(
                    a,
                    u,
                    z,
                    1.352,
                    2.706,
                    2,
                    Random(1917 + i),
                    out=0.137,
                    profile=0.055,
                    head=0.574,
                    glass=("greyglass", "slatesash", "clearview", "draped", "greyglass")[i],
                )
        for sign in (-1, 1):
            u = W * 0.5 + sign * (W * 0.5 - 0.305)
            a.box(u, -2.318, 0.849, 0.632, 5.142, 20.381, RED)
            a.box(u, -2.316, 0.109, 0.719, 5.218, 1.119, "fanWall")
            a.box(u, -2.316, 19.437, 0.707, 5.215, 1.823, WHITE)
            a.box(u, -2.316, 21.245, 0.753, 5.244, 0.051, "oldWhite")
        a.box(W * 0.5, -2.818, 19.594, W - 0.314, 5.734, 1.303, WHITE)
        a.box(W * 0.5, -2.81, 20.891, W - 0.416, 5.558, 0.064, DARK)
        a.box(W * 0.5, -4.999, 19.469, W - 0.24, 0.747, 0.188, "cloudcoat")
        a.box(W * 0.5, -4.911, 13.904, W + 0.644, 1.872, 1.114, WHITE)
        # Rear faces visible over the roof in 0207.
        for u in [0.296, W - 0.169]:
            a.box(u, -6.337, 14.044, 0.141, 1.049, 4.261, "porcelain")
        a.box(W * 0.5, -6.61, 18.296, W, 0.682, 0.125, "aluminium")
        for j in range(2):
            a.box(W - 0.239, 0.321, 5.668 + 5.811 * j, 0.167, 0.297, 0.151, "silver")


def portal(kit):
    r = Random(2614)
    with kit.mesh(GROUP, "学活 · 玻璃厅与外廊", **TAGS) as b:
        # The arc and the glazing behind it have separate radii.
        b.solid(strip(L, R, RW - 0.004, 4.811), -0.167, STAGE - 0.042, "fanWall", "fanGranite")
        b.solid(strip(L - 0.31, R + 0.41, RW - 0.197, 4.814), 13.674, 14.051, "porcelain")
        for z in (6.931, 10.357):
            b.solid(
                strip(L - 0.13, R + 0.16, RW + 0.145, 4.768), z, z + 0.581, "porcelainBlue", "cloudcoat"
            )
            b.solid(strip(L - 0.173, R + 0.17, RW - 0.032, 0.296), z - 0.055, z + 0.11, WHITE)
            b.solid(strip(L, R, RW + 0.065, 0.09), z + 0.622, z + 0.725, "alloy")
            for a in np.linspace(L + 0.05, R - 0.05, 193):
                b.cyl(*mainarc(a, RW + 0.236), z + 0.643, 1.037, 0.017, "oldWhite", 6)
            for h in [0.836, 1.651]:
                b.wire([(*p, z + h) for p in facade(L, R, RW + 0.247)], 0.043, "porcelain", 8)
        for i, a in enumerate([-16.937, -7.998, 1.347, 10.499]):
            xy = mainarc(a, RW + 0.626)
            b.cyl(*xy, STAGE - 0.093, 10.904, 0.463, "cloudcoat", 32)
            b.cyl(*xy, STAGE - 0.012, 0.241, 0.508, "greycourse", 32)
            b.cyl(*xy, STAGE + 0.213, 0.04, 0.517, "alloy", 32)
            b.cyl(*xy, 13.331, 0.339, 0.486, "oldWhite", 32, 0.522)
        # Door heads, warning bands and reflections. The back behind the glass
        # is an opaque service core; the outside corridor remains fully open.
        panels = facade(L - 0.169, R + 0.333, RW + 4.462, 22)
        for i, (p, q) in enumerate(segments(panels)):
            s = b.frame(p, q)
            w = s.length
            for j, z in enumerate([STAGE + 0.044, 7.554, 10.986]):
                if j == 0:
                    door = i in (6, 7, 8, 12, 13, 14)
                    window(
                        s,
                        w * 0.5,
                        z,
                        w - 0.043,
                        3.713,
                        2 if door else 1,
                        r,
                        profile=0.043,
                        out=0.037,
                        depth=0.136,
                        fold=False,
                        door=door,
                        glass="mailGlass",
                        head=0.814,
                    )
                    s.box(0.5 * w, 0.263, 4.319, w + 0.036, 0.039, 0.211, "coachWine")
                    for k in range(3):
                        s.box(0.5 * w + (k - 1) * 0.072, 0.286, 4.398, 0.041, 0.014, 0.059, "frosted")
                    if door:
                        s.box(0.5 * w, 0.34, 5.93, w + 0.032, 0.724, 0.189, "silver")
                        if i in [6, 8, 12, 14]:
                            s.box(
                                0.053 if i in [6, 12] else w - 0.053,
                                0.252,
                                z,
                                0.152,
                                0.335,
                                2.931,
                                "alloy",
                            )
                else:
                    s.box(0.5 * w, 0.04, z - 0.034, w + 0.019, 0.281, 0.527, WHITE)
                    window(
                        s,
                        0.5 * w,
                        z + 0.474,
                        w - 0.073,
                        2.253 if j == 1 else 2.021,
                        2,
                        r,
                        out=0.143,
                        profile=0.061,
                        head=0.523,
                        depth=0.194,
                        glass=r.choice(["slatesash", "greyglass", "clearview", "draped"]),
                    )
        for a in [L, R]:
            s = b.frame(mainarc(a), mainarc(a, RW + 4.665))
            s.box(s.length * 0.5, 0, STAGE, s.length + 0.04, 0.146, 10.823, WHITE)
        # Black ribs on the shallow roof at the top of the arc.
        for a in np.linspace(L, R, 31):
            s = b.frame(mainarc(a, RW + 0.22), mainarc(a, RW + 3.515))
            s.box(s.length * 0.5, 0, DECK + 0.108, s.length, 0.082, 0.127, "oldWhite")


def tread(t, f, rev=False):
    # There are two flights and a larger pause midway. The ends splay
    # to meet the pylon on the left and the return ramp on the right.
    x = (221.154 - 0.694 * f) * (1 - t) + ((247.29 + 0.167 * f) if rev else (248.474 + 0.114 * f)) * t
    y = 523.116 - 2.598 * t + 12.29 * t * (1 - t) + f * (8.67 + 2.152 * t + 5.516 * t * (1 - t))
    if rev:
        y += 0.982 * t**5 * (1 - f)
    return x, y


def stairs(kit):
    from hall_return import FOOT, LAMP, landing, wing

    new = kit.info.get("edition", 0) >= 37
    with kit.mesh(GROUP, "学活 · 弧形大台阶", **TAGS) as b:
        # Use a common set of vertices on adjacent nosings; no depth offset
        # from the support wall to float a tread above the main landing.
        def curve(f):
            return [tread(t, f, new) for t in np.linspace(0, 1, 53)]

        def slab(n, f0, f1, z):
            p0, p1 = curve(f0), curve(f1)
            b.solid(Polygon(p0 + p1[::-1]), -0.082, z, "fanBase", "fanGranite")
            b.solid(Polygon(p0 + curve(f0 + 0.005)[::-1]), z - 0.05, z + 0.004, "riser")
            for f in (f0 + 0.009, f0 + 0.011):
                b.plane(Polygon(curve(f) + curve(f + 0.00125)[::-1]), z + 0.002, "riser")
            for i in range(n % 3, 52, 3):
                b.beam(p0[i], p1[i], z, 0.012, 0.0017, "riser")

        for i in range(18):
            h = 0.099 + (i + 1) * (STAGE - 0.099) / 18
            f = i * 0.044 + (0.147 if i >= 9 else 0)
            end = f + 0.044 + (0.147 if i == 8 else 0)
            slab(i, f, end, h)
        # The stone landing at the top continues into the open porch.
        inner = facade(L - 0.094, R + 0.112, RW + 4.512)
        g = Polygon(curve(0.939) + inner[::-1])
        assert g.is_valid
        b.solid(g, -0.094, STAGE - 0.002, "fanBase", "fanGranite")
    with kit.mesh(GROUP, "学活 · 东坡道与回头", **TAGS) as b:

        def ramp(path, w):
            a = np.array(path, dtype=float)
            U = a[-1, :2] - a[0, :2]
            normal = np.array([U[1], -U[0]]) / np.linalg.norm(U)
            for p, q in zip(a, a[1:]):
                A = (*p[:2] + normal * w * 0.5, p[2])
                B = (*q[:2] + normal * w * 0.5, q[2])
                D = (*p[:2] - normal * w * 0.5, p[2])
                E = (*q[:2] - normal * w * 0.5, q[2])
                b.poly([A, B, E, D], "fanGranite")
                for x, y in [(A, B), (E, D)]:
                    b.poly([x, (*x[:2], x[2] - 0.281), (*y[:2], y[2] - 0.281), y], "fanWall")
                    for z in [0.294, 0.633, 0.968]:
                        b.rod(
                            (*x[:2], x[2] + z),
                            (*y[:2], y[2] + z),
                            0.029 if z < 0.9 else 0.052,
                            "rampTin",
                            9,
                        )
                    b.cyl(*x[:2], x[2] - 0.069, 1.051, 0.026, "rampTin", 8)
                b.poly([(*x[:2], x[2] - 0.28) for x in (D, E, B, A)], "ash")
            for k, p in enumerate(a[1:-1]):
                if k % 4 or (new and w > 2):
                    continue
                if p[2] > 0.412:
                    b.box(*p[:2], 0.064, 0.632, 1.408, p[2] - 0.215, "fanWall", atan2(U[1], U[0]))

        a = (249.844, 526.218)
        p = (273.728, 509.494)
        q = (266.571, 511.783)
        first = np.array([*a, STAGE])
        last = np.array([*p, 0.635])
        ramp(np.linspace(first, last, 27), 2.21)
        ramp(np.linspace(FOOT if new else [*q, 0.097], [272.445, 507.665, 0.635], 11), 1.718)
        # Rounded return tangent to the sloping segments.
        b.solid(ring((273.087, 508.58), 0, 2.22, 34.7, 215.3, 44), 0.021, 0.616, "fanGranite")
        b.cyl(273.087, 508.58, 0.021, 0.615, 0.462, "fanGranite", 20)
        side = arc((273.087, 508.58), 2.148, 35.1, 215.084, 19)
        for x, y in side:
            b.cyl(x, y, 0.633, 0.971, 0.032, "rampTin", 8)
        for z in [0.947, 1.286, 1.616]:
            b.wire([(*p, z) for p in side], 0.048, "rampTin", 8)
        # There is a passage underneath the elevated start of the ramp.
        high = Polygon(
            [
                (247.318, 525.328),
                (250.611, 524.742),
                (252.562, 526.423),
                (249.126, 533.979),
                (247.221, 534.117),
            ]
        )
        if new:
            landing(b)
            wing(b)
        else:
            b.solid(high, STAGE - 0.278, STAGE, "fanWall", "fanGranite")
            for x, y in [(247.75, 525.733), (251.743, 526.735), (249.237, 533.143)]:
                b.box(x, y, 0.046, 0.546, 0.763, STAGE - 0.255, "fanWall")
        for x, y in [(220.18, 521.534), LAMP if new else (248.342, 519.827)]:
            b.cyl(x, y, 0.031, 6.863, 0.086, "silver", 12, 0.046)
            b.cyl(x, y, 0.076, 0.395, 0.157, "railgrey", 12, 0.111)
            for i in range(3):
                a = 2 * pi * i / 3
                u, v = x + sin(a) * 0.612, y + cos(a) * 0.612
                b.beam((x, y), (u, v), 6.307, 0.054, 0.063, "silver")
                b.cyl(u, v, 6.391, 0.277, 0.227, "porcelain", 12, 0.032)
                b.cyl(u, v, 6.344, 0.05, 0.211, "lamp", 12)


def block(kit, g, t):
    # A real colonnade along two open floors behind the curved brick edge.
    mouth = strip(L - 0.099, R + 0.09, RW - 0.524, 4.928)
    inside = g.difference(mouth)
    assert inside.is_valid
    with kit.mesh(GROUP, "学生活动中心 · 剧院和教学翼", **t) as b:
        b.solid(inside, -0.3, 13.783, RED)
        b.solid(g, 13.764, DECK, RED, DARK)
        b.solid(inside.boundary.buffer(0.071, join_style="mitre"), -0.121, 1.146, "fanWall")
        cornice(b, g, DECK, 0.293, EAVE - DECK - 0.104, RED, "parapet")
        b.solid(g.boundary.buffer(0.188, join_style="mitre"), 12.981, 13.833, WHITE)
        b.solid(strip(WEST, 29.99, RW - 0.219, 0.381), 13.805, 13.836, "oldWhite")
        b.solid(strip(WEST, 29.98, RW - 0.245, 0.432), 12.954, 12.991, "oldWhite")
        b.solid(
            g.buffer(-0.198, join_style="mitre").boundary.buffer(0.074, join_style="mitre"),
            DECK - 0.052,
            EAVE - 0.101,
            WHITE,
        )
        # The base has long horizontal grooves and coping joints.
        for z in [0.383, 0.746, 1.109]:
            for lo, hi in [(WEST, L), (R, 29.93)]:
                b.solid(strip(lo, hi, RW - 0.088, 0.031), z, z + 0.014, "riser")
        for p, q in zip(facade(WEST, L, n=25), facade(WEST, L, n=25)[1:]):
            s = b.frame(p, q)
            s.box(0.063, 0.074, 0.089, 0.014, 0.037, 1.138, "riser")
    r = Random(573)
    with kit.mesh(GROUP, "学活 · 北翼与东侧廊窗", **TAGS) as b:
        # Keep the mapped return of each rear wall. Pattern outside the
        # 0207 field of view is extrapolated from its visible neighbours.
        for j, (p, q) in enumerate(segments(list(g.exterior.coords)[-12:])):
            if j == 0 and p[0] < 255:
                continue
            s = b.frame(p, q)
            n = max(1, round(s.length / 4.614))
            w = s.length / n
            if w < 2.06:
                continue
            for i in range(n):
                x = w * (i + 0.5)
                s.box(x, 0.086, 3.164, w + 0.019, 0.21, 0.142, "oldWhite")
                for level, z in enumerate([0.878, 4.292, 7.616, 10.872]):
                    if level == 0 and (s.length > 20 and i == n // 2 or j == 3 and i == 0):
                        window(
                            s,
                            x,
                            0.172,
                            min(w - 0.52, 3.398),
                            2.935,
                            4,
                            r,
                            door=True,
                            head=0.66,
                            glass="mailGlass",
                            fold=False,
                        )
                        s.box(x, 1.02, 3.08, w + 0.506, 2.193, 0.187, WHITE)
                        for a in (-1, 1):
                            s.box(
                                x + a * min(1.724, w * 0.41),
                                1.803,
                                0.067,
                                0.195,
                                0.189,
                                3.018,
                                "porcelain",
                            )
                        continue
                    width = w - 0.538 if j in (0, 1, 2, 3) else min(1.914, w - 0.74)
                    if p[0] > 280 and level in [0, 1] and i % 4 == 0:
                        width = w - 0.66
                    if j == 10 and level > 1 and i % 4 == 3:
                        s.box(x, 0.184, z - 0.203, (w - 0.419), 0.406, 2.386, "oldWhite")
                    window(
                        s,
                        x,
                        z,
                        width,
                        1.883 if level else 2.109,
                        3 if width > 2.142 else 2,
                        r,
                        out=0.102 if level else 0.138,
                        head=0.423,
                        profile=0.054,
                    )
                    if level and (i + level) % 4 == 1 and w > 3.047:
                        chiller(s, x - 0.246, z - 0.837, i % 3, 0.097, 0.94)
                    if level == 2 and (i % 4 == 1 or j in (4, 6)):
                        gutter(s, x - 0.479 * w, DECK + 0.64, depth=0.119)
        # Three shallow corridors behind the right-hand opening.
        p, q = (263.611, 535.442), (275.335, 528.761)
        s = b.frame(p, q)
        for z in (3.293, 6.664, 10.021):
            s.box(s.length * 0.5, 1.297, z, s.length, 2.721, 0.371, WHITE)
            for t1 in np.arange(0.113, s.length, 0.252):
                s.box(t1, 2.604, z + 0.336, 0.029, 0.051, 1.186, "silver")
            s.box(s.length * 0.5, 2.612, z + 1.449, s.length, 0.055, 0.079, "alloy")
            for x in (0.312, 4.201, 8.337, s.length - 0.286):
                s.box(x, 2.484, z, 0.239, 0.243, 3.696, "porcelain")


def overhead(kit):
    from hall_return import PLANT, supports

    new = kit.info.get("edition", 0) >= 37
    r = Random(14013)
    with kit.mesh(GROUP, "学活 · 青色剧场顶与北侧屋盖", **TAGS) as b:
        c = (265.238, 559.651)
        circle = Point(c).buffer(17.951, quad_segs=48)
        height = 18.958
        b.solid(circle, DECK - 0.293, height, WHITE, "awnAzure")
        cornice(b, circle, height, 0.239, 0.694, WHITE, "alloy", False)
        for j in range(-26, 27):
            x = j * 0.661
            h = (17.756**2 - x * x) ** 0.5
            b.box(c[0] + x, c[1], height, 0.024, h * 2, 0.033, "rampTin")
        for y in np.arange(-17.342, 17.4, 3.142):
            w = (17.677**2 - y * y) ** 0.5
            b.box(c[0], c[1] + y, height + 0.002, w * 2, 0.021, 0.029, "acslat")
        b.box(c[0], c[1], height + 0.024, 0.126, 35.738, 0.129, "railgrey")
        for a in np.arange(0, 360.0, 12.0):
            b.cyl(*polar(c, 17.964, a), DECK + 0.093, 5.086, 0.035, "oldWhite", 8)
        # Higher backstage housing. Keep the northern opening in the white ring visible.
        rear = box(251.631, 574.082, 290.832, 589.638)
        b.solid(rear, DECK - 0.067, 19.141, RED, DARK)
        cornice(b, rear, 19.141, 0.311, 0.911, WHITE, "alloy")
        for start, end in [
            ((290.832, 589.638), (251.631, 589.638)),
            ((251.631, 589.638), (251.631, 574.082)),
            ((290.832, 574.082), (290.832, 589.638)),
        ]:
            s = b.frame(start, end)
            for k in range(max(1, int(s.length / 5.712))):
                x = 2.799 + 5.712 * k
                window(s, x, 15.583, 1.162, 1.987, 2, r, out=0.09, profile=0.063, head=0.327)
                if k % 2 == 0:
                    chiller(s, x + 0.711, 14.844, 1, 0.13, 0.94)
        for j in range(18):
            x = 252.485 + j * 2.211
            b.box(x, 581.883, 19.161, 0.061, 14.942, 0.06, "shutter")
        # Light-transmitting longitudinal gallery with exposed seams.
        span = box(205.831, 550.447, 248.904, 575.884)
        b.solid(span, DECK - 0.034, 14.948, WHITE, "galleryRoof")
        for j in range(25):
            x = 205.858 + j * 1.7921
            b.box(x, 563.143, 14.942, 0.075, 25.541, 0.066, "oldWhite")
            if j % 8 == 0:
                for y in [550.388, 575.91]:
                    b.box(x, y, 14.023, 0.218, 0.207, 1.132, WHITE)
        for j in range(15):
            b.box(227.37, 550.468 + j * 1.812, 14.948, 43.165, 0.067, 0.068, "rampTin")
        b.solid(
            strip(L - 0.455, R + 0.41, RW + 0.257, 4.014),
            DECK - 0.018 if kit.info.get("edition", 0) >= 38 else DECK + 0.087,
            DECK + 0.159,
            "fanBase",
        )
        for k in range(24):
            a = L + 0.081 + (k + 0.5) * (R - L) / 24
            x, y = mainarc(a, RW + 4.223)
            b.cyl(x, y, DECK, 0.719, 0.034, "railgrey", 8)
        for j in range(3):
            b.wire(
                [(*p, DECK + 0.241 + j * 0.207) for p in facade(L, R, RW + 4.219)], 0.018, "railgrey", 7
            )
        for j in range(6):
            vent(b, 211.116 + j * 3.713, 582.935, DECK + 0.016, 0.768, 1.123, 1.058)
        for j in range(4):
            vent(
                b,
                (275.193 if new else 261.981) + 3.371 * j,
                537.717 if new else 540.504,
                DECK + 0.014,
                2.073,
                1.924,
                1.788,
            )
        for i in range(3):
            x = 261.421 + i * 4.798
            y = PLANT[1] if new else 541.997
            if new:
                supports(b, x, y)
            b.box(x, y, DECK + 0.631, 2.386, 3.677, 2.011, "acslat")
            b.box(x, y + 0.155 if new else 542.152, DECK + 2.626, 2.862, 4.692, 0.137, "awnAzure")
            for j in range(7):
                b.box(
                    x + (j - 3) * 0.41,
                    y + 0.163 if new else 542.16,
                    DECK + 2.751,
                    0.031,
                    4.685,
                    0.064,
                    "railgrey",
                )
        for y in [582.19, 585.92]:
            for j in range(35):
                x = 208.72 + j * 0.881
                b.box(x, y, DECK + 0.021, 0.018, 3.827, 0.017, "railgrey")
        if kit.info.get("edition", 0) >= 38:
            # Continue the north apron to the open colonnade. Each post is
            # anchored by its own curb and embedded foot in the tiled slab.
            b.box(270.78, 593.452, -0.177, 41.281, 6.994, 0.278, "fanPaver")
            for j in range(11):
                u = 251.195 + 3.915 * j
                b.box(u, 596.211, -0.093, 0.644, 0.646, 0.397, "greycourse")
                b.box(u, 596.211, 0.287, 0.701, 0.706, 0.053, "fanGranite")
            b.box(270.78, 596.846, 0.097, 41.29, 0.158, 0.023, "riser")
        for j in range(11):
            x = 251.195 + j * 3.915
            b.box(x, 593.258, 9.362, 0.326, 6.334, 0.472, "porcelain")
            b.box(x, 596.211, 0.112, 0.436, 0.439, 9.601, "porcelain")
        b.box(270.78, 596.247, 9.496, 39.422, 0.544, 0.476, WHITE)
        for z in [9.697, 9.811]:
            b.box(270.78, 596.245, z, 39.411, 0.591, 0.114, "alloy")
        ladder(b.frame((251.631, 589.638), (251.631, 574.082)), 6.191, DECK, 6.716)


def build(kit, f, t):
    block(kit, f.g, t)
    aperture(kit)
    pylon(kit)
    portal(kit)
    stairs(kit)
    overhead(kit)
    from student_garden import porch

    porch(kit)
