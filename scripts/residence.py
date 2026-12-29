"""Wenyi residential courts, from the southern skyline in the HDU 2025 report.

The length of each rank follows its own footprint. Back elevations, room widths,
entrances, screened plant and roof equipment are typological interpretations.
"""

from math import sin
from random import Random

from lodging import EAVE_RISE, STAIR_RISE, housing
from mesh import rings, segments
from shapely import Point

GROUP = "31 · 生活区 | Residence"
DECK = "31a · 阳台 | Loggias"
METAL = "railgrey"
WALL = "limewash"
SAND = "buffcoat"
WHITE = "chalk"
GLAZING = ["draped", "clearview", "greyglass", "blinds", "shutter", "glass3", "ivoryglass", "lit"]
BAY = 3.6


def laundry(b, x, y, z, w, h, m):
    """Draped over a bar. Two cloth faces share a softly curled crown."""

    def v(i, j, side):
        t = i / 12
        return (
            x + (t - 0.5) * w,
            y + side * (0.028 + 0.043 * j) + 0.034 * sin(t * 16 + j * 0.63),
            z - h * j + 0.025 * sin(t * 7.2) * j,
        )

    for i in range(12):
        for s in [-1, 1]:
            for j in range(3):
                b.poly(
                    [
                        v(i, j / 3, s),
                        v(i + 1, j / 3, s),
                        v(i + 1, (j + 1) / 3, s),
                        v(i, (j + 1) / 3, s),
                    ],
                    m,
                )
        b.poly([v(i, 0, -1), v(i + 1, 0, -1), v(i + 1, 0, 1), v(i, 0, 1)], m)


def condenser(b, x, y, z):
    b.box(x, y, z, 0.81, 0.355, 0.56, "enamel")
    b.box(x + 0.282, y - 0.19, z + 0.05, 0.17, 0.026, 0.46, WHITE)
    b.rod((x - 0.093, y - 0.201, z + 0.284), (x - 0.093, y - 0.176, z + 0.284), 0.219, "zinc", 24)
    for j in range(-5, 6):
        w = 2 * (0.216**2 - (j * 0.035) ** 2) ** 0.5
        b.box(x - 0.093, y - 0.21, z + 0.284 + j * 0.035, w, 0.014, 0.015, "silver")
    for i in [-1, 1]:
        b.box(x + i * 0.28, y, z - 0.04, 0.049, 0.416, 0.05, "steel")


