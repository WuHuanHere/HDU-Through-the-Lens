"""Photo-guided landmarks. Refer to the numbered observation register, not survey drawings."""

import math
import random
from math import cos, pi, sin, tau

import numpy as np
from gate_profile import BLADE, EAST, SCALE, WEST
from mesh import rings, segments
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient

LAND = "20 · 地标 | Landmarks"


def gate(kit, cx=3, cy=4):
    if kit.info.get("edition", 0) >= 14:
        from gateway import build

        return build(kit, cy)

    # Longitudinal triangular steel lattice with asymmetrically rising east end.
    def xyz(i, j):
        t = i / 46
        u = -37.3 + t * 74.6
        dy, dz = ((-2.25, 0), (2.25, 0), (0, 2.18))[j]
        return (
            cx + u,
            cy + dy + 4.3 * max(0, min(1, (t - 0.828) / 0.089)),
            7.35 + 5.4 * (t - 0.28) ** 2 + 2.7 * t**3 + dz,
        )

    with kit.mesh(LAND, "长虹揽月 · 钢网架", reference="HDU 十景 + 2,4,6", published_span_m=74.6) as b:
        for i in range(47):
            for j in range(3):
                p = xyz(i, j)
                q = xyz(i, (j + 1) % 3)
                b.rod(p, q, 0.056, "truss")
                b.cyl(*p, 0.13, 0.109, "red", 8)
                if i < 46:
                    b.rod(p, xyz(i + 1, j), 0.093, "truss")
                    b.rod(p, xyz(i + 1, (j + 1) % 3), 0.04, "truss")
                    if j < 3:
                        b.rod(q, xyz(i + 1, j), 0.034, "truss")
        for side in [-1, 1]:
            x = WEST if side < 0 else EAST
            b.box(x, cy, 0, 5.8, 7.4, 0.38, "granite")
            for dx in [-2.5, 2.5]:
                for p in range(6):
                    b.box(x + dx, cy - 2.7 + p * 1.08, 0.37, 0.15, 0.082, 5.6, "cream")
                for z in [1.34, 2.72, 4.11, 5.36]:
                    b.box(x + dx, cy, z, 0.19, 5.57, 0.092, "silver")
            b.box(x, cy, 0.36, 4.9, 5.6, 5.75, "reflect")
            b.box(x, cy, 5.96, 6.2, 7, 0.35, "cream")
            for y in [cy - 2.88, cy + 2.88]:
                for k in range(7):
                    b.box(x - 2.48 + 0.825 * k, y, 0.34, 0.083, 0.13, 5.68, "silver")
                for k in range(1, 5):
                    b.box(x, y, k * 1.2, 5, 0.15, 0.092, "silver")
            for i in range(4):
                u = x - 2.68 + i * 1.79
                h = xyz((u - cx + 37.3) / 74.6 * 46, 0)[2]
                for v in (cy - 3.18, cy + 3.18):
                    b.cyl(u, v, 0.07, h - 0.12, 0.254, "cream", 14)
                    b.cyl(u, v, 0, 0.55, 0.334, "granite", 14)
                    b.rod((u, v, h - 0.16), (u, cy + math.copysign(2.25, v - cy), h), 0.14, "silver")
            for dx in (0, 1.25):
                b.box(cx + side * (10 + dx), cy - 5, 0.02, 0.22, 9, 0.17, "cap")
            b.box(cx + side * 10.6, cy - 4, 0.18, 0.91, 1.65, 2.55, "blue")
            b.box(cx + side * 10.6, cy - 4, 1.08, 0.98, 1.71, 1.15, "glass")
            b.box(cx + side * 10.6, cy - 4, 2.7, 1.2, 1.97, 0.15, "white")
        for side in (-1, 1):
            for j in range(11):
                b.cyl(cx + side * 6.42, cy - 6.31 + 1.51 * j, 0.132, 0.68, 0.088, "silver", 10)
                b.cyl(cx + side * 6.42, cy - 6.31 + 1.51 * j, 0.61, 0.049, 0.089, "yellow", 10)
            for j in range(6):
                b.cyl(cx + side * 7.71, cy - 12.5 + j * 0.88, 0.165, 0.66, 0.084, "steel", 8)
            for j in range(6):
                b.box(cx + side * (0.83 + 1.23 * j), cy + 4.07, 0.135, 0.47, 1.85, 0.004, "stripe")
    # The tall blade carries a round emblem in front, not a documented clock dial.
    x, y = cx + 31.7, cy + 1
    with kit.mesh(
        LAND,
        "南门 · 帆形砖塔",
        height_m=BLADE,
        height_basis="HDU nearly 30 m / 2-view proportion inference",
        reference="2,4,6",
    ) as b:
        b.box(x, y, -0.8, 8.7, 6.2, 1.2, "stone2")
        start = len(b.v)
        outline = box(-2.775, 0.1, 2.775, 29.65).difference(Point(0, 27.05).buffer(1.342, quad_segs=20))
        b.solid(outline, -0.685, 0.685, "brick2")
        for k in range(start, len(b.v)):
            a, h, d = b.v[k]
            b.v[k] = (x - 1.4 + a, y + 1.8 - d, h)
        b.box(x - 3.05, y, 0.1, 2.05, 3.95, 24.4, "brick")
        b.box(x + 2.65, y - 0.9, 0.08, 3.88, 2.05, 24.98, "brick2")
        b.box(x + 0.1, y + 0.52, 0.1, 2.11, 2.31, 22.2, "glass3")
        for k in range(8):
            z = 1.2 + k * 2.92
            b.box(x - 0.61, y - 1.08, z, 2.64, 2.6, 0.17, "white")
            for dx in [-1.61, -0.08, 0.51]:
                b.box(x + dx, y - 2.1, z, 0.103, 0.13, 2.81, "cream")
            for dz in [0.52, 1, 1.48, 1.96, 2.44]:
                b.box(x - 0.59, y - 2.13, z + dz, 2.28, 0.079, 0.062, "silver")
            b.box(x + 3.89, y - 1.947, z + 0.35, 0.30, 0.08, 0.57, "glass")
        b.box(x - 1.4, y + 1.8, 29.64, 5.65, 1.52, 0.09, "cap")
        b.box(x + 2.65, y - 0.9, 25, 4, 2.15, 0.1, "cap")
        b.v[:] = [(u, v, z * SCALE) for u, v, z in b.v]
    with kit.mesh(LAND, "南门 · 可选圆饰（简化）", ref="2,4,17 · alternatives") as b:
        for r, mat, z in [
            (1.42, "cream", 1.1),
            (1.3, "blue", 1.03),
            (1.11, "white", 0.96),
            (0.96, "blue", 0.89),
        ]:
            b.rod((x - 1.4, y + z, 27.05), (x - 1.4, y + z - 0.09, 27.05), r, mat, 48)
        for dy in [-0.25, 0.05, 0.35]:
            b.wire(
                [
                    (x - 2.12 + 1.4 * i / 12, y + 0.757, 27 + dy + 0.15 * sin(i * pi / 6))
                    for i in range(13)
                ],
                0.046,
                "white",
            )
        b.v[:] = [(u, v, z * SCALE) for u, v, z in b.v]
        b.rod((x + 4.5, y - 1, 18.6 * SCALE), xyz(46, 0), 0.054, "silver")
    kit.text(
        LAND,
        "杭州电子科技大学",
        (x + 2.36, y - 1.994, 16.14 * SCALE),
        1.42 * SCALE,
        "gold",
        vertical=True,
    )


