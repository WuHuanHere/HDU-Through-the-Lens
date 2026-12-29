"""Eastern teaching courts. Five mapped stair axes and the exposed stair of no. 12."""

from math import atan2

import east_plan as P
from academic_bays import guard
from academic_parts import FRAME, WHITE, window
from mesh import segments

RED = "redSlip"
BEAM = "greycourse"
WALL = "redBlocks"


def landing(b, number):
    pts = list(P.step_rows(number))
    left, right = [], []
    for i, (x, y, u, v, z, width, span) in enumerate(pts):
        angle = atan2(v, u)
        b.box(x, y, z - 0.271, span + 0.013, width, 0.271, "steps", angle)
        if i < 28:
            b.box(
                x - u * (span / 2 - 0.019),
                y - v * (span / 2 - 0.019),
                z - 0.003,
                0.051,
                width - 0.451,
                0.006,
                BEAM,
                angle,
            )
        else:
            b.box(x, y, -0.16, span - 0.029, width - 0.19, z - 0.106, WHITE, angle)
        for side, row in ((-1, left), (1, right)):
            p = x - v * side * (width / 2 - 0.091)
            q = y + u * side * (width / 2 - 0.091)
            a = (p - u * span / 2, q - v * span / 2)
            c = (p + u * span / 2, q + v * span / 2)
            b.beam(a, c, -0.126, 0.185, z + 0.28, "stone2")
            h = z + 1.014
            if span > 0.85:
                row.append((*a, h))
            row.append((*c, h))
            if i % 3 == 0 or span > 0.85:
                b.cyl(p, q, z + 0.097, 0.933, 0.028, "alloy", 8)
        if span > 1:
            b.box(x, y, -0.066, 0.277, width - 0.312, z - 0.098, "soffit", angle)
    for rail in (left, right):
        for dz in (0, 0.296, 0.594):
            b.wire([(x, y, h - dz) for x, y, h in rail], 0.032 if not dz else 0.017, "alloy", 8)


def halls(b, r, owner):
    for i, n in enumerate([0, 12, 0, 10, 9]):
        if n != owner:
            continue
        landing(b, i)
        x, y, u, v, z, width, span = list(P.step_rows(i))[-1]
        # The section by the south road widens to a level front porch.
        if i == 0:
            x, y = 286.038, 365.466
            for a in (x - 2.847, x + 2.847):
                for c in (354.198, 361.321):
                    b.box(a, c, 0, 0.531, 0.548, z - 0.201, BEAM)
        else:
            x, y = x + u * span / 2, y + v * span / 2
        x += u * 0.15
        y += v * 0.15
        s = b.frame(
            (x - v * width * 0.5, y + u * width * 0.5), (x + v * width * 0.5, y - u * width * 0.5)
        )
        mid = width * 0.5
        s.box(mid, 0, z - 0.037, width + 0.192, 0.568, 4.285, "slatesash")
        window(s, mid, z, width - 0.427, 3.173, 4 if width > 4 else 3, r, door=True, out=0.368)
        s.box(mid, 0.876, z + 3.28, width + 0.351, 2.311, 0.303, "soffit")
        s.box(mid, 0.96, z + 3.571, width + 0.412, 2.415, 0.068, "alloy")
        s.box(mid, 1.173, z + 3.237, 1.218, 0.243, 0.056, "luminaire")
        for d in [0.146, width - 0.146]:
            s.box(d, 0.381, z, 0.243, 0.449, 3.371, BEAM)


