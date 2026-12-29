"""Loose leaflets on the floor of the gallery, following HDU 13.

Small curled surfaces in world space, stationary under the shutter. Positions
are inferred, biased toward the base of the steps and beneath the benches.
"""

from math import cos, pi, sin, tau
from random import Random

from shapely import Point
from vine_bays import BAYS, CANOPY, HIGH, MARK, TIMBER, floor


def drop(b, x, y, z, rng):
    turn = rng.uniform(0, tau)
    dx, dy = cos(turn), sin(turn)
    wide = rng.uniform(0.009, 0.021)
    length = rng.uniform(2.6, 4.3) * wide
    arc = wide * rng.uniform(-0.42, 0.42)
    lip = rng.uniform(0.002, 0.009)
    height = rng.uniform(0.0022, 0.0073)
    base = len(b.v)
    material = MARK + rng.choice(("umber", "ochre leaf", "umber", "olive"))
    for i in range(7):
        t = i / 6
        w = wide * (0.061 + max(0, sin(pi * t)) ** 0.86)
        u = (t - 0.5) * length
        for j in (-1, 0, 1):
            v = w * j + arc * sin(pi * t)
            h = height * (2 * t - 1) ** 2 + lip * (0.5 + 0.32 * j) * abs(j) * sin(
                t * pi
            )
            b.v.append((x + dx * u - dy * v, y + dy * u + dx * v, z + 0.0008 + h))
        if i:
            for k in (0, 1):
                a = base + (i - 1) * 3 + k
                b.face([a, a + 3, a + 4, a + 1], material)


def scatter(kit, site):
    rng = Random(730016)
    with site.mesh(kit, CANOPY, "石阶边 · 少量散叶", smooth_sprays=True) as b:
        for i in range(BAYS):
            for _ in range(rng.randint(5, 14)):
                a = rng.uniform(0.07, 0.93)
                y = rng.uniform(-1.308, 1.308)
                if rng.random() < 0.59:
                    y = rng.choice((-1, 1)) * rng.uniform(0.781, 1.371)
                if i + 1 < BAYS and floor(i + 1) > floor(i):
                    a = min(a + 0.363, rng.uniform(0.845, 0.965))
                x = site.x(i + a)
                if 1.067 < abs(y) and min(a, 1 - a) * site.step < 0.225:
                    continue
                drop(b, x, y, floor(i), rng)
        for region, z, amount in ((site.board, TIMBER, 143), (site.upper, HIGH, 98)):
            core = region.buffer(-0.123)
            x0, y0, x1, y1 = core.bounds
            for _ in range(amount):
                x = rng.uniform(x0, x1)
                y = rng.uniform(y0, y1)
                if core.contains(Point(x, y)):
                    drop(b, x, y, z, rng)
