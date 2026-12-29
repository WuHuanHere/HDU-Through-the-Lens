"""Photographic inferences for the south gate. All numbers in metres except image coordinates.
The lateral span is from HDU. The node is a map landmark, not the centre of a measured slab.
"""

import numpy as np
from scipy.optimize import least_squares

SPAN = 74.6
BAYS = 54
D = SPAN / BAYS
W, E = 12, 39
MID = (W + E) / 2
fields = "axis south depth low rise west_lift east_lift mesh_depth north_lift rake blade_x blade_y height width crest shoulder_x shoulder_y shoulder_height shoulder_width rail_top".split()
prior = np.array(
    [
        3.0,
        -0.2,
        10.2,
        5.16,
        0.05,
        0.58,
        4.3,
        1.32,
        1.72,
        3.4,
        31.5,
        4.6,
        27.5,
        5.35,
        2.1,
        2.15,
        2.9,
        23.4,
        4.0,
        20.4,
    ]
)
sigma = np.array(
    [
        0.54,
        1.2,
        1.45,
        0.88,
        0.5,
        0.46,
        1.12,
        0.37,
        0.72,
        1.6,
        1.4,
        1.24,
        1.01,
        0.48,
        0.39,
        0.76,
        0.74,
        1.5,
        0.47,
        1.97,
    ]
)


def net(p, i, j, above=False):
    """Lower chord, with a staggered upper chord connecting the cell pyramids."""
    axis, y, d, z, r, w, e, h, dz, rake, *_ = p
    t = i / BAYS
    v = j / 7
    t0 = 0.22
    s = (t - t0) / (1 - t0)
    bend = max(0, (t - 0.68) / 0.32) ** 3
    x = axis + (i - MID) * D + rake * (v + 0.29 * v * (1 - v)) * bend
    u = y + v * d
    k = z + r * s + (e * s * s if s > 0 else w * ((t - t0) / t0) ** 2) + v * dz * (0.015 + 1.04 * bend)
    return x, u, k + (h if above else 0)


def tower(p):
    x, y, h, w, ring, sx, sy, sh, sw, top = p[10:]
    x += p[0]
    y += p[1]
    return x, y, h, w, h - ring, x + sx, y - sy, sh, sw, top


