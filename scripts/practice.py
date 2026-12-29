"""A small warm-up group and independent easy laps on the western oval.

The cadence and foot plant for a relaxed jog are independent of the starters'
motion-capture retarget. Locations are relative to the fitted field, and the
same athletes remain in the scene during a walk, still or reverse view.
"""

from dataclasses import replace
from math import sin, cos, tau
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from body_motion import Pose, BOTH, rx, X, Y, Z, smooth
from campus_edit import LAUNCH, FIRST, LAST, FPS
import track_course as oval
from student_mesh import Figure, TEAM
from student_kit import Character

# Lane, sex/shape, metres down the oval on the start beat, m/s, phase, shirt.
# Keep the practice lanes free of starting blocks for the entire timeline.
EASY = (
    (1, 4, 36.8, 3.178, 0.263, "Jade"),
    (8, 3, 54.16, 3.302, 0.815, "Lemon"),
    (3, 1, 72.21, 3.68, 0.116, "Navy"),
    (5, 3, 98.7, 3.455, 0.292, "Rice"),
    (1, 0, 107.85, 3.521, 0.629, "Sea"),
    (8, 2, 149.71, 3.19, 0.219, "Clay"),
)
CIRCUIT = (
    (23.42, 32.53, 1.187, 2, "Jade"),
    (20.95, 34.83, 2.834, 1, "Oxblood"),
    (26.371, 29.02, 1.086, 0, "Navy"),
    (20.84, 29.147, -0.139, 4, "Sea"),
    (17.34, -29.2, -1.056, 3, "Rice"),
    (19.318, -26.16, -2.43, 1, "Lemon"),
)


def jog(fig, phase, stride):
    p = Pose(fig)
    a = tau * phase
    for side, sg in BOTH:
        f = (phase + (0.5 if side == "R" else 0.0)) % 1
        stance = 0.351
        lead = 0.312
        if f < stance:
            y = lead - f * stride
            elbow = smooth((f / stance - 0.346) / 0.654)
            alpha = 0.154 * (1.0 - smooth(f / 0.092)) - 0.894 * elbow
            lift = 0.0
            pivot = 0.166 if alpha <= 0 else -0.058
        else:
            # Smooth the upswing into a heel-first plant. Endpoint speed
            # balances actual travel along the curve.
            u = (f - stance) / (1.0 - stance)
            rate = -stride * (1.0 - stance)
            path = CubicHermiteSpline(
                (0.0, 0.256, 0.526, 0.832, 1.0),
                (
                    (lead - stance * stride, -0.894, 0.0, 0.166),
                    (-0.546, -1.376, 0.19, 0.153),
                    (-0.098, -0.94, 0.186, 0.107),
                    (0.336, -0.134, 0.076, -0.009),
                    (lead, 0.154, 0.0, -0.058),
                ),
                (
                    (rate, 0.0, 0.191, 0.0),
                    (0.691, -0.387, 0.611, -0.024),
                    (2.02, 2.232, -0.157, -0.226),
                    (0.496, 2.102, -0.497, -0.141),
                    (rate, 0.0, -0.299, 0.0),
                ),
                axis=0,
            )
            y, alpha, lift, pivot = path(u)
        p.shoe(
            side,
            sg * 0.083 * p.scale,
            y * p.scale,
            alpha,
            max(0.0, lift) * p.scale,
            -sg * 0.071,
            pivot * p.scale,
        )
    z = (0.932 - 0.033 * cos(2.0 * a - 1.347)) * p.scale
    p.spine(
        (-0.013 * sin(a), 0.0, z),
        0.137 - 0.015 * cos(2 * a),
        0.047,
        0.126 * cos(a),
        -0.092 * cos(a),
        0.019 * sin(a),
        0.018 * cos(a),
        0.018 * cos(a),
    )
    for side, sg in BOTH:
        swing = sg * cos(a - 0.046)
        up = -0.563 + 0.657 * swing
        angle = 1.356 + 0.152 * swing
        e, w = p.swing(side, up, angle, 0.224, 0.19 + 0.094 * swing)
        phi = up + angle - 0.149
        p.arms(side, e, w, rx(phi) @ (-Z) + sg * 0.041 * X, rx(phi) @ Y, 0.548)
    return p


