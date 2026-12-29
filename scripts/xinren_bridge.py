"""Footbridge in 0140. A separate solid soffit under each flight,
thirteen treads, three-tier tubular rails, paired bearing columns.
"""

from academic_parts import WHITE, window
from mesh import segments
from xinren_plan import LEVELS, piece

X = 106.378
S_END = 162.20
N_END = 183.05
Z = LEVELS[1]
TOP = 4.989
STATIONS = (
    (S_END, Z),
    (164.88, Z),
    (168.901, TOP),
    (172.941, TOP),
    (176.946, TOP),
    (181.042, Z),
    (N_END, Z),
)
R = 1.521
W = 3.281
STEPS = 13


def slope(b, x, y0, z0, y1, z1, w, h, m):
    start = len(b.v)
    for y, z in ((y0, z0), (y1, z1)):
        b.v.extend([(x - w / 2, y, z - h), (x + w / 2, y, z - h), (x + w / 2, y, z), (x - w / 2, y, z)])
    for face in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        b.face([start + i for i in face], m)


def transit(kit, r):
    with piece(kit, "一教 · 折桥、端台与承重柱", landing_m=Z, upper_deck_m=TOP, rises=STEPS) as b:
        for y, z in STATIONS[1:-1]:
            if abs(y - 172.941) < 0.01:
                continue
            for dx in [-1, 1]:
                b.box(X + dx * 1.412, y, -0.128, 0.406, 0.453, z - 0.129, WHITE)
            b.box(X, y, z - 0.566, 3.208, 0.496, 0.265, WHITE)
        for (a, h), (c, g) in segments(STATIONS):
            t = c - a
            flat = h == g
            slope(b, X, a, h - 0.072, c, g - 0.072, W, 0.338, WHITE)
            if flat:
                b.box(X, (a + c) * 0.5, h - 0.073, W - 0.06, t, 0.073, "greycourse")
            else:
                for i in range(STEPS):
                    d = t / STEPS
                    rise = (g - h) / STEPS
                    top = h + rise * (i + 0.5) + 0.5 * abs(rise)
                    b.box(
                        X,
                        a + d * (i + 0.5),
                        top - abs(rise) - 0.103,
                        W - 0.122,
                        d + 0.001,
                        abs(rise) + 0.103,
                        "greycourse",
                    )
                    for k in (-0.039, -0.066):
                        y = a + d * (i + (1 if h > g else 0)) + k * (1 if h > g else -1)
                        b.box(X, y, top - 0.002, W - 0.399, 0.013, 0.005, "zinc")
            for sign in (-1, 1):
                x = X + sign * R
                slope(b, x, a, h + 0.113, c, g + 0.113, 0.235, 0.504, WHITE)
                for u, radius in ((0.24, 0.026), (0.523, 0.026), (0.792, 0.033)):
                    b.rod((x, a, h + u), (x, c, g + u), radius, "alloy", 10)
        for y, z in STATIONS:
            for sign in (-1, 1):
                x = X + sign * R
                b.box(x, y, z - 0.039, 0.244, 0.254, 0.939, WHITE)
                b.box(x, y, z + 0.899, 0.264, 0.279, 0.037, "porcelain")
        for side in (1, -1):
            s = b.frame(
                (X + side * R, S_END if side == 1 else N_END),
                (X - side * R, S_END if side == 1 else N_END),
            )
            s.box(R, 0.075, Z - 0.047, 2.994, 0.446, 3.137, "soffit")
            window(
                s,
                R,
                Z + 0.013,
                2.679,
                2.624,
                3,
                r,
                depth=0.412,
                door=True,
                out=0.312,
                glass="mailGlass",
            )
            s.box(R, 0.41, 5.737, 3.281, 1.26, 0.187, WHITE)
            s.box(R, 0.41, 5.922, 3.321, 1.302, 0.052, "zinc")
            s.box(R, 0.548, 5.692, 0.743, 0.154, 0.05, "luminaire")
            s.box(R, 0.245, Z - 0.033, 2.808, 0.485, 0.044, "greycourse")