def monument(kit, cx=2.45, cy=320):
    if kit.info.get("edition", 0) >= 17:
        from forum import forum

        return forum(kit, cx, cy)
    with kit.mesh(
        LAND, "问鼎广场 · 三省问天", reference="HDU 十景 + 12,14,19", basis="photo inference"
    ) as b:
        for i in range(10):
            b.cyl(cx, cy, 0.065 + i * 0.145, 0.151, 10.2 - 0.334 * i, "pale", 64)
        b.cyl(cx, cy, 1.51, 0.16, 7.24, "stone2", 64)
        for a in [-pi / 6, pi / 2, 7 * pi / 6]:
            x, y = cx + 4.16 * cos(a), cy + 4.16 * sin(a)
            b.box(x, y, 1.66, 2.08, 2.08, 2.46, "stone", a)
            b.box(x, y, 4.1, 1.84, 1.87, 14.15, "stone", a)
            b.cyl(x, y, 18.25, 0.58, 0.76, "stone", 24)
            for k in range(4):
                angle = a + k * pi / 2

                def relief(u, z, mat):
                    b.box(
                        x + 0.964 * cos(angle) - u * sin(angle),
                        y + 0.964 * sin(angle) + u * cos(angle),
                        z,
                        0.109,
                        0.155,
                        1.53,
                        mat,
                        angle,
                    )

                for j in range(7):
                    u = 0.44 * cos(j * 3.54)
                    relief(u, 5.3 + 1.5 * j, "stone2")
                    b.box(
                        x + 0.958 * cos(angle),
                        y + 0.958 * sin(angle),
                        5.27 + 1.5 * j,
                        0.097,
                        0.94,
                        0.132,
                        "stone2",
                        angle,
                    )
        b.ring(cx, cy, 15.67, 4.3, 0.79, 1.37, "bronze", 80)
        for z in [15.65, 16.99]:
            b.ring(cx, cy, z, 4.37, 0.94, 0.132, "gold", 80)
        for j in range(36):
            a = tau * j / 36
            b.rod(
                (cx + 4.68 * cos(a), cy + 4.68 * sin(a), 16.38),
                (cx + 4.77 * cos(a), cy + 4.77 * sin(a), 16.38),
                0.105,
                "gold",
                10,
            )
        b.cyl(cx, cy, 1.63, 22, 0.094, "silver", 12, 0.045)
        for s in [-1, 1]:
            for k in range(-6, 7):
                for x, y in [(cx + s * 17, cy + k * 2.55), (cx + k * 2.55, cy + s * 17)]:
                    if min(abs(x - cx), abs(y - cy)) < 5:
                        continue
                    b.box(x, y, 0.055, 0.5, 0.52, 0.73, "granite")
                    b.box(x, y, 0.77, 0.57, 0.57, 0.076, "cap")

    if kit.info.get("forecourt"):
        from forecourt import terrace

        terrace(kit, cx, cy)


