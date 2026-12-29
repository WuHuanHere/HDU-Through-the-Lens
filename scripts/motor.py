"""Original, unbranded passenger cars. No plates, badge designs or external meshes.
Units in metres. Facing -Y. Indexed curved patches share longitudinal boundaries.
The tyre, lip, liner and body are separate concentric profiles at each wheel.
"""

from bisect import bisect_left
from functools import lru_cache
from math import cos, exp, pi, sin, sqrt, tau

import numpy as np

TYRE = "radial"
BRIGHT = "rimMetal"
TRIM = "windowGasket"
GLASS = "triplex"
DARK = "underpan"
METAL = "shellSilver"
LENS = "reflector"
STOP = "rearLens"
FRONT = -2.063
REAR = 2.089
RADIUS = 0.321
AXLES = (-1.355, 1.338)
LIP = 0.389


def lerp(a, b, p):
    return a + (b - a) * p


def profile(points, t):
    i = bisect_left([p[0] for p in points], t)
    if i <= 0:
        return points[0][1]
    if i >= len(points):
        return points[-1][1]
    a, b = points[i - 1]
    x, y = points[i]
    return lerp(b, y, (t - a) / (x - a))


def grad(lo, hi, n):
    return [float(t) for t in np.linspace(lo, hi, n + 1)]


def shell(b, rows, m, reverse=False, loop=False):
    prev = None
    for j, row in enumerate(rows):
        start = len(b.v)
        b.v.extend(row)
        if prev is not None:
            assert start - prev == len(row)
            for i in range(0 if loop else 1, len(row)):
                a = (i - 1) % len(row)
                face = [prev + a, prev + i, start + i, start + a]
                b.face(face[::-1] if reverse else face, m(j - 1, i) if callable(m) else m)
        prev = start


def wire(b, pts, r, paint, n=8):
    # Rotation-minimising rings avoid the dark beads left by capped cylinders.
    pts = np.asarray(pts, float)
    frames = np.gradient(pts, axis=0)
    frames /= np.linalg.norm(frames, axis=1)[:, None]
    u = np.eye(3)[np.argmin(abs(frames[0]))]
    rings = []
    for p, t in zip(pts, frames):
        u = u - t * (t @ u)
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        rings.append([p + r * (cos(a * tau / n) * u + sin(a * tau / n) * v) for a in range(n)])
    shell(b, rings, paint, loop=True)


