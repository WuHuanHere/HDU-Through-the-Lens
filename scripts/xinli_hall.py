"""Six full tiers above the stepped entrance. Two tall glazed stair
shafts flank a deep opening under the glass awning in 0197_0959.
"""

from math import cos, sin

import numpy as np
import xinli_plan as P
from academic_bays import RED, guard
from academic_parts import FRAME, WHITE, chiller, gutter, window
from botany import BEDS
from faculty_lettering import board
from mesh import segments
from shapely import LineString, Polygon, box
from xinli import component
from xinli_plan import FLOORS as L
from xinli_plan import FRONT, HALL, HEIGHT
from xinren_lobby import awning


def shaft(b, r, g, j):
    x, y, X, Y = g
    thick = Y - y
    # Each north-facing fin meets the translucent service head above the
    # last vertical row of windows. Keep glazed walls on the two returns.
    fin = 40.748 if not j else 40.453
    z = 36.047 if j else 35.849
    high = 38.413
    b.solid(box(x + 0.151, y + 0.037, X - 0.043, Y - 0.041), -0.123, 30.783, RED)
    w = b.frame((x, Y), (x, y))
    for i in range(14):
        low = 2.621 + i * (30.541 - 2.621) / 14
        step = (30.541 - 2.621) / 14
        s = FRAME if i % 2 else WHITE
        w.box(thick / 2, 0.011, low, thick, 0.115, step + 0.003, "bayglass" if i % 2 else "greyglass")
        w.box(thick / 2, 0.05, low, thick, 0.134, 0.118, s)
        if i % 2 == 0:
            # Opaque spandrel over the stair landing.
            w.box(thick / 2, 0.071, low + 0.095, thick - 0.11, 0.149, 0.861, "ivoryglass")
            w.box(thick / 2, 0.119, low + 0.935, thick + 0.002, 0.109, 0.081, FRAME)
        for k in range(4):
            w.box(k * thick / 3, 0.113, low, 0.076, 0.154, step + 0.025, FRAME)
    w.box(thick / 2, 0.041, 0.027, thick + 0.039, 0.226, 2.561, "yardstone")
    w.box(thick / 2, 0.094, 2.461, thick + 0.118, 0.297, 0.182, "gardenCap")
    # Top gallery and vented white-painted opening.
    w.box(thick / 2, 0.003, 30.317, thick, 0.153, 2.584, WHITE)
    window(w, thick * 0.5, 30.591, 1.972, 2.169, 3, r, head=0.43, glass="mailGlass", door=True)
    w.box(thick / 2, 0.222, 30.197, thick + 0.383, 1.15, 0.178, FRAME)
    guard(
        b,
        [
            w.point(v, t)
            for v, t in (
                (-0.064, -0.141),
                (-0.064, 0.751),
                (thick + 0.064, 0.751),
                (thick + 0.064, -0.141),
            )
        ],
        30.327,
        0.891,
        FRAME,
    )
    w.box(thick / 2, 0.225, 32.776, thick + 0.473, 1.317, 0.286, FRAME)
    head = box(x + 0.065, y + 0.076, X - 0.17, Y - 0.061)
    b.solid(head, 30.699, high - 0.146, "mailGlass", "roofFelt")
    for s in [w, b.frame((X, Y), (x, Y)), b.frame((x, y), (X, y)), b.frame((X, y), (X, Y))]:
        num = max(2, round(s.length / 1.317))
        pitch = s.length / num
        for i in range(3):
            for k in range(num):
                s.box(
                    (k + 0.5) * pitch,
                    0.006,
                    32.981 + i * 1.767,
                    pitch,
                    0.121,
                    1.731,
                    r.choice(["slatesash", "ivoryglass", "greyglass"]),
                )
            s.box(0.5 * s.length, 0.09, 32.948 + i * 1.767, s.length + 0.136, 0.147, 0.091, FRAME)
        for u in np.linspace(0, s.length, num + 1):
            s.box(u, 0.101, 32.847, 0.091, 0.138, 5.518, FRAME)
        s.box(s.length / 2, 0.056, high - 0.149, s.length + 0.217, 0.491, 0.149, "alloy")
    for sign, a in [(1, Y), (-1, y)]:
        u = fin if sign == 1 else fin + 0.154
        add = 6.294 if j and sign == 1 else 0
        c = X + add
        roof = z if sign > 0 else z - 0.386
        b.box((u + c) / 2, a, 0.097, c - u, 0.447, roof - 0.161, RED)
        b.box((u + c) / 2, a, roof - 0.53, c - u + 0.119, 0.51, 0.549, FRAME)
        freestanding = j and sign > 0
        if freestanding:
            s = b.frame((c, a), (u, a))
        else:
            s = b.frame((u, a), (c, a)) if sign < 0 else b.frame((c, a), (u, a))
        for i, (low, top) in enumerate(segments(L[1:])):
            length = s.length
            if freestanding:
                s.box(3.001, 0.193, low, 5.925, 0.186, top - low, WHITE)
                window(s, 2.437, low + 0.852, 4.388, 3.258, 4, r, out=0.276, depth=0.429, head=0.778)
                window(s, 6.984, low + 1.334, 0.862, 1.646, 1, r, out=0.221, depth=0.409, head=0.293)
            elif i % 2:
                window(
                    s,
                    length - 0.994,
                    low + 1.174,
                    0.788,
                    1.47,
                    1,
                    r,
                    head=0.422,
                    out=0.217,
                    depth=0.393,
                )
            b.box((u + c) / 2, a, low - 0.083, c - u + 0.121, 0.561, 0.222, WHITE)
        b.box((u + c) / 2, a, 30.608, c - u + 0.087, 0.513, 0.223, WHITE)
        b.box((u + c) / 2, a, 0.018, c - u + 0.052, 0.478, 2.676, "yardstone")
        for low, h in segments(L[1:]):
            frag = b.frame((x, a), (u, a)) if sign < 0 else b.frame((u, a), (x, a))
            window(
                frag,
                frag.length * 0.5,
                low + 0.077,
                frag.length - 0.118,
                h - low - 0.174,
                1,
                r,
                head=1.721,
                glass="slatesash",
            )
    if j:
        b.box(50.861, 295.789, 30.414, 9.003, 3.463, 5.176, RED)
        b.box(50.867, 295.813, 35.44, 9.237, 3.498, 0.351, WHITE)
    else:
        b.box(48.57, 254.317, 30.403, 4.357, 3.429, 4.861, RED)
        b.box(48.672, 254.362, 35.117, 4.691, 3.636, 0.398, WHITE)


