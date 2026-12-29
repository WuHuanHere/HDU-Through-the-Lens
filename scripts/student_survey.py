"""Dimensions from a frontal orbit. 1,000-wide manual observations.
No flight logs, survey control, recognisable individuals or mapped imagery.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import ROOT
from relative import ViewSet, unit

MARKS = {
    "flag": {
        14: (492, 140),
        118: (465, 150),
        170: (472, 154),
        222: (496, 156),
        274: (496, 156),
        326: (499, 158),
        430: (526, 157),
        534: (516, 157),
        638: (507, 150),
        742: (485, 148),
    },
    "west": {326: (35, 228), 430: (345, 210), 534: (518, 204), 638: (681, 203), 742: (848, 206)},
    "west opening": {
        326: (117, 239),
        430: (404, 222),
        534: (573, 218),
        638: (742, 219),
        742: (920, 225),
    },
    "left col": {326: (215, 340), 430: (477, 315), 534: (643, 314), 638: (820, 326)},
    "right col": {
        222: (48, 362),
        274: (211, 337),
        326: (348, 321),
        430: (595, 311),
        534: (770, 316),
        638: (977, 339),
    },
    "gate": {222: (102, 151), 274: (258, 148), 326: (393, 149), 430: (650, 146), 534: (847, 143)},
    "block plinth": {
        222: (124, 346),
        274: (275, 324),
        326: (404, 310),
        430: (648, 308),
        534: (832, 322),
    },
    "pylon L": {170: (139, 57), 222: (310, 64), 274: (442, 69), 326: (570, 65), 430: (848, 50)},
    "pylon R": {
        118: (97, 47),
        170: (244, 57),
        222: (400, 64),
        274: (526, 62),
        326: (654, 61),
        430: (955, 46),
    },
    "pylon plinth": {
        118: (31, 378),
        170: (181, 356),
        222: (334, 339),
        274: (453, 328),
        326: (570, 325),
        430: (824, 345),
    },
    "pylon soffit": {
        118: (100, 75),
        170: (245, 83),
        222: (399, 88),
        274: (526, 87),
        326: (651, 86),
        430: (948, 73),
    },
    "pylon inner": {
        118: (125, 336),
        170: (264, 322),
        222: (408, 310),
        274: (525, 302),
        326: (647, 305),
        430: (926, 329),
    },
    "portal left step": {
        14: (84, 388),
        118: (128, 377),
        170: (267, 362),
        222: (405, 348),
        274: (528, 343),
        326: (646, 347),
        430: (902, 368),
    },
    "portal postA": {
        170: (266, 284),
        222: (410, 280),
        274: (532, 281),
        326: (654, 281),
        430: (949, 301),
    },
    "portal postB": {
        14: (177, 297),
        118: (220, 294),
        170: (350, 286),
        222: (490, 281),
        274: (611, 281),
        326: (741, 284),
    },
    "portal postC": {
        14: (270, 288),
        118: (310, 286),
        170: (430, 283),
        222: (568, 281),
        274: (693, 282),
        326: (835, 292),
    },
    "portal postD": {
        14: (356, 282),
        118: (394, 283),
        170: (509, 281),
        222: (649, 282),
        274: (781, 287),
        326: (936, 301),
    },
    "portal end": {14: (405, 144), 118: (443, 146), 170: (560, 148), 222: (709, 147), 274: (855, 146)},
    "portal end base": {
        14: (404, 277),
        118: (445, 280),
        170: (560, 282),
        222: (703, 285),
        274: (841, 295),
    },
    "ramp head": {14: (454, 279), 118: (489, 284), 170: (600, 288), 222: (744, 294), 274: (884, 303)},
    "ramp lamp": {14: (497, 261), 118: (527, 263), 170: (638, 268), 222: (784, 273), 274: (925, 285)},
    "ramp foot": {14: (495, 351), 118: (529, 350), 170: (636, 354), 222: (775, 366), 274: (917, 383)},
    "aperture L": {14: (724, 195), 118: (763, 198), 170: (907, 204)},
    "aperture R": {14: (773, 196), 118: (815, 200), 170: (967, 207)},
    "east": {14: (858, 140), 118: (904, 142)},
    "west lamp": {
        118: (103, 288),
        170: (240, 278),
        222: (385, 268),
        274: (505, 259),
        326: (617, 260),
        430: (878, 273),
    },
    "west lamp base": {
        118: (110, 386),
        170: (245, 368),
        222: (387, 353),
        274: (501, 346),
        326: (614, 345),
        430: (873, 368),
    },
    "boulder": {
        170: (25, 374),
        222: (206, 347),
        274: (339, 330),
        326: (457, 322),
        430: (701, 321),
        534: (894, 338),
    },
    "sign7": {430: (262, 140), 534: (464, 137), 638: (649, 134), 742: (839, 130)},
    "corner7": {430: (323, 103), 534: (525, 100), 638: (711, 97), 742: (915, 96)},
    "foot7": {534: (518, 236), 638: (703, 235), 742: (904, 238)},
    "inner stairs": {
        14: (312, 432),
        118: (337, 424),
        170: (440, 419),
        222: (554, 414),
        274: (653, 416),
        326: (760, 426),
    },
    "stair end": {
        14: (351, 548),
        118: (367, 539),
        170: (449, 537),
        222: (552, 528),
        274: (632, 532),
        326: (707, 549),
    },
    "rail west": {
        222: (101, 469),
        274: (244, 431),
        326: (362, 411),
        430: (569, 406),
        534: (706, 398),
        638: (854, 412),
    },
    "lawn": {430: (244, 531), 534: (375, 492), 638: (482, 472), 742: (566, 461)},
}


def local():
    src = next(ROOT.glob("*-wide/component-3.npz"))
    with np.load(src, allow_pickle=False) as a:
        q = ViewSet(a)
        q.ids = [i - 2140000 for i in q.ids]
        marks = {}
        err = {}
        for name, pairs in MARKS.items():
            marks[name], err[name] = q.meet(pairs)
        return q, marks, err, a["xyz"], (a["length"] >= 3) & (a["error"] < 1.15)


# 0207 oblique reference, half-scale local crops. Only use points above
# the visibly static masonry. The flag itself is not a tie feature.
CUTS = {14: (940, 1240), 206: (840, 1300), 270: (700, 1400), 334: (590, 1530), 398: (460, 1630)}
HALL = {
    "flag": [(155, 49), (170, 68), (208, 66), (219, 73), (228, 118)],
    "flag base": [(160, 165), (178, 186), (216, 194), (229, 209)],
    "west": [(439, 32), (482, 35), (546, 28), (595, 14), (652, 36)],
    "west opening": [(464, 46), (503, 51), (570, 44), (620, 36), (680, 63)],
    "spire north": [(506, 40), (558, 51), (628, 53), (688, 62), (752, 115)],
    "spire east": [(503, 61), (551, 77), (623, 84), (678, 96), (744, 158)],
    "spire west": [(474, 65), (520, 81), (588, 87), (639, 102), (701, 165)],
    "brick joint": [(537, 55), (587, 66), (659, 64), (719, 68), (792, 112)],
    "roof bend": [(541, 93), (593, 111), (667, 118), (728, 134), (802, 198)],
    "end": [(68, 217), (64, 269), (75, 313)],
    "lampW": [(236, 82), (263, 93), (311, 89), (337, 90), (362, 123)],
    "lampW foot": [(239, 132), (267, 137), (315, 140), (341, 142), (368, 184)],
    "east stairs": [(198, 146), (225, 165), (268, 170), (289, 182), (308, 234)],
    "west stairs": [(125, 186), (151, 214), (184, 227), (193, 253)],
    "ridge": [(661, 252), (749, 302), (869, 341)],
    "north west": [(973, 164), (1071, 200)],
    "hall ridge west": [(861, 140), (953, 167), (1060, 185)],
    "hall ridge south": [(499, 214), (549, 264), (617, 309)],
    "hall ridge back": [(678, 95), (748, 117), (841, 129), (946, 146), (1046, 228)],
    "hall ridge inner": [(720, 263), (807, 329)],
    "arc corner": [(248, 197), (265, 249), (299, 294)],
    "wing corner": [(815, 295), (939, 390)],
}


def overhead():
    from crossview import main

    q, points, accuracy = main()
    readings = {}
    for name, images in HALL.items():
        uv = {2070000 + k: (x + u * 2, y + v * 2) for (k, (x, y)), (u, v) in zip(CUTS.items(), images)}
        p, err = q.meet(uv, 3840)
        readings[name] = p, max(err.values())
    return readings, q, points, accuracy


def orbit():
    """Tie just the span of the two end walls to the matching OSM corners.
    The seventh building, western portal, aperture, pole and road are checks.
    These are two selected map anchors, not survey control."""
    from scipy.optimize import least_squares
    from site_data import read

    site = next(f.g for f in read() if f.uid == "w502268395")
    a = np.array(site.exterior.coords[0])
    b = np.array(site.exterior.coords[6])
    assert np.linalg.norm(a - [199.944, 521.976]) < 0.01 and np.linalg.norm(b - [273.69, 511.57]) < 0.01
    q, marks, err, raw, keep = local()
    up = q.vertical()
    delta = marks["east"] - marks["gate"]
    axis = unit(delta - up * (delta @ up))
    direction = unit(b - a)
    east = direction[0] * axis - direction[1] * np.cross(up, axis)
    scale = np.linalg.norm(b - a) / np.linalg.norm(delta - up * (delta @ up))
    tr = q.align(east, up, marks["gate"], np.r_[a, 15.39], scale)
    cloud = tr(raw)
    p = {k: tr(v) for k, v in marks.items()}
    X, Y, Z = cloud.T
    R = np.hypot(X - 232, Y - 481)
    good = keep & (Y > 480) & (R > 12) & (R < 39.47) & (Z < 1.34) & (Z > -0.79)

    def cost(par):
        x, y, base, rise, r, d = par
        radius = np.hypot(X - x, Y - y)
        return (base + np.clip((radius - r) / d, 0, 1) * rise - Z)[good]

    fit = least_squares(cost, [232, 481, -0.55, 1.25, 18, 10], loss="cauchy", f_scale=0.089)
    x, y, base, rise, r, d = fit.x
    ground = base + rise
    for block in [q.pos, cloud]:
        block[:, 2] -= ground
    for point in p.values():
        point[2] -= ground

    def circle(names):
        obs = np.array([p[k][:2] for k in names])
        search = least_squares(
            lambda par: np.linalg.norm(obs - par[:2], axis=1) - par[2], [232, 487, 43]
        )
        return dict(
            features=names,
            xy_radius_m=search.x.round(3).tolist(),
            radial_delta_m=search.fun.round(3).tolist(),
        )

    data = dict(
        basis="2024-11-17 / 0214 / wide component 3. Recover upright from horizon and align two points on w502268395. Grade is the outer sector fit. Only a relative visual model.",
        width_px=1000,
        views=len(q.ids),
        points=len(raw),
        scale=float(scale),
        anchor_span_m=float(np.linalg.norm(b - a)),
        orientation="east and north at the local site origin",
        grade="outer court",
        observations={
            k: dict(
                xyz_m=p[k].round(3).tolist(),
                max_error_px=round(float(max(err[k].values())), 3),
                n=len(err[k]),
            )
            for k in p
        },
        lawn=dict(
            centre_m=[float(x), float(y)],
            step_m=float(rise),
            radial_domain_m=[float(r), float(r + d)],
            samples=int(good.sum()),
            median_p80_abs_m=np.quantile(abs(fit.fun), [0.5, 0.8]).round(4).tolist(),
            cauchy_scale_m=0.089,
            note="Continuous ramp used to estimate total height. Five grass bands and intermediate breaks interpreted separately.",
        ),
        front=circle(
            [
                "gate",
                "east",
                "portal end",
                "aperture L",
                "aperture R",
                "portal postB",
                "portal postC",
                "portal postD",
            ]
        ),
        west=circle(["west", "left col", "right col", "block plinth"]),
        warning="Some marks disagree across views. Never use these as geographic control. End points/risers weakly constrained; do not transfer an isolated height or a residual directly into the model.",
    )
    return q, p, cloud, data


def report():
    from site_data import read

    read207, q207, cloud207, reg = overhead()
    q, p, cloud, d = orbit()
    d["alternate"] = dict(
        source="0207 joined through 0203 / library. Different ground datum. Half-scale crop marks stored in scripts/student_survey.py. Low baseline and occlusions affect depth.",
        registration=reg,
        observations={
            k: dict(xyz_m=v.round(2).tolist(), max_error_at_4k_px=round(float(r), 2))
            for k, (v, r) in read207.items()
        },
    )
    check = next(f.g for f in read() if f.uid == "w362975664")
    v = np.array(check.exterior.coords[23])
    d["check_at_7"] = dict(map=v.round(3).tolist(), delta_xy_m=(p["corner7"][:2] - v).round(3).tolist())
    return d


if __name__ == "__main__":
    data = report()
    print(data["lawn"], data["check_at_7"], data["front"])
    Path("data/metadata/student-study.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    )