def wheel(b, side, axle, van, style):
    """Lathed shoulder, recessed hub, rotating spokes, brake rotor, caliper and tread."""
    s = side
    y = axle
    z = RADIUS

    def xyz(d, r, a):
        return s * d, y + r * cos(a), z + r * sin(a)

    def turn(rows, mat, N=44):
        geom = [[xyz(d, r, i * tau / N) for i in range(N)] for d, r in rows]
        shell(b, geom, mat, s < 0, True)

    def disc(start, end, r, mat, n=28):
        b.rod((s * start, y, z), (s * end, y, z), r, mat, n)

    profile = [
        (0.636, 0.203),
        (0.632, 0.246),
        (0.635, 0.277),
        (0.641, 0.293),
        (0.649, 0.308),
        (0.661, 0.317),
        (0.673, 0.321),
    ]
    for cx in [0.695, 0.747, 0.802]:
        profile.extend(
            [
                (cx - 0.011, 0.321),
                (cx - 0.006, 0.32),
                (cx - 0.004, 0.314),
                (cx + 0.004, 0.314),
                (cx + 0.006, 0.32),
                (cx + 0.011, 0.321),
            ]
        )
    profile.extend(
        [
            (0.832, 0.321),
            (0.842, 0.319),
            (0.851, 0.314),
            (0.863, 0.302),
            (0.871, 0.284),
            (0.875, 0.272),
            (0.877, 0.259),
            (0.876, 0.241),
            (0.874, 0.223),
            (0.872, 0.216),
            (0.869, 0.207),
            (0.862, 0.202),
            (0.636, 0.203),
        ]
    )
    turn(profile, TYRE)
    turn([(0.875, 0.269), (0.877, 0.267), (0.877, 0.265), (0.875, 0.263)], "sidewall")
    turn([(0.874, 0.239), (0.877, 0.237), (0.877, 0.236), (0.874, 0.234)], TYRE)
    turn(
        [
            (0.813, 0.197),
            (0.871, 0.196),
            (0.882, 0.202),
            (0.883, 0.209),
            (0.881, 0.214),
            (0.876, 0.215),
            (0.865, 0.214),
            (0.845, 0.21),
        ],
        METAL,
    )
    turn([(0.66, 0.201), (0.673, 0.188), (0.839, 0.186), (0.854, 0.193), (0.873, 0.196)], DARK)
    disc(0.646, 0.753, 0.188, DARK)
    disc(0.756, 0.817, 0.156, "discSteel")
    turn([(0.813, 0.14), (0.819, 0.142), (0.82, 0.147), (0.814, 0.147)], METAL)
    disc(0.811, 0.851, 0.072, DARK)
    disc(0.839, 0.877, 0.058, METAL)
    disc(0.869, 0.883, 0.035, TRIM)
    disc(0.881, 0.886, 0.026, "discSteel")
    b.box(s * 0.815, y - 0.118, z - 0.055, 0.061, 0.067, 0.117, "brake", -0.02 * s)
    count = [5, 6, 10, 5][style % 4]
    phase = 1.71 + axle + 0.399 * style
    for j in range(count):
        a = j * tau / count + phase
        for split in [-1, 1] if count < 8 else [0]:
            branches = []
            for d, r, k, w in [
                (0.876, 0.045, 0.0, 0.232),
                (0.883, 0.081, 0.029, 0.141),
                (0.892, 0.123, 0.071, 0.083),
                (0.884, 0.173, 0.111, 0.064),
                (0.875, 0.2, 0.127, 0.065),
            ]:
                mid = a + split * k + 0.11 * (r / 0.2)
                branches.append(
                    [
                        xyz(d + dx, r, mid + da * w)
                        for dx, da in [
                            (-0.03, -1),
                            (-0.004, -1),
                            (0.0, -0.72),
                            (0.0, 0.73),
                            (-0.004, 1),
                            (-0.03, 1),
                        ]
                    ]
                )
            shell(b, branches, BRIGHT if split != -1 or style % 2 == 0 else "discSteel", s > 0, True)
    for j in range(5):
        a = phase + tau * j / 5
        b.rod(xyz(0.872, 0.044, a), xyz(0.883, 0.044, a), 0.009, TRIM, 9)
        b.rod(xyz(0.878, 0.044, a), xyz(0.885, 0.044, a), 0.005, METAL, 6)
    # Steel liner and dark rear wall stand behind the tyre.
    arch = grad(-0.291, pi + 0.291, 33)
    shell(
        b,
        [
            [xyz(d, r, a) for a in arch]
            for d, r in [(0.553, 0.369), (0.58, 0.378), (0.809, 0.379), (0.88, 0.387)]
        ],
        DARK,
        s > 0,
    )
    shell(b, [[xyz(0.553, r, a) for a in arch] for r in [0.283, 0.375]], DARK, s > 0)
    disc(0.547, 0.566, 0.317, DARK)
    for d in [-1, 1]:
        b.box(s * 0.69, y + d * 0.36, 0.16, 0.321, 0.041, 0.153, DARK)


