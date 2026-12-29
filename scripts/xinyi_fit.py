"""Reconstruct review poses from dimensions and sparse, manually identified
corners. No source photographs are needed. Review and shape share footage.
"""

import json
from pathlib import Path

import numpy as np
from registration import describe, solve_camera
from xinyi_plan import OWNER

WEST = {
    "mid SW": (-153.627, 179.736, 15.056),
    "mid SE": (-121.804, 179.736, 15.056),
    "mid upper SW": (-149.725, 186.68, 18.935),
    "mid upper SE": (-114.689, 186.68, 18.935),
    "mid stair roof": (-155.95, 190.921, 22.89),
    "mid stair back": (-146.418, 190.921, 22.89),
    "mid north blade": (-158.531, 195.118, 24.235),
    "mid threshold": (-157.621, 190.921, 0.098),
    "mid roof car": (-125.43, 199.29, 20.116),
    "mid PV": (-122.14, 196.36, 19.611),
    "mid east front": (-114.023, 189.639, 32.717),
    "mid east head": (-115.039, 188.732, 19.456),
    "mid roof return": (-115.175, 211.19, 27.526),
    "mid east NW": (-75.288, 210.098, 31.081),
    "mid east NE": (-75.288, 201.553, 31.081),
    "south stair SW": (-127.225, 158.547, 30.419),
    "south stair SE": (-127.225, 154.303, 30.419),
    "south blade near": (-125.25, 154.303, 31.547),
    "south blade far": (-115.749, 154.303, 31.547),
    "south upper SW": (-123.667, 142.573, 27.526),
    "south west threshold": (-127.225, 154.303, 0.119),
    "north low SW": (-162.376, 237.539, 18.931),
    "north tall left": (-124.909, 259.69, 27.51),
    "north blade": (-124.655, 241.148, 33.178),
}
EAST = {
    "outer cap": (-29.538, 138.641, 19.57),
    "inner cap": (-35.88, 135.222, 20.878),
    "inner back": (-35.88, 143.711, 20.878),
    "glass": (-29.691, 137.307, 18.117),
    "disk": (-29.415, 141.733, 15.632),
    "east S": (-50.994, 158.375, 30.184),
    "east M": (-50.752, 200.684, 32.973),
    "east N": (-50.951, 235.59, 31.126),
    "east return": (-49.274, 239.814, 31.126),
    "mid E": (-50.31, 200.925, 19.824),
    "mid S": (-50.31, 186.937, 19.824),
}


def solve():
    data = json.loads(Path("data/metadata/xinyi-study.json").read_text())
    cameras = {}
    for name, k in [
        ("XinyiStudy", 14),
        ("ShellStudy", 456),
        ("WestCourtStudy", 646),
        ("PlateStudy", 772),
        ("SolarStudy", 1025),
        ("PairStudy", 590641),
        ("GatewallStudy", 590850),
        ("ChimneyStudy", 530359),
        ("XinyiEastStudy", 530532),
    ]:
        east = k > 10000
        src = data["east"] if east else data
        key = str(k)
        pts = []
        for label, xyz in (EAST if east else WEST).items():
            sample = src["marks"][label]
            if not sample["use"] or key not in sample["uv"]:
                continue
            fit = label in (
                "mid SW",
                "mid upper SW",
                "mid east front",
                "north blade",
                "north low SW",
                "south stair SE",
                "south blade near",
                "south upper SW",
                "inner cap",
                "outer cap",
                "east S",
                "east M",
                "east N",
                "mid S",
            )
            pts.append(
                (label, xyz, (np.asarray(sample["uv"][key]) * 1000 / src["width"]).tolist(), fit)
            )
        init = np.r_[src["poses"][key], 0.0]
        span = np.array([4.5, 5.5, 3, 0.125, 0.118, 2.6, 0.037])
        size = (1000, 563)
        pose = solve_camera(
            pts,
            init,
            (init - span, init + span),
            size,
            lambda v: (v - init) / [1.426, 1.51, 0.953, 0.034, 0.033, 0.52, 0.008],
        )
        title = f"00{k // 10000:02}_{k % 10000:04}" if east else f"0070_{k:04}"
        cameras[name] = describe(pts, pose, size, "Local " + title)
    return dict(
        xinyi=dict(
            since=50,
            source_id=OWNER,
            warning="South and west use 17 relative 0070 frames, east uses twin-axis 0053/0059 from a separate reconstruction. The review points also informed modelling.",
            cameras=cameras,
        )
    )


if __name__ == "__main__":
    for k, v in solve()["xinyi"]["cameras"].items():
        print(
            k,
            v["fit_count"],
            v["review_count"],
            round(v["fit_median"], 2),
            round(v["review_median"], 2),
            round(v["review_max"], 2),
        )
