"""Fit two idealized pinhole views. Turning a single image into survey elevations is not supported."""

import csv
import json
from pathlib import Path

import numpy as np
from gate_profile import BLADE, EAST, SCALE, WEST
from scipy.optimize import least_squares

# x/y/z in local metres. u/v are hand picks in an 800 x 450 viewing window.
points = [
    ("west colonnade foot", (WEST, 0.89, 0.12), (232, 377), (317, 407), 1),
    ("east colonnade foot", (EAST, 0.89, 0.12), (568, 377), (515, 407), 1),
    ("tower front top", (34.5, 6.19, BLADE), (684, 146), (584, 275), 1),
    ("library roof", (3, 520.65, 47), (401, 149), (401, 106), 1),
    ("sculpture ring", (2.45, 320, 17.1), (401, 191), (402, 170), 1),
    ("west teaching front roof", (-55.3, 134.85, 23.91), (183, 190), (239, 201), 1),
    ("east teaching front roof", (49.8, 134.82, 23.91), (592, 190), (562, 199), 1),
    ("west glass roof", (WEST, 0.9, 6.31), (231, 336), (316, 383), 0),
    ("east glass roof", (EAST, 0.9, 6.31), (568, 325), (515, 374), 0),
    ("tower round centre", (34.5, 5.93, 27.05 * SCALE), (684, 164), (584, 285), 0),
    ("tower east shoulder", (38.55, 3.14, 25.1 * SCALE), (716, 182), (601, 300), 0),
    ("truss west end", (-33.1, 4.07, 7.77), (75, 321), (217, 376), 0),
    ("truss east end", (41.5, 8.37, 12.85), (752, 275), (621, 350), 0),
    ("library oculus", (3, 519.64, 40.59), (401, 156), (401, 114), 0),
    ("sculpture base", (2.45, 310, 0), (401, 217), (402, 195), 0),
    ("first teaching east corner", (65.4, 135, 23.91), (660, 190), (629, 200), 0),
    ("garden path north", (2.6, 116, 0.1), (401, 261), (405, 268), 0),
    ("centre bed", (2.5, 48, 0.41), (402, 310), (411, 335), 0),
]
xyz = np.asarray([p[1] for p in points])
use = np.array([bool(p[-1]) for p in points])


def camera(param):
    x, y, z, yaw, pitch, lens = param
    R = np.array([np.cos(yaw), -np.sin(yaw), 0])
    D = np.array([np.sin(yaw), np.cos(yaw), 0]) * np.cos(pitch) + [0, 0, np.sin(pitch)]
    up = np.cross(R, D)
    delta = xyz - [x, y, z]
    return np.column_stack(
        [
            400 + (delta @ R) / (delta @ D) * 800 * lens / 36,
            225 - (delta @ up) / (delta @ D) * 800 * lens / 36,
        ]
    ), D


def fit(k, initial):
    measured = np.asarray([p[k] for p in points])

    def dif(par):
        return (camera(par)[0] - measured)[use].flatten()

    ans = least_squares(
        dif,
        initial,
        bounds=([-66, -450, 2, -0.3, -0.75, 15], [66, -18, 220, 0.3, 0.2, 140]),
        loss="soft_l1",
        f_scale=6,
        x_scale="jac",
    )
    pos = ans.x[:3]
    pred, look = camera(ans.x)
    err = np.linalg.norm(measured - pred, axis=1)
    label = "Ref 02" if k == 2 else "Ref 06"
    record = {
        "camera": [pos.tolist(), (pos + look * 165).tolist(), float(ans.x[-1])],
        "fit_median_px": float(np.median(err[use])),
        "check_median_px": float(np.median(err[~use])),
        "check_max_px": float(max(err[~use])),
    }
    print(label, record)
    for i, (p, a, b) in enumerate(zip(points, measured, pred)):
        writer.writerow(
            [label, p[0], *p[1], *a, *b.round(2), round(err[i], 2), "fit" if use[i] else "compare"]
        )
    return label, record


out = Path("data/metadata")
with (out / "reprojection.csv").open("w", newline="") as fp:
    writer = csv.writer(fp)
    writer.writerow(
        [
            "view",
            "feature",
            "x_m",
            "y_m",
            "z_m",
            "observed_u",
            "observed_v",
            "model_u",
            "model_v",
            "residual_px",
            "role",
        ]
    )
    results = dict([fit(2, [3, -84, 26, 0, -0.071, 32]), fit(3, [2, -167, 89, 0, -0.23, 42])])
(out / "camera-fit.json").write_text(json.dumps(results, indent=2) + "\n")
