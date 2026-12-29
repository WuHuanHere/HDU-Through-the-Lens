"""Xinzhi. Build all four sides and the courtyard in the same local side
frames. The east bridge uses transparent panes over three folded trusses.
Louvres close part of the west elevation. Do not mirror the east screen.
"""

from math import hypot
from random import Random

import numpy as np
import xinzhi_plan as P
from shapely import box
from xinzhi_plan import (
    BASIS,
    EAST,
    GROUP,
    HEIGHT,
    LOW,
    NORTH,
    OWNER,
    SOUTH,
    TIERS,
    WEST,
    E,
    N,
    S,
    W,
)

PANEL = "oxideScreen"
EDGES = "zinc"
BACK = "shutter"
PANE = "loggiaGlass"
PERIMETER = [(W, S), (E, S), (E, N), (W, N), (W, S)]
AROUND = [(WEST, SOUTH), (WEST, NORTH), (EAST, NORTH), (EAST, SOUTH), (WEST, SOUTH)]
PITCH = 50
ZROOF = 32.563
FLOORS = (LOW, 14.944, 19.794, 23.148, 27.672, HEIGHT)


def mass(kit, name, **t):
    return kit.mesh(GROUP, "四教 · " + name, host=OWNER, basis=BASIS, **t)


def beam(s, a, c, out, d, m, depth=None):
    # Closed rectangular section spanning a pair of wall coordinates.
    u, z = a
    v, h = c
    length = hypot(v - u, h - z)
    x = (h - z) / length * d * 0.5
    y = (u - v) / length * d * 0.5
    n = len(s.b.v)
    for q in (out - (depth or d) / 2, out + (depth or d) / 2):
        for r, t in ((u + x, z + y), (v + x, h + y), (v - x, h - y), (u - x, z - y)):
            s.b.v.append((*s.point(r, q), t))
    for face in [
        (3, 2, 1, 0),
        (4, 5, 6, 7),
        *((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)),
    ]:
        s.b.face([n + i for i in face], m)


def lattice(s, l, r, z, top, out, n, material, lines=3, profile=0.061, openings=()):
    # The cross-heads sit just proud of a planted black edge.
    dx = (r - l) / n
    h = top - z
    for j in range(n):
        x = l + dx * (j + 0.5)
        if j not in openings:
            s.box(x, out, z, dx - 0.031, 0.026, h, material)
        else:
            vent(s, x, z, dx, h, out, material)
    for x in np.linspace(l, r, n + 1):
        s.box(x, out + 0.018, z - 0.022, profile, 0.116, h + 0.044, EDGES)
        s.box(x, out + 0.082, z, 0.037, 0.019, h, "railgrey")
    for j in range(lines + 1):
        y = z + j * h / lines
        s.box((l + r) / 2, out + 0.013, y - 0.025, r - l + 0.043, 0.127, 0.056, EDGES)


def vent(s, x, z, d, h, out, m):
    lower = z + h * 0.5
    s.box(x, out, z, d - 0.023, 0.027, h * 0.5, m)
    s.box(x, out, z + 0.75 * h, d - 0.024, 0.027, h * 0.25, m)
    # Top-hung sash, handle and stays. Rotate the glass and both stiles.
    for sign in (-1, 1):
        a = x + sign * (d / 2 - 0.054)
        s.b.rod((*s.point(a, out), z + 0.75 * h), (*s.point(a, out + 0.244), lower), 0.025, EDGES, 6)
        s.b.rod(
            (*s.point(a, out - 0.11), lower + 0.027),
            (*s.point(a, out + 0.219), lower + 0.068),
            0.012,
            "alloy",
            5,
        )
    s.box(x, out + 0.24, lower - 0.027, d - 0.077, 0.041, 0.061, "steel")
    s.b.poly(
        [
            (*s.point(a, b), c)
            for a, b, c in [
                (x - d / 2 + 0.047, out + 0.239, lower),
                (x + d / 2 - 0.047, out + 0.239, lower),
                (x + d / 2 - 0.047, out, z + 0.75 * h),
                (x - d / 2 + 0.047, out, z + 0.75 * h),
            ]
        ],
        m,
    )


