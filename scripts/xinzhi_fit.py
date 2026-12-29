"""Recreate projected camera studies using only sparse measurements.
Do not geolocate any of the aerial poses. They are local comparisons.
"""

import json
from pathlib import Path

import numpy as np
from registration import describe, solve_camera
from xinzhi_plan import (
    BADGE_Y,
    DECK,
    EAST,
    EAST_WALL,
    FOOT,
    HEIGHT,
    LOW,
    NORTH,
    OWNER,
    SOUTH,
    TIERS,
    WALL_H,
    WALL_N,
    WALL_S,
    WEST,
    E,
    N,
    S,
    W,
)

FRONT = {
    "se shoulder": (E, S, HEIGHT),
    "se edge": (E, S, TIERS[3]),
    "se head": (E, S, TIERS[2]),
    "se opening": (E, 308.48, HEIGHT),
    "end of fins": (E, 308.171, TIERS[1]),
    "glass bridge south": (E - 1.392, 317.154, 14.775),
    "glass bridge bottom": (E - 1.392, 317.154, 11.168),
    "glass bridge north": (E, 341.142, 14.775),
    "end of bridge": (E, 341.142, LOW),
    "wall ne": (EAST_WALL, WALL_N, WALL_H),
    "badge": (EAST_WALL + 0.148, BADGE_Y, 9.038),
    "v slot": (EAST_WALL, WALL_S + 12.084, 9.756),
    "north shoe": (EAST_WALL, WALL_N, DECK),
    "south base": (EAST_WALL, WALL_S, 2.341),
    "post": (-90.516, 316.727, DECK),
    "column": (-90.516, 316.727, LOW),
    "north stair start": (FOOT, 332.813, 0.105),
    "n grass": (FOOT, 340.861, 7.166),
}
# Keep the original observation IDs but state orientation explicitly. The
# historical crop labels are not compass points.
REAR = {
    **{
        k + " " + suffix: (x, y, h)
        for k, (x, y) in zip(("NE", "NW", "SE"), ((W, N), (W, S), (E, N)))
        for suffix, h in [("cap", HEIGHT), ("down", LOW), ("head", TIERS[2]), ("balcony", TIERS[3])]
    },
    "Court NE": (WEST, NORTH, HEIGHT),
    "Court NW": (WEST, SOUTH, HEIGHT),
    "Court SW": (EAST, SOUTH, HEIGHT),
    "Court SE": (EAST, NORTH, HEIGHT),
    "wing NE": (-178.427, 365.642, 9.816),
    "wing chamfer": (-178.427, 349.715, 9.816),
    "wing base": (-178.427, 349.715, 0.099),
    "rear NW": (-169.107, 286.372, 9.835),
    "rear end": (-169.107, 286.372, 0.099),
    "rear C": (-169.107, 302.444, 9.835),
    "rear shoe": (-169.107, 302.444, 0.099),
}
SLOTS = {
    "outboard": (E, S, TIERS[3]),
    "opening edge": (-116.517, S, TIERS[3]),
    "return": (-108.594, S, TIERS[3]),
    "join": (-116.517, S, TIERS[4]),
    "return top": (-108.594, S, TIERS[4]),
}
SUNFLOWERS = {
    "east eave S": ((E, S, HEIGHT), (301, 132), 1),
    "high break S": ((E, 308.48, HEIGHT), (571, 219), 1),
    "high break N": ((E, 311.481, HEIGHT), (605, 232), 0),
    "east eave N": ((E, N, HEIGHT), (945, 343), 1),
    "band S": ((E, S, TIERS[3]), (278, 257), 1),
    "band N": ((E, N, TIERS[3]), (964, 415), 0),
    "soffit S": ((E, S, TIERS[2]), (270, 302), 0),
    "soffit N": ((E, N, TIERS[2]), (972, 442), 1),
    "stone S": ((EAST_WALL, WALL_S, WALL_H), (128, 342), 1),
    "stone N": ((EAST_WALL, WALL_N, WALL_H), (732, 432), 1),
    "emblem": ((EAST_WALL + 0.148, BADGE_Y, 9.038), (648, 438), 0),
    "brush start": ((EAST_WALL + 0.105, BADGE_Y - 3.914, 7.928), (566, 454), 0),
    "brush end": ((EAST_WALL + 0.105, BADGE_Y + 3.734, 7.928), (718, 470), 0),
    "slit 1": ((EAST_WALL, WALL_S + 3.728, WALL_H - 0.122), (279, 367), 0),
    "slit 2": ((EAST_WALL, WALL_S + 5.414, WALL_H - 0.122), (343, 376), 0),
    "slit 3": ((EAST_WALL, WALL_S + 12.084, WALL_H - 0.122), (533, 406), 1),
    "bridge N": ((E, 341.142, 14.775), (874, 468), 0),
}