def car(b, colour, van, index, *, on_stands=False):
    """Filled lower body with genuine wheel arches. Hatch, sedan and estate roof lines."""
    sporty = index in (1, 7)
    hatch = index in (3, 5)
    tall = 0.169 if van else 0.023 if hatch else -0.03 if sporty else 0.0
    nose = -1.286 if van else -1.224
    tail = 1.908 if van or hatch else 1.822
    first = -0.64 if van else -0.508
    last = 1.49 if van else 1.361 if hatch else 1.012
    roof = 1.457 + tall
    variant = 0.013 * sin(index * 1.724)
    chrome = BRIGHT if index in (1, 2, 4, 5) else TRIM

    @lru_cache(None)
    def base(y):
        # The section lifts away from the front overhang. Flatten the deck at the rear.
        flares = sum(0.031 * exp(-(((y - c) / 0.447) ** 2)) for c in AXLES)
        v = max(0, 1 - (abs(y) / 2.141) ** 8)
        width = 0.797 + 0.091 * sqrt(v) + flares + 0.004 * cos(3 * y) - 0.077 * (abs(y) / 2.1) ** 19
        hood = profile(
            [
                (FRONT, 0.721),
                (-2.012, 0.773),
                (-1.813, 0.838),
                (-1.507, 0.882),
                (nose, 0.891),
                (-0.21, 0.898),
                (0.729, 0.934),
                (1.52, 0.964),
                (tail, 0.977),
                (2.018, 0.951),
                (REAR, 0.912),
            ],
            y,
        )
        deck = hood + max(0, min(1, (y + 1.806) * 1.22)) * (tall * 0.19 + variant)
        under = max(0.2, 0.186 + 0.019 * abs(y))
        for c in AXLES:
            if abs(y - c) <= LIP + 1e-8:
                under = max(under, RADIUS + sqrt(max(0, LIP**2 - (y - c) ** 2)))
        if abs(y) > 1.785:
            under += 0.047 * ((abs(y) - 1.785) / 0.301) ** 2
        return width, deck, under

    def plate(y, zoff):
        w, top, under = base(y)
        line = zoff
        p = min(1, max(0, (line - under) / max(0.043, top - under)))
        x = w - 0.018 * (1 - p) ** 3 - 0.042 * p**5 - 0.008 * exp(-(((line - 0.416) / 0.122) ** 2))
        return x

    def sidepoint(s, y, k, d=0):
        w, deck, z0 = base(y)
        z = lerp(z0, deck, k)
        return (s * (plate(y, z) + d), y, z)

    def top(y, u):
        width, deck, _ = base(y)
        return (
            u * plate(y, deck),
            y + 0.166 * (y / (REAR if y >= 0 else -FRONT)) ** 7 * (1 - u**4),
            deck + 0.045 * (1 - u * u),
        )

    def end(s, u, k, d=0):
        x, y, z = sidepoint(1, FRONT if s < 0 else REAR, k)
        curve = (0.166 - 0.037 * k * (1 - k) + 0.076 * sin(pi * k) ** 3) * (1 - u**4)
        return x * u, y + s * (curve + d), z + 0.045 * k * (1 - u * u)

    # Include a short drop at either end of each arch. The lip has a
    # separate return to the liner, and carries a dark reveal underneath.
    axis = set(grad(FRONT, REAR, 57) + [nose, tail, -2.012, -1.813, -1.507, 2.018])
    for c in AXLES:
        axis.update(c + LIP * cos(a) for a in grad(0, pi, 32))
        for sign in (-1, 1):
            axis.update([c + sign * (LIP + 0.002), c + sign * (LIP + 0.028)])
    axis = sorted(axis)
    levels = [
        0,
        0.049,
        0.099,
        0.174,
        0.298,
        0.429,
        0.553,
        0.669,
        0.756,
        0.818,
        0.892,
        0.946,
        0.985,
        1.0,
    ]
    across = grad(-1, 1, 24)
    for s in (-1, 1):
        shell(
            b,
            [[sidepoint(s, y, k) for k in levels] for y in axis],
            lambda j, i: TRIM if (i == 1 and van) else colour,
            s > 0,
        )
        shell(
            b,
            [
                [sidepoint(s, y, k) if k == 0 else (s * 0.54, y, base(y)[2] + 0.015) for k in (0, 1)]
                for y in axis
            ],
            DARK,
            s > 0,
        )
        shell(b, [[end(s, u, k) for u in across] for k in levels], colour, s > 0)
        for c in AXLES:
            arch = []
            for a in grad(-0.247, pi + 0.247, 38):
                pts = []
                for dr, f in [
                    (0, -0.055),
                    (0.001, -0.003),
                    (0.005, 0.004),
                    (0.017, 0.006),
                    (0.027, 0.001),
                    (0.034, -0.009),
                ]:
                    y = c + cos(a) * (LIP + dr)
                    z = RADIUS + sin(a) * (LIP + dr)
                    pts.append((s * (plate(y, z) + f), y, z))
                arch.append(pts)
            shell(b, arch, TRIM if van else colour, s < 0)
            if on_stands:
                # The 0070 shell is visible with empty wheel wells.
                b.rod((s * 0.441, c, RADIUS), (s * 0.818, c, RADIUS), 0.296, DARK, 28)
                b.rod((s * 0.775, c, RADIUS), (s * 0.832, c, RADIUS), 0.182, TRIM, 28)
                b.box(s * 0.621, c, 0.012, 0.374, 0.494, 0.072, "oxide")
                b.box(s * 0.621, c, 0.081, 0.214, 0.284, 0.202, "grilleIron")
            else:
                wheel(b, s, c, van, index)
        # Sill return, door gaps, two different handle recesses.
        wire(
            b,
            [(s * (plate(y, 0.246) + 0.002), y, 0.246) for y in grad(-0.925, 0.899, 19)],
            0.015,
            chrome,
        )
        wire(b, [sidepoint(s, y, 0.859, 0.002) for y in grad(-1.847, 1.981, 44)], 0.0037, colour, 6)
        for j, y in enumerate([-0.917, 0.207, 1.27]):
            zz = base(y)[1]
            seam = []
            for p in grad(0, 1, 18):
                yy = y + (-0.011 if j == 1 else 0.045 if not j else -0.396) * p**1.42
                z = lerp(zz, 0.238, p)
                if z < base(yy)[2]:
                    break
                seam.append((s * (plate(yy, z) + 0.001), yy, z))
            wire(b, seam, 0.0034, TRIM, 5)
        for y in (0.042, 1.096):
            z = base(y)[1] - 0.115
            w = plate(y, z)
            wire(
                b,
                [(s * (w + 0.003), y + t, z + t * 0.047) for t in [-0.066, -0.042, 0.057, 0.081]],
                0.016,
                TRIM,
            )
            wire(
                b,
                [
                    (s * (w + d), y + t, z + 0.007 + t * 0.047)
                    for d, t in [
                        (0, -0.082),
                        (0.024, -0.068),
                        (0.031, 0.041),
                        (0.027, 0.071),
                        (-0.004, 0.088),
                    ]
                ],
                0.016,
                chrome if sporty else colour,
            )
    b.box(0, 0, 0.176, 1.086, 3.952, 0.252, DARK)
    b.box(0, -0.007, 0.191, 1.577, 1.922, 0.037, DARK)
    for part in [[y for y in axis if y <= nose], [y for y in axis if y >= tail]]:
        shell(b, [[top(y, u) for u in across] for y in part], colour)
        for s in [-1, 1]:
            wire(
                b,
                [top(y, s * (0.71 - 0.062 * abs(y))) for y in part],
                0.0032,
                TRIM if part[0] < 0 else colour,
                5,
            )
    cabin(b, colour, van, chrome, nose, tail, first, last, roof, top)
    interior(b, roof, van, index)
    ends(b, colour, index, end)


