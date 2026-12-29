"""A forked street tree at the timber crossing in view E.

The visible fork and brace pattern constrain its silhouette. Its exact position
along the arcade, root system, branching above the photograph and foliage are
artistic estimates. All replica shoots share real two-sided leaf geometry.
"""

from math import cos, pi, sin, tau
from random import Random

from leafwork import blade
from vine_bays import BASE, EVIDENCE, FIELD, MARK, WOOD
from vine_canopy import axis_tube

STEM = "Forked · E"
SPRAY = "Windward · "
CORTEX = "kamBark"


def sprays(kit):
    for variant in range(3):
        r = Random(730108 + variant)
        with kit.mesh("MASTER", SPRAY + str(variant), smooth_sprays=True) as b:
            # Each spray attaches to a real twig at its origin. The upper
            # leaves turn up to the sun, the outside ones curl down.
            for i in range(12):
                yaw = 2.39996 * i + r.uniform(-0.22, 0.19)
                out = r.uniform(0.431, 0.899)
                rise = r.uniform(-0.309, 0.719)
                prev = (0.0, 0.0, 0.0)
                hue = r.choice(("shade", "glossLeaf", "leaf", "olive"))
                for j in range(1, 7):
                    t = j / 6
                    a = yaw + 0.115 * sin(6 * t + i)
                    p = (
                        out * t * cos(a),
                        out * t * sin(a),
                        rise * t + 0.113 * sin(pi * t),
                    )
                    b.rod(prev, p, 0.011 - 0.0077 * t, "bark", 5, 0.0091 - 0.0067 * t)
                    prev = p
                    for sign in (-1, 1):
                        beta = a + sign * r.uniform(0.536, 1.421)
                        length = r.uniform(0.13, 0.371)
                        h = r.uniform(-0.15, 0.271)
                        tip = (
                            p[0] + length * cos(beta),
                            p[1] + length * sin(beta),
                            p[2] + h,
                        )
                        b.rod(p, tip, 0.0036, "bark", 4, 0.0013)
                        for k in range(6):
                            q = tuple(
                                u + (v - u) * (0.17 + k * 0.16)
                                for u, v in zip(p, tip, strict=True)
                            )
                            size = r.uniform(0.11, 0.214)
                            tone = r.choice(
                                [
                                    hue,
                                    "glossMid",
                                    "spring" if rise > 0.237 else "olive",
                                    "leaf",
                                ]
                            )
                            blade(
                                b,
                                q,
                                beta + (-1) ** k * r.uniform(0.619, 1.48),
                                size,
                                size * r.uniform(0.216, 0.371),
                                r.uniform(-0.103, 0.073),
                                r.uniform(-1.09, 1.173),
                                size * 0.137,
                                tone,
                                False,
                            )


def leader(sign, t):
    d = sign * (0.067 + 1.29 * t - 0.17 * t * t)
    return (
        d * 0.786 + 0.058 * sin(t * 3),
        d * 0.619 + 0.104 * sin(t * 5.31),
        1.296
        + t * 5.071
        + 2.23 * max(0, (t - 0.297) / 0.703) ** 1.48
        + 1.945 * max(0, (t - 0.14) / 0.86) ** 1.2,
    )


