"""Plant and circulation inferred from 0064. The long bands of glazing,
service trunks, dark inclined arrays and outdoor fans are distinct from
the flat roof below, including on the blind side.
"""

import numpy as np
from academic_bays import joints
from academic_parts import vent
from shapely import box
from xinyi_roof import panel
from xinzhi import AROUND, PERIMETER, ZROOF, lattice, mass
from xinzhi_plan import COURT, HEIGHT, SOUTH, WEST, E, N, S, W


def bank(b, x, y, z, n, along=True, wide=False):
    """Pair a bank with a conduit and run-out downpipe. Use a separate
    transform for each bank so the back rows face the outer eaves."""
    for j in range(n):
        mid = j * 1.263
        xx, yy = (x, y + mid) if along else (x + mid, y)
        # Block, raised support feet and rain hoods above each top fan.
        vent(
            b,
            xx,
            yy,
            z + 0.16,
            1.022 if along else 1.125,
            1.108 if along else 0.987,
            1.437 if wide else 1.254,
        )
        for a in (-1, 1):
            b.box(xx + 0.391 * a, yy, z - 0.02, 0.175, 1.231, 0.206, "forestone")
        for side in (-1, 1):
            s = b.frame((xx + 0.512 * side, yy - 0.533 * side), (xx + 0.512 * side, yy + 0.533 * side))
            s.box(0.533, 0.004, z + 0.526, 0.917, 0.044, 0.887, "greyglass")
            for i in range(9):
                s.box(0.157 + 0.094 * i, 0.046, z + 0.507, 0.031, 0.062, 0.912, "zinc")
            s.box(0.817, 0.079, z + 1.345, 0.142, 0.026, 0.059, "indigo")
        b.wire(
            [
                (xx + 0.364, yy + 0.49, z + 0.363),
                (xx + 0.364, yy + 0.712, z + 0.144),
                (xx + 0.687, yy + 0.712, z + 0.132),
            ],
            0.041,
            "zinc",
            7,
        )
    length = n * 1.263 + 0.258
    if along:
        b.box(x + 0.776, y - 0.565 + length / 2, z, 0.188, length, 0.205, "alloy")
    else:
        b.box(x - 0.538 + length / 2, y + 0.758, z, length, 0.188, 0.205, "alloy")


def sky(b, x, y, w, n, z=ZROOF):
    # Double-pitched glazed strip on raised kerb.
    for i in range(n):
        xx = x + (w + 0.161) * i
        b.box(xx, y, z - 0.025, w, 3.143, 0.567, "steel")
        for side in (-1, 1):
            for f in np.arange(-0.5, 0.499, 0.25):
                a = xx + f * w
                c = a + w * 0.25
                p = (a, y, z + 0.970)
                q = (a, y + side * 1.568, z + 0.543)
                u = (c, y + side * 1.568, z + 0.543)
                v = (c, y, z + 0.970)
                b.poly([p, q, u, v] if side < 0 else [p, v, u, q], "bayglass")
                b.rod(p, q, 0.022, "zinc", 6)
                b.rod(q, u, 0.037, "zinc", 6)
                b.rod(p, v, 0.026, "zinc", 6)
            a = xx + side * w * 0.5
            triangle = [(a, y - 1.568, z + 0.543), (a, y + 1.568, z + 0.543), (a, y, z + 0.97)]
            b.poly(triangle if side > 0 else triangle[::-1], "railgrey")
            b.wire(triangle, 0.032, "alloy", 6)


def lift(b):
    x, y = WEST + 2.788, SOUTH + 6.367
    b.box(x - 1.546, y, 0.069, 3.623, 8.493, 35.073, "soffit")
    b.box(x + 0.512, y, 0.087, 1.634, 8.568, 35.211, "shutter")
    s = b.frame((x + 1.81, y - 4.364), (x + 1.81, y + 4.364))
    lattice(s, 0, 8.728, 0.142, 35.138, -0.105, 6, "clearview", 16, 0.144)
    for z in (5.452, 10.528, 14.797, 19.564, 23.008, 27.52, 32.373):
        s.box(4.36, -0.119, z, 8.689, 0.32, 0.354, "steel")
    for side in (-1, 1):
        b.box(x - 0.791, y + side * 4.323, 0.096, 5.227, 0.202, 35.147, "steel")
        b.box(x + 0.546, y + side * 4.445, 33.025, 0.574, 0.061, 1.492, "slatesash")
    b.box(x - 0.773, y, 35.146, 5.332, 9.049, 0.225, "steel")
    b.box(x - 0.773, y, 35.367, 5.293, 9.013, 0.052, "alloy")
    for j in range(4):
        b.box(x - 0.744, y - 2.69 + j * 1.833, 35.416, 5.19, 0.034, 0.039, "zinc")


