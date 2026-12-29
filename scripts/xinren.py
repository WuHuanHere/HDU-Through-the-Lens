"""No. 1, Xinren Building. Linked courtyard of two classroom wings. Keep both
roofs and the curved screen as geometry and the south return open over the road.
"""

from random import Random

from academic_bays import RED, guard
from academic_parts import FRAME, WHITE, gutter, ladder, vent, window
from faculty_lettering import disk
from mesh import segments
from shapely import box, union_all
from teaching_faces import cornice, ends, spandrel, stair
from xinren_annex import build as annex
from xinren_bridge import transit
from xinren_lobby import build as lobby
from xinren_plan import (
    CROWN,
    LEVELS,
    LOCAL,
    N_EXT,
    N_FILL,
    N_SLOT,
    NORTH,
    S_DROP,
    S_EXT,
    SLOT,
    SOUTH,
    UPPER,
    WEST_N,
    piece,
    site,
)

N_HEAD = box(62.729, 194.467, 135.02, 209.409)
S_HEAD = box(64.12, 142.33, 102.27, 157.722)
HIGH = (*LEVELS, UPPER)
MID = LEVELS[-1]
N_LOW = union_all((NORTH.difference(N_SLOT), N_FILL, N_EXT))
S_LOW = union_all((SOUTH, S_EXT))
N_MAIN = (
    box(62.729, 194.467, 128.01, 209.409)
    .union(box(128.01, 198.226, 135.02, 209.409))
    .union(box(128.01, 195.52, 131.07, 198.226))
)


def roof(b, g, z, guarded=True):
    cornice(b, g, z)
    if guarded:
        path = list(g.buffer(-0.309, join_style="mitre").exterior.coords)
        guard(b, path, z + 0.093, 0.948, FRAME)


def east_end(b, r):
    # Straight end walls. The OSM north return ramp sits close to the
    # photographed stairs; its lowest three levels are recessed in plan.
    s = b.frame((135.02, 198.226), (135.02, 209.409))
    ends(s, HIGH)
    disk(s, 203.58 - 198.226, 20.406, "仁", 1)
    s.box(5.594, 0.092, 0.083, 11.195, 0.255, 1.061, "greycourse")
    for x in (0.545, s.length - 0.434):
        gutter(s, x, 26.775, depth=0.171)
    stair(b, 128.01, 191.54, 134.04, 195.52, 29.735, r)
    stair(b, 102.27, 147.55, 107.92, 151.52, 29.013, r)
    s = b.frame((108.68, 151.52), (108.68, 162.2))
    ends(s, LEVELS)
    for j, (z, top) in enumerate(segments(LEVELS)):
        if j in (1, 3, 5):
            window(s, 1.178, z + 0.59, 1.451, top - z - 1.314, 2, r, glass="slatesash")
    if b.kit.info.get("edition", 0) < 45:
        s = b.frame((102.27, 142.33), (102.27, 147.55))
        for h in LEVELS[2:]:
            s.box(2.61, 0.078, h - 0.14, 5.239, 0.174, 0.357, WHITE)
        # No piers or false plinth over the end of w855690481.
        b.solid(S_DROP, 4.202, 4.38, "soffit")
        for h in (6.98, 11.1, 15.2, 19.124, 23.154):
            window(s, 1.039, h + 0.12, 1.8, 2.144, 2, r, head=0.676)
        s = b.frame((128.01, 183.05), (128.01, 191.54))
        s.box(s.length * 0.5, 0.041, 0.071, s.length, 0.143, 1.148, "greycourse")
        for z, t in segments(LEVELS):
            window(s, 3.316, z + 0.716, 6.049, t - z - 1.047, 6, r, head=0.556)
            s.box(3.256, 0.168, z + 0.278, 6.575, 0.377, 0.446, WHITE)
            guard(b, [(128.318, 183.121), (128.318, 189.71)], z + 0.624, 0.847, FRAME)
            window(s, 7.187, z + 0.741, 1.21, t - z - 1.366, 1, r, glass="clearview")
    s = b.frame((128.01, 195.52), (131.07, 195.52))
    for z, t in segments(HIGH):
        window(s, 1.559, z + 0.672, 2.156, t - z - 1.071, 3, r, head=0.501)
    s = b.frame((131.07, 198.226), (135.02, 198.226))
    ends(s, HIGH)
    s = b.frame((108.68, 162.2), (102.27, 162.2))
    for z, t in list(segments(LEVELS))[2:]:
        window(s, 3.137, z + 1.013, 4.215, t - z - 1.81, 4, r)
        s.box(3.219, 0.089, z - 0.146, 6.408, 0.218, 0.371, WHITE)
    for face in [
        b.frame((106.01, 151.52), (108.68, 151.52)),
        b.frame((126.704, 183.05), (128.01, 183.05)),
        b.frame((102.43, 189.644), (102.43, 183.05)),
    ]:
        for z, t in segments(LEVELS):
            window(
                face,
                face.length * 0.5,
                z + 0.583,
                face.length - 0.244,
                t - z - 0.814,
                max(1, round(face.length / 0.901)),
                r,
                head=0.622,
            )
            face.box(face.length * 0.5, 0.108, z - 0.169, face.length, 0.293, 0.327, WHITE)
    s = b.frame((102.43, 183.05), (108.507, 183.05))
    for z, t in list(segments(LEVELS))[2:]:
        window(s, 1.137, z + 0.342, 1.397, t - z - 0.651, 2, r)
        window(s, 4.51, z + 1.078, 2.425, t - z - 1.756, 3, r)
        s.box(s.length * 0.5, 0.13, z - 0.171, s.length, 0.286, 0.264, WHITE)


