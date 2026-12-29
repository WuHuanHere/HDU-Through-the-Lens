"""Twining and branching growth model for the Wenyi passage. Metres, inferred."""

from math import cos, pi, sin, tau
from random import Random

from leafwork import blade


def post_vine(b, side, u, sign, bay):
    """Taper the parent and the younger runners. Follow the square pier, then split at its head."""
    rng = Random(f"climber/{side.p}/{bay}/{sign}")
    if rng.random() < 0.23:
        return
    phi0 = rng.uniform(-pi, pi)
    sweep = rng.choice((-1, 1)) * rng.uniform(1.52, 5.6)
    for strand in range(rng.choice((1, 2, 2, 3))):
        radius = rng.uniform(0.011, 0.024) if strand else rng.uniform(0.024, 0.041)
        phase = phi0 + strand * rng.uniform(0.14, 0.89)
        end = rng.uniform(3.27, 3.54)
        wobble = rng.random() * tau
        last = None
        old_radius = radius
        for i in range(54):
            t = i / 53
            z = 0.19 + (end - 0.19) * t
            theta = (
                phase
                + sweep * t
                + 0.21 * sin(10 * t + wobble)
                + 0.089 * sin(18 * t + phase)
                + strand * 0.31 * sin(t * 5)
            )
            # Radial clearance at the stone plinth differs from the painted upper pier.
            r = (0.211 + 0.074 * max(0, min(1, (0.97 - z) * 5))) / max(abs(cos(theta)), abs(sin(theta)))
            r += 0.019 * sin(12 * t + phase) + 0.013 * sin(26 * t + strand)
            x = u + r * cos(theta) + max(0, t - 0.855) ** 2 * 24 * cos(phase)
            y = sign * (1.73 + r * sin(theta) - max(0, t - 0.897) * 3.85)
            pt = (*side.point(x, y), z)
            rr = radius * (1.0 - 0.72 * t**1.6)
            if last is not None:
                b.rod(last, pt, old_radius, "bark", 9, rr)
            last, old_radius = pt, rr
            if i < 17 or rng.random() > 0.12:
                continue
            bearing = side.a + theta * -sign
            twig = pt
            for k in range(rng.randrange(3, 8)):
                a = bearing + 0.28 * sin(k * 0.547)
                nxt = (twig[0] + 0.052 * cos(a), twig[1] + 0.052 * sin(a), twig[2] + 0.047 - 0.006 * k)
                b.rod(twig, nxt, 0.004, "bark", 6, 0.002)
                twig = nxt
                length = rng.uniform(0.082, 0.127)
                blade(
                    b,
                    nxt,
                    a + (0.88 if k % 2 else -0.88),
                    length,
                    length * 0.227,
                    rng.uniform(-0.041, 0.039),
                    rng.uniform(-0.75, 0.75),
                    0.012,
                    rng.choice(["leaf", "shade", "spring"]),
                    False,
                )


def transverse_beam(b, side, u):
    # The white angular soffit seen in HDU 13. Keep the ridge visibly thicker than the battens.
    for sign in (-1, 1):
        ring = [(0, 3.761), (1.94, 2.932), (1.94, 3.205), (0, 4.042)]
        a = [(*side.point(u - 0.148, v * sign), z) for v, z in ring]
        c = [(*side.point(u + 0.148, v * sign), z) for v, z in ring]
        if sign > 0:
            a, c = c, a
        b.poly(a, "cream")
        b.poly(c[::-1], "cream")
        for j in range(3):
            b.poly([a[j + 1], a[j], c[j], c[j + 1]], "cream")


def training_canes(b, side, length, seed):
    """Waterfall growth across the lattice, long thin secondary shoots and dangling tips."""
    rng = Random(seed)
    for sign in (-1, 1):
        for lane in range(5):
            phase = rng.uniform(0, tau)
            d = 0.25 + 0.346 * lane
            count = round(length / 0.13)
            pts = []
            for k in range(count + 1):
                x = k * length / count
                y = d + 0.16 * sin(x * 1.18 + phase) + 0.053 * sin(2.59 * x + phase)
                pts.append((*side.point(x, y * sign), 3.97 - y * 0.445 + 0.065 * sin(x * 1.97 + phase)))
            b.wire(pts, rng.uniform(0.009, 0.018), "bark", 6)
            if lane not in (3, 4):
                continue
            for i in range(round(length / 1.83)):
                x = rng.uniform(0.31, length - 0.31)
                top = 3.92 - d * 0.442
                size = rng.uniform(0.26, 0.92)
                phase = rng.uniform(0, tau)
                last = (*side.point(x, d * sign), top)
                for j in range(1, 17):
                    t = j / 16
                    v = d + sin(3 * t) * 0.119 + 0.067 * sin(12 * t + phase)
                    p = (
                        *side.point(x + 0.164 * sin(4.1 * t + phase) + 0.026 * sin(22 * t), sign * v),
                        top - size * t,
                    )
                    b.rod(last, p, 0.005 * (1 - 0.66 * t), "bark", 5, 0.0046 * (1 - 0.66 * t))
                    last = p
                    if rng.random() < 0.57:
                        w = rng.uniform(0.071, 0.121)
                        blade(
                            b,
                            p,
                            j * 2.39 + phase,
                            w,
                            0.24 * w,
                            -0.037,
                            rng.uniform(-0.84, 0.91),
                            0.008,
                            rng.choice(["shade", "leaf", "spring"]),
                            False,
                        )