def truss(s, start, end, z, high, x, depth, qty, colour):
    for j in range(qty):
        x0 = start + (end - start) * j / qty
        x1 = start + (end - start) * (j + 1) / qty
        centre = 0.5 * (x0 + x1)
        beam(s, (x0, z + high), (centre, z), x, depth, colour)
        beam(s, (centre, z), (x1, z + high), x, depth, colour)
        s.box(centre, x, z, 0.162, depth, high, EDGES)


def sheet(s, rng, ind):
    """Three-metre strip below the upper volume: separate glass guard
    and maintenance walk, a diagonal skeleton and an inner screen."""
    start, end = 1.387, s.length - 1.387
    z = TIERS[2] + 0.047
    top = TIERS[3] - 0.057
    l = end - start
    s.box(s.length / 2, -1.108, z - 0.111, s.length - 1.184, 2.13, 0.113, "forestone")
    s.box(s.length / 2, -1.121, top, s.length - 1.544, 2.236, 0.092, "soffit")
    n = round(l / 1.47)
    lattice(
        s, start, end, z, top, -1.632, n, PANE, 4, 0.054, [i for i in range(n) if rng.random() < 0.19]
    )
    # Continuous glazing behind a rail of individual panels.
    for j in range(n):
        x = start + l / n * (j + 0.5)
        s.box(
            x,
            -2.291,
            z,
            l / n - 0.017,
            0.081,
            top - z,
            rng.choice(["greyglass", BACK, BACK, "clearview", "lit"]),
        )
        if rng.random() < 0.22:
            s.box(x, -2.211, top - 1.053, l / n - 0.052, 0.021, 1.053, rng.choice(["blinds", "draped"]))
    truss(s, start, end, z, top - z, -1.917, 0.093, 8, "steel")
    for j in range(2):
        s.box(s.length / 2, -1.866, z + 0.304 + j * 2.717, l, 0.281, 0.112, "steel")
    lattice(s, 0.193, s.length - 0.193, z, z + 1.037, -0.254, n, PANE, 1, 0.027)
    s.box(s.length / 2, -0.254, z + 1.037, s.length - 0.376, 0.103, 0.041, "alloy")
    for end in (0, s.length):
        d = 0.193 if not end else -0.193
        s.b.rod(
            (*s.point(end + d, -0.254), z + 1.056),
            (*s.point(end + d * 0.67, -0.128), z + 1.056),
            0.029,
            "alloy",
            8,
        )


def bridge(s):
    a = 317.154 - S
    c = 341.142 - S
    z, top = 11.168, 14.775
    l = c - a
    s.box((a + c) * 0.5, -0.759, LOW + 0.004, l + 0.129, 1.354, 0.242, PANEL)
    s.box((a + c) * 0.5, -0.806, LOW + 0.245, l + 0.146, 1.423, 0.166, EDGES)
    s.box((a + c) * 0.5, -2.687, z, l + 0.193, 0.109, top - z + 0.111, "slatesash")
    s.box((a + c) * 0.5, -1.871, z, l + 0.102, 1.811, 0.113, "alloy")
    truss(s, a, c, z + 0.018, top - z, -1.892, 0.581, 3, "alloy")
    lattice(s, a, c, z, top, -1.392, 18, PANE, 1)
    for j in range(0, 18, 3):
        for k in (0, 1):
            x = a + (j + k + 0.5) * l / 18
            if not k:
                s.box(x, -1.794, top - 0.815, l / 18 - 0.148, 0.033, 0.855, "blinds")
            s.box(x, -1.378, top - 0.786, l / 18 - 0.083, 0.102, 0.057, "steel")
    s.box((a + c) / 2, -1.283, top - 0.067, l + 0.14, 0.294, 0.121, EDGES)