def upper_strip(b, s, r, z, panes):
    s.box(s.length * 0.5, 0.048, z - 0.088, s.length, 0.227, 3.99, WHITE)
    for i in range(panes):
        pitch = s.length / panes
        x = pitch * (i + 0.5)
        window(
            s,
            x,
            z + 0.822,
            pitch - 0.427,
            2.544,
            round(pitch / 0.874),
            r,
            out=0.186,
            depth=0.317,
            head=0.69,
        )
        s.box(x, 0.183, z + 0.691, pitch - 0.324, 0.461, 0.145, FRAME)
    s.box(s.length * 0.5, 0.166, z + 0.114, s.length, 0.384, 0.227, "alloy")


def north(kit, r, t):
    with piece(kit, "信仁楼 · 北翼、低跨及后侧机房", **t) as b:
        if kit.info.get("edition", 0) >= 45:
            from xinren_drive import N, mass

            mass(b, N_LOW, N, -0.209, 22.876)
        else:
            b.solid(N_LOW, -0.209, 22.876, RED)
        b.solid(N_MAIN, 22.83, 27.129, RED)
        # Alternating light-toned parapets and weathered, dark roof membrane.
        roof(b, N_MAIN, UPPER)
        roof(b, N_EXT, 22.928, False)
        roof(b, box(62.385, 189.644, 102.43, 194.48), 22.923, False)
        roof(b, box(102.43, 189.644, 128.01, 194.48), 23.091, False)
        roof(b, box(49.813, 189.644, 62.73, 209.409), 23.02, False)
        service = box(49.813, 192.203, 62.844, 209.409)
        b.solid(service, 22.901, 30.479, WHITE)
        roof(b, service, 30.593, False)
        loft = box(52.11, 195.313, 60.57, 202.983)
        b.solid(loft, 30.687, 31.525, "roofFelt")
        for y in (202.826, 205.98):
            vent(b, 61.191, y, 30.682, 1.243, 1.184, 1.556)
        b.solid(SLOT, -0.14, 15.045, RED)
        roof(b, SLOT, 15.057, False)
        for a, c in [
            ((53.53, 216.26), (53.53, 209.4)),
            ((59.63, 216.26), (53.53, 216.26)),
            ((59.63, 209.4), (59.63, 216.26)),
        ]:
            s = b.frame(a, c)
            for z, h in segments(LEVELS[:5]):
                window(
                    s,
                    s.length / 2,
                    z + 0.441,
                    s.length - 1.161,
                    h - z - 1.02,
                    round(s.length / 1.099),
                    r,
                )
        s = b.frame((135.02, 209.409), (62.729, 209.409))
        spandrel(s, HIGH, r, 8)
        s = b.frame((62.729, 209.409), (49.813, 209.409))
        spandrel(s, (*HIGH, 30.47), r, 2)
        s = b.frame((49.813, 209.409), (49.813, 197.1))
        spandrel(s, (*HIGH, 30.47), r, 2)
        for z in (23.641, 27.524):
            s = b.frame((61.34, 192.203), (62.844, 192.203))
            window(s, 0.748, z + 0.229, 1.226, 2.473, 1, r)
        s = b.frame((57.061, 192.203), (62.844, 192.203))
        window(s, 2.876, 28.414, 5.339, 1.169, 6, r, head=0)
        # Central bay above the partially screened classroom terrace.
        upper_strip(b, b.frame((62.729, 194.467), (128.01, 194.467)), r, 23.064, 8)
        # Service comb shelters the glazing of the setback.
        for i in range(14):
            x = 93.88 + 0.584 * i
            b.box(x, 191.84, 22.904, 0.214, 5.683, 0.264, WHITE)
        for x in (95.097, 99.705):
            b.box(x, 191.75, 23.178, 0.067, 5.33, 0.095, "alloy")
        for i in range(4):
            for x in (86.644, 108.802):
                vent(b, x + i * 1.133, 194.029, 23.183, 0.979, 0.921, 1.163)
        # Selected roof repairs deliberately aligned to the joint grid.
        b.box(110.435, 199.062, UPPER + 0.09, 6.81, 4.658, 0.01, "slate")
        b.box(120.33, 205.302, UPPER + 0.09, 5.744, 3.057, 0.011, "mastic")
        spandrel(b.frame((65.055, 189.644), (102.43, 189.644)), LEVELS, r, 4)
        spandrel(b.frame((108.507, 183.05), (126.704, 183.05)), LEVELS, r, 2)
        spandrel(b.frame((57.17, 189.644), (65.055, 189.644)), LEVELS, r, 1)
        # Stair blades and the lower metal service shaft over the rear elevation.
        b.solid(WEST_N, -0.142, 22.812, RED)
        roof(b, WEST_N, 22.91, False)
        spandrel(b.frame((40.74, 187.77), (47.245, 187.77)), LEVELS, r, 1)
        spandrel(b.frame((49.813, 197.1), (40.74, 197.1)), LEVELS, r, 1)
        s = b.frame((40.74, 197.1), (40.74, 187.77))
        ends(s, LEVELS)
        for z, h in segments(LEVELS):
            if z < 15 and z > 3:
                continue
            window(s, 4.588, z + 0.877, 7.74, h - z - 1.62, 8, r, out=0.111)


