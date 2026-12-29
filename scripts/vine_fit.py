"""Proportion check for the Wenyi pergola. Relative perspective only, no map tie.

C is seen nearly down the axis. Fit four pairs of shafts, test the fifth.
E is the south approach facing NW. Fit orthogonal directions of the boards,
then back-project the three nearest pier feet on one level. Use the same
method on B with the eastern stairs. Offsets are ordinary image observations
in a 1024-pixel long-edge field. The raw photos are not build dependencies.
"""

import json
from math import cos, hypot, sin

import numpy as np
from scipy.optimize import least_squares

# One station per row. Left/right y of plinth top, y of shaft capital and
# horizontal centre between the visible faces. On C the first ground contact
# is behind a seat. Do not substitute the edge of the wood landing for it.
C = np.array(
    [
        [862, 876, 384, 381, 76, 643],
        [710, 712, 454, 447, 218, 534],
        [650, 652, 474, 470, 276, 483],
        [618, 619, 489, 489, 304, 459],
        [599, 599, 500, 498, 324, 444],
    ]
)

# Each group contains segments parallel in space. Independent picks on the
# floor, across it, and on uprights. No camera position is implied.
E = (
    (
        (378, 718, 503, 778),
        (278, 766, 374, 848),
        (488, 685, 604, 720),
        (308, 738, 404, 802),
        (494, 674, 601, 703),
        (472, 708, 564, 741),
        (384, 729, 461, 769),
        (444, 722, 519, 753),
    ),
    (
        (140, 1002, 366, 875),
        (177, 1022, 389, 892),
        (118, 982, 319, 877),
        (238, 1022, 405, 911),
        (0, 980, 169, 902),
        (0, 876, 168, 818),
        (306, 1022, 428, 932),
        (1, 927, 136, 872),
        (188, 856, 265, 824),
        (119, 738, 194, 721),
        (118, 794, 188, 774),
    ),
    ((620, 501, 624, 608), (436, 516, 437, 604), (512, 516, 514, 596)),
)
B = (
    (
        (210, 540, 338, 522),
        (143, 766, 209, 735),
        (0, 596, 69, 585),
        (257, 552, 324, 540),
        (0, 653, 67, 636),
        (239, 602, 306, 585),
    ),
    (
        (686, 579, 896, 612),
        (699, 562, 891, 587),
        (701, 519, 881, 532),
        (508, 526, 682, 545),
        (704, 503, 877, 512),
        (892, 568, 1022, 582),
        (559, 496, 673, 503),
        (784, 550, 886, 561),
        (421, 535, 503, 545),
        (720, 602, 798, 616),
        (441, 512, 514, 519),
        (463, 490, 531, 493),
    ),
    (
        (784, 387, 793, 478),
        (770, 387, 779, 478),
        (466, 386, 466, 467),
        (677, 394, 682, 472),
        (305, 504, 309, 429),
        (593, 391, 594, 463),
    ),
)


def view(angles):
    a, t, r = angles
    side = np.array([cos(a), -sin(a), 0])
    forward = np.array([sin(a) * cos(t), cos(a) * cos(t), sin(t)])
    up = np.cross(side, forward)
    return np.array([side * cos(r) + up * sin(r), side * sin(r) - up * cos(r), forward])


def directions(sets, centre, guess):
    groups = [np.array(edges) - list(centre) * 2 for edges in sets]

    def residual(q):
        values = []
        for edges, axis in zip(groups, view(q[:3]).T[[1, 0, 2]]):
            mid = (edges[:, :2] + edges[:, 2:]) / 2
            a, b = (q[3] * axis[:2] - mid * axis[2]).T
            x, y = (edges[:, 2:] - edges[:, :2]).T
            # Perpendicular drift over the observed segment, including
            # directions whose vanishing point is at infinity.
            values.extend((a * y - b * x) / np.hypot(a, b))
        return values

    r = least_squares(
        residual,
        [guess, 0.1, 0, 450],
        x_scale="jac",
        loss="soft_l1",
        f_scale=1.5,
        bounds=([-1, -0.4, -0.15, 300], [1, 0.4, 0.15, 850]),
    )
    assert r.success and np.median(abs(r.fun)) < 1.5

    def plane(points):
        xy = np.array(points) - centre
        ray = np.c_[xy, np.full(len(points), r.x[3])] @ view(r.x[:3])
        assert np.all(ray[:, 2] < 0)
        return -ray[:, [1, 0]] / ray[:, 2:]

    report = {
        "line_count": len(r.fun),
        "focal_px": round(float(r.x[3]), 3),
        "median_drift_px": round(float(np.median(abs(r.fun))), 3),
    }
    return plane, report


def bay(focal):
    def project(q):
        rot = view(q[:3])
        rows = []
        for n in range(len(C)):
            points = np.array(
                [[x, n * q[7], z] for z in (0, q[6]) for x in (-0.5, 0.5)]
            )
            p = (points - q[3:6]) @ rot.T
            uv = p[:, :2] * focal / p[:, 2:] + [384, 512]
            rows.append(np.r_[uv[:, 1], 0.5 * (uv[:2, 0] + uv[2:, 0])])
        return np.array(rows)

    r = least_squares(
        lambda q: (project(q) - C)[:4].ravel(),
        [0, 0.02, 0, 0, -1.2, 0.6, 0.85, 1],
        bounds=(
            [-0.3, -0.2, -0.1, -0.45, -2, 0.2, 0.6, 0.25],
            [0.3, 0.2, 0.1, 0.45, -0.3, 1.1, 1.3, 2.5],
        ),
        loss="soft_l1",
        f_scale=2,
        x_scale="jac",
    )
    assert r.success
    error = abs(project(r.x) - C)
    return {
        "pitch_over_span": round(float(r.x[7]), 4),
        "white_shaft_over_span": round(float(r.x[6]), 4),
        "width_over_span": round(float(np.mean([59, 65]) / (643 - 76)), 4),
        "median_fit_px": round(float(np.median(error[:4])), 3),
        "median_held_out_px": round(float(np.median(error[4])), 3),
        "max_held_out_px": round(float(np.max(error[4])), 3),
    }


def measurements():
    east, steps = directions(B, (512, 384), -0.56)
    south, deck = directions(E, (384, 512), 0.62)
    # Ground-plane ratios cancel unknown eye height. Do not compare two
    # separate steps or mix the foreground with the raised platform.
    ledge = east([(416, 547), (505, 564), (684, 594), (899, 633)])
    steps["frontage_fraction"] = np.round(
        np.diff(ledge[:, 1]) / np.ptp(ledge[:, 1]), 4
    ).tolist()
    feet = south([(736, 677), (548, 644), (437, 623)])
    walk = south([(234, 738), (371, 870)])
    deck["pitch_over_camera_height"] = np.round(np.diff(feet[:, 0]), 3).tolist()
    deck["connection_over_camera_height"] = round(
        float(np.linalg.norm(walk[1] - walk[0])), 3
    )
    # C uses a longer lens. Check sensitivity to a modest field-of-view change.
    f = 23 * 1280 / hypot(36, 24)
    return {
        "basis": "Image proportions only. Independent near-axis and oblique views. No ground control.",
        "axis": bay(f),
        "focal_sensitivity": [bay(f * 0.965), bay(f * 1.035)],
        "south": deck,
        "east": steps,
    }


if __name__ == "__main__":
    print(json.dumps(measurements(), indent=2))
