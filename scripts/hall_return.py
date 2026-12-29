"""Local revisions from 0214. Upper flight on a tiled bearing wall. Short
opening below. Retain the original stair anchors and the fixed OSM lane.
"""

from math import atan2

import numpy as np
from shapely import LineString, Polygon

START = np.array([249.844, 526.218])
END = np.array([273.728, 509.494])
U = END - START
RUN = np.linalg.norm(U)
U /= RUN
N = np.array([U[1], -U[0]])
CAP = 3.016
HEAD = (247.441, 526.462)
LAMP = (248.25, 521.11)
FOOT = (267.692, 510.997, 0.097)
PLANT = (261.421, 539.061)


def point(t, d=0):
    return START + U * t + N * d


def rise(t):
    return CAP + (0.635 - CAP) * t / RUN


def landing(b):
    # Equal elevations share an edge, with no horizontal slab over the slope.
    back = [point(0, -2.911), (249.126, 533.979), (247.221, 534.117)]
    path = [HEAD, point(0, 1.105), point(0, -1.105), *back]
    slab = Polygon(path)
    assert slab.is_valid
    b.solid(slab, CAP - 0.278, CAP, "fanWall", "fanGranite")
    for x, y in [(248.712, 525.761), (251.745, 527.274), (249.237, 533.143)]:
        b.box(x, y, 0.046, 0.546, 0.621, CAP - 0.255, "fanWall")
    poly = [(247.388, 531.237), HEAD, point(0, 1.105)]
    b.solid(
        LineString(poly).buffer(0.116, cap_style="square", join_style="mitre"), 0.067, 3.81, "fanWall"
    )
    b.solid(
        LineString(poly).buffer(0.144, cap_style="square", join_style="mitre"),
        3.806,
        3.898,
        "fanGranite",
    )
    # Return around the taller corner next to the short west flight.
    for p, q in zip([point(0, -1.105), *back[:2]], back):
        if p[0] == back[1][0]:
            break
        for z, d in [(0.319, 0.023), (0.644, 0.026), (0.968, 0.043)]:
            b.rod((*p, CAP + z), (*q, CAP + z), d, "rampTin", 10)
        for xy in np.linspace(p, q, 1 + int(np.linalg.norm(np.array(q) - p) / 1.1)):
            b.cyl(*xy, CAP - 0.069, 1.049, 0.029, "rampTin", 9)


def wing(b):
    # Supported front. A separate clear opening follows the visible reveals.
    for side in [1, -1]:
        for begin, end in [(0.0, 1.286), (3.923, RUN)]:
            lo = 0.075
            a, c = point(begin, side * 0.965), point(end, side * 0.965)
            d, e = point(begin, side * 1.114), point(end, side * 1.114)
            z0, z1 = rise(begin) - 0.104, rise(end) - 0.104
            b.poly([(*a, lo), (*c, lo), (*c, z1), (*a, z0)], "fanWall")
            b.poly([(*e, lo), (*d, lo), (*d, z0), (*e, z1)], "fanWall")
            for p, q, z in [(a, d, z0), (e, c, z1)]:
                b.poly([(*p, lo), (*q, lo), (*q, z), (*p, z)], "fanWall")
        for t in [1.1, 4.11]:
            b.box(
                *point(t, side * 0.686),
                0.064,
                0.361,
                0.809,
                rise(t) - 0.278,
                "fanWall",
                atan2(U[1], U[0]),
            )
        # Keep a low raised curb up to the guard rail.
        for begin, end in zip(np.linspace(0, RUN, 17)[:-1], np.linspace(0, RUN, 17)[1:]):
            for d0, d1 in [(0.982, 1.113)]:
                a, c = point(begin, side * d0), point(end, side * d0)
                d, e = point(begin, side * d1), point(end, side * d1)
                p0, p1 = rise(begin) + 0.143, rise(end) + 0.143
                for p, q in [(a, c), (d, e)]:
                    b.poly([(*p, p0 - 0.294), (*q, p1 - 0.294), (*q, p1), (*p, p0)], "fanGranite")
                b.poly([(*a, p0), (*c, p1), (*e, p1), (*d, p0)], "fanGranite")


def supports(b, x, y):
    for d in [-1.379, 1.379]:
        b.box(x, y + d, 14.058, 2.257, 0.437, 0.36, "greycourse")
        for dx in [-0.832, 0.832]:
            b.box(x + dx, y + d, 14.399, 0.223, 0.299, 0.285, "alloy")
        b.box(x, y + d, 14.616, 2.414, 0.324, 0.137, "railgrey")