def features(p, k):
    x, y, h, w, rz, sx, sy, sh, sw, roof = tower(p)
    if k == 3:
        # HDU 04, read at 1800x1200. Only a subset of corners have stable identifications.
        pts = [
            ("blade east", (x + w / 2, y + 0.36, h), (229, 134), 1),
            ("blade west", (x - w / 2, y + 0.36, h), (288, 173), 1),
            ("round opening", (x, y + 0.36, rz), (259, 198), 0),
            ("west reveal", (x + 0.61, y + 0.36, h - 4.73), (249, 256), 0),
            ("shoulder south", (sx + sw, sy, sh), (151, 209), 1),
            ("shoulder north", (sx + sw, sy + 2.28, sh), (200, 207), 1),
            ("southeast at grade", (sx + sw, sy, 0.11), (148, 715), 1),
            ("stair roof", (sx + 0.15, y + 1.21, roof), (268, 273), 1),
            ("east end", net(p, BAYS, 0), (93, 476), 1),
            ("east end high", net(p, BAYS - 0.5, 0.5, True), (106, 450), 0),
            ("east end return", net(p, BAYS - 0.5, 6.5, True), (237, 396), 1),
            ("support near", net(p, E + 2, 7), (442, 576), 0),
            ("support far", net(p, E - 2, 7), (476, 599), 1),
        ]
        for i, v in enumerate([327, 379, 431, 485, 539, 592, 643], 1):
            pts.append(
                (
                    "stair eave " + str(i),
                    (sx + 0.15, y + 1.21, roof * (1 - i / 8.25)),
                    (265 - i * 0.3, v),
                    0,
                )
            )
        return pts
    out = []

    def mark(name, pt, targets, keep=True):
        if targets[k] is not None:
            out.append((name, pt, targets[k], int(keep)))

    # HDU 02 and 06 downscaled 5000x2813. Entry23 is a cropped Commons panorama.
    for a, name, u, v, z in [
        (W - 2, "west outer", (333, 602), (483, 649), None),
        (W + 2, "west inner", (411, 601), (529, 649), None),
        (E - 2, "east inner", (879, 603), (798, 650), (675, 346)),
        (E + 2, "east outer", (957, 605), (845, 651), (747, 346)),
    ]:
        mark(name + " foot", (*net(p, a, 0)[:2], 0.16), [u, v, z])
    for a, name, u, v, z, keep in [
        (W - 2, "west outer node", (332, 536), (483, 613), None, False),
        (W + 2, "west inner node", (412, 536), (529, 613), None, True),
        (E - 2, "east inner node", (879, 507), (799, 598), (675, 252), True),
        (E + 2, "east outer node", (958, 500), (846, 595), (747, 245), False),
        (26, "centre node", (656, 529), (666, 609), None, False),
        (0, "west tip", (130, 528), (366, 610), None, False),
        (BAYS, "east tip", (1213, 464), (995, 576), None, True),
    ]:
        mark(name, net(p, a, 0), [u, v, z], keep)
    mark("east return", net(p, BAYS, 7), [(1222, 440), (1014, 540), None], False)
    mark("east ridge", net(p, BAYS - 0.5, 6.5, True), [(1208, 415), (1009, 528), None])
    mark("west ridge", net(p, W + 0.5, 6.5, True), [(399, 495), (521, 584), None])
    mark("centre ridge", net(p, MID, 6.5, True), [(645, 492), (660, 576), None], False)
    mark("south crest", net(p, 26.5, 0.5, True), [(665, 506), (670, 596), None], False)
    mark("east ridge over post", net(p, E + 0.5, 6.5, True), [(903, 467), (818, 564), None], False)
    mark("south chord over outer post", net(p, E + 1.5, 0.5, True), [None, None, (731, 225)], False)
    mark("rear foot", (*net(p, E - 2, 7)[:2], 0.15), [(854, 574), (789, 628), (628, 335)], True)
    mark("rear node", net(p, E - 2, 7), [(856, 490), (788, 575), (628, 264)], False)
    mark("blade left", (x - w * 0.5, y, h), [(1058, 234), (913, 440), (808, 8)])
    mark("blade right", (x + w * 0.5, y, h), [(1131, 234), (956, 441), (871, 9)])
    mark("roundel", (x, y - 0.04, rz), [(1095, 262), (935, 457), (840, 34)], False)
    mark("blade opening", (x - 0.49, y, h - 4.73), [(1087, 301), (929, 478), (838, 70)], False)
    mark("shoulder left", (sx, sy, sh), [(1116, 291), (944, 480), (873, 46)])
    mark("shoulder right", (sx + sw, sy, sh), [(1176, 290), (979, 480), (925, 47)])
    mark("pier base", (sx + sw, sy, 0.2), [None, None, (936, 336)], False)
    mark("stair head", (sx - 0.94, sy - 0.18, roof), [(1100, 330), (936, 501), (868, 81)])
    mark(
        "western stair edge", (sx - 1.88, sy - 0.18, roof), [(1088, 330), (931, 501), (858, 82)], False
    )
    for i in [1, 2, 3, 4, 5, 6]:
        mark(
            "stair floor " + str(i),
            (sx + 0.15, sy - 0.18, roof * (1 - i / 8.25)),
            [
                (1119 - i * 2, [365, 398, 430, 463, 493, 526][i - 1]),
                (945 - i * 1.7, [519, 537, 554, 572, 589, 607][i - 1]),
                (880 + i, [113, 143, 175, 206, 236, 265][i - 1]),
            ],
            False,
        )
    mark("portal roof", (3, 520.46, 51.57), [(641, 238), (641, 169), (429, 287)])
    mark("library oculus", (3, 520.2, 43.94), [(641, 251), (641, 182), (429, 294)], False)
    mark("tripod", (2.45, 320, 17.08), [(642, 308), (644, 273), (429, 314)])
    mark("tripod stairs", (2.45, 310, 0.12), [(642, 350), (644, 312), None], False)
    mark("north garden", (2.6, 116, 0.11), [(638, 419), (648, 429), None], False)
    mark("flower bed", (2.5, 48, 0.41), [(640, 490), (657, 536), None])
    return out


