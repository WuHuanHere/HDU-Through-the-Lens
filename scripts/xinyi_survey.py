"""Optional private 0070 measurement of Xinyi, south and western quadrangles.

Use the rectified horizontal ridges of repeated facade planes to transfer
scale between opposing OSM wings. An independent, mapped building to their
north is used as a check and does not influence the fit. The span, eaves and
slope of the ground are approximate. The reconstruction lacks GNSS control.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import ROOT
from relative import ViewSet, unit
from scipy.optimize import least_squares
from site_data import read

TIMES = [14, 456, 646, 772, 1025]
OWNER = "w502268386"
MARKS = {
    "mid SW": [(588, 442), (379, 410), (230, 349), (198, 310), (121, 250)],
    "mid SE": [(786, 297), (685, 305), (572, 292), None, None],
    "mid upper SW": [(550, 345), (386, 319), (263, 272), (245, 242), (178, 198)],
    "mid upper SE": [(761, 223), (697, 231), None, None, None],
    "mid high NW": [(314, 292), None, None, None, None],
    "mid stair W": [(395, 326), (245, 281), (161, 226), (162, 207), (124, 162)],
    "mid stair E": [(438, 337), (264, 292), (166, 237), (167, 213), (131, 165)],
    "mid stair roof": [(448, 315), (282, 276), (182, 225), (179, 195), (137, 155)],
    "mid stair back": [(536, 275), (392, 250), (289, 212), (278, 190), (219, 155)],
    "mid north blade": [(380, 295), (227, 251), (148, 200), (158, 171), (131, 132)],
    "mid threshold": [(456, 570), (302, 518), (209, 440), (205, 393), None],
    "mid roof car": [(607, 219), (544, 212), (483, 194), (474, 183), (412, 166)],
    "mid PV": [(648, 225), (588, 222), (513, 207), None, (434, 180)],
    "mid east fin": [(665, 74), (622, 75), (566, 69), (559, 68), (472, 82)],
    "mid east front": [(754, 85), (689, 92), (609, 80), (581, 85), (480, 82)],
    "mid east head": [(747, 218), (680, 220), (600, 212), None, None],
    "mid roof return": [(581, 115), (561, 108), (531, 97), (545, 93), None],
    "mid east NW": [(755, 34), (801, 38), (815, 40), (845, 51), (805, 67)],
    "mid east NE": [(806, 44), (849, 45), (850, 53), (873, 67), (809, 78)],
    "south stair SW": [(1049, 205), (850, 229), (607, 223), (487, 212), None],
    "south stair SE": [(1117, 209), (899, 240), (634, 237), (490, 232), None],
    "south blade near": [(1111, 190), (914, 220), (654, 216), (520, 214), (250, 185)],
    "south blade far": [(1144, 154), (1004, 192), (781, 205), (651, 204), (374, 184)],
    "south upper SW": [None, (1097, 332), (768, 346), (573, 341), (206, 298)],
    "south vent": [None, (1079, 275), (770, 283), (581, 280), (223, 244)],
    "south west threshold": [(1021, 547), (849, 601), (627, 594), (515, 569), None],
    "south slab low": [None, (1012, 653), (733, 654), (583, 663), (278, 580)],
    "court star": [None, (763, 613), (528, 584), (426, 550), (236, 479)],
    "north low SW": [(64, 247), (94, 193), (135, 145), (205, 127), (250, 102)],
    "north low SE": [(377, 160), (403, 140), (425, 122), (466, 118), (472, 98)],
    "north tall left": [(254, 71), (327, 57), (384, 37), (448, 38), None],
    "north blade": [(334, 41), (374, 30), (405, 15), None, (471, 10)],
    "north tower": [(614, 63), (688, 67), (723, 70), (785, 71), (806, 72)],
    "north disk": [(43, 266), None, None, None, None],
}


def solution():
    own = next(f.g for f in read() if f.uid == OWNER)
    mapped = np.array(own.exterior.coords)
    south = mapped[[24, 25], 1].mean()
    north = mapped[[3, 6], 1].mean()
    west = mapped[[23, 24], 0].mean()
    with np.load(ROOT / "0070-a/study.npz", allow_pickle=False) as src:
        q = ViewSet(src)
        z = q.vertical()
        x = q.R[-1, 0]
        near = q.align(unit(x - z * (x @ z)), z, q.pos[-1], [0, 0, 43], 9.0)
        good = (src["error"] < 1.65) & (src["length"] >= 3)
        cloud = near(src["xyz"])
    # Starting windows are in the arbitrary local coordinate system.
    x, y, h = cloud.T
    ys = 0.071 * x + 0.9975 * y
    xs = 0.9975 * x - 0.071 * y
    mask_s = good & (abs(ys - 43.8) < 0.74) & (xs > -27.2) & (xs < 19.3) & (h > 3)
    mask_n = good & (abs(ys - 122.12) < 0.91) & (xs > -55) & (xs < -13) & (h > 2)
    mask_w = good & (abs(xs + 27.5) < 0.74) & (ys > 44) & (ys < 55.9) & (h > 1)

    def diffs(v):
        a, u, o, p = v
        c, d = np.cos(a), np.sin(a)
        v = u * (x * d + y * c) + p
        e = u * (x * c - y * d) + o
        return v[mask_s] - south, v[mask_n] - north, e[mask_w] - west

    fit = least_squares(
        lambda v: np.concatenate(diffs(v)), [0.071, 1.214, -94, 89], loss="soft_l1", f_scale=0.093
    )
    a, u, o, p = fit.x
    second = q.align(
        np.array([np.cos(a), -np.sin(a), 0.0]),
        np.array([0.0, 0.0, 1.0]),
        np.zeros(3),
        np.array([o, p, 0]),
        u,
    )
    out = second(cloud)
    X, Y, Z = out.T
    grade = good & (X > -187) & (X < -138) & (Y > 91) & (Y < 204) & (Z > -1.4) & (Z < -0.109)
    shift = 0.074 - np.median(Z[grade])
    out[:, 2] += shift
    q.pos[:, 2] += shift
    other = next(f.g for f in read() if f.uid == "r9743568")
    check_y = np.mean(np.array(other.exterior.coords)[[3, 4], 1])
    check = good & (X > -147.0) & (X < -78) & (abs(Y - check_y) < 2.86) & (Z > 3.4)
    note = dict(
        views=len(q.ids),
        points=len(out),
        accepted=int(sum(good)),
        wall_ids=[24, 25, 3, 6, 23, 24],
        facade_span_m=round(float(north - south), 3),
        wall_groups=[len(t) for t in diffs(fit.x)],
        wall_residuals_m=[np.quantile(np.abs(t), [0.5, 0.9]).round(4).tolist() for t in diffs(fit.x)],
        transform=fit.x.round(8).tolist(),
        grade_candidates=int(sum(grade)),
        grade_shift_m=round(float(shift), 4),
        check=dict(
            host="r9743568",
            indices=[3, 4],
            n=int(sum(check)),
            offset_y_m=np.quantile(Y[check] - check_y, [0.1, 0.5, 0.9]).round(3).tolist(),
        ),
    )
    return q, out, good, note


def measure():
    q, xyz, ok, note = solution()
    marks = {}
    for label, row in MARKS.items():
        pick = {t: p for t, p in zip(TIMES, row) if p}
        if len(pick) < 2:
            continue
        pos, eps = q.meet(pick, 1200)
        e = max(eps.values())
        marks[label] = dict(
            xyz=pos.round(4).tolist(), uv=pick, worst_px=round(float(e), 3), use=bool(e < 5.5)
        )
    poses = {}
    for j in TIMES:
        i = q.ids.index(j)
        d = q.R[i, 2]
        poses[j] = (
            np.r_[q.pos[i], np.arctan2(d[0], d[1]), np.arcsin(d[2]), 18 * q.intr[i, 0] / q.intr[i, 1]]
            .round(7)
            .tolist()
        )
    return dict(
        host=OWNER,
        source="Local 0070, HDU, 2024-10-29",
        width=1200,
        warning="Approximate. Wall axes transferred from the OSM outline. No control survey. The western drive sets local grade, not elevation. Marks are from the same sequence as the shape analysis.",
        metrics=note,
        marks=marks,
        poses=poses,
    )


def east_faces():
    from garden_survey import bundle

    q, *_ = bundle()
    # 0059 and 0053 cover the southeast return. Do not transfer their scale
    # to the rest of the block. The cameras use three resolutions.
    ids = [590641, 590850, 530359, 530532]
    obs = {
        "outer cap": [(432, 325), (294, 423), (269, 191), (175, 337)],
        "inner cap": [(391, 322), (241, 425), (179, 181), (63, 324)],
        "annex gutter": [(399, 354), (252, 472), (204, 242), (89, 402)],
        "inner back": [(402, 312), (264, 401), (224, 165), (130, 297)],
        "glass": [(430, 334), (293, 437), (267, 206), (170, 359)],
        "disk": [(439, 344), (304, 440), (292, 223), (210, 373)],
        "east S": [(338, 241), (196, 317), (128, 54), (47, 176)],
        "east M": [(391, 198), (277, 255), (278, 25), (242, 140)],
        "east N": [(421, 190), (313, 239), (343, 37), (320, 150)],
        "east return": [(429, 189), (322, 239), (358, 35), (341, 147)],
        "mid E": [(395, 254), (277, 313), (287, 113), (249, 234)],
        "mid S": [(382, 265), (258, 329), (256, 126), (201, 248)],
    }
    rows = {}
    for key, raw in obs.items():
        pick = {f: np.array(pt) / w for f, w, pt in zip(ids, [1.2, 1, 1.2, 1.2], raw)}
        p, e = q.meet(pick)
        rows[key] = dict(
            xyz=p.round(3).tolist(),
            uv={j: t.round(4).tolist() for j, t in pick.items()},
            worst_px=round(float(max(e.values())), 3),
            use=bool(max(e.values()) < 4.6),
        )
    poses = {}
    for j in ids:
        i = q.ids.index(j)
        d = q.R[i, 2]
        poses[j] = (
            np.r_[q.pos[i], np.arctan2(d[0], d[1]), np.arcsin(d[2]), 18 * q.intr[i, 0] / q.intr[i, 1]]
            .round(7)
            .tolist()
        )
    return dict(
        source="0053, 0059 / relative orientation via 0056",
        poses=poses,
        marks=rows,
        width=1000,
        warning="The detection of the extension was cross-checked against the canal edge and east face of the opposite building. Its extent remains approximate. Use only for Xinyi east walls. The 0070 section of the wide reconstruction has excessive drift and was excluded.",
    )


if __name__ == "__main__":
    result = measure()
    result["east"] = east_faces()
    print(result["metrics"])
    for label, v in result["marks"].items():
        print(label, np.round(v["xyz"], 2), v["worst_px"])
    Path("data/metadata/xinyi-study.json").write_text(json.dumps(result, indent=2) + "\n")
