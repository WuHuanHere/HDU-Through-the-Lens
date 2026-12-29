"""Relative check of the 8th teaching building against the library-aligned 0203 study.
All offsets refer to 3840-wide local frames. No camera location metadata or pictures exported.
"""

import json
from pathlib import Path

import numpy as np
from library_survey import aligned

OFFSETS = {14: (0, 1152), 159: (0, 1140), 449: (0, 895), 521: (220, 902), 667: (320, 806)}
NOTES = {
    "garage-eave-east": [(429, 214), (498, 214), (963, 351), (897, 312), (1061, 357)],
    "garage-header-east": [(432, 251), (498, 251), (965, 382), (899, 341), (1063, 387)],
    "garage-east-grade": [(438, 315), (507, 319), (968, 439), (905, 393), (1064, 425)],
    "garage-header-west": [(6, 251), (86, 251), (664, 352), (626, 305), (837, 341)],
    "garage-pier1": [(146, 251), (221, 251), (757, 361), (714, 317), (907, 356)],
    "garage-pier2": [(290, 251), (361, 251), (859, 372), (802, 329), (981, 371)],
    "garage-pier2-base": [(300, 319), (373, 316), (870, 429), (811, 385), (989, 412)],
    "garage-upper-east": [(460, 130), (529, 134), (998, 281), (934, 245), None],
    "garage-northeast": [(535, 88), (602, 91), (1077, 250), (1012, 216), None],
    "garage-ladder": [(391, 133), (460, 133), (945, 276), (886, 236), (1058, 270)],
    "tower-roof-se": [None, None, (632, 139), (598, 100), (816, 147)],
    "tower-brick-se": [None, None, (587, 65), (565, 29), (785, 77)],
    "main-parapet-se": [None, None, (253, 177), (249, 129), (510, 164)],
    "circle": [None, None, (305, 220), (300, 169), (550, 202)],
    "outer-arc": [None, None, (380, 151), (366, 105), (614, 147)],
    "inner-arc": [None, None, (535, 132), (510, 93), (745, 138)],
    "tower-cabinet": [None, None, (489, 57), (476, 20), (721, 68)],
    "tower-base": [None, None, (585, 126), (566, 88), (781, 134)],
    "entrance-east": [None, None, (596, 318), (565, 275), (783, 310)],
}


def solve():
    q, cloud, keep, stats = aligned()
    records = {}
    for name, uv in NOTES.items():
        pts = {
            j: np.add(p, o)
            for (j, o), p in zip(OFFSETS.items(), uv)
            if p and not (name.startswith("garage") and j == 667)
        }
        xyz, r = q.meet(pts, width=3840)
        records[name] = [xyz.round(2).tolist(), round(float(max(r.values())), 2)]
    return records, q


def study():
    pts, q = solve()
    assert max(p[1] for p in pts.values()) < 6
    z = lambda tag: pts[tag][0][2]
    datum = np.mean([z("garage-east-grade"), z("garage-pier2-base")])
    relative = dict(
        local_grade_shift=datum,
        garage_pier=z("garage-header-east") - datum,
        ledge=z("garage-eave-east") - datum,
        upper=z("garage-upper-east") - datum,
        parapet=z("main-parapet-se") - datum,
        roof_store=z("tower-brick-se") - datum,
        canopy=z("entrance-east") - datum,
    )
    atrium = np.asarray(
        [
            q.intersect(667, [x + 320, y + 806], 2, 20.1, width=3840)[:2]
            for x, y in ((208, 84), (553, 137), (665, 120), (311, 70))
        ]
    )
    r = dict(
        source="0203, OFFSETS in xinyuan_survey.py. Aligned by library_survey. No absolute ground control.",
        comparison="Measured in the relative frame, local grade estimated at two piers. Origins anchored to OSM in the final asset. Measurements at ground and west wing are weakest. Garage 667 rejected due to oblique, occluded views. Roof void sizes approximated on a 20.10 m plane, depth by inference.",
        observations=len(pts),
        max_residual_3840_px={k: v[1] for k, v in pts.items()},
        relative_m={k: round(float(v), 2) for k, v in relative.items()},
        opening_size_m=np.ptp(atrium, axis=0).round(2).tolist(),
        garage_width_m=round(
            float(pts["garage-header-east"][0][0] - pts["garage-header-west"][0][0]), 2
        ),
    )
    return r


if __name__ == "__main__":
    record = study()
    print(record["relative_m"], record["opening_size_m"], record["garage_width_m"])
    Path("data/metadata/xinyuan-study.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    )