def bay(b, style, k):
    # local +X right, negative Y towards open air. 3.3 m nominal storey
    back = style == "return"
    east = style == "east"
    high = style == "tower"
    depth = 0.32 if back else 1.12 if east else 1.33
    main = GLAZING[k % 8]
    jamb = WHITE if not high else "enamel"
    b.box(0, -depth * 0.5 + 0.03, 0, BAY, depth + 0.13, 0.175, "cap")
    b.box(0, -depth - 0.024, -0.063, BAY, 0.14, 0.299, WHITE)
    b.box(0, -0.048, 0.187 if not back else 0.92, 2.83, 0.124, 2.53 if not back else 1.77, "glass2")
    widths = [0.84, 0.977, 0.73] if not back else [0.838, 0.84, 0.855]
    a = -1.34
    for i, w in enumerate(widths):
        sill = 0.212 if not back and i == 0 else 0.881 if not back else 0.998
        pane = main if i or k % 3 else "glass3"
        if not back and i:
            b.box(a + w / 2, -0.106, 0.174, w + 0.09, 0.078, 0.71, WALL)
        b.box(a + w * 0.5, -0.116, sill, w, 0.037, 2.593 - sill, pane)
        b.box(a + w * 0.5, -0.114, 2.289, w, 0.066, 0.058, "enamel")
        b.box(
            a - 0.032,
            -0.131,
            0.185 if not back else 0.912,
            0.059,
            0.081,
            2.472 if not back else 1.76,
            jamb,
        )
        if i == 0 and not back:
            b.box(a + w - 0.052, -0.177, 1.24, 0.025, 0.049, 0.164, "steel")
        a += w + 0.067
    b.box(1.364, -0.122, 0.174 if not back else 0.931, 0.073, 0.091, 2.49 if not back else 1.71, jamb)
    b.box(0, -0.119, 2.644, 2.804, 0.096, 0.093, jamb)
    b.box(
        0.459 if not back else 0,
        -0.162,
        0.856 if not back else 0.925,
        1.91 if not back else 2.91,
        0.249,
        0.066,
        jamb,
    )
    if back:
        b.box(0, -0.062, 0.234, 3.48, 0.14, 0.629, WALL if k % 4 else SAND)
        if k % 3:
            condenser(b, 1.01, -0.35, 0.289)
        return
    # Each landing has a concrete party wall at its east end. Keep the centre open.
    b.box(1.683, -depth * 0.41, 0.176, 0.227, depth * 0.9, 3.09, WALL)
    b.box(1.683, -depth + 0.12, 0.167, 0.234, 0.33, 3.098, WHITE)
    if high:
        b.box(-1.611, -depth * 0.49, 0.18, 0.365, depth, 3.12, WHITE)
    parapet = 0.52 if high else 0.36 if east else 0.438
    b.box(0, -depth + 0.032, 0.171, 3.416, 0.145, parapet, SAND if east or high else WALL)
    b.box(0, -depth + 0.023, 0.171 + parapet, 3.447, 0.188, 0.057, WHITE)
    b.box(0, -depth + 0.014, 1.257, 3.438, 0.057, 0.049, METAL)
    b.box(0, -depth + 0.014, 1.104, 3.408, 0.029, 0.031, METAL)
    for i in range(21):
        b.box(
            -1.598 + i * 0.159,
            -depth + 0.015,
            0.219 + parapet,
            0.021 if i % 5 else 0.039,
            0.028,
            1.051 - parapet,
            METAL,
        )
    if not high:
        # Projecting light-coloured service lockers in pairs, common drain pipe.
        sign = 1 if k < 8 else -1
        x = 1.236 * sign
        b.box(x, -depth - 0.173, 0.009, 1.0, 0.54, 0.114, WHITE)
        b.box(x, -depth - 0.212, 0.113, 0.982, 0.403, 0.779, SAND if not east else WALL)
        condenser(b, x, -depth - 0.284, 0.942)
        b.box(x, -depth - 0.199, 1.525, 1.078, 0.573, 0.09, WHITE)
        b.cyl(1.498 * sign, -depth - 0.067, 0, 3.302, 0.052, "enamel", 8)
    b.box(0, -depth * 0.77, 2.781, 3.334, 0.036, 0.039, "silver")
    for x in (-1.35, 1.35):
        b.box(x, -depth * 0.77, 2.77, 0.027, 0.035, 0.50, "silver")
    if k % 8 in (0, 2, 5):
        laundry(
            b,
            0.13 if k % 8 == 0 else -0.134,
            -depth * 0.77,
            2.81,
            0.62 if k % 8 == 2 else 0.925,
            1.03 if k % 8 == 5 else 0.769,
            ["cotton", "linen", "indigo"][k % 3],
        )
    if k % 8 == 3:
        for x in (-0.715, 0.128, 0.572):
            b.wire(
                [
                    (x, -0.86 * depth, 2.774),
                    (x, -0.86 * depth, 2.671),
                    (x - 0.244, -0.86 * depth, 2.546),
                    (x + 0.244, -0.86 * depth, 2.546),
                    (x, -0.86 * depth, 2.671),
                ],
                0.012,
                "silver",
                5,
            )


def masters(kit):
    if getattr(kit, "housing_ready", False):
        return
    kit.housing_ready = True
    for style in ["court", "east", "tower", "return"]:
        for k in range(16 if style in ("court", "east") else 8):
            with kit.mesh("MASTER", "Room " + style + " " + str(k)) as b:
                bay(b, style, k)
    with kit.mesh("MASTER", "Rooftop collector") as b:
        b.rod((-0.968, 0.564, 1.969), (0.968, 0.564, 1.969), 0.269, "alloy", 16)
        for u in (-0.803, 0.803):
            b.rod((u, 0.554, 0), (u, 0.554, 1.958), 0.046, "steel", 6)
            b.rod((u, -0.778, 0.033), (u, 0.573, 1.945), 0.05, "silver", 6)
            b.box(u, -0.086, 0.015, 0.13, 1.587, 0.092, "oxide")
        for i in range(15):
            u = (i - 7) * 0.103
            b.rod((u, -0.655, 0.28), (u, 0.545, 1.924), 0.046, "solar", 6)
        b.box(0, -0.664, 0.228, 1.671, 0.108, 0.142, "silver")


