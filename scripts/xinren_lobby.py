"""Glazed double-height vestibule and its two covered entrances. The
interior finishes and the centre pair being open are design assumptions."""

from academic_bays import RED
from academic_parts import FRAME, WHITE, chiller, window
from faculty_lettering import board
from shapely import box
from teaching_faces import cornice
from xinren_plan import CENTRE, OPEN, piece

MID = 176.43


def awning(s, mid, w, d, z):
    # Glass in a thin perimeter channel. Tension rods tie the lower edge
    # to the continuous spandrel above.
    b = s.b
    for i in range(9):
        u = mid + w * (i / 8 - 0.5)
        s.box(u, d * 0.5, z - 0.036, 0.069, d, 0.141, "alloy")
        if i < 8:
            for j in range(3):
                s.box(
                    u + w / 16,
                    d * (j + 0.5) / 3,
                    z + 0.042,
                    w / 8 - 0.025,
                    d / 3 - 0.023,
                    0.041,
                    "bayglass",
                )
        if i in (1, 3, 5, 7):
            v = mid + w * (-0.233 if i < 4 else 0.233)
            a = (*s.point(u, d * 0.925), z + 0.141)
            c = (*s.point(v, 0.143), z + 1.884)
            b.rod(a, c, 0.032, "alloy", 10)
            s.box(v, 0.111, z + 1.721, 0.167, 0.266, 0.237, "zinc")
    for j in range(4):
        s.box(mid, d * j / 3, z - 0.045, w + 0.062, 0.097, 0.195 if j == 3 else 0.149, FRAME)
    for t in (-1, 1):
        s.box(mid + t * w * 0.31, d * 0.64, z - 0.077, 0.766, 0.138, 0.045, "luminaire")


def entrance(s, r, west):
    w = s.length
    mid = (s.p[1] - MID) if west else (MID - s.p[1])
    # Fixed glazing at either side with an open double pair in the middle.
    for sign, span in ((-1, mid), (1, w - mid)):
        n = round((span - 2.01) / 1.216)
        pitch = (span - 2.01) / n
        for j in range(n):
            x = mid + sign * (2.01 + pitch * (0.5 + j))
            window(
                s,
                x,
                0.481,
                pitch - 0.029,
                4.866,
                1,
                r,
                depth=0.139,
                fold=False,
                out=0.05,
                head=1.605,
                frame="aluminium",
                glass=r.choice(["mailGlass", "clearview", "slatesash", "mailGlass"]),
            )
            s.box(x, 0.154, 0.514, 0.041, 0.035, 4.16, "steel")
            s.box(x, 0.029, 0.04, pitch, 0.304, 0.474, "greycourse")
            s.box(x, 0.182, 1.227, pitch, 0.018, 0.056, "alloy")
        # Sidelights at the held-open doors.
        window(s, mid + sign * 1.776, 0.126, 0.493, 3.037, 1, r, fold=False, head=0, glass="mailGlass")
        s.box(mid + 1.522 * sign, -0.683, 0.159, 0.053, 1.373, 2.964, "bayglass")
        for z in (0.152, 1.199, 3.037):
            s.box(mid + 1.522 * sign, -0.683, z, 0.106, 1.487, 0.077, "aluminium")
        for v in (0, -1.379):
            s.box(mid + 1.522 * sign, v, 0.164, 0.097, 0.113, 2.989, "aluminium")
        s.box(mid + 1.43 * sign, -1.194, 0.902, 0.034, 0.04, 0.721, "silver")
    window(s, mid, 3.134, 4.012, 2.219, 4, r, fold=False, head=0.465, glass="mailGlass")
    s.box(w / 2, 0.05, 5.348, w + 0.054, 0.321, 1.31, "zinc")
    s.box(w / 2, 0.07, 6.616, w + 0.044, 0.445, 0.225, WHITE)
    s.box(w / 2, 0.094, 6.828, w + 0.06, 0.445, 0.109, FRAME)
    awning(s, mid, 8.976, 3.612, 3.583)
    board(s, mid, 6.028, "仁", "Xinren Building", 0.213, 1.818)
    # Raised sides leave a flat central threshold continuous with courtyard paving.
    for sign in (-1, 1):
        for j in range(3):
            s.box(
                mid + sign * 3.142,
                1.25 - j * 0.348,
                0.037,
                2.686,
                2.549 - 0.706 * j,
                0.158 + 0.126 * j,
                "greycourse",
            )
            s.box(mid + sign * 3.142, 2.48 - j * 0.696, 0.187 + 0.126 * j, 2.711, 0.11, 0.01, "alloy")


