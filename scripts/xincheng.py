"""Classroom wings of building 6 and the two low gallery spans."""

from random import Random

import numpy as np
import xincheng_plan as P
from academic_bays import RED, gallery, guard
from academic_parts import FRAME, WHITE, chiller, gutter, window
from faculty_lettering import disk
from mesh import segments
from xincheng_hall import part
from xincheng_plan import LEVELS as L
from xincheng_plan import (
    MN,
    MS,
    MW,
    NORTH,
    NS,
    NW,
    SN,
    SOUTH,
    SPINE,
    STEP,
    SW,
    SX,
    H,
)


def balcony(b, r, x, a, c, low):
    """Painted outer frame with recessed doors, gallery landings and guard rails.
    Only the outside is visible, so no assertion about the stairs within."""
    s = b.frame((x, c), (x, a))
    top = P.TOP if low else H
    floor = L[:5] if low else L[:6]
    mid = 12.116 if low else 10.941
    w = 5.316
    s.box(s.length / 2, 0.031, -0.081, s.length, 0.103, 1.336, "plinth")
    for z in floor[1:]:
        s.box(s.length / 2, 0.064, z - 0.114, s.length, 0.172, 0.196, WHITE)
    s.box(s.length / 2, 0.034, top - 0.33, s.length, 0.237, 0.237, WHITE)
    for i in (-1, 1):
        u = mid + i * (w / 2 - 0.134)
        s.box(u, 1.429, -0.118, 0.281, 2.969, top + 0.371, WHITE)
        s.box(u, 1.433, -0.168, 0.295, 2.977, 0.673, "greycourse")
        s.box(u, 2.891, 0.172, 0.306, 0.092, top + 0.064, FRAME)
    s.box(mid, 1.388, top - 0.112, w + 0.079, 3.133, 0.47, WHITE)
    s.box(mid, 1.398, top + 0.357, w + 0.09, 3.155, 0.046, "alloy")
    s.box(mid, 1.393, top + 0.398, w - 0.119, 2.934, 0.035, "roofFelt")
    for i, z in enumerate(floor):
        s.box(mid, 1.392, z - 0.308, w - 0.128, 2.87, 0.307, WHITE if i else "greycourse")
        s.box(mid, 1.392, z - 0.008, w - 0.139, 2.893, 0.047, "steps")
        if i:
            guard(
                b,
                [s.point(mid - w / 2 + 0.198, 2.742), s.point(mid + w / 2 - 0.198, 2.742)],
                z + 0.046,
                1.101,
                FRAME,
            )
        window(
            s, mid, z + 0.046, 3.366 if not i else 2.435, 2.794, 3, r, door=True, out=0.081, depth=0.211
        )
        s.box(mid, 1.386, z + 3.749, 0.318, 1.221, 0.151, "luminaire")
    if low:
        # Estimate of a 6 on a faculty disk. The source resolves the disk,
        # not the tiny lettering, so it is explicitly tagged in the plan.
        disk(s, 5.241, 18.069, "诚", 6, out=0.168, r=0.69)
        for z, h in segments((*floor, top)):
            window(
                s,
                0.781,
                z + 0.485,
                1.288,
                h - z - 0.719,
                1,
                r,
                glass="slatesash",
                head=0.472,
                out=0.121,
            )
    gutter(s, s.length - 0.263, top - 0.137, depth=0.161)


def exterior(b, r, x, a, y, n, levels=L, plant=False, reverse=False):
    s = b.frame(*(((a, y), (x, y)) if reverse else ((x, y), (a, y))))
    landing = b.kit.info.get("edition", 0) >= 60 and y == MN and a == SPINE and reverse
    # Keep a full opaque return beside the upper door. The adjacent
    # classroom sill and downpipe previously intruded onto that landing.
    start = 2.32 if landing else 0.17
    gallery(s, levels, r, n, start=start, plant=plant, ribbon=False)
    for j in range(1, len(levels) - 1):
        s.box(s.length / 2, 0.062, levels[j] - 0.108, s.length, 0.187, 0.174, WHITE)
    for k in (2.199 if landing else 0.442, s.length - 0.447):
        gutter(s, k, levels[-1] - 0.21, depth=0.422)
    return s


