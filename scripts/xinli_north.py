"""North wing, 0064. Curved ribbon above a sequence of glazed classroom
modules. Roof and courtyard walls partly inferred from the two other wings.
"""

import numpy as np
import xinli_plan as P
from academic_bays import RED, gallery, guard
from academic_parts import FRAME, WHITE, chiller, vent, window
from mesh import segments
from shapely import Polygon, box
from xinli import component, parapet
from xinli_plan import CROWN, curves
from xinli_plan import FLOORS as L
from xinren_lobby import awning

MID = 90.663
W = 10.65


def skin(s, b, r, j):
    l = s.length
    for i, (a, z) in enumerate(segments(L[:6])):
        y = (a + z) / 2
        for x in (0.231, l - 0.231):
            s.box(x, 0.108, a - 0.053, 0.519, 0.52, z - a + 0.271, WHITE)
        s.box(l / 2, 0.081, a - 0.108, l, 0.499, 0.437, WHITE)
        if j == 3 and i <= 1:
            continue
        inset = 1 if i in (0, 4) else 0.574
        if i == 0:
            s.box(l / 2, 0.069, 0.034, l - 0.457, 0.219, 2.426, "yardstone")
            window(
                s,
                l / 2,
                0.643,
                l * 0.679,
                1.496,
                round(l / 1.43),
                r,
                head=0.385,
                out=0.242,
                depth=0.413,
                glass="slatesash",
            )
            continue
        if (j == 1 and i == 4) or (j == 5 and i == 3):
            window(s, l / 2, y - 0.924, 2.372, 1.927, 3, r, head=0.529, out=0.114)
            chiller(s, 2.073, a + 0.693, j, out=0.408, scale=0.851)
        elif j == 0:
            window(s, l / 2, a + 0.11, l - 1.148, z - a - 0.414, 5, r, head=0.793, glass="mailGlass")
            guard(b, [s.point(0.557, 1.081), s.point(l - 0.557, 1.081)], a + 0.174, 1.206, FRAME)
            s.box(l / 2, 0.595, a - 0.092, l - 0.318, 1.367, 0.28, WHITE)
        else:
            w = l - 2 * inset
            s.box(l / 2, 0.062, a + 0.352, l - 0.437, 0.272, z - a - 0.378, RED)
            window(
                s,
                l / 2,
                a + 0.891,
                w,
                z - a - 1.358,
                round(w / 0.91),
                r,
                head=0.997,
                out=0.267,
                depth=0.419,
            )
            s.box(l / 2, 0.331, a + 0.697, w + 0.21, 0.365, 0.264, WHITE)
            for k in (-0.5, 0.5):
                s.box(l / 2 + k * w, 0.297, a + 0.766, 0.157, 0.341, z - a - 1.069, FRAME)
            if i < 4:
                for v in (0.262, 0.742):
                    s.box(l * v, 0.447, a + 0.813, 0.392, 0.497, 3.478, WHITE)
                for h in [1.411, 1.751]:
                    s.box(l / 2, 0.539, a + h, w, 0.055, 0.042, "alloy")
    s.box(l / 2, 0.198, 21.316, l + 0.196, 0.88, 0.948, WHITE)


def windows(b, r):
    # Follow a continuous, shallow circular-looking sweep with a curved
    # footprint. Each curtain wall panel and each mullion is tangent to it.
    xp = np.linspace(55.129, 125.44, 29)
    pts = [(x, float(curves(x))) for x in xp[::-1]]
    for j, (a, c) in enumerate(segments(pts)):
        s = b.frame(a, c)
        w = s.length
        window(s, w / 2, 22.842, w - 0.046, 3.071, 3, r, head=0.994, glass="greyglass", fold=False)
        s.box(0.013, 0.084, 22.402, 0.146, 0.343, 3.936, WHITE)
        s.box(w * 0.5, 0.184, 22.18, w + 0.112, 0.452, 0.733, WHITE)
        s.box(w * 0.5, 0.104, 25.886, w + 0.101, 0.479, 0.961, WHITE)
        s.box(w * 0.5, 0.227, 26.732, w + 0.123, 0.691, 0.483, FRAME)
        for v in (26.127, 26.398):
            for q in (0.249, 0.751):
                s.box(w * q, 0.368, v, w * 0.399, 0.041, 0.098, "grilleIron")
    guard(b, [(x, y + 0.333) for x, y in pts], 22.136, 0.749, FRAME)
    # Two open horizontal bands return into the recessed end.
    path = []
    for x in np.linspace(57.964, 124.184, 55):
        path.append((x, curves(x) + 0.692))
    for p, q in segments(path):
        s = b.frame(q, p)
        s.box(s.length / 2, 0.045, 21.228, s.length + 0.062, 0.544, 0.31, FRAME)
        s.box(s.length / 2, 0.061, 22.222, s.length + 0.055, 0.343, 0.159, FRAME)