def official():
    pts = [(k, p, uv, use) for k, (p, uv, use) in SUNFLOWERS.items()]

    def prior(p):
        return [(p[5] - 17) * 3.1, p[6] * 22, (p[2] - 2.79) * 0.71]

    size = (1227, 818)
    opt = solve_camera(
        pts,
        [-54.61, 296.677, 2.581, -1.115, 0.332, 17, 0.017],
        ([-70, 270, 0.382, -2.0, -0.1, 13, -0.15], [-24, 341, 10, -0.5, 0.678, 24, 0.15]),
        size,
        prior,
    )
    return describe(pts, opt, size, "HDU 0")


def solve(debug=False):
    src = json.loads(Path("data/metadata/xinzhi-study.json").read_text())
    cams = {"SunflowerStudy": official()}
    for tag, seq, ids, labels, points, fixed in [
        (
            "east",
            "0197",
            [14, 419, 486, 554, 621, 689],
            ["XinzhiStudy", "ScreenStudy", "PortalStudy", "TrussStudy", "SkewStudy", "BrassStudy"],
            FRONT,
            (
                "se shoulder",
                "se edge",
                "wall ne",
                "glass bridge south",
                "glass bridge north",
                "south base",
                "end of fins",
                "post",
            ),
        ),
        (
            "rear",
            "0064",
            [14, 597],
            ["FourthWingStudy", "FinRoofStudy"],
            REAR,
            (
                "NE cap",
                "NW cap",
                "SE cap",
                "NE down",
                "NW down",
                "NE balcony",
                "SE balcony",
                "wing chamfer",
                "Court SE",
                "rear C",
            ),
        ),
        (
            "south",
            "0070",
            [14, 456],
            ["RustStudy", "BayStudy"],
            SLOTS,
            ("outboard", "opening edge", "return"),
        ),
    ]:
        for i, label in zip(ids, labels):
            row = src[tag]
            size = (1000, 563)
            pts = []
            for k, v in points.items():
                if k not in row["marks"]:
                    continue
                obs = row["marks"][k]
                uv = (obs if tag == "rear" else obs["uv"]).get(str(i))
                if uv:
                    pts.append((k, v, (np.array(uv) / 3.84).tolist(), k in fixed))
            if tag == "rear":
                init = np.r_[
                    ([-299, 550, 93] if i == 14 else [-249, 507, 106]), 2.27, -0.349, 26.46, -0.02
                ]
                sig = np.r_[20, 20, 13, 0.127, 0.138, 0.81, 0.043]
            else:
                init = np.array(row["poses"][str(i)])
                sig = (
                    np.r_[2.23, 2.26, 1.67, 0.039, 0.032, 0.884, 0.022]
                    if tag == "east"
                    else np.r_[0.53, 0.53, 0.566, 0.009, 0.009, 0.16, 0.012]
                )

            def prior(p, i0=init, d=sig):
                return (p - i0) / d

            cam = solve_camera(pts, init, (init - 3.0 * sig, init + 3.0 * sig), size, prior)
            data = describe(pts, cam, size, f"Local {seq}_{i:04}")
            cams[label] = data
    if debug:
        for k, c in cams.items():
            print(
                k,
                c["fit_count"],
                c["review_count"],
                np.round([c["fit_median"], c["review_median"], c["review_max"]], 2),
                np.round(c["camera"][0], 2),
            )
    return {
        "xinzhi": dict(
            since=55,
            source_id=OWNER,
            warning="Local comparison only. 0070 and 0197 informed dimensions. 0064 images solved individually. HDU 00 compares stone and panel edge, not the year of the seasonal planting.",
            cameras=cams,
        )
    }


if __name__ == "__main__":
    solve(True)
