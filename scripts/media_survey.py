"""Compare alternative OSM volumes against the visible tower, independently of the place name."""

import json
from pathlib import Path

import numpy as np
from library_survey import aligned
from shapely import Point
from site_data import read
from wenyi_levels import paving

POINTS = {
    "yellow": [(235, 171), (1203, 203), (2971, 168)],
    "left": [(135, 230), (1122, 256), (2885, 226)],
    "right": [(367, 213), (1304, 240), (3086, 200)],
    "lower_left": [(157, 379), (1130, 384), (2874, 355)],
    "gusset": [(187, 316), (1162, 330), (2914, 304)],
}
PHOTOS = [14, 449, 957]


def evaluate():
    q, c, k, _ = aligned()
    planes = paving(c, k)
    shapes = {f.uid: f.g for f in read() if f.uid in ("w515743564", "w515743567")}
    scores = {}
    rows = {}
    for key, marks in POINTS.items():
        p, res = q.meet(dict(zip(PHOTOS, marks)), 3840)
        pts = np.array(
            [q.meet({a: t for a, t in zip(PHOTOS, marks) if a != i}, 3840)[0] for i in PHOTOS]
        )
        gnd = np.r_[p[:2] - [0, 510], 1] @ planes.T
        rows[key] = dict(
            predicted_height_range_m=np.percentile(p[2] - gnd, [0, 50, 100]).round(2).tolist(),
            reprojection_px=np.round(list(res.values()), 2).tolist(),
            delta_when_omitting_one_m=np.max(abs(pts - p), axis=0).round(1).tolist(),
            distance_to_outline_m={
                uid: round(float(geo.distance(Point(*p[:2]))), 1) for uid, geo in shapes.items()
            },
        )
        print(key, p.round(2), rows[key])
    for uid, g in shapes.items():
        scores[uid] = round(
            float(np.median([r["distance_to_outline_m"][uid] for r in rows.values()])), 1
        )
    return dict(
        input="0203/14,449,957. Working distances only. No footprint moved.",
        marks=rows,
        medians=scores,
        limitations="Scale and gravity propagated from library. Distant extrapolation, height of assumed ground plane and different dates are additional uncertainties. No absolute coordinate or height transfer.",
    )


if __name__ == "__main__":
    out = evaluate()
    Path("data/metadata/media-survey.json").write_text(json.dumps(out, indent=2) + "\n")