def frame(kit, site, x, y):
    """Single large waist that divides fairly low into two independent leaders."""
    sprays(kit)
    r = Random(73617)
    with kit.mesh("MASTER", STEM, smooth_sprays=True) as b:
        line = [
            (
                -0.015 + 0.037 * sin(t * 4.123),
                0.014 + 0.043 * sin(5.705 * t),
                -0.052 + 1.615 * t,
            )
            for t in (j / 32 for j in range(33))
        ]
        widths = [
            0.222 + 0.14 * (1 - j / 32) ** 8 + 0.03 * max(0, j / 32 - 0.68)
            for j in range(len(line))
        ]
        axis_tube(b, line, widths, CORTEX, 38)
        for j in range(10):
            a = j * tau / 10 + r.uniform(-0.209, 0.226)
            d = r.uniform(0.436, 0.651)
            axis_tube(
                b,
                [
                    (0.147 * cos(a), 0.147 * sin(a), 0.47),
                    (0.236 * cos(a), 0.236 * sin(a), 0.132),
                    (0.316 * cos(a), 0.316 * sin(a), 0.064),
                    (d * cos(a), d * sin(a), -0.043),
                ],
                [0.084, 0.114, 0.082, 0.021],
                CORTEX,
                10,
            )
        for sign in (-1, 1):
            ts = [j / 43 for j in range(44)]
            axis_tube(
                b,
                [leader(sign, t) for t in ts],
                [0.175 - 0.114 * t**0.827 for t in ts],
                CORTEX,
                24,
            )
            for j in range(15):
                t = 0.196 + (j + r.random() * 0.78) / 19
                if j >= 3:
                    t += 0.105 * (1 - t)
                start = leader(sign, t)
                a = 2.39996 * j + sign * 0.583 + r.uniform(-0.47, 0.47)
                if j < 3:
                    end = (
                        start[0] + 0.211 * cos(a),
                        start[1] + 0.211 * sin(a),
                        start[2] + 0.132,
                    )
                    b.rod(start, end, 0.083, CORTEX, 9, 0.054)
                    continue
                radius = (1.1 + sin(2.91 * t) * 1.79) * r.uniform(0.605, 1.054)
                rise = r.uniform(1.062, 3.565)
                span = []
                for k in range(14):
                    u = k / 13
                    phi = a + sin(u * 4.145) * 0.147
                    d = radius * (0.39 * u + 0.61 * u * u)
                    span.append(
                        (
                            start[0] + d * cos(phi) + sign * u * t * 0.715,
                            start[1] + d * sin(phi) + sign * u * t * 0.444,
                            start[2] + rise * u + 0.416 * sin(u * 3.193),
                        )
                    )
                axis_tube(
                    b,
                    span,
                    [0.084 - 0.069 * (k / 13) ** 0.74 for k in range(14)],
                    CORTEX,
                    9,
                )
                for k in (6, 8, 10, 12, 13):
                    node = span[k]
                    direction = a + (-1) ** (k // 2) * r.uniform(0.597, 1.545)
                    d = r.uniform(0.444, 1.004)
                    end = (
                        node[0] + d * cos(direction),
                        node[1] + d * sin(direction),
                        node[2] + r.uniform(0.13, 0.827),
                    )
                    b.rod(node, end, 0.026, CORTEX, 6, 0.009)
                    point = (*site.world(x + end[0], y + end[1]), end[2])
                    scale = 0.74 + 0.26 * min(1, (t - 0.413) / 0.354)
                    kit.instance(
                        FIELD,
                        SPRAY + str(r.randrange(3)),
                        point,
                        [
                            scale * r.uniform(0.91, 1.314),
                            scale * r.uniform(0.872, 1.168),
                            scale * r.uniform(0.754, 1.138),
                        ],
                        r.uniform(0, tau),
                        basis=EVIDENCE,
                    )
    pos = site.world(x, y)
    kit.instance(FIELD, STEM, (*pos, 0), 1, site.angle, lime_base=True, basis=EVIDENCE)
    with site.mesh(kit, FIELD, "南侧 · 分杈与绑扎", smooth_sprays=True) as b:
        # Section rings and two lashings on each leader. Each spar enters
        # its lashing at the actual stem; no hovering bands between limbs.
        for sign in (-1, 1):
            t = 0.289 if sign == 1 else 0.267
            u, v, w = leader(sign, t)
            for k in range(4):
                b.ring(
                    x + u, y + v, w - 0.074 + k * 0.034, 0.154, 0.019, 0.03, BASE, n=32
                )
        for sign, a in [(1, 0.355), (-1, 2.732), (1, 4.4)]:
            t = 0.289 if sign == 1 else 0.267
            u, v, w = leader(sign, t)
            lo = (x + 1.719 * cos(a), y + 1.719 * sin(a), -0.016)
            hi = (x + u + 0.073 * cos(a), y + v + 0.073 * sin(a), w + 0.065)
            b.rod(lo, hi, 0.041, MARK + "reed", 11, 0.026)

            def at(q, lo=lo, hi=hi):
                return tuple(a + q * (b - a) for a, b in zip(lo, hi, strict=True))

            for j in range(12):
                l = (j + 0.423) / 12
                b.rod(at(l), at(l + 0.005), 0.044 - 0.013 * l, WOOD, 11)
            for l in (0.91, 0.93, 0.946):
                b.rod(at(l), at(l + 0.014), 0.041, BASE, 11)
    return pos