def roof(kit):
    z = ZROOF
    with mass(kit, "屋面 · 变形缝、防护网和桥架") as b:
        skin = box(W + 1.287, S + 1.287, E - 1.287, N - 1.287).difference(
            COURT.buffer(0.624, join_style="mitre")
        )
        joints(b, skin, z + 0.001, 7.918, 8.143, "roofRepair", 0.124)
        for i, ring in enumerate((PERIMETER, AROUND)):
            off = -0.645 if i else -1.226
            for p, c in zip(ring, ring[1:]):
                s = b.frame(p, c)
                l = s.length
                s.box(l / 2, off, z, l, 0.148, HEIGHT - z + 0.018, "railgrey")
                for h in (0.476, 0.921):
                    s.box(l / 2, off, z + h, l, 0.062, 0.064, "steel")
                for x in np.linspace(0.185, l - 0.185, int(l / 0.179)):
                    s.box(x, off, z + 0.397, 0.018, 0.028, 0.536, "zinc")
        for a, c, y in [(-159.68, -91.513, 293.071), (-159.818, -90.733, 354.413)]:
            b.box((a + c) / 2, y, z + 0.076, c - a, 0.383, 0.334, "railgrey")
            b.box((a + c) / 2, y, z + 0.381, c - a, 0.416, 0.049, "alloy")
            for x in np.arange(a + 0.087, c, 3.628):
                b.box(x, y, z, 0.209, 0.685, 0.148, "forestone")
        for x in (-157.445, -97.712):
            b.box(x, 324.02, z + 0.091, 0.511, 62.26, 0.262, "alloy")
            for y in np.arange(293.6, 354.518, 2.461):
                b.box(x, y, z, 0.746, 0.115, 0.155, "forestone")
    with mass(kit, "屋面 · 天窗与斜板") as b:
        sky(b, -145.063, 347.778, 6.862, 6)
        sky(b, -142.167, 300.178, 6.879, 6)
        for i in range(12):
            panel(b, -105.743, 299.458 + 3.169 * i, z, 7, 1.453, 2.103, 0.509)
        for j in range(2):
            panel(b, -150.583, 293.791 + j * 2.887, z, 22, 1.521, 2.019, 0.435)
    with mass(kit, "屋面 · 院内玻璃竖井") as b:
        lift(b)
    with mass(kit, "屋面 · 室外机与检修间") as b:
        for x, y, n, a in [
            (-154.341, 349.2, 5, True),
            (-156.611, 349.2, 5, True),
            (-109.621, 294.422, 6, False),
            (-107.631, 296.379, 5, False),
            (-103.419, 357.128, 5, False),
            (-157.636, 336.735, 4, True),
            (-158.566, 295.673, 4, False),
        ]:
            bank(b, x, y, z, n, a)
        for x, y, h in [(-97.614, 340.319, 2.18), (-155.673, 323.076, 1.477)]:
            b.box(x, y, z - 0.031, 4.179, 6.623, h, "greycourse")
            b.box(x, y, z + h - 0.04, 4.373, 6.851, 0.104, "forestone")
            for j in range(6):
                b.box(x, y - 2.615 + j * 1.017, z + h + 0.063, 4.161, 0.026, 0.037, "railgrey")
            b.box(x - 2.091, y - 0.977, z, 0.127, 1.543, h - 0.168, "railgrey")
            for j in range(3):
                b.box(x - 2.15, y - 0.952, z + 0.372 + 0.09 * j, 0.071, 1.314, 0.042, "steel")
        for t in range(2):
            x, y = -152.33, 322.577 + t * 1.463
            b.cyl(x, y, z, 0.824, 0.587, "flagCrimson", 17)
            b.cyl(x, y, z + 0.816, 0.064, 0.505, "zinc", 17)
        for x, y in [
            (-122.161, 352.623),
            (-144.259, 354.283),
            (-136.624, 296.335),
            (-108.626, 340.178),
        ]:
            b.box(x, y, z + 0.018, 2.778, 1.534, 0.231, "forestone")
            for dy in (-0.332, 0.332):
                b.rod((x - 1.23, y + dy, z + 0.465), (x + 1.107, y + dy, z + 0.465), 0.306, "oxide", 16)
                b.rod(
                    (x + 1.059, y + dy, z + 0.465),
                    (x + 1.385, y + dy, z + 0.465),
                    0.301,
                    "alloy",
                    16,
                    0.166,
                )
