"""HDU Through the Lens, 24 fps. Physical paths, 120 bpm, one camera per shot.

Uses the direction and framing of v68, but distances follow arc length and
cuts land on phrases in the actual recording. Includes shutter handles.
"""

from math import sin, cos, dist, pi, radians
from functools import lru_cache
from bisect import bisect_right
import track_course as track
from flight_edit import FPS, BEAT, BPM, FIRST, SHOTS, evaluate

NAME = "逐光 · HDU Through the Lens"
# Original shot index and end beat. No stone orbit or separate track inserts.
# 56.48–112.48 and 144.48–184.48 in Scott Buckley's Born Of The Sky.
PLAN = (
    (1, 10),
    (2, 16),
    (3, 28),
    (5, 36),
    (6, 44),
    (7, 50),
    (8, 60),
    (9, 68),
    (10, 74),
    (11, 82),
    (12, 92),
    (13, 96),
    (14, 112),
    (15, 118),
    (16, 126),
    (17, 132),
    (18, 152),
    (21, 164),
    (22, 172),
    (23, 180),
    (24, 192),
)
TOTAL = PLAN[-1][1] * BEAT
LAST = FIRST + TOTAL - 1
LAUNCH = FIRST + 141 * BEAT
assert TOTAL == FPS * 96 and BPM == 120 and BEAT == 12
BEARING = -96.0


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (10.0 + t * (-15.0 + 6.0 * t))


def blend(a, b, t):
    return a + (b - a) * t


def pursuit(seconds, bend):
    """One eased braking into pursuit, one eased release to the finish.

    Integrate velocity in metres. Catch the start on the beat; give the
    runner time to accelerate alongside us before passing his shoulder.
    """

    def ramp(t, a, b):
        if t <= a:
            return 0.0
        if t >= b:
            return t - (a + b) / 2
        u = (t - a) / (b - a)
        return (b - a) * u**3 * (1.0 - u * 0.5)

    approach = (2.68, 4.4)
    fly = (5.52, 7.54)
    moment = 4.5
    anchor = 3.02
    pace = 7.42
    duration = 10.0 - 1 / FPS
    middle = sum(approach) * 0.5
    release = sum(fly) * 0.5
    entry = (bend + anchor - pace * (moment - middle)) / middle
    exit_speed = (92.5 - anchor - pace * (release - moment)) / (duration - release)
    return (
        -bend
        + entry * seconds
        + (pace - entry) * ramp(seconds, *approach)
        + (exit_speed - pace) * ramp(seconds, *fly)
    )


def running(t):
    # Roll out of the bend onto the same tangent. Angular velocity falls
    # smoothly to zero before the lens reaches the block line. Focus pulls
    # forward to the runner then releases to the far end of the straight.
    r = track.radius(track.HERO) + 0.735
    bend = -r * radians(BEARING)
    d = pursuit(t * (10.0 - 1 / FPS), bend)
    a = min(0.0, d / r)
    x = track.X + r * cos(a) - 1.24 * ease((d - 18.0) / 65.0)
    x -= 0.114 * ease((d + 21.0) / 24.0) * (1.0 - ease((d - 7.0) / 10.0))
    y = track.BASE + r * sin(a) + max(0.0, d)
    z = 1.223 + 14.38 * (1 - ease((d + bend + 20.0) / (bend + 23.0))) + 15.6 * ease((d - 47.0) / 66.0)
    # The dip is centred on the first two strides. Pitch recovers for the
    # run through the finish gates, followed by a lift over the outside edge.
    z += 0.295 * ease((d - 2.0) / 11.0) - 0.677 * ease((d - 16.0) / 19.0)
    u = max(0.0, min(1.0, (d + 25.0) / 27.0))
    az = blend((d + 10.4) / r, 0.0, ease(u))
    az += 0.114 * ease((d + 12.0) / 18.0) * (1 - ease((d - 7.0) / 13.0))
    az += 0.494 * ease((d - 40.0) / 56.0)
    down = 0.318 * (1 - ease((d + bend + 4.0) / 69.0)) + 0.112
    down += (
        0.031 * ease((d + 13.0) / 14.0)
        - 0.151 * ease((d + 0.6) / 11.0)
        + 0.051 * ease((d - 14.0) / 13.0)
    )
    down += 0.081 * ease((d + 8.0) / 12.0) * (1.0 - ease((d - 9.0) / 12.0))
    down += 0.214 * ease((d - 47.0) / 46.0)
    focus = (
        24.0
        - 21.77 * ease((d + 20.0) / 29.0)
        - 1.06 * ease((d - 6.0) / 7.0)
        + 35.0 * ease((d - 14.0) / 27.0)
    )
    bank = (
        -10.6
        + 8.7 * ease((d + 29.0) / 36.0)
        + 2.33 * ease((d - 6.0) / 25.0)
        + 8.24 * ease((d - 47.0) / 44.0)
    )
    bank += 3.7 * ease((d + 1.0) / 10.0) * (1 - ease((d - 13.0) / 17.0))
    p = x, y, z
    target = (x - focus * sin(az) * cos(down), y + focus * cos(az) * cos(down), z - focus * sin(down))
    return p, target, radians(bank)


@lru_cache(None)
def lookup(path):
    pts = [evaluate(path, i / 512) for i in range(513)]
    table = [0.0]
    for a, b in zip(pts, pts[1:]):
        table.append(table[-1] + dist(a, b))
    return [x / table[-1] for x in table]


