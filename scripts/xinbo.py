"""No. 7 | Xinbo Building. Map anchors, five different deck heights, open
through route, roof court and east balcony. See xinbo_survey for provenance.
"""

from dataclasses import replace
from math import cos, pi, sin
from random import Random

import numpy as np
from academic_bays import (
    RED,
    gallery,
    guard,
    jacket,
    joints,
    pergola,
    stripes,
    trim,
    vestibule,
)
from academic_parts import DARK, WHITE, chiller, gutter, ladder, vent, window
from mesh import segments
from scipy.interpolate import CubicSpline
from shapely import Polygon, box, union_all
from xinbo_sign import board, marker, printshop

OWNER = "w362975664"
GROUP = "30d · 信博楼 | Xinbo"
TAGS = dict(host=OWNER, basis="OSM w362975664, 0134, 0203, 0207 and 0214. Hidden bays inferred.")
EAST = 20.059
SOUTH = 24.938
STAIR = 24.117
WEST = 17.331
TOP = 11.771
WELL = box(126.395, 488.87, 151.93, 498.049)
PLAZA = (0.092, 3.047, 6.719, 10.747, 14.788, 19.142)
LEVELS = (0.092, 3.821, 7.862, 11.902, 15.94, 19.977, 24.021)
NORTH = (0.092, 3.04, 6.864, 10.941, 15.012, 19.089, 23.20)
WINGS = (0.092, 4.77, 8.634, 12.517, 16.414)
COURT = box(126.18, 486.707, 152.0, 500.209)
CROSS = box(48.96, 462.993, 72.404, 470.172)
SCALE = 6


def tag(f, t):
    p = list(f.g.exterior.coords)
    assert len(p) == 31 and abs(p[22][0] - 157.704) < 0.02

    # Interpolate between the old round-ended polygon's survey nodes. The
    # face at the entry is flat. The generated curve passes through every pick.
    def refine(a, b):
        xy = np.array(p[a : b + 1])
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
        cs = CubicSpline(u, xy, bc_type="natural")
        return [cs(x) for s, e in segments(u) for x in np.linspace(s, e, SCALE, endpoint=False)]

    ring = p[:3] + refine(3, 7) + p[7:8] + refine(8, 13) + p[13:]
    g = Polygon(ring, [WELL.exterior.coords[::-1]])
    assert g.is_valid and g.contains(box(60, 462, 66, 469))
    t.update(
        label="信博楼（7 教）",
        storeys=6,
        height_m=SOUTH,
        height_basis="Maximum main eave. North 5 + taller stair and rear. South up to 6, middle low wing and east shop lower. Levels inferred at passages.",
        reference="0134 orbit / 0203 / 0207 / 0214 / HDU admissions 1765",
        status="东檐与南翼高度相对估计。中楼、天井、连桥、图文工作室和北翼阳台结合多角度推断，屋顶设备、后门及营业状态待核。",
        area_removed_m2=round(f.g.area - g.area, 3),
        correction="Retain the map vertices. Smooth the rounded wing and cut the open northern well. Bridge and balcony are separate.",
    )
    return replace(f, g=g)


def parts(g):
    v = list(g.exterior.coords)
    n = (SCALE - 1) * 9
    p = (
        v[:3]
        + v[3 : 4 * SCALE + 3 : SCALE]
        + [v[3 + 4 * SCALE]]
        + v[4 + 4 * SCALE : 4 + 9 * SCALE : SCALE]
        + v[n + 13 :]
    )
    assert len(p) == 31 and abs(p[23][1] - 510.778) < 0.003
    a = (126.268, 437.3119 - (437.3119 - 437.113) * (126.268 - 64.42) / (135.044 - 64.42))
    wing = Polygon([a, *v[3 : n + 15]])
    south = Polygon([p[1], p[2], a, *p[14:17]])
    central = Polygon([p[0], p[1], p[16], p[17], p[27], p[28], p[29]])
    slot = Polygon([p[27], p[17], p[18], p[25], p[26]])
    head = (126.17, 510.929)
    stairs = Polygon([*p[18:22], head, p[24], p[25]])
    east = Polygon([*p[21:24], head])
    check = union_all([wing, south, central, slot, stairs, east])
    assert check.symmetric_difference(Polygon(g.exterior)).area < 0.012
    return p, wing, south, central, slot, stairs, east