def gym(kit, f, t):
    cx, cy = f.xy
    with kit.mesh(LAND, "飞碟体育馆 · 屋架与主场馆", **t) as b:
        b.cyl(cx, cy, 0, 4.16, 48.4, "granite", 112, 47)
        b.cyl(cx, cy, 4.16, 11.25, 45.3, "reflect", 112, 48.65)
        b.cyl(cx, cy, 8.1, 6.72, 46.75, "tile", 112, 48.8)
        b.cyl(cx, cy, 14.82, 3.45, 48.83, "zinc", 112, 53.7)
        b.cyl(cx, cy, 18.22, 0.94, 53.87, "silver", 112)
        b.cyl(cx, cy, 19.16, 2.65, 53.86, "cream", 112, 21)
        b.cyl(cx, cy, 21.81, 0.15, 21.16, "silver", 112)
        for k in range(96):
            a = tau * k / 96
            dx, dy = cos(a), sin(a)
            b.rod(
                (cx + 45.42 * dx, cy + 45.42 * dy, 4),
                (cx + 48.98 * dx, cy + 48.98 * dy, 14.96),
                0.135,
                "silver",
            )
            if k % 4 == 0 and k not in (0,):
                b.rod(
                    (cx + 47.52 * dx, cy + 47.52 * dy, 3.25),
                    (cx + 49.9 * dx, cy + 49.9 * dy, 16.25),
                    0.64,
                    "cream",
                    10,
                )
            if k % 6 == 0:
                p = cx + 47.5 * dx, cy + 47.5 * dy, 31
                b.rod((cx + 43 * dx, cy + 43 * dy, 19.38), p, 0.94, "white", 10, 0.33)
                for sign in [-1, 1]:
                    b.rod(
                        p,
                        (cx + 49 * cos(a + sign * 0.236), cy + 49 * sin(a + sign * 0.236), 19.48),
                        0.065,
                        "steel",
                    )
            if k % 12 == 3:
                b.cyl(cx + 34 * dx, cy + 34 * dy, 20.1, 5.3, 7.4, "white", 4, 0.08)
        for k in range(-8, 9):
            a = 0.0274 * k
            b.rod(
                (cx + 45.76 * cos(a), cy + 45.76 * sin(a), 4.08),
                (cx + 46.66 * cos(a), cy + 46.66 * sin(a), 7.77),
                0.092,
                "silver",
            )
            b.box(cx + 45.97 * cos(a), cy + 45.97 * sin(a), 4.14, 0.36, 1.21, 2.78, "glass", a)
            b.box(cx + 46.16 * cos(a), cy + 46.16 * sin(a), 6.82, 0.33, 1.26, 0.093, "silver", a)
        for k in range(24):
            b.box(cx + 55 - k * 0.39, cy, 0.055, 0.41, 36 - k * 0.18, 0.17 * (k + 1), "granite")
        for offset in [] if kit.info.get("forecourt") else [-16, -8, 8, 16]:
            b.rod((cx + 55, cy + offset, 1.07), (cx + 46, cy + offset, 5.14), 0.066, "silver")
            for j in range(8):
                b.cyl(cx + 55 - j * 1.18, cy + offset, j * 0.53, 1.13, 0.045, "silver")
    kit.text(LAND, "杭州电子科技大学", (cx + 48.65, cy, 12), 1.56, "gold", pi / 2)
    if kit.info.get("forecourt"):
        from forecourt import arena

        arena(kit, cx, cy)
    kit.text(LAND, "体育馆", (cx + 48, cy, 9.77), 1.36, "gold", pi / 2)


