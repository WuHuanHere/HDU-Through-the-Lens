"""Xiasha 76. South-to-north D13 in the shared campus, 16 beats in one take.

The station coordinate is local northing in metres. The control positions are
camera choreography, not new survey evidence. The Y=317..325 gate is fitted
to the existing registered ForumSouth pillars and mast (see plaza.py).
"""

import itertools
from bisect import bisect_right
from functools import lru_cache
from math import cos, dist, pi, radians, sin

import campus_edit as base

SECTION = "问鼎广场至图书馆 · 四季穿越"
CAMERA = "D13 Street"  # persistent object identifier in saved edits and navigation
# y, x, elevation. Pass west of the front east pier, then east of the
# central mast and rear pier. Continue east of the double lamp standards.
PATH = (
    (211, -26.35, 11.30),
    (222, -27.42, 9.46),
    (233, -26.80, 8.16),
    (244, -25.30, 7.39),
    (255, -22.88, 6.86),
    (267, -17.05, 5.52),
    (287, -7.0, 3.55),
    (303, -1.0, 4.65),
    (317.5, 3.64, 6.20),
    (324.5, 5.78, 6.47),
    (341, 7.65, 5.72),
    (363, 4.03, 4.82),
    (377, 3.78, 4.45),
    (399, 6.20, 5.86),
    (419, 6.56, 10.41),
    (438, 3.87, 18.21),
    (460, 1.35, 29.22),
    (474, 0.75, 34.5),
)
# Subject lead independent of the vehicle's immediate velocity. Heading from
# north, pitch up, roll around camera Z, focus distance in metres.
GLASS = (
    (210, 0.3, -5.8, 0, 36),
    (222, 3.5, -4.6, -3.8, 45),
    (236, 9.6, -3.35, -5.6, 56),
    (252, 17.8, -2.1, -2.5, 67),
    (269, 19, 1.1, 1.2, 46),
    (291, 15.2, 10.5, 1.7, 31),
    (307, 13.8, 7.2, 4.0, 20),
    (320, 9.1, 2.25, 6.6, 18),
    (340, -4.0, -0.15, 4.8, 37),
    (358, -6.1, 3.0, -3.1, 46),
    (378, 2.0, 5.3, -3.5, 41),
    (398, 3.2, 8.4, 2.3, 55),
    (421, -3.0, 9.9, 3.5, 69),
    (440, -1.25, 6.6, 1.0, 86),
    (460, 0.7, 2.4, -0.4, 73),
    (474, 1.8, -6.1, 0.0, 62),
)
START_Y, END_Y = 222, 451.75


@lru_cache(None)
def coefficients(table):
    """Natural cubic splines. One tridiagonal solve per column."""
    t, *columns = zip(*table)
    h = [b - a for a, b in itertools.pairwise(t)]
    assert min(h) > 0
    result = []
    for v in columns:
        slopes = [(b - a) / d for a, b, d in zip(v, v[1:], h)]
        upper, rhs = [0.0], [0.0]
        for j in range(1, len(h)):
            den = 2 * (h[j - 1] + h[j]) - h[j - 1] * upper[-1]
            upper.append(h[j] / den)
            rhs.append((6 * (slopes[j] - slopes[j - 1]) - h[j - 1] * rhs[-1]) / den)
        rhs.append(0.0)
        for j in reversed(range(1, len(h))):
            rhs[j] -= upper[j] * rhs[j + 1]
        result.append((v, rhs))
    return t, h, result


def at(table, y):
    t, h, data = coefficients(table)
    j = min(max(bisect_right(t, y) - 1, 0), len(h) - 1)
    b = (y - t[j]) / h[j]
    a = 1 - b
    return tuple(
        a * v[j]
        + b * v[j + 1]
        + ((a * a * a - a) * u[j] + (b * b * b - b) * u[j + 1]) * (h[j] ** 2 / 6)
        for v, u in data
    )


def position(y):
    x, z = at(PATH, y)
    return x, y, z


@lru_cache(None)
def distances():
    step = (END_Y - START_Y) / 2048
    line = [position(START_Y + i * step) for i in range(2049)]
    sums = [0.0]
    for a, b in itertools.pairwise(line):
        sums.append(sums[-1] + dist(a, b))
    return sums, step


def northing(t):
    lengths, step = distances()
    # Continuous entry/exit velocity, including both motion blur handles.
    d = (t - 0.022 * sin(2 * pi * t) / (2 * pi) - 0.0195 * sin(pi * t) / pi) * lengths[-1]
    i = min(max(bisect_right(lengths, d) - 1, 0), len(lengths) - 2)
    return START_Y + step * (i + (d - lengths[i]) / (lengths[i + 1] - lengths[i]))


def pose(shot, frame):
    if shot["name"] != CAMERA:
        return base.pose(shot, frame)
    y = northing((frame - shot["first"]) / (shot["last"] - shot["first"]))
    x, y, z = position(y)
    az, el, roll, focus = at(GLASS, y)
    a, b = radians(az), radians(el)
    r = focus * cos(b)
    return (x, y, z), (x + r * sin(a), y + r * cos(a), z + focus * sin(b)), radians(roll)


def edit():
    for shot in base.edit():
        if shot["name"] == CAMERA:
            assert shot["weather"] == "seasons" and shot["beats"] == 16
            shot.update(
                section=SECTION,
                lens=22,
                fstop=5.6,
                eye=PATH,
                aim=GLASS,
                bank=(at(GLASS, START_Y)[2], at(GLASS, END_Y)[2]),
                ramp=-0.022,
                lead=-0.0195,
                parameterization="Northing: Y X Z. Glass: Y azimuth pitch bank focus.",
            )
            shot["entry"], shot["start_target"], _ = pose(shot, shot["first"])
            shot["exit"], shot["end_target"], _ = pose(shot, shot["last"])
        yield shot
