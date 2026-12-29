"""Branch hierarchy and folded leaf sprays. Shared meshes with distinct silhouettes."""

import math
import random
from math import cos, sin, tau

import shapely
from mesh import segments

TREES = "52 · 树阵 | Trees"
BEDS = "53 · 灌木 | Understorey"


def leaf(b, p, ang, length, width, lift, m):
    x, y, z = p
    u, v = cos(ang), sin(ang)
    n = len(b.v)
    b.v.extend(
        [
            p,
            (
                x + u * length * 0.49 - v * width,
                y + v * length * 0.49 + u * width,
                z + lift * 0.5 + 0.017,
            ),
            (x + u * length, y + v * length, z + lift),
            (
                x + u * length * 0.47 + v * width,
                y + v * length * 0.47 - u * width,
                z + lift * 0.45 + 0.013,
            ),
        ]
    )
    b.face((n, n + 2, n + 1), m)
    b.face((n, n + 3, n + 2), m)


def tree(kit, seed, willow=False):
    r = random.Random(seed)
    u = r.uniform
    mats = [
        ["shade", "leaf", "leaf", "spring"],
        ["pine", "shade", "leaf", "leaf"],
        ["olive", "spring", "leaf", "sunleaf"],
        ["shade", "spring", "leaf", "olive"],
    ][seed % 4]
    if willow:
        mats = ["willow", "willow", "spring", "leaf"]
    with kit.mesh("MASTER", "Willow" if willow else "Tree " + str(seed)) as b:
        lean = u(-0.37, 0.37)
        trunk = [
            (0, 0, -0.05),
            (0.03, 0.07, 0.42),
            (lean, -0.15, 2.13),
            (lean + 0.19, 0.02, 3.58),
            (0.21, 0.32, 5.63),
        ]
        refined = kit.info.get("daylight")
        if refined:
            trunk[1] = (0.017, 0.021, 0.43)
            trunk[2] = (lean * 0.69, -0.071, 2.13)
        for j, (p, q) in enumerate(segments(trunk)):
            if refined:
                b.rod(
                    p, q, [0.231, 0.183, 0.151, 0.089][j], "bark", 16, [0.185, 0.156, 0.095, 0.054][j]
                )
                continue
            b.rod(p, q, [0.285, 0.207, 0.173, 0.099][j], "bark", 10, [0.202, 0.171, 0.101, 0.054][j])
        for j in range(7):
            a = tau * j / 7
            if refined:
                # Local randomness must not move any existing tree, branch or scene instance.
                rng = random.Random(111 + seed * 71 + j)
                a += rng.uniform(-0.32, 0.32)
                h = rng.uniform(0.08, 0.235)
                length = rng.uniform(0.23, 0.42)
                u0, v0 = cos(a), sin(a)
                b.rod(
                    (0.112 * u0, 0.112 * v0, h),
                    (0.255 * u0, 0.255 * v0, 0.052),
                    0.093,
                    "bark",
                    9,
                    0.062,
                )
                b.rod(
                    (0.255 * u0, 0.255 * v0, 0.052),
                    (length * u0, length * v0, -0.031),
                    0.064,
                    "bark",
                    8,
                    0.023,
                )
                for k in range(22):
                    az = a + rng.uniform(-0.55, 0.55)
                    r0 = rng.uniform(0.26, 0.70)
                    start = (r0 * cos(az), r0 * sin(az), -0.01)
                    leaf(
                        b,
                        start,
                        az + rng.uniform(-2, 2),
                        rng.uniform(0.024, 0.12),
                        0.012,
                        rng.uniform(0.026, 0.14),
                        rng.choice(["olive", "shade", "spring"]),
                    )
                continue
            b.rod((0, 0, 0.42), (0.54 * cos(a), 0.54 * sin(a), 0.02), 0.153, "bark", 6, 0.03)
        for i in range(13):
            a = i * 2.399 + u(-0.25, 0.25)
            d = u(1.42, 2.32) * (1 if i < 10 else 0.48)
            p = trunk[2 + i // 5]
            z = 3.5 + i * 0.307 + u(-0.32, 0.55)
            if willow:
                z = min(z, 5.64)
            v = (p[0] + d * cos(a) * 0.39, p[1] + d * sin(a) * 0.39, p[2] * 0.4 + z * 0.6)
            q = (d * cos(a), d * sin(a), z)
            b.rod(p, v, 0.108, "bark", 7, 0.079)
            b.rod(v, q, 0.08, "bark", 6, 0.046)
            for j in range(6):
                angle = a + u(-1.83, 1.83)
                radius = u(0.36, 1.59)
                tip = (q[0] + radius * cos(angle), q[1] + radius * sin(angle), q[2] + u(-0.23, 1.7))
                b.rod(q, tip, 0.046, "bark", 5, 0.015)
                for k in range(8):
                    angle2 = angle + u(-2.4, 2.4)
                    radius2 = u(0.19, 0.93)
                    lift = u(-0.46, 0.85)
                    t = (tip[0] + radius2 * cos(angle2), tip[1] + radius2 * sin(angle2), tip[2] + lift)
                    b.rod(tip, t, 0.017, "bark", 4, 0.004)
                    if willow:
                        length = min(t[2] - 0.37, u(1.76, 4.84))
                        last = t
                        for l in range(18):
                            f = (l + 1) / 18
                            tip2 = (
                                t[0] + 0.16 * sin(f * 3 + angle2),
                                t[1] + 0.31 * f,
                                t[2] - length * f,
                            )
                            b.rod(last, tip2, 0.009, "willow", 3, 0.008)
                            for sign in (-1, 1):
                                leaf(b, tip2, angle2 + sign * 1.4, 0.135, 0.032, -0.24, r.choice(mats))
                            last = tip2
                    else:
                        for l in range(6):
                            a3 = angle2 + l * 2.399 + u(-0.5, 0.5)
                            rad = u(0.17, 0.47)
                            end = (t[0] + rad * cos(a3), t[1] + rad * sin(a3), t[2] + u(-0.23, 0.33))
                            b.rod(t, end, 0.007, "bark", 3, 0.003)
                            for m in range(6):
                                f = m / 5
                                start = tuple(t[a] * (1 - f) + end[a] * f for a in range(3))
                                leaf(
                                    b,
                                    start,
                                    a3 + (-1) ** m * u(0.46, 1.44),
                                    u(0.156, 0.312),
                                    u(0.061, 0.116),
                                    u(-0.13, 0.155),
                                    r.choice(mats),
                                )


def shrub(kit, name, mats, seed):
    r = random.Random(seed)
    u = r.uniform
    with kit.mesh("MASTER", name) as b:
        for j in range(47):
            a = tau * j / 47 * 17
            d = math.sqrt(r.random()) * 0.89
            z = math.sqrt(1 - d * d) * u(0.81, 1.07)
            p = (d * cos(a), d * sin(a), z)
            b.rod((0, 0, 0), p, 0.029, "bark", 4, 0.005)
            for i in range(52):
                q = (p[0] + u(-0.24, 0.24), p[1] + u(-0.24, 0.24), p[2] + u(-0.24, 0.19))
                leaf(b, q, u(0, tau), u(0.091, 0.181), 0.066, u(-0.08, 0.11), r.choice(mats))


def masters(kit):
    for i in range(4):
        tree(kit, i)
    tree(kit, 11, True)
    shrub(kit, "Laurel", ["leaf", "shade", "leaf", "spring"], 26)
    shrub(kit, "Photinia", ["wine", "wine", "shade", "olive"], 15)
    shrub(kit, "Azalea", ["leaf", "bloom", "leaf", "spring"], 97)
    r = random.Random(78)
    with kit.mesh("MASTER", "Verge") as b:
        for j in range(127):
            x, y = r.uniform(-0.36, 0.36), r.uniform(-0.36, 0.36)
            for i in range(5):
                a = r.uniform(0, tau)
                b.poly(
                    [
                        (x - 0.008, y, 0),
                        (x + 0.008, y + 0.004, 0),
                        (x + 0.072 * cos(a), y + 0.077 * sin(a), r.uniform(0.046, 0.197)),
                    ],
                    r.choice(["leaf", "spring", "olive"]),
                )


class Garden:
    def __init__(self, kit, clear):
        self.kit = kit
        self.r = random.Random(713)
        self.clear = clear
        shapely.prepare(clear)
        self.used = {}
        self.points = []

    def put(self, x, y, scale=1, willow=False, source="inferred"):
        if shapely.intersects_xy(self.clear, x, y):
            return
        a = int(x // 6)
        b = int(y // 6)
        for i in range(a - 1, a + 2):
            for j in range(b - 1, b + 2):
                for u, v in self.used.get((i, j), []):
                    if (u - x) ** 2 + (v - y) ** 2 < 19:
                        return
        self.used.setdefault((a, b), []).append((x, y))
        self.points.append((x, y))
        self.kit.instance(
            TREES,
            "Willow" if willow else "Tree " + str(self.r.randrange(4)),
            (x, y, 0.0),
            [scale, scale, scale * self.r.uniform(0.92, 1.26)],
            self.r.random() * tau,
            basis=source,
        )

    def bush(self, x, y, size=1, name="Laurel", z=0.01):
        self.kit.instance(
            BEDS,
            name,
            (x, y, z),
            (size, size, size * self.r.uniform(0.62, 1.21)),
            self.r.uniform(0, tau),
        )