def south(kit, r):
    with piece(kit, "信仁楼 · 南翼、红砖窗间墙与通风百叶") as b:
        primary = S_LOW.difference(S_DROP)
        # The low west face follows the irregular terrace above the annex.
        cut = box(44.348, 142.325, 64.132, 147.917)
        if kit.info.get("edition", 0) >= 45:
            from xinren_drive import S, mass

            mass(b, primary.difference(cut), S, -0.151, 22.655)
        else:
            b.solid(primary.difference(cut), -0.151, 22.655, RED)
        b.solid(box(44.35, 147.9, 49.229, 154.85), -0.171, 19.105, RED)
        b.solid(S_DROP, 4.339, 22.677, RED)
        b.solid(S_HEAD, 22.631, UPPER - 0.057, RED)
        roof(b, S_HEAD, UPPER)
        # The long side roof is one lower, behind the classroom cornice.
        roof(b, box(64.12, 157.722, 102.27, 162.2), 22.799, False)
        roof(b, S_EXT, 22.645, False)
        roof(b, box(44.35, 147.9, 49.23, 162.2), 22.769, False)
        roof(b, box(49.23, 154.8, 64.15, 162.2), 22.753, False)
        # Main classrooms. Lower two horizontal rows and white upper ribbon.
        spandrel(b.frame((65.21, 142.33), (100.59, 142.33)), HIGH, r, 4)
        s = b.frame((100.59, 142.33), (102.27, 142.33))
        for z, h in list(segments(HIGH))[2:]:
            window(s, 0.82, z + 0.351, 1.304, h - z - 0.768, 2, r, out=0.152, head=0.573)
            s.box(0.839, 0.07, z - 0.389, 1.687, 0.286, 0.428, WHITE)
        s = b.frame((102.27, 162.2), (65.055, 162.2))
        spandrel(s, LEVELS, r, 4)
        upper_strip(b, b.frame((102.27, 157.722), (64.12, 157.722)), r, 23.072, 5)
        s = b.frame((64.12, 157.722), (64.12, 142.33))
        s.box(s.length * 0.5, 0.087, 22.832, s.length, 0.185, 3.965, WHITE)
        window(s, 5.483, 24.751, 10.272, 1.471, 10, r, out=0.21)
        ladder(s, 11.632, 22.949, 5.22)
        s = b.frame((44.35, 156.42), (44.35, 147.9))
        spandrel(s, LEVELS, r, 1)
        s = b.frame((47.05, 162.20), (44.35, 162.20))
        for z, h in segments(LEVELS):
            window(s, 1.341, z + 0.467, 1.881, h - z - 1.106, 2, r)
        b.box(76.884, 148.138, UPPER + 0.092, 6.764, 4.13, 0.013, "mastic")
        b.box(90.55, 149.81, UPPER + 0.092, 4.08, 1.66, 0.013, "slate")
        for x in (65.331, 73.75, 82.83, 91.287):
            vent(b, x, 160.87, 22.889, 0.963, 0.781, 0.852)


