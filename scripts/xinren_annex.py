"""Lower SW return, exposed pool staircase, roof utility rooms and the
screen wall with two doorways. See 0056 and 0140. Door widths inferred."""

import numpy as np
from academic_bays import RED, guard
from academic_parts import FRAME, WHITE, chiller, ladder, vent, window
from faculty_lettering import disk
from scipy.interpolate import CubicSpline
from shapely import LineString, box
from teaching_faces import cornice, ends, spandrel
from xinren_plan import A_RETURN, ANNEX, WEST_S, piece

ANNEX_TOP = 15.46
LOW = (0.087, 2.893, 6.82, 10.869, 15.38)


def screen(kit):
    x, y = np.array(
        [
            (70.436, 132.79),
            (77.21, 132.335),
            (82.99, 135.35),
            (88.32, 138.46),
            (91.45, 139.45),
            (95.71, 140.1),
            (99.66, 139.891),
        ]
    ).T
    curve = CubicSpline(x, y, bc_type="natural")
    with piece(
        kit, "南庭 · 弧形红墙和双门", ends="West and east crown in 0140. Curve and gap widths inferred."
    ) as b:
        for lo, hi, door in [
            (70.436, 92.49, False),
            (92.49, 93.879, True),
            (93.879, 96.54, False),
            (96.54, 97.85, True),
            (97.85, 99.66, False),
        ]:
            xs = np.linspace(lo, hi, max(3, round((hi - lo) * 1.93)))
            line = LineString(np.c_[xs, curve(xs)])
            poly = line.buffer(0.278, cap_style="flat")
            if door:
                b.solid(poly, 2.491, 4.726, RED)
                b.solid(poly, 6.014, 6.613, RED)
                b.solid(line.buffer(0.334, cap_style="flat"), 4.679, 4.741, WHITE)
                b.solid(line.buffer(0.329, cap_style="flat"), 2.473, 2.516, "slate")
            else:
                b.solid(poly, -0.182, 6.584, RED)
                b.solid(line.buffer(0.333, cap_style="flat"), 0.007, 0.385, WHITE)
            b.solid(line.buffer(0.396, cap_style="flat"), 6.562, 6.968, WHITE)
            b.solid(line.buffer(0.248, cap_style="flat"), 6.946, 7.064, "porcelain")
            b.solid(line.buffer(0.227, cap_style="flat"), 7.051, 7.073, "alloy")


def shelter(b, r):
    # Long upper shelter terminating over the edge of the southern basin.
    a, c = 57.513, 64.238
    d = 122.568
    w = c - a
    mid = (a + c) / 2
    for x in (a + 0.274, c - 0.274):
        for y in (123.117, 128.595, 133.824):
            b.box(x, y, -0.164, 0.628, 0.638, 10.384, WHITE)
            b.box(x, y, 0.045, 0.723, 0.722, 0.923, "greycourse")
        b.box(x, 128.92, 9.672, 0.394, 13.105, 0.482, "soffit")
        b.box(x, 128.986, 10.118, 0.195, 13.236, 0.297, "zinc")
        for y in (129.397, 132.951):
            b.box(x, y, 6.722, 0.388, 0.369, 3.331, FRAME)
        for h in (3.145, 6.521):
            guard(b, [(x, 127.96), (x, 135.44)], h, 1.098, FRAME)
    for h in (3.145, 6.521):
        b.box(mid, 131.937, h - 0.335, w, 7.135, 0.342, WHITE)
        b.box(mid, 131.937, h, w - 0.218, 7.034, 0.038, "greycourse")
        guard(b, [(a, 128.443), (c, 128.443)], h, 1.048, FRAME)
    for j in range(8):
        y = d + j * 1.615
        b.box(mid, y, 10.068, w + 0.236, 0.162, 0.217, "zinc")
        for k in range(3):
            b.box(
                a + (k + 0.5) * w / 3,
                y + 0.806,
                10.231,
                w / 3 - 0.031,
                1.598,
                0.074,
                "slatesash" if j < 4 else "bayglass",
            )
    for j in range(4):
        b.box(a + w * j / 3, 129.048, 10.107, 0.083, 13.237, 0.231, "alloy")
    s = b.frame((a, 128.347), (c, 128.347))
    window(
        s, w / 2, 6.671, w - 0.649, 3.251, 6, r, head=0.873, depth=0.259, out=0.116, glass="clearview"
    )
    for x in (a, c):
        s = b.frame((x, 135.45), (x, 128.34)) if x == a else b.frame((x, 128.34), (x, 135.45))
        window(s, s.length * 0.5, 6.702, s.length - 0.332, 3.101, 6, r, head=0.846, glass="bayglass")
    s = b.frame((a, 135.45), (c, 135.45))
    for j in (0, 1):
        window(
            s,
            w * 0.5,
            0.132 if not j else 3.24,
            w - 0.73,
            2.82,
            6,
            r,
            head=0.634,
            depth=0.251,
            out=0.13,
            door=True,
        )
    for x in (56.892, 64.825):
        b.box(x, 133.86, -0.111, 0.734, 3.302, 12.545, WHITE)
    b.box(mid, 133.913, 12.095, 8.58, 3.314, 0.653, WHITE)
    for x in (57.55, 59.814, 62.08, 64.29):
        b.box(x, 133.919, 11.974, 0.086, 3.429, 0.224, "zinc")
    b.box(mid, 133.913, 12.707, 8.506, 3.238, 0.074, "bayglass")


