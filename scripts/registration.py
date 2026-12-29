"""Architectural photo calibration. Perspective and shape estimates only, no mapping control."""

import json
import os
from pathlib import Path

# Pin the decomposition layout used to produce the reference poses. The default
# depends on the host. Even a few micrometres move vertices across float32 bins.
if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "16"

import numpy as np
from scipy.optimize import least_squares

root = Path("data/metadata")


def basis(pose):
    u, v = pose[3:5]
    r = np.array((np.cos(u), -np.sin(u), 0.0))
    d = np.array((np.sin(u) * np.cos(v), np.cos(u) * np.cos(v), np.sin(v)))
    up = np.cross(r, d)
    if len(pose) >= 7:
        r, up = np.cos(pose[6]) * r + np.sin(pose[6]) * up, np.cos(pose[6]) * up - np.sin(pose[6]) * r
    return r, d, up


def project(xyz, pose, size):
    r, d, up = basis(pose)
    relative = np.array(xyz) - pose[:3]
    depth = relative @ d
    return (
        np.array(size) / 2
        + (np.array([0, pose[7] * size[0]]) if len(pose) > 7 else 0.0)
        + (np.array([-pose[8] * size[0], 0]) if len(pose) > 8 else 0.0)
        + size[0] * pose[5] / 36 * np.column_stack((relative @ r, -relative @ up)) / depth[:, None]
    )


def describe(pts, pose, size, source):
    name, xyz, uv, keep = zip(*pts)
    keep = np.array(keep, bool)
    predicted = project(xyz, pose, size)
    error = np.linalg.norm(predicted - uv, axis=1)
    _, d, _ = basis(pose)
    return dict(
        roll=float(pose[6]) if len(pose) >= 7 else 0.0,
        **({"shift_y": float(pose[7])} if len(pose) > 7 else {}),
        **({"shift_x": float(pose[8])} if len(pose) > 8 else {}),
        reference=source,
        dimensions=list(size),
        camera=[pose[:3].tolist(), (pose[:3] + d * 50).tolist(), float(pose[5])],
        fit_count=int(sum(keep)),
        review_count=int(sum(~keep)),
        fit_median=float(np.median(error[keep])),
        review_median=float(np.median(error[~keep])),
        review_max=float(max(error[~keep])),
        observations=[
            dict(
                point=n,
                xyz=list(p),
                uv=list(t),
                prediction=list(np.round(v, 3)),
                error_px=round(float(e), 3),
                role="fit" if use else "review",
            )
            for n, p, t, v, e, use in zip(name, xyz, uv, predicted, error, keep)
        ],
    )


def solve_camera(points, initial, bounds, size, prior=None):
    _, x, y, _ = zip(*(p for p in points if p[-1]))

    def cost(par):
        residuals = (project(x, par, size) - y).flatten()
        if prior:
            return np.r_[residuals, prior(par)]
        return residuals

    return least_squares(cost, initial, bounds=bounds, x_scale="jac", loss="soft_l1", f_scale=5).x


# tower front anchored to OSM's southern edge. Depth and sag are nominal.
def library_points(shape, angle=False, front=517.25):
    half, h, wing, pitch, low, portal, span, oculus, radius, sag = shape
    x0 = 3

    def at(x, z, y=0):
        return (x0 + x, front + sag * (1 - (x / half) ** 2) + y, z)

    if not angle:
        # 2025 report. Separate camera+shape anchors from repeatable window checks.
        pts = [
            ("west wing", (-55.05, 531.54, wing), (146, 472), 1),
            ("east wing", (60.7, 529.9, wing), (1124, 466), 1),
            ("roof left", at(-half, h), (442, 121), 1),
            ("roof right", at(half, h), (842, 122), 1),
            ("left at grade", at(-half, 0.12), (469, 620), 1),
            ("right at grade", at(half, 0.12), (818, 616), 1),
            ("parapet at centre", at(0, h), (644, 129), 0),
            ("west reveal", at(-span, portal), (520, 514), 1),
            ("east reveal", at(span, portal), (770, 512), 1),
            ("oculus centre", at(0, oculus, -0.25), (644, 201), 1),
            ("oculus right", at(radius, oculus, -0.25), (684, 201), 1),
            ("oculus top", at(0, oculus + radius, -0.25), (644, 161), 0),
            ("oculus bottom", at(0, oculus - radius, -0.25), (644, 242), 0),
        ]
        for i, y in enumerate([480, 444, 408, 371, 334, 297, 259, 221, 184]):
            pts.append(
                (
                    "west end course " + str(i + 1),
                    at(-half * 0.92, low + pitch * i),
                    (473 - round(1.12 * i), y),
                    i in [0, 8],
                )
            )
        return pts
    pts = [
        ("roof left", at(-half, h), (437, 299), 1),
        ("roof right", at(half, h), (784, 41), 1),
        ("west reveal", at(-span, portal), (435, 696), 1),
        ("east reveal", at(span, portal), (824, 637), 1),
        ("oculus centre", at(0, oculus, -0.25), (601, 277), 1),
        ("oculus right", at(radius, oculus, -0.25), (640, 252), 0),
        ("oculus left", at(-radius, oculus, -0.25), (561, 299), 0),
        ("roof centre", at(0, h), (599, 217), 0),
    ]
    # Ends of the long window bands (including the small side slot).
    for side, marks in [
        (
            -1,
            [
                (390, 649),
                (399, 596),
                (406, 547),
                (414, 502),
                (419, 462),
                (426, 427),
                (430, 393),
                (436, 363),
                (440, 336),
            ],
        ),
        (
            1,
            [
                (896, 535),
                (878, 454),
                (862, 389),
                (845, 327),
                (830, 270),
                (817, 217),
                (804, 173),
                (792, 134),
                (781, 102),
            ],
        ),
    ]:
        for i, mark in enumerate(marks):
            pts.append(
                (
                    ("west" if side < 0 else "east") + " row " + str(i + 1),
                    at(side * half * 0.92, low + pitch * i),
                    mark,
                    i in [0, 8],
                )
            )
    return pts


