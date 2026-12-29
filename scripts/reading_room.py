"""Three-dimensional library envelope adapted to the 2025 frontal and 2026 oblique photos."""

import random
from math import cos, sin, sqrt, tau

from mesh import rings, segments
from shapely import Point, Polygon, box, union_all

LAND = "21 · 图书馆 | Library"
stone = "sandstone"
darker = "reveal"
window = "clearview"
paints = ["ivoryglass", "draped", "blinds", "greyglass", window, "shutter"]


def parameters(edition=12):
    from studies import models

    return models(edition)["library"]["params"]


def build(kit, f, t):
    if kit.info.get("edition", 0) >= 23:
        from stacks import build as revised

        return revised(kit, f, t)
    p = parameters()
    recent = kit.info.get("edition", 0) >= 13
    cx = 3.0
    half = p["halfwidth"]
    crown = p["roof"]
    low = p["first_centre"]
    pitch = p["pitch"]
    h = p["wing"]
    zhead = p["lintel"]
    span = p["half_opening"]
    oz = p["oculus_height"]
    rad = p["oculus_radius"]
    rng = random.Random(92565)

    def front(u):
        return 517.25 + p["sag"] * (1 - (u / half) ** 2)

    def skin(b, poly, depth0, depth1, m, cap=None):
        """Develop in XZ, then bend on closely spaced vertical joints. Thickness along Y."""
        x0, z0, x1, z1 = poly.bounds
        n = max(1, round((x1 - x0) / 1.04))
        start = len(b.v)
        for i in range(n):
            q = poly.intersection(
                box(x0 + (x1 - x0) * i / n, z0 - 0.02, x0 + (x1 - x0) * (i + 1) / n, z1 + 0.02)
            )
            b.solid(q, -depth1, -depth0, m, cap)
        for j in range(start, len(b.v)):
            u, z, d = b.v[j]
            b.v[j] = (cx + u, front(u) - d, z)

    def strip(b, a, c, z, d, w, h, m, cell=1.1):
        n = max(1, round((c - a) / cell))
        for j in range(n):
            u = a + (c - a) * j / n
            v = a + (c - a) * (j + 1) / n
            b.beam((cx + u, front(u) + d), (cx + v, front(v) + d), z, w, h, m)

    ref = "HDU library 2025-09-19 + Commons 2026-11-05 + HDU 15. Inferred."
    # Main mass falls back from the front edge so all openings have visible returns.
    rear = [
        (cx + half, 523.6),
        (cx + half, 553.9),
        (16.2, 561.2),
        (3, 564.5),
        (-10.2, 561.2),
        (cx - half, 553.9),
        (cx - half, 523.6),
    ]
    top = Polygon(rear)
    foot = f.g.intersection(box(-80, 530.2, 80, 600)).difference(top.buffer(0.018, join_style=2))
    with kit.mesh(LAND, "图书馆 · 主体及退台", **t) as b:
        b.solid(top, -0.24, crown - 0.43, stone, "roof")
        roof = Polygon(
            [(cx + half, 523.68), (cx - half, 523.68)]
            + [(cx + u, front(u) + 0.036) for u in [half * (i / 25 - 1) for i in range(51)]]
        )
        b.solid(roof, crown - 0.52, crown - 0.065, stone, "roof")
        # Tower side & rear windows, recess shadows, mullions and corner strips.
        for rr in rings(top):
            for a, c in segments(rr.coords):
                if max(a[1], c[1]) < 523.8:
                    continue
                wall = b.frame(a, c)
                width = wall.length
                wall.box(width / 2, 0, crown - 0.43, width, 0.54, 0.51, stone)
                wall.box(width / 2, 0.012, crown + 0.08, width, 0.64, 0.095, "cap")
                for j in range(9):
                    z = low + pitch * j - 0.82
                    gap = 1.84 if width > 10 else 0.78
                    usable = width - 2 * gap
                    count = max(1, round(usable / 1.22))
                    if usable < 0.42:
                        continue
                    for k in range(count):
                        u = gap + (k + 0.5) * usable / count
                        wall.box(
                            u,
                            0.045,
                            z,
                            usable / count,
                            0.115,
                            1.73,
                            rng.choice(paints) if rng.random() < 0.42 else "glass3",
                        )
                        wall.box(gap + k * usable / count, 0.12, z, 0.06, 0.07, 1.73, "zinc")
                    for dz in [-0.14, 1.71]:
                        wall.box(width / 2, 0.174, z + dz, usable + 0.2, 0.56, 0.144, darker)
                    for u in [gap, width - gap]:
                        wall.box(u, 0.21, z, 0.33, 0.56, 1.76, darker)
                    if width > 20 and recent:
                        # Oblique HDU 15. The west face shows an opaque corner, narrow vents
                        # and a recessed service bay. The matching east return is inferred.
                        west = wall.p[0] < cx

                        def u_side(k):
                            return width - k if west else k

                        for slot in (0, 1):
                            wall.box(
                                u_side(0.88),
                                0.029,
                                z + 0.18 + slot * 0.87,
                                0.41,
                                0.094,
                                0.225,
                                "shutter",
                            )
                        for k in [1.55, 12.35, 16.34, 21.57, 24.66]:
                            wall.box(
                                u_side(k), 0.378, z - 1.1, 0.62 if k < 16 else 0.42, 0.99, 3.89, stone
                            )
                        wall.box(u_side(14.36), 0.272, z - 0.59, 3.54, 0.235, 2.72, "glass2")
                        wall.box(u_side(14.36), 0.744, z - 0.59, 3.54, 0.4, 0.28, stone)
                        for z0 in [0.27, 0.07, -0.12]:
                            wall.box(u_side(14.36), 0.748, z + z0, 3.53, 0.055, 0.044, "steel")
                        for k in [13.16, 14.32, 15.48]:
                            wall.box(u_side(k), 0.748, z - 0.5, 0.051, 0.058, 0.79, "steel")
                    elif width > 20:
                        for off in [0.48, 4.33, 9.3, 13.34, 17.25, 24.94]:
                            if off < width - 0.5:
                                wall.box(off, 0.27, z - 0.83, 0.39, 0.67, 3.81, stone)
                                wall.box(off, 0.095, z - 0.91, 0.19, 0.22, 0.18, "zinc")
        # Treated as a roof-level service volume, see rear-view limitations.
        b.box(cx, 543, crown - 0.44, 18.7, 11.4, 2.19, darker)
        b.box(cx, 543, crown + 1.73, 19.3, 11.92, 0.28, "cap")
        for x in (-12, 16):
            b.cyl(x, 550, crown - 0.43, 4.95, 0.047, "steel")
            b.cyl(x, 550, crown + 4.52, 0.19, 0.083, "lamp")
        for i in range(10):
            b.box(cx, 537.27, crown + 0.18 + i * 0.111, 10.8, 0.13, 0.064, "zinc")
        # Side closures in front of the recessed internal mass.
        for sign in (-1, 1):
            u = sign * half
            a = front(u)
            b.box(cx + u - sign * 0.32, (a + 523.6) / 2, -0.15, 0.64, 523.6 - a, crown + 0.15, stone)
            if recent:
                continue
            for j in range(9):
                z = low + j * pitch
                for k in range(2):
                    b.box(
                        cx + u + sign * 0.035,
                        a + 2.22 + k * 1.83,
                        z - 0.8,
                        0.102,
                        1.35,
                        1.55,
                        "greyglass",
                    )
                    b.box(
                        cx + u + sign * 0.117, a + 2.22 + k * 1.83, z - 0.8, 0.13, 0.057, 1.56, "zinc"
                    )

    holes = []
    bays = []
    for j in range(9):
        z = low + j * pitch
        start = 2.98 if j < 7 else rad + 0.01
        for sign in [-1, 1]:
            # Deep central openings under the oculus and separate return slots near both ends.
            if j < 7:
                a, c = sorted([sign * 0.29, sign * 2.22])
                holes.append(box(a, z - 1.31, c, z + 1.32))
            for a, c in [(start, half * 0.825), (half * 0.853, half * 0.928)]:
                a, c = sorted([sign * a, sign * c])
                holes.append(box(a, z - 0.84, c, z + 0.84))
                bays.append((a, c, z))
    # The circular opening sits between the short upper window bands.
    aperture = Point(0, oz).buffer(rad - 0.62, quad_segs=32)
    cut = union_all([*holes, aperture, box(-span, -0.9, span, zhead)])
    with kit.mesh(LAND, "馆藏区 · 弧面石材与洞口", reference=ref) as b:
        skin(b, box(-half, -0.11, half, crown).difference(cut), 0, 0.395, stone)
        strip(b, -half, half, crown, -0.031, 0.54, 0.09, "cap")
        for sign in [-1, 1]:
            # Return the stone-clad jambs all the way to the vestibule.
            x = cx + sign * span
            y = front(span)
            b.box(x + sign * 1.2, (y + 523.59) / 2, 0, 2.39, 523.59 - y, zhead, stone)
            b.box(x + sign * 2.72, 523.31, 0.02, 5.4, 0.59, zhead, darker)
        skin(b, box(-span, zhead, span, zhead + 0.39), 0.39, 6.05, darker)
    with kit.mesh(LAND, "馆藏区 · 带窗、内帘、金属压条", reference=ref) as b:
        for a, c, z in bays:
            n = max(1, round((c - a) / 0.97))
            tint = rng.choice([0, 1, 3, 4])
            for k in range(n):
                u = a + (c - a) * k / n
                v = a + (c - a) * (k + 1) / n
                if rng.random() < 0.23:
                    tint = rng.randrange(0, 6)
                material = paints[tint] if rng.random() > 0.076 else "lit"
                strip(b, u - 0.012, v + 0.012, z - 0.894, 0.46, 0.128, 1.786, material)
                strip(b, u - 0.017, u + 0.021, z - 0.873, 0.368, 0.094, 1.746, "zinc")
                if k % 4 == 1:
                    strip(b, u, v, z + 0.073, 0.359, 0.09, 0.046, "steel")
            strip(b, a, c, z - 0.86, 0.172, 0.52, 0.078, "steel")
        for j in range(7):
            z = low + j * pitch
            skin(b, box(-2.74, z - 1.68, 2.74, z - 1.31), 0.39, 4.6, stone)
            skin(b, box(-2.61, z - 1.31, 2.61, z + 1.32), 2.16, 2.26, "glass2")
            for i in range(-2, 3):
                b.box(cx + i, front(i) + 2.11, z - 1.31, 0.062, 0.106, 2.63, "zinc")
            for side in (-1, 1):
                for k in range(4):
                    b.cyl(
                        cx + side * (0.37 + k * 0.57),
                        front(0.37 + k * 0.57) + 0.287,
                        z - 1.32,
                        0.99,
                        0.022,
                        "steel",
                        8,
                    )
                for k in range(4):
                    strip(
                        b,
                        side * 0.29,
                        side * 2.21,
                        z - 0.32 - k * 0.232,
                        0.284,
                        0.063,
                        0.054 if k == 0 else 0.024,
                        "steel",
                    )
    with kit.mesh(LAND, "圆窗 · 双层回口与玻璃", reference=ref) as b:
        # No solid sky card. The reveal and glass sit behind a genuine circular hole.
        outer = Point(0, oz).buffer(rad, quad_segs=32)
        mid = Point(0, oz).buffer(rad - 0.66, quad_segs=32)
        skin(b, outer.difference(mid), -0.294, 0.421, stone)
        skin(b, mid.difference(Point(0, oz).buffer(rad - 0.774, quad_segs=32)), 0.403, 1.13, darker)
        skin(b, Point(0, oz).buffer(rad - 0.72, quad_segs=32), 1.096, 1.211, "greyglass")
        for i in range(-3, 4):
            w = sqrt((rad - 0.735) ** 2 - i * i)
            strip(b, i - 0.037, i + 0.037, oz - w, 1.01, 0.135, 2 * w, "zinc")
            strip(b, -w, w, oz + i, 1.01, 0.14, 0.078, "zinc")
        for i in range(36):
            a = tau * i / 36

            def joint(rr):
                x = rr * cos(a)
                return cx + x, front(x) - 0.299, oz + rr * sin(a)

            b.rod(joint(rad - 0.66), joint(rad), 0.011, darker, 5)

    # The flanking buildings retain the mapped rear V. Their green roof is visible in 2025.
    with kit.mesh(LAND, "裙房 · 绿顶及翼楼", reference=ref) as b:
        b.solid(foot, -0.22, h - 0.39, stone, "roof")
        b.solid(foot.buffer(-0.42), h - 0.39, h - 0.17, "soil", "turf")
        for rr in rings(foot):
            for a, c in segments(rr.coords):
                wall = b.frame(a, c)
                L = wall.length
                if L < 0.4:
                    continue
                wall.box(L / 2, -0.12, h - 0.411, L, 0.34, 0.43, "cap")
                if L < 4.2 or top.distance(Point(wall.point(L / 2, 0))) < 0.16:
                    continue
                n = round((L - 1.6) / 3.68)
                if n < 1:
                    continue
                cell = (L - 1.6) / n
                for j in range(n):
                    u = 0.8 + (j + 0.5) * cell
                    wall.box(u, 0.055, 1.47, cell * 0.60, 0.125, 4.65, "glass")
                    wall.box(u, 0.14, 1.46, 0.086, 0.116, 4.66, "zinc")
                    for z in [2.9, 4.64, 5.82, 6.05]:
                        wall.box(u, 0.15, z, cell * 0.6, 0.128, 0.079, "silver")
                    wall.box(u, 0.09, 7.63, cell * 0.63, 0.227, 2.92, "glass3")
                    wall.box(u, 0.255, 7.63, 0.27, 0.56, 2.94, stone)
                    wall.box(u, 0.34, 9.71, cell * 0.66, 0.48, 0.24, "zinc")
                    wall.box(u, 0.18, 7.54, cell * 0.68, 0.52, 0.104, darker)
        for side in [-1, 1]:
            u = cx + side * 53.9
            b.box(u, 533, -0.1, 8.35, 8.14, h + 1.04, stone)
            b.box(u, 533, h + 0.94, 8.54, 8.24, 0.126, "cap")
            for z, wid, ht in [(2.5, 1.28, 4.7), (8.14, 2.8, 1.81)]:
                b.box(u, 528.86, z, wid, 0.19, ht, "glass2")
                b.box(u, 528.73, z, 0.083, 0.11, ht, "zinc")
                b.box(u, 528.72, z + ht / 2, wid, 0.09, 0.081, "zinc")
    with kit.mesh(LAND, "入口 · 门廊、落地玻璃和阶梯", reference=ref) as b:
        top_z = 2.64
        b.box(cx, 524.12, 0, 27.72, 8.4, top_z, "steps")
        # Eighteen individually modelled risers with distinct nosings and outer landings.
        for k in range(18):
            z = 0.11 + 2.53 * (k + 1) / 18
            w = 34.57 - 0.365 * k
            y = 514.26 + k * 0.33
            b.box(cx, y, 0.02, w, 0.332, z - 0.055, "riser")
            b.box(cx, y - 0.013, z - 0.035, w + 0.042, 0.35, 0.035, "steps")
            b.box(cx, y - 0.145, z, w, 0.025, 0.004, "grout")
        for side in [-1, 1]:
            x = cx + side * 6.06
            b.box(x, 521.23, top_z, 1.19, 1.23, zhead - top_z, stone)
            for u in (4.56, 11.2):
                x = cx + u * side
                b.cyl(x, 520.69, top_z, 0.56, 0.298, "granite", 14, 0.53)
                kit.instance(
                    "53 · 灌木 | Understorey",
                    "Laurel",
                    (x, 520.69, top_z + 0.54),
                    (0.822, 0.822, 0.966),
                    side,
                )
        b.box(cx, 523.32, top_z, 26, 0.35, zhead - top_z, "glass")
        for i in range(-9, 10):
            b.box(cx + i * 1.37, 523.101, top_z, 0.082, 0.141, zhead - top_z, "bronze")
        for j in range(4):
            b.box(cx, 523.072, top_z + j * 2.33, 26.3, 0.194, 0.115, "bronze")
        for i in range(-2, 3):
            u = cx + i * 4.82
            b.box(u, 522.98, top_z, 3.86, 0.168, 2.86, window)
            b.box(u, 522.75, top_z + 2.86, 4.07, 0.62, 0.28, "silver")
            for k in [-1, 0, 1]:
                b.box(u + k * 1.94, 522.85, top_z, 0.111, 0.12, 2.89, "silver")
            for sign in [-1, 1]:
                b.cyl(u + sign * 0.17, 522.758, top_z + 0.62, 1.43, 0.018, "silver", 7)
    if recent:
        for n, glyph in enumerate("图书馆"):
            u = (n - 1) * 4.23
            if kit.info.get("edition", 0) >= 14:
                from inscriptions import reading

                reading(kit, LAND, n, (cx + u, front(u) - 0.041, 13.004), -2 * p["sag"] * u / half**2)
                continue
            kit.text(
                LAND,
                glyph,
                (cx + u, front(u) - 0.146, 13.108),
                2.13,
                "gold",
                -2 * p["sag"] * u / half**2,
            )
        surroundings(kit, rng, cx)
    else:
        kit.text(LAND, "图书馆", (cx, front(0) - 0.211, 13.066), 2.25, "gold")
        surroundings(kit, rng, cx, lighting=False)