def cabin(b, colour, van, chrome, nose, tail, first, last, roof, top):
    # Continuous profiles around the windscreen. The upper contour draws in
    # toward the centre. The roof skin and all four windows meet at shared limits.
    def edge(s, u):
        y = lerp(first, last, u)
        w = 0.643 + 0.048 * sin(pi * u) - 0.018 * u - 0.023 * (2 * u - 1) ** 6
        z = roof + 0.042 * sin(pi * u) - 0.043 * abs(2 * u - 1) ** 4
        return s * w, y, z

    def flank(s, u, t, add=0):
        x, y, z = top(lerp(nose, tail, u), s)
        u1, v, w = edge(s, u)
        cy = lerp(y, v, t) + 0.037 * (2 * u - 1) * sin(pi * t)
        return lerp(x, u1, t) + s * (0.024 * sin(pi * t) + add), cy, lerp(z, w, t) + 0.026 * sin(t * pi)

    def glass(s, u, t, add=0):
        x, y, z = flank(1, 0 if s < 0 else 1, t)
        _, dy, dz = top(nose if s < 0 else tail, u)
        return (
            u * x,
            y
            + s * (add + (0.129 * t + 0.041 * sin(pi * t)) * (1 - u**2))
            + (dy - (nose if s < 0 else tail)) * (1 - t),
            z + lerp(0.045, 0.043, t) * (1 - u * u),
        )

    def lid(u, t):
        x, y, z = edge(1, t)
        return x * u, y + 0.129 * (1 - u * u) * (2 * t - 1) ** 5, z + 0.043 * (1 - u * u)

    h = [
        0,
        0.022,
        0.049,
        0.1,
        0.183,
        0.27,
        0.368,
        0.472,
        0.545,
        0.669,
        0.792,
        0.867,
        0.927,
        0.955,
        0.984,
        1,
    ]
    across = grad(-1, 1, 26)
    side = sorted(
        set(
            grad(0.08, 0.92, 28)
            + [
                0,
                0.021,
                0.032,
                0.059,
                0.104,
                0.397,
                0.408,
                0.453,
                0.465,
                0.746,
                0.763,
                0.814,
                0.846,
                0.878,
                0.907,
                0.934,
                0.962,
                0.983,
                1,
            ]
        )
    )
    for s in [-1, 1]:
        shell(
            b,
            [[glass(s, u, t) for u in across] for t in h],
            lambda j, i: (
                TRIM
                if j == 1 or j == 12 or i in (2, 25)
                else colour
                if j in (0, 13, 14) or i in (1, 26)
                else GLASS
            ),
            s > 0,
        )

        def paint(j, i):
            u = (side[i] + side[i - 1]) * 0.5
            if u < 0.022 or u > 0.962 or j in (0, 14):
                return colour
            if u < 0.043 or u > 0.919 or 0.405 < u < 0.463 or 0.764 < u < 0.811 or j in (1, 12, 13):
                return TRIM
            if u > 0.834 and j > 8 and not van:
                return colour
            return GLASS

        shell(b, [[flank(s, u, t) for u in side] for t in h], paint, s < 0)
        wire(b, [flank(s, u, 0.04, 0.003) for u in side], 0.011, chrome)
        wire(b, [flank(s, u, 0.986, 0.003) for u in side], 0.012, colour)
        wire(b, [flank(s, 0.434, t, 0.002) for t in h], 0.007, TRIM, 6)
        for e in (0, 1):
            wire(b, [flank(s, e, t, 0.003) for t in h], 0.025 if e else 0.017, colour)
        if van:
            # Standoffs at both ends of each luggage strip.
            for t in (0.14, 0.49, 0.881):
                x, y, z = lid(0.795 * s, t)
                b.box(x, y, z - 0.021, 0.043, 0.141, 0.067, TRIM)
            wire(
                b,
                [
                    (p[0], p[1], p[2] + 0.04)
                    for p in [lid(0.795 * s, t) for t in grad(0.093, 0.934, 24)]
                ],
                0.022,
                METAL,
            )
        # Curved wing mirror, silver indicator and a darker strip under the shell.
        x, y, z = flank(s, 0.085, 0.144)
        b.rod((x, y, z), (s * 0.933, y + 0.006, z + 0.035), 0.036, TRIM, 10, 0.046)

        def mirror(dx, dy, dz):
            return s * (0.964 + dx), y + dy + 0.26 * dx, z + 0.061 + dz

        span = grad(0, tau, 22)[:-1]

        def band(d, r):
            return [mirror(r * 0.123 * cos(a), d, r * 0.064 * sin(a)) for a in span]

        shell(
            b,
            [
                band(d, r)
                for d, r in [
                    (-0.101, 0.13),
                    (-0.097, 0.31),
                    (-0.074, 0.72),
                    (-0.034, 0.98),
                    (-0.018, 1),
                    (0.012, 0.983),
                    (0.024, 0.92),
                ]
            ],
            lambda j, i: TRIM if (i > 11 or j == 5) else LENS if j == 3 else colour,
            s < 0,
            True,
        )
        b.poly(band(0.022, 0.917), "reflection")
        b.poly(band(-0.101, 0.132), colour)
        # Thin etched lines on the rear screen.
        if s > 0:
            for t in grad(0.131, 0.826, 8):
                wire(
                    b, [glass(1, u, t, 0.002) for u in grad(-0.812, 0.812, 16)], 0.00086, "demister", 4
                )
    shell(b, [[lid(u, t) for u in across] for t in grad(0, 1, 24)], colour)
    for u0 in [-0.226, 0.603]:
        wire(
            b,
            [glass(-1, u, 0.121 + 0.02 * u, 0.006) for u in grad(u0 - 0.484, u0 + 0.143, 17)],
            0.008,
            TRIM,
        )
        wire(
            b,
            [
                glass(-1, u, t, 0.014)
                for u, t in [(u0 + 0.191, 0.056), (u0 + 0.04, 0.089), (u0 - 0.157, 0.117)]
            ],
            0.009,
            TRIM,
        )
    # High centre stop light and compact roof aerial.
    p = lid(0, 0.827)
    b.rod(p, (0, p[1] + 0.104, p[2] + 0.079), 0.047, colour, 10, 0.012)
    wire(b, [glass(1, u, 0.859, 0.004) for u in grad(-0.293, 0.293, 12)], 0.014, STOP, 7)


