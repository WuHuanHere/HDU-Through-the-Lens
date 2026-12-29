"""Independent shifted crops for checking registered buildings against local 0203 stills.
The on-screen pixels below are the observations. No frames or unrounded relative poses distributed.
"""

import numpy as np
from registration import describe, solve_camera
from xinyuan import (
    APSE,
    ARCADE,
    AXES,
    ELBOW,
    FACE,
    GARAGE,
    LEFT,
    NOSE,
    RIGHT,
    SEAM,
    TOP,
)


def crop(name, rect, start, obs):
    x, y, w, h = rect
    assert w * 9 == h * 16
    sx = (x + w / 2 - 1920) / w
    sy = (1080 - y - h / 2) / w
    pts = [(k, coords, [u - x, v - y], use) for k, coords, (u, v), use in obs]
    shifted = [(k, p, [u + w * sx, v - w * sy], use) for k, p, (u, v), use in pts]
    guess = np.r_[start, 26.58 * 3840 / w, 0.0]
    limit = np.array([28, 34, 12, 0.126, 0.119, 10, 0.061])
    pose = solve_camera(
        shifted,
        guess,
        (guess - limit, guess + limit),
        (w, h),
        lambda p: list((p - guess) / [0.875, 1.21, 0.856, 0.01, 0.011, 0.721, 0.006]),
    )
    result = describe(pts, np.r_[pose, sy, sx], (w, h), "Local " + name)
    result["crop_4k"] = list(rect)
    print(
        name,
        "FIT",
        result["fit_count"],
        "REVIEW",
        result["review_count"],
        round(result["fit_median"], 2),
        round(result["review_median"], 2),
        round(result["review_max"], 2),
    )
    return result


def gate_marks():
    pts = []

    def mark(k, p, u, v, fit=0):
        pts.append((k, p, (u, 1140 + v), fit))

    mark("upper back east", [RIGHT, 596.93, GARAGE], 601, 92, 1)
    mark("upper east", [RIGHT, 589.47, GARAGE], 528, 134, 1)
    mark("ladder", [LEFT + 21.561, 589.115, 10.016], 460, 133)
    mark("parapet near east", [RIGHT, FACE, ARCADE], 497, 214, 1)
    mark("parapet near west", [LEFT, FACE, ARCADE], 70, 213, 1)
    mark("east lintel", [RIGHT - 0.531, FACE, 4.186], 493, 251)
    mark("west lintel", [LEFT + 0.621, FACE, 4.186], 86, 250)
    for k, (x, a, b) in enumerate(
        zip(
            AXES,
            [(83, 250), (221, 251), (361, 251), (498, 251)],
            [(95, 318), (232, 317), (374, 317), (506, 319)],
        )
    ):
        mark("lintel span " + str(k), [x, FACE, 4.186], *a)
        mark("foot " + str(k), [x, FACE, 0.138], *b, int(k in (0, 3)))
    for j, (glyph, u, px) in enumerate(
        zip(
            "谨慎驾驶确保安全",
            [0.122, 0.231, 0.324, 0.426, 0.563, 0.671, 0.783, 0.885],
            [128, 174, 214, 255, 317, 363, 409, 453],
        )
    ):
        mark("script " + str(j + 1), [LEFT + (RIGHT - LEFT) * u, FACE - 0.06, 5.316], px, 234)
    return pts


def court_marks(first=False):
    pts = []

    def mark(k, p, u, v, fit=0):
        pts.append((k, p, (u, v + 895), fit))

    mark("garage west", [LEFT, FACE, ARCADE], 654, 320, 1)
    mark("garage east", [RIGHT, FACE, ARCADE], 963, 351, 1)
    mark("garage upper", [RIGHT, 589.47, GARAGE], 998, 281)
    mark("garage back", [RIGHT, 596.93, GARAGE], 1077, 250, 1)
    mark("first post", [AXES[0], FACE, 0.16], 670, 410)
    mark("last post", [AXES[3], FACE, 0.16], 969, 439, 1)
    mark("pier 1", [AXES[1], FACE, 4.186], 757, 361)
    mark("pier 2", [AXES[2], FACE, 4.186], 859, 371)
    mark("main corner", [-119.49, 570.67, TOP] if first else [ELBOW, 570.69, TOP], 253, 177, 1)
    mark("roundel", [-119.18, 572.03, 15.715] if first else [ELBOW + 0.317, 573.462, 15.715], 305, 220)
    mark("arc start", [-119.48, 574.72, TOP] if first else [ELBOW, SEAM, TOP], 380, 151)
    mark("arc nose", [-112.101, 577.91, TOP] if first else [*APSE[6], TOP], 450, 146)
    mark("arc finish", [LEFT, 585.60, TOP] if first else [NOSE, 585.60, TOP], 535, 132)
    mark("canopy east", [LEFT, 583.35, 6.203] if first else [NOSE + 1.931, 585.415, 6.203], 596, 318)
    mark("stair west", [-122.91, 589.35, 24.15] if first else [-121.36, 586.129, 23.42], 489, 57, 1)
    mark("stair corner", [-112.07, 589.35, 24.15] if first else [-112.07, 586.129, 23.42], 587, 65, 1)
    return pts


def solve():
    old = crop(
        "0203_0449-hall",
        (0, 848, 1152, 648),
        [34.89, 435.69, 58.22, -0.336, -0.226],
        court_marks(first=True),
    )
    return {
        "eighth": dict(
            since=31,
            previous={k: old[k] for k in ("fit_median", "review_median", "review_max")},
            source_id="w502268389",
            units="m",
            warning="Geographic envelope retained. The garage-to-wing offset differs. Local camera fit and shape estimates share the same takes.",
            cameras={
                "CoachStudy": crop(
                    "0203_0159-garage",
                    (0, 1096, 640, 360),
                    [7.08, 431.76, 58, -0.055, -0.227],
                    gate_marks(),
                ),
                "FacultyStudy": crop(
                    "0203_0449-hall",
                    (0, 848, 1152, 648),
                    [34.89, 435.69, 58.22, -0.336, -0.226],
                    court_marks(),
                ),
            },
        )
    }


if __name__ == "__main__":
    data = solve()
    for k, p in data["eighth"]["cameras"].items():
        print(k, p["camera"])
        print([(r["point"], r["error_px"]) for r in p["observations"] if r["error_px"] > 12])
