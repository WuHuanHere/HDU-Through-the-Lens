import math
from math import cos, pi, sin

from shapely.geometry import LineString, box

SPORT = "38 · 体育 | Athletics"


def track(b, x, y, w, d):
    # Longitudinal axis is Y, dimensions are fitted to the observed outer edge.
    lane = min(1.22, w / 79)
    radius = w / 2
    stem = LineString([(x, y - d / 2 + radius), (x, y + d / 2 - radius)])
    outer = stem.buffer(radius, quad_segs=36)
    b.plane(outer, 0.068, "track")
    for i in range(9):
        r = radius - lane * i
        b.plane(
            stem.buffer(r, quad_segs=36).difference(stem.buffer(r - 0.074, quad_segs=36)),
            0.08,
            "stripe",
        )
    b.plane(stem.buffer(radius - lane * 8 - 0.16, quad_segs=36), 0.075, "turf")
    for k in range(6):
        b.box(x - radius + lane * 4, y + 8 + k * 1.6, 0.078, lane * 8, 0.069, 0.006, "stripe")
    for s in (-1, 1):
        for y0 in [y - d * 0.26, y, y + d * 0.26]:
            u = x + s * (radius + 1.55)
            b.cyl(u, y0, 0.015, 17, 0.15, "silver", 9, 0.092)
            b.box(u, y0, 17, 0.24, 3.6, 1.4, "zinc")
            for i in range(6):
                b.box(u - s * 0.14, y0 + (i - 2.5) * 0.57, 17.13, 0.12, 0.49, 1.16, "lamp")
    if x < 0:
        curved_seats(b, x, y, radius, d / 2 - radius)
    return outer.buffer(6.4 if x < 0 else 0)


def pitch(b, f):
    g = f.g
    x, y = f.xy
    a, c, d, e = g.bounds
    wide = d - a > e - c
    w = min(d - a, e - c)
    l = max(d - a, e - c)
    if w < 5 or l < 5:
        return
    sport = f["sport"]
    soccer = sport in ["soccer", "football"] or w > 38
    surface = "turf" if soccer else ("court" if sport in ("tennis", "volleyball") else "track")
    b.plane(g, 0.091, surface)

    def mark(u, v, i, j, z=0.102, col="stripe", th=0.013):
        b.box(
            x + (v if wide else u),
            y + (u if wide else v),
            z,
            j if wide else i,
            i if wide else j,
            th,
            col,
        )

    w *= 0.91
    l *= 0.92
    for s in [-1, 1]:
        mark(s * w / 2, 0, 0.09, l)
        mark(0, s * l / 2, w, 0.09)
        length = l * 0.154
        width = w * (0.56 if soccer else 0.34)
        mark(0, s * (l / 2 - length), width, 0.08)
        for t in [-1, 1]:
            mark(t * width / 2, s * (l - length) / 2, 0.08, length)
        if soccer:
            for dx in [-3.66, 3.66]:
                mark(dx, s * l / 2, 0.14, 0.14, 0.11, "white", 2.44)
            mark(0, s * l / 2, 7.46, 0.14, 2.55, "white", 0.12)
            for i in range(42):
                mark(-3.66 + i * 7.32 / 41, s * (l / 2 + 1.37), 0.014, 0.014, 0.11, "cream", 2.44)
            for k in range(15):
                mark(0, s * (l / 2 + 1.37), 7.33, 0.014, 0.12 + k * 0.172, "cream", 0.012)
                for i in (-1, 1):
                    mark(i * 3.66, s * (l / 2 + 0.68), 0.014, 1.36, 0.12 + k * 0.172, "cream", 0.012)
            for dx in (-3.66, 3.66):
                mark(dx, s * (l / 2 + 1.37), 0.059, 0.059, 0.11, "white", 2.44)
            mark(0, s * (l / 2 + 1.37), 7.4, 0.061, 2.53, "white", 0.073)
        elif sport == "basketball":
            mark(0, s * (l / 2 + 0.43), 0.122, 0.122, 0.12, "white", 3.47)
            mark(0, s * (l / 2 - 0.59), 0.11, 2.18, 3.40, "white", 0.122)
            mark(0, s * (l / 2 - 1.58), 1.72, 0.106, 3.01, "cream", 1.01)
    mark(0, 0, w, 0.09)
    b.ring(x, y, 0.104, min(0.132 * w, 9.15), 0.102, 0.013, "stripe", 40)


