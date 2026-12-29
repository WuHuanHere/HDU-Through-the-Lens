"""Recheck two service courts from the user's 0203 alignment if available.
The hand-picked pixels in ONE and TWO use separate (x,y) crops at 3840.
Long-distance views close to the frame edge have weak depth constraints.
Use structural differences and visible tier counts. Retain map anchors.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import aligned

A = [(14, 2880, 760), (159, 2962, 776), (231, 2960, 766), (304, 3172, 774), (376, 3322, 772)]
B = [(376, 0, 678), (449, 286, 625), (521, 520, 628), (667, 914, 580)]
ONE = {
    "cornice": [(295, 210), (278, 201), (370, 221), (270, 231), (316, 260)],
    "riser west": [(457, 201), (441, 192), (546, 214), (451, 226), (507, 258)],
    "riser east": [(579, 201), (572, 192), (676, 215), (585, 228)],
    "riser left": [(406, 180), (394, 170), (492, 193), (396, 200), (454, 231)],
    "wing elevator sw": [(455, 263), (445, 257), (542, 279), (444, 294), (504, 328)],
    "arcade upper": [(317, 279), (302, 272), (396, 293), (288, 307), (336, 339)],
    "arcade under": [(310, 353), (296, 346), (390, 369), (285, 384), (327, 420)],
    "arcade foot": [(310, 405), (296, 398), (387, 418)],
    "west duct elbow": [(202, 158), (189, 149), (281, 169), (179, 176), (229, 199)],
    "south duct elbow": [(263, 189), (254, 178), (345, 198), (240, 205), (289, 233)],
    "balcony west": [(126, 68), (115, 58), (207, 74), (113, 78), (172, 96)],
    "north stair corner": [(262, 70), (251, 58), (352, 75), (263, 80), (334, 101)],
    "solar collector": [(517, 179), (506, 171), (607, 190), (524, 207)],
}
TWO = {
    "near left": [(8, 221), (32, 245), (62, 213), (103, 221)],
    "near right": [(544, 241), (507, 271), (486, 246), (460, 263)],
    "stair left": [(18, 181), (45, 206), (72, 176), (111, 187)],
    "first flue": [(166, 221), (176, 244), (188, 213), (207, 227)],
    "fourth flue": [(449, 223), (421, 250), (405, 225), (395, 245)],
    "far landing": [(441, 118), (430, 152), (434, 130), (449, 152)],
    "far vent": [(590, 106), (574, 140), (570, 119)],
    "entrance corner": [(611, 265), (572, 296), (549, 268)],
    "entrance foot": [(642, 385), (596, 408), (576, 376)],
}

TURN = [
    (14, [(489, 1486), (615, 1396), (703, 1396), (722, 1446)]),
    (159, [(559, 1473), (685, 1387), (754, 1387), (769, 1424)]),
]


def solve():
    q, cloud, *_ = aligned()

    def observations(plates, points):
        rows = {}
        for key, obs in points.items():
            a, d = q.meet({i: (u + x, v + y) for (i, x, y), (u, v) in zip(plates, obs)}, width=3840)
            rows[key] = {
                "relative_xyz_m": a.round(3).tolist(),
                "frames": list(d),
                "max_reprojection_px": round(float(max(d.values())), 2),
            }
        return rows

    bays = observations(B, TWO)
    edge = np.subtract(bays["near right"]["relative_xyz_m"], bays["near left"]["relative_xyz_m"])
    assert abs(edge[0] - 55.78) < 1 and abs(edge[2]) < 0.6
    counts = {}
    for name, x, y, w, l in [("B1", 96.74, 651.5, 58.7, 51.55), ("B17", -201.12, 652, 55.7, 58)]:
        a, b, z = cloud.T
        mask = (
            (abs(a - x - w * 0.5) < w * 0.5 + 3)
            & (abs(b - y - l * 0.5) < l * 0.5 + 4)
            & (z > 1)
            & (z < 31)
        )
        counts[name] = {
            "box_points": int(mask.sum()),
            "above_14m": int((mask & (z > 14)).sum()),
            "upper_quantiles_20_50_80": np.quantile(z[mask & (z > 14)], [0.2, 0.5, 0.8])
            .round(2)
            .tolist(),
        }
    return dict(
        source="0203-a",
        local="Same alignment as library_survey. Local sidewalk estimate 1.3 m above the reconstruction datum. Orthophoto control unavailable.",
        notes="Court points are intersections on one estimated plane at z=1.25. Only compare corresponding far kerb endpoints (indices 1 and 2). South facade baseline B17 has a local lateral discrepancy of about 7.5 m. Do not translate the OSM outline.",
        counts=counts,
        B1=observations(A, ONE),
        B17=bays,
        depot={
            i: [q.intersect(i, p, 2, 1.25, width=3840).round(2).tolist() for p in pixels]
            for i, pixels in TURN
        },
    )


if __name__ == "__main__":
    data = solve()
    print(data["counts"], data["depot"])
    Path("data/metadata/dining-study.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    )