def solve(debug=False):
    from registration import describe, project

    sizes = [(1280, 720), (1280, 720), (960, 367), (1800, 1200)]
    seeds = [
        [2, -101, 22, 0, -0.045, 41, 0, 0],
        [-1, -167, 62, 0, -0.15, 42, 0, 0],
        [-1, -70, 1.65, 0.06, 0.05, 32, 0, 0.12],
        [116, 58, 1.70, -1.84, 0.04, 35, 0, 0],
    ]

    def cost(arr):
        p = arr[: len(prior)]
        residuals = list(2.8 * (p - prior) / sigma)
        residuals.extend(
            [min(0, p[11] - p[16] - 1.63) * 20, (p[11] - p[16] - 1.8) * 2.15, (p[15] - 1.35) * 2.4]
        )
        for k in range(4):
            pose = arr[len(prior) + 8 * k : len(prior) + 8 * (k + 1)]
            _, xyz, targets, _ = zip(*(point for point in features(p, k) if point[-1]))
            residuals.extend(
                ((project(xyz, pose, sizes[k]) - targets) * [1, 1.25, 0.89, 0.68][k]).ravel()
            )
            residuals.extend(
                [
                    pose[6] * 130,
                    (pose[5] - [41, 42, 28, 38][k]) * [0.28, 0.28, 0.27, 0.185][k],
                    pose[7] * [180, 180, 14, 260][k],
                ]
            )
            if k >= 2:
                residuals.append((pose[2] - 1.58) * 10)
        return residuals

    sol = least_squares(
        cost,
        np.r_[prior, np.ravel(seeds)],
        bounds=(
            np.r_[
                prior - 3.3 * sigma,
                [-12, -240, 11, -0.2, -0.5, 20, -0.06, -0.05],
                [-13, -310, 24, -0.2, -0.6, 20, -0.06, -0.05],
                [-24, -130, 0.84, -0.4, -0.15, 14, -0.06, -0.15],
                [65, 15, 0.65, -2.6, -0.06, 15, -0.08, -0.06],
            ],
            np.r_[
                prior + 2.7 * sigma,
                [15, -54, 45, 0.2, 0.02, 75, 0.06, 0.05],
                [14, -80, 115, 0.2, 0.03, 75, 0.06, 0.05],
                [23, -24, 3, 0.4, 0.38, 52, 0.06, 0.35],
                [195, 123, 4.4, -1.23, 0.28, 70, 0.08, 0.06],
            ],
        ),
        loss="soft_l1",
        f_scale=3.5,
        x_scale="jac",
    )
    p = np.round(sol.x[: len(prior)], 3)
    params = dict(zip(fields, p.tolist()))
    print("GATE", params)
    views = {}
    for k, (n, source) in enumerate(
        zip(
            ["Gateway02", "Gateway06", "Entry23", "Gateway04"],
            ["HDU 02", "HDU 06", "entry23", "HDU 04"],
        )
    ):
        pose = sol.x[len(prior) + 8 * k : len(prior) + 8 * (k + 1)]
        pts = features(p, k)
        rec = describe(pts, pose, sizes[k], source)
        views[n] = rec
        print(
            n,
            np.round(pose, 4),
            "fit",
            round(rec["fit_median"], 2),
            "review",
            round(rec["review_median"], 2),
            "worst",
            round(rec["review_max"], 2),
        )
        if debug:
            for r in rec["observations"]:
                print(
                    r["point"].ljust(25),
                    r["role"],
                    r["uv"],
                    np.round(r["prediction"], 1),
                    np.round(r["error_px"], 1),
                )
    # Distinct 2007 portrait. Hold the entire structure fixed. The sun and trees are not tie points.
    x, y, h, w, rz, sx, sy, sh, sw, roof = tower(p)
    pts = [
        ("blade east", (x + w / 2, y + 0.36, h), (111, 6), 1),
        ("blade west", (x - w / 2, y + 0.36, h), (144, 28), 1),
        ("round opening", (x, y + 0.36, rz), (127, 42), 0),
        ("shoulder south", (sx + sw, sy, sh), (71, 54), 1),
        ("shoulder north", (sx + sw, sy + 2.28, sh), (97, 50), 0),
        ("southeast at grade", (sx + sw, sy, 0.11), (71, 344), 1),
        ("stair roof", (sx + 0.15, y + 1.21, roof), (140, 88), 0),
        ("east end", net(p, BAYS, 0), (41, 208), 1),
        ("east end high", net(p, BAYS - 0.5, 0.5, True), (50, 193), 0),
        ("near pier", net(p, E + 2, 7), (226, 260), 1),
        ("far pier", net(p, E - 2, 7), (245, 272), 0),
        ("west foot", (*net(p, W - 2, 7)[:2], 0.15), (342, 344), 0),
        ("west tip", net(p, 0, 7), (368, 300), 1),
    ]
    for i, v in enumerate([120, 151, 182, 211, 242, 273, 302], 1):
        pts.append(("stair eave " + str(i), (sx + 0.15, y + 1.21, roof * (1 - i / 8.25)), (139, v), 0))
    sz = 480, 640
    from registration import solve_camera

    cam = solve_camera(
        pts,
        [112, 35, 1.55, -1.74, 0.01, 58, 0],
        ([60, 12, 0.54, -2.45, -0.29, 22, -0.08], [205, 118, 4, -1.14, 0.28, 105, 0.08]),
        sz,
        lambda pose: [(pose[2] - 1.6) * 6, pose[6] * 60, (pose[5] - 58) * 0.12],
    )
    rec = describe(pts, cam, sz, "HDU 17")
    views["Gateway17"] = rec
    print("Gateway17", np.round(cam, 3), round(rec["review_median"], 2), round(rec["review_max"], 2))
    if debug:
        for r in rec["observations"]:
            print(
                r["point"].ljust(25),
                r["role"],
                r["uv"],
                np.round(r["prediction"], 1),
                np.round(r["error_px"], 1),
            )
    return dict(
        since=14,
        units="m",
        span_m=SPAN,
        source_id="n1971944001",
        params=params,
        cameras=views,
        warning="Fixed published lateral span. Photo priors and estimated joints, no measured datum, member schedule or as-built drawings.",
    )


if __name__ == "__main__":
    solve(True)