def surroundings(kit, rng, cx, lighting=True):
    if lighting:
        for sign in [-1, 1]:
            if kit.info.get("edition", 0) < 74:
                kit.instance(
                    "42 · 道路设施 | Street",
                    "Twin light",
                    (cx + sign * 26.73, 515.16, 0.079),
                    (1.04, 1.04, 1.87),
                    0.09 * sign,
                    basis="HDU 15 + library25",
                )
            for row in range(3):
                for j in range(11):
                    if rng.random() > 0.18:
                        kit.instance(
                            "42 · 道路设施 | Street",
                            "Bike",
                            (
                                cx + sign * (17.31 + j * 0.668),
                                (513.48, 506.27, 502.85)[row] + rng.uniform(-0.2, 0.23),
                                0.09,
                            ),
                            rng.uniform(0.895, 1.05),
                            rng.uniform(1.18, 1.77),
                            basis="library25. Positions and models inferred.",
                        )
    # Trees and cycle parking are inferred from the public photograph, kept away from the actual walk.
    for sign in (-1, 1):
        for j in range(10):
            x = cx + sign * (23.45 + j * 3.66)
            for i in range(3):
                kit.instance(
                    "53 · 灌木 | Understorey",
                    rng.choice(["Laurel", "Photinia"]),
                    (x + rng.uniform(-1.24, 1.24), 525.7 - i * 1.93, 0.08),
                    rng.uniform(1.51, 2.3),
                    rng.uniform(-3.0, 3.0),
                )
            existing = [item[2][:2] for item in kit.info["instances"] if item[1].startswith("Tree ")]
            if j % 2 == 1 and all((x - xx) ** 2 + (524 - yy) ** 2 > 23 for xx, yy in existing):
                kit.instance(
                    "52 · 树阵 | Trees",
                    "Tree " + str(rng.randrange(4)),
                    (x, 524 + rng.uniform(-2, 1), 0.0),
                    rng.uniform(0.84, 1.22),
                    rng.random() * tau,
                    basis="shape inference, library25",
                )
        for k in range(11):
            kit.instance(
                "42 · 道路设施 | Street",
                "Bike",
                (cx + sign * (16.97 + k * 0.679), 515.8 + rng.uniform(-0.22, 0.22), 0.081),
                rng.uniform(0.91, 1.04),
                rng.uniform(1.27, 1.59),
                basis="library25, approximate",
            )