def doorway(b, r):
    # A flight seen in the shadow of the trees. The northern path
    # skirts the lower step. Preserve the through route on its north side.
    width = 8.013
    y = 304.916
    s = b.frame((MID + W * 0.5, y), (MID - W * 0.5, y))
    s.box(s.length / 2, -0.348, 0.043, W, 0.96, L[2], RED)
    window(
        s, s.length / 2, 1.644, 7.123, 4.061, 8, r, head=1.117, glass="mailGlass", out=0.216, door=True
    )
    awning(s, s.length / 2, 10.916, 3.786, 5.834)
    for j in range(9):
        v = 0.717 + (8 - j) * 0.345
        z = 0.099 + (j + 1) * 0.171
        s.box(s.length / 2, v, 0.079, width, 0.433, z - 0.08, "yardstone")
        s.box(s.length / 2, v, z - 0.032, width + 0.077, 0.448, 0.039, "forestone")
    s.box(s.length / 2, 0.306, 0.059, width, 0.861, 1.579, "yardstone")
    for u in [1.378, 9.312]:
        s.box(u, 1.659, 0.079, 0.326, 3.372, 0.377, "plinth")
        path = []
        for dist, top in ((0.673, 2.59), (3.433, 1.259)):
            x, Y = s.point(u, dist)
            b.cyl(x, Y, 0.103, top - 0.107, 0.044, "alloy")
            path.append((x, Y, top))
        b.rod(path[0], path[1], 0.052, "silver")
    # The awning corners reach the piers below the lintel.
    for x in (0.305, W - 0.305):
        s.box(x, 0.041, 0.054, 0.584, 0.761, 7.841, WHITE)
    s.box(s.length / 2, 0.204, 7.138, W + 0.271, 0.703, 0.623, WHITE)


def auditorium(kit, r):
    with component(kit, "北翼 · 弧面教室和露台", xinli="north") as b:
        # Between the chord and the true curved fascia the balcony
        # slab projects beyond the classroom wall.
        x = np.linspace(55.129, 125.44, 8)
        a = [(u, float(curves(u)) - 0.759) for u in x]
        lower = (
            Polygon([(55.129, 286.668), (125.44, 287.504), *a[::-1]])
            .union(P.GARDEN_LINK)
            .union(P.NORTHEAST)
        )
        b.solid(lower, -0.122, 21.583, RED)
        b.solid(P.NORTH, 21.456, 21.883, WHITE)
        b.solid(P.NORTH, 21.879, 26.493, RED)
        parapet(b, P.NORTH, CROWN, 1.069, rail=False)
        windows(b, r)
        for i, (p, q) in enumerate(segments(a)):
            s = b.frame(q, p)
            skin(s, b, r, i)
        s = b.frame((60.985, 286.738), (102.717, 287.233))
        gallery(s, L[:6] + (26.396,), r, n=4, ribbon=True)
        s = b.frame((102.73, 284.934), (124.514, 284.934))
        gallery(s, L[:6], r, n=3, plant=True)
        for j, z in enumerate(L[1:6]):
            s = b.frame((125.44, 292.512), (125.44, 298.057))
            window(s, s.length * 0.545, z + 0.914, 2.104, 2.348, 3, r, head=0.413)
            s.box(s.length / 2, 0.127, z - 0.161, s.length, 0.316, 0.276, WHITE)
        for y, Y in ((284.934, 287.422), (287.422, 292.494)):
            x = 124.514 if y < 286 else 131.751
            s = b.frame((x, y), (x, Y))
            for z, h in segments(L[:6]):
                window(
                    s,
                    s.length / 2,
                    z + 0.326,
                    s.length - 0.311,
                    h - z - 0.467,
                    4,
                    r,
                    head=0.866,
                    glass="slatesash",
                )
            s.box(s.length * 0.5, 0.029, 21.428, s.length, 0.336, 0.728, FRAME)
        # Fan rooms at one end of the long lower deck.
        g = box(116.784, 287.881, 125.392, 294.742)
        b.solid(g, 26.332, 30.409, RED)
        parapet(b, g, 31.352, 1.007, rail=False)
        for i in range(3):
            vent(b, 114.521 - i * 1.315, 290.956, 26.451, 0.974, 1.13, 1.644)
        s = b.frame((116.781, 294.739), (116.781, 287.883))
        window(s, 4.93, 26.452, 2.408, 2.408, 3, r, door=True)
    with component(kit, "北门 · 台阶与玻璃雨篷", xinli="north landing") as b:
        doorway(b, r)