def gable(s, a, b, h, rise, outer=1.96, inner=3.28):
    """Triangular roof prism, closed at both ends. Open central service terrace."""

    def row(x):
        return [(*s.point(x, t), h + dh) for t, dh in [(outer, 0), (-inner, 0), (-inner, rise)]]

    l, r = row(a), row(b)
    s.b.poly(l[::-1], WALL)
    s.b.poly(r, WALL)
    for i, m in enumerate([WHITE, "roof", "tea_tile"]):
        j = (i + 1) % 3
        s.b.poly([l[i], l[j], r[j], r[i]], m)
    mid = (a + b) / 2
    s.box(mid, outer - 0.09, h - 0.296, b - a, 0.248, 0.354, WHITE)
    s.box(mid, outer * 0.48, h - 0.164, b - a, outer + 0.1, 0.164, WHITE)
    s.box(mid, -inner, h + rise - 0.068, b - a, 0.158, 0.131, "ridge")
    s.box(mid, outer + 0.03, h - 0.028, b - a, 0.131, 0.134, "ridge")
    # Slender raised courses at module scale. A material supplies the smaller joints.
    for j in range(1, 14):
        t = j / 14
        s.box(mid, outer - t * (inner + outer), h + rise * t - 0.025, b - a, 0.07, 0.045, "ridge")
    n = round((b - a) / 0.98)
    for j in range(n + 1):
        x = a + (b - a) * j / n
        s.b.rod(
            (*s.point(x, outer), h + 0.004),
            (*s.point(x, -inner), h + rise + 0.004),
            0.028 if j in (0, n) else 0.017,
            "ridge",
            6,
        )


def stair(s, x, w, h, n, kind):
    depth = 1.6 if kind == "court" else 1.282
    peak = STAIR_RISE if kind == "court" else 2.63 if kind in ("tower", "new") else 1.05
    if kind == "court" and s.b.kit.info.get("edition", 0) >= 24:
        from wenyi import CROWN

        peak += CROWN
    s.box(
        x, depth / 2 - 1.61, 0, w, depth + 3.22, h + peak - 1.24 if kind == "court" else h + peak, WALL
    )
    if kind == "court":
        z = h + peak - 1.24
        for side in (-1, 1):
            start = s.point(x, depth + 0.29 if side == -1 else -3.51)
            end = s.point(x, -3.51 if side == -1 else depth + 0.29)
            plane = s.b.frame(start, end)
            gable(plane, 0, plane.length, z, 1.24, w * 0.5 + 0.238, 0)
    else:
        s.box(x, depth * 0.5 - 1.611, h + peak, w + 0.12, depth + 3.38, 0.142, WHITE)
    if s.b.kit.info.get("edition", 0) >= 25 and kind in ("court", "east", "tower"):
        from wenyi_upper import core

        return core(s, x, w, h, n, kind)
    for i in range(2):
        s.box(x + (i - 0.5) * w * 0.331, depth + 0.032, 0.33, w * 0.238, 0.081, h - 0.27, "greyglass")
    for i in range(n):
        z = h * i / n
        s.box(x, depth + 0.124, z + 0.238, w * 0.735, 0.154, 0.145, WHITE)
        for j in range(4):
            s.box(x + (j - 1.5) * 0.141 * w, depth + 0.108, z + 0.241, 0.046, 0.088, h / n, "enamel")
        s.box(x, depth + 0.114, z + h * 0.53 / n, w * 0.715, 0.111, 0.068, "enamel")
    for j in [-1, 1]:
        s.box(x + j * w * 0.413, depth + 0.01, 0.16, w * 0.139, 0.34, h + 0.254, WHITE)
    s.box(x, depth + 0.092, h, w + 0.119, 0.443, 0.239, WHITE)


def sidewall(s, n, h, kind):
    l = s.length
    if l < 2:
        return
    s.box(l * 0.5, 0.015, 0.14, l, 0.068, 0.532, "plinth")
    s.box(l * 0.5, -0.153, h - 0.243, l, 0.54, 0.682, WALL)
    s.box(l * 0.5, -0.148, h + 0.439, l + 0.071, 0.614, 0.101, WHITE)
    if l < 7.3:
        return
    if kind == "east":
        for k in (1, 2, 3, 4):
            s.box(l * 0.51, 0.047, k * h / n, l * 0.75, 0.117, h / n - 0.16, SAND)
    elif kind == "court":
        s.box(l * 0.5, 0.064, 0.614, l * 0.594, 0.17, h - 3.65, SAND)
    else:
        s.box(l * 0.5, 0.075, 0.64, l * 0.56, 0.183, h - 0.72, "enamel")
    for x in (l * 0.21, l * 0.79):
        s.box(x, 0.138, 0.182, 1.87, 0.19, h - 0.249, WHITE)
        for k in range(n):
            z = h * k / n
            s.box(x, 0.243, z + 0.839, 1.17, 0.057, 1.79, "greyglass")
            s.box(x, 0.307, z + 0.82, 0.065, 0.094, 1.868, "silver")
            s.box(x, 0.333, z + 2.297, 1.202, 0.109, 0.064, "silver")
            s.box(x, 0.322, z + 0.772, 1.367, 0.265, 0.069, WHITE)
        s.b.cyl(*s.point(x + 0.933, 0.214), 0.181, h, 0.066, "enamel", 8)


