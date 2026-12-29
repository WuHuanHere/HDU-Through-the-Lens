"""No. 1 / local 0140. Register at two NE roof returns only. Height gauge from
points beside the road. The bridge span and landing levels use separate picks
read in original 3840 px-wide frames. Poses and pictures remain private.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import ROOT
from plane_support import grayscale, support
from relative import ViewSet, unit
from site_data import read

OWNER = "w502268385"
SOURCE = "0140"
TIMES = [14, 320, 565, 932, 1116]
# Image width 1000. None = not identifiable in the frame.
MARKS = {
    "north NE": [(815, 274), (832, 301), (749, 327), (626, 355), (543, 355)],
    "south NE": [(523, 369), (496, 366), (391, 337), (356, 279), (341, 258)],
    "north NW": [(476, 189), (519, 186), (531, 180), (614, 179), (628, 185)],
    "north SE return": [(708, 347), (692, 365), (565, 367), (450, 344), (395, 327)],
    "north disk": [(795.2, 324), (805.3, 352.3), (710.47, 376.21), (582, 394), (502.8, 386.7)],
    "south SE": [(401, 390), (356, 374), (256, 317), (267, 237), (272, 211)],
    "south stair": [(451, 370), (408, 359), (289, 309), (273, 237), (273, 215)],
    "north stair": [(773.8, 296.4), (766.7, 311.8), (641.66, 331.0), (498, 323), (426, 310.8)],
    "rear south parapet": [(215, 225), (252, 204), (271, 167), None, None],
    "rear north tower": [(374, 182), (417, 172), (437, 155), (542, 142), (561, 153)],
    "west annex": [(203, 391), (213, 353), (204, 286), None, None],
    "terrace corner": [(402, 332), (369, 319), (270, 275), (305, 217), None],
    "brow": [(389, 162), (436, 155), (461, 142), (568, 133), (600, 133)],
    "arc SW": [(208.18, 457.75), (211.27, 416.33), (191.58, 343.69), None, None],
    "arc SE": [(377.17, 513.98), (339.77, 486.62), (249.43, 421.31), None, None],
    "arc sill": [(361.66, 514.3), (327.1, 487.52), (243.99, 418.73), None, None],
    "arc end": [(376, 511), (346, 493), (249, 456), None, None],
}
# x,y and display-sample spacing in the original frame for each crop.
BOXES = [(320, 1770, 1484, 566 / 800), (565, 1412, 1372, 736 / 1170), (932, 1260, 1230, 640 / 920)]
POSTS = {
    "e1": [(242, 389), (269, 426), (284, 253)],
    "e2": [(341, 275), (402, 330), (392, 212)],
    "e3": [(437, 218), (538, 293), (508, 219)],
    "e4": [(529, 163), (669, 256), (622, 225)],
    "e5": [(614, 163), (797, 279), None],
    "e6": [(660, 137), (862, 261), None],
    "w1": [None, (235, 362), (306, 206)],
    "w2": [(273, 226), (366, 269), (414, 164)],
    "w3": [(368, 170), (498, 233), (526, 169)],
    "w4": [(459, 117), (629, 200), (639, 176)],
    "w5": [(545, 119), (755, 222), None],
    "w6": [(589, 94), (819, 208), None],
    "e1 foot": [None, (274, 545), (289, 354)],
    "e2 foot": [(342, 435), (415, 505), (404, 349)],
    "e4 foot": [(523, 318), (671, 429), (626, 371)],
    "e5 foot": [(613, 257), (796, 388), None],
    "w2 foot": [None, (382, 443), (428, 307)],
    "w4 foot": [None, (630, 370), (645, 322)],
}


def post_picks(row):
    return {
        f: np.round(np.array((x, y)) + scale * np.array(p), 4).tolist()
        for (f, x, y, scale), p in zip(BOXES, row)
        if p
    }


def relative():
    pairs = {k: {i: v for i, v in zip(TIMES, row) if v} for k, row in MARKS.items()}
    with np.load(ROOT / "0140-a/study.npz", allow_pickle=False) as a:
        q = ViewSet(a)
        up = q.vertical()
        first, second = [q.meet(pairs[key])[0] for key in ("north NE", "south NE")]
        raw = first - second
        mapped = np.array(next(f.g.exterior.coords for f in read() if f.uid == OWNER))
        guide = mapped[18] - mapped[10]
        planar = raw - up * (raw @ up)
        scale = np.linalg.norm(guide) / np.linalg.norm(planar)
        dx, dy = unit(guide)
        east = unit(planar) * dx + unit(np.cross(planar, up)) * dy
        transform = q.align(east, up, first, np.r_[mapped[18], 27.5], scale)
        cloud = transform(a["xyz"])
        x, y, z = cloud.T
        good = (a["error"] < 1.94) & (a["length"] >= 3)
        grade = (
            good
            & (
                ((x > 136) & (x < 163) & (y > 136) & (y < 245))
                | ((x > 58) & (x < 136) & (y > 163) & (y < 181))
            )
            & (z > -1.65)
            & (z < 1.35)
        )
        values = np.quantile(z[grade], [0.1, 0.25, 0.5, 0.75, 0.9])
        shift = 0.077 - values[2]
        q.pos[:, 2] += shift
        cloud[:, 2] += shift
        rows = {k: post_picks(v) for k, v in POSTS.items()}
        result = {}
        for picks, width in [(pairs, 1000), (rows, 3840)]:
            for k, pick in picks.items():
                xyz, d = q.meet(pick, width)
                result[k] = dict(
                    metres=xyz.round(3).tolist(),
                    width=width,
                    uv=pick,
                    max_error_px=round(float(max(d.values())), 3),
                    use=bool(max(d.values()) <= 4.5),
                )
    args = dict(
        span_m=round(float(np.linalg.norm(guide)), 3),
        views=len(q.ids),
        relative_points=len(cloud),
        ground=int(sum(grade)),
        prior_m=27.5,
        grade_quantiles=values.round(3).tolist(),
        vertical_shift=round(float(shift), 4),
    )
    return q, cloud, good, result, args


# Further features in original unscaled pixels. Hypotheses bounded within
# plausible floor intervals, normal 0 = X, 1 = Y, 2 = Z.
DEPTHS = {
    "south NE masonry": (565, 1497, 1303, 0, 20, 25),
    "north NE masonry": (565, 2851, 1300, 0, 24, 30),
    "east number": (565, 2728, 1444, 0, 14, 26),
    "west openings header": (565, 1612, 1108, 0, 4, 9),
    "west slit": (565, 1483, 1000, 0, 11, 21),
    "west upper window": (565, 1427, 902, 0, 17, 25),
    "east stair N": (565, 2471, 1299, 0, 25, 33),
    "east stair S": (565, 1108, 1209, 0, 25, 33),
    "rear tower S": (565, 1132, 820, 0, 25, 34),
    "rear parapet N": (565, 1810, 620, 1, 26, 35),
    "annex SE": (14, 781, 1515, 1, 13, 22),
    "annex SE 2": (565, 797, 1147, 0, 13, 22),
    "annex W eave": (14, 420, 1304, 1, 13, 22),
    "north row eave": (14, 2214, 1084, 1, 18, 27),
    "southern upper glazing": (14, 1284, 1412, 1, 20, 29),
    "south first lintel": (14, 1290, 1822, 1, 2, 9),
    "south penthouse": (14, 1136, 969, 1, 26, 34),
    "north near return": (14, 2445, 1388, 1, 13, 25),
    "annex deck": (14, 692, 1443, 2, 11, 20),
    "south tower cap": (14, 1676, 1339, 2, 25, 34),
    "north stair top": (932, 1954, 1229, 2, 25, 33),
    "central skylight": (932, 1839, 685, 2, 20, 29),
    "north roof": (932, 2268, 1034, 2, 22, 31),
    "south roof": (932, 1307, 822, 2, 22, 31),
    "south entry concrete wing": (14, 1454, 1982, 1, 4, 16),
}


def measure():
    q, c, good, marks, frame = relative()
    images = grayscale(SOURCE, q.ids)
    patches = {}
    for key, (ref, x, y, face, lo, hi) in DEPTHS.items():
        row = support(q, images, ref, (x, y), (lo, hi), face, 14, 0.064)
        row.update(frame=ref, pick=[x, y], face=face, z_range=[lo, hi])
        row["use"] = bool(
            row["score"] > 0.51
            and row["separation"] > 0.159
            and row["supported"] >= 6
            and np.ptp(row["interval"]) < 0.67
            and lo + 0.119 < row["estimate"][2] < hi - 0.119
        )
        print(key, row["estimate"], row["score"], row["separation"], row["supported"], row["use"])
        patches[key] = row
    cells = {}
    x, y, z = c.T
    for key, area in {
        "north row": [63, 130, 193, 209],
        "north apron": [105, 128, 182, 192],
        "south row": [51, 102, 144, 154],
        "courtyard": [66, 104, 164, 182],
        "west": [51, 63, 163, 186],
        "annex": [31, 65, 134, 143],
    }.items():
        a, b, f, g = area
        zz = z[good & (x >= a) & (x < b) & (y >= f) & (y < g)]
        freq, edges = np.histogram(zz, np.arange(-3, 36, 0.5))
        cells[key] = dict(
            bounds=area,
            samples=len(zz),
            peak_bins_m=[[float(edges[i]), int(freq[i])] for i in np.argsort(freq)[-6:] if freq[i]],
        )
    result = dict(
        source="Local 0140, November 2024. Two outer roof corners, OSM w502268385. No ground truth, absolute telemetry or terrain assumed.",
        warning="Screened optical agreement on the same images. Returns and wings may differ from the map. Rejected points retained. Checks are not an independent metric survey.",
        bounds=frame,
        marks=marks,
        patch_sweeps=patches,
        heights=cells,
    )
    Path("data/metadata/xinren-study.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    measure()
