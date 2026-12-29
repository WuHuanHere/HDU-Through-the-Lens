"""Clipped lawn on the five shallow shelves. Linked tufts use the actual
tangent and span of each strip. Sown gaps are intentional near the stone."""

from math import ceil, cos, pi, radians, sin
from random import Random


def tufts(kit):
    r = Random(21973)
    for index in range(7):
        with kit.mesh("MASTER", f"Bentgrass {index}") as b:
            for _ in range(159):
                x = r.uniform(-0.496, 0.496)
                y = r.uniform(-0.521, 0.521)
                if r.random() < 0.19:
                    y = (1 if y > 0 else -1) * r.uniform(0.447, 0.519)
                tone = r.choices(
                    ["glossMid", "glossLeaf", "glossBud", "stemFan", "stemRed"],
                    weights=[30, 35, 11, 5, 14],
                )[0]
                z0 = r.uniform(-0.006, -0.002)
                beta = r.random() * pi * 2
                h = r.uniform(0.017, 0.047)
                for k in range(r.randint(3, 6)):
                    a = beta + r.uniform(-1.4, 1.4)
                    length = h * r.uniform(0.51, 1.08)
                    tip = r.uniform(0.013, 0.035)
                    width = r.uniform(0.0018, 0.0044)
                    u, v = cos(a), sin(a)
                    x0, y0 = x + r.uniform(-0.012, 0.012), y + r.uniform(-0.012, 0.012)
                    n = len(b.v)
                    b.v.extend(
                        [
                            (x0 - width * v, y0 + width * u, z0),
                            (x0 + width * v, y0 - width * u, z0),
                            (
                                x0 + tip * 0.32 * u + width * 0.51 * v,
                                y0 + tip * 0.32 * v - width * 0.51 * u,
                                length * 0.68,
                            ),
                            (
                                x0 + tip * 0.32 * u - width * 0.51 * v,
                                y0 + tip * 0.32 * v + width * 0.51 * u,
                                length * 0.69,
                            ),
                            (x0 + tip * u - 0.004, y0 + tip * v, length),
                        ]
                    )
                    b.face([n, n + 1, n + 2, n + 3], tone)
                    b.face([n + 2, n + 4, n + 3], tone)


def strip(kit, left, right, r, z, rng):
    from student_lawn import BASIS, GROUP, local

    n = ceil(radians(right - left) * r)
    span = (right - left) / n
    for i in range(n):
        a = left + (i + 0.5) * span
        scale = rng.uniform(0.87, 1.16)
        kit.instance(
            GROUP,
            f"Bentgrass {rng.randrange(7)}",
            (*local(r, a), z),
            (r * radians(span) * (0.932 if i == 0 or i == n - 1 else 1.0), 0.989, scale),
            -radians(a) + pi * (i % 2),
            basis=BASIS,
        )
