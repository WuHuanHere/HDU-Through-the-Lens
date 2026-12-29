"""Derived west oval in mesh space. Validate against the fitted OSM ring on every build."""

from math import sin, cos, pi

X, Y = -298.6368509201763, 759.8121287551269
R = 48.001782621134836
H = 39.420804029819195
LANE = 1.2152350030667047
START = 8.75
FINISH = 2 * H - 4.64
GRADE = 0.072
HERO = 4
BASE = Y - H
ORIGIN = START - 0.535


def validate(record):
    assert record["uid"] == "r7814516"
    for key, value in zip(("x", "y", "r", "h", "lane"), (X, Y, R, H, LANE)):
        assert abs(record[key] - value) < 1e-6, (key, record[key], value)


def radius(lane):
    assert 1 <= lane <= 8
    return R - (8.5 - lane) * LANE


def oval(lane, distance):
    r = radius(lane)
    d = distance % (4 * H + 2 * pi * r)
    if d < 2 * H:
        return X + r, BASE + d, 0.0
    d -= 2 * H
    if d < pi * r:
        a = d / r
        return X + r * cos(a), Y + H + r * sin(a), a
    d -= pi * r
    if d < 2 * H:
        return X - r, Y + H - d, pi
    a = pi + (d - 2 * H) / r
    return X + r * cos(a), BASE + r * sin(a), a