def library(kit, f, t):
    # Use the wing footprint at the lower floors. Split the tower off from the podium.
    cx = 3

    def front(x):
        return 520.65 - 3.8 * ((x - cx) / 22) ** 2

    arc = [(cx + x, front(cx + x)) for x in range(-22, 23, 2)]
    tower = Polygon([*arc, (25, 555), (19, 563), (3, 565), (-14, 563), (-19, 555)])
    podium = f.g.difference(box(-20, 510, 26, 545))
    with kit.mesh(LAND, "图书馆 · 双翼与基座", **t) as b:
        b.solid(podium, -0.16, 10.12, "stone", "roof")
        for ring in rings(podium):
            for p, q in segments(ring.coords):
                wall = b.frame(p, q)
                l = wall.length
                if l < 3:
                    continue
                wall.box(l / 2, 0.01, 9.87, l, 0.44, 0.38, "stone2")
                for k in range(int(l / 3)):
                    u = (k + 0.5) * l / int(l / 3)
                    for z in [1.19, 5.66]:
                        wall.box(u, 0.02, z, 1.74, 0.16, 2.81, "glass3")
                        wall.box(u, 0.11, z + 2.09, 1.82, 0.16, 0.095, "silver")
        for k in range(9):
            b.box(cx, 513.1 + 0.42 * k, 0.055, 25, 0.435, 0.15 * (k + 1), "granite")
        b.box(cx, 524, 0.0, 33, 15, 1.41, "granite")
        b.box(cx, 542, 1.4, 40, 33, 8.84, "reflect")
        for i in range(-12, 13):
            b.box(cx + i * 1.53, 525.42, 1.42, 0.106, 0.24, 8.8, "bronze")
        for j in [3.9, 6.68, 9.4]:
            b.box(cx, 525.42, j, 39, 0.22, 0.14, "bronze")
        for x in [-16, -5, 5, 16]:
            b.box(cx + x, 521.46, 0.06, 1.53, 1.53, 10.56, "stone")
        for side in [-1, 1]:
            b.box(cx + side * 17, 529, 0.1, 10, 20, 11, "stone")
            b.box(cx + side * 20.9, 537, 0.15, 2.3, 39, 10.89, "stone")
        b.box(cx, 520.8, 9.06, 32, 3.3, 2.85, "stone")
    if kit.info.get("forecourt"):
        from forecourt import reading

        reading(kit, cx)
    kit.text(LAND, "图书馆", (cx, 519.06, 10.5), 1.75, "bronze")
    with kit.mesh(LAND, "图书馆 · 内弧带窗与圆窗", ref="HDU 15,6,8") as b:
        b.solid(tower, 10.0, 46.45, "stone", "roof")
        for p, q in segments(list(orient(tower).exterior.coords)):
            wall = b.frame(p, q)
            l = wall.length
            u = (p[0] + q[0]) / 2 - cx
            frontal = max(p[1], q[1]) < 522
            for j in range(8):
                z = 12.28 + 4.03 * j
                if frontal and abs(u) > 19:
                    continue
                if frontal and abs(u) < 4 and j >= 6:
                    continue
                if not frontal and l < 6:
                    continue
                width = l if frontal else l * 0.83
                wall.box(
                    l * 0.5,
                    0.033,
                    z,
                    width,
                    0.08,
                    2.01,
                    "lit" if (j * 3 + int(u)) % 7 in (1, 4) else "glass3",
                )
                wall.box(l * 0.5, 0.162, z - 0.126, width, 0.38, 0.146, "stone2")
                wall.box(l * 0.5, 0.131, z + 1.92, width, 0.29, 0.154, "stone2")
                for k in range(max(1, round(width / 1.23))):
                    x = (l - width) / 2 + (k + 0.5) * width / max(1, round(width / 1.23))
                    wall.box(x, 0.132, z, 0.068, 0.16, 1.966, "silver")
            for z in (11.6, 16, 20, 24, 28, 32, 36, 40, 44.1, 45.9):
                wall.box(l / 2, 0.023, z, l, 0.079, 0.037, "stone2")
            wall.box(l / 2, 0.07, 46.45, l, 0.56, 0.56, "stone")
        for dx in (-2.08, 0, 2.08):
            b.box(cx + dx, front(cx + dx) - 0.256, 11.45, 0.55, 0.86, 25.71, "stone")
        b.rod((cx, 520.32, 40.59), (cx, 519.8, 40.59), 3.63, "stone2", 64)
        b.rod((cx, 519.78, 40.59), (cx, 519.64, 40.59), 3.17, "glass", 64)
        for i in [-2, -1, 0, 1, 2]:
            h = math.sqrt(10 - i * i)
            b.box(cx + i, 519.56, 40.59 - h, 0.094, 0.14, h * 2, "bronze")
        b.box(cx, 519.51, 40.54, 6.3, 0.17, 0.113, "bronze")
        b.box(cx, 543, 46.45, 21, 12, 2.1, "stone2")
        b.box(cx, 543, 48.55, 21.6, 12.6, 0.31, "cap")
        for x in (-12, 16):
            b.cyl(x, 550, 46.45, 5, 0.058, "steel")
            b.cyl(x, 550, 51.45, 0.24, 0.095, "lamp")


