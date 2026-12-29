"""Western bleachers, announcer's box and rear gallery.

The press apron and west return are anchored in w547180569. It omits
long wings visible in 0203_0667. A separate 2020 estimated polygon
1146647 (3D-GloBFP X) has an approximately 137 m arm. Do not snap to
that footprint or combine lawn-grade seats with the swimming building.
"""

import math
from random import Random

from shapely import box, union_all
from sport import SPORT

OWNER = "w547180569"
CY = 755.028
END = 66.18
TOP = 15.703
FACE = -357.946
BACK = -365.704
EAVE = 12.89
WEST = BACK - 1.01
EAST = FACE + 1.642
REF = "HDU 18, 0203_0667/0812. OSM and Che et al., 3D-GloBFP X 2434 row 1146647."


def revise(f, t):
    if f.uid == OWNER:
        t.update(
            height_m=TOP,
            storeys=2,
            reference=REF,
            height_basis="Uncertain 15.7 m crest from a weak match on the long west wing, canopy height estimated from 0203.",
            status="保留原主席台正面与西侧短翼定位。照片、旧高度片提示的南北延伸及浅拱屋面为推定，座数、窗格与楼梯亦非测绘。",
        )


def footprint():
    return union_all(
        [
            box(BACK, CY - END, FACE, CY + END),
            box(BACK, CY - 59.4, -349.875, CY + 59.4),
            box(-396, 730, -364, 741),
        ]
    )


def gallery(b, f):
    # L-shaped stem of the OSM press block. Keep clear of the pool apron.
    annex = f.g.intersection(box(-396, 727, BACK + 0.04, 747))
    b.solid(annex, -0.14, 5.745, "hydroClay", "roofFelt")
    for j in range(17):
        x = -366.734 - 1.687 * j
        for y, d in ((731.854 + (x + 375) * 0.01, -1), (740.854 + (x + 375) * 0.01, 1)):
            b.box(x, y + d * 0.14, 1.972, 1.201, 0.153, 2.18, "glass2")
            b.box(x, y + d * 0.221, 1.901, 1.416, 0.148, 0.114, "white")
            b.box(x, y + d * 0.224, 3.665, 1.223, 0.112, 0.076, "railgrey")
    # The rear shoulder is tall, even at the two open ends of the deck.
    b.box((BACK + FACE) / 2, CY, -0.11, FACE - BACK, END * 2, EAVE + 0.11, "hydroClay")
    for x, k in [(FACE, 1), (BACK, -1)]:
        for i in range(-15, 16):
            y = CY + 4.217 * i
            if k == 1 and i > 8:
                continue
            for z in [1.125, 5.56, 9.95] if k < 0 else [9.95]:
                b.box(x + k * 0.034, y, z, 0.086, 3.781, 1.787, "glass2" if i % 3 else "glass")
                b.box(x + k * 0.084, y, z, 0.122, 0.094, 1.818, "railgrey")
                for d in (-1, 1):
                    b.box(x + k * 0.089, y + d * 1.874, z, 0.14, 0.091, 1.796, "soffit")
                    b.box(x + k * 0.073, y, z + 0.872 + d * 0.914, 0.179, 3.86, 0.093, "soffit")
            if i % 3 == 1:
                b.cyl(x + k * 0.096, y + 2.013, 0.118, EAVE - 0.123, 0.056, "silver", 8)
        for z in (0.32, 5.51, 9.712, EAVE - 0.204):
            b.box(x + k * 0.044, CY, z, 0.213, END * 2 + 0.047, 0.137, "stone2")
    for s in (-1, 1):
        y = CY + s * END
        for dx in (-2.612, 0, 2.612):
            x = (BACK + FACE) / 2 + dx
            b.box(x, y + s * 0.052, 0.457, 2.134, 0.126, EAVE - 0.613, "glass2")
            for z in (1.973, 4.773, 8.233, 11.122):
                b.box(x, y + s * 0.119, z, 2.228, 0.114, 0.069, "railgrey")
            b.box(x + 1.253, y + s * 0.118, 0.085, 0.368, 0.332, EAVE + 0.174, "hydroClay")
        b.box((BACK + FACE) / 2, y + s * 0.289, 3.195, 7.496, 0.934, 0.155, "concrete")

    def at(i, y, z=0):
        u = i / 20
        return (WEST + (EAST - WEST) * u, y, EAVE + 0.04 + 4 * u * (1 - u) * (TOP - EAVE - 0.07) + z)

    for i in range(20):
        lo = CY - END - 1.018
        hi = CY + END + 1.018
        for z, m in [(0, "shadeSkin"), (-0.487, "railgrey")]:
            b.poly([at(i, lo, z), at(i + 1, lo, z), at(i + 1, hi, z), at(i, hi, z)], m)
        for y in (lo, hi):
            b.poly([at(i, y), at(i + 1, y), at(i + 1, y, -0.501), at(i, y, -0.501)], "cap")
            b.rod(at(i, y, -0.515), at(i + 1, y, -0.515), 0.073, "silver", 7)
            inner = y + math.copysign(1.018, CY - y)
            b.poly(
                [
                    at(i, inner, -0.181),
                    at(i + 1, inner, -0.181),
                    (*at(i + 1, inner)[:2], EAVE - 0.123),
                    (*at(i, inner)[:2], EAVE - 0.123),
                ],
                "hydroClay",
            )
        b.rod(at(i, lo), at(i, hi), 0.027, "silver", 6)
    for x in [WEST, EAST]:
        b.box(x, CY, EAVE - 0.472, 0.127, END * 2 + 2.093, 0.562, "silver")
    for j in (-35, 36):
        for i in (0, 6, 14):
            x, y, z = at(i, CY + j)
            b.box(x, y, z - 0.331, 0.592, 13.318, 0.472, "railgrey")
            b.box(x, y, z + 0.133, 0.687, 13.491, 0.109, "silver")