def bays(b, r):
    a = 256.387
    c = 293.387
    s = b.frame((FRONT, c), (FRONT, a))
    marks = [0.0, 3.347, 10.887, 13.316, 22.375, 24.924, 32.613, 37.0]
    for x in marks:
        s.box(x, 0.32, 0.006, 0.519, 1.072, 30.944, WHITE)
        s.box(x, 0.366, 0.011, 0.55, 1.108, 0.739, "yardstone")
    for i, (x, X) in enumerate(segments(marks)):
        centre = (x + X) * 0.5
        w = X - x
        cell = w > 4.216
        for j, (z, h) in enumerate(segments(L)):
            if i == 3 and j < 3:
                continue
            if j == 0:
                s.box(centre, 0.118, 0.012, w - 0.183, 0.434, 2.756, "yardstone")
                continue
            if j >= 5 and cell:
                if j == 6:
                    window(
                        s,
                        centre,
                        z + 0.266,
                        w - 0.641,
                        h - z - 0.503,
                        6,
                        r,
                        head=0.806,
                        glass="bayglass",
                    )
                    s.box(centre, 0.274, z - 0.007, w, 0.824, 0.177, WHITE)
                else:
                    window(s, centre, z + 0.118, w - 0.543, h - z - 0.328, 6, r, head=1.184, out=0.114)
                guard(b, [s.point(t, 0.433) for t in (x + 0.239, X - 0.239)], z + 0.153, 1.121, FRAME)
            elif not cell:
                window(s, centre, z + 1.333, 1.47, h - z - 2.97, 2, r, head=0.00, profile=0.083)
                if r.random() < 0.231:
                    chiller(s, centre, z + 0.581, i, out=0.437, scale=0.878)
            elif i in (1, 5) and j == 1:
                window(s, centre, z + 1.136, 4.536, 2.63, 4, r, head=0.746)
                chiller(s, centre + 1.596, z + 0.386, j, out=0.291, scale=0.81)
            else:
                # Small central light with a smaller paired light by the pier.
                window(s, centre - 0.772, z + 1.269, 1.775, 1.633, 2, r, head=0.256)
                window(s, centre + 2.376, z + 1.078, 1.216, 1.924, 2, r, head=0.356)
                if j in (2, 4) or (j == 3 and i == 1):
                    chiller(s, centre + 2.291, z + 0.347, i, out=0.33, scale=0.799)
            s.box(centre, 0.121, z - 0.176, w, 0.366, 0.403 if j in (1, 5) else 0.233, WHITE)
        s.box(centre, 0.112, 30.405, w, 0.223, 1.163, WHITE)
    s.box(0.5 * s.length, 0.414, 30.287, s.length + 0.44, 1.462, 0.774, FRAME)
    guard(b, [s.point(u, 1.061) for u in (0, s.length)], 31.058, 1.01, FRAME)
    for u in (3.141, 32.366):
        gutter(s, u, 30.448, 0.243, 0.949)
    b.box(43.731, 249.644, 2.891, 4.6, 4.238, 27.787, RED)
    b.box(43.731, 249.644, 2.588, 4.886, 4.396, 0.34, WHITE)
    return s


# Seven concentric risers, a landing and a shorter straight rise. The
# centreline and radial copy are sampled from the physical stage after assembly.
STEP = (HEIGHT - 0.099) / 14
CENTRE = (51.659, HALL)
RADIUS = 15.227
HALF = 0.526
LANDING = 42.866


def arc(i, t):
    a = t * HALF
    d = RADIUS - i * 0.389
    return CENTRE[0] - cos(a) * d, HALL + sin(a) * d


