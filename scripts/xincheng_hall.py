"""Curved brick return of no.6. Opposed flights share a real landing,
with doors at plaza and terrace heights. Roof fittings are estimates.
"""

from random import Random

import numpy as np
import xincheng_plan as P
from academic_bays import RED, guard, joints
from academic_parts import FRAME, WHITE, chiller, window
from shapely import Polygon, box


def part(kit, title):
    return kit.mesh(P.GROUP, "信诚楼 · " + title, host=P.OWNER, basis=P.BASIS)


def stair(b, sign):
    # Stairs widen gradually at their foot. A sitting-height stone cap
    # follows each incline and turns into the horizontal landing.
    stop = 0.933 if b.kit.info.get("edition", 0) >= 59 else 1.0
    for i, (a, c, z) in enumerate(P.step_rows(sign)):

        def pos(angle, t, sign=sign):
            return P.contour(sign, angle, t)

        g = Polygon([pos(a, -0.062), pos(c, -0.062), pos(c, stop), pos(a, stop)])
        b.solid(g, -0.155, z - 0.042, "riser")
        b.solid(g.buffer(0.011, join_style="mitre"), z - 0.043, z, "steps")
        b.beam(pos(a - 0.007, 0.051), pos(a - 0.007, 0.911), z - 0.001, 0.023, 0.003, "zinc")
        rise = (P.LEVELS[1] - P.LO) / 26
        lo = z - rise
        # Run to first tread. The parapet stays level at intermediate landings.
        d = c if i not in (8, 17) else a + (c - a) / 3
        for angle, end, base in [(a, d, lo), (d, c, z)]:
            if angle == end:
                continue
            t = Polygon([pos(angle, 0.911), pos(end, 0.911), pos(end, 1), pos(angle, 1)])
            b.solid(t, -0.149, 0.281, "greycourse")
            n = len(b.v)
            for di in (-0.01, 0.63, 0.702):
                for rad, zz in ((angle, base), (end, z)):
                    for j in (0.911, 1):
                        b.v.append((*pos(rad, j), 0.274 if di < 0 else zz + di))
            for k in range(2):
                for face in ((0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6), (4, 6, 7, 5)):
                    loop = [n + 4 * k + j for j in face]
                    b.face(loop if sign > 0 else loop[::-1], "porcelain" if k else WHITE)
            b.rod((*pos(angle, 0.952), base + 0.928), (*pos(end, 0.952), z + 0.928), 0.034, "silver", 9)
        if i % 2 == 0 or i == 25:
            b.cyl(*pos(c, 0.952), z + 0.673, 0.277, 0.025, "railgrey", 7)
    b.cyl(*pos(1.458, 0.952), P.LO + 0.625, 0.309, 0.023, "railgrey", 7)


def entry(kit, r):
    x = P.WALL
    t = P.RIM
    y = P.CY
    w = P.NOSE.bounds[3] - P.NOSE.bounds[1]
    s = P.LEVELS[1]
    with part(kit, "弧梯 · 两翼与门厅") as b:
        for sign in (-1, 1):
            stair(b, sign)
        g = P.NOSE
        b.solid(g, -0.198, P.LO, "forestone")
        b.solid(g, s - 0.416, s, "soffit", "steps")
        b.solid(g.buffer(0.143, join_style="mitre"), s + 3.519, s + 3.837, WHITE, "roofFelt")
        b.solid(g.boundary.buffer(0.151, join_style="mitre"), s + 3.818, s + 4.297, WHITE)
        b.solid(g.boundary.buffer(0.171, join_style="mitre"), s + 4.291, s + 4.34, "alloy")
        for d in (-1, 1):
            at = y + d * (w / 2 - 0.227)
            b.box(t + 0.093, at, -0.097, 0.696, 0.442, 10.007, WHITE)
            b.box(t + 0.086, at, -0.096, 0.713, 0.454, 0.947, "plinth")
            b.box(t + 0.207, at, s + 3.81, 0.541, 0.414, 1.972, WHITE)
            b.box(t - 0.277, at, 1.021, 0.036, 0.382, 0.498, "slatesash")
        b.box(t + 0.155, y, 9.402, 0.671, w, 0.548, WHITE)
        b.box(t + 0.155, y, 9.925, 0.714, w + 0.055, 0.055, "alloy")
        b.box(t + 0.153, y, s - 1.293, 0.463, w - 0.324, 1.127, WHITE)
        b.box(t - 0.097, y, s - 1.157, 0.072, 2.017, 0.522, "porcelain")
        b.box(t - 0.14, y, s - 1.113, 0.027, 1.996, 0.394, "slatesash")
        b.box(t + 0.14, y, s, 0.281, w - 0.671, 0.473, WHITE)
        guard(b, [(t + 0.107, y - 2.888), (t + 0.107, y + 2.888)], s + 0.381, 0.756)
        wall = b.frame((x, y + 3.138), (x, y - 3.138))
        for z in (P.LO, s):
            for i in range(2):
                window(wall, 1.821 + i * 2.631, z, 2.54, 2.732, 3, r, door=True, out=0.097, depth=0.242)
            wall.box(3.138, 0.27, z + 2.743, 5.413, 0.716, 0.16, "soffit")
            b.box(
                t + 1.27, y, (s - 0.519 if z == P.LO else s + 3.421), 1.207, 0.315, 0.119, "luminaire"
            )


