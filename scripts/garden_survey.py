"""Optional local check on the southern reflecting garden.

The 0053 and 0054 views share a bundle with 0056. The relative reconstruction
has no absolute navigation. Use the long edges and footbridges of the U-shaped
pool to estimate a local 2D adjustment, independent of the campus datum. Do
not propagate it to the other buildings. All points remain estimates.
"""

import json
from pathlib import Path

import numpy as np
from crossview import register
from relative import ViewSet
from scipy.optimize import least_squares
from shapely import Point
from site_data import read
from xinren_west import ROOT, relative

pairs = [
    (530532, 1045, 812, 1730, 1040),
    (530877, 810, 1100, 1890, 1104),
    (531050, 532, 1196, 2450, 1180),
    (540705, 861, 1370, 2090, 1060),
]
marks = {
    "pool NW": [(307, 49), (371, 16), (405, 1), (282, 49)],
    "pool NE": [(751, 49), (885, 16), (866, 1), (774, 42)],
    "garden NW": [(350, 58), (415, 32), (438, 15), (324, 73)],
    "garden NE": [(701, 58), (826, 32), (818, 15), (733, 66)],
    "north west in": [(306, 123), (353, 122), (367, 112), (289, 221)],
    "north east in": [(728, 123), (861, 122), (860, 112), (800, 212)],
    "north west out": [(240, 123), (266, 122), (284, 112), (193, 222)],
    "north east out": [(805, 123), (950, 122), (941, 112), (878, 211)],
    "cross n": [(525, 98), (611, 88), (617, 76), (538, 165)],
    "cross s": [(508, 237), (574, 318), (566, 343), None],
    "south west out": [(97, 282), (16, 403), None, None],
    "south east out": [(916, 282), None, None, None],
    "south west in": [(198, 282), (148, 403), (104, 444), None],
    "south east in": [(812, 282), (1008, 403), (1018, 444), None],
    "circle w": [(472, 117), (550, 117), (554, 109), (483, 216)],
    "circle e": [(569, 117), (668, 117), (666, 109), (600, 215)],
    "shrub 1": [(419, 57), (499, 27), (515, 14), (411, 75)],
    "shrub 2": [(401, 77), (474, 51), (488, 37), (404, 99)],
    "shrub 3": [(394, 102), (456, 101), (468, 91), (387, 197)],
    "shrub 4": [(387, 119), (444, 128), (458, 119), (372, 236)],
    "shrub 5": [(379, 135), (430, 150), (435, 147), (370, 282)],
    "shrub 6": [(363, 155), (407, 180), (416, 181), (359, 339)],
    "shrub 7": [(354, 172), (391, 209), (392, 217), None],
    "shrub 8": [(337, 205), (350, 261), (355, 275), None],
    "shrub 9": [(332, 235), (335, 317), (317, 347), None],
    "shrub 10": [(307, 273), (282, 384), (274, 434), None],
    "step 1": [(309, 75), (367, 47), (389, 37), (285, 103)],
    "step 2": [(286, 106), (348, 96), (352, 82), (254, 175)],
    "step 3": [(259, 141), (282, 148), (296, 141), (217, 268)],
    "step 4": [(221, 187), (225, 203), (222, 229), None],
    "step 5": [(151, 244), (124, 311), (94, 346), None],
    "lawn s": [(507, 425), None, None, None],
}


def observations(ps):
    return {
        i: ((np.array(p) * d / w + [x, y]) * 1000 / 3840) for p, (i, x, y, d, w) in zip(ps, pairs) if p
    }


def bundle():
    ref, *_ = relative()
    with np.load(next(ROOT.glob("*-wide/study.npz")), allow_pickle=False) as data:
        q = ViewSet(data)
        convert, quality = register(ref, q, 0, 560000)
        pts = convert(data["xyz"])
        ok = (data["error"] < 1.83) & (data["length"] >= 3)
    return q, pts, ok, quality