def treads(b):
    for j in range(7):
        upper = 0.099 + STEP * (j + 1)
        edge = [arc(j, a) for a in np.linspace(-1, 1, 57)]
        g = Polygon([*edge, (FRONT + 0.124, edge[-1][1]), (FRONT + 0.124, edge[0][1])])
        b.solid(g, 0.071, upper, "yardstone", "forestone")
        b.solid(
            LineString(edge).buffer(0.038, cap_style="flat", quad_segs=2),
            upper - 0.051,
            upper + 0.007,
            "gardenCap",
        )
    for j in range(7):
        x = LANDING + 0.399 * j
        top = 0.099 + STEP * (8 + j)
        b.box((FRONT + 0.317 + x) / 2, HALL, 1.277, FRONT + 0.317 - x, 9.862, top - 1.277, "yardstone")
        b.box(x + 0.147, HALL, top - 0.047, 0.375, 9.932, 0.052, "forestone")
        b.box(x + 0.013, HALL, top - 0.034, 0.114, 9.942, 0.043, "gardenCap")
    for sign in (-1, 1):
        for j, x in enumerate((42.148, 44.739)):
            y = HALL + sign * (6.423 - 0.862 * j)
            top = 1.939 + j * 1.169
            b.box(x, y, 0.045, 2.874, 1.084, top - 0.046, "yardstone")
            b.box(x, y, top - 0.14, 2.972, 1.198, 0.151, "gardenCap")
            b.box(x, y, top, 2.788, 0.959, 0.063, "soil")
            for k in range(5):
                b.kit.instance(
                    BEDS,
                    "Laurel",
                    (x + (k - 2) * 0.539, y, top + 0.012),
                    (0.481, 0.502, 0.502),
                    k * 1.985,
                    xinli="planter",
                )
        # Open edges receive a side strip. Leave turning space between the
        # upper kerb and the curved edge of the lower landing.
        y = HALL + 5.043 * sign
        b.box(44.49, y, 1.128, 3.153, 0.146, 1.589, "yardstone")


def portal(b, s, r):
    treads(b)
    awning(s, 293.387 - HALL, 9.828, 4.421, P.CANOPY)
    g = P.ENTRY.intersection(P.WINGS)
    b.solid(g, 2.565, HEIGHT, "yardstone", "forestone")
    s = b.frame((52.294, 279.413), (52.294, 271.726))
    window(s, s.length * 0.5, HEIGHT, 7.124, 3.391, 7, r, head=0.885, glass="mailGlass", door=True)
    window(s, s.length * 0.5, 6.609, 6.916, 3.977, 7, r, head=0.865, glass="slatesash")
    s.box(s.length / 2, 0.064, 5.947, s.length, 0.476, 0.791, WHITE)
    board(s, 3.823, 6.316, "礼", "Xinli Building", 0.361, 2.002)
    for x in (47.013, 50.616):
        b.box(x, HALL, 10.639, 0.262, 1.226, 0.126, "luminaire")
    for sign, y in [(-1, 271.726), (1, 279.413)]:
        q = b.frame((FRONT, y), (52.291, y)) if sign == 1 else b.frame((52.291, y), (FRONT, y))
        window(q, q.length * 0.5, 3.208, 4.625, 2.545, 5, r, head=0.633, glass="mailGlass")
        q.box(q.length * 0.5, 0.066, HEIGHT, 6.494, 0.154, 0.53, "yardstone")
        q.box(q.length / 2, 0.073, 5.819, 6.556, 0.274, 0.573, WHITE)
    # Two coloured, anonymous machines seen in the shadow of the entrance.
    for i, finish in enumerate(("lemon", "mistcoat")):
        x, y = 49.332 + 1.133 * i, 272.284
        b.box(x, y, HEIGHT + 0.062, 1.103, 0.834, 1.898, finish)
        b.box(x, y, HEIGHT, 1.071, 0.781, 0.136, "steel")
        b.box(x, y + 0.397, HEIGHT + 0.659, 0.746, 0.109, 1.126, "mailGlass")
        b.box(x, y + 0.438, HEIGHT + 0.268, 0.693, 0.075, 0.238, "inkbike")
        b.box(x + 0.437, y + 0.44, HEIGHT + 0.946, 0.138, 0.073, 0.224, "triplex")
        for k in range(4):
            b.box(x, y + 0.47, HEIGHT + 0.841 + k * 0.217, 0.709, 0.029, 0.024, "mistcoat")
    # A real slit beneath the projection at the southwest corner.
    s = b.frame((45.753, 251.936), (45.753, 247.779))
    window(s, s.length / 2, 0.145, 3.985, 2.243, 5, r, head=0.481, door=True)


def west(kit, r):
    with component(kit, "西立面 · 两座通高楼梯与天光顶", xinli="tower") as b:
        for i, g in enumerate(P.TOWERS):
            shaft(b, r, g, i)
    with component(kit, "西门 · 玻璃雨棚、门廊和弧阶", xinli="west") as b:
        s = bays(b, r)
        portal(b, s, r)
