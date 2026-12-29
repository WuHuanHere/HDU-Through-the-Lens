"""Intersect ground-plane picks with the local 0134 solution. Furniture and road widths
for perspective checks only. Keep the independent OSM lines and existing inclinations.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from xinbo_survey import measure, read


def survey():
    q, *_ = measure()
    ring = next(f.g for f in read() if f.uid == "w331501407" and f.g.geom_type == "LineString")
    street = next(f.g for f in read() if f.uid == "w331501408")
    # Frame 2560. Coordinates in the 3840x2160 image.
    picks = np.array(
        [
            (251, 249),
            (276, 201),
            (344, 146),
            (414, 124),
            (485, 116),
            (566, 133),
            (664, 173),
            (714, 244),
            (681, 305),
            (600, 349),
            (507, 374),
            (387, 363),
        ]
    )

    def project(p, z):
        return np.array(
            [
                q.intersect(2560, xy, 2, z, width=3840)[:2]
                for xy in (np.asarray(p) * 1086 / 964 + [1504, 778])
            ]
        )

    samples = project(picks, 0.205)
    centre = np.array(ring.centroid.coords[0])

    def distance(t):
        return np.linalg.norm(samples - t[:2], axis=1) - t[2]

    out = least_squares(distance, np.r_[centre, 10.0], loss="soft_l1")
    ref = out.x[:2]
    group = {}
    for name, marks, z in [
        ("lobes", [(464, 186), (544, 211), (518, 252), (422, 248), (405, 205)], 0.976),
        ("roundels", [(394, 161), (555, 154), (628, 247), (477, 304), (333, 248)], 0.896),
        ("leaves", [(488, 131), (672, 201), (604, 327), (342, 332), (296, 191)], 0.496),
    ]:
        points = project(marks, z)
        a, b = (points - ref).T
        group[name] = dict(
            r=np.hypot(a, b).round(3).tolist(),
            angles_deg=np.degrees(np.arctan2(b, a)).round(2).tolist(),
            picks=marks,
        )
    lanes = []
    from shapely import Point

    # Street strips in 0134_1634. Distances measured across the projected section.
    for x, start, end in [(1013, 1333, 1452), (1572, 1357, 1481), (2353, 1392, 1516)]:
        a, b = [q.intersect(1634, (x, y), 2, 0.079, width=3840)[:2] for y in (start, end)]
        mid = Point((a + b) * 0.5)
        lanes.append(
            dict(
                pixels=[x, start, end],
                width=round(float(np.linalg.norm(b - a)), 3),
                distance_to_map=round(mid.distance(street), 3),
            )
        )
    data = dict(
        source="Local 0134 frames 2560, 1634. Curb picks in 964 pixels crop of x1504 y778 w1086, centres at approximate plant top levels. Approximate carriageway picks in original video pixels.",
        notice="Projection using Xinbo east outer wall as the only scale. The near and far edges are not all visible. No pavement point adopted as survey control.",
        centre_and_radius=out.x.round(3).tolist(),
        mapped_anchor=centre.round(3).tolist(),
        curb_residual_m=float(np.median(abs(distance(out.x)))),
        curb=picks.tolist(),
        flowers=group,
        street=lanes,
    )
    return data


if __name__ == "__main__":
    out = survey()
    print(out["centre_and_radius"], out["curb_residual_m"], out["street"], out["flowers"])
    Path("data/metadata/jinsha-study.json").write_text(json.dumps(out, indent=2) + "\n")