def wing_shell(b, g, levels, eave, m=DARK):
    z = levels[-1]
    b.solid(g, -0.21, z, RED, m)
    jacket(b, g, -0.066, 1.134, 0.109, "greycourse")
    stripes(b, g, levels, eave)
    trim(b, g, z)
    joints(b, g.buffer(-0.233), z, 7.1, 6.5, "zinc", 0.042)


def atrium(kit, p, g, r):
    z = PLAZA[-1]
    with kit.mesh(GROUP, "北楼 · 双廊与敞开天井", **TAGS) as b:
        body = g.difference(COURT)
        deck = g.difference(WELL)
        b.solid(body, -0.179, z - 0.265, RED)
        jacket(b, body, 0.049, 0.932, 0.077, "greycourse")
        stripes(b, g, PLAZA, EAST)
        b.solid(deck, z - 0.316, z, WHITE, "oldWhite")
        trim(b, deck, z)
        joints(b, deck.buffer(-0.207, join_style="mitre"), z, 7.09, 5.809, "roofFelt", 0.242)
        b.solid(COURT, -0.062, 0.108, "forestone")
        for j, h in enumerate(PLAZA[1:-1], 1):
            b.solid(COURT.difference(WELL), h - 0.311, h, WHITE, "forestone")
            for y in (488.778, 498.151):
                guard(b, [(126.308, y), (151.991, y)], h, 1.068)
        for y in (488.654, 498.249):
            for x in np.linspace(126.577, 151.786, 5):
                b.box(x, y, 0.067, 0.439, 0.448, z - 0.172, WHITE)
                b.box(x, y, 0.069, 0.463, 0.476, 0.343, "greycourse")
        for front in ([(152, 486.68), (126.19, 486.68)], [(126.19, 500.23), (152, 500.23)]):
            s = b.frame(*front)
            for j, (z0, z1) in enumerate(segments(PLAZA)):
                for i in range(4):
                    x = (i + 0.5) * s.length / 4
                    window(s, x - 1.661, z0, 0.963, min(2.38, z1 - z0 - 0.28), 1, r, door=True)
                    window(s, x + 0.832, z0 + 0.801, 3.108, min(2.222, z1 - z0 - 1.203), 4, r)
        for side in [[(126.181, 486.707), (126.181, 500.209)], [(152, 500.209), (152, 486.707)]]:
            s = b.frame(*side)
            gallery(s, PLAZA, r, 2, ribbon=True)
        for x, y in [
            (155.563, 477.313),
            (151.667, 477.364),
            (139.366, 477.216),
            (136.113, 477.281),
            (155.316, 509.344),
            (151.726, 509.364),
            (138.425, 509.549),
            (135.476, 509.626),
        ]:
            b.box(x, y, z - 0.036, 1.47, 0.943, 0.29, "parapet")
            b.box(x, y, z + 0.173, 1.138, 0.776, 2.386, "porcelain")
            b.box(x, y, z + 2.551, 1.168, 0.856, 0.093, "silver")
            b.box(x, y, z + 2.638, 0.815, 0.552, 0.024, "slate")
            for j in range(6):
                b.box(x + (j - 2.5) * 0.129, y, z + 2.658, 0.021, 0.628, 0.023, "steel")
        for yy in [477.45, 509.471]:
            guard(b, [(156.963, yy), (131.658, yy)], z, 0.939)
        for i, (u, v) in enumerate([(p[21], p[22]), (p[23], (126.189, 510.931))]):
            s = b.frame(u, v)
            k = s.length - 3.703 if not i else 3.703
            if not i:
                gallery(s, PLAZA, r, 4, 0.022, k, True, grille=True)
            else:
                gallery(s, PLAZA, r, 4, k, s.length - 0.108, True, grille=True)
            for z0, z1 in segments(PLAZA):
                window(
                    s, s.length - 1.964 if not i else 1.964, z0 + 1.025, 1.348, 1.688, 2, r, head=0.634
                )
            gutter(s, k, EAST - 0.76)
    with kit.mesh(GROUP, "北楼 · 东山墙、十二组分窗及楼号", **TAGS) as b:
        s = b.frame(p[22], p[23])
        for x in (1.794, s.length - 1.794):
            s.box(x, 0.042, 0.02, 3.601, 0.181, 18.724, WHITE)
            for h in PLAZA[1:-1]:
                s.box(x, 0.133, h, 3.597, 0.009, 0.022, "alloy")
        s.box(17.618, 0.053, 0.02, 13.903, 0.174, 6.729, WHITE)
        for j, h in enumerate([7.477, 11.493, 15.574]):
            for x in [12.962, 16.004, 19.038, 22.072]:
                window(s, x, h, 1.356, 2.314, 2, r, head=0.844, profile=0.052, out=0.016, depth=0.187)
                s.box(x, 0.129, h + 0.947, 1.442, 0.118, 0.505, WHITE)
                s.box(x, 0.139, h + 0.917, 1.451, 0.163, 0.046, "alloy")
        marker(s, 27.372, 16.415)
        s.box(17.391, 0.047, 18.241, s.length + 0.098, 0.302, 0.288, WHITE)


