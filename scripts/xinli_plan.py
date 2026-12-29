"""Xinli. Preserve the mapped SW and SE corners and courtyard, divide
the roof into two heights, step the south wall and blend the segments of
the north lantern. Upper storeys are on a plinth with partial lower lights.
"""

from dataclasses import replace

import numpy as np
from shapely import LineString, Polygon, box, union_all

OWNER = "w502268384"
GROUP = "30g · 信礼楼 | Xinli"
BASIS = "0197 and 0140, 2024. West stair towers and arc steps, roof recesses and disks photo-derived. Hidden elevations, fittings and courtyard ramps estimated."
FLOORS = (0.099, 2.634, 7.373, 12.079, 16.867, 21.474, 26.121, 30.865)
HIGH = 32.276
BACK = 22.29
CROWN = 27.492
FRONT = 45.754
HALL = 275.573
HEIGHT = 2.634
CANOPY = 8.083
STAIR_S = 252.391
STAIR_N = 293.682
TOWERS = [(39.514, STAIR_S, 49.304, 256.098), (39.291, STAIR_N, 48.849, 297.371)]
WEST = box(FRONT, 249.061, 60.854, 297.624)
ENTRY = box(FRONT - 2.79, 271.726, 52.294, 279.413)
GABLE = box(41.051, 237.51, 57.862, 249.212)
CENTRE = box(57.862, 238.277, 126.481, 260.527)
OUTER = box(126.481, 251.67, 130.488, 261.276)
GABLE_REAR = box(41.416, 248.146, 46.454, 252.86)
RISER = box(126.18, 254.976, 131.583, 259.581)
CENTRAL_A = box(61.305, 235.128, 82.241, 238.277)
CENTRAL_B = box(85.614, 235.128, 106.446, 238.277)
CLOSURE = box(60.48, 241.989, 61.28, 260.413)
GARDEN_LINK = box(102.73, 284.934, 124.514, 287.972)
NORTHEAST = box(124.514, 287.422, 131.751, 292.494)
SOUTH = union_all([GABLE, GABLE_REAR, CENTRE, CENTRAL_A, CENTRAL_B, OUTER, RISER, CLOSURE])
WINGS = union_all([WEST, SOUTH])
TERRACE = box(47.132, 295.14, 55.387, 298.876)
# Retaining a clear, recessed window slot between the top pair of roofs.
STEP = box(55.089, 284.541, 61.075, 297.885)
SOLID = union_all([WINGS, *[box(*p) for p in TOWERS], TERRACE, STEP])
LOW_PASS = box(39.744, 247.718, 45.758, 251.947)


def curves(x):
    # The upper ribbon follows the chord of the windowed wedge below.
    # The photos resolve the curve, not the actual radius.
    t = np.clip((np.asarray(x) - 55.129) / 70.311, 0.0, 1.0)
    return 297.531 + 0.527 * t + 7.102 * 4 * t * (1 - t)


NORTH = union_all(
    [
        Polygon(
            [
                (55.129, 286.668),
                (125.44, 287.504),
                *[(x, curves(x)) for x in np.linspace(125.44, 55.129, 49)],
            ]
        ),
        GARDEN_LINK,
        NORTHEAST,
    ]
)
SHAPE = SOLID.union(NORTH)
AXIS = "w331501394"


def axis(g):
    pts = list(g.coords)
    assert 287 < pts[11][1] < 288
    return LineString(
        [
            *pts[:11],
            (36.825, 304.098),
            (36.714, 297.414),
            (36.531, 291.363),
            (36.236, 289.106),
            (35.718, 287.635),
            *pts[12:],
        ]
    )


LANE = "w649184356"
WALK = "w649184355"
ALCOVE = box(35.839, 264.671, 47.285, 286.661)
EAST_GATE = box(82.279, 297.53, 99.601, 312.94)


def revise(f, t):
    if f.uid != OWNER:
        return f
    pts = list(f.g.exterior.coords)
    assert (
        len(pts) == 25
        and abs(pts[0][1] - 297.35) < 0.1
        and SHAPE.geom_type == "Polygon"
        and SHAPE.is_valid
    )
    t.update(
        label="信礼楼（3 教）",
        storeys=7,
        height_m=HIGH,
        height_basis="0140 east end bands, west transfer from 0197 and roof checks. Six upper rows and lower plinth. North outer screen lower. Higher blades.",
        correction="Split plinth, step the classroom front, trace the north curved clerestory, glass on the west and east stairs. Heights inferred.",
        area_removed_m2=round(f.g.area - SHAPE.area, 3),
        reference="Local 0140 (Nov 03), 0197 (Nov 17), 0064 (Oct 29) · 2024",
        status="两块圆牌和西面入口按照片重建。门厅内部、背院和北侧遮挡区参考同组楼体，未实测。",
    )
    return replace(f, g=SHAPE)


def path(g):
    line = list(g.coords)
    assert len(line) == 15 and abs(line[9][0] - 74.1) < 0.026
    # Map has two vertices ON the wall. The north porch needs a landing.
    return LineString(
        [
            *line[:6],
            (107.638, 314.291),
            (103.71, 312.178),
            (98.995, 311.541),
            (94.707, 311.668),
            (84.87, 311.73),
            (75.147, 310.765),
            *line[10:],
        ]
    )


def courtyards(plazas):
    plazas.extend(
        [
            ALCOVE,
            box(49.733, 315.542, 61.538, 318.651),
            EAST_GATE,
            box(35.574, 237.251, 43.139, 295.142),
            box(51.947, 306.087, 123.889, 309.961),
            box(85.511, 308.114, 98.648, 313.661),
            box(57.957, 265.856, 74.648, 282.926),
            box(123.633, 241.665, 134.318, 260.645),
            box(67.331, 278.388, 127.593, 288.911),
        ]
    )


def reserve():
    return union_all(
        [
            ALCOVE.buffer(1.8),
            EAST_GATE.buffer(2.841),
            box(30.71, 249.631, 45.474, 304.88),
            box(40.309, 291.009, 128.143, 318.996),
            box(151.21, 264.216, 169.83, 278.512),
            box(58.862, 262.92, 81.671, 283.154),
            box(123.72, 238.613, 137.625, 266.481),
            box(33.411, 245.873, 49.841, 252.638),
        ]
    )