X0 = -350.546
OLD_ROW = 0.728
RISE = 0.359
BOTTOM = 0.854


def chairs(kit):
    """Linked moulded shells. Sections follow the seat from the front
    lip up the lumbar curve. Construction inferred, not a seat survey."""
    for mat in ("seatRed", "seatRose"):
        with kit.mesh("MASTER", "西看台 · " + mat) as b:
            # x, z, half width, side lift, side advance
            profile = [
                (0.192, 0.299, 0.196, 0.029, -0.035),
                (0.215, 0.341, 0.208, 0.017, -0.031),
                (0.191, 0.361, 0.226, 0.023, -0.018),
                (0.132, 0.359, 0.233, 0.033, -0.011),
                (-0.062, 0.333, 0.237, 0.048, 0.024),
                (-0.151, 0.353, 0.233, 0.052, 0.030),
                (-0.177, 0.391, 0.225, 0.038, 0.043),
                (-0.178, 0.467, 0.221, 0.016, 0.041),
                (-0.191, 0.542, 0.223, 0.006, 0.046),
                (-0.216, 0.627, 0.226, -0.011, 0.054),
                (-0.229, 0.658, 0.208, -0.023, 0.067),
                (-0.24, 0.659, 0.192, -0.017, 0.062),
            ]
            offsets = (-1, -0.87, -0.582, -0.297, 0, 0.297, 0.582, 0.87, 1)
            n = len(offsets)
            size = len(profile) * n
            for reverse in (False, True):
                for j, (x, z, w, h, dx) in enumerate(profile):
                    for t in offsets:
                        u = x + dx * t * t
                        v = z + h * t * t
                        if reverse:
                            u -= 0.018 * min(1, max(0, (j - 3) / 3))
                            v -= 0.019 * min(1, max(0, (8 - j) / 3))
                        b.v.append((u, t * w, v))
            for i in range(len(profile) - 1):
                for j in range(n - 1):
                    a = i * n + j
                    face = [a, a + 1, a + 1 + n, a + n]
                    b.face(face, mat)
                    b.face([k + size for k in reversed(face)], mat)
                for j in (0, n - 1):
                    a = i * n + j
                    face = [a, a + n, a + n + size, a + size]
                    b.face(face if j == 0 else face[::-1], mat)
            for j in (0, size - n):
                for i in range(n - 1):
                    a = i + j
                    face = [a, a + size, a + size + 1, a + 1]
                    b.face(face if j == 0 else face[::-1], mat)
            b.box(-0.02, 0, 0, 0.231, 0.293, 0.034, "railgrey")
            for side in (-1, 1):
                b.rod((-0.061, 0.096 * side, 0.028), (-0.089, 0.121 * side, 0.329), 0.023, "steel", 7)
                b.rod((-0.044, 0.096 * side, 0.028), (0.132, 0.121 * side, 0.342), 0.02, "railgrey", 7)
                b.rod((-0.132, 0.121 * side, 0.328), (0.14, 0.121 * side, 0.34), 0.018, "silver", 7)
                b.cyl(0.062, 0.101 * side, 0.031, 0.018, 0.015, "zinc", 6)
                b.rod((-0.21, 0.168 * side, 0.532), (-0.145, 0.168 * side, 0.532), 0.01, "zinc", 7)