def skin(kit, r):
    g = P.HALL
    top = P.FRONT
    with part(kit, "弧墙 · 石基、双圈带与长窗") as b:
        b.solid(g, -0.235, top - 0.439, RED, "roofFelt")
        for base, end, width, m in (
            (-0.215, 1.611, 0.118, "greycourse"),
            (1.608, 1.841, 0.157, "plinth"),
            (8.394, 8.541, 0.106, WHITE),
            (9.801, 10.455, 0.119, WHITE),
            (10.441, 10.503, 0.162, FRAME),
            (top - 0.512, top + 0.604, 0.103, RED),
            (top + 0.591, top + 0.77, 0.172, WHITE),
            (top + 0.753, top + 0.817, 0.192, "alloy"),
        ):
            edge = g.boundary.buffer(width, join_style="mitre").difference(
                box(P.MW - 0.716, 435, P.MW + 0.551, 461)
            )
            if base < 8 or kit.info.get("edition", 0) < 59:
                edge = edge.difference(box(P.WALL - 0.481, P.CY - 2.887, P.WALL + 0.668, P.CY + 2.887))
            b.solid(edge, base, end, m)
        for d in (-1, 1):
            for j in range(7):
                a = P.ALPHA + (0.152 + j * 0.173)
                p = P.contour(d, a - 0.046, 0.004)
                q = P.contour(d, a + 0.046, 0.004)
                side = b.frame(*((q, p) if d == 1 else (p, q)))
                n = side.length / 2
                side.box(n, 0.038, 8.889, 1.477, 0.123, 0.683, WHITE)
                if j == 0 and d == 1:
                    continue
                window(
                    side,
                    n,
                    4.861,
                    1.065,
                    3.451,
                    2,
                    r,
                    out=0.049,
                    depth=0.138 if kit.info.get("edition", 0) >= 59 else 0.197,
                    fold=kit.info.get("edition", 0) < 59,
                    head=1.214,
                    glass="slatesash",
                    profile=0.047,
                )
                side.box(n, 0.093, 6.224, 1.071, 0.122, 0.056, FRAME)
            y = P.CY + d * P.B
            s = b.frame(*(((P.MW, y), (P.CX, y)) if d == 1 else ((P.CX, y), (P.MW, y))))
            for z in (P.LEVELS[1], P.LEVELS[2]):
                width = s.length
                window(
                    s,
                    width / 2,
                    z + 0.227,
                    width - 0.481,
                    2.992,
                    8,
                    r,
                    out=0.083,
                    depth=0.283,
                    glass="greyglass",
                )
                s.box(width / 2, 0.229, z + 0.024, width, 0.494, 0.22, WHITE)
                guard(b, [s.point(0.266, 0.425), s.point(width - 0.266, 0.425)], z + 0.143, 0.957)
            for i in (2, 5, 8):
                chiller(s, i, 2.52, i, out=0.256)
        b.solid(g.buffer(-0.18), top - 0.441, top - 0.38, "roofFelt")
        joints(b, g.buffer(-0.25), top - 0.38, 6.831, 5.771, "roofRepair", 0.123)
        # Three raised ducts with rust-coloured hoods. Purpose uncertain.
        for xx, yy in [(-159.423, 447.23), (-168.162, 442.94), (-167.617, 452.253)]:
            z = top - 0.38
            for dx in (-1.097, 1.122):
                b.box(xx + dx, yy, z - 0.077, 0.315, 1.359, 0.362, "plinth")
                b.box(xx + dx, yy, z + 0.228, 0.211, 0.225, 0.573, "zinc")
            b.box(xx, yy, z + 0.529, 3.485, 0.887, 0.668, "bronze")
            for dx in np.arange(-1.72, 1.724, 0.727):
                b.box(xx + dx, yy, z + 0.49, 0.034, 0.968, 0.754, "railgrey")
            b.box(xx + 1.214, yy, z + 0.642, 0.911, 1.039, 1.094, "bronze")
            b.box(xx + 1.265, yy, z + 1.619, 1.203, 1.091, 0.186, "zinc")
        for d in (-1, 1):
            for j in range(3):
                b.cyl(-173.413 + 0.641 * j, P.CY + d * 0.422, top - 0.39, 0.316, 0.315, "alloy", 12)
                b.cyl(-173.413 + 0.641 * j, P.CY + d * 0.422, top - 0.078, 0.032, 0.251, "railgrey", 12)


def assembly(kit):
    r = Random(3478620)
    skin(kit, r)
    entry(kit, r)
