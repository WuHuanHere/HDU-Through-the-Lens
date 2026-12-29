"""Fixed-camera comparison of the south roundel, not a geodetic survey.
The 2017 photo pages do not fix the actual date of capture. Plantings can change.
"""

import json
from pathlib import Path

import numpy as np
from registration import project
from scipy.optimize import least_squares

# Crown, right shoulder, left tip and centre of the round seal, relative to
# a 1000 by 258 construction grid read from HDU 03. Depth from face is an estimate.
DETAIL = np.array(
    [[430, 9, 0.25], [977, 26, 0.21], [10, 145, 0.29], [265, 101, 0], [790, 96, 0], [600, 253, 0.14]]
)
OBS = {
    "Gateway02": [[632, 471.8], [675.4, 473.0], [602.8, 482.0], [622.15, 479.84], [661, 479.8], None],
    "Gateway06": [
        [651, 521.7],
        [679.63, 522.59],
        [629.71, 530.15],
        [643.33, 528.94],
        [668.9, 529.0],
        [658, 537],
    ],
}
# Independently read left and right limits of grass, at approximate terrace level.
RIM = {"Gateway02": [[500, 492], [779, 490]], "Gateway06": [[560.1, 531.0], [755.2, 529.2]]}


def pose(c):
    p, q, l = c["camera"]
    x, y, z = np.subtract(q, p) / 50
    return [*p, np.arctan2(x, y), np.arcsin(z), l, c["roll"], c["shift_y"]]


def xyz(x, y, width, height):
    return np.column_stack(
        [
            x + (DETAIL[:, 0] / 1000 - 0.5) * width,
            y + DETAIL[:, 2],
            0.276 + (1 - DETAIL[:, 1] / 258) * height,
        ]
    )


def estimate(cameras=None):
    cameras = (
        cameras or json.loads(Path("data/metadata/registration.json").read_text())["gateway"]["cameras"]
    )

    def cost(p):
        residual = []
        for name, uv in OBS.items():
            for a, b in zip(project(xyz(*p), pose(cameras[name]), (1280, 720))[:4], uv[:4]):
                residual.extend(a - b)
        return [*residual, (p[3] / p[2] - 0.258) / 0.018]

    fit = least_squares(cost, [2.45, 47, 7.8, 2.01], bounds=([-2, 37, 5, 1], [6, 56, 11, 4]))
    x, y, w, h = fit.x
    checks = {}
    for name, uv in OBS.items():
        predicted = project(xyz(x, y, w, h), pose(cameras[name]), (1280, 720))
        rim = project(
            [[x + 15.5 * d, y + 0.69, 0.286] for d in (-1, 1)], pose(cameras[name]), (1280, 720)
        )
        checks[name] = dict(
            image_size=[1280, 720],
            read=uv,
            projection=np.round(predicted, 3).tolist(),
            fitted_rms_px=round(
                float(np.sqrt(np.mean(np.linalg.norm(predicted[:4] - uv[:4], axis=1) ** 2))), 4
            ),
            review_error_px=[
                round(float(np.linalg.norm(a - b)), 4) for a, b in zip(predicted[4:], uv[4:]) if b
            ],
            rim=RIM[name],
            rim_projected=np.round(rim, 3).tolist(),
        )
    return dict(
        reference=["HDU 02", "HDU 03", "HDU 06"],
        width_m=w,
        height_m=h,
        centre_x_m=x,
        face_y_m=y,
        views=checks,
        limits="Two views at fitted cameras, four apparent landmarks with a height-to-width prior from the ground view. Additional letter and base readings and approximate turf bounds for review only. Not site control. Thickness, face curvature, back and planting inferred.",
    )


if __name__ == "__main__":
    out = estimate()
    Path("data/metadata/stone.json").write_text(json.dumps(out, indent=2) + "\n")
    print(out)


def registration(cameras, library):
    """Solve the cropped eye-level take only after locking the sculpture and library."""
    from registration import describe, solve_camera

    fit = estimate(cameras)
    Path("data/metadata/stone.json").write_text(json.dumps(fit, indent=2) + "\n")
    from boulder import dimensions, front

    dimensions.cache_clear()
    x, y, w, h = dimensions()

    def at(u, v, dy=0):
        xx = x + (u * 0.001 - 0.5) * w
        z = 0.276 + (1 - v / 258) * h
        return (xx, front(xx, z) + dy, z)

    L = library["params"]
    library_front = library.get("front", 517.25)
    points = [
        ("left tip", at(6, 142, 0.24), (605, 462), 1),
        ("right shoulder", at(992, 49, 0.07), (833, 439), 1),
        ("seal", at(267, 103), (663, 455), 1),
        ("shoulder valley", at(353, 26), (684, 437), 1),
        ("rock foot", at(330, 256), (680, 490), 1),
        ("library oculus", (3, library_front - 0.25 + L["sag"], L["oculus_height"]), (729, 407), 1),
        ("middle crown", at(425, 8), (701, 432), 0),
        ("west letter", at(368, 104), (686, 455), 0),
        ("east letter", at(806, 85), (787, 451), 0),
        ("capitals", at(532, 159), (726, 467), 0),
        ("east base", at(815, 254), (790, 488), 0),
        ("tower west", tuple((3 - L["halfwidth"], library_front, L["roof"])), (694, 395), 0),
        ("tower east", tuple((3 + L["halfwidth"], library_front, L["roof"])), (764, 394), 0),
        ("front grass", (2.5, 32.5, 0.286), (720, 524), 0),
    ]
    size = (1400, 602)
    ans = solve_camera(
        points,
        [3.5, 20, 1.33, -0.034, 0.197, 20, -0.008, 0],
        ([-2, 7, 0.6, -0.21, -0.07, 15, -0.033, -0.181], [12, 30, 2, 0.15, 0.38, 31, 0.033, 0.182]),
        size,
        prior=lambda p: [(p[5] - 20) / 0.65, p[6] / 0.007, p[7] / 0.071, (p[2] - 1.42) / 0.29],
    )
    record = describe(points, ans, size, "HDU 03")
    print("STONE", np.round(ans, 3), round(record["fit_median"], 2), round(record["review_median"], 2))
    return dict(
        source_id="HDU 02,03,06",
        since=20,
        units="m",
        warning="Planar tangent distances and manual readings. See stone.json for dimensions. Review points not independent of shape design.",
        params={k: v for k, v in fit.items() if k.endswith("_m")},
        cameras={"Stone03": record},
    )
