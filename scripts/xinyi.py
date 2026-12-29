"""Xinyi west wing setbacks, shared lobbies and roof decks. The three
facing walls run in increasing easting. No view-dependent geometry.
"""

from random import Random

import numpy as np
import xinyi_plan as P
from academic_bays import RED, gallery, vestibule
from academic_parts import FRAME, WHITE, chiller, gutter, window
from faculty_lettering import disk
from mesh import segments
from shapely import box, union_all
from teaching_faces import cornice, ends, spandrel
from xinyi_plan import FLOORS as L


def mesh(kit, title, **attrs):
    return kit.mesh(P.GROUP, "信义楼 · " + title, host=P.OWNER, basis=P.BASIS, **attrs)


def window_bank(s, levels, r, n, offset=0.0, width=2.74):
    # West ends use pairs of sliding lights with aluminium transoms.
    dx = s.length / n
    for z, t in segments(levels):
        for i in range(n):
            w = min(dx * 0.717, width)
            window(
                s,
                dx * (i + 0.5),
                z + 0.923,
                w,
                t - z - 1.841,
                max(2, round(w / 0.87)),
                r,
                head=0.513,
                out=0.084 + offset,
            )
        s.box(s.length / 2, 0.036, z - 0.074, s.length, 0.189, 0.135, WHITE)


def tower(b, x0, y0, x1, y1, roof, fin, r, flip=False, side2=None):
    """West-facing stair blades and return windows recur on all three wings."""
    width = x1 - x0
    depth = y1 - y0
    cy = (y0 + y1) * 0.5
    # Solid behind the glazed corner. Cut away the first two metres on each side.
    b.box(x0 + width * 0.5, cy, -0.042, width - 0.114, depth - 0.134, roof - 0.465, RED)
    for sign, y in ((-1, y0), (1, y1)):
        p = x0 + (1.898 if sign == -1 else 1.552)
        high = fin if sign < 0 else (side2 or fin + 0.283)
        b.box((p + x1) * 0.5, y, -0.021, x1 - p, 0.308, high - 0.042, RED)
        b.box((p + x1) * 0.5, y, high - 0.091, x1 - p + 0.088, 0.397, 0.091, FRAME)
        for z in L[1:]:
            if z < roof - 0.68:
                span = (x1 - p) * (0.552 if z >= 22 else 0.877)
                b.box(p + span / 2, y, z - 0.109, span, 0.353, 0.171, FRAME)
        # Glaze the two return faces independently.
        face = b.frame((x0, y), (p, y)) if sign < 0 else b.frame((p, y), (x0, y))
        for z, t in segments([0.086] + [v for v in L[1:] if v < roof - 1.21] + [roof - 0.431]):
            window(
                face,
                face.length / 2,
                z + 0.063,
                face.length - 0.085,
                t - z - 0.147,
                2,
                r,
                head=0.704,
                glass="bayglass",
                fold=False,
            )
    s = b.frame((x0, y1), (x0, y0))
    count = round((roof - 0.73) / 2.026)
    pitch = (roof - 0.688) / count
    for j in range(count):
        z = 0.091 + j * pitch
        s.box(
            depth * 0.5,
            0.054,
            z,
            depth - 0.129,
            0.246,
            pitch + 0.026,
            "slatesash" if j % 2 else "bayglass",
        )
        s.box(
            depth * 0.5,
            0.181,
            z + 0.015,
            depth - 0.108,
            0.064,
            0.392 if j % 2 else 0.127,
            "ivoryglass" if j % 2 else FRAME,
        )
        s.box(depth * 0.5, 0.231, z + 0.419, depth - 0.099, 0.117, 0.069, FRAME)
        s.box(depth * 0.5, 0.196, z + 0.111, depth - 0.089, 0.125, 0.074, FRAME)
        if j % 2 == 0:
            for t in range(14):
                s.box(
                    0.214 + t * (depth - 0.426) / 13, 0.208, z + 0.149, 0.023, 0.047, 0.791, "railgrey"
                )
            s.box(depth / 2, 0.211, z + 0.937, depth - 0.269, 0.121, 0.076, "railgrey")
    for k in range(5):
        s.box(0.083 + (depth - 0.166) * k / 4, 0.178, 0.047, 0.095, 0.196, roof - 0.116, FRAME)
    b.box(x0 + width * 0.5, cy, roof - 0.642, width + 0.514, depth + 0.406, 0.584, WHITE)
    b.box(x0 + width * 0.5, cy, roof - 0.064, width + 0.426, depth + 0.248, 0.064, "alloy")
    b.box(x0 + width * 0.5, cy, roof - 0.012, width + 0.153, depth - 0.141, 0.082, "roofFelt")
    s.box(depth * 0.5, 0.229, 0.018, depth, 0.128, 0.496, "stone2")