def outer(s, ind, r):
    l = s.length
    n = PITCH
    dx = (l - 1.396) / n
    edge = (l - dx * (n - 1)) / 2

    def center(j):
        return edge + j * dx

    # Openings differ on each face. The broad east span is NOT a sixth row
    # of undifferentiated bays. The slab edges are interrupted at loggias.
    holes = {
        (1, 0): (308.171 - S, 341.142 - S),
        (1, 4): (308.48 - S, 311.481 - S),
        (0, 3): (-116.517 - W, -108.594 - W),
        (3, 1): (N - 314.646, N - 306.479),
        (3, 4): (N - 343.206, N - 340.320),
    }

    def interval(z, h, x, y, d=1.176, offset=0.0, m=PANEL):
        if y > x:
            s.box((x + y) * 0.5, offset - 0.5 * d, z, y - x, d, h, m)

    for j in (0, 1, 3, 4):
        lo, hi = TIERS[j : j + 2]
        sill = lo + (0.739 if j in (0, 3) else 0.313)
        head = hi - (0.923 if j in (1, 4) else 0.291)
        a, b = holes.get((ind, j), (-1.0, -1.0))
        adj = 0.012 if ind % 2 else -0.014
        ranges = [(0, a), (b, l)] if a >= 0 else [(0, l)]
        for mn, mx in ranges:
            # Side returns stop against the perpendicular skins.
            u = max(mn, 1.175 if not ind % 2 else 0)
            v = min(mx, l - 1.175 if not ind % 2 else l)
            interval(lo + adj * 0.073, sill - lo, u, v, 1.192, adj)
            interval(head, hi - head, u, v, 1.191, adj)
            last = mn
            for k in range(n):
                x = center(k)
                w = 0.858 + 0.054 * (1 if k % 6 == 2 else 0)
                p = x - w / 2
                q = x + w / 2
                if p <= mn + 0.136 or q >= mx - 0.136:
                    continue
                interval(sill - 0.002, head - sill + 0.005, max(u, last), min(p, v), 1.176, adj)
                last = q
                mat = r.choice(["slatesash", "greyglass", "slatesash", BACK, "clearview", BACK, "lit"])
                s.box(x, -1.233, sill - 0.014, w + 0.082, 0.091, head - sill + 0.022, mat)
                # Tiny shadow lines and rain drips below each reveal.
                s.box(x, -0.653, sill - 0.009, w + 0.009, 1.223, 0.039, "oxideEdge")
                s.box(x, -0.172, head - 0.014, w + 0.029, 0.026, 0.024, "oxideEdge")
                for side in (p, q):
                    s.box(side, -1.123, sill, 0.086, 0.133, head - sill, EDGES)
                for h in (0.164, head - sill - 0.533, head - sill - 0.034):
                    s.box(x, -1.112, sill + h, w, 0.085, 0.057, EDGES)
                if k % 4 in (1, 2):
                    s.box(x, -1.071, sill + 0.904, w, 0.066, 0.044, "steel")
                if r.random() < 0.184:
                    s.box(x, -1.159, head - 0.493, w - 0.07, 0.032, 0.406, "blinds")
                if ind == 3 and j and k % 6 != 3:
                    # Closed louvres scattered in short banks on the west.
                    # A single short gap each side reveals the blade depth.
                    s.box(x, -0.181, sill + 0.021, w - 0.083, 0.065, head - sill - 0.037, "oxideEdge")
                    for h in np.arange(sill + 0.109, head - 0.027, 0.173):
                        s.box(x, -0.124, h, w - 0.069, 0.094, 0.118, PANEL)
            interval(sill - 0.002, head - sill + 0.005, max(last, u), v, 1.176, adj)
        if a > 0:
            if ind == 1 and j == 0:
                interval(lo, hi - lo, a, 317.186 - S, 1.156, -0.119)
                bridge(s)
            else:
                interval(lo, 0.097, a, b, 1.737, -0.37, "forestone")
                lattice(
                    s,
                    a,
                    b,
                    lo + 0.085,
                    hi - 0.019,
                    -1.663,
                    max(2, round((b - a) / 1.422)),
                    "clearview",
                    3,
                )
                for t in (a, b):
                    s.box(t, -0.896, lo, 0.117, 1.776, hi - lo, PANEL)
                s.box((a + b) / 2, -0.207, lo + 1.067, b - a, 0.072, 0.057, "steel")
                if j == 4:
                    interval(hi - 0.489, 0.478, a, b, 1.851, -0.763)
                else:
                    interval(lo - 0.14, 0.466, a, b, 1.53, -0.56, "alloy")
    sheet(s, r, ind)