def rooms(b, r):
    top = box(48.322, 142.98, 57.258, 154.85)
    mid = box(49.229, 143.236, 63.873, 162.20)
    b.solid(mid, 15.421, 24.419, RED)
    b.solid(top, 15.48, 19.061, WHITE)
    cornice(b, top, 19.132)
    for s in (b.frame((48.322, 142.98), (56.27, 142.98)), b.frame((48.322, 154.85), (48.322, 142.98))):
        s.box(s.length * 0.5, 0.155, 15.82, s.length, 0.335, 0.897, RED)
        window(
            s,
            s.length * 0.5,
            16.753,
            s.length - 0.224,
            1.86,
            round(s.length / 0.913),
            r,
            head=0,
            out=0.153,
        )
    cold = box(56.18, 139.768, 60.416, 152.317)
    b.solid(cold, 15.38, 24.472, WHITE)
    b.solid(cold.buffer(0.471, join_style="mitre"), 24.387, 24.793, WHITE)
    b.solid(cold.buffer(0.21, join_style="mitre"), 24.776, 24.842, "zinc")
    b.box(58.346, 145.884, 24.833, 3.665, 11.767, 0.024, "roofFelt")
    b.box(58.64, 142.124, 24.864, 2.807, 4.106, 0.043, "alloy")
    for y in (141.88, 145.24, 148.37):
        b.box(56.159, y, 19.05, 0.136, 3.33, 4.344, RED)
        s = b.frame((56.15, y + 1.69), (56.15, y - 1.68))
        window(s, 1.464, 20.228, 1.588, 1.729, 2, r, head=0, out=0.121)
        chiller(s, 2.004, 19.581, 0, scale=0.816)
    s = b.frame((56.18, 139.768), (60.416, 139.768))
    window(s, 2.127, 15.734, 3.165, 3.159, 4, r, depth=0.295, head=1.147)
    window(s, 2.127, 20.415, 3.003, 3.439, 3, r, head=0.497, glass="mailGlass")
    s.box(2.121, 0.151, 18.963, 3.929, 1.247, 1.482, WHITE)
    for x in (0.284, 3.918):
        s.box(x, 0.362, 15.516, 0.393, 1.175, 8.913, WHITE)
    s = b.frame((56.18, 151.099), (56.18, 139.768))
    window(s, 5.667, 23.392, 11.11, 0.879, 10, r, head=0, out=0.142)
    cornice(b, mid, 24.621)
    for y in (147.12, 150.739):
        vent(b, 61.715, y, 24.702, 1.512, 1.378, 1.082)
    # Staff access to the small deck.
    s = b.frame((60.416, 143.236), (63.873, 143.236))
    for z in (15.756, 20.057):
        window(s, 1.724, z, 1.669, 2.257, 2, r, head=0.367, door=True)
    ladder(s, 0.417, 15.572, 9.764)


