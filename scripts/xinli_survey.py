"""Local measurement of No. 3. No ground control. OSM width and wall axis
at the west, independently transferred scale from No. 1 in the east.
Store only sparse observations. Use 0064 as independent perspective images
because its disputed focal length does not permit metric triangulation.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import ROOT
from relative import ViewSet, unit
from site_data import read
from xinren_survey import TIMES, relative

OWNER = "w502268384"
crops = [(824, 986 / 710, 0, 0), (959, 1816 / 1060, 0, 0), (1093, 2, 480, 0), (1296, 2, 480, 140)]
measurements = {
    "n fin": [None, (478, 39), (444, 48), (422, 74)],
    "s fin": [(519, 39), (846, 54), (781, 52), (763, 59)],
    "n fin back": [None, (360, 40), (374, 49), (356, 71)],
    "s fin back": [(382, 40), (764, 55), (721, 53), (704, 58)],
    "s glass w": [None, (878, 22), (812, 24), (792, 32)],
    "s glass e": [None, (770, 24), (729, 25), (711, 33)],
    "n glass n": [None, None, (451, 16), (427, 42)],
    "n glass e": [None, None, (389, 19), (370, 42)],
    "n glass w": [None, None, (483, 17), (461, 42)],
    "s upper balcony": [(569, 106), (884, 100), (815, 89), (796, 94)],
    "n upper balcony": [(176, 95), (545, 101), (494, 94), (473, 118)],
    "s front": [(641, 109), (955, 99), (889, 89), (873, 86)],
    "disk": [(633, 260), (932, 210), (859, 180), (843, 178)],
    "s wall corner": [(583, 110), (898, 99), (831, 89), (814, 88)],
    "awning far": [(300, 601), (644, 436), (578, 355), (558, 359)],
    "awning n": [(376, 606), (691, 440), (611, 362), (590, 366)],
    "awning s": [(481, 562), (770, 418), (691, 346), (664, 342)],
    "sill": [(308, 540), (657, 393), (592, 326), (574, 326)],
    "foot S": [(423, 674), (726, 492), None, (628, 395)],
    "foot N": [(354, 705), (669, 515), None, (579, 418)],
    "s base": [(592, 611), (872, 456), None, (754, 378)],
    "n roof line": [(143, 128), (537, 113), (491, 107), (469, 127)],
    "s roof line": [(463, 111), (805, 114), (749, 102), (731, 103)],
    "n corner": [None, (270, 40), (325, 51), (309, 71)],
    "n return": [None, (277, 275), (311, 217), (298, 230)],
    "n turn": [None, None, (53, 183), (66, 167)],
    "n point": [None, None, (11, 128), (16, 121)],
    "n balcony": [None, (284, 363), (324, 281), (313, 294)],
    "n balcony2": [None, (295, 441), (333, 335), (319, 342)],
    "n slot": [None, (348, 195), (371, 145), (355, 153)],
    "n white band": [None, (496, 283), (455, 237), (432, 253)],
    "s white band": [(655, 433), (963, 336), (884, 278), (865, 278)],
    "n end": [None, None, (27, 195), (27, 177)],
}
rays = {
    k: {i: (np.array(p) * s + [x, y]) for p, (i, s, x, y) in zip(row, crops) if p}
    for k, row in measurements.items()
}

MARKS = {
    "lower SW": [(495, 120), (555, 121), (601, 121), (735, 139), (765, 152)],
    "lower SE": [(799, 175), (855, 198), (851, 229), (844, 300), (775, 325)],
    "SW slot": [(542, 128), (599, 132), (634, 139), (739, 163), (751, 179)],
    "main SW": [(549, 134), (605, 140), (639, 145), (741, 166), (750, 180)],
    "main mid": [(615, 146), (666, 154), (686, 164), (757, 202), (753, 220)],
    "main mid2": [(629, 149), (677, 159), (697, 170), (774, 209), (769, 225)],
    "main SE": [(708, 163), (758, 178), (760, 198), (789, 245), (752, 264)],
    "low wing west": [(727, 163), (779, 180), (783, 204), (810, 256), (771, 274)],
    "low wing east": [(817, 158), (883, 182), (907, 217), (945, 303), (890, 342)],
    "wing rear SE": [(836, 161), (905, 186), (925, 224), None, (894, 357)],
    "wing rear NE": [(847, 150), (925, 175), None, None, None],
    "east disk": [None, None, (863, 272), (868, 357), (804, 388)],
    "central plant": [(621, 118), (684, 119), (722, 129), (838, 174), (846, 189)],
    "north blade": [(592, 62), (676, 66), (767, 75), None, None],
    "south blade": [(522, 86), (588, 87), (646, 91), (798, 119), None],
    "west blade end": [(546, 89), (613, 92), (669, 99), (819, 127), None],
    "bridge": [(645, 74), (729, 82), (821, 95), None, None],
    "dish east": [(700, 131), (765, 145), (800, 162), None, (886, 231)],
    "dish west": [(673, 126), (739, 139), (775, 154), (892, 202), None],
    "stairs": [(782, 139), (849, 158), (870, 187), (920, 258), (886, 309)],
    "N se": [(884, 127), None, None, None, None],
}

# Corner picks on the early full images are refined in magnified windows.
# Coordinates are restored to the uncropped frame before fitting.
for column, (u, v, span, width), visible in [
    (
        0,
        (1856, 196, 1720, 1210),
        [
            (86, 202),
            (945, 354),
            (223, 225),
            (237, 241),
            (431, 274),
            (466, 282),
            (688, 322),
            (740, 323),
            (993, 308),
            (1045, 315),
            (444, 175),
            (662, 230),
            (619, 218),
            (970, 262),
        ],
    ),
    (
        1,
        (2100, 208, 1660, 1111),
        [
            (79, 185),
            (885, 390),
            (197, 215),
            (208, 229),
            (383, 273),
            (413, 283),
            (624, 337),
            (682, 344),
            (963, 344),
            (1013, 356),
            (425, 180),
            (645, 244),
            (569, 227),
            (942, 296),
        ],
    ),
    (
        2,
        (2300, 300, 1460, 1040),
        [
            (76, 133),
            (788, 441),
            (172, 174),
            (167, 193),
            (316, 255),
            (341, 268),
            (525, 350),
            (594, 366),
            (947, 402),
            (1006, 424),
            (426, 156),
            (646, 251),
            (577, 225),
            (922, 343),
        ],
    ),
    (
        3,
        (2780, 432, 1058, 918),
        [
            (137, 106),
            (508, 671),
            (184, 177),
            (154, 196),
            (218, 305),
            (234, 328),
            (323, 474),
            (401, 509),
            (872, 682),
            None,
            (502, 206),
            (710, 387),
            (653, 333),
            (849, 579),
        ],
    ),
    (
        4,
        (2890, 530, 950, 950),
        [
            (168, 79),
            (204, 772),
            (166, 165),
            (115, 186),
            (117, 319),
            (115, 351),
            (112, 526),
            (191, 575),
            (667, 836),
            (685, 903),
            (511, 226),
            (665, 467),
            (638, 396),
            (646, 705),
        ],
    ),
]:
    for k, p in zip(
        (
            "lower SW",
            "lower SE",
            "SW slot",
            "main SW",
            "main mid",
            "main mid2",
            "main SE",
            "low wing west",
            "low wing east",
            "wing rear SE",
            "central plant",
            "dish east",
            "dish west",
            "stairs",
        ),
        visible,
    ):
        if p:
            MARKS[k][column] = tuple(np.round((np.array(p) * span / width + [u, v]) / 4, 3))
pairs = {k: {i: p for i, p in zip(TIMES, row) if p} for k, row in MARKS.items()}

angles = [
    (14, 1, 1360, 338),
    (305, 756 / 850, 1352, 360),
    (597, 1, 1310, 448),
    (888, 900 / 1040, 1248, 666),
]
north = {
    "n fin": [(349, 133), (393, 182), (383, 199), (486, 284)],
    "s fin": [(551, 107), (629, 148), (618, 158), (814, 205)],
    "n glass n": [(354, 114), (400, 161), (388, 178), (492, 256)],
    "s glass w": [(572, 89), (652, 126), (641, 138), (848, 174)],
    "s front": [(635, 117), (723, 158), (712, 162), (947, 201)],
    "disk": [(613, 176), (698, 227), (688, 232), (911, 297)],
    "n upper": [(305, 123), (319, 169), (308, 182), (383, 247)],
    "s corner": [(589, 122), (669, 165), (659, 171), (873, 220)],
    "n front": [(59, 130), (62, 166), (57, 166), (53, 191)],
    "n plant": [(132, 111), (147, 145), (141, 141), (167, 160)],
    "n peak": [(119, 218), (129, 267), (130, 272), (140, 328)],
    "n side": [(77, 176), (85, 223), (79, 221), (77, 275)],
    "n plat": [(267, 224), (302, 282), (291, 289), (357, 402)],
    "n end": [(221, 85), (252, 116), (247, 109), (316, 103)],
    "n eastern plant": [(313, 66), (351, 92), (347, 88), (452, 74)],
    "n south side": [(344, 76), (386, 104), (384, 95), (499, 74)],
    "n south roof": [(466, 126), (526, 166), (518, 172), (669, 224)],
    "awning n": [(439, 294), (499, 365), (483, 378), (631, 507)],
    "awning s": [(478, 285), (540, 355), (542, 361), (700, 485)],
    "white block": [(563, 51), (643, 71), (631, 57), (835, 12)],
}
ref = {
    k: {i: (np.array(p) * s + [x, y]) for p, (i, s, x, y) in zip(row, angles) if p}
    for k, row in north.items()
}


def west():
    pts = np.array(next(f.g.exterior.coords for f in read() if f.uid == OWNER))
    with np.load(ROOT / "0197-a/study.npz", allow_pickle=False) as data:
        view = ViewSet(data)
        up = view.vertical()
        a, b = [view.meet(rays[label], 3840)[0] for label in ("s front", "n fin")]
        guide = pts[0] - pts[5]
        d = b - a
        horizontal = d - up * (d @ up)
        x0 = unit(np.cross(horizontal, up))
        dx, dy = unit(guide)
        # The north edge of the blade and the SW eave are the two ends
        # of the long west return. Heights checked separately against ground.
        x = x0 * dy + unit(horizontal) * dx
        scale = np.linalg.norm(guide) / np.linalg.norm(horizontal)
        trans = view.align(x, up, a, np.r_[pts[5], 32.18], scale)
        cloud = trans(data["xyz"])
        ok = (data["error"] < 1.6) & (data["length"] >= 3)
    X, Y, Z = cloud.T
    pool = ok & (X > -23) & (X < 30) & (Y > 292) & (Y < 347) & (Z > -0.92) & (Z < 1.32)
    ground = ok & (X > 27) & (X < 40) & (Y > 232) & (Y < 301) & (Z > -1.43) & (Z < 1.79)
    return view, dict(
        n=int(ok.sum()),
        frames=len(view.ids),
        axis_m=round(float(np.linalg.norm(guide)), 3),
        scale=round(float(scale), 6),
        input_ids=[5, 0],
        ground_n=int(sum(ground)),
        ground_m=np.round(np.quantile(Z[ground], [0.1, 0.5, 0.9]), 3).tolist(),
        square_n=int(sum(pool)),
        square_m=np.round(np.quantile(Z[pool], [0.1, 0.5, 0.9]), 3).tolist(),
        notes="Use the mapped return in plan. Adopt the eastern parapet height rounded down about 0.5 m after checking grade. The pool sample includes steps, water, edging and low planting. Not an independent control.",
    )


def east():
    q, cloud, good, _m, info = relative()
    a, b = [q.meet(pairs[k], 960)[0] for k in ("lower SW", "lower SE")]
    X, Y, Z = cloud.T
    wall = good & (X > 125.7) & (X < 128.7) & (Y > 244.3) & (Y < 255.9) & (Z > 2.78) & (Z < 32.71)
    edge = float(np.median(X[wall]))
    heights = {}
    for k, uv in zip(
        ("cap", "six", "five", "four", "three", "two", "one", "shoe", "disc"),
        [
            (121, 461),
            (132, 560),
            (98, 623),
            (86, 682),
            (72, 744),
            (65, 803),
            (56, 854),
            (37, 886),
            (197, 614),
        ],
    ):
        pix = np.array(uv) / 0.6 + [2890, 530]
        heights[k] = dict(
            uv=pix.round(2).tolist(), xyz=q.intersect(1116, pix, 0, edge, 3840).round(3).tolist()
        )
    return q, dict(
        upstream=info,
        span_m=round(float(np.linalg.norm(a - b)), 3),
        estimated_plane_x=round(edge, 4),
        n=int(sum(wall)),
        side_levels=heights,
        note="0140 east using scale from No.1. Do not overwrite the mapped western axis. East and west share an estimated parapet. Horizontal discrepancy distributed over classroom spans. Projected floor bands are approximate.",
    )


def record(q, points, width, m):
    poses = {}
    for frame in sorted(set(i for obs in points.values() for i in obs)):
        j = q.ids.index(frame)
        a, b, d = q.R[j, 2]
        poses[frame] = np.round(
            np.r_[q.pos[j], np.arctan2(a, b), np.arcsin(d), 18 * q.intr[j, 0] / q.intr[j, 1]], 7
        ).tolist()
    marks = {}
    for name, obs in points.items():
        if len(obs) < 2:
            continue
        p, e = q.meet(obs, width)
        marks[name] = dict(
            xyz=p.round(3).tolist(),
            max_px_w1000=round(max(float(v) for v in e.values()) * 1000 / width, 4),
            uv={f: (np.array(v) * 1000 / width).round(3).tolist() for f, v in obs.items()},
        )
    return dict(metrics=m, marks=marks, poses=poses)


def survey():
    a, x = west()
    b, y = east()
    return dict(
        host=OWNER,
        source="2024 · 0197 (Nov 17) west and 0140 (Nov 03) east. Northwest (Oct 29) is a single-frame check in each of four 0064 images. All picks normalised to width 1000 px except the side section (3840).",
        west=record(a, rays, 3840, x),
        east=record(b, pairs, 960, y),
        north={
            k: {f: (p * 1000 / 3840).round(4).tolist() for f, p in row.items()}
            for k, row in ref.items()
        },
    )


if __name__ == "__main__":
    item = survey()
    Path("data/metadata/xinli-study.json").write_text(
        json.dumps(item, indent=2, ensure_ascii=False) + "\n"
    )
    print(item["west"]["metrics"])
    print(item["east"]["metrics"])
