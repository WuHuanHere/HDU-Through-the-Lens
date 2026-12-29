"""Optional flowering of the stepped garden visible in the HDU 00 picture.

The camera estimate uses the wall, not the flowers, as landmarks. The
positions, varieties and bloom heights below are an interpretation. No
sign boards from temporary festivals are baked into the campus.
"""

from math import cos, sin, tau
from random import Random

import numpy as np
from xinzhi_plan import DECK, PLINTH
from xinzhi_stairs import side

BLOOMS = "55b · 四教 | 向日葵"
HEDGE = "55a · 四教 | 低花带"


def leaf(b, p, r, angle, size, colour):
    # Folded cordate blade with a bowed midrib and uneven, scalloped tips.
    t = np.array([cos(angle), sin(angle), 0])
    v = np.array([-t[1], t[0], 0])
    up = np.array([0, 0, 1])
    arch = r.uniform(0.115, 0.28)
    roll = r.uniform(-0.35, 0.35)
    revised = b.kit.info.get("edition", 0) >= 59
    width = r.uniform(0.41, 0.54) if revised else r.uniform(0.34, 0.46)
    dip = r.uniform(0.025, 0.36)
    k = len(b.v)
    b.v.append(p)
    for u, spread in ((0.086, 0.71), (0.309, 1.0), (0.49, 0.85), (0.702, 0.47), (0.808, 0.321)):
        for j in (-1, 0, 1):
            w = width * j * spread
            d = u - (0.153 if u < 0.1 else r.uniform(0, 0.026)) * abs(j)
            h = sin(u * tau / 2) * arch + roll * w - dip * u**2 - abs(w) * r.uniform(0.12, 0.365)
            b.v.append(p + (d * t + w * v + h * up) * size)
    b.v.append(p + (t - dip * up) * size)
    for f in topology():
        b.face([i + k for i in f], colour)


def topology():
    yield 0, 1, 2
    yield 0, 2, 3
    for j in range(1, 13, 3):
        yield j, j + 3, j + 4, j + 1
        yield j + 1, j + 4, j + 5, j + 2
    yield 13, 16, 14
    yield 14, 16, 15


def head(b, q, r, size, tilt, bud):
    n = np.array([cos(tilt), 0, sin(tilt)])
    v = np.array([-n[2], 0, n[0]])
    u = np.array([0, 1, 0])

    def disc(a, h):
        return q + n * (h * size) + a * size

    b.rod(q - n * size * 0.011, disc(0, 0.018), size * 0.019, "hairyStem", 18, 0.045 * size)
    b.rod(disc(0, 0.017), disc(0, 0.029), size * 0.045, "pollen", 24, 0.039 * size)
    b.rod(disc(0, 0.0285), disc(0, 0.034), size * 0.039, "diskFloret", 24, 0.027 * size)
    b.rod(disc(0, 0.034), disc(0, 0.035), size * 0.027, "seedHeart", 24, 0.016 * size)
    revised = b.kit.info.get("edition", 0) >= 59
    if revised:
        from summer_heads import florets

        florets(b, disc, u, v, n, size, r, bud)
    for ring, count in enumerate((12, 15 if bud else 21, 0 if bud else 13)):
        for j in range(count):
            a = tau * (j + r.uniform(-0.149, 0.149)) / count + ring * 0.17
            ray = cos(a) * u + sin(a) * v
            tan = cos(a) * v - sin(a) * u
            length = r.uniform(0.064, 0.091) if ring else r.uniform(0.051, 0.076)
            lift = r.uniform(-0.015, 0.03) if ring else r.uniform(-0.02, 0.003)
            if revised and ring:
                lift = r.uniform(-0.026, 0.018) if ring == 1 else r.uniform(-0.011, 0.037)
                length *= r.uniform(0.855, 1.031)
            if bud and ring:
                length *= 0.62
                lift += 0.018
            h = ring * 0.005 + 0.007
            tone = (
                "hairyStem"
                if not ring
                else r.choice(
                    ("rayGold", "rayGold", "rayYellow") if ring == 1 else ("rayYellow", "rayAmber")
                )
            )
            w = r.uniform(0.006, 0.010) if ring else 0.011
            if revised and ring:
                w *= 1.48
            i = len(b.v)
            b.v.append(disc(0.026 * ray, h))
            for d, s, t in ((0.32, 0.853, -0.002), (0.69, 1, -0.003), (0.915, 0.52, -0.0012)):
                ax = 0.026 + d * length
                for k in (-1, 0, 1):
                    b.v.append(
                        disc(
                            ax * ray + tan * (s * w * k + sin(d * 2.42) * 0.003),
                            h
                            + lift * d**1.55
                            + t * (1 - abs(k))
                            + 0.007 * d
                            + (0.009 * sin(d * 3.14159) if revised else 0),
                        )
                    )
            b.v.append(disc((length + 0.026) * ray + tan * r.uniform(-0.002, 0.008), h + 0.008 + lift))
            for face in (
                (0, 1, 2),
                (0, 2, 3),
                (1, 4, 5, 2),
                (2, 5, 6, 3),
                (4, 7, 8, 5),
                (5, 8, 9, 6),
                (7, 10, 8),
                (8, 10, 9),
            ):
                b.face([j + i for j in face], tone)