def balcony(kit, p, r):
    with kit.mesh(GROUP, "北楼 · 半圆挑台、玻璃门和挑檐", **TAGS) as b:
        s = b.frame(p[22], p[23])
        x = 17.599
        arc = [
            s.point(x + 5.267 * sin(t), 0.012 + 3.431 * cos(t))
            for t in np.linspace(-pi / 2, pi / 2, 49)
        ]
        path = [
            s.point(x + 5.204 * sin(t), 0.029 + 3.359 * cos(t))
            for t in np.linspace(-pi / 2, pi / 2, 49)
        ]
        slab = Polygon(arc)
        b.solid(slab, 2.361, 3.018, WHITE, "greycourse")
        b.solid(slab.buffer(-0.041), 3.009, 3.047, "greycourse", "forestone")
        guard(b, path, 3.039, 1.026, "porcelain")
        for t in [-1.21, -0.789, 0, 0.789, 1.21]:
            b.beam(
                s.point(x + 4.2 * sin(t), 0.034),
                s.point(x + 5.18 * sin(t), 3.21 * cos(t)),
                2.289,
                0.334,
                0.247,
                WHITE,
            )
        for h, z1 in [(0.107, 2.315), (3.047, 6.366)]:
            for dx in [-3.546, -1.804, 0, 1.804, 3.546]:
                window(
                    s,
                    x + dx,
                    h,
                    1.701,
                    z1 - h,
                    2,
                    r,
                    door=abs(dx) < 0.005,
                    out=0.168,
                    depth=0.372,
                    profile=0.076,
                    glass="slatesash",
                    head=0.692 if h > 1 else 0,
                    fold=False,
                )
            for k in [-4.643, 4.643]:
                s.box(x + k, 0.103, h, 0.385, 0.66, z1 - h + 0.05, WHITE)
        s.box(x, 1.477, 6.253, 9.307, 3.025, 0.587, WHITE)
        s.box(x, 1.48, 6.823, 9.438, 3.045, 0.058, "alloy")
        s.box(x, 1.503, 6.879, 9.138, 2.829, 0.058, "slatesash")
        for i in range(6):
            s.box(x + (i - 2.5) * 1.831, 1.479, 6.934, 0.073, 2.93, 0.059, "railgrey")
        for du in (0.09, 1.477, 2.928):
            s.box(x, du, 6.932, 9.239, 0.068, 0.052, "railgrey")
        for dx in (-4.626, 4.626):
            b.rod((*s.point(x + dx, 2.943), 6.853), (*s.point(x + dx, 0.057), 7.93), 0.034, "steel")
        board(s, x, 6.547, 2.997, 1.846)
        for dx in [-3.092, 0, 3.092]:
            for h in (2.341, 6.218):
                b.cyl(*s.point(x + dx, 1.11), h, 0.04, 0.162, "silver")
                b.cyl(*s.point(x + dx, 1.11), h - 0.009, 0.015, 0.125, "porcelain")
        s.box(x, 3.437, 2.451, 0.597, 0.059, 0.344, "cobaltTab")
        b.solid(box(157.499, 487.24, 164.592, 499.393), -0.019, 0.107, "forestone")