def inside(s, j, r):
    n = round((s.length - 1.185) / 1.954)
    w = (s.length - 1.042) / n
    for f, (z, h) in enumerate(zip(TIERS, TIERS[1:])):
        shelf = z + (0.489 if f != 2 else 0.109)
        top = h - (1.216 if f != 2 else 0.182)
        s.box(s.length / 2, -0.257, z, s.length, 0.535, shelf - z, PANEL)
        s.box(s.length / 2, -0.258, top, s.length, 0.533, h - top, PANEL)
        for x in (0, s.length):
            s.box(x, -0.253, z, 0.831, 0.491, h - z, PANEL)
        for k in range(n):
            x = 0.521 + (k + 0.5) * w
            if j == 0 and s.length - 11.624 < x < s.length - 2.3:
                continue
            s.box(
                x,
                -0.503,
                shelf,
                w,
                0.077,
                top - shelf,
                r.choice([BACK, "slatesash", "lit", "greyglass", "draped"]),
            )
            s.box(
                x - w / 2,
                -0.259,
                shelf,
                0.164 if f == 2 else 0.407,
                0.528,
                top - shelf,
                EDGES if f == 2 else PANEL,
            )
            for d in (0.032, top - shelf - 0.395):
                s.box(x, -0.396, shelf + d, w, 0.072, 0.053, EDGES)
            if f != 2 and k % 5 == 1:
                s.box(x, -0.018, top + 0.34, 0.924, 0.056, 0.344, "steel")
                for d in range(5):
                    s.box(x, 0.029, top + 0.378 + d * 0.066, 0.891, 0.031, 0.026, "railgrey")


def core(kit, t):
    with mass(kit, "双层挑檐和楼板", **t) as b:
        body = P.RING.buffer(-2.403, join_style="mitre")
        b.solid(body, LOW + 0.019, ZROOF - 0.266, "soffit", "roofFelt")
        top = box(W + 0.718, S + 0.718, E - 0.718, N - 0.718).difference(
            P.COURT.buffer(0.321, join_style="mitre")
        )
        b.solid(top, ZROOF - 0.328, ZROOF, "soffit", "roofFelt")
        for i, z in enumerate(TIERS[:5]):
            slab = box(W + 1.127, S + 1.127, E - 1.127, N - 1.127).difference(
                P.COURT.buffer(0.251, join_style="mitre")
            )
            if i == 2:
                slab = box(W + 0.095, S + 0.095, E - 0.095, N - 0.095).difference(
                    P.COURT.buffer(0.251, join_style="mitre")
                )
            b.solid(slab, z - 0.009 if not i else z - 0.232, z + 0.044, "soffit", "oxideEdge")
        # Solid corner returns behind the four bands of glass.
        for x in (W + 1.853, E - 1.853):
            for y in (S + 1.853, N - 1.853):
                b.box(x, y, LOW + 0.022, 1.431, 1.431, ZROOF - LOW - 0.266, "steel")
        # Wrap the recessed corners of the courtyard.
        for p, q in zip(AROUND, AROUND[1:]):
            u = b.frame(p, q)
            u.box(
                u.length / 2, -1.474, LOW + 0.01, u.length + 1.571, 1.535, ZROOF - LOW - 0.162, "soffit"
            )
    for i, (p, q) in enumerate(zip(PERIMETER, PERIMETER[1:])):
        with mass(kit, "南东北西"[i] + "立面 · 陶红格栅与退层") as b:
            outer(b.frame(p, q), i, Random("Xinzhi/skin/%s" % i))
    with mass(kit, "内院 · 回窗与暗井") as b:
        for j, (p, q) in enumerate(zip(AROUND, AROUND[1:])):
            inside(b.frame(p, q), j, Random("Xinzhi/court/%s" % j))


def build(kit, f, t):
    if f.uid == OWNER:
        from xinzhi_roof import roof

        core(kit, t)
        roof(kit)
    elif f.uid == P.BASE:
        from xinzhi_ground import floors
        from xinzhi_stairs import garden

        floors(kit, t)
        garden(kit)
        if kit.info.get("edition", 0) >= 57:
            from heliotrope import populate

            populate(kit)
