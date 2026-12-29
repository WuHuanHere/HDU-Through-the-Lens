"""The foreshortened tower in 0203. Check with a separate crop and library25."""

from copy import deepcopy

import numpy as np
from registration import describe, solve_camera
from residence_fit import solve as skyline
from site_data import fitted, read
from wenyi import label
from wenyi_upper import CROWN, HEIGHT, LEFT, RIGHT, TYPICAL

RECT = (2900, 292, 672, 378)
KEY = "0203_0014-tower"


def elevation(f):
    """Keep the top corners and a few floor bands for pose. Hold back lower courses."""
    ox, oy, w, h = RECT
    path = list(f.g.simplify(0.5).exterior.coords)
    start, end = min(zip(path, path[1:]), key=lambda q: q[0][1] + q[1][1])
    if start[0] > end[0]:
        start, end = end, start
    delta = np.subtract(end, start)
    length = np.linalg.norm(delta)
    ex = delta / length
    out = [ex[1], -ex[0]]
    pts = []

    def mark(k, x, d, z, u, v, use):
        xyz = np.r_[start + ex * x + np.multiply(out, d), z]
        pts.append((k, xyz.tolist(), [u / 2, v / 2], use))

    mark("left machine room", 0, 1.282, HEIGHT + 2.772, 102, 87, 1)
    mark("right machine room", length, 1.282, HEIGHT + 2.772, 1275, 53, 1)
    mark("left parapet", LEFT, 1.492, HEIGHT + CROWN, 200, 122, 0)
    mark("right parapet", length - RIGHT, 1.492, HEIGHT + CROWN, 1136, 93, 0)
    mark("west stair shoulder", 0, 1.282, HEIGHT - 3 * TYPICAL, 89, 270, 0)
    mark("east stair shoulder", length, 1.282, HEIGHT - 3 * TYPICAL, 1250, 257, 0)
    for k, left, right, center in [
        (0, (196, 144), (1138, 127), (664, 137)),
        (1, (191, 188), (1136, 175), (661, 182)),
        (3, (186, 277), (1127, 263), (653, 270)),
        (5, (178, 365), (1117, 354), (644, 360)),
        (7, (172, 454), (1107, 443), (638, 448)),
        (9, (166, 542), (1097, 532), (629, 536)),
        (11, (159, 630), (1086, 622), (622, 626)),
    ]:
        z = HEIGHT - k * TYPICAL + 0.162 if k else HEIGHT - 0.351
        for name, x0, pick in [
            ("west", LEFT, left),
            ("east", length - RIGHT, right),
            ("centre", (length + LEFT - RIGHT) * 0.5, center),
        ]:
            mark(f"{name} band {k}", x0, 1.376, z, *pick, k in (0, 7) and name != "centre")
    sy = (1080 - oy - h * 0.5) / w
    sx = (ox + w * 0.5 - 1920) / w
    shifted = [(n, x, [uv[0] + w * sx, uv[1] - w * sy], use) for n, x, uv, use in pts]
    guess = np.array([6.3, 431.7, 57.3, -0.031, -0.228, 26.58 * 3840 / w, 0])
    delta = np.array([18, 28, 8, 0.12, 0.125, 15, 0.07])
    pose = solve_camera(
        shifted,
        guess,
        (guess - delta, guess + delta),
        (w, h),
        lambda p: list((p - guess) / [4, 5, 3, 0.018, 0.022, 2, 0.017]),
    )
    cam = describe(pts, np.r_[pose, sy, sx], (w, h), "Local " + KEY)
    cam["crop_4k"] = list(RECT)
    print(
        "TOWER CHECK",
        round(cam["fit_median"], 2),
        round(cam["review_median"], 2),
        round(cam["review_max"], 2),
    )
    return cam


def solve(library, base):
    targets = {f.name: (f, t) for f, t in fitted(list(read())) if t["building_type"] == "dorm"}
    for f, t in targets.values():
        label(f, t)
    row = deepcopy(base["residence"])
    row["since"] = 25
    row["source_id"] += ", w512991374"
    row["warning"] = (
        "The 18-storey choice for No.32 is provisional. Test two uniform alternatives separately from the adjusted base and observed upper pitch. No sighting of the base."
    )
    row["cameras"]["Wenyi25"] = skyline(library, targets, HEIGHT + CROWN)["cameras"]["Wenyi25"]
    row["cameras"]["Wenyi32"] = elevation(targets["宿舍32"][0])
    return {"residence": row}
