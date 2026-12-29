"""Block practice, first push and run-out. Times in seconds from toe drive.

Contacts are laid out along a physical straight. Each planted shoe has a
fixed heel/toe pivot in world coordinates until it lifts. The cadence locks
after acceleration, allowing one short set of native shape keys to repeat.
"""

from functools import lru_cache
from math import sin, cos, tau
from pathlib import Path
import json
import numpy as np
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator
from body_motion import BOTH, Pose, X, Y, Z, rx, mix, smooth, unit

FPS = 24
SPEED = 6.41
PUSH = 1.292
FIRST = 9 / FPS
HALF = 6 / FPS
PERIOD = 2 * HALF
COAST = 48
KNOTS = (-60, -40, -32, *range(-27, COAST + 13))
FRONT_OFF = 0.316
REAR_OFF = 0.126


@lru_cache(None)
def capture():
    table = json.loads(
        (Path(__file__).resolve().parents[1] / "data/metadata/sprint-reference.json").read_text()
    )
    samples = np.array(list(table["curves"].values()))
    assert samples.shape == (2, 49, 10) and table["fps"] == 120
    # Cross-fade the ends of the measured angular stream for continuous
    # run-out. Preserve the actual differences between left and right.
    border = 0.5 * (samples[:, :1] + samples[:, -1:])
    delta = border - samples[:, :1]
    samples += delta * np.cos(np.linspace(0, np.pi, 49))[None, :, None]
    return samples


def measured(t, fig):
    phase = ((t - (FIRST - 0.085)) / PERIOD) % 1.0
    a = phase * 48.0
    k = int(a)
    samples = capture()
    live = mix(samples[:, k], samples[:, k + 1], a - k)
    return mix(live[0], live[1], 0.23 + 0.107 * (int(fig.fitting.height * 1000) % 6))


def travel(t):
    t = max(0.0, t)
    if t < PUSH:
        return SPEED * t * t / PUSH * (1 - t / (3 * PUSH))
    return SPEED * (t - PUSH / 3)


def speed(t):
    q = np.clip(t / PUSH, 0, 1)
    return SPEED * q * (2 - q)


def relative(time, foot):
    return time - (FIRST + (HALF if foot == "L" else 0))


def lead_in(v):
    return 0.045 + 0.029 * v


def contact_time(at, scale):
    # Limit the late stance by the reachable distance, not just the clock.
    # A moving toe pivot is accounted for by the foot rotation.
    reach = travel(at) + lead_in(speed(at)) + 0.556 * scale
    lo, hi = 0.0, 0.122 + 0.065 * (1 - smooth((at - FIRST) / 1.1))
    for _ in range(17):
        mid = (lo + hi) * 0.5
        if travel(at + mid) > reach:
            hi = mid
        else:
            lo = mid
    return lo


def ankle(p, side, sg, t):
    scale = p.scale
    a = relative(t, side)
    x = sg * 0.094 * scale
    if a < 0:
        # Ball of the front foot leaves last.
        front = side == "L"
        off = FRONT_OFF if front else REAR_OFF
        drive = smooth(t / off)
        angle = -mix(0.9 if front else 1.035, 1.245, drive)
        angle += 0.021 * (1 - smooth((t + 0.94) / 0.64))
        y = -0.361 if front else -0.682
        if t < off:
            p.shoe(side, x, y * scale - travel(t), angle, 0, -sg * 0.023, 0.167 * scale)
            return
        n = FIRST + (HALF if front else 0)
        u = (t - off) / (n - off)
        v = speed(n)
        start = y * scale - travel(off)
        goal = lead_in(v)
        path = PchipInterpolator(
            (0, 0.3, 0.65, 0.84, 1),
            (
                (start, -1.245, 0),
                (-0.683 * scale if front else -0.528, -1.36, 0.081 if front else 0.103),
                (-0.10 if front else -0.091, -0.881, 0.152),
                (0.133, -0.372, 0.054),
                (goal, -0.064, 0),
            ),
            axis=0,
        )
        y0, angle, h = path(u)
        p.shoe(side, x, y0, angle, max(0, h), -sg * 0.023, 0.167 * scale)
        return
    f = a % PERIOD
    at = t - f
    velocity = speed(at)
    contact = contact_time(at, scale)
    lead = lead_in(velocity)
    if f < contact:
        y0 = travel(at) + lead - travel(t)
        angle = -0.064 - 0.907 * smooth((f / contact - 0.27) / 0.73)
        lift = 0.0
    else:
        d = PERIOD - contact
        q = (f - contact) / d
        y0 = lead + travel(at) - travel(at + contact)
        end = lead_in(speed(at + PERIOD))
        # The heel collects high before the shin unfolds. The foot matches
        # the ground's speed at touchdown and on the final toe push.
        motion = CubicHermiteSpline(
            (0.0, 0.222, 0.535, 0.79, 1.0),
            (
                (y0, -0.971, 0),
                (-0.535 * scale, -1.489, 0.281),
                (-0.021, -1.295, 0.351),
                (0.346, -0.32, 0.159),
                (end, -0.064, 0),
            ),
            (
                (-speed(at + contact) * d, 0, 0.171),
                (1.0, -0.91, 0.936),
                (1.99, 1.87, -0.265),
                (0.745, 2.1, -1.14),
                (-speed(at + PERIOD) * d, 0, -0.173),
            ),
            axis=0,
        )
        y0, angle, lift = motion(q)
    p.shoe(side, x, y0, angle, max(0, lift) * scale, -sg * 0.023, 0.167 * scale)