def wings(kit, p, south, slot, stairs, r, t):
    with kit.mesh(GROUP, "信博楼 · 南北长翼和北侧高跨", **t) as b:
        wing_shell(b, south, LEVELS, SOUTH)
        wing_shell(b, slot, NORTH, STAIR)
        wing_shell(b, stairs, NORTH, STAIR)
        # South end wrapping a double pair of staircase slots and a projecting bay.
        a = (126.267, 437.13)
        for j, (u, v) in enumerate([(p[2], a), (p[15], p[16]), (p[17], p[18]), (p[25], p[26])]):
            s = b.frame(u, v)
            h = LEVELS if j < 2 else NORTH
            w = s.length
            if j == 1:
                gallery(s, h, r, 6, 0.164, w - 0.187, False, True, True)
                continue
            if j == 2:
                gallery(s, h, r, 6, 0.17, w - 0.204, False, True)
                continue
            k = w - 12.369 if not j else w - 5.341
            gallery(s, h, r, round((k - 4.69) / 7.12), 3.926, k, True, grille=True)
            for i, (z, z1) in enumerate(segments(h)):
                if not j:
                    for x in (k + 1.527, k + 5.544):
                        window(s, x, z + 0.984, 1.425, 1.971, 2, r, head=0.59)
                        s.box(x, 0.166, z + 0.763, 1.422, 0.081, 0.838, WHITE)
                    vestibule(s, w - 1.931, 3.821, z + 0.421, z1 - 0.16, r, out=0.412, n=4, rails=True)
                else:
                    window(s, k + 1.394, z + 0.664, 1.342, 2.073, 2, r)
                    if not i:
                        s.box(k + 1.39, 0.223, z + 0.581, 1.496, 0.082, 0.62, "postalGreen")
                window(s, 2.153, z + 0.734, 1.392, 1.817, 2, r, head=0.67)
            for x in [3.457, k + 0.357]:
                gutter(s, x, h[-1] - 0.271)
        # Vertical glass slot near the north-west entrance, capped by a tall frame.
        s = b.frame(p[25], p[26])
        for z, z1 in segments(NORTH):
            vestibule(s, s.length - 1.795, 3.632, z + 0.176, z1 - 0.016, r, out=0.56, n=3, rails=False)
        s = b.frame(p[26], p[27])
        s.box(s.length * 0.5, 0.065, 0.089, s.length + 0.03, 0.286, 23.906, WHITE)
        # East return of the south wing, with three broad glazed bays above the low annexe.
        s = b.frame(a, p[14])
        gallery(s, LEVELS[3:], r, 3, 0.048, s.length - 0.056, False, True)
        for z, z1 in segments(LEVELS[3:]):
            for i in (1, 2):
                chiller(s, s.length * i / 3 + 0.032, z + 0.11, i, 0.572, 0.823)
        s = b.frame(p[2], p[1])
        for i, (z, z1) in enumerate(segments(LEVELS)):
            vestibule(s, 1.854, 3.651, z + 0.391, z1 - 0.251, r, out=0.37, n=4)
            window(s, 5.682, z + 0.96, 1.57, 1.881, 2, r)
        for u, v in [(p[19], p[21]), ((126.21, 510.928), p[24])]:
            s = b.frame(u, v)
            gallery(s, NORTH, r, 2, 0.021, s.length - 0.013, True)
        if kit.info.get("edition", 0) >= 41:
            # Eastern end of the upper floor above the short bridge landing.
            for u, v in [(p[14], p[15]), (p[20], p[21])]:
                s = b.frame(u, v)
                for j, (z, z1) in enumerate(segments(LEVELS if u == p[14] else NORTH)):
                    if j == 1:
                        continue
                    window(
                        s,
                        s.length * 0.5,
                        z + 0.969,
                        3.781,
                        min(z1 - z - 1.383, 2.491),
                        4,
                        r,
                        head=0.641,
                    )
        s = b.frame(p[24], p[25])
        for i, (z, z1) in enumerate(segments(NORTH)):
            for x in [2.017, s.length - 2.171]:
                window(s, x, z + 1.091, 1.518, 1.523, 2, r)
        s = b.frame(p[18], p[19])
        gallery(s, NORTH, r, 2, 0.23, s.length - 0.342, ribbon=True)
        s = b.frame(p[21], (126.17, 510.929))
        for j in (1, 2):
            if j == 2:
                window(s, 17.573, 20.18, 8.179, 2.555, 9, r, head=0.758)
                for x in [11.929, 23.168]:
                    window(s, x, 19.176, 1.549, 2.704, 1, r, head=0, glass="railgrey")
            for x in [6.223, 17.633, 29.37]:
                s.box(x, 0.127, 19.104 + (j - 1) * 3.311, 11.243, 0.382, 0.549, WHITE)
        for x in [10.752, 13.181, 21.93, 24.29]:
            s.box(x, 0.124, 19.104, 0.413, 0.387, 3.751, WHITE)
    with kit.mesh(GROUP, "信博楼 · 天台出屋与连续横梁", **TAGS) as b:
        pergola(b, 69.204, 446.804, LEVELS[-1], 4.694, 9.886)
        pergola(b, 118.719, 444.577, LEVELS[-1], 4.327, 10.729)
        pergola(b, 118.599, 493.149, NORTH[-1], 5.083, 10.681)
        pergola(b, 67.93, 493.472, NORTH[-1], 4.039, 10.098)
        for xx in (74.873, 111.984):
            for yy in (438.095, 490.004):
                z = LEVELS[-1] if yy < 470 else NORTH[-1]
                vent(b, xx, yy, z, 1.11, 0.829, 0.716)
        for i in range(14):
            x = 70.497 + 3.981 * i
            for y, z in [(450.091, LEVELS[-1]), (496.735, NORTH[-1])]:
                if abs(x - 118.61) < 3:
                    continue
                b.cyl(x, y, z - 0.07, 0.366, 0.069, "zinc", 10)
                b.cyl(x, y, z + 0.291, 0.078, 0.127, "dirtyWhite", 10)
        ladder(b.frame((126.287, 437.123), p[14]), 16.341, TOP, 12.044)