def build(kit, r):
    with piece(kit, "一教 · 临水裙房、窄窗和检修屋面") as b:
        b.solid(ANNEX, -0.132, 15.405, RED)
        cornice(b, ANNEX, ANNEX_TOP, rails=True)
        spandrel(b.frame((33.83, 135.45), (57.153, 135.45)), LOW, r, 3)
        s = b.frame((57.15, 135.45), (65.21, 135.45))
        for z in (7.372, 11.114):
            window(s, s.length * 0.5, z, s.length - 0.846, 3.376, 7, r, head=0.762, out=0.179)
        spandrel(b.frame((65.21, 135.45), (65.21, 142.33)), LOW, r, 1)
        spandrel(b.frame((44.35, 147.90), (33.83, 147.9)), LOW, r, 2)
        s = b.frame((33.83, 147.9), (33.83, 135.45))
        ends(s, LOW)
        for h in (3.268, 7.467, 11.327):
            window(s, 10.994, h, 1.678, 2.551, 2, r)
        # Cap blade on the west side of the glazing. Kept behind the mapped water edge.
        b.solid(A_RETURN, -0.177, 18.078, "bayglass")
        b.box(28.574, 143.803, 0.01, 0.498, 4.77, 19.319, RED)
        b.box(28.574, 143.803, 19.315, 0.545, 4.824, 0.129, WHITE)
        s = b.frame((28.325, 146.168), (28.325, 141.418))
        for z in (2.72, 5.978, 9.357, 12.392, 14.915, 17.632):
            s.box(2.015, 0.044, z, 4.058, 0.098, 0.345, WHITE)
        disk(s, 1.549, 16.152, "仁", 1, r=0.639)
        s = b.frame((28.57, 137.68), (33.83, 137.68))
        for j in range(8):
            z = 0.23 + 2.178 * j
            window(
                s,
                s.length / 2,
                z,
                s.length - 0.112,
                2.19,
                3,
                r,
                profile=0.046,
                fold=False,
                out=0.045,
                head=0.402,
                frame="steel",
                glass="mailGlass",
            )
        s = b.frame((28.57, 141.42), (28.57, 137.68))
        for j in range(8):
            window(
                s,
                s.length / 2,
                0.22 + 2.18 * j,
                s.length - 0.097,
                2.16,
                2,
                r,
                profile=0.047,
                out=0.049,
                fold=False,
                head=0.512,
                frame="steel",
                glass="mailGlass",
            )
        s = b.frame((33.83, 146.21), (28.57, 146.21))
        ends(s, (*LOW, 18.25))
        b.box(33.812, 143.828, 15.187, 0.393, 4.768, 5.967, RED)
        b.box(33.812, 143.828, 21.148, 0.412, 4.841, 0.11, WHITE)
        cornice(b, A_RETURN, 18.011)
        b.solid(WEST_S, -0.119, 19.016, RED)
        cornice(b, WEST_S, 19.071)
        ends(b.frame((40.34, 160.20), (40.34, 156.42)), (*LOW, 19.078))
        s = b.frame((40.34, 156.42), (44.35, 156.42))
        for j in LOW[:-1]:
            window(s, 1.773, j + 0.627, 2.494, 2.159, 3, r)
        for x in (37.25, 41.208, 53.158, 62.347):
            vent(b, x, 141.24, 15.555, 0.913, 0.722, 0.717)
        rooms(b, r)
    with piece(kit, "南庭 · 侧廊与玻璃棚") as b:
        shelter(b, r)
    screen(kit)