def cushion(b, x, y, z, w, d, h, colour, slant=0):
    def p(a):
        return abs(a) ** 0.51 if a >= 0 else -(abs(a) ** 0.51)

    shell(
        b,
        [
            [
                (x + w * p(cos(a)) * s, y + d * p(sin(a)) * s + slant * t, z + h * t)
                for a in grad(0, tau, 20)[:-1]
            ]
            for t, s in [
                (0, 0.01),
                (0.012, 0.73),
                (0.061, 0.911),
                (0.145, 1.0),
                (0.761, 0.981),
                (0.875, 0.969),
                (0.962, 0.878),
                (0.999, 0.668),
                (1, 0.01),
            ]
        ],
        colour,
        loop=True,
    )


def interior(b, roof, van, index):
    # Seen obliquely through real windows. Dark footwell, dash and seatbacks.
    tone = "oatSeat" if index in (1, 4, 7) else "clothSeat"
    b.box(0, 0.171, 0.377, 1.585, 2.939, 0.045, DARK)
    b.box(0, -0.896, 0.682, 1.539, 0.496, 0.245, "clothSeat")
    b.box(0, 0.052, 0.436, 0.237, 1.312, 0.264, DARK)
    b.box(0.047, -0.604, 0.834, 0.327, 0.08, 0.227, TRIM)
    b.box(0.047, -0.557, 0.881, 0.295, 0.013, 0.169, "reflection")
    for s in [-1, 1]:
        # Front buckets and a rear bench with two separate backs.
        for y in [-0.033, 1.003]:
            x = s * 0.396
            z = 0.412 if y < 0.3 else 0.55
            b.box(x, y, z, 0.553, 0.551, 0.117, tone)
            cushion(b, x, y + 0.211, z + 0.036, 0.271, 0.092, roof - z - 0.402, tone, 0.122)
            for t in [-0.081, 0.081]:
                b.cyl(x + t, y + 0.364, roof - 0.421, 0.133, 0.011, METAL, 8)
            cushion(b, x, y + 0.379, roof - 0.319, 0.132, 0.079, 0.16, tone, 0.026)
    # LHD steering wheel, stalk, rearview mirror and sun visors.
    wire(
        b,
        [
            (-0.395 + cos(a) * 0.169, -0.498 - 0.044 * sin(a), 0.886 + 0.163 * sin(a))
            for a in grad(0, tau, 31)
        ],
        0.021,
        TRIM,
        7,
    )
    b.rod((-0.395, -0.772, 0.687), (-0.395, -0.474, 0.878), 0.059, DARK, 9, 0.078)
    b.box(-0.394, -0.52, 0.871, 0.311, 0.052, 0.06, TRIM)
    b.rod((0, -0.451, roof - 0.093), (0, -0.354, roof - 0.131), 0.016, DARK, 6)
    b.box(0, -0.361, roof - 0.171, 0.244, 0.033, 0.078, TRIM)
    for x in [-0.366, 0.366]:
        b.box(x, -0.392, roof - 0.093, 0.356, 0.205, 0.047, "liner")