def through(b, g, cuts, top, head=5.77, cap="roofFelt", upper_limit=None):
    """Actual portal. The traffic footprint is cut separately in the terrain."""
    under = g.difference(cuts)
    b.solid(under, -0.136, head - 0.007, RED)
    b.solid(g.intersection(cuts), head - 0.28, head + 0.02, "soffit")
    b.solid(g, head - 0.019, upper_limit or top - 0.275, RED)
    cornice(b, g, top, key=cap, rails=True)


def south(kit, r, t):
    with mesh(kit, "南楼 · 六跨与半层窗", **t) as b:
        deep = kit.info.get("edition", 0) >= 71
        openings = [] if deep else None
        through(
            b,
            P.A,
            P.SLOT,
            L[-1],
            head=3.447,
            cap="rooftile",
            upper_limit=L[2] if deep else None,
        )
        front = b.frame((-123.283, 142.816), (-68.023, 142.816))
        spandrel(front, L, r, 6, openings=openings)
        if deep:
            from classroom import facade

            facade(front, P.A, L[2], L[-2], L[-1] - 0.275, openings)
        for j, u in enumerate([3.871, 11.744, 23.614, 35.718, 44.408, 50.212]):
            if j not in (2, 4):
                chiller(front, u, 5.843, j, out=0.24, scale=0.825)
        side = b.frame((-123.424, 163.019), (-123.424, 142.816))
        # Through passage around the rear of the glass wall. Start the first strip above the head.
        for z in L[2:-1]:
            side.box(side.length / 2, 0.031, z - 0.066, side.length, 0.158, 0.125, WHITE)
        for y in (143.79, 151.68, 160.67):
            s = b.frame((-123.424, y + 1.416), (-123.424, y - 1.416))
            for z, top in segments(L):
                if z < 3.53 and y > 148:
                    continue
                window(
                    s,
                    1.399,
                    z + 0.66,
                    2.292,
                    top - z - 1.077,
                    3,
                    r,
                    glass="ivoryglass" if y < 145 else "bayglass",
                )
        north = b.frame((-68.189, 163.019), (-118.267, 163.019))
        gallery(north, L, r, 7, plant=True)
        for y in (149.084, 154.131):
            b.box(-119.337, y, 0.07, 8.674, 0.368, 3.312, WHITE)
        b.box(-115.157, 151.569, 0.045, 0.313, 5.124, 3.381, "yardstone")
        s = b.frame((-115.327, 153.655), (-115.327, 149.341))
        window(s, 2.159, 0.109, 3.28, 2.586, 4, r, glass="mailGlass", door=True, fold=False)
        # One of the characteristic walls wraps the long elevation.
        s = b.frame((-67.497, 145.01), (-67.497, 162.98))
        s.box(s.length * 0.5, 0.071, 19.125, s.length, 0.149, 6.851, WHITE)
    with mesh(kit, "南楼 · 西梯与外机") as b:
        tower(b, *P.A_STAIR.bounds, 30.419, 31.547, r, side2=31.898)
        for x in (-119.14, -111.656, -99.652, -94.446, -86.746, -78.637, -73.56):
            gutter(b.frame((x - 1, 142.81), (x + 1, 142.81)), 1, 27.156, 0.53, 0.387)
    from xinyi_roof import cell_wall, plant

    with mesh(kit, "透空花墙 · 绿灰压顶", xinyi="garden wall") as b:
        cell_wall(b)
    with mesh(kit, "南楼 · 平台机组及集热面", xinyi="plant") as b:
        plant(b, r)


