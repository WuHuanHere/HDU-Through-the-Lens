"""Three eastward exposures. The photo series also informed the roof designs.
A review row is withheld from its camera solve, not independent survey control.
"""

import json
from pathlib import Path

import numpy as np
from east_plan import HIGH, H
from registration import describe, solve_camera

POINTS = {
    "12 main": (183.953, 348.84, HIGH[12]),
    "12 wing": (231.761, 348.84, HIGH[12]),
    "12 badge": (183.719, 352.205, 22.934),
    "10 west": (180.179, 297.24, HIGH[10]),
    "10 turn": (180.179, 287.872, HIGH[10]),
    "10 east": (231.845, 287.872, HIGH[10]),
    "10 disk": (179.903, 292.523, 20.625),
    "10 lip": (188.475, 287.537, H + 0.746),
    "10 mid": (188.587, 276.079, H + 0.746),
    "10 bottom": (188.587, 276.079, 21.82),
    "10 SE": (232.509, 276.262, H + 0.746),
    "10 tower": (254.315, 299.187, H + 4.813),
    "10 head": (254.315, 291.014, H + 4.813),
    "10 outer": (253.571, 286.296, 28.682),
    "10 edge": (253.571, 267.24, 28.682),
    "10 E": (291.61, 267.292, 28.682),
    "12 lift": (263.725, 340.782, 35.166),
    "12 lift W": (263.725, 350.498, 35.166),
    "11 lift": (325.088, 342.126, 35.472),
    "11 east": (405.662, 343.548, HIGH[11]),
    "9 front": (305.61, 266.722, 28.926),
    "9 tower": (345.35, 292.459, H + 4.813),
}


def solve(debug=False):
    data = json.loads(Path("data/metadata/east-study.json").read_text())
    labels = (
        "12 main",
        "10 turn",
        "10 east",
        "10 mid",
        "10 edge",
        "12 lift",
        "11 lift",
        "11 east",
        "10 tower",
    )
    assert set(POINTS) == set(data)
    out = {}
    for frame, name, pose in [
        (560014, "LabsStudy", (-12.8, 120.2, 47.1, 1.048, -0.352, 26.44, -0.0047)),
        (570014, "StairStudy", (68.4, 103.9, 54.32, 0.592, -0.2465, 26.44, 0.00135)),
        (570515, "ParapetStudy", (64.9, 96.9, 49.18, 0.5831, -0.24591, 26.44, 0.0002)),
    ]:
        pts = [
            (k, p, data[k][str(frame)], k in labels) for k, p in POINTS.items() if str(frame) in data[k]
        ]
        start = np.array(pose)
        sig = np.array([6.6, 7.5, 3.47, 0.024, 0.022, 0.664, 0.018])

        def prior(p, a=start, sig=sig):
            return 2.2 * (p - a) / sig

        size = (1000, 563)
        sol = solve_camera(pts, start, (start - 2.76 * sig, start + 2.76 * sig), size, prior)
        test = describe(pts, sol, size, f"Local {frame // 10000:04}_{frame % 10000:04}")
        out[name] = test
        if debug:
            print(
                name,
                sol.round(3),
                np.round([test["fit_median"], test["review_median"], test["review_max"]], 2),
            )
            print(
                [
                    (p["point"], round(p["error_px"], 1))
                    for p in test["observations"]
                    if p["error_px"] > 5.5
                ]
            )
    return dict(
        east_labs=dict(
            since=61,
            source_id="w502268396,397,398,399",
            warning="Distant views of east wings in 0056 and 0057. Heights and identity of outermost service towers remain uncertain. Poses use the same series as form estimation.",
            cameras=out,
        )
    )


if __name__ == "__main__":
    solve(True)
