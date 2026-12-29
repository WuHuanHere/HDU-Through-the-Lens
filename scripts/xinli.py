"""No. 3. Red and chalk classroom bands, deep paired window reveals,
stepped vents and a light screen on the setback roof. No. 2 and No. 3 have
different modules, even though the smaller aluminium details are similar.
"""

from math import cos, pi, sin, tau
from random import Random

import numpy as np
import xinli_plan as P
from academic_bays import RED, gallery, guard, joints
from academic_parts import FRAME, WHITE, chiller, gutter, vent, window
from faculty_lettering import disk
from mesh import segments
from shapely import box
from xinli_plan import FLOORS as L
from xinli_plan import HIGH
from xinyi import window_bank


def component(kit, title, **data):
    return kit.mesh(P.GROUP, "信礼楼 · " + title, host=P.OWNER, basis=P.BASIS, **data)


def parapet(b, g, top, h=1.426, rail=True):
    # Keep a shallow parapet with a real section and roof behind it.
    b.solid(g, top - h - 0.23, top - h + 0.026, "roofFelt")
    ring = g.buffer(0.088, join_style="mitre").difference(g.buffer(-0.227, join_style="mitre"))
    b.solid(ring, top - h - 0.209, top - 0.044, WHITE)
    b.solid(ring.buffer(0.023, join_style="mitre"), top - 0.045, top, "porcelain", "alloy")
    joints(b, g.buffer(-0.23), top - h + 0.025, 8.29, 7.913, "roofRepair", 0.098)
    if rail:
        for u, v in segments(g.exterior.coords):
            d = np.linalg.norm(np.array(u) - v)
            if d < 1.4:
                continue
            s = b.frame(u, v)
            s.box(d / 2, 0, top + 0.144, d, 0.044, 0.046, "alloy")
            for x in np.linspace(0, d, int(d / 2.21) + 2):
                s.box(x, 0, top - 0.008, 0.04, 0.046, 0.177, "alloy")


def light(s, mid, z, h, w, r, wide=False, plant=False, offset=0):
    # Paired classroom panes with a darker adjacent box for the AC units.
    n = 3 if wide else 2
    window(
        s,
        mid,
        z,
        w,
        h,
        n,
        r,
        head=0.617 if h > 2 else 0.329,
        fold=True,
        out=0.099 + offset,
        depth=0.246 + offset,
        profile=0.081,
    )
    if plant:
        chiller(s, mid + min(0.543, w * 0.18), z - 0.664, int(mid), out=0.332 + offset, scale=0.905)


def front(s, modules, r, aux=False):
    pitch = s.length / modules
    w = pitch / 2
    for j in range(modules + 1):
        x = pitch * j
        s.box(x, 0.124, 0.013, 0.623, 0.684, P.HIGH - 1.305, WHITE)
        for z in L[1:]:
            s.box(x, 0.375, z - 0.29, 0.71, 0.279, 0.318, FRAME)
    for i in range(modules):
        mid = (i + 0.5) * pitch
        # Two-daylight modules. End rooms have more brick at the sills.
        for k, (z, h) in enumerate(segments(L)):
            dh = h - z
            m = "yardstone" if not k else (RED if k == 6 or aux else WHITE)
            apron = 0.817 if not k else (1.494 if k == 6 else 0.984)
            s.box(mid, 0.051, z - 0.161, pitch - 0.413, 0.215, apron, m)
            if k:
                s.box(mid, 0.213, z - 0.267, pitch + 0.078, 0.338, 0.249, FRAME)
            for side in (-1, 1):
                u = mid + side * w * 0.516
                rise = 0.693 if not k else 1.158 if k < 6 else 1.424
                gap = dh - rise - (0.534 if not k else 0.785 if k == 6 else 0.593)
                outer = w * (0.614 if k in (0, 6) else 0.833)
                light(
                    s,
                    u,
                    z + rise,
                    gap,
                    outer,
                    r,
                    wide=k not in (0, 6),
                    plant=k >= 1 and r.random() < (0.53 if k == 6 else 0.39),
                    offset=0.087,
                )
                if k not in (0, 6):
                    # Slim secondary rail and a shallow tiled sill.
                    s.box(u, 0.353, z + 0.861, outer + 0.162, 0.533, 0.241, WHITE)
                    for j in range(3):
                        s.box(u, 0.344, z + 1.341 + 0.152 * j, outer + 0.056, 0.034, 0.031, "alloy")
                    for e in (-0.467, 0, 0.467):
                        s.box(u + e * outer, 0.351, z + 1.148, 0.037, 0.044, 0.541, "alloy")
            s.box(mid, 0.19, z - 0.129, 0.37, 0.444, dh + 0.093, WHITE if k < 6 else RED)
    if s.length > 16:
        gutter(s, s.length - 0.156, 30.839, bottom=0.181, depth=0.501)
    s.box(s.length / 2, 0.127, 30.636, s.length + 0.44, 0.423, 1.575, WHITE)