def middle(kit, p, g, r):
    # North of the flags the OSM path stops at the wall and continues on
    # the opposite side. Leave the measured centre line open at ground level.
    high = g.intersection(box(65.492, 444, 71, 489))
    low = g.difference(high)
    with kit.mesh(GROUP, "中楼 · 退台、玻璃天棚与架空穿堂", **TAGS) as b:
        for part, levels, top in [(low, WINGS, WEST), (high, NORTH, STAIR)]:
            cut = part.difference(CROSS)
            b.solid(cut, -0.14, 4.163, RED)
            b.solid(part, 4.144, levels[-1], RED, DARK)
            jacket(b, cut, 0.071, 1.201, 0.095, "greycourse")
            stripes(b, part, levels if part == low else (NORTH[0], *NORTH[2:]), top)
            trim(b, part, levels[-1])
            joints(b, part.buffer(-0.243), levels[-1], 5.771, 6.13, "zinc", 0.058)
        b.solid(CROSS, -0.105, 0.109, "forestone")
        b.solid(g.intersection(CROSS), 4.039, 4.171, "soffit")
        for j, (u, v) in enumerate(
            [((52.071, 462.999), (69.828, 462.999)), ((69.844, 470.171), (52.09, 470.171))]
        ):
            s = b.frame(v, u)
            for x in (1.227, 6.441, 11.812, 16.638):
                s.box(x, 0.181, 0.104, 0.623, 0.593, 3.972, WHITE)
                s.box(x, 0.197, 0.104, 0.653, 0.601, 0.671, "greycourse")
                b.cyl(*s.point(x, 1.317), 3.971, 0.109, 0.199, "porcelain")
                if kit.info.get("edition", 0) >= 40:
                    b.cyl(*s.point(x, 1.317), 3.951, 0.021, 0.163, "lamp")
                    kit.info.setdefault("teaching_lights", []).append([*s.point(x, 1.317), 3.941])
            for k in (3.786, 9.063, 14.136):
                window(s, k, 0.103, 2.945, 3.202, 4, r, door=True)
        s = b.frame(p[28], p[0])
        for i, (z, z1) in enumerate(segments(WINGS)):
            for x in (4.215, 10.613, 16.316, 27.393, 32.989, 39.193):
                window(s, x, z + 1.084, 3.601, 2.29, 4, r, head=0.717)
                s.box(x, 0.154, z + 0.922, 3.968, 0.378, 0.179, WHITE)
                for dx in (-1.941, 1.941):
                    s.box(x + dx, 0.082, z, 0.207, 0.257, z1 - z, WHITE)
            if i:
                window(s, 21.842, z + 0.276, 6.403, 3.11, 7, r)
        s.box(21.848, 0.81, 4.099, 9.457, 2.479, 0.654, WHITE)
        s.box(21.848, 0.882, 4.747, 9.548, 2.507, 0.078, "alloy")
        board(s, 21.848, 4.415, 2.061, 1.771)
        for j, (a, d) in enumerate([(p[27], p[28]), (p[0], p[1])]):
            s = b.frame(a, d)
            for x in [3.037, s.length - 3.154]:
                for i, (z, z1) in enumerate(segments(WINGS)):
                    window(s, x, z + 0.946, 3.192, 2.483, 3, r, head=0.808)
                    if i:
                        for dx in (-1.047, 1.043):
                            if r.random() < 0.763:
                                chiller(s, x + dx, z + 0.227, i)
                for dx in [-1.69, 1.69]:
                    s.box(x + dx, 0.088, 0.085, 0.153, 0.206, WINGS[-1] - 0.253, WHITE)
            gutter(s, s.length / 2, 16.142)
        s = b.frame(p[16], p[17])
        gallery(s, NORTH[2:], r, 5, 0.087, s.length - 0.072, ribbon=True)
        for x in (3.963, 29.23):
            window(s, x, 0.996, 6.147, 4.893, 6, r, head=2.622)
        s = b.frame((65.49, 488.29), (65.49, 444.91))
        gallery(s, [16.514, 19.328, 23.2], r, 6, ribbon=True)
        for x, y0, y1 in [(66.02, 445, 487.82), (69.104, 445, 487.82)]:
            b.box(x, (y0 + y1) / 2, 23.624, 0.162, y1 - y0, 0.485, WHITE)
        for j in range(3):
            b.box(67.518, 446.31 + j * 20.005, 23.662, 3.5, 0.259, 0.386, WHITE)
        x = 58.417
        y = 466.687
        z = 16.427
        b.box(x, y, z - 0.066, 11.76, 16.317, 0.484, WHITE)
        b.box(x, y, z + 0.402, 11.658, 16.177, 0.077, "frosted")
        for i in range(-6, 7):
            b.box(x + i * 0.963, y, z + 0.457, 0.127, 16.225, 0.111, "porcelain")
        for j in range(-3, 4):
            b.box(x, y + 2.679 * j, z + 0.453, 11.651, 0.139, 0.123, WHITE)
    if kit.info.get("edition", 0) >= 40:
        return
    with kit.mesh(GROUP, "内院 · 白色连桥与下层步道", **TAGS) as b:
        b.box(122.593, 465.234, 3.552, 3.364, 22.381, 0.496, WHITE)
        for x in (121.064, 124.129):
            b.box(x, 465.238, 4.021, 0.23, 22.396, 0.953, WHITE)
            b.box(x, 465.238, 4.966, 0.264, 22.409, 0.056, "alloy")
            for y in [454.73, 459.412, 465.5, 471.849, 475.894]:
                b.box(x, y, 4.021, 0.352, 0.353, 1.176, "porcelain")
            for y in (459.39, 472.06):
                b.box(x, y, -0.108, 0.556, 0.618, 3.763, WHITE)
                b.box(x, y, -0.109, 0.652, 0.739, 0.614, "greycourse")
        for x, y, sign in [(122.593, 454.409, -1), (122.593, 476.099, 1)]:
            s = b.frame((x - sign * 1.426, y), (x + sign * 1.426, y))
            window(s, 1.431, 4.045, 2.347, 2.358, 2, r, out=0.272, door=True)