def historical(shape, front=517.25):
    """Hold all dimensions fixed. Fit only a camera to the 2012 oblique view."""
    half, h, wing, pitch, low, portal, span, oculus, radius, sag = shape

    def at(x, z, y=0):
        return (3 + x, front + sag * (1 - (x / half) ** 2) + y, z)

    pts = [
        ("roof left", at(-half, h), (325, 53), 1),
        ("roof right", at(half, h), (469, 229), 1),
        ("west reveal", at(-span, portal), (323, 386), 1),
        ("east reveal", at(span, portal), (477, 446), 1),
        ("oculus centre", at(0, oculus, -0.25), (394, 202), 0),
        ("oculus left", at(-radius, oculus, -0.25), (379, 175), 0),
        ("oculus right", at(radius, oculus, -0.25), (412, 225), 0),
    ]
    # centres of the narrow slots on either side, digitised on a 2× crop
    for side, marks in [
        (
            -1,
            [
                (270, 577),
                (286, 485),
                (297, 405),
                (305, 341),
                (315, 285),
                (323, 231),
                (330, 191),
                (335, 155),
                (340, 119),
            ],
        ),
        (
            1,
            [
                (671, 790),
                (662, 733),
                (653, 678),
                (645, 632),
                (637, 587),
                (631, 546),
                (624, 507),
                (618, 474),
                (613, 440),
            ],
        ),
    ]:
        for j, (x, y) in enumerate(marks):
            pts.append(
                (
                    ("west" if side < 0 else "east") + " slot " + str(j + 1),
                    at(side * half * 0.8905, low + pitch * j, 0.15),
                    (160 + x / 2, 28 + y / 2),
                    j in [0, 8],
                )
            )
    size = (800, 533)
    p = solve_camera(
        pts,
        [-33, 494, 1.7, 0.76, 0.66, 16, 0],
        ([-66, 450, 0.75, 0.1, 0.28, 11, -0.32], [-13, 513, 4, 1.3, 1.1, 32, 0.32]),
        size,
        prior=lambda p: [(p[2] - 1.65) * 6, (p[5] - 16.1) * 2.5, p[6] * 15],
    )
    return describe(pts, p, size, "HDU 15")


def library():
    size = 1280, 720
    # Priors stabilise a near-frontal, narrow-baseline inverse problem.
    prior = np.array([21.9, 51, 15, 4.1, 15.4, 12.4, 14.1, 43.6, 4.3, 3.25])
    sd = np.array([2.0, 5.5, 2.5, 0.48, 1.8, 1.65, 1.6, 5, 0.65, 1.65])

    def residual(p):
        shape = p[6:]
        _, x, y, _ = zip(*(q for q in library_points(shape) if q[-1]))
        uv = project(x, p[:6], size)
        return np.r_[
            (uv - y).flatten(),
            (shape - prior) / sd * 2.5,
            (p[5] - 38) / 20 * 3,
            (shape[7] - shape[4] - 7.5 * shape[3]) * 5,
        ]

    ans = least_squares(
        residual,
        np.r_[[3, 385, 33, 0, -0.055, 34], prior],
        bounds=(
            [-18, 235, 8, -0.17, -0.35, 17, 17.5, 42, 10, 3.15, 12, 9.5, 11, 37, 3, 1],
            [19, 452, 65, 0.17, 0.05, 90, 26, 62, 21, 5.3, 19, 16, 18, 53, 5.6, 7],
        ),
        x_scale="jac",
        loss="soft_l1",
        f_scale=4,
    )

    # The ground-level photo constrains the curvature, using its EXIF equivalent only as a soft prior.
    # Retain a set of window edges for out-of-fit residuals across both photos.
    def side_residual(p, shape):
        _, x, y, _ = zip(*(q for q in library_points(shape, True) if q[-1]))
        return np.r_[
            (project(x, p, (960, 720)) - y).flatten(),
            (p[2] - 1.65) * 8,
            (p[5] - 24.0) * 1.45,
            p[6] * 24,
        ]

    sbounds = ([-8, 405, 0.75, -1.4, 0.01, 11, -0.21], [65, 513, 5, 0.25, 1.5, 60, 0.21])
    both = least_squares(
        lambda p: np.r_[residual(p[:-7]), side_residual(p[-7:], p[6:-7]) * 0.62],
        np.r_[ans.x, [24, 483, 2, -0.57, 0.67, 22, 0]],
        bounds=(
            np.r_[
                [-18, 235, 8, -0.17, -0.35, 17, 17.5, 42, 10, 3.15, 12, 9.5, 11, 37, 3, 1], sbounds[0]
            ],
            np.r_[[19, 452, 65, 0.17, 0.05, 90, 26, 62, 21, 5.3, 19, 16, 18, 53, 5.6, 7], sbounds[1]],
        ),
        x_scale="jac",
        loss="soft_l1",
        f_scale=4,
    )
    shape = np.round(both.x[6:-7], 2)
    tags = "halfwidth roof wing pitch first_centre lintel half_opening oculus_height oculus_radius sag".split()
    pts = library_points(shape)
    r = describe(pts, both.x[:6], size, "library25")
    corner = library_points(shape, True)
    side = describe(corner, both.x[-7:], (960, 720), "library26")
    print("LIBRARY", dict(zip(tags, map(float, shape))))
    old = historical(shape)
    for row in [r, side, old]:
        print(
            row["reference"],
            np.round(row["camera"][0], 3),
            round(row["camera"][2], 3),
            "fit",
            round(row["fit_median"], 2),
            "review",
            round(row["review_median"], 2),
            "worst",
            round(row["review_max"], 2),
        )
    return dict(
        source_id="w502268388",
        units="m",
        warning="Joint pose and shape estimate. Fixed OSM wing width and nominal grade. Unknown crop, lens and principal point. Review points not independent validation.",
        params=dict(zip(tags, map(float, shape))),
        cameras={"Library25": r, "Library26": side, "Library15": old},
    )