def sprint(fig, time):
    p = Pose(fig)
    t = time
    s = p.scale
    for side, sg in BOTH:
        ankle(p, side, sg, t)
    move = smooth(t / 0.359)
    set_up = smooth((t + 1.052) / 0.619)
    stride = smooth((t - 0.31) / 1.62)
    cycle = tau * relative(t, "R") / PERIOD
    lean, yaw, roll, tilt, al, ar, fl, fr, kl, kr = measured(t, fig)
    # Early phases are solved against the blocks, with the optical
    # recordings controlling the shoulder belt after the hands release.
    # A short flight after the front foot leaves and a longer first stance.
    base = (0.486 if not fig.fitting.female else 0.479) * (1 - set_up) + (
        0.756 if not fig.fitting.female else 0.728
    ) * set_up
    z = s * mix(base, 0.864 + 0.057 * stride - 0.027 * cos(2 * cycle - 1.24), move)
    bend = mix(
        1.30 + 0.611 * set_up + (0.076 if fig.fitting.female else 0.0),
        0.867 - 0.65 * stride + 0.31 * (lean - 0.627),
        move,
    )
    look = mix(0.911 + 0.552 * set_up, 0.542 - 0.458 * stride, move)
    drive = smooth((t - 0.145) / 0.128)
    twist = mix(-0.118, roll, drive) * move
    turn = mix(0.109, yaw, drive) * move
    p.spine(
        (-0.008 * sin(cycle) * move, -0.126 * (1 - set_up) * s, z),
        bend,
        look,
        twist,
        turn,
        0.77 * tilt * move,
        0,
        0.022 * cos(cycle) * move,
    )
    for side, sg in BOTH:
        raw, flex = (al, fl) if side == "L" else (ar, fr)
        # Retarget pitch and elbow flexion from marker-space into our
        # pelvis-relative posture. A stronger first drive than at speed.
        beat = mix(-sg, np.clip((raw + 0.928) / 0.89, -1.0, 1.0), drive)
        up = mix(-0.817 - sg * 0.927, raw + 0.74 * (lean - bend) + 0.105, drive)
        flex = mix(1.437 - 0.302 * sg, flex, drive)
        forward = smooth((beat - 0.36) / 0.53)
        back = smooth((-beat - 0.42) / 0.51)
        span = smooth((t - 0.19) / 0.13) * (0.36 if fig.fitting.female else 0.94)
        spread = 0.335 - span * (0.192 * back + 0.123 * forward)
        across = -0.226 + 0.426 * forward + span * 0.263 * back
        e, w = p.swing(side, up, flex, spread, across)
        phase = up + flex - 0.171
        hand = unit(rx(phase) @ (-Z) + sg * max(0.0, -0.024 * beat) * X)
        thumb = rx(phase) @ Y
        rise = smooth(t / (0.207 if side == "R" else 0.23))
        if rise < 1:
            dest = np.array(
                (
                    sg * 0.224 * s,
                    0.439 * s - travel(t),
                    (0.20584 if not fig.fitting.female else 0.182) * s,
                )
            )
            e0, w0 = p.reach(side, dest, np.array((sg * 0.411, -0.987, 0.028)))
            sh = p.shoulder(side)
            # Conserve lengths through the hand release.
            elbow = sh + unit(mix(e0, e, rise) - sh) * p.arm[side][-2]
            wrist = elbow + unit(mix(w0 - e0, w - e, rise)) * p.arm[side][-1]
            e, w = elbow, wrist
            hand = unit(mix(unit(0.35 * Y - Z), hand, rise))
            thumb = unit(mix(-sg * X, thumb, rise))
        p.arms(side, e, w, hand, thumb, mix(0.063, 0.683, rise))
    p.start = t
    return p