def shop(kit, wing, r):
    # Two-storey round end. Windows follow the local tangent of the wall;
    # do not tile flat modules through the change of curvature at the door.
    with kit.mesh(GROUP, "南楼 · 弧形窗间墙、石裙和采光盖", **TAGS) as b:
        deck = TOP - 0.917
        b.solid(wing, -0.112, deck, RED, "oldWhite")
        jacket(b, wing, -0.111, 2.472, 0.112, "greycourse")
        jacket(b, wing, 2.441, 2.591, 0.139, WHITE)
        jacket(b, wing, 8.135, 8.292, 0.146, WHITE)
        jacket(b, wing, 10.099, deck, 0.127, WHITE)
        trim(b, wing, deck, 0.182, WHITE)
        joints(b, wing.buffer(-0.259), deck, 6.785, 5.87, "slate", 0.213)
        pts = list(wing.exterior.coords)
        edge = wing.exterior
        # Project requested points onto the actual perimeter, then orient the
        # sash normal by a chord. Avoid the flat wall facing the parent wing.
        from shapely import Point

        for i, (x, y) in enumerate(
            [
                (129.4, 437.1),
                (133.42, 437.2),
                (137.4, 436.3),
                (141.56, 436.11),
                (145.53, 436.77),
                (149.22, 437.18),
                (152.32, 438.48),
                (156.0, 450.4),
                (154.1, 453.72),
                (151.4, 456.5),
                (148.13, 457.48),
                (144.5, 457.79),
                (140.85, 457.71),
                (137.39, 457.11),
                (133.81, 457.08),
                (130.472, 456.89),
            ]
        ):
            a = edge.project(Point(x, y))
            mid = edge.interpolate(a)
            u, v = edge.interpolate(a - 0.131), edge.interpolate(a + 0.131)
            s = b.frame(mid.coords[0], (mid.x + v.x - u.x, mid.y + v.y - u.y))
            window(s, 0, 4.878, 1.514, 3.183, 2, r, head=1.373, profile=0.058)
            s.box(0, 0.145, 5.342, 1.561, 0.075, 0.076, "alloy")
            s.box(0, 0.029, 8.719, 1.652, 0.079, 0.781, WHITE)
            if i in (0, 2, 3, 4, 10, 11, 15):
                chiller(s, 0.097, 2.883, i, 0.135)
            if i in (0, 5, 10, 14):
                gutter(s, -1.492, 10.634, depth=0.126)
        # Oval wall segment by the gateway is straight in plan.
        a = pts[1 + 4 * SCALE]
        d = pts[2 + 4 * SCALE]
        s = b.frame(a, d)
        window(s, 2.543, 0.11, 4.216, 3.982, 5, r, door=True, out=0.151)
        window(s, 2.543, 5.639, 3.784, 2.341, 4, r, out=0.117)
        for dx in (-2.187, 2.115):
            s.box(2.543 + dx, 0.131, 0.116, 0.315, 0.321, 4.213, "greycourse")
        for x, y in [(134.542, 452.135), (149.761, 452.441), (149.419, 441.731), (131.591, 451.818)]:
            w = 1.671 if x > 132 else 1.044
            b.box(x, y, deck - 0.055, w + 0.183, w + 0.194, 0.235, "slate")
            b.box(x, y, deck + 0.131, w, w, 0.119, "alloy")
            b.box(x, y, deck + 0.247, w - 0.098, w - 0.086, 0.024, "slatesash")
            b.box(x, y, deck + 0.267, w, 0.047, 0.05, "alloy")
            b.box(x, y, deck + 0.268, 0.041, w, 0.049, "alloy")
        for y in [438.738, 443.989, 449.614, 453.788]:
            chiller(
                b.frame((126.316, 437.137), (126.293, 454.355)), y - 437.137, deck + 0.122, 1, 0.135
            )
    with kit.mesh(GROUP, "南楼 · 图文工作室门架与竖格栅", **TAGS) as b:
        c = 444.768
        # Keep the south pier tucked against the building. The crossing turns
        # north immediately in front of the shop.
        for j, y in enumerate((c - 2.612, c + 2.612)):
            x = 156.387 if not j else 157.631
            b.box(x, y, 0.043, 1.082, 0.727, 4.65, RED)
            b.box(x, y, -0.023, 1.177, 0.776, 0.375, "greycourse")
            b.box(157.032, y, 4.293, 2.846, 0.699, 1.57, WHITE)
            b.box(157.548, y, 5.378, 0.81, 0.766, 4.757, WHITE)
            b.box(157.502, y, 7.117, 2.981, 0.592, 0.481, WHITE)
            b.box(157.083, y, 9.129, 2.106, 0.691, 0.623, WHITE)
        b.box(157.569, c, 4.288, 2.71, 5.894, 1.521, "soffit")
        b.box(157.726, c, 5.773, 2.521, 5.922, 0.167, "alloy")
        b.box(157.478, c, 7.686, 2.819, 5.51, 0.117, "slatesash")
        b.box(158.945, c, 7.246, 0.374, 5.95, 0.638, WHITE)
        b.box(157.465, c, 9.341, 0.686, 5.859, 0.69, WHITE)
        b.box(157.465, c, 9.327, 0.703, 5.899, 0.077, "alloy")
        b.box(157.464, c, 10.009, 0.765, 5.942, 0.104, "porcelain")
        s = b.frame((158.846, c), (158.846, c + 1))
        printshop(s, 0, 5.094, 0)
        # Zigzag return walls flanking the low opening.
        for path in [
            [(156.338, 442.103), (155.857, 439.848), (154.759, 437.474), (153.997, 436.697)],
            [(157.536, 447.738), (156.729, 449.903), (155.837, 451.732), (154.441, 453.615)],
        ]:
            for u, v in segments(path):
                b.beam(u, v, 0.052, 0.268, 4.819, WHITE)
                b.beam(u, v, 0.051, 0.317, 1.347, "greycourse")
                b.beam(u, v, 4.847, 0.342, 0.113, "alloy")
        b.solid(
            Polygon(
                [
                    (155.387, 441.924),
                    (157.468, 441.883),
                    (162.295, 445.867),
                    (161.846, 448.067),
                    (155.48, 447.468),
                ]
            ),
            -0.071,
            0.107,
            "forestone",
        )


def exclusion():
    return union_all(
        [
            CROSS,
            COURT,
            box(119.233, 453, 126.198, 477),
            box(154.114, 439.05, 163.348, 450.872),
            box(156.32, 485.959, 165.45, 500.71),
        ]
    )


def build(kit, f, t):
    p, wing, south, central, slot, stairs, east = parts(f.g)
    r = Random(75683)
    wings(kit, p, south, slot, stairs, r, t)
    middle(kit, p, central, r)
    atrium(kit, p, east, r)
    balcony(kit, p, r)
    shop(kit, wing, r)