def master(kit, variant):
    r = Random(617438 + variant)
    name = f"Helianthus {variant + 1:02d}"
    # Some stalks are still in leaf. The front of each capitulum is +X.
    juvenile = variant in (0, 1, 2)
    size = r.uniform(0.698, 1)
    height = r.uniform(0.459, 0.616) if juvenile else r.uniform(0.72, 1.146)
    revised = kit.info.get("edition", 0) >= 59
    if revised:
        size = r.uniform(0.851, 1.213)
        height = r.uniform(0.381, 0.58) if juvenile else r.uniform(0.871, 1.239)
    lean = r.uniform(-0.166, 0.107)
    with kit.mesh("MASTER", name, smooth_sprays=True) as b:

        def stem(t):
            return np.array([lean * t * t + 0.113 * t**6, 0.04 * sin(4 * t), height * t - 0.047 * t**7])

        for j in range(9):
            a, d = j / 9, (j + 1) / 9
            b.rod(stem(a), stem(d), 0.011 - 0.006 * a, "hairyStem", 7, 0.011 - 0.006 * d)
            for k in range(2 if j < 5 else 1):
                t = a + r.uniform(0.01, 0.103)
                if revised:
                    t *= 0.974 if juvenile else 0.651
                p = stem(t)
                angle = 2.4 * j + tau * 0.5 * k + r.uniform(-0.367, 0.367)
                scale = (1 - 0.53 * t) * r.uniform(0.78, 1.21)
                q = p + np.array([0.084 * cos(angle), 0.084 * sin(angle), 0.057]) * scale
                b.rod(p, q, 0.0037 * scale, "hairyStem", 5, 0.0023 * scale)
                tone = r.choice(
                    ("shade", "leaf", "spring") if t < 0.58 else ("leaf", "spring", "spring", "sunleaf")
                )
                length = 0.242 if revised else 0.213
                leaf(b, q, r, angle, length * scale, tone)
        if not juvenile:
            head(b, stem(1), r, size, r.uniform(-0.35, 0.736), variant in (3, 4))
    return name


def populate(kit):
    if kit.info.get("edition", 0) >= 59:
        from summer_heads import flowers

        return flowers(kit)
    r = Random(743110)
    forms = [master(kit, i) for i in range(12)]
    count = 0
    for index in (0, 1):
        for j in range(7):
            z = PLINTH + (DECK - PLINTH) * (j + 0.452) / 7
            for row in range(3):
                _, a, c = side(index, j / 7 + 0.018 + 0.023 * row)
                y = a + 0.711 + r.uniform(0, 0.31)
                while y < c - 0.719:
                    t = j / 7 + 0.018 + 0.023 * row + r.uniform(-0.004, 0.004)
                    x, lo, hi = side(index, t)
                    if y > lo + 0.494 and y < hi - 0.549:
                        h = r.uniform(0.797, 1.119)
                        v = r.randrange(12) if row == 1 or r.random() < 0.448 else r.randrange(4)
                        kit.instance(
                            BLOOMS,
                            forms[v],
                            (x, y, z - 0.023),
                            (0.927, 0.928, h),
                            r.uniform(-1.314, 0.81),
                            xinzhi="optional",
                            bed=index,
                            terrace=j,
                        )
                        count += 1
                    y += r.uniform(0.313, 0.435)
    kit.info["flower_beds"] = dict(default=HEDGE, bloom=BLOOMS, stalks=count, forms=len(forms))