def seats(b):
    compact = b.kit.info.get("edition", 0) >= 64
    ROW = 0.666 if compact else OLD_ROW
    curved = b.kit.info.get("edition", 0) >= 65
    if curved:
        chairs(b.kit)
    rnd = Random(547180569)
    for side in (-1, 1):
        low, high = 12.874, 56.25
        mid = CY + side * (low + high) / 2
        for row in range(11):
            x = X0 - row * ROW
            z = BOTTOM + row * RISE
            b.box(x, mid, -0.072, ROW + 0.001, high - low, z + 0.072, "stone2")
            b.box(x, mid, z - 0.031, ROW + 0.006, high - low, 0.034, "cap")
            for i in range(79):
                if i in (14, 15, 16, 58, 59, 60):
                    if i in (15, 59):
                        y = CY + side * (low + 0.294 + 0.548 * i)
                        b.box(x - ROW / 4, y, z, ROW * 0.5, 1.609, RISE / 2, "granite")
                    continue
                y = CY + side * (low + 0.294 + 0.548 * i)
                if side < 0 and 32 <= i <= 40 and row >= 6:
                    continue
                mat = "seatRed" if rnd.random() < 0.871 else "seatRose"
                if curved:
                    b.kit.instance(SPORT, "西看台 · " + mat, (x, y, z + 0.002), series=row)
                    continue
                b.box(x - 0.057, y, z, 0.183, 0.274, 0.254, "railgrey")
                b.box(x + 0.018, y, z + 0.241, 0.424, 0.458, 0.089, mat)
                b.box(x - 0.214, y, z + 0.287, 0.077, 0.476, 0.356, mat)
                b.box(x - 0.235, y, z + 0.629, 0.091, 0.451, 0.039, mat)
        if compact:
            # Join the last full tread to the training wing. The facade
            # projects slightly from FACE, leave the half step in front.
            front = X0 - 10.5 * ROW
            top = BOTTOM + 10.5 * RISE
            b.box(
                (front + FACE) / 2, mid, -0.03, front - FACE + 0.004, high - low, top + 0.03, "stone2"
            )
            b.box((front + FACE) / 2, mid, top, front - FACE + 0.004, high - low, 0.012, "granite")
        # Double steps up to the two gangways.
        for i in (15, 59):
            y = CY + side * (low + 0.294 + 0.548 * i)
            for j in range(5):
                b.box(X0 + 1.608 - 0.277 * j, y, 0.036, 0.284, 1.616, (j + 1) * 0.162, "granite")
            for d in (-1, 1):
                v = y + d * 0.741
                for x in (X0 + 1.599, X0 + 0.394):
                    b.cyl(x, v, 0.059, 1.05 + (1 if x < X0 + 0.42 else 0) * 0.657, 0.033, "alloy", 7)
                b.rod((X0 + 1.619, v, 1.086), (X0 + 0.396, v, 1.727), 0.04, "alloy")
        for edge in (low, high):
            y = CY + side * edge
            for i in range(11):
                x = X0 - i * ROW
                z = BOTTOM + i * RISE
                b.box(x, y, 0.002, ROW + 0.013, 0.197, z + 0.193, "white")
                b.cyl(x, y, z + 0.139, 1.028, 0.027, "silver", 6)
            for dz in (0.57, 1.13):
                b.rod(
                    (X0 + 0.284, y, BOTTOM + dz - 0.139),
                    (X0 - ROW * 10.37, y, BOTTOM + dz + RISE * 10.37),
                    0.033,
                    "silver",
                )
        # Narrow front barrier except at the walk-ins.
        for a, c in [(12.874, 20.556), (22.093, 44.961), (46.647, 56.242)]:
            y = CY + side * (a + c) / 2
            b.box(-350.084, y, 0.037, 0.19, c - a, 1.095, "hydroClay")
            b.box(-350.057, y, 1.117, 0.307, c - a, 0.097, "white")
            b.box(-350.065, y, 1.519, 0.066, c - a, 0.059, "silver")
            steps = round((c - a) / 1.516)
            for i in range(steps + 1):
                b.cyl(-350.067, CY + side * (a + (c - a) * i / steps), 1.16, 0.414, 0.022, "silver", 6)
    # Blue timekeeper's cabin breaks the regular red rake.
    y = CY - 32.855
    b.box(-356.56, y, 2.95, 2.663, 4.923, 1.237, "seatSky")
    b.box(-356.56, y, 4.174, 2.72, 4.97, 1.198, "glass3")
    b.box(-356.56, y, 5.324, 2.966, 5.21, 0.19, "seatSky")
    for j in range(4):
        b.box(-355.182, y + (j - 1.5) * 1.613, 4.079, 0.061, 0.059, 1.285, "silver")