def gallery(kit, items):
    if kit.info.get("edition", 0) >= 67:
        from reading_grove import gallery as vine_gallery

        return vine_gallery(kit, items)
    from botany import leaf

    rng = random.Random(29)
    line = next(f.g for f in items if f.uid == "w855691224")
    with kit.mesh(LAND, "文一苑 · 藤廊", osm="w855691224", reference="13") as b:
        for p, q in segments(line.coords):
            side = b.frame(p, q)
            l = side.length
            side.box(l * 0.5, 0, 0.055, l, 4.03, 0.206, "granite")
            n = max(1, round(l / 3.92))
            for j in range(n + 1):
                u = j * l / n
                for s in [-1, 1]:
                    a = side.point(u, s * 1.72)
                    side.box(u, s * 1.72, 0.25, 0.53, 0.49, 0.52, "stone2")
                    side.box(u, s * 1.72, 0.77, 0.39, 0.4, 2.31, "tile")
                    b.rod((*a, 3.06), (*side.point(u, 0), 3.85), 0.146, "cream", 6)
                    if j < n:
                        side.box(u + 0.5 * l / n, s * 1.54, 0.608, l / n, 0.44, 0.131, "timber")
                        side.box(u + 0.5 * l / n, s * 1.56, 3.05, l / n, 0.18, 0.22, "cream")
                        b.wire(
                            [
                                (
                                    *side.point(
                                        u + 0.28 * sin(k * 0.75), s * (1.7 + 0.31 * cos(k * 0.75))
                                    ),
                                    0.33 + k * 0.178,
                                )
                                for k in range(17)
                            ],
                            0.045,
                            "bark",
                        )
            if l < 6:
                continue
            for i in range(round(l * 5)):
                x = i / 5
                for s in [-1, 1]:
                    b.rod(
                        (*side.point(x, s * 1.76), 3.18), (*side.point(x, 0), 3.97), 0.046, "timber", 5
                    )
                    for j in range(55):
                        d = rng.uniform(0, 1.89)
                        a = side.point(x + rng.uniform(-0.182, 0.17), s * d)
                        leaf(
                            b,
                            (*a, 3.93 - d * 0.42 + rng.uniform(-0.26, 0.16)),
                            rng.uniform(0, tau),
                            0.26,
                            0.087,
                            rng.uniform(-0.17, 0.14),
                            rng.choice(["leaf", "spring", "shade"]),
                        )
        for i in range(260):
            leaf(
                b,
                (rng.uniform(-67, -12), 779 + rng.uniform(-0.66, 0.88), 0.268),
                rng.uniform(0, tau),
                0.14,
                0.05,
                0.009,
                rng.choice(["olive", "timber", "sunleaf"]),
            )


def shelter(kit, f, t):
    cx, cy = f.xy
    with kit.mesh(LAND, "兰亭附近 · 亭榭", **t) as b:
        b.solid(f.g, 0, 0.31, "granite")
        for s in (-1, 1):
            for i in [-3, 0, 3]:
                b.cyl(cx + i, cy + s * 2.23, 0.31, 3.33, 0.165, "bronze", 12)
            b.box(cx, cy + s * 2.23, 3.46, 7.44, 0.42, 0.37, "timber")
            for j in range(7):
                t = j / 7
                u = (j + 1) / 7

                def row(i, e):
                    return cx + e * 4.37, cy + s * 3.41 * i, 3.51 + 1.79 * (1 - i) ** 1.62

                b.poly([row(t, -1), row(t, 1), row(u, 1), row(u, -1)], "zinc")
                for x in np.arange(-4.34, 4.35, 0.245):
                    b.rod(row(t, x / 4.37), row(u, x / 4.37), 0.072, "zinc", 6)
        b.rod((cx - 4.6, cy, 5.29), (cx + 4.6, cy, 5.29), 0.16, "steel")
