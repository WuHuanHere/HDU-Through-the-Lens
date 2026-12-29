"""The long white eastern shoulders and the freestanding dark glass corner."""

import xinyi_plan as P
from academic_bays import RED, gallery
from academic_parts import FRAME, WHITE, chiller, window
from faculty_lettering import board, disk
from shapely import Polygon, box
from teaching_faces import cornice, spandrel
from xinyi import mesh, through, window_bank
from xinyi_plan import FLOORS as L


def strip(b, x, y, Y, z, top, r, step=0.914):
    s = b.frame((x, y), (x, Y))
    pitch = s.length / round(s.length / step)
    window(
        s,
        s.length * 0.5,
        z,
        s.length - 0.451,
        top - z,
        round(s.length / pitch),
        r,
        head=0.434,
        glass="bayglass",
        fold=False,
    )
    for v in (z - 0.141, top - 0.023):
        s.box(s.length / 2, 0.155, v, s.length + 0.172, 0.489, 0.157, WHITE)


def shafts(b, r):
    # Three pronounced red blades. The narrow glazing reveals a stair at each landing.
    for j, (x, y, X, Y, high) in enumerate(P.TOWERS):
        u = X + (0.773 if j < 2 else 1.677)
        ht = high - 1.318
        b.solid(box(x, y, X - 0.069, Y), -0.049, ht - 0.326, RED)
        for a, x1 in ((y, X), (Y, u)):
            b.box((x + x1) * 0.5, a, -0.079, x1 - x, 0.381, high + 0.011, RED)
            b.box((x + x1) * 0.5, a, high - 0.114, x1 - x + 0.174, 0.409, 0.114, FRAME)
            for k in range(5):
                width = 3.894 if j == 2 else 4.373
                b.box(x1 - width * 0.5, a, high - 2.849 - 2.537 * k, width, 0.43, 0.177, WHITE)
        b.box(X - 0.101, (y + Y) * 0.5, -0.031, 1.064, Y - y - 0.256, ht - 0.261, "mailGlass")
        # Chamfered corner mullions wrap both ends. Darker stair run behind glass.
        s = b.frame((X + 0.398, y + 0.117), (X + 0.398, Y - 0.117))
        length = s.length
        for k in range(15):
            z = 0.139 + k * (ht - 0.753) / 15
            pitch = (ht - 0.753) / 15
            f = "bayglass" if k % 2 else r.choice(["ivoryglass", "slatesash", "greyglass"])
            s.box(length / 2, 0.038, z, length, 0.102, pitch, f)
            s.box(length / 2, 0.098, z, length, 0.176, 0.094, FRAME)
            if k % 2:
                s.box(length / 2, 0.091, z + 0.111, length, 0.107, 0.486, "ivoryglass")
                s.box(length / 2, 0.132, z + 0.558, length, 0.126, 0.043, "alloy")
            else:
                for c in range(11):
                    s.box(
                        0.21 + c * (length - 0.42) / 10,
                        0.124,
                        z + 0.097,
                        0.031,
                        0.038,
                        0.776,
                        "railgrey",
                    )
                s.box(length / 2, 0.133, z + 0.844, length - 0.139, 0.067, 0.035, "alloy")
        for k in range(5):
            s.box(k * length / 4, 0.14, 0.063, 0.087, 0.152, ht - 0.252, FRAME)
        s.box(length / 2, 0.075, ht - 0.682, length + 0.208, 0.781, 0.682, WHITE)
        b.box(x / 2 + X / 2, (Y + y) * 0.5, ht - 0.506, X - x + 0.388, Y - y - 0.312, 0.515, "roofFelt")
        for k in (y + 0.38, Y - 0.38):
            b.cyl(X - 0.083, k, ht, 0.427, 0.059, "alloy", 10)