def raking(b, x1, x2, y, z1, z2, breadth, rise, mat):
    # Prismatic stair cheek, constant vertical section.
    k = len(b.v)
    if x2 < x1:
        x1, x2, z1, z2 = x2, x1, z2, z1
    for up in (0, rise):
        b.v.extend(
            [
                (x1, y - breadth / 2, z1 + up),
                (x2, y - breadth / 2, z2 + up),
                (x2, y + breadth / 2, z2 + up),
                (x1, y + breadth / 2, z1 + up),
            ]
        )
    for face in [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        b.face([k + i for i in face], mat)


def open_gallery(b, r):
    """A west-facing view resolves a long stepped balustrade and small square openings.
    Internal returns and the recessed glazed wall below it are inferred."""
    x, y, a, c = P.COURT.bounds
    y = 348.73
    rake = b.kit.info.get("edition", 0) >= 64
    b.box((x + a) / 2, c - 0.117, -0.126, a - x, 0.24, P.H + 0.106, WHITE)
    for j, (z, h) in enumerate(segments(P.LEVELS)):
        mid = (x + a) / 2
        b.box(mid, c - 0.987, z - 0.221, a - x + 0.068, 2.062, 0.235, "soffit")
        s = b.frame((x, c - 0.204), (a, c - 0.204))
        for k in range(6):
            w = (a - x) / 6
            u = w * (k + 0.5)
            if k:
                s.box(k * w, 0.25, z, 0.345, 0.527, h - z, WHITE)
            window(
                s,
                u,
                z + 0.744 if k not in (0, 5) else z + 0.018,
                w - 0.472,
                2.451 if k not in (0, 5) else 3.18,
                3,
                r,
                door=k in (0, 5),
                out=0.201,
                frame="steel",
                glass="slatesash",
            )
        if j:
            guard(b, [(x + 4.179, c - 1.821), (a - 4.177, c - 1.821)], z)
        b.box(mid, c - 0.889, h - 0.286, 1.121, 0.232, 0.092, "luminaire")
        # Long full-height return landing on either side. Two straight
        # runs share a mid-level rest and reverse direction every floor.
        for side in [x + 1.987, a - 1.987]:
            b.box(side, (c + y) / 2, z - 0.29, 4.027, c - y - 0.011, 0.291, BEAM)
            if rake:
                b.box(side, y + 0.633, z - 0.465, 4.014, 0.312, 0.287, WHITE)
                if j >= 2:
                    guard(
                        b, [(side - 1.921, y + 0.122), (side + 1.914, y + 0.122)], z, 1.137, dense=True
                    )
                    if b.kit.info.get("edition", 0) >= 65:
                        axis = side + (1.906 if side < mid else -1.906)
                        guard(b, [(axis, y + 0.122), (axis, y + 0.742)], z, 1.137, dense=True)
                        guard(b, [(axis, y + 3.051), (axis, c - 1.821)], z, 1.061, dense=True)
                b.box(side, y + 0.328, z, 0.316, 0.331, h - z, BEAM)
        if j >= 5:
            continue
        l = x + 3.955
        t = a - 3.955
        sign = 1 if j % 2 == 0 else -1
        start = l if sign > 0 else t
        yc = y + 1.917
        rail = []
        width = (t - l - 1.05) / 28
        if rake:
            v = yc - 1.184
            for x1, x2, z1, z2 in [
                (start, start + sign * 14 * width, z, (z + h) / 2),
                (
                    start + sign * 14 * width,
                    start + sign * (14 * width + 1.05),
                    (z + h) / 2,
                    (z + h) / 2,
                ),
                (
                    start + sign * (14 * width + 1.05),
                    start + sign * (28 * width + 1.05),
                    (z + h) / 2,
                    h,
                ),
            ]:
                raking(b, x1, x2, yc, z1 - 0.37, z2 - 0.37, 2.491, 0.392, "soffit")
                raking(b, x1, x2, v, z1 - 0.518, z2 - 0.518, 0.238, 1.596, WALL)
                raking(b, x1, x2, v, z1 + 1.067, z2 + 1.067, 0.286, 0.059, "cap")
                b.rod((x1, v, z1 + 1.226), (x2, v, z2 + 1.226), 0.036, "alloy")
                for i in range(max(1, round(abs(x1 - x2) / 1.125))):
                    t = i / max(1, round(abs(x1 - x2) / 1.125))
                    b.cyl(x1 + t * (x2 - x1), v, z1 + t * (z2 - z1) + 1.121, 0.118, 0.019, "alloy", 7)
        for k in range(28):
            d = width * (k + 0.5) + (1.05 if k >= 14 else 0)
            xx = start + sign * d
            height = z + (h - z) * (k + 1) / 28
            b.box(xx, yc, height - 0.346, width + 0.026, 2.489, 0.348, "steps")
            if not rake:
                b.box(xx, yc - 1.184, height - 0.616, width + 0.036, 0.199, 1.719, WALL)
            if k == 13:
                b.box(mid, yc, height - 0.385, 1.092, 2.488, 0.386, "steps")
                if not rake:
                    b.box(mid, yc - 1.184, height - 0.622, 1.07, 0.202, 1.681, WALL)
            if k % 2 == 0:
                b.cyl(xx, yc + 1.071, height - 0.011, 1.049, 0.025, "alloy", 7)
            rail.append((xx, yc + 1.071, height + 1.021))
        for d in (0, 0.358, 0.718):
            b.wire([(u, v, h - d) for u, v, h in rail], 0.025, "alloy", 7)
    # Masonry screen, with real apertures in the lower two strips.
    for count, z, top in [(8, 7.524, 9.426), (4, 11.198, 12.876)]:
        w = 2.175
        start = x + 0.731
        for k in range(count):
            xx = start + k * w
            b.box(xx - 0.462, y + 0.19, z - 0.108, 1.273, 0.391, top - z + 0.16, RED)
            b.box(xx + 0.63, y + 0.19, z - 0.109, 0.934, 0.393, 0.486, RED)
            b.box(xx + 0.63, y + 0.19, z + 1.368, 0.934, 0.391, top - z - 1.293, RED)
            s = b.frame((xx, y), (xx + 2, y))
            for u in (0.15, 1.109):
                s.box(u, 0.067, z + 0.278, 0.115, 0.156, 1.171, FRAME)
            for h in (0.31, 1.391):
                s.box(0.632, 0.065, z + h, 1.061, 0.157, 0.109, FRAME)
        b.box(
            (a + start + count * w) / 2 - 0.544,
            y + 0.19,
            z - 0.108,
            a - start - count * w + 1.104,
            0.394,
            top - z + 0.175,
            RED,
        )
    for z, h in [(4.157, 7.417), (9.397, 11.107)]:
        b.box((x + a) / 2, y + 0.191, z, a - x + 0.082, 0.392, h - z + 0.009, RED)
    for p in [x + 1.473, a - 1.472]:
        b.box(p, y + 0.217, 0.012, 2.942, 0.421, 4.488, RED)
    for z in [4.313, 9.128, 12.865]:
        b.box((x + a) / 2, y - 0.02, z, a - x + 0.053, 0.093, 0.066, WHITE)