if __name__ == "__main__":
    from arena_fit import solve
    from gateway_fit import solve as gate

    data = {"library": library(), "arena": solve(), "gateway": gate()}
    from residence_fit import solve as residence

    data["residence"] = residence(data["library"])
    from boulder_fit import registration as stone

    data["roundel"] = stone(data["gateway"]["cameras"], data["library"])
    from forum_fit import solve as plaza

    data["forum"] = plaza()
    (root / "registration.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    from stacks_fit import models

    revised = models(data["gateway"]["cameras"])
    (root / "registration-23.json").write_text(json.dumps(revised, indent=2, ensure_ascii=False) + "\n")
    from wenyi_fit import make as ranks

    rooms = ranks(revised["library"])
    (root / "registration-24.json").write_text(json.dumps(rooms, indent=2, ensure_ascii=False) + "\n")
    from upper_fit import solve as high

    tower = high(revised["library"], rooms)
    (root / "registration-25.json").write_text(json.dumps(tower, indent=2, ensure_ascii=False) + "\n")
    from detail_fit import solve as return_eight

    (root / "registration-31.json").write_text(
        json.dumps(return_eight(), indent=2, ensure_ascii=False) + "\n"
    )
    from xinda_fit import solve as xinda

    (root / "registration-34.json").write_text(json.dumps(xinda(), indent=2, ensure_ascii=False) + "\n")
    from xinda_fit import addition

    (root / "registration-35.json").write_text(
        json.dumps(addition(), indent=2, ensure_ascii=False) + "\n"
    )
    from student_fit import solve as student

    (root / "registration-36.json").write_text(
        json.dumps(student(), indent=2, ensure_ascii=False) + "\n"
    )
    (root / "registration-37.json").write_text(
        json.dumps(student(True), indent=2, ensure_ascii=False) + "\n"
    )
    from xinbo_fit import solve as seven

    (root / "registration-39.json").write_text(json.dumps(seven(), indent=2, ensure_ascii=False) + "\n")
    from xinren_fit import solve as first

    (root / "registration-44.json").write_text(json.dumps(first(), indent=2, ensure_ascii=False) + "\n")
    from east_fit import solve as eastern

    (root / "registration-61.json").write_text(
        json.dumps(eastern(), indent=2, ensure_ascii=False) + "\n"
    )
    from xincheng_fit import solve as sixth

    (root / "registration-58.json").write_text(json.dumps(sixth(), indent=2, ensure_ascii=False) + "\n")
    from xinzhi_fit import solve as fourth

    (root / "registration-55.json").write_text(
        json.dumps(fourth(), indent=2, ensure_ascii=False) + "\n"
    )
    from xinli_fit import solve as third

    (root / "registration-52.json").write_text(json.dumps(third(), indent=2, ensure_ascii=False) + "\n")
    from xinyi_fit import solve as second

    (root / "registration-50.json").write_text(
        json.dumps(second(), indent=2, ensure_ascii=False) + "\n"
    )
    from garden_fit import solve as garden

    (root / "registration-48.json").write_text(
        json.dumps(garden(), indent=2, ensure_ascii=False) + "\n"
    )
    from dining_fit import solve as meals

    (root / "registration-32.json").write_text(json.dumps(meals(), indent=2, ensure_ascii=False) + "\n")
