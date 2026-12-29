"""Detail seen in the university's library, arena and monument images. Counts are inferred."""

import math
from math import cos, sin, tau

from landmarks import LAND


def terrace(kit, cx, cy):
    # Photographs 12 & 19. Broad central clearance for both existing walks.
    with kit.mesh(LAND, "问鼎广场 · 花器与压顶", reference="HDU 19 · fit by eye") as b:
        for side in (-1, 1):
            for i in (-1, 1):
                for u, v in [(15.3, 17), (10.2, 17), (17, 10.2)]:
                    x, y = cx + u * i, cy + side * v
                    b.box(x, y, 0.845, 0.72, 0.72, 0.062, "pale")
                    b.cyl(x, y, 0.907, 0.24, 0.267, "stone2", 16, 0.343)
                    b.cyl(x, y, 1.147, 0.042, 0.367, "cap", 20)
                    b.cyl(x, y, 1.189, 0.01, 0.311, "soil", 20)
                    kit.instance(
                        "53 · 灌木 | Understorey",
                        "Azalea" if u == 15.3 else "Laurel",
                        (x, y, 1.19),
                        (0.49, 0.49, 0.58 if u == 10.2 else 0.43),
                        i * 0.55 + v,
                    )
        for i in range(40):
            a = tau * i / 40
            for j in range(9):
                r = 10.165 - j * 0.334
                b.beam(
                    (cx + (r - 0.27) * cos(a), cy + (r - 0.27) * sin(a)),
                    (cx + r * cos(a), cy + r * sin(a)),
                    0.216 + j * 0.145,
                    0.014,
                    0.006,
                    "stone2",
                )
        # Segmented cap and fine bands between the upright carved panels.
        for a in [-math.pi / 6, math.pi / 2, 7 * math.pi / 6]:
            x, y = cx + 4.16 * cos(a), cy + 4.16 * sin(a)
            for j in range(9):
                b.box(x, y, 4.58 + j * 1.49, 1.91, 1.95, 0.057, "stone2", a)
            b.box(x, y, 3.94, 2.17, 2.19, 0.154, "stone2", a)
            b.box(x, y, 17.85, 2.01, 2.01, 0.24, "stone2", a)


def arena(kit, x, y):
    with kit.mesh(LAND, "体育馆 · 台阶扶手与檐口", reference="HDU 07 · inferred spacing") as b:
        for i in (-1, 1):
            for dy in [8, 16]:
                for k in range(24):
                    a = x + 55 - k * 0.39
                    z = 0.055 + (k + 1) * 0.17
                    off = dy * i
                    if dy == 16:
                        off = i * (17.76 - k * 0.09)
                    b.box(a, y + off, z - 0.16, 0.41, 0.48, 0.32, "cap")
                    b.cyl(a, y + off, z + 0.14, 0.93, 0.033, "silver", 7)
                for h in [0.55, 1.06]:
                    b.rod(
                        (x + 55, y + i * (17.76 if dy == 16 else dy), 0.225 + h),
                        (x + 55 - 23 * 0.39, y + i * (15.69 if dy == 16 else dy), 4.135 + h),
                        0.044,
                        "silver",
                    )
        for k in range(24):
            a = x + 55.16 - k * 0.39
            z = 0.055 + (k + 1) * 0.17
            b.box(a, y, z, 0.068, 35 - k * 0.18, 0.009, "stone2")
            for j in range(-8, 9):
                b.box(a - 0.166, y + j * 1.82, z, 0.31, 0.013, 0.007, "grout")
        for z, r in [(8.16, 46.88), (10.72, 47.67), (12.97, 48.36), (14.7, 48.92), (18.82, 53.9)]:
            b.ring(x, y, z, r, 0.12, 0.108, "silver", 144)
        for i in range(112):
            a = tau * (i + 0.5) / 112
            b.rod(
                (x + 21 * cos(a), y + 21 * sin(a), 21.89),
                (x + 53.88 * cos(a), y + 53.88 * sin(a), 19.23),
                0.073,
                "silver",
                5,
            )
            b.rod(
                (x + 46.85 * cos(a), y + 46.85 * sin(a), 8.18),
                (x + 48.93 * cos(a), y + 48.93 * sin(a), 14.75),
                0.031,
                "steel",
                5,
            )


def reading(kit, x):
    with kit.mesh(
        LAND, "图书馆 · 门廊与旗杆", reference="HDU 15 · position and dimensions inferred"
    ) as b:
        for off in [-8, -4, 0, 4, 8]:
            u = x + off
            for d in [-0.97, 0.97]:
                b.box(u + d, 525.12, 1.42, 1.86, 0.12, 2.65, "glass")
                b.box(u + 2 * d, 525.02, 1.42, 0.088, 0.12, 2.68, "bronze")
                b.box(u + 0.11 * d, 524.99, 1.42, 0.081, 0.09, 2.68, "bronze")
                b.cyl(u + 0.24 * d, 524.92, 2.21, 0.93, 0.022, "gold", 8)
            b.box(u, 525.06, 4.07, 4.01, 0.23, 0.15, "bronze")
        for side in (-1, 1):
            y = 512.9
            for j in range(9):
                b.box(
                    x + side * 11.92,
                    y + 0.2 + 0.42 * j,
                    0.05,
                    0.48,
                    0.435,
                    0.15 * (j + 1) + 0.26,
                    "stone",
                )
                b.cyl(x + side * 11.92, y + 0.2 + 0.42 * j, 0.15 * (j + 1) + 0.26, 0.83, 0.034, "steel")
            b.rod(
                (x + side * 11.92, y + 0.2, 1.22), (x + side * 11.92, y + 3.56, 2.42), 0.048, "silver"
            )
        u = x - 10.27
        b.cyl(u, 514.86, 0.22, 1.35, 0.43, "stone2")
        b.cyl(u, 514.86, 1.57, 20.52, 0.123, "silver", 12, 0.071)
        b.cyl(u, 514.86, 22.09, 0.18, 0.113, "gold", 10, 0.09)
        for zz in [20.42, 21.68]:
            b.rod((u, 514.86, zz), (u + 0.63, 514.86, zz), 0.037, "silver")
        b.rod((u + 0.58, 514.86, 1.63), (u + 0.58, 514.86, 21.68), 0.009, "white", 5)
        for i in range(32):
            a = tau * i / 32
            b.rod(
                (x + 3.2 * cos(a), 519.64, 40.59 + 3.2 * sin(a)),
                (x + 3.6 * cos(a), 519.64, 40.59 + 3.6 * sin(a)),
                0.028,
                "bronze",
                6,
            )
        for j in range(8):
            z = 14.42 + 4.03 * j
            for k in range(-21, 22):
                u = x + k
                v = 520.65 - 3.8 * ((u - x) / 22) ** 2
                if not (abs(k) < 5 and j > 5):
                    b.box(u, v - 0.04, z, 0.017, 0.039, 1.71, "stone2")