def ends(b, colour, index, end):
    def panel(s, u0, u1, rows, mat, off=0.009):
        shell(b, [[end(s, u, k, off) for u in grad(u0, u1, 14)] for k in rows], mat, s > 0)

    panel(-1, -0.61, 0.61, [0.136, 0.29, 0.331], DARK)
    for k in [0.179, 0.229, 0.279]:
        wire(b, [end(-1, t, k, 0.017) for t in grad(-0.57, 0.57, 23)], 0.007, "discSteel", 6)
    panel(-1, -0.567, 0.567, [0.46, 0.567, 0.66, 0.703], TRIM)
    for k in grad(0.479, 0.679, 5):
        for sign in [-1, 1]:
            wire(b, [end(-1, t * sign, k, 0.014) for t in grad(0.256, 0.553, 9)], 0.0048, METAL, 6)
    for s in [-1, 1]:
        wire(b, [end(s, t, 0.089, 0.009) for t in grad(-0.975, 0.975, 44)], 0.024, DARK)
        wire(b, [end(s, t, 0.869, 0.003) for t in grad(-0.982, 0.982, 44)], 0.003, TRIM, 5)
        # Blank reflectors only. Never draw number plates or logos.
        k = 0.575 if s < 0 else 0.556
        panel(s, -0.263, 0.263, grad(k - 0.132, k + 0.116, 6), DARK, 0.022)
        panel(
            s,
            -0.247,
            0.247,
            grad(k - 0.112, k + 0.098, 6),
            "coachBlue" if index not in (3, 7) else "plateGreen",
            0.027,
        )
        for a in [-0.216, 0.216]:
            for delta in [0.067, -0.075]:
                x, y, z = end(s, a, k + delta, 0.028)
                b.rod((x, y, z), (x, y + s * 0.006, z), 0.006, METAL, 7)
        for a in [-1, 1]:
            # Tapered, swept-back lamp, two optical strips and a turn signal.
            cols = grad(0, 1, 25)

            def lamp(t, f):
                u = a * (0.526 + 0.467 * t)
                bottom = (0.507 if s < 0 else 0.568) + 0.063 * t + 0.062 * t * t
                h = (0.119 + 0.123 * (sin(t * pi) ** 0.62)) if s < 0 else (0.177 + 0.041 * sin(t * pi))
                return end(s, u, bottom + f * h, 0.016)

            shell(
                b,
                [
                    [lamp(t, f) for t in cols]
                    for f in [-0.064, 0.039, 0.183, 0.257, 0.552, 0.761, 0.863, 0.948, 1.003]
                ],
                lambda j, i: (
                    TRIM
                    if j in (0, 7)
                    else "blinker"
                    if i > 20 and j in (2, 3)
                    else LENS
                    if j in (1, 5)
                    else "discSteel"
                    if s < 0
                    else STOP
                ),
                s * a > 0,
            )
            for f in [0.14, 0.829]:
                wire(b, [lamp(t, f) for t in cols], 0.008, LENS if s < 0 else STOP, 6)
            if s < 0:
                for t in [0.254, 0.602]:
                    x, y, z = lamp(t, 0.51)
                    b.rod((x, y + 0.019, z), (x, y - 0.011, z), 0.035, "discSteel", 18, 0.032)
                    b.rod((x, y - 0.009, z), (x, y - 0.016, z), 0.024, LENS, 18, 0.021)
                    b.rod((x, y - 0.014, z), (x, y - 0.019, z), 0.014, "reflection", 16, 0.011)
                panel(-1, a * 0.731, a * 0.865, [0.151, 0.229, 0.307], DARK)
                wire(b, [end(-1, a * t, 0.26, 0.013) for t in grad(0.747, 0.858, 7)], 0.016, LENS)
            else:
                for t in [0.125, 0.727, 0.804]:
                    wire(b, [lamp(t, f) for f in grad(0.13, 0.83, 7)], 0.004, STOP)
                u = 0.512 * a
                wire(
                    b,
                    [end(1, u * (0.96 + 0.073 * k), k, 0.007) for k in grad(0.36, 0.87, 14)],
                    0.0041,
                    TRIM,
                )
                wire(b, [end(1, a * t, 0.36, 0.007) for t in grad(0, 0.509, 16)], 0.0041, TRIM)
                panel(1, a * 0.688, a * 0.881, [0.211, 0.263], STOP)
                if a < 0 or index == 1:
                    x = 0.552 * a
                    b.rod((x, 1.89, 0.237), (x, 2.201, 0.214), 0.061, METAL, 18, 0.064)
                    b.rod((x, 2.2, 0.214), (x, 2.204, 0.214), 0.051, DARK, 18)
