"""Local views. Picks stored as numbers, without the private point cloud."""

import json
from pathlib import Path

import numpy as np
from registration import describe, solve_camera
from xinbo import EAST, OWNER, SOUTH, STAIR, WELL


def check(idx, pose):
    pick = json.loads(Path("data/metadata/xinbo-study.json").read_text())["calibration"]["picks"]
    a, b, c, d = WELL.bounds
    landmarks = {
        "corner SE": (157.704, 475.98, EAST),
        "corner NE": (157.876, 510.778, EAST),
        "well SE": (c, b, EAST),
        "well SW": (a, b, EAST),
        "well NE": (c, d, EAST),
        "well NW": (a, d, EAST),
        "round sign": (157.956, 503.35, 16.415),
        "balcony": (161.223, 493.56, 2.451),
        "door": (160.856, 493.57, 6.547),
        "canopy L": (160.771, 488.901, 6.257),
        "canopy R": (160.839, 498.169, 6.257),
        "stair block L": (126.21, 475.957, STAIR),
        "stair block R": (126.17, 510.929, STAIR),
        "south cross": (126.284, 454.385, SOUTH),
        "press beam": (159.02, 444.768, 5.094),
        "portal crown": (157.84, 444.768, 10.111),
    }
    controls = {"corner SE", "corner NE", "well NW", "well SW", "stair block L", "stair block R"}
    pairs = [
        (k, p, pick[k][str(idx)], int(k in controls))
        for k, p in landmarks.items()
        if str(idx) in pick[k]
    ]
    size = (1000, 563)
    guess = np.r_[pose, 26.4375, 0.0]
    span = np.array([5.0, 5.0, 2.2, 0.2, 0.2, 3.0, 0.07])
    sol = solve_camera(
        pairs,
        guess,
        (guess - span, guess + span),
        size,
        lambda v: (v - guess) / [1.9, 1.9, 0.828, 0.05, 0.05, 0.82, 0.02],
    )
    return describe(pairs, sol, size, f"Local 0134_{idx:04}")


def solve():
    return dict(
        xinbo=dict(
            since=39,
            source_id=OWNER,
            warning="Same orbit as the initial depth estimates. Balcony and door are behind vegetation in some views. South wing retained on its mapped outline.",
            cameras=dict(
                XinboStudy=check(1634, [258.118, 478.06, 60.0, -1.579392, -0.501737]),
                WellStudy=check(1788, [244.39, 478.983, 60.168, -1.272216, -0.5032]),
                WingStudy=check(1248, [322.579, 531.151, 58.89, -2.256946, -0.359349]),
            ),
        )
    )