def middle(kit, r):
    west = union_all([P.B_WEST, P.B_STEP])
    with mesh(kit, "中楼 · 两层露台与实验室") as b:
        b.solid(west, -0.17, 14.644, RED)
        cornice(b, west, 14.968, rails=True)
        b.solid(P.B_STEP, 14.859, 18.587, RED)
        cornice(b, P.B_STEP, 18.846, rails=True)
        s = b.frame((-153.384, 179.979), (-122.047, 179.979))
        spandrel(s, L[:5], r, 4, ribbon=False)
        side = b.frame((-153.384, 190.98), (-153.384, 179.979))
        ends(side, L[:5])
        for i, (z, top) in enumerate(segments(L[:5])):
            window(side, 4.27, z + 0.827, 1.738, top - z - 1.478, 2, r, head=0.419)
            window(side, 10.01, z + 0.08, 1.846, top - z - 0.225, 2, r, head=0.803, glass="ivoryglass")
        window_bank(b.frame((-122.047, 179.979), (-122.047, 186.922)), L[:5], r, 2)
        window_bank(b.frame((-149.482, 210.947), (-149.482, 201.375)), L[:6], r, 2)
        gallery(b.frame((-115.051, 210.947), (-149.48, 210.947)), L[:6], r, 5, plant=True)
        # Clerestory, solid corner piers and connection to the landing.
        for a, c, n in [
            ((-149.48, 186.923), (-115.23, 186.923), 4),
            ((-149.482, 190.919), (-149.482, 186.923), 1),
        ]:
            s = b.frame(a, c)
            d = s.length / n
            for k in range(n):
                window(
                    s,
                    (k + 0.5) * d,
                    15.991,
                    d - 0.49,
                    2.076,
                    max(3, round(d / 0.89)),
                    r,
                    out=0.109,
                    head=0.522,
                    fold=False,
                )
            for k in range(n + 1):
                s.box(d * k, 0.119, 15.051, 0.381, 0.447, 3.45, WHITE)
        # Narrow access to the setback roof.
        s = b.frame((-146.48, 190.871), (-149.508, 190.871))
        wing = b.frame((-149.448, 190.908), (-146.504, 190.908))
        window(wing, 1.456, 15.084, 1.879, 2.383, 2, r, door=True, glass="slatesash")
        b.box(-149.357, 200.351, 18.785, 3.446, 2.081, 0.076, "slate")
        tower(b, *P.B_STAIR.bounds, 21.911, 22.89, r, side2=24.235)
        b.box(-157.913, 195.118, 0, 1.21, 0.344, 24.144, RED)
        b.box(-157.913, 195.118, 24.142, 1.26, 0.416, 0.093, WHITE)
        s = b.frame((-153.384, 201.378), (-153.384, 195.155))
        ends(s, L[:5])
    with mesh(kit, "中楼 · 高翼与纵向交通") as b:
        b.solid(P.B, -0.17, 27.133, RED)
        cornice(b, P.B, L[-1], rails=True)
        s = b.frame((-110.893, 190.589), (-70.324, 190.589))
        spandrel(s, L, r, 4)
        gallery(b.frame((-68.413, 210.947), (-114.932, 210.947)), L, r, 6, plant=True)
        s = b.frame((-114.932, 210.947), (-114.932, 198.48))
        for j, z in enumerate((19.025, 23.811)):
            window(s, 10.548, z, 1.692, 2.281 if not j else 1.79, 3, r, head=0.309, door=not j)
            s.box(6.199, 0.024, z - 0.062, 12.406, 0.169, 0.154, WHITE)
        tower(b, -115.147, 189.639, -108.077, 193.653, 31.628, 32.717, r, side2=32.401)
        b.box(-114.552, 193.901, 19.031, 0.936, 8.896, 13.501, RED)
        b.box(-114.552, 193.901, 32.511, 1.019, 9.029, 0.209, WHITE)
        b.box(-72.334, 205.834, 27.221, 5.812, 8.572, 3.357, RED)
        b.box(-75.288, 205.834, 27.257, 0.26, 8.545, 3.747, RED)
        b.box(-75.288, 205.834, 30.963, 0.326, 8.625, 0.118, WHITE)
        b.box(-72.334, 205.834, 30.528, 5.93, 8.684, 0.191, "roofFelt")
    from xinyi_roof import specimen

    specimen(kit)