def stand(b, f):
    """Set back the broadcasting wing. East-facing raked deck, open truss and steps."""
    b.solid(f.g.intersection(box(-396, 726, -364.87, 784)), -0.17, 5.1, "brick", "roof")
    for i in range(17):
        b.box(-366 - 1.65 * i, 731.68, 2.41, 1.27, 0.72, 1.84, "glass")
    b.box(-363.5, 755, -0.1, 3.84, 57.15, 6.34, "brick")
    b.box(-363.5, 755, 6.19, 4.05, 57.5, 0.31, "cream")
    for j in range(7):
        y = 727.43 + 9.14 * j
        b.cyl(-363, y, 6.45, 4.52, 0.23, "cream", 9, 0.162)
        b.rod((-363, y, 8.23), (-352, y, 10.58), 0.119, "cream")
        b.rod((-363, y, 10.95), (-348, y, 10.48), 0.12, "silver")
        for i in range(7):
            b.rod(
                (-363 + i * 1.5, y, 8.23 + i * 0.32),
                (-362.24 + i * 1.5, y, 10.94 - i * 0.05),
                0.053,
                "silver",
            )
    b.box(-356.68, 755, 10.83, 17.92, 57.71, 0.32, "zinc")
    b.box(-347.66, 755, 10.69, 0.22, 57.9, 0.58, "red")
    b.box(-356.5, 755, 0.12, 12.14, 57.1, 0.91, "brick")
    for i in range(14):
        x = -350.89 - 0.81 * i
        z = 1.15 + i * 0.366
        b.box(x, 755, 0.91, 0.814, 57.22, z - 0.91, "cap")
        for j in range(-50, 51):
            y = 755 + j * 0.55
            if j % 24 < 3:
                b.box(x + 0.19, y, z, 0.39, 0.548, 0.172, "concrete")
            else:
                b.box(x, y, z, 0.398, 0.47, 0.24, "red")
                b.box(x - 0.21, y, z + 0.06, 0.083, 0.474, 0.57, "red")
    for side in [-1, 1]:
        y = 755 + side * 28.57
        b.rod((-350.4, y, 2.14), (-362.22, y, 7.18), 0.054, "silver")
        for i in range(14):
            b.cyl(-350.9 - i * 0.81, y, 1 + i * 0.366, 1.36, 0.036, "silver", 6)
    for i in range(7):
        b.box(-348.46 - i * 0.295, 755, 0.01, 0.301, 4.2, 0.16 * (i + 1), "granite")
    b.box(-363.1, 755, 6.5, 3.6, 22.5, 3.16, "glass3")
    for i in range(16):
        b.box(-361.25, 744 + i * 1.45, 6.5, 0.125, 0.104, 3.18, "cream")
    for z in (6.49, 9.58):
        b.box(-362.65, 755, z, 4.04, 23, 0.24, "white")


def curved_seats(b, x, y, radius, stem):
    for side in (-1, 1):
        for row in range(6):
            r = radius + 1.1 + row * 0.752
            z = 0.59 + row * 0.346
            for i in range(68):
                a = pi * (0.105 + 0.79 * (i + 0.5) / 68)
                u, v = cos(a), side * sin(a)
                theta = math.atan2(v, u)
                b.box(x + r * u, y + side * stem + v * r, 0.025, 0.776, r * 0.0374, z, "cap", theta)
                if i % 11 == 0:
                    continue
                for h in (-0.584, 0, 0.584):
                    m = "orange" if row > 3 else "blue"
                    xx = x + u * r - h * v
                    yy = y + side * stem + v * r + h * u
                    b.box(xx, yy, z, 0.486, 0.521, 0.235, m, theta)
                    b.box(xx + 0.216 * u, yy + 0.216 * v, z + 0.18, 0.078, 0.494, 0.289, m, theta)
                if row == 5:
                    b.box(
                        x + u * (r + 0.4),
                        y + side * stem + v * (r + 0.4),
                        z + 0.84,
                        0.068,
                        r * 0.0374,
                        0.068,
                        "silver",
                        theta,
                    )
                    b.cyl(
                        x + u * (r + 0.4), y + side * stem + v * (r + 0.4), z, 0.91, 0.038, "silver", 6
                    )
