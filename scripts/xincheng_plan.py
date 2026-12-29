"""Xincheng, building 6. OSM ground datum with separate parts for the
upper wings, two bridges, low hall and outside stairs. All numbers denote
design geometry. The individual height retrievals are a cross-check only.
"""

from dataclasses import replace
from math import cos, pi, sin

import numpy as np
from shapely import LineString, Polygon, box, union_all

OWNER = "w502268387"
LINKS = ("w514960907", "w514960908")
ROADS = ("w512993531", "w512993532")
GROUP = "30i · 信诚楼 | Xincheng"
BASIS = "0064, 0059, 0025 and west wing outlines. Floor elevations, interior links, name plate and occluded east side approximate."
LO = 0.105
LEVELS = (LO, 4.347, 8.539, 12.754, 16.998, 21.195, 25.432)
H = LEVELS[-1]
FRONT = 13.353
NW = -180.236
STEP = -134.166
MW = -153.756
SW = -169.71
SOUTH = 389.492
SN = 411.306
MS = 436.687
MN = 458.472
NS = 485.329
NORTH = 509.568
SPINE = -73.341
NE = -61.719
NN = 501.707
SX = -126.303
SY = 398.088
SE = -64.214
FOYER = -51.573
FOOT = 411.759
END = 422.653
EAST = -62.508
EN = -61.733
THROUGH = box(-75.496, 415.426, -44.927, 424.395)
HEAD = 5.759
TOP = 21.059
CX, CY = -164.015, (MS + MN) * 0.5
A, B = 12.623, (MN - MS) * 0.5
ALPHA = 0.252
EYE = -54.167
RECESS = -54.439


def contour(sign, t, offset=0):
    # Offsets are radial, with common stage angles, so the step ends
    # follow the landing and never cross the retaining wall.
    return CX - (A + offset * 3.037) * cos(t), CY + sign * (B + offset * 2.173) * sin(t)


def arch(offset=0):
    ts = np.linspace(ALPHA, pi / 2, 33)
    return [contour(1, t, offset) for t in ts[::-1]] + [contour(-1, t, offset) for t in ts]


def step_rows(sign):
    arc = 1.458
    for i in range(26):
        # Two longer intermediate landings. First rise is at the court end.
        def angle(k):
            return arc - (arc - ALPHA) * (k + 2 * (k >= 9) + 2 * (k >= 18)) / 30

        a, c = angle(i), angle(i + 1)
        z = LO + (LEVELS[1] - LO) * (i + 1) / 26
        yield a, c, z


WALL = contour(1, ALPHA)[0]
RIM = contour(1, ALPHA, 1)[0]
HALL = Polygon([(MW, MN), *arch(), (MW, MS)])
NOSE = box(RIM, CY - 3.278, WALL + 0.203, CY + 3.278)
STEPS = Polygon([(MW, MN + 2.173), *arch(1), (MW, MS - 2.173)]).intersection(
    box(-184, 432, CX - 0.735, 463)
)
WEST = box(NW, NS, STEP, NORTH)
NORTH_WING = union_all([box(STEP, NS, NE, NN), box(STEP, NN, -128.721, NORTH)])
MIDDLE = box(MW, MS, SPINE, MN)
SOUTH_WING = union_all([box(SW, SOUTH, SX, SN), box(SX, SY, SE, SN)])
BRIDGES = [box(-126.737, SN, -120.611, MS), box(-126.929, MN, -121.056, NS)]
FINGER = union_all(
    [
        box(SPINE, SN, EAST, 450.372),
        box(SPINE, 450.372, EN, NS),
        box(SE, FOOT, FOYER, END),
        box(EAST, 450.372, EYE, 460.856),
        box(EN, 475.568, RECESS, 487.606),
    ]
)
# The two short wings are visibly one row lower than the long spine.
# Three estimates on the mapped transverse planes give x ~ -54, -54
# and -55 m. Keep the taller core independent.
LOW_EAST = union_all([box(EAST, 450.372, EYE, 460.856), box(EN, 475.568, RECESS, 487.606)])
HIGH_EAST = FINGER.difference(LOW_EAST)
SPUR = box(-72.918, 396.657, -66.696, 402.955)
SHAPE = union_all(
    [
        WEST,
        NORTH_WING,
        SOUTH_WING,
        MIDDLE,
        FINGER,
        HALL,
        SPUR,
        box(NW - 2.85, 494.791, NW, 500.112),
        box(SW - 2.87, 397.721, SW, 403.097),
        NOSE,
    ]
)