def parameter(path, t):
    if isinstance(path, dict) or len(path) < 3:
        return t
    table = lookup(tuple(path))
    i = min(len(table) - 2, max(0, bisect_right(table, t) - 1))
    return (i + (t - table[i]) / (table[i + 1] - table[i])) / (len(table) - 1)


def pose(shot, frame):
    t = (frame - shot["first"]) / (shot["last"] - shot["first"])
    v = t + shot["ramp"] * sin(2 * pi * t) / (2 * pi)
    n = shot["source"]
    if n == 18:
        return running(v)
    f = parameter(shot["eye"], v)
    p = evaluate(shot["eye"], f)
    q = evaluate(shot["aim"], f)
    a, b = shot["bank"]
    roll = radians(blend(a, b, ease(t)))
    if n == 3:
        # Start on the truss and end on the name stone without an orbit.
        m = ease((t - 0.50) / 0.56)
        q = tuple(blend(x, y, m) for x, y in zip(q, (2.531, 48.1, 1.37)))
    if n == 21:
        # Hold the warm windows and copper reflection in the frame even at
        # peak transverse speed. A quiet horizon as the drum pattern drops.
        q = evaluate(shot["aim"], ease(t))
    return p, q, roll


def edit():
    start = FIRST
    for k, (n, end) in enumerate(PLAN, 1):
        slug, section, sky, _, lens, fstop, eye, aim, bank, _ = SHOTS[n - 1]
        bank = tuple(0.52 * v for v in bank)
        ramp = 0.0
        if n == 1:
            bank = (-2.45, 0.7)
        if n == 2:
            bank = (2.1, 4.0)
        if n == 3:
            eye = [(3.3, -32, 3.2), (2.73, -7.5, 3.02), (3.08, 18.5, 2.72), (3.16, 37.73, 1.96)]
            aim = [(3, 20, 6.25), (3, 47, 3.1)]
            section = "南门 · 桁架到校名石"
            lens = 24
        if n == 5:
            bank = (2.49, -1.3)
        if n == 6:
            lens = 31
        if n == 8:
            bank = (-4.32, -6.2)
        if n == 9:
            sky = "passage"
            bank = (1.24, -1.45)
        if n == 10:
            bank = (-4.9, -2.0)
        if n == 11:
            eye = [(-7.1, 433.1, 2.27), (-6.3, 442.2, 1.78), (-5.2, 450.9, 1.84)]
            aim = [(-11.1, 446.45, 1.36), (-11.4, 451.65, 1.3), (-8.52, 459.0, 1.74)]
            bank = (0.65, -0.73)
        if n == 12:
            eye = dict(eye, radius=99.2, start=-119, end=-62, height=(13.82, 37.1))
            aim = [(3, 527, 24.6), (3, 527, 26.3)]
            bank = (-2.95, -1.3)
        if n == 14:
            section = "学林街 · 一年"
            sky = "seasons"
            eye = [(-126, 619.1, 3.15), (-103, 620.2, 2.31), (-78, 620.27, 2.71), (-53, 619.85, 3.27)]
            aim = [(-89, 620.38, 4.77), (-41, 620.32, 4.52), (-13, 619.82, 5.21)]
            lens = 27
            bank = (1.08, -0.61)
        if n == 15:
            eye = dict(eye, start=-129, end=-71)
            bank = (-2.4, -5.31)
        if n == 16:
            sky = "dapple"
            bank = (0.87, -1.17)
        if n == 17:
            eye = [(-190, 548, 28), (-202, 527, 16), (-225.7, 524, 4.65)]
        if n == 18:
            slug = "Sprint"
            section = "田径场 · 入弯、越肩、冲线"
            eye = aim = None
            bank = (-10.6, 8.67)
            lens, fstop = 23, 7.1
            ramp = 0.0
        if n == 21:
            section = "月雅湖 · 暮色塔影"
            sky = "blue"
            lens = 34
            fstop = 5.0
            bank = (1.35, -1.12)
            aim = [(19, 5.4, 7.27), (27, 6.4, 7.73)]
        if n == 22:
            # Slightly less ground per beat when returning to the aerial.
            eye = [(39, 557, 91), (8, 521, 78), (-16, 485, 80)]
        if n == 24:
            bank = (-1.32, 0.0)
        stop = FIRST + end * BEAT
        shot = dict(
            name=f"D{k:02} {slug}",
            section=section,
            source=n,
            weather=sky,
            beats=(stop - start) // BEAT,
            lens=lens,
            fstop=fstop,
            first=start,
            last=stop - 1,
            eye=eye,
            aim=aim,
            bank=bank,
            ramp=ramp,
        )
        shot["entry"], shot["start_target"], _ = pose(shot, start)
        shot["exit"], shot["end_target"], _ = pose(shot, stop - 1)
        yield shot
        start = stop


def samples():
    for shot in edit():
        a, b = shot["first"], shot["last"]
        yield from (a, (a + b) // 2, b)


if __name__ == "__main__":
    import sys, json

    if "--samples" in sys.argv:
        print(*samples())
    else:
        print(
            json.dumps(
                dict(fps=FPS, bpm=BPM, start=FIRST, last=LAST, launch=LAUNCH, shots=list(edit())),
                ensure_ascii=False,
                indent=2,
            )
        )