def arcade(kit, r):
    with mesh(kit, "东侧长廊 · 穿堂和北院车洞") as b:
        through(b, P.EAST, P.CROSS, 27.369, head=6.44)
        # Tall narrow lights, a white belt and small square lights at the upper gallery.
        x = -57.696
        for a, c, n in [
            (144.238, 158.02, 4),
            (162.91, 187.28, 6),
            (187.28, 200.41, 4),
            (205.21, 235.42, 8),
            (240.11, 255.7, 4),
        ]:
            s = b.frame((x, a), (x, c))
            d = s.length / n
            s.box(s.length / 2, 0.042, 18.951, s.length, 0.184, 7.735, WHITE)
            s.box(s.length / 2, 0.121, 26.093, s.length, 0.389, 0.354, FRAME)
            strip(b, x + 0.143, a, c, 24.688, 26.519, r)
            for j in range(n):
                u = (j + 0.5) * d
                window(
                    s, u, 21.265, 1.089, 1.516, 1, r, out=0.214, depth=0.354, head=0, glass="slatesash"
                )
                for low in [7.125, 11.182, 15.242]:
                    window(s, u, low, 1.372, 3.744, 1, r, head=0.551, profile=0.104, glass="greyglass")
                s.box(u, 0.155, 7.008, 1.619, 0.339, 0.161, WHITE)
                for sign in (-1, 1):
                    s.box(u + sign * 0.752, 0.117, 7.149, 0.123, 0.236, 11.682, WHITE)
                if not (172.02 < a + u < 185.22 or 213.2 < a + u < 225.42 or 187.217 < a + u < 200.4):
                    window(s, u, 0.65, 2.183, 4.729, 3, r, head=1.217, glass="mailGlass")
            s.box(s.length * 0.5, 0.039, 6.204, s.length, 0.484, 0.616, WHITE)
        b.solid(P.E_BAY, -0.116, 19.506, RED)
        cornice(b, P.E_BAY, 19.735)
        s = b.frame((-57.692, 187.18), (-50.553, 187.18))
        window_bank(s, L[:5], r, 2, width=1.664)
        for j, z in enumerate(L[1:4]):
            chiller(s, 1.236, z + 0.837, j, scale=0.836)
        strip(b, -50.553, 187.18, 200.68, 16.213, 19.217, r)
        window(s, 3.564, 16.416, 6.831, 2.716, 7, r, head=0.47)
        b.solid(P.E_NORTH, -0.1, 21.983, RED)
        cornice(b, P.E_NORTH, 22.302, rails=True)
        s = b.frame((-51.513, 239.559), (-51.513, 259.575))
        spandrel(s, L[:6] + (22.294,), r, 2, ribbon=True)
        a = b.frame((-51.514, 259.575), (-67.774, 259.575))
        window_bank(a, L[:6] + (22.271,), r, 4)
        parts = [(179.663, 190.266), (211.151, 213.919), (224.733, 237.779)]
        if kit.info["edition"] >= 51:
            parts = [(163.106, 172.867), (184.465, 190.266), (224.753, 237.779)]
        for a, c in parts:
            if c - a > 5:
                window_bank(b.frame((-68.094, c), (-68.094, a)), L[2:], r, max(2, round((c - a) / 4)))
        # Single set of lights above the western side of the south door.
        v, width = 178.64, 10.31
        s = b.frame((-68.094, v + width / 2), (-68.094, v - width / 2))
        window_bank(s, L[2:], r, 2)
        for end in (-1, 1):
            y = v + 5.94 * end
            for x in [-67.714, -62.901, -58.251]:
                b.box(x, y, 0.001, 0.768, 0.757, 6.262, WHITE)
                b.box(x, y, 0.008, 0.883, 0.868, 0.685, "plinth")
            b.box(-62.864, y, 5.872, 10.691, 0.781, 0.493, WHITE)
        b.box(-62.873, v, 6.112, 10.909, width + 1.002, 0.234, "soffit")
        for y in (v - 2.7, v + 2.7):
            for x in [-60.09, -65.56]:
                b.box(x, y, 6.028, 0.239, 1.319, 0.139, "lamp")
        for y in (172.896, 184.412):
            side = b.frame((-68.09, y), (-57.697, y)) if y > 175 else b.frame((-57.697, y), (-68.09, y))
            window(side, 5.19, 0.114, 7.332, 3.498, 8, r, head=0.983, door=True, glass="mailGlass")
            side.box(5.19, 0.217, 3.6, 8.598, 0.651, 0.34, WHITE)
            if kit.info["edition"] >= 51:
                # Raise the bottom line clear of the shallow shelf in pedestrian views.
                for u in (4.657, 5.723):
                    side.box(u, 0.119, 4.463, 0.049, 0.249, 0.408, "zinc")
                board(side, 5.19, 4.704, "义", "Xinyi Building", 0.209, w=2.134)
            else:
                board(side, 5.19, 4.308, "义", "Xinyi Building", 0.144, w=2.134)

        # Retain a clear opening at the service door to the second quadrangle.
        for y in (213.936, 224.734):
            for x in (-67.712, -58.238):
                b.box(x, y, -0.04, 0.681, 0.519, 6.201, WHITE)
                b.box(x, y, 0.012, 0.767, 0.554, 0.732, "plinth")
        b.box(-62.881, 219.353, 5.975, 10.542, 10.798, 0.314, "soffit")
        s = b.frame((-68.094, 224.731), (-68.094, 213.939))
        window_bank(s, L[2:], r, 2)
    with mesh(kit, "东侧三塔 · 幕墙与层间板") as b:
        shafts(b, r)


