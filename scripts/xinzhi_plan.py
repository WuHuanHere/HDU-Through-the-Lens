"""Fourth building, distinct solids for the high ring and low wings.
The upper eaves span 72.6 m in plan. The eastern return measured from
0070 and the separated roof in the height study agree better with each
other than with the position of the mapped upper shell. Never apply a
whole-campus transformation to make this particular building fit.
"""

from dataclasses import replace

import numpy as np
from shapely import LineString, Polygon, box, union_all

GROUP = "30h · 信智楼 | Xinzhi"
OWNER = "r9743568"
BASE = "w700999811"
BASIS = "0197 and 0064, 0070 south plane and HDU 00,14. Relative heights and upper offset inferred. Hidden lower floor, inner court and roof equipment approximate."
W, E, S, N = -161.447, -88.839, 289.414, 360.648
WEST, EAST, SOUTH, NORTH = -148.611, -108.441, 307.334, 340.237
LOW = 10.754
TIERS = (LOW, 14.944, 19.794, 23.148, 27.672, 33.031)
HEIGHT = TIERS[-1]
DECK = 5.709
PLINTH = 0.099
EAST_WALL = -74.233
BADGE_Y = 303.918
WALL_S, WALL_N, WALL_H = 286.517, 309.102, 9.878
FOOT = -57.659
GATE = 316.563
ABUT = 340.861
PORTAL = 309.106
COURT = box(WEST, SOUTH, EAST, NORTH)
RING = box(W, S, E, N).difference(COURT)
LOW_NE = box(-89.229, ABUT, FOOT, 365.642)
LOW_N = Polygon(
    [
        (-178.427, 365.642),
        (-178.427, 349.715),
        (-161.018, 339.43),
        (-148.552, 339.43),
        (-148.552, 340.874),
        (-89.119, 340.874),
        (-89.119, 365.642),
    ]
)
LOW_SE = box(-108.913, WALL_S, EAST_WALL, WALL_N)
LOW_S = box(-148.946, 287.328, -108.804, 307.711)
LOW_SW = Polygon(
    [
        (-169.107, 286.372),
        (-148.863, 286.372),
        (-148.863, 307.692),
        (-162.033, 307.692),
        (-169.107, 302.444),
    ]
)
WINGS = union_all([LOW_NE, LOW_N, LOW_SE, LOW_S, LOW_SW])
# The east gallery and fan of steps have a footprint of their own, but
# do not include the open area below the western bridge as building mass.
APRON = box(-109.123, 309.021, EAST_WALL, 340.945)
PODIUM = WINGS.union(APRON)
WEST_PATH = "w1493378397"
DIAG = "w869019207"
NORTH_STEP = "w869019208"
UPPER = "w1032714648"
STAIR_IDS = (DIAG, NORTH_STEP)
TRACES = (*STAIR_IDS, UPPER, WEST_PATH)
RISE = (DECK - PLINTH) / 33


def walk(no, t):
    # At the lower step the diagonal walk is 8 m wide in plan.
    # The two flanks converge only where both reach the level landing.
    return (305.631 + 10.275 * t, 3.748) if no == 0 else (336.025 + 0.246 * t, 3.212)


def section(no, t):
    y, d = walk(no, t)
    return FOOT + t * (EAST_WALL - FOOT), y - d, y + d


def flights():
    gap = 1.874
    start = 0.0
    stride = (FOOT - EAST_WALL - 2 * gap) / 33
    for j in range(33):
        width = stride + (gap if j in (10, 21) else 0)
        yield start / (FOOT - EAST_WALL), (start + width) / (FOOT - EAST_WALL), PLINTH + (j + 1) * RISE
        start += width


def revise(f, t):
    if f.uid not in (OWNER, BASE):
        return f
    upper = f.uid == OWNER
    if upper:
        mapped = np.array(f.g.exterior.coords)
        assert abs(mapped[4, 0] + 75.7) < 0.1 and abs(mapped[4, 1] - S) < 0.025
        assert abs((E - W) - (mapped[4, 0] - mapped[3, 0])) < 0.67
        assert abs((N - S) - (mapped[0, 1] - S)) < 0.5 and len(f.g.interiors) == 1
    else:
        assert len(f.g.exterior.coords) == 12 and abs(f.g.bounds[2] + 40.24) < 0.1
    # Report only the projected portion exposed beside the ring. Both
    # vertical levels are generated from their complete profiles above.
    g = RING if upper else PODIUM.difference(RING)
    assert g.is_valid and g.geom_type in ("Polygon", "MultiPolygon")
    t.update(
        label="信智楼（4 教）" + (" · 环楼" if upper else " · 裙房"),
        storeys=7 if upper else 2,
        height_m=HEIGHT if upper else WALL_H,
        height_basis="Four rows of fins, recessed ribbon, two lower levels. South wall from 0070 and eastern return from 0197."
        if upper
        else "0197, radius of the two flights and intermediate landing inferred. Western plant decks and setbacks approximate.",
        correction="Shift upper shell west about 13 m relative to r9743568, retaining south alignment and span."
        if upper
        else "Resolve raised walk, open western arcade, courtyard and stepped planted roof independently of upper shell.",
        area_removed_m2=round(f.g.area - g.area, 3),
        reference="HDU 00,14. Local 0064,0070 (2024-10-29), 0197 (2024-11-17).",
        status="门前双阶、题名石墙和挑空层按照片重建。高度、进深与内院为推断，裙房台账面积仅计环楼投影之外的部分。",
    )
    return replace(f, g=g)


def ground(solids):
    # A real open passage under the western part of the ring.
    return solids.difference(RING.buffer(0.093)).union(PODIUM)


def trace(uid, g):
    if uid not in STAIR_IDS:
        return g
    raw = list(g.coords)
    assert len(raw) == 3 and abs(raw[0][0] + 75.9) < 0.12
    j = STAIR_IDS.index(uid)
    # Preserve the landing and square nodes and correct both joins.
    # The route turns on horizontal ground, clear of the first and last risers.
    high = walk(j, 1)[0]
    low = walk(j, 0)[0]
    return LineString(
        [
            raw[0],
            (EAST_WALL - 1.235, high),
            (EAST_WALL, high),
            (FOOT, low),
            (FOOT + 1.561, low),
            raw[1],
            raw[2],
        ]
    )


def plazas(paths):
    # The last 2 m at the meadow are paved in line with the stair edges.
    for i in range(2):
        x, a, b = section(i, 0)
        y = (303.318, 334.114)[i]
        paths.append(
            Polygon(
                [
                    (x - 0.297, a - 1.247),
                    (-38.752, y - 5.018),
                    (-38.752, y + 5.018),
                    (x - 0.297, b + 1.247),
                ]
            )
        )
    paths.extend(
        [
            box(-158.281, 308.389, -105.613, 341.145),
            box(-169.738, 306.274, -150.813, 311.71),
            box(-158.281, 307.013, -151.39, 340.678),
            box(-177.011, 337.013, -149.018, 340.928),
            box(-180.633, 348.129, -176.816, 367.793),
            box(-180.612, 365.189, -56.48, 369.142),
            box(-49.124, 279.505, -32.034, 365.667),
            box(-58.171, 335.196, -45.227, 341.07),
        ]
    )


def reserve():
    return box(-182.621, 277.017, -32.188, 371.621)
