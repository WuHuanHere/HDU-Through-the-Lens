"""Local, optional measurement of the fourth building. No footage shipped.
Residuals measure internal agreement. A sparse selection of video observations
is enough to solve the review cameras offline. Do not extend either local frame
to other blocks. 0064 is used for perspective only.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import ROOT
from relative import ViewSet
from xinli_survey import west
from xinyi_survey import solution

EIMGS = [
    (14, 2150 / 1170, 1600, 0),
    (419, 2, 1940, 0),
    (486, 2, 1820, 0),
    (554, 2, 1520, 0),
    (621, 1280 / 685, 2560, 0),
    (689, 1140 / 620, 2700, 0),
]
EAST = {
    "se shoulder": [(73, 23), (65, 16), (236, 18), (585, 18), (269, 19), (450, 20)],
    "se edge": [(75, 146), (65, 129), (229, 130), (576, 135), (254, 152), (429, 164)],
    "se head": [(79, 186), (65, 163), (231, 166), (574, 170), (249, 194), (420, 209)],
    "se opening": [(310, 34), (285, 22), (459, 24), (823, 22), (547, 24), None],
    "se bottom": [None, None, None, None, None, None],
    "end of fins": [(294, 253), (263, 228), (430, 233), (780, 247), (483, 279), None],
    "glass bridge south": [(407, 256), (372, 233), (545, 241), (910, 257), (636, 298), None],
    "glass bridge bottom": [(405, 302), (370, 275), (541, 285), (902, 300), (626, 347), None],
    "glass bridge north": [(725, 261), (688, 243), (883, 254), None, None, None],
    "end of bridge": [(720, 314), (681, 296), (876, 309), None, None, None],
    "wall se": [None, (5, 289), (123, 300), (446, 306), (86, 339), (213, 363)],
    "wall ne": [(257, 342), (216, 312), (370, 318), (696, 334), (359, 379), (503, 420)],
    "badge": [(194, 349), None, (312, 325), (635, 336), (291, 386), (429, 418)],
    "v slot": [None, (93, 307), (248, 312), (570, 323), (219, 359), (352, 392)],
    "north shoe": [None, (214, 360), (366, 370), (695, 389), (351, 444), (495, 491)],
    "south base": [None, None, None, (440, 391), (79, 430), (201, 465)],
    "south knee": [None, None, None, (464, 479), (40, 544), (138, 570)],
    "shoe 2": [None, None, (270, 490), None, (172, 584), (250, 611)],
    "post": [(395, 362), (356, 342), (524, 350), (878, 370), (592, 430), None],
    "column": [(396, 306), (360, 278), (529, 288), (888, 304), (610, 352), None],
    "north stair start": [(558, 553), (490, 521), (630, 539), None, None, None],
    "n steps crest": [(600, 385), (554, 362), (727, 376), None, None, None],
    "n stair foot": [(681, 557), (624, 525), (756, 544), None, None, None],
    "n grass": [(713, 437), (646, 408), (796, 432), None, None, None],
    "cross passage": [(690, 380), (650, 355), (829, 368), None, None, None],
    "gap": [(343, 410), (254, 372), (412, 379), (743, 391), (402, 447), (558, 496)],
}
east = {
    k: {i: np.array(p) * s + [x, y] for p, (i, s, x, y) in zip(v, EIMGS) if p} for k, v in EAST.items()
}

imgs = [(14, 1360 / 1010, 1920, 548), (597, 1612 / 960, 1870, 780), (888, 1710 / 1050, 1996, 1290)]
marks = {
    "NE cap": [(498, 193), (568, 301), None],
    "NW cap": [(827, 97), (877, 150), None],
    "SE cap": [(61, 99), (102, 140), (66, 198)],
    "SW cap": [(355, 24), (394, 27), (475, 0)],
    "NE down": [(484, 380), (549, 485), None],
    "NW down": [(807, 255), (850, 309), None],
    "SE down": [None, (99, 289), (64, 389)],
    "NE balcony": [(492, 276), (559, 384), None],
    "NW balcony": [(820, 170), (868, 217), None],
    "SE balcony": [(63, 171), (99, 204), (64, 287)],
    "NE head": [(490, 300), (554, 408), None],
    "NW head": [(815, 192), (861, 239), None],
    "SE head": [(63, 190), (100, 223), (66, 313)],
    "Court NE": [(517, 145), (579, 216), (819, 423)],
    "Court NW": [(652, 89), (701, 155), (978, 274)],
    "Court SW": [(416, 62), (449, 92), (558, 102)],
    "Court SE": [(261, 98), (308, 144), (372, 207)],
    "wing NE": [(594, 431), (677, 564), None],
    "wing chamfer": [(672, 403), (751, 518), None],
    "wing base": [(663, 475), (746, 579), None],
    "wing SE": [(672, 404), (751, 520), None],
    "rear NW": [(872, 272), (918, 325), None],
    "rear C": [(802, 298), (857, 359), None],
    "rear shoe": [(796, 364), (848, 424), None],
    "rear corner": [(744, 295), (799, 348), None],
    "rear end": [(868, 333), (912, 380), None],
    "notch": [(600, 161), (661, 257), None],
    "annex": [(563, 78), (616, 129), (849, 211)],
    "service": [(217, 75), (257, 116), (292, 169)],
}
obs = {
    k: {i: np.array(p) * s + [x, y] for p, (i, s, x, y) in zip(v, imgs) if p} for k, v in marks.items()
}


SOUTH = {
    "outboard": [(777, 108), (828, 74)],
    "opening edge": [(452, 164), (548, 106)],
    "return": [(553, 144), (633, 93)],
    "join": [(436, 89), (540, 53)],
    "return top": [(542, 75), (628, 44)],
    "low": [(0, 292), (0, 211)],
    "high": [(0, 236), (0, 168)],
}


def pose(q, i):
    j = q.ids.index(i)
    d = q.R[j, 2]
    return np.r_[
        q.pos[j],
        np.arctan2(d[0], d[1]),
        np.arcsin(d[2]),
        18 * q.intr[j, 0] / q.intr[j, 1],
        np.arcsin(q.R[j, 0, 2]),
    ]


def derive():
    q, info = west()
    with np.load(ROOT / "0197-a/study.npz", allow_pickle=False) as s:
        raw = ViewSet(s)
        ok = (s["length"] >= 3) & (s["error"] < 1.62)
        xyz = q.pos[0] + info["scale"] * (s["xyz"] - raw.pos[0]) @ raw.R[0].T @ q.R[0]
    x, y, z = xyz.T
    # Use the local southeast vertical, spanning 23 m. The orientation
    # and Z datum are not ground control. Archive the face and grade bands
    # in the original frame, then use a separate similarity for review.
    a = ok & (x < -35) & (x > -111) & (y > 277) & (y < 372)
    bands = {
        "outer": a & (x > -98) & (x < -94) & (z > 17) & (z < 36) & (y > 286) & (y < 356),
        "stone": a & (x > -81) & (x < -78.51) & (y > 282) & (y < 305.16) & (z > 4) & (z < 11),
        "grade": a & (x > -47) & (x < -38) & (z > 0.67) & (z < 1.32),
    }
    centres = {}
    for k, mask in bands.items():
        u = z if k == "grade" else x
        centres[k] = dict(
            n=int(mask.sum()), band_m=np.quantile(u[mask], [0.1, 0.5, 0.9]).round(4).tolist()
        )
    x0, y0, z0, az, scale = -94.771485, 284.547642, 0.866565, -0.00892768, 0.940106
    c, d = np.cos(az), np.sin(az)

    def trans(v):
        return (v - [x0, y0, z0]) @ np.array([[c, d, 0], [-d, c, 0], [0, 0, 1]]) * scale + [
            -88.797,
            289.414,
            0,
        ]

    def start(i):
        op = pose(q, i)
        return np.r_[trans(op[:3]), op[3] - az, op[4:]].round(7).tolist()

    marks = {}
    for k, raws in east.items():
        if len(raws) < 2:
            continue
        p, e = q.meet(raws, 3840)
        marks[k] = dict(
            uv={j: v.round(3).tolist() for j, v in raws.items()},
            local=p.round(3).tolist(),
            xyz=trans(p).round(3).tolist(),
            worst_px=round(float(max(e.values())), 2),
            use=bool(max(e.values()) < 9.1),
        )
    ret = dict(
        source="Local 0197, HDU, 2024-11-17",
        info=info,
        bands=centres,
        marks=marks,
        transform=[x0, y0, z0, az, scale],
        poses={j: start(j) for j, *_ in EIMGS},
    )
    u, xyz, good, info = solution()
    rays = {}
    for k, pts in SOUTH.items():
        raws = {14: np.array(pts[0]) * 1212 / 885, 456: np.array(pts[1]) * 1440 / 924 + [144, 0]}
        meets = [u.intersect(j, xy, 1, 289.414, 3840) for j, xy in raws.items()]
        rays[k] = dict(
            uv={j: v.round(3).tolist() for j, v in raws.items()},
            intersections=np.round(meets, 3).tolist(),
        )
    for i, sx, sy in [(14, 1212 / 885, 0), (456, 1440 / 924, 144)]:
        for k, pix in (
            [(f"ridge {i}", (7, 51)), (f"lip {i}", (10, 134))]
            if i == 14
            else [(f"ridge {i}", (4, 29)), (f"lip {i}", (0, 104))]
        ):
            uv = np.array(pix) * sx + [sy, 0]
            rays[k] = dict(
                uv={i: uv.round(3).tolist()},
                intersections=[u.intersect(i, uv, 1, 289.414, 3840).round(3).tolist()],
            )
    return dict(
        host="r9743568 + w700999811",
        width=3840,
        warning="Estimated. 0070 from No. 2 south on mapped line. 0197 locally re-scaled from No. 3. Test marks do not constitute independent control. 0064 evaluated as individual photographs.",
        east=ret,
        south=dict(
            source="0070 local, HDU, 2024-10-29",
            info=info,
            marks=rays,
            poses={i: pose(u, i).round(7).tolist() for i in (14, 456)},
        ),
        rear=dict(
            source="0064 local, HDU, 2024-10-29",
            marks={k: {j: v.round(3).tolist() for j, v in m.items()} for k, m in obs.items()},
        ),
    )


if __name__ == "__main__":
    data = derive()
    print(data["east"]["bands"])
    for k, v in data["south"]["marks"].items():
        print(k, v["intersections"])
    Path("data/metadata/xinzhi-study.json").write_text(json.dumps(data, indent=2) + "\n")