def north(kit, r, t):
    with kit.mesh(P.GROUP, "信诚楼 · 北翼西段与白框阳台", host=P.OWNER, basis=P.BASIS, **t) as b:
        b.solid(P.WEST, -0.23, P.TOP, RED, "roofFelt")
        lower = (*L[:5], P.TOP)
        exterior(b, r, NW, STEP, NORTH, 6, lower, True, True)
        exterior(b, r, NW, -127.027, NS, 7, lower, True)
        balcony(b, r, NW, NS, NORTH, True)
        # A roof transition is visible over the shallow western parapet.
        s = b.frame((STEP, NORTH), (STEP, NS))
        s.box(s.length * 0.5, 0.037, H - 0.896, s.length, 0.188, 0.245, WHITE)
        u = s.length / 2
        window(s, u, P.TOP + 0.084, 2.073, 2.633, 3, r, door=True)
        s.box(u, 0.171, P.TOP + 2.704, 3.226, 0.652, 0.258, WHITE)
        for dx in (-1.41, 1.41):
            s.box(u + dx, 0.163, P.TOP, 0.359, 0.445, 2.866, WHITE)
    with part(kit, "北院 · 高段、端墙与外廊") as b:
        b.solid(P.NORTH_WING, -0.173, H, RED, "roofFelt")
        exterior(b, r, STEP, -128.721, NORTH, 1, plant=True, reverse=True)
        exterior(b, r, -128.721, P.NE, P.NN, 9, plant=True, reverse=True)
        exterior(b, r, -120.746, SPINE, NS, 7, plant=True)
        s = b.frame((P.NE, NS), (P.NE, P.NN))
        gallery(s, L, r, 3, plant=True)
        for z in L[1:-1]:
            b.box(-128.697, (NORTH + P.NN) / 2, z - 0.136, 0.182, NORTH - P.NN, 0.266, WHITE)
        # Narrow strip over the fifth-floor return.
        s = b.frame((STEP, NS), (-126.884, NS))
        window(s, 3.263, P.TOP + 0.909, 3.081, 2.529, 3, r)
        for k in range(3):
            window(s, 7.014, P.TOP + 1.263 + k * 0.587, 0.257, 0.509, 1, r, head=0)


def middle(kit, r):
    with part(kit, "中翼 · 三开间、屋面出入口和后墙") as b:
        b.solid(P.MIDDLE, -0.17, H, RED, "roofFelt")
        # Narrow raised band at the west end and tall windows over the drum.
        b.box(MW + 0.147, P.CY, 13.438, 0.437, MN - MS, H - 13.438, WHITE)
        s = b.frame((MW, MN), (MW, MS))
        for j, (z, h) in enumerate(segments(L[3:])):
            pitch = s.length / 3
            for i in range(3):
                u = (i + 0.5) * pitch
                bottom = z + 0.968 if j else 13.327
                if not j and i == 1:
                    window(s, u, P.FRONT - 0.354, 3.617, 2.817, 4, r, door=True, out=0.198, depth=0.427)
                else:
                    window(
                        s,
                        u,
                        bottom,
                        pitch - 1.058,
                        h - bottom - 0.564,
                        6,
                        r,
                        out=0.201,
                        depth=0.421,
                        head=0.581,
                        glass="slatesash" if j == 2 else None,
                    )
                    if j < 2 and i != 1:
                        chiller(s, u + 0.706, bottom - 0.592, j + i, out=0.419, scale=0.832)
                s.box(u, 0.245, h - 0.078, pitch, 0.602, 0.227, WHITE)
                if j == 2:
                    guard(
                        b,
                        [s.point(u - pitch * 0.4, 0.421), s.point(u + pitch * 0.4, 0.421)],
                        bottom,
                        0.69,
                    )
        for i in range(4):
            u = 0.266 + (s.length - 0.532) * i / 3
            s.box(u, 0.077, 12.896, 0.623, 0.878, H - 12.899, WHITE)
        for i, (y, rev) in enumerate(((MN, True), (MS, False))):
            exterior(b, r, MW, -140.412, y, 2, plant=True, reverse=rev)
            exterior(b, r, -120.193, SPINE, y, 7, plant=i == 1, reverse=rev)
            s = b.frame(*(((-126.705, y), (-140.412, y)) if rev else ((-140.412, y), (-126.705, y))))
            mid = s.length / 2
            s.box(mid, 0.063, 0.047, s.length, 0.247, H - 0.094, RED)
            for j, (z, h) in enumerate(segments(L)):
                s.box(mid, 0.17, z - 0.092, s.length, 0.169, 0.172, WHITE)
                for u in (1.774, 7.723, 10.978):
                    window(s, u, z + 1.349, 1.534, 1.588, 2, r, out=0.212, depth=0.348, head=0.411)
            for u in (0.049, s.length - 0.123):
                gutter(s, u, H, depth=0.393)