def revise(f, t):
    if f.uid == OWNER:
        pts = list(f.g.exterior.coords)
        assert len(pts) == 43 and abs(pts[21][0] - SW) < 0.1 and abs(pts[1][0] - NW) < 0.05
        g = SHAPE
        assert g.is_valid and g.geom_type == "Polygon"
        t.update(
            label="信诚楼（6 教）",
            height_m=26.027,
            storeys=6,
            reference="2024-10-29 / 0064,0059. 2024-10-27 / 0025.",
            height_basis="Six rows visible in 0064, five at NW. Deck heights inferred from eaves. Lower western hall with three exposed tiers above.",
            correction="Split hall and open corner galleries. Preserve paired bridge identifiers and southern east-west drive.",
            status="西北五层与高区、弧形附楼分建。屋面、连廊、遮挡处门窗、题名与台阶均含照片推断。投影面积不含外侧弧梯。",
        )
    elif f.uid in LINKS:
        i = LINKS.index(f.uid)
        g = BRIDGES[i]
        assert abs(f.g.centroid.x - g.centroid.x) < 0.32 and abs(f.g.area - g.area) < 6
        t.update(
            label="信诚楼 · " + ("南院廊桥", "北院廊桥")[i],
            height_m=5.591,
            storeys=1,
            height_basis="Low passage and railing inferred from partial oblique view. Neighbouring gridded heights include tall walls.",
            reference="0064 / 2024-10-29",
            correction="Match clear width of the court. Free span above the service lane.",
            status="按邻近檐口下方可见的栏板估算外廊。半遮挡，无法据此断定实际层高。",
        )
    else:
        return f
    t["area_removed_m2"] = round(f.g.area - g.area, 3)
    return replace(f, g=g)


def ground(solids):
    return solids.difference(union_all([THROUGH, *[g.buffer(0.002) for g in BRIDGES]]))


def line(uid, g):
    if uid == ROADS[0]:
        assert len(g.coords) == 9 and all(
            g.distance(p.centroid) < 0.48
            for p in [box(-125, 419, -124, 420), box(-59, 419.5, -58, 420.5)]
        )
        return g
    # A short local bend is needed round the outer stair. Retain both
    # ends, the shared junction and all points east of the rotunda.
    n = list(g.coords)
    assert len(n) == 12 and abs(n[2][0] + 177.1) < 0.1
    revised = LineString([*n[:2], (-182.21, 456.27), (-176.282, 460.218), (-166.463, 464.218), *n[4:]])
    assert revised.distance(STEPS) > 2.61 and revised.hausdorff_distance(g) < 3.46
    return revised


def plazas(paths):
    paths.extend(
        [
            box(-190.257, 435.12, -149.415, 459.223),
            box(-189.957, 446.781, -169.014, 466.927),
            box(-181.241, 431.145, -154.106, 445.69),
            box(-188.004, 447.136, -183.603, 502.471),
            box(-188.418, 489.372, -179.237, 504.88),
            box(-186.951, 424.13, -169.694, 443.74),
            box(-177.166, 395.584, -169.244, 426.963),
            box(-128.115, 411.263, -118.979, 436.83),
            box(-128.721, 458.458, -119.243, 485.436),
            box(-77.364, 408.255, -42.891, 427.307),
            box(-68.418, 413.89, -30.197, 425.83),
            box(-53.722, 407.842, -44.762, 422.651),
            box(-55.184, 448.224, -27.611, 462.916),
            box(-55.171, 472.917, -27.41, 490.257),
            box(-64.61, 422.035, -55.718, 452.479),
            box(-62.752, 458.72, -53.671, 478.624),
            box(-76.26, 392.142, -62.111, 400.396),
            box(-73.767, 382.194, -69.16, 397.581),
            box(-152.232, 473.179, -133.786, 487.233),
            box(-156.443, 466.392, -119.727, 477.583),
            box(-82.469, 459.968, -72.662, 475.11),
            box(-164.365, 409.427, -139.5, 421.213),
            box(-163.12, 415.23, -128.781, 425.111),
        ]
    )


def reserve():
    return union_all(
        [
            STEPS.buffer(2.997),
            NOSE.buffer(4.62),
            THROUGH.buffer(4.38),
            box(-189.25, 431.433, -157.431, 462.371),
            box(-188.544, 489.053, -178.157, 503.91),
            box(-178.354, 396.735, -168.791, 404.213),
            *[g.buffer(1.234) for g in BRIDGES],
            box(-84.218, 454.418, -69.271, 479.061),
            box(-80.318, 414.214, -25.628, 425.798),
            box(-56.515, 447.148, -25.431, 465.34),
            box(-56.481, 469.11, -25.664, 492.521),
        ]
    )