def western(b, r):
    # Taller stairs framing the west side of the glazed lobby. Distinct
    # wing wall lengths and heights are visible from across the reflecting pool.
    for face, low, hi, outer in [(47.215, 154.758, 161.55, -1), (46.925, 192.126, 198.926, 1)]:
        rear = 57.148
        glass = face + 0.763
        roof_z = 30.689
        d = hi - low
        c = (hi + low) * 0.5
        b.solid(box(glass, low, rear, hi), -0.147, roof_z, "mailGlass")
        for y, sign in ((low, -1), (hi, 1)):
            start = face if sign == outer else face + 2.613
            top = CROWN if sign == outer else 32.062
            b.box((rear + start) * 0.5, y, -0.151, rear - start, 0.368, top + 0.151, RED)
            b.box((rear + start) * 0.5, y, top, rear - start + 0.157, 0.46, 0.129, WHITE)
            for j in range(5):
                b.box(
                    start + (1.464 if sign == outer else rear - start - 1.44),
                    y,
                    top - 2.101 - 2.027 * j,
                    2.935,
                    0.417,
                    0.358,
                    WHITE,
                )
        b.box((glass + rear) / 2, c, 30.451, rear - glass + 0.823, d - 0.185, 0.661, WHITE)
        b.box((glass + rear) / 2, c, 31.1, rear - glass + 0.869, d - 0.144, 0.075, "alloy")
        s = b.frame((glass, hi), (glass, low))
        for k in range(15):
            z = 0.154 + 2.026 * k
            for h in (z, z + 0.883):
                s.box(d * 0.5, 0.206, h, d - 0.245, 0.112, 0.089, FRAME)
            for j in range(5):
                u = 0.164 + (j + 0.5) * (d - 0.328) / 5
                pane = "ivoryglass" if k % 2 == 0 else r.choice(["clearview", "slatesash", "bayglass"])
                s.box(u, 0.116, z, (d - 0.328) / 5 - 0.009, 0.115, 2.032, pane)
                if k % 2 == 0:
                    s.box(u, 0.188, z + 0.194, (d - 0.328) / 5 - 0.057, 0.062, 0.701, "bayglass")
        for j in range(6):
            s.box(0.163 + j * (d - 0.326) / 5, 0.223, 0.115, 0.082, 0.151, 30.456, FRAME)
        # Sash return wraps the outside corner of the inner blade.
        y = c - outer * d * 0.5
        s = (
            b.frame((glass, y), (face + 2.72, y))
            if outer == 1
            else b.frame((face + 2.72, y), (glass, y))
        )
        for j in range(15):
            window(
                s,
                s.length * 0.5,
                0.185 + 2.024 * j,
                s.length - 0.056,
                2.0,
                2,
                r,
                out=0.114,
                depth=0.124,
                fold=False,
                head=0.709,
                profile=0.061,
            )
        y = low if outer == 1 else hi
        s = b.frame((face + 2.65, y), (rear, y)) if outer == 1 else b.frame((rear, y), (face + 2.65, y))
        for j in (8.147, 12.347, 16.269):
            window(s, s.length * 0.5, j, 1.574, 1.748, 2, r, head=0, out=0.281)
        for z in LEVELS[2:-1]:
            s.box(s.length * 0.5, 0.224, z, s.length, 0.172, 0.254, WHITE)
        b.box((glass + rear) * 0.5, c, 31.186, rear - glass - 0.227, d - 0.571, 0.054, "roofFelt")
        if outer < 0:
            b.solid(box(57.148, 154.82, 64.079, 161.93), 22.731, 29.95, WHITE)
            roof(b, box(57.148, 154.82, 64.079, 161.93), 30.083, False)
            s = b.frame((57.148, 154.82), (64.079, 154.82))
            window(s, 3.513, 27.413, 6.348, 1.738, 6, r, head=0.515)
            window(s, 4.242, 25.026, 1.831, 1.791, 2, r, head=0.431)


def build(kit, f, t):
    r = Random(502268385)
    assert f.g.symmetric_difference(site(LOCAL)).area < 0.15
    north(kit, r, t)
    south(kit, r)
    lobby(kit, r)
    annex(kit, r)
    with piece(kit, "信仁楼 · 两座东梯和信仁楼圆牌") as b:
        east_end(b, r)
    with piece(kit, "西广场 · 双塔梯间、红色翼墙和高侧窗") as b:
        western(b, r)
    transit(kit, r)
    if kit.info.get("edition", 0) >= 45:
        from xinren_drive import build as drives

        drives(kit, r)