def anchors():
    shapes = {f.uid: f.g for f in read()}
    water = shapes["w546241384"]
    v = np.array(water.exterior.coords)
    target = {
        key: v[i] for key, i in zip(("pool NW", "pool NE", "garden NW", "garden NE"), (7, 6, 2, 3))
    }
    for code, where in zip(
        ("w331501412", "w512993526", "w331501413", "w512993528"),
        ("north west", "north east", "south west", "south east"),
    ):
        line = shapes[code]
        mid = Point(line.coords[0 if "east" in where else -1])
        clip = line.intersection(water)
        if clip.is_empty:
            raise ValueError(code)
        pts = sorted(clip.coords, key=lambda p: mid.distance(Point(p)))
        target[where + " in"] = np.array(pts[0])
        target[where + " out"] = np.array(pts[-1])
    return target


def solve():
    q, c, ok, quality = bundle()
    observed = {k: observations(v) for k, v in marks.items()}
    ground = anchors()
    xyz = {}
    errors = {}
    for k, v in observed.items():
        if len(v) >= 2:
            xyz[k], e = q.meet(v)
            errors[k] = max(e.values())
    # Reject uncertain intersections. Select the dry paved side for elevation.
    mask = (
        ok
        & (c[:, 2] > -1.13)
        & (c[:, 2] < 1.57)
        & (c[:, 1] > 170)
        & (c[:, 1] < 274)
        & ((abs(c[:, 0] + 2.35) > 28) & (abs(c[:, 0] + 2.35) < 32))
    )
    level = np.median(c[mask, 2])
    useful = [k for k in ground if k in xyz and errors[k] < 3.68]

    def transform(data, pars):
        u, v, a, s = pars
        return (data[..., :2] @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])) * s + [
            u,
            v,
        ]

    def surface(k, h):
        return np.array([q.intersect(i, p, 2, h) for i, p in observed[k].items()]).mean(axis=0)

    def loss(pars):
        return np.array([transform(surface(k, level), pars) - ground[k] for k in useful]).ravel()

    sol = least_squares(loss, [1, 0, 0, 1], loss="soft_l1", f_scale=0.48)
    p = sol.x
    pts = {}
    for k, obs in observed.items():
        single = k not in xyz
        ref = surface(k, level)
        height = 0.098 if single else 0.098 + (xyz[k][2] - level) * p[3]
        xy = transform(ref if single or k in ground else xyz[k], p)
        pts[k] = dict(
            xyz=np.round([*xy, height], 3).tolist(),
            ground_xy=transform(ref, p).round(3).tolist(),
            observations={str(i): v.round(3).tolist() for i, v in obs.items()},
            max_error_px=None if single else round(float(errors[k]), 4),
            in_fit=k in useful,
            anchor=ground[k].round(3).tolist() if k in ground else None,
            offset_m=round(float(np.linalg.norm(xy - ground[k])), 4) if k in ground else None,
        )
    poses = {}
    for i, *_ in pairs:
        j = q.ids.index(i)
        a, b, z = q.R[j, 2]
        poses[str(i)] = np.round(
            [
                *transform(q.pos[j], p),
                0.098 + (q.pos[j, 2] - level) * p[3],
                np.arctan2(a, b) - p[2],
                np.arcsin(z),
                q.intr[j, 0] * 36 / 1600,
            ],
            6,
        ).tolist()
    return dict(
        source="Local 0053 and 0054. Relative bundle with 0056, Oct 29 2024. Width 1000 px.",
        warning="Unsurveyed. Pool and bridge sides registered to OSM. Heights are especially sensitive to occlusion and baseline. Values at z=grade include assumed coplanarity. Do not use for other buildings.",
        shared=quality,
        point_count=len(c),
        views=len(q.ids),
        grade_count=int(sum(mask)),
        median_grade_m=round(float(level), 4),
        similarity_xy=p.round(6).tolist(),
        median_offset_m=round(float(np.median(np.linalg.norm(sol.fun.reshape(-1, 2), axis=1))), 4),
        marks=pts,
        poses=poses,
    )


if __name__ == "__main__":
    d = solve()
    print(d["shared"], d["similarity_xy"], d["grade_count"], d["median_offset_m"], d["median_grade_m"])
    for k, t in d["marks"].items():
        print(k, t["xyz"], t["ground_xy"], t["max_error_px"], t["offset_m"])
    print(d["poses"])
    Path("data/metadata/garden-study.json").write_text(
        json.dumps(d, indent=2, ensure_ascii=False) + "\n"
    )