def north(kit, r):
    with mesh(kit, "北楼 · 西阶和圆牌") as b:
        b.solid(P.C_WEST, -0.15, 18.607, RED)
        cornice(b, P.C_WEST, 18.84, rails=True)
        b.solid(P.C_TOWER, -0.13, 22.759, RED)
        cornice(b, P.C_TOWER, 23.036, rails=True)
        spandrel(
            b.frame((-162.133, 237.782), (-123.698, 237.782)), L[:5] + (18.84,), r, 5, ribbon=False
        )
        s = b.frame((-162.133, 247.63), (-162.133, 237.782))
        ends(s, L[:5] + (18.84,))
        disk(s, 3.815, 15.621, "义", 2)
        s = b.frame((-166.322, 255.819), (-166.322, 247.63))
        ends(s, L[:7])
        window_bank(s, L[:7], r, 2)
        s = b.frame((-166.322, 247.63), (-162.134, 247.63))
        for z, t in segments(L[:7]):
            vestibule(s, s.length * 0.5, 3.66, z + 0.187, t - 0.201, r)
        s = b.frame((-124.691, 255.936), (-157.116, 255.936))
        gallery(s, L[:5] + (18.84,), r, n=4, plant=True)
        w = box(-166.14, 247.816, -155.773, 253.887)
        b.solid(w, 22.939, 25.046, RED, "roofFelt")
        b.box(-161.198, 247.716, 23.01, 10.146, 0.24, 3.304, RED)
        b.box(-161.198, 247.716, 26.313, 10.246, 0.316, 0.102, WHITE)
    with mesh(kit, "北楼 · 向南退台") as b:
        b.solid(P.C_STEP, -0.167, 22.947, RED)
        cornice(b, P.C_STEP, 23.125, rails=True)
        b.solid(P.C, -0.138, 27.172, RED)
        cornice(b, P.C, 27.421, rails=True)
        b.solid(box(-123.713, 237.791, -114.19, 244.857), -0.159, 22.84, RED)
        cornice(b, box(-123.713, 237.791, -114.19, 244.857), 23.129)
        spandrel(b.frame((-119.801, 237.782), (-68.333, 237.782)), L[:7], r, 6)
        s = b.frame((-124.658, 259.447), (-124.658, 249.613))
        ends(s, L)
        window_bank(s, L, r, 1, offset=0.108, width=1.23)
        gallery(b.frame((-68.094, 259.447), (-124.666, 259.447)), L, r, n=7, plant=True)
        s = b.frame((-120.43, 244.816), (-68.224, 244.816))
        gallery(s, (23.286, 27.393), r, n=6)
        tower(b, -124.655, 241.148, -116.913, 245.489, 32.026, 33.178, r, side2=33.273)
        b.box(-124.52, 245.295, 23.221, 0.307, 8.266, 9.903, RED)
        b.box(-124.52, 245.295, 33.113, 0.394, 8.305, 0.095, WHITE)


def link(kit, f, t):
    """Low one-level covered crossings with genuine open space below them."""
    index = P.GALLERIES.index(f.uid)
    x, y, X, Y = f.g.bounds
    cx = (X + x) / 2
    with mesh(kit, "北廊" if index == 0 else "南廊", **t) as b:
        width = X - x if index else 4.96
        x, X = cx - 0.5 * width, cx + 0.5 * width
        for v in np.linspace(y + 1.206, Y - 1.206, 5):
            if index == 0 and 215 < v < 223.49:
                continue
            if index == 1 and 169.3 < v < 173.8:
                continue
            for u in (x + 0.463, X - 0.463):
                b.box(u, v, -0.136, 0.403, 0.48, 3.544, WHITE)
                b.box(u, v, 0.045, 0.521, 0.622, 0.352, "yardstone")
            b.box(cx, v, 3.021, width - 0.213, 0.502, 0.371, WHITE)
        g = box(x, y, X, Y)
        b.solid(g, 3.275, 3.548, "soffit")
        b.solid(g, 3.545, 7.04, RED)
        cornice(b, g, 7.154, "roofFelt")
        for a, c in [((x, Y), (x, y)), ((X, y), (X, Y))]:
            s = b.frame(a, c)
            l = s.length
            window(
                s,
                l / 2,
                5.05,
                l - 0.651,
                1.492,
                round(l / 0.818),
                r=Random(int(f.uid[1:])),
                glass="bayglass",
                fold=False,
            )
            s.box(l / 2, 0.091, 6.48, l, 0.24, 0.531, WHITE)
            s.box(l / 2, 0.087, 4.997, l, 0.247, 0.108, FRAME)
            for k in range(7):
                s.box(l * (k + 0.5) / 7, 0.071, 3.907, 0.451, 0.157, 0.451, WHITE)
    return


def build(kit, f, t):
    r = Random(502268386)
    south(kit, r, t)
    middle(kit, r)
    north(kit, r)
    from xinyi_east import arcade, terrace

    arcade(kit, r)
    terrace(kit, r)