def notch(s, r):
    for i, (z, h) in enumerate(segments(L)):
        if i < 1:
            continue
        window(s, s.length / 2, z + 1.048, 1.972, h - z - 2.093, 2, r, head=0.389, fold=False)
        if i % 2 or i > 4:
            chiller(s, 0.764, z + 0.293, i, scale=0.783)
        s.box(s.length / 2, 0.157, z - 0.139, s.length + 0.132, 0.434, 0.198, WHITE)


def endwall(b, s, r, west=False):
    length = s.length
    lower = 2.966 if west else 3.142
    s.box(length * 0.5, 0.049, 0.095, length, 0.239, lower - 0.104, "yardstone")
    for z in L[1:-1]:
        s.box(0.5 * length, 0.087, z - 0.169, length + 0.091, 0.322, 0.757, WHITE)
    s.box(length * 0.5, 0.121, 30.588, length + 0.338, 0.453, 1.572, WHITE)
    for u in (0.139, length - 0.139):
        s.box(u, 0.078, 0.001, 0.472, 0.341, 31.399, WHITE)
    if not west:
        for z, h in segments(L):
            if z < 1:
                window(s, length - 2.007, z + 0.23, 3.724, 2.165, 4, r, head=0.489, door=True)
                continue
            window(
                s, length - 2.083, z + 0.251, 3.593, h - z - 0.461, 4, r, head=0.838, glass="bayglass"
            )
            guard(b, [s.point(length - 3.811, 0.341), s.point(length - 0.393, 0.341)], z + 0.386, 1.016)
        for j in range(4):
            s.box(length - 2.106, 0.309 + j * 0.298, 0.058, 3.848, 0.338, 0.253 - 0.057 * j, "stone2")
    z = 22.736 if west else 23.192
    disk(s, 4.98 if west else 5.338, z, "礼", 3, out=0.146, r=0.707)


def south(kit, r, t):
    with component(kit, "南翼 · 阶地、采光凹口与层带", **t) as b:
        g = P.WINGS
        b.solid(g.difference(P.LOW_PASS), -0.097, 2.568, RED)
        b.solid(g, 2.566, 2.605, "soffit")
        b.solid(g.difference(P.ENTRY), 2.601, 11.047, RED)
        b.solid(g.intersection(P.ENTRY), 10.743, 11.078, "soffit")
        b.solid(g, 11.045, 30.745, RED)
        parapet(b, g, HIGH)
        b.solid(P.STEP, -0.113, 30.739, RED)
        b.solid(P.TERRACE, -0.122, 30.614, RED)
        for x, X, y, n in [
            (41.337, 57.738, 237.51, 2),
            (61.305, 82.241, 235.128, 2),
            (85.614, 106.446, 235.128, 2),
            (109.875, 126.389, 238.277, 2),
        ]:
            front(b.frame((x, y), (X, y)), n, r)
        for a, c in [(57.881, 61.304), (82.241, 85.614), (106.446, 109.875)]:
            notch(b.frame((a, 238.277), (c, 238.277)), r)
        for x, sign in ((61.305, -1), (82.24, 1), (85.614, -1), (106.446, 1)):
            s = (
                b.frame((x, 235.128), (x, 238.277))
                if sign == 1
                else b.frame((x, 238.277), (x, 235.128))
            )
            for j, z in enumerate(L[1:-1]):
                window(s, 1.856, z + 1.231, 1.151, 2.063, 2, r)
                if j != 1:
                    chiller(s, 3.261, z + 0.689, j, scale=0.756)
        endwall(b, b.frame((126.481, 238.291), (126.481, 251.67)), r)
        endwall(b, b.frame((41.051, 247.666), (41.051, 237.51)), r, True)
        # The easterly slot stops beneath a narrow return, visible from 0140.
        for j, z in enumerate(L[1:-1]):
            s = b.frame((126.5, 251.67), (130.493, 251.67))
            window(s, 1.855, z + 1.623, 1.727, 1.546, 2, r)
            s.box(1.987, 0.044, z - 0.128, 4.173, 0.173, 0.184, WHITE)
        gallery(b.frame((126.421, 260.527), (60.989, 260.527)), L, r, n=8, ribbon=True, plant=True)
        s = b.frame((60.854, 260.54), (60.854, 284.531))
        window_bank(s, L, r, 5, width=2.039)
        s.box(s.length / 2, 0.028, 30.719, s.length, 0.196, 1.564, WHITE)
        for z in L[2:-1]:
            b.box(P.FRONT, 249.932, z - 0.124, 0.281, 4.849, 0.257, WHITE)
    with component(kit, "东际玻璃梯井") as b:
        compact_stair(b, r)


