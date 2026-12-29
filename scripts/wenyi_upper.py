"""End elevations and rooftop fittings. Observed motifs are drawn on all sides.

The tower and eastern ranks here are Wenyi, separate from the G cluster.
Level counts, equipment and all concealed sides are model choices.
"""

from math import cos, sin, tau

from residence import METAL, WALL, WHITE
from room_front import SAND, TINT

LEFT, RIGHT = 6.12, 8.66
TYPICAL = 3.142
GROUND = 4.536
LEVELS = 18
HEIGHT = round(GROUND + TYPICAL * (LEVELS - 1), 3)
CROWN = 0.584


def rise(j, h, n, kind):
    if kind == "tower":
        return (0.0, GROUND) if j == 0 else (GROUND + (j - 1) * TYPICAL, TYPICAL)
    return h * j / n, h / n


def sash(s, x, y, z, w, h, shade, split=True):
    """Paired opening lights. Positive y is outward in a Side frame."""
    s.box(x, y, z, w, 0.082, h, shade)
    s.box(x, y + 0.093, z - 0.073, w + 0.165, 0.271, 0.094, WHITE)
    s.box(x, y + 0.086, z + h - 0.043, w + 0.141, 0.224, 0.071, WHITE)
    for d in (-0.5, 0, 0.5) if split else (-0.5, 0.5):
        s.box(x + w * d, y + 0.071, z, 0.059 if d else 0.042, 0.088, h, "enamel")
    s.box(x, y + 0.077, z + h * 0.732, w, 0.076, 0.048, "enamel")


def core(s, x, w, h, n, kind):
    """The perforated white screen of the low stairs. Compare 0203, frames 14 and 449."""
    tower = kind == "tower"
    depth = 1.60 if kind == "court" else 1.282
    if not tower:
        for j in range(n):
            z = h * j / n
            top = j == n - 1
            span = h / n
            # Separate lights behind the vertical screen. The upper pair has no louvres.
            if top:
                for i in [-1, 1]:
                    sash(
                        s,
                        x + w * i * 0.133,
                        depth + 0.042,
                        z + 0.235,
                        w * 0.206,
                        span - 0.52,
                        TINT,
                        False,
                    )
            else:
                for i in range(4):
                    u = x + w * (i - 1.5) * 0.116
                    s.box(u, depth + 0.016, z + 0.113, w * 0.081, 0.073, span - 0.277, "greyglass")
                    for k in range(4):
                        s.box(
                            u, depth + 0.079, z + 0.271 + 0.268 * k, w * 0.095, 0.096, 0.069, "enamel"
                        )
                for i in range(5):
                    s.box(
                        x + w * (i - 2) * 0.116,
                        depth + 0.077,
                        z + 0.071,
                        w * 0.042,
                        0.179,
                        span - 0.008,
                        WHITE,
                    )
            s.box(x, depth + 0.13, z + 0.052, 0.885 * w, 0.166, 0.206, WHITE)
        for i in [-1, 1]:
            s.box(x + w * i * 0.383, depth + 0.027, 0.106, w * 0.24, 0.222, h - 0.021, WHITE)
        s.box(x, depth + 0.107, h, w + 0.17, 0.357, 0.173, WHITE)
        return
    # The west end has one vertical line of rectangular stair lights
    # centred between two rendered cheeks. The east end has a second line.
    double = (x > s.length * 0.5) == (s.u > 0)
    if double:
        side = 1 if x > s.length * 0.5 else -1
    else:
        side = -1 if x > s.length * 0.5 else 1
    for j in range(n):
        z, pitch = rise(j, h, n, kind)
        tint = WHITE if j >= n - 3 else SAND
        s.box(x, depth + 0.096, z + 0.077, w + 0.029, 0.257, 0.172, WHITE)
        if not double:
            for i in (-1, 1):
                s.box(x + i * w * 0.339, depth + 0.03, z + 0.259, 0.309 * w, 0.12, pitch - 0.191, tint)
            sash(
                s,
                x,
                depth + 0.073,
                z + 0.274,
                w * 0.267,
                pitch - 0.60,
                "ivoryglass" if j % 6 == 1 else "greyglass",
            )
        else:
            centre = x - w * 0.249 * side
            for i in (-1, 1):
                sash(
                    s,
                    centre + i * w * 0.088,
                    depth + 0.085,
                    z + 0.314,
                    w * 0.111,
                    pitch - 0.829,
                    TINT,
                    False,
                )
            s.box(x + side * w * 0.228, depth + 0.024, z + 0.213, w * 0.488, 0.169, pitch - 0.169, tint)
            sash(
                s,
                x + side * w * 0.258,
                depth + 0.129,
                z + 0.693,
                w * 0.228,
                pitch - 1.529,
                "greyglass" if j % 4 else "blinds",
            )
        if j == n - 3:
            s.box(x, depth + 0.194, z + 0.073, w + 0.154, 0.432, 0.194, WHITE)
    for i in (-1, 1):
        s.box(x + i * w * 0.48, depth + 0.029, 0.22, 0.19, 0.238, h + 0.192, WHITE)
    for j in range(3):
        s.box(x, depth + 0.108, h + 0.783 + j * 0.281, w + 0.116, 0.326, 0.094, WHITE)
    # Mechanical headhouse with a fluted edge and a short aerial, fully visible from the back.
    u = x + side * w * (0.313 if not double else -0.29)
    s.box(u, depth - 0.934, h + 0.32, w * 0.412, 2.335, 3.217, WALL)
    for j in range(3):
        s.box(u + (j - 1) * w * 0.094, depth + 0.272, h + 0.017, 0.15, 0.168, 3.47, WHITE)
    s.box(u, depth - 0.941, h + 3.536, w * 0.443, 2.449, 0.142, WHITE)
    if double:
        s.b.cyl(*s.point(u, depth - 1.04), h + 3.651, 1.077, 0.024, "silver", 8)