def high(s, r):
    w = s.length
    mid = abs(s.p[1] - MID)
    for dx in (-9.116, -6.047, -3.123, 3.123, 6.047, 9.116):
        x = mid + dx
        if not 1.0 < x < w - 1.0:
            continue
        for z in (8.286, 20.157):
            window(s, x, z, 1.576, 1.486, 2, r, out=0.083, head=0, depth=0.232)
        if dx != -3.123:
            chiller(s, x - 0.217, 7.479, 0, scale=0.832)
        s.box(x, 0.041, 10.911, 1.6, 0.144, 7.375, "soffit")
        for z in (11.074, 15.1):
            window(s, x, z, 1.469, 3.13, 2, r, out=0.114, head=0.791, depth=0.248)
        for z in (13.318, 14.927, 17.404):
            s.box(x, 0.162, z, 1.504, 0.076, 0.495, "silver")
    s.box(w * 0.5, 0.039, 18.837, w, 0.178, 0.189, WHITE)
    s.box(w * 0.5, 0.057, 22.836, w, 0.153, 0.274, WHITE)
    window(s, w * 0.5, 23.17, w - 0.421, 1.013, round(w / 0.76), r, out=0.089, depth=0.213, head=0)


def build(kit, r):
    with piece(
        kit,
        "信仁楼 · 东西门厅与双面楼牌",
        interior="Covered passage and door leaves inferred, not surveyed",
    ) as b:
        wall = CENTRE.difference(OPEN)
        b.solid(wall, -0.069, 6.445, RED)
        b.solid(CENTRE, 6.394, 7.435, RED)
        b.solid(box(53.54, 161.73, 65.055, 190.088), 7.427, 24.369, RED)
        for p in (165.511, 187.167):
            s = b.frame((50.22, p), (65.055, p)) if p > 170 else b.frame((65.055, p), (50.22, p))
            s.box(s.length * 0.5, 0.081, 0.032, s.length, 0.206, 6.397, "cream")
            s.box(s.length * 0.5, 0.173, 0.051, s.length, 0.113, 1.035, "greycourse")
            for x in (3.227, 10.911):
                window(
                    s, x, 0.144, 2.074, 3.11, 2, r, out=0.248, depth=0.524, glass="mailGlass", door=True
                )
            s.box(s.length * 0.5, 0.198, 4.241, s.length, 0.333, 0.325, WHITE)
        b.box(57.57, MID, 6.231, 14.818, 21.664, 0.204, "soffit")
        for x in (51.578, 55.658, 59.621, 63.914):
            for y in (169.384, 173.151, 176.43, 179.702, 183.31):
                b.box(x, y, 6.204, 0.231, 1.212, 0.063, "luminaire")
        for y in (168.121, 184.655):
            for x in (52.104, 62.716):
                b.box(x, y, -0.024, 0.677, 0.614, 6.266, "chalk")
                b.box(x, y, 0.083, 0.794, 0.732, 1.117, "greycourse")
        west = b.frame((50.22, 187.167), (50.22, 165.511))
        east = b.frame((65.055, 165.511), (65.055, 187.167))
        entrance(west, r, True)
        entrance(east, r, False)
        high(b.frame((65.055, 162.2), (65.055, 189.644)), r)
        high(b.frame((53.54, 189.645), (53.54, 162.135)), r)
        # West wall steps back above the shallow lobby, leaving a service ledge.
        terrace = box(50.12, 162.111, 53.72, 190.203)
        cornice(b, terrace, 7.478)
        canopy = box(53.54, 162.01, 65.07, 189.742)
        cornice(b, canopy, 24.487)
        b.solid(box(56.633, 163.14, 57.665, 189.39), 24.533, 24.842, "roofFelt")
        for c in (53.87, 61.861):
            b.box(c, 176, 24.56, 0.277, 25.556, 0.117, "slate")