def press(b):
    b.box(-354.219, CY, -0.062, 7.73, 25.446, 3.413, "hydroClay")
    for y in (CY - 10.53, CY + 10.53):
        for k in range(17):
            x = -347.112 - k * 0.235
            b.box(x, y, 0.04, 0.241, 3.272, 0.194 * (k + 1), "steps")
        for d in (-1, 1):
            v = y + d * 1.501
            b.rod((-347.028, v, 1.099), (-350.941, v, 4.312), 0.053, "alloy")
            for j in range(6):
                b.cyl(-347.131 - j * 0.738, v, 0.09 + j * 0.621, 1.041, 0.044, "alloy", 6)
    b.box(-354.177, CY, 3.322, 7.753, 25.478, 0.124, "cap")
    for k in range(16):
        y = CY + (k - 7.5) * 1.056
        b.box(-350.331, y, 0.097, 0.083, 0.949, 2.714, "glass")
        b.box(-350.218, y, 0.082, 0.086, 0.065, 2.77, "railgrey")
        b.box(-350.197, y, 2.264, 0.113, 1.06, 0.063, "railgrey")
    b.box(-350.167, CY, 2.868, 1.257, 17.251, 0.206, "claret")
    for i in range(6):
        b.box(-351.824 - 0.659 * i, CY, 3.394, 0.661, 22.369, 0.262 * (i + 1), "laneRed")
    b.box(-356.738, CY, 3.39, 2.626, 25.41, 4.54, "hydroClay")
    for k in range(7):
        y = CY + (k - 3) * 3.276
        b.box(-355.405, y, 5.42, 0.125, 2.541, 1.537, "glass")
        b.box(-355.327, y, 5.368, 0.242, 2.663, 0.108, "white")
        b.box(-355.294, y, 5.434, 0.061, 0.067, 1.511, "silver")
    b.box(-355.202, CY, 7.388, 0.37, 26.726, 1.187, "claret")
    for dz in (7.362, 8.531):
        b.box(-354.997, CY, dz, 0.081, 26.921, 0.072, "brushed")
    for side in (-1, 1):
        for j in range(4):
            y = CY + side * (5 + j * 4.966)
            z = 4.45 if j > 1 else 6.015
            b.box(-357.693, y, z, 0.357, 0.386, 9.114 - z, "claret")
            b.rod((-357.673, y, 7.726), (-350.08, y, 9.512), 0.138, "claret", 8, 0.086)
            b.rod((-357.66, y, 8.891), (-348.526, y, 9.861), 0.114, "railgrey")

    # Canopy tips turn down at both ends. A full soffit and fascia close
    # the extruded edge under back light.
    def point(x, t, dz=0):
        y = CY + t * 25.849
        q = max(0, (abs(t) - 0.836) / 0.164)
        return (x, y, 9.18 + 0.106 * (x + 358) - 1.315 * q * q + dz)

    for i in range(-25, 25):
        a = i / 25
        c = a + 0.04
        for z, m in [(0, "claret"), (-0.341, "wine")]:
            b.poly(
                [
                    point(-358.108, a, z),
                    point(-348.069, a, z),
                    point(-348.069, c, z),
                    point(-358.108, c, z),
                ],
                m,
            )
        for x in (-358.108, -348.069):
            b.poly([point(x, a), point(x, c), point(x, c, -0.837), point(x, a, -0.837)], "claret")
            b.rod(point(x, a, -0.838), point(x, c, -0.838), 0.047, "claret", 6)
    for d in [-1, 1]:
        b.poly(
            [
                point(-358.108, d),
                point(-348.069, d),
                point(-348.069, d, -0.819),
                point(-358.108, d, -0.819),
            ],
            "claret",
        )


