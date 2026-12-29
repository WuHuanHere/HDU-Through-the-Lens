"""Small, fictional groups on the wide landing, away from the doors.

Reuse the same CC0 parametric clothed bodies and metre-scale IK as the walkers.
Only upper-body attention changes. Both shoes are planted throughout.
"""

from math import atan2, cos, sin

import numpy as np
from body_motion import BOTH, Pose, X, Y, Z, rx
from library_porch import LEVEL, C
from pack_webbing import tailor
from student_kit import Character
from student_mesh import CLOSET, Figure

GROUP = "55a · 门厅等候 | Landing"
# (metres relative to the central door, y, wardrobe, foot angle offset,
#  occasional gesturing arm, cycle duration in frames)
PAIRS = (
    ((-11.84, 535.61, 2, 0.31, -1, 157), (-10.71, 536.07, 4, -0.17, 0, 191)),
    ((5.24, 535.45, 0, -0.34, 0, 149), (5.46, 536.56, 3, 0.51, 1, 215)),
    ((10.84, 535.79, 1, -0.28, 1, 201), (11.95, 535.51, 6, 0.33, 0, 167)),
)


def pose(fig, k, off, arm, respond):
    p = Pose(fig)
    u = p.scale
    # The asymmetric plant, pelvic and counter-shoulder rotation are fixed.
    # Blend only closely related relaxed poses. No sliding or root movement.
    for side, sign in BOTH:
        p.shoe(
            side,
            sign * (0.13 + 0.028 * cos(k)) * u,
            sign * 0.121 * cos(k * 1.357) * u,
            yaw=-sign * (0.117 + 0.064 * sin(1 + k)),
        )
    p.spine(
        (0.046 * sin(k + 1.5) * u, 0, 0.952 * u),
        (0.083 if fig.fitting.bag else 0.037) + 0.028 * respond,
        0.067 + 0.074 * cos(3.57 * k) + respond * (0.066 if arm else 0.18),
        -0.28 * off + respond * 0.068 * (arm or 1),
        0.067 * sin(k),
        0.033 * cos(1 + k),
        0.078 * sin(k) - 0.052 * respond,
        -0.892 * off - 0.146 * respond * (arm or 1),
    )
    for side, sign in BOTH:
        active = arm == sign
        up = -0.167 + 0.064 * sin(k + sign)
        flex = 0.304 + 0.092 * sin(1.63 * k + sign)
        spread = 0.207 - 0.031 * cos(k)
        if active:
            up += 0.113 + 0.18 * respond
            flex += 0.887 + 0.467 * respond
            spread += 0.12 * respond
        elbow, wrist = p.swing(side, up, flex, spread, 0.231 if active else 0.07)
        angle = up + flex - 0.104
        # Thumb faces up on a hand extended in conversation.
        p.arms(
            side,
            elbow,
            wrist,
            rx(angle) @ (-Z) + sign * 0.051 * X,
            rx(angle) @ Y - sign * (0.64 * X if active else 0.0),
            0.175 if active else 0.35,
        )
    assert max(p.error) < 0.001, p.error
    return p


def visitors(kit):
    rows = []
    for a, b in PAIRS:
        for source, partner in ((a, b), (b, a)):
            x, y, k, off, arm, duration = source
            az = atan2(x - partner[0], partner[1] - y) + off
            fig = Figure(CLOSET[k])
            tailor(fig)
            model = Character(fig, pack=True, tailored=True)
            name = f"门厅 · 等候 {k + 1}"
            rest = model.shape(pose(fig, k, off, arm, 0))
            glance = model.shape(pose(fig, k, off, arm, 1))
            model.write(kit, name, rest)
            key = "attention" + str(k)
            assert key not in kit.data
            kit.data[key] = np.ascontiguousarray(glance, dtype="f")
            delta = np.linalg.norm(rest - glance, axis=1)
            feet = (rest[:, 2] < 0.13) | (glance[:, 2] < 0.13)
            assert abs(rest[:, 2].min()) < 0.003
            assert min(rest[:, 2]) > -0.003 and max(delta[feet]) < 0.0003
            assert 0.04 < max(delta) < 0.38
            kit.instance(
                GROUP,
                name,
                (C + x, y, LEVEL + 0.0015),
                1,
                az,
                attention=key,
                landing_top="Campus · " + fig.fitting.top,
                landing_bottom="Campus · " + fig.fitting.bottom,
                basis="Fictional adult student. MakeHuman CC0. Paired, planted IK and original gestures.",
            )
            rows.append([key, int(duration), (27 * k + 14) % 111, bool(arm)])
    kit.info["visitors"] = rows