def entry(s, x, w):
    s.box(x, 0.19, 0.08, w, 0.409, 3.19, "plinth")
    s.box(x, 0.415, 0.168, w * 0.89, 0.092, 2.847, "glass2")
    for off in [-0.399, -0.238, 0, 0.238, 0.399]:
        s.box(x + w * off, 0.506, 0.168, 0.059, 0.07, 2.87, "enamel")
    for a in (-1, 1):
        s.box(x + a * 0.11, 0.606, 0.991, 0.05, 0.048, 0.874, "silver")
    s.box(x, 0.513, 2.572, w * 0.886, 0.116, 0.076, "enamel")
    s.box(x, 1.044, 2.932, w + 0.49, 2.129, 0.161, "enamel")
    s.box(x, 2.03, 2.934, w + 0.5, 0.201, 0.182, "steel")
    s.box(x, 0.879, 0.07, w + 0.198, 1.964, 0.104, "forestone")


def build(kit, f, t):
    masters(kit)
    n, h = t["storeys"], t["height_m"]
    kind = housing(f)
    title = f.name or f.uid
    rng = Random(int(f.uid[1:]))
    shape = f.g.simplify(0.50)
    height = h / n
    with kit.mesh(GROUP, title, **t) as b:
        b.solid(f.g, -0.18, h, WALL if kind != "graduate" else "cap", "roof")
    with kit.mesh(GROUP, title + " · 屋檐与楼梯", osm=f.uid, design=kind, basis=t["status"]) as b:
        for ring in rings(shape):
            for p, q in segments(ring.coords):
                s = b.frame(p, q)
                l = s.length
                if abs(s.u) < 0.95 or l < 12:
                    sidewall(s, n, h, kind)
                    continue
                south = s.u > 0
                pitch = kind == "court"
                wide = kind in ("tower", "new")
                margin = 5.02 if wide else 3.83 if pitch else 3.19
                a = margin if south or wide else 1.06
                end = l - margin if wide or not south else l - 0.85
                if south or wide:
                    stair(s, margin / 2, margin - 0.042, h, n, kind)
                if not south or wide:
                    stair(s, l - margin / 2, margin - 0.043, h, n, kind)
                if pitch:
                    gable(s, a if south else -0.24, l + 0.25 if south else end, h, EAVE_RISE)
                    if south:
                        for i in range(int((end - a - 1.5) / 3.89)):
                            u = a + 2.23 + 3.89 * i
                            point = s.point(u, -5.169)
                            if f.g.contains(Point(point).buffer(1.41)):
                                kit.instance(
                                    GROUP,
                                    "Rooftop collector",
                                    (*point, h),
                                    1,
                                    s.a,
                                    osm=f.uid,
                                    basis="roof silhouette estimate",
                                )
                else:
                    s.box(l / 2, 0.43, h - 0.367, l, 2.10, 1.008, WALL)
                    s.box(l / 2, 0.459, h + 0.628, l + 0.11, 2.168, 0.134, WHITE)
                s.box(l / 2, 0.32, 0.052, l, 0.67, 0.298, "plinth")
                num = max(1, round((end - a) / (3.514 if kind != "tower" else 3.54)))
                advance = (end - a) / num
                s.box(a, 0.614, 0.153, 0.19, 1.449, h - 0.192, WALL)
                s.box(end, 0.614, 0.153, 0.18, 1.449, h - 0.192, WALL)
                for i in range(num):
                    x = a + (i + 0.5) * advance
                    for j in range(n):
                        if j == 0 and i == num // 2:
                            entry(s, x, advance - 0.17)
                            continue
                        style = (
                            ("tower" if wide else "east" if kind == "east" else "court")
                            if south and kind != "graduate"
                            else "return"
                        )
                        k = rng.choices(range(8), weights=[9, 24, 13, 7, 17, 8, 6, 16])[0]
                        if i % 2 and style in ("court", "east"):
                            k += 8
                        kit.instance(
                            DECK,
                            "Room " + style + " " + str(k),
                            (*s.point(x, 0), height * j + 0.13),
                            (advance / BAY, 1.0, height / 3.3),
                            s.a,
                            osm=f.uid,
                            floor=j + 1,
                            bay=i + 1,
                        )
                if not pitch:
                    s.box(l / 2, 0.027, h - 0.52, l, 0.27, 0.251, WHITE)
        for item in [shape.buffer(-6)]:
            if item.is_empty:
                continue
            x, y = item.representative_point().coords[0]
            if shape.contains(Point(x, y).buffer(3.69)):
                b.box(x, y, h, 5.28, 3.34, 1.93, WALL)
                b.box(x, y, h + 1.93, 5.536, 3.596, 0.152, WHITE)
                b.box(x - 0.99, y - 1.712, h + 0.037, 0.932, 0.115, 1.84, "steel")
                for i in range(6):
                    b.box(x + 1.468, y - 1.699, h + 0.561 + i * 0.135, 1.61, 0.128, 0.091, "zinc")