def terrace(kit, r):
    with mesh(kit, "临渠低翼和二教圆牌") as b:
        deep = kit.info.get("edition", 0) >= 71
        openings = [] if deep else None
        b.solid(P.ANNEX, -0.116, 6.841 if deep else 15.009, RED)
        cornice(b, P.ANNEX, 15.32, rails=True)
        s = b.frame((-68.622, 134.891), (-35.495, 134.891))
        spandrel(
            s,
            (0.097, 2.883, 6.841, 11.052, 15.32),
            r,
            4,
            ribbon=True,
            openings=openings,
        )
        if deep:
            from classroom import facade

            facade(s, P.ANNEX, 6.841, 11.052, 15.009, openings)
        gallery(
            b.frame((-35.763, 146.844), (-57.09, 146.844)),
            (0.097, 2.883, 6.841, 11.052, 15.32),
            r,
            4,
            plant=True,
        )
        s = b.frame((-68.622, 146.844), (-68.622, 134.891))
        window_bank(s, L[:5], r, 3)
        # A darker, almost unframed glass skin, as seen in 0053 and 0059.
        x, y, X, Y = P.DISK.bounds
        b.solid(
            Polygon([(x + 0.175, y), (X - 0.153, 137.307), (X - 0.153, Y), (x + 0.175, Y)]),
            -0.076,
            17.814,
            "mailGlass",
        )
        b.box(x, (Y + y) * 0.5, -0.119, 0.341, Y - y + 0.04, 20.894, RED)
        b.box(x, (Y + y) * 0.5, 20.764, 0.445, Y - y + 0.099, 0.114, WHITE)
        b.box(X - 0.181, (138.64 + Y) * 0.5, -0.113, 0.356, Y - 138.64, 19.575, RED)
        b.box(X - 0.175, (138.64 + Y) * 0.5, 19.459, 0.474, Y - 138.64 + 0.11, 0.111, WHITE)
        s = b.frame((X, 138.641), (X, Y))
        for j in range(4):
            s.box(s.length * 0.604, 0.025, 17.098 - j * 2.517, s.length * 0.775, 0.186, 0.291, FRAME)
        disk(s, 141.733 - 138.641, 15.632, "义", 2, out=0.082, r=0.746)
        for a, c, n in [
            ((x + 0.175, y), (X - 0.139, 137.307), 5),
            ((X - 0.139, 137.307), (X - 0.139, 138.694), 1),
        ]:
            g = b.frame(a, c)
            for j in range(9):
                g.box(g.length / 2, 0.073, 0.448 + 1.896 * j, g.length, 0.137, 1.885, "mailGlass")
                g.box(g.length / 2, 0.143, 0.44 + 1.896 * j, g.length, 0.049, 0.028, "railgrey")
            for j in range(n + 1):
                g.box(g.length * j / n, 0.149, 0.314, 0.031, 0.087, 17.237, "railgrey")
            g.box(g.length / 2, 0.11, 0.013, g.length + 0.109, 0.28, 0.527, "yardstone")
            g.box(g.length / 2, 0.094, 17.458, g.length + 0.42, 0.799, 0.659, WHITE)
        b.box((x + X) / 2, (y + Y) / 2, 17.633, X - x, Y - y, 0.437, WHITE)
        b.box((x + X) / 2, (y + Y) / 2, 18.054, X - x - 0.227, Y - y - 0.317, 0.054, "roofFelt")
        # An adjoining canopy has a second, inset frame and independent posts.
        for a, h in [(-80.031, 5.654), (-76.092, 4.496)]:
            for k in (-1, 1):
                x = a + k * 3.364
                b.box(x, 132.64, -0.019, 0.582, 0.619, h + 0.058, WHITE)
            b.box(a, 135.213, h, 7.209, 5.674, 0.087, "bayglass")
            for k in range(8):
                b.box(a + (k - 3.5) * 1.023, 135.213, h - 0.198, 0.11, 5.844, 0.213, WHITE)
            b.box(a, 132.316, h - 0.166, 7.449, 0.113, 0.311, WHITE)
