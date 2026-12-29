"""West transfer to building 1 with a second, unconnected reconstruction.
Take azimuth and scale from the south edge of the lower annex only.
The grade check uses near-ground points by the pond and west entry.
"""

import json
from pathlib import Path

import numpy as np
from faculty_basis import local
from library_survey import ROOT
from relative import ViewSet, unit
from site_data import read

TIMES = [103, 727, 1352, 1976]
MARKS = {
    "west board": [(391.15, 372.4), (382.03, 352.6), (457.29, 335.16), None],
    "west blade S": [(581.25, 448.44), (368.23, 446.35), (304.17, 410.94), (83.33, 395.83)],
    "annex SW": [(690.8, 479.7), (489.6, 497.8), (405, 480.2), (155.6, 472.5)],
    "annex SE": [(777.6, 328.9), (737.5, 363.2), (760.68, 408.6), (564.5, 430.5)],
    "sign": [(540, 478), (348, 466), None, None],
    "west blade": [(520.83, 433.33), (332.81, 420.31), (297.4, 380.73), (104.17, 365.62)],
    "upper annex": [(658, 338), (559, 354), (545, 362), (354, 361)],
    "main SW": [(722.4, 210.94), (678.65, 228.65), (716.77, 245.88), (538.27, 262.52)],
    "entrance corner": [(909, 410), (857, 478), (866, 545), None],
    "entrance top": [(749, 365), (691, 417), (675, 451), (475, 478)],
    "blade S": [(540, 174), (465, 175), (487, 168), (330, 169)],
    "rear blade S": [(590, 152), (545, 162), (588, 160), (440, 165)],
    "blade N": [(268.49, 148.18), (300.26, 132.29), (415.62, 121.61), (361.98, 121.61)],
    "rear blade N": [(316.41, 134.64), (352.34, 126.04), (467.71, 118.49), (414.58, 120.05)],
    "head": [(316.41, 340.36), (333.07, 314.58), (432.81, 294.01), None],
    "cross N": [(208.59, 134.64), (253.91, 118.23), (384.38, 107.03), (340.62, 105.99)],
    "cross S": [(462, 171), (445, 175), (479, 170), None],
    "annex rear": [(596, 387), (426, 383), (381, 362), (150, 354)],
    "annex strip": [(723.96, 263.02), (651.56, 283.85), (651.96, 299.97), (448.45, 313.59)],
    "upper steps": [(787, 146), (862, 165), (1006, 187), (938, 230)],
}


def relative():
    with np.load(ROOT / "0056-a/study.npz", allow_pickle=False) as a:
        q = ViewSet(a)
        pairs = {k: {i: p for i, p in zip(TIMES, row) if p} for k, row in MARKS.items()}
        A, B = [q.meet(pairs[k])[0] for k in ("annex SW", "annex SE")]
        mapped = np.array(next(f.g.exterior.coords for f in read() if f.uid == "w502268385"))
        guide = mapped[4] - mapped[3]
        up = q.vertical()
        v = B - A
        plane = v - up * (v @ up)
        dx, dy = unit(guide)
        east = unit(plane) * dx + unit(np.cross(plane, up)) * dy
        frame = q.align(
            east, up, A, np.r_[mapped[3], 15.50], np.linalg.norm(guide) / np.linalg.norm(plane)
        )
        c = frame(a["xyz"])
        x, y, z = c.T
        ok = (a["error"] < 1.93) & (a["length"] >= 3)
        grade = ok & (x > 29.4) & (x < 46) & (y > 149) & (y < 185) & (z > -2) & (z < 1.56)
        quantiles = np.quantile(z[grade], [0.1, 0.25, 0.5, 0.75, 0.9])
        shift = 0.077 - quantiles[2]
        c[:, 2] += shift
        q.pos[:, 2] += shift
        analysed = {}
        for k, pick in pairs.items():
            xyz, d = q.meet(pick)
            loc = np.r_[local(*xyz[:2]), xyz[2]]
            analysed[k] = dict(
                metres=xyz.round(3).tolist(),
                local=loc.round(3).tolist(),
                uv=pick,
                max_error_px=round(float(max(d.values())), 3),
                use=bool(max(d.values()) <= 4.55),
            )
        stats = dict(
            span_m=round(float(np.linalg.norm(guide)), 3),
            views=len(q.ids),
            relative_points=len(c),
            ground=int(sum(grade)),
            prior_m=15.50,
            grade_quantiles=quantiles.round(3).tolist(),
            shift_m=round(float(shift), 4),
        )
    return q, c, ok, analysed, stats


if __name__ == "__main__":
    q, c, ok, marks, stats = relative()
    print(stats)
    print(q.intr[0])
    for i in TIMES:
        t = q.ids.index(i)
        x, y, z = q.R[t, 2, :]
        print(i, q.pos[t].round(3).tolist(), round(np.arctan2(x, y), 6), round(np.arcsin(z), 6))
    for k, v in marks.items():
        print(k, v["local"], v["max_error_px"])
    out = dict(
        source="0056, Oct 2024. OSM w502268385 points 3 and 4 only.",
        warning="Relative. Independent of orbit 0140 but not a survey. The roof edge can project beyond masonry. Grade based on paving assumed level. Rejected observations preserved for review.",
        bounds=stats,
        marks=marks,
    )
    Path("data/metadata/xinren-west.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    )