def south(kit, r):
    with part(kit, "南翼 · 院墙、南向空调位与端部") as b:
        b.solid(P.SOUTH_WING, -0.193, H, RED, "roofFelt")
        exterior(b, r, SW, SX, SOUTH, 6, plant=True)
        exterior(b, r, SW, -126.776, SN, 6, plant=True, reverse=True)
        exterior(b, r, -120.536, SPINE, SN, 7, plant=True, reverse=True)
        exterior(b, r, SX, -72.925, P.SY, 8, plant=True)
        balcony(b, r, SW, SOUTH, SN, False)
        s = b.frame((SX, SOUTH), (SX, P.SY))
        for z, h in segments(L):
            window(s, 3.448, z + 0.898, 3.2, 2.361, 3, r)
            s.box(s.length / 2, 0.026, z - 0.091, s.length, 0.217, 0.162, WHITE)
        s = b.frame((P.SE, P.SY), (P.SE, SN))
        gallery(s, L, r, 2)
        for j in range(4):
            gutter(s, 0.417 + j * 3.961, H)


def bridge(kit, f, t):
    north = f.uid == P.LINKS[1]
    tag = "北院" if north else "南院"
    x, y, a, c = f.g.bounds
    z = L[1]
    mid = (x + a) / 2
    with kit.mesh(P.GROUP, "信诚楼 · " + tag + "架空连桥", host=P.OWNER, basis=P.BASIS, **t) as b:
        b.solid(f.g, z - 0.36, z, "soffit", "steps")
        for u in (x + 0.443, a - 0.443):
            for v in np.linspace(y + 1.727, c - 1.727, 7):
                if abs(v - (469.22 if north else 419.34)) < 4.346:
                    continue
                b.box(u, v, -0.171, 0.327, 0.451, z - 0.066, WHITE)
                b.box(u, v, -0.074, 0.408, 0.541, 0.754, "plinth")
                b.box(u, v, z - 0.57, 0.712, 0.862, 0.322, WHITE)
            b.box(u, (c + y) / 2, z - 0.572, 0.415, c - y, 0.235, WHITE)
        for u in (x + 0.117, a - 0.117):
            b.box(u, (c + y) / 2, z - 0.313, 0.28, c - y, 0.866, WHITE)
            b.box(u, (c + y) / 2, z + 0.549, 0.292, c - y, 0.056, "alloy")
            guard(b, [(u, y), (u, c)], z + 0.604, 0.63)
        for v in np.linspace(y + 1.721, c - 1.714, 7):
            b.box(mid, v, z - 0.376, a - x - 0.551, 0.046, 0.361, "greycourse")
        for v in (y + 0.256, c - 0.256):
            wall = b.frame(*(((x, y), (a, y)) if v < c - 1.0 else ((a, c), (x, c))))
            # Entry at the far wall viewed from the deck.
            wall = b.frame(wall.point(wall.length, 0), wall.point(0, 0))
            window(
                wall,
                wall.length * 0.5,
                z + 0.026,
                4.437,
                3.12,
                5,
                Random(round(v)),
                out=0.183,
                depth=0.34,
                door=True,
            )
        for v in np.linspace(y + 1.169, c - 1.177, 5):
            b.box(mid, v, z - 0.421, 0.321, 1.241, 0.067, "luminaire")


def build(kit, f, t):
    if f.uid in P.LINKS:
        return bridge(kit, f, t)
    from xincheng_east import arcade
    from xincheng_hall import assembly
    from xincheng_roof import roofs

    r = Random(502268387)
    north(kit, r, t)
    middle(kit, r)
    south(kit, r)
    assembly(kit)
    arcade(kit, r)
    roofs(kit)
