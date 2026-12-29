"""Three check views for the hall and flag. Numerical picks are in student_survey;
these poses can be reproduced offline without the private point cloud.
"""

import numpy as np
from banner import CAP, X, Y
from registration import describe, solve_camera
from student import EAST, EAVE, EDGE, RW, STAGE, WEST, WR, R, mainarc, polar, tread
from student_lawn import local
from student_survey import MARKS

CORNERS = {
    "flag": (X, Y, CAP),
    "gate": (*mainarc(WEST), EAVE),
    "west": (*polar(EDGE, WR, -88.441), 9.68),
    "west opening": (*polar(EDGE, WR, -79.56), 8.327),
    "left col": (*polar(EDGE, WR + 0.63, -64.67), 0.099),
    "right col": (*polar(EDGE, WR + 0.63, -42.391), 0.099),
    "block plinth": (*mainarc(WEST), 0.376),
    "pylon L": (214.414, 524.022, 21.296),
    "pylon R": (220.885, 526.647, 21.296),
    "pylon soffit": (220.885, 526.647, 19.594),
    "pylon plinth": (214.414, 524.022, 0.099),
    **{
        "portal post" + s: (*mainarc(a, RW + 0.626), STAGE)
        for s, a in zip("ABCD", (-16.937, -7.998, 1.347, 10.499))
    },
    "portal end": (*mainarc(R), EAVE),
    "portal end base": (*mainarc(R), STAGE),
    "portal left step": (*tread(0, 0), 0.099),
    "ramp head": (247.318, 525.328, 3.016),
    "ramp lamp": (248.342, 519.827, 6.6),
    "ramp foot": (248.342, 519.827, 0.099),
    "aperture L": (*mainarc(51.168), 11.217),
    "aperture R": (*mainarc(56.321), 11.217),
    "east": (*mainarc(EAST), EAVE),
    "west lamp": (220.18, 521.534, 6.61),
    "west lamp base": (220.18, 521.534, 0.099),
    "boulder": (206.797, 521.095, 1.019),
    "inner stairs": (*local(30.346, -0.76), 0.099),
    "stair end": (*local(19.125, -0.76), -1.12),
    "rail west": (*local(30.346, -45.41), 0.099),
}
CONTROLS = {
    "flag",
    "gate",
    "pylon L",
    "pylon R",
    "portal end",
    "west",
    "right col",
    "left col",
    "portal postB",
    "portal postD",
    "aperture L",
    "east",
}


def check(idx, pose, rev=False):
    corners = dict(CORNERS)
    if rev:
        from hall_return import HEAD, LAMP

        corners.update(
            {"ramp head": (*HEAD, 3.898), "ramp lamp": (*LAMP, 6.6), "ramp foot": (*LAMP, 0.099)}
        )
    size = (1000, 563)
    pts = [(s, pos, MARKS[s][idx], int(s in CONTROLS)) for s, pos in corners.items() if idx in MARKS[s]]
    guess = np.array([*pose, 26.4375, 0])
    span = np.array([4, 4, 2, 0.2, 0.2, 4, 0.09])
    sol = solve_camera(
        pts,
        guess,
        (guess - span, guess + span),
        size,
        lambda a: (a - guess) / [1, 1, 0.5, 0.05, 0.05, 0.8, 0.02],
    )
    return describe(pts, sol, size, f"Local 0214_{idx:04}")


def solve(rev=False):
    return dict(
        student=dict(
            since=37 if rev else 36,
            source_id="w502268395",
            warning="Visual checks within a single orbit, not independent survey accuracy. Occlusion at plinths. The flagpole is fixed; the cloth moves.",
            cameras=dict(
                FanStudy=check(274, (234.13, 469.18, 15.26, -0.260968, -0.186071), rev),
                RampStudy=check(14, (226.73, 471.69, 14.95, 0.422869, -0.183668), rev),
                PorticoStudy=check(430, (242.12, 471.49, 15.5, -0.895330, -0.195035), rev),
            ),
        )
    )