def tanks(s, shape, h, tall, pitched):
    """Tanks in the open part of the roof, leaving the end returns clear."""
    from shapely import Point

    # Work inward from the end. For the gables the western end is clear of the opposite roof.
    a = 7.81 if not tall else 12.183
    if pitched:
        a = s.length - 9.344
    positions = []
    for i in range(2):
        pos = s.point(a + i * 2.843, -5.484 if pitched else -3.815)
        if shape.contains(Point(pos).buffer(1.359)):
            positions.append(pos)
    for x, y in positions:
        b = s.b
        b.cyl(x, y, h, 0.172, 1.133, "cap", 24)
        b.cyl(x, y, h + 0.167, 1.742, 1.017, "silver", 32)
        for k in range(5):
            b.ring(
                x, y, h + 0.183 + k * 0.418, 1.022, 0.034, 0.046, "oxide" if k == 0 else "enamel", 24
            )
        b.cyl(x, y, h + 1.887, 0.096, 1.054, "silver", 32)
        b.cyl(x, y, h + 1.979, 0.098, 0.354, "enamel", 18)
        for dx in (-0.77, 0.77):
            b.wire(
                [
                    (x + dx, y + 0.812, h + 0.037),
                    (x + dx, y + 0.812, h + 2.107),
                    (x + dx * 0.859, y + 0.673, h + 2.171),
                    (x + dx * 0.615, y + 0.454, h + 2.171),
                    (x + dx * 0.6, y + 0.371, h + 1.912),
                ],
                0.037,
                METAL,
                8,
            )
    if len(positions) == 2:
        (x, y), (a0, c) = positions
        s.b.rod((x, y, h + 0.367), (a0, c, h + 0.367), 0.083, "zinc", 10)
    if tall:
        for i in range(4):
            x = a + 8.624 + i * 6.731
            if not shape.contains(Point(s.point(x, -5.494)).buffer(2.181)):
                continue
            for d in [-1, 1]:
                s.box(x + 1.122 * d, -5.494, h, 0.151, 1.701, 1.629, "oxide")
            s.box(x, -5.494, h + 1.604, 2.476, 1.789, 0.132, "silver")
            s.box(x - 0.568, -5.673, h, 1.025, 1.196, 1.61, "enamel")
            for j in range(5):
                s.box(x - 0.568, -5.034, h + 0.642 + j * 0.128, 0.811, 0.122, 0.046, METAL)
        for d in (-1, 1):
            x = s.length * 0.5 + 23.44 * d
            for i in range(4):
                t = i * tau / 4
                s.b.cyl(*s.point(x + 0.28 * cos(t), -3.1 + 0.28 * sin(t)), h, 0.913, 0.089, WALL, 10)