def build(kit, f, t):
    with kit.mesh(SPORT, "西看台 · 训练翼与西廊", **t) as b:
        gallery(b, f)
    with kit.mesh(SPORT, "西看台 · 红座、记时台及通道", basis=REF) as b:
        seats(b)
    with kit.mesh(SPORT, "西看台 · 主席台与卷檐", basis=REF) as b:
        press(b)


def swimming_roof(b, x, south, north):
    """Retain pool and truss, replace the speculative two-storey rooftop
    box. 0203 shows a low silver crest, no evidence for that upper cube.
    The backs of the pool and stadium are not separated in this view."""
    a, c = south - 0.548, north + 0.548

    def node(i, y, dz=0):
        u = i / 48
        return (x + (u - 0.5) * 35.383, y, 10.648 + 4 * u * (1 - u) * 2.422 + dz)

    for i in range(48):
        for dz, m in [(-0.236, "soffit"), (0, "shadeSkin")]:
            b.poly([node(i, a, dz), node(i + 1, a, dz), node(i + 1, c, dz), node(i, c, dz)], m)
        b.rod(node(i, a), node(i, c), 0.032, "silver", 6)
        for y in (a, c):
            b.poly([node(i, y), node(i + 1, y), node(i + 1, y, -0.587), node(i, y, -0.587)], "silver")
        for y in (north - 0.116, south + 0.116):
            b.poly(
                [
                    node(i, y, -0.146),
                    node(i + 1, y, -0.146),
                    (*node(i + 1, y)[:2], 10.057),
                    (*node(i, y)[:2], 10.057),
                ],
                "hydroClay",
            )
        for j in range(15):
            y = south + j * 6.5
            b.rod(node(i, y, -0.25), node(i + 1, y, -0.25), 0.097, "white", 7)
            if i % 4 == 2:
                p, q, h = node(i, y, -0.227)
                b.cyl(p, q, 9.069, h - 9.051, 0.038, "steel", 6)
    for s in (-1, 1):
        b.box(x + s * 17.548, (a + c) / 2, 10.057, 0.351, c - a, 0.641, "silver")
        b.box(x + s * 17.252, (a + c) / 2, 8.988, 0.13, c - a, 1.197, "hydroClay")
        for j in range(8):
            y = south + 13 * j
            b.cyl(x + s * 17.412, y, 0.248, 9.983, 0.082, "alloy", 7)
            b.rod((x + s * 17.414, y, 9.846), (x + s * 17.705, y, 10.172), 0.086, "alloy")
        y = north if s > 0 else south
        for u in (-15.4, -10.236, -5.128, 0, 5.128, 10.236, 15.4):
            b.box(x + u, y + s * 0.118, -0.08, 0.485, 0.498, 10.287, "hydroClay")