def compact_stair(b, r):
    from xinyi_east import strip

    g = P.RISER
    x, y, X, Y = g.bounds
    b.solid(g, -0.104, 31.846, RED)
    for z, t in segments(L):
        if z > 1:
            b.box(130.454, 256.511, z - 0.11, 0.311, 9.813, 0.153, WHITE)
        strip(b, X, y, Y, z + 0.177, t - 0.026, r)
        s = b.frame((130.44, y), (X, y))
        window(s, 0.589, z + 0.237, 0.987, t - z - 0.344, 1, r, glass="bayglass")
        s = b.frame((X, Y), (130.44, Y))
        window(s, 0.508, z + 0.23, 0.912, t - z - 0.343, 1, r, glass="bayglass")
    b.box(X, (y + Y) / 2, L[-1], 0.463, Y - y, 1.349, WHITE)
    gutter(b.frame((130.491, 251.739), (130.491, 254.91)), 1.627, 31.081)


def reflector(b, x, y, z, theta):
    # Curved reflector with a thin lip, ear and two struts.
    normal = np.r_[cos(theta) * 0.669, sin(theta) * 0.669, 0.7433]
    u = np.r_[sin(theta), -cos(theta), 0.0]
    v = np.cross(normal, u)
    centre = np.r_[x, y, z + 1.571]
    b.cyl(x, y, z, 0.236, 0.778, "plinth", 32)
    b.cyl(x, y, z + 0.226, 1.403, 0.091, "zinc", 14)
    n = 40
    start = len(b.v)
    b.v.append(tuple(centre))
    for i in range(1, 10):
        d = i * 0.143
        for j in range(n):
            a = j * tau / n
            b.v.append(tuple(centre + d * (cos(a) * u + sin(a) * v) + normal * (0.197 * d * d)))
        for j in range(n):
            m = start + 1 + n * (i - 1)
            a, c = m + j, m + (j + 1) % n
            if i == 1:
                b.face([start, a, c], "cloudcoat")
            else:
                b.face([a - n, a, c, c - n], "cloudcoat")
    b.wire(b.v[-n:] + [b.v[-n]], 0.027, "porcelain")
    focus = centre + normal * 1.143
    for a in (0, pi * 0.66, pi * 1.34):
        b.rod(centre + 1.29 * (u * cos(a) + v * sin(a)) + 0.317 * normal, focus, 0.018, "zinc")
    b.rod(focus, focus - 0.139 * normal, 0.125, "soffit")


def roof(kit, r):
    z = HIGH - 1.39
    with component(kit, "屋面预留洞、机房与碟面") as b:
        for x, y, X, Y, h in [
            (50.637, 251.434, 74.418, 257.056, 36.038),
            (117.305, 251.377, 124.069, 260.37, 36.016),
        ]:
            g = box(x, y, X, Y)
            b.solid(g, z - 0.164, h - 0.314, RED)
            parapet(b, g, h, 1.074, rail=False)
            s = b.frame((x, y), (X, y))
            window(s, s.length * 0.48, z - 0.019, 2.084, 2.395, 3, r, head=0.484, door=True)
            for u in np.arange(2.122, s.length - 1.676, 3.241):
                if abs(u - s.length * 0.48) < 1.994:
                    continue
                s.box(u, 0.089, z + 1.229, 1.397, 0.236, 0.982, "grilleIron")
                for j in range(8):
                    s.box(u, 0.206, z + 1.29 + j * 0.113, 1.304, 0.046, 0.047, "alloy")
        for x in [
            63.328,
            66.257,
            68.18,
            80.424,
            82.696,
            84.29,
            86.398,
            88.444,
            90.143,
            99.893,
            100.926,
            103.293,
            105.726,
        ]:
            vent(b, x, 259.139, z, w=0.975, d=0.771, h=1.117)
        for x, angle in [(89.391, -0.514), (95.63, -1.184)]:
            reflector(b, x, 255.611, z, angle)
        b.wire(
            [
                (58.674, 251.513, z - 0.013),
                (58.723, 243.296, z + 0.087),
                (73.869, 243.197, z + 0.081),
                (87.827, 249.48, z + 0.083),
                (87.827, 256.037, z + 0.086),
                (89.379, 255.591, z + 0.061),
            ],
            0.063,
            "alloy",
            10,
        )
        for j in range(58):
            x = r.uniform(44.134, 124.017)
            y = r.uniform(238.694, 260.009)
            rect = box(x - 0.447, y - 0.329, x + 0.447, y + 0.329)
            if P.SOUTH.contains(rect):
                b.box(
                    x,
                    y,
                    z - 0.041,
                    r.uniform(0.423, 0.912),
                    0.611,
                    0.069,
                    "roofRepair",
                    r.uniform(-0.17, 0.17),
                )
        g = box(46.113, 256.46, 55.034, 292.28)
        for i in range(8):
            x, y = 50.39, 258.464 + 4.369 * i
            b.box(x, y, z - 0.068, 7.901, 4.312, 0.19, "roofRepair")
            for n in range(7):
                b.box(x + 1.1 * (n - 3), y, z + 0.105, 0.017, 4.247, 0.028, "alloy")
        guard(b, list(g.exterior.coords), z + 0.133, 0.949, FRAME)


def build(kit, f, t):
    from xinli_hall import west
    from xinli_north import auditorium

    r = Random(502268384)
    south(kit, r, t)
    roof(kit, r)
    west(kit, r)
    auditorium(kit, r)