def drills(fig, phase, style):
    p = Pose(fig)
    t = tau * phase
    down = (1.0 - cos(t)) * 0.5
    for side, sg in BOTH:
        p.shoe(side, sg * (0.206 if style == 0 else 0.177) * p.scale, sg * 0.039, 0.0, 0.0, -sg * 0.125)
    bob = (0.209 if style == 0 else 0.033) * down
    bend = 0.123 + (0.431 if style == 0 else 0.086) * down
    twist = 0.091 * sin(t) if style == 0 else 0.437 * sin(t)
    p.spine(
        (0.0, -0.123 * down if style == 0 else 0.0, (0.925 - bob) * p.scale),
        bend,
        0.12 + 0.14 * down,
        twist,
        0.0,
        0.042 * sin(t),
        0.034 * sin(t),
        0.532 * twist,
    )
    for side, sg in BOTH:
        if style == 0:
            up = 0.21 + 1.029 * down
            angle = 0.353 - 0.148 * down
            e, w = p.swing(side, up, angle, 0.168, 0.133)
        else:
            up = 0.861 + sg * 0.349 * sin(t)
            angle = 0.63 + 0.193 * sg * sin(t)
            e, w = p.swing(side, up, angle, 0.418, 0.127)
        phi = up + angle - 0.152
        p.arms(side, e, w, rx(phi) @ (-Z) + sg * 0.035 * X, rx(phi) @ Y, 0.219)
    return p


def motion(kit, group, code, title, fig, poses, phase, frequency, path, grade, mode, lane):
    from field_team import timetable

    coords = np.stack([pose.bake().astype("f") for pose in poses])
    assert np.max(np.abs(coords[0] - coords[-1])) < 0.0001
    assert coords[:, :, 2].min() > -0.003, (code, coords[:, :, 2].min())
    assert max(max(p.error) for p in poses) < 0.0001
    Character(fig).write(kit, title, coords[0])
    period = len(coords) - 1
    start = FIRST - 2 - period * phase / frequency
    kit.data[code + "time"] = timetable(start, frequency, tuple(range(period + 1)), 0, period)
    kit.data[code + "poses"] = coords[1:]
    kit.data[code + "path"] = path
    x, y, a = path[0, 1:].tolist()
    kit.instance(
        group,
        title,
        (x, y, grade),
        1,
        a,
        athlete=code,
        lane=lane,
        basis="Illustrative physical education session · hm08 CC0",
    )
    kit.info["runners"].append(
        dict(code=code, lane=lane, rig=False, start=start, rate=frequency, mode=mode)
    )


def build(kit, group):
    from athletics import SOIL

    frames = np.arange(FIRST - 5, LAST + 6, 3, dtype=float)
    for n, (lane, i, start, v, phase, top) in enumerate(EASY):
        fig = Figure(replace(TEAM[i], top=top))
        pace = 0.677 + 0.031 * sin(n + 1)
        stride = v * pace / (fig.fitting.height / 1.78)
        samples = [jog(fig, j / 16, stride) for j in range(17)]
        d = start + (frames - LAUNCH) * v / FPS
        x, y, a = np.array([oval.oval(lane, u) for u in d]).T
        path = np.column_stack((frames, x, y, np.unwrap(a))).astype("f")
        motion(
            kit,
            group,
            "lap" + str(n),
            "慢跑 · " + str(n + 1),
            fig,
            samples,
            phase,
            16 / (pace * FPS),
            path,
            oval.GRADE,
            "lap",
            lane,
        )
    pitch = kit.info["athletics"].get("fields")
    if pitch:
        field = pitch[0]
        assert field["uid"] == "w547180568" and abs(field["x"] - oval.X) < 0.001
    for n, (x, y, yaw, i, top) in enumerate(CIRCUIT):
        if pitch:
            assert abs(x) < 0.47 * field["w"] and abs(y) < 0.47 * field["d"]
        fig = Figure(replace(TEAM[i], top=top))
        poses = [drills(fig, j / 12, n % 2) for j in range(13)]
        path = np.array([[f, oval.X + x, oval.Y + y, yaw] for f in (FIRST - 5, LAST + 5)], dtype="f")
        motion(
            kit,
            group,
            "drill" + str(n),
            "热身 · " + str(n + 1),
            fig,
            poses,
            0.173 * n,
            12 / (57.8 + 3.1 * n),
            path,
            SOIL,
            "exercise",
            0,
        )
    with kit.mesh(group, "绕桩折返 · 标志碟", practice=True, basis="Staged training equipment") as b:
        for j in range(6):
            for side in (-1, 1):
                x, y = oval.X + 22.61 + side * 4.56, oval.Y + 24.8 - 3.29 * j
                b.cyl(x, y, SOIL, 0.008, 0.119, "black", 12)
                b.cyl(x, y, SOIL + 0.008, 0.077, 0.117, "orange", 16, 0.038)
                b.ring(x, y, SOIL + 0.084, 0.039, 0.009, 0.008, "yellow", 16)
    print("PRACTICE", len(EASY), len(CIRCUIT), flush=True)
