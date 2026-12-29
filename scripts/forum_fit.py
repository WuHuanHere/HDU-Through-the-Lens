"""Estimate Wending Square in three 2024 frames. Architectural scale only.

The enclosing water and inner island are from OSM r11495343. The solver keeps
the plan fixed and adjusts a radius shared by three piers, the elevation and
three concentric radii. Several toe, coping and cap marks are held out. No
flight telemetry or unverified absolute points enter the pose estimate.
"""

from math import cos, pi, sin

import numpy as np
from registration import describe, project
from scipy.optimize import least_squares

SIZE = (1200, 675)
SOURCES = ["0025-0.6", "0197-29.0", "0197-15.4"]
NAMES = ["ForumSouth", "ForumNorth", "ForumEast"]
TAGS = "centre_x centre_y pier_radius top stair_r landing_r pool_r platform".split()


def marks(p, j):
    cx, cy, r, h, s, l, w, z = p
    rows = []

    def place(name, xyz, uv, fit=1):
        rows.append((name, tuple(xyz), tuple(uv), fit))

    def radial(a, d, e):
        return (cx + d * cos(a), cy + d * sin(a), e)

    def point(name, angle, d, z, uv, fit=1):
        place(name, radial(angle * pi / 180, d, z), uv, fit)

    # Existing corners read from the inner and outer rings. Correspondences near
    # rounded corners and low planting are approximate, with greater uncertainty.
    outer = [(-27.06, 289.4), (32.96, 289.6), (32.114, 349.85), (-26.95, 349.85)]
    inner = [
        (-14.1, 297.7),
        (18.9, 298.3),
        (24.1, 302.5),
        (24.1, 336.6),
        (19.5, 341.2),
        (-13.8, 341.5),
        (-19.3, 336.2),
        (-19.1, 302.5),
    ]
    corners = outer + inner
    if j == 0:
        for i, uv in enumerate(
            [
                (104, 484),
                (1113, 484),
                (867, 190),
                (350, 190),
                (375, 410),
                (856, 410),
                (904, 372),
                (808, 228),
                (757, 209),
                (462, 209),
                (405, 228),
                (320, 372),
            ]
        ):
            place("water " + str(i), (*corners[i], 0.09), uv, i not in (6, 9))
        order = (210, -30, 90)
        tops = [(557, 65), (664, 65), (611, 50)]
        feet = [(565, 286), (655, 286), (611, 255)]
        heart = (610, 269)
        near = -90
        riser = [(451, 288), (770, 288), (608, 358)]
        coping = [(503, 274), (719, 274), (609, 321)]
        water = [(539, 271), (682, 271), (608, 302)]
    elif j == 1:
        for i, uv in [
            (0, (958, 371)),
            (1, (348, 358)),
            (4, (809, 394)),
            (5, (454, 399)),
            (6, (385, 421)),
            (11, (882, 425)),
            (7, (187, 610)),
            (10, (977, 655)),
        ]:
            place("water " + str(i), (*corners[i], 0.09), uv, i not in (6, 11))
        order = (-30, 210, 90)
        tops = [(546, 219), (662, 219), (586, 239)]
        feet = [(553, 464), (659, 470), (587, 509)]
        heart = (603, 468)
        near = 90
        riser = [(402, 501), (803, 516), (596, 607)]
        coping = [(460, 478), (741, 494), (594, 549)]
        water = [(510, 470), (690, 484), (597, 518)]
    else:
        order = (-30, 90, 210)
        tops = [(548, 202), (699, 201), (622, 182)]
        feet = [(557, 516), (690, 516), (622, 455)]
        heart = (624, 482)
        near = 30
        riser = [(389, 531), (861, 534), (625, 654)]
        coping = [(460, 498), (791, 503), (624, 583)]
        water = [(518, 493), (729, 495), (624, 545)]
        for i, uv in [
            (4, (468, 391)),
            (5, (129, 548)),
            (6, (127, 612)),
            (9, (1047, 484)),
            (10, (971, 440)),
            (11, (575, 369)),
            (0, (505, 331)),
        ]:
            place("water " + str(i), (*corners[i], 0.09), uv, False)
    for i, a in enumerate(order):
        point("pier cap " + str(i), a, r, h, tops[i])
        point("pier base " + str(i), a, r, z, feet[i], i != 2)
    place("inner circle", (cx, cy, z + 0.42), heart, False)
    for i, a in enumerate([near - 90, near + 90, near]):
        # The sides of the apparent ellipse are slightly displaced by perspective.
        point("lowest tread " + str(i), a, s, 0.16, riser[i], i != 1)
        point("top tread " + str(i), a, l, z + 0.01, coping[i], i != 0)
        point("pool " + str(i), a, w, z, water[i], i != 2)
    return rows


def solve(show=False):
    base = np.array([2.45, 319.9, 5, 19.5, 14.2, 10, 6.46, 1.38])
    first = np.array(
        [
            [1.49, 244, 32, 0.003, -0.456, 26, 0.003],
            [-6, 378, 28, 3.03, -0.294, 26, -0.012],
            [44, 344, 28, -2.095, -0.342, 26, 0],
        ]
    )

    def cost(parameters):
        cams = parameters[8:].reshape(-1, 7)
        shape = parameters[:8]
        residual = list((shape - base) / [0.6, 0.6, 0.6, 1.1, 1.12, 1.05, 0.6, 0.23])
        for j, cam in enumerate(cams):
            use = [(name, pt, uv) for name, pt, uv, flag in marks(shape, j) if flag]
            names, points, observed = zip(*use)
            delta = project(points, cam, SIZE) - observed
            residual.extend(
                (
                    delta
                    / np.array([6.5 if name.startswith("water") else 3.5 for name in names])[:, None]
                ).ravel()
            )
            residual.extend([(cam[5] - 25.7) / 1.47, (cam[5] - cams[0][5]) / 0.43, cam[6] / 0.009])
        return residual

    start = np.r_[base, first.ravel()]
    limits = np.r_[
        [2, 3, 1.55, 3.5, 2.6, 2.1, 1.65, 0.6], np.tile([17, 18, 14, 0.41, 0.22, 7, 0.041], 3)
    ]
    sol = least_squares(
        cost, start, bounds=(start - limits, start + limits), x_scale="jac", loss="soft_l1", f_scale=1.5
    )
    shape = np.round(sol.x[:8], 3)
    print("FORUM", shape, round(sol.cost, 3))
    result = {}
    for j, cam in enumerate(sol.x[8:].reshape(-1, 7)):
        pts = marks(shape, j)
        rec = describe(pts, cam, SIZE, "Local " + SOURCES[j])
        print(
            NAMES[j],
            cam.round(4),
            "fit",
            round(rec["fit_median"], 2),
            "review",
            round(rec["review_median"], 2),
        )
        if show:
            for ob in rec["observations"]:
                print(
                    ob["point"],
                    *ob["uv"],
                    *(round(float(x), 1) for x in ob["prediction"]),
                    round(float(ob["error_px"]), 1),
                )
        result[NAMES[j]] = rec
    return dict(
        source_id="r11495343",
        since=21,
        units="m",
        warning="Three local 2024 video views and OSM water edges. Hand-read features. Apparent ellipse edges, surface height and camera calibration are approximate.",
        params=dict(zip(TAGS, map(float, shape))),
        cameras=result,
    )


if __name__ == "__main__":
    solve(True)
