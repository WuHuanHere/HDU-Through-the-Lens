"""Re-project the U-shaped pool in four frames without the private video.
The same rough observations informed landscaping, so review points test
image agreement, not surveyed ground accuracy.
"""

import json
from pathlib import Path

import numpy as np
from boxwood import BALLS, CENTRE
from reflecting_garden import STEPS, side
from registration import describe, solve_camera

COMPS = (("RillStudy", 530532), ("LawnStudy", 530877), ("TopiaryStudy", 531050), ("StepsStudy", 540705))


def solve():
    record = json.loads(Path("data/metadata/garden-study.json").read_text())
    cameras = {}
    for name, index in COMPS:
        pts = []
        for k, entry in record["marks"].items():
            if str(index) not in entry["observations"]:
                continue
            flag = bool(entry["in_fit"])
            if entry["anchor"]:
                xyz = [*entry["anchor"], 0.10]
            elif k.startswith("cross"):
                xyz = {"cross n": [4.08, 244.76, 0.099], "cross s": [2.27, 194.62, 0.099]}[k]
            elif k.startswith("shrub"):
                a = int(k.split(" ")[1])
                if a == 2:
                    continue
                j = 12 - a if a >= 3 else 13
                u, y, w, h, wine = BALLS[j]
                xyz = [CENTRE - u, y, h * 0.59]
            elif k.startswith("circle"):
                xyz = [CENTRE + (4.418 if k.endswith("e") else -4.418), 236.8, 0.942]
            elif k.startswith("step"):
                v = STEPS[6 - int(k.split(" ")[1])]
                xyz = [side(v, True) + 2.524, v, -0.136]
            elif k == "lawn s":
                xyz = [2.46, 160.064, 0.089]
            else:
                continue
            pts.append((k, xyz, entry["observations"][str(index)], flag))
        x0 = np.r_[record["poses"][str(index)], 0.0]
        size = (1000, 563)
        limit = [3, 6, 3, 0.1, 0.09, 2, 0.04]
        sol = solve_camera(
            pts,
            x0,
            (x0 - limit, x0 + limit),
            size,
            lambda v: (v - x0) / [0.821, 2.024, 1.163, 0.018, 0.017, 0.718, 0.0062],
        )
        a, b = divmod(index, 10000)
        cameras[name] = describe(pts, sol, size, f"Local {a:04d}_{b:04d}")
    return dict(
        rills=dict(
            since=48,
            source_id="w546241384",
            warning="U-shaped pool from OSM. Photo alignment uses the bridges as well as the pool. Review includes camera fit error and estimated hedge dimensions.",
            cameras=cameras,
        )
    )
