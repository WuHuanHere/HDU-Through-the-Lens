"""South entrance from four coupled image views. Hidden structure and interior are interpretations."""

import json
from math import cos, pi, sin
from pathlib import Path

import shapely as sg
from gateway_fit import BAYS, SPAN, D, E, W, fields, net, tower
from inscriptions import logo, title
from shapely import Point, box

GATE = "20 · 长虹揽月 | South gate"
RED = "vermilion"
REF = "HDU 02,04,06 and Commons entry23 · inferred envelope"


def parameters():
    args = json.loads(Path("data/metadata/registration.json").read_text())["gateway"]["params"]
    return [args[key] for key in fields]


def ball(b, point, r, material):
    # A small forged node, rounded even in the low entry view.
    x, y, z = point
    for i in range(4):
        a, c = -pi / 2 + i * pi / 4, -pi / 2 + (i + 1) * pi / 4
        b.cyl(
            x,
            y,
            z + r * sin(a),
            r * (sin(c) - sin(a)),
            max(0.007, r * cos(a)),
            material,
            8,
            max(0.007, r * cos(c)),
        )


def truss(kit, p):
    x, y, h, w, rz, sx, sy, sh, sw, roof = tower(p)
    # Inner members terminate at the masonry bearing. Boundary members continue outside the stair.
    keepout = sg.union_all(
        [
            box(x - w / 2 + 0.016, y + 0.025, x + w / 2 - 0.016, y + 0.34),
            box(sx + 0.014, sy + 0.014, sx + sw - 0.014, sy + 2.27),
            box(x - w / 2 + 0.02, y + 0.22, sx + 0.157, y + 2.46),
            box(sx - 1.89, sy - 0.126, sx + 0.12, y + 0.13),
        ]
    )
    sg.prepare(keepout)
    with kit.mesh(
        GATE,
        "长虹揽月 · 红色空间网架",
        reference=REF,
        published_width_m=SPAN,
        basis="74.6 m front chord. Raked NE return, dimension and web spacing inferred.",
    ) as b:

        def link(a, c, r):
            if max(a[0], c[0]) < x - w / 2 - 0.1 or min(a[0], c[0]) > sx + sw + 0.1:
                return b.rod(a, c, r, RED, 7)
            segment = sg.LineString([a, c])
            if not keepout.intersects(segment):
                return b.rod(a, c, r, RED, 7)
            for piece in sg.get_parts(segment.difference(keepout)):
                if piece.length < 0.02:
                    continue
                u, v = piece.coords[0], piece.coords[-1]
                b.rod(u, v, r, RED, 7)
                for q in [u, v]:
                    if keepout.distance(Point(q)) < 0.006:
                        ball(b, q, 0.082, "red")

        for upper in [False, True]:
            nx, ny = (BAYS, 7) if upper else (BAYS + 1, 8)
            t = 0.5 if upper else 0
            for i in range(nx):
                for j in range(ny):
                    q = net(p, i + t, j + t, upper)
                    if not sg.intersects_xy(keepout, *q[:2]):
                        ball(b, q, 0.078 if upper else 0.092, RED)
                    if i + 1 < nx:
                        link(q, net(p, i + 1 + t, j + t, upper), 0.053 if j in (0, ny - 1) else 0.038)
                    if j + 1 < ny:
                        link(q, net(p, i + t, j + 1 + t, upper), 0.041 if i in (0, nx - 1) else 0.032)
                    if upper:
                        for a in (i, i + 1):
                            for v in (j, j + 1):
                                link(q, net(p, a, v), 0.029)
        # Tiebacks on the high end visible across the lake in 04 and 17.
        for j, pt in enumerate(
            [
                (sx + sw, sy + 0.07, sh - 0.32 * sh),
                (sx + sw, sy + 2.16, sh * 0.68),
                (sx + 0.15, y + 1.28, roof * 0.79),
            ]
        ):
            tip = net(p, BAYS - 1.5, [0.5, 3.5, 5.5][j], True)
            b.rod(pt, tip, 0.066, "cream", 12)
            ball(b, pt, 0.103, "zinc")
        for index in (W, E):
            for i in range(index - 2, index + 3):
                for j in range(8):
                    if i not in (index - 2, index + 2) and j not in (0, 7):
                        continue
                    u, v, z = net(p, i, j)
                    b.cyl(u, v, 0.096, z - 0.29, 0.243, "gatepier", 16)
                    b.cyl(u, v, 0.089, 0.281, 0.266, "plinth", 20)
                    for step in range(1, int((z - 0.24) / 1.27) + 1):
                        b.cyl(u, v, 1.27 * step, 0.023, 0.245, "stone2", 16)
                    b.cyl(u, v, z - 0.256, 0.131, 0.248, "gatepier", 16, 0.185)
                    b.cyl(u, v, z - 0.14, 0.067, 0.192, "red", 16)
                    b.cyl(u, v, z - 0.089, 0.089, 0.114, RED, 12)


def checkpoint(kit, p):
    a, y, d = p[:3]
    cy = y + d / 2
    for idx, which in [(W, "西"), (E, "东")]:
        x = net(p, idx, 0)[0]
        cap = 4.24 if idx == W else 4.32
        with kit.mesh(GATE, "南门 · " + which + "侧门厅", reference=REF) as b:
            b.box(x, cy, -0.01, 4 * D + 0.73, d + 0.71, 0.25, "plinth")
            b.box(x, cy, cap - 0.167, 4 * D - 0.38, d - 0.34, 0.208, "cream")
            b.box(x, cy, cap + 0.036, 4 * D - 0.52, d - 0.53, 0.074, "alloy")
            b.box(x, cy, 0.216, 4 * D - 1.54, d - 2.437, cap - 0.442, "greyglass")
            for k in (-1, 1):
                for face in [True, False]:
                    u = x + k * (2 * D - 0.732)
                    v = cy + k * (d / 2 - 1.179)

                    def frame(t, z, l, h, m):
                        if face:
                            b.box(x + t, v, z, l, 0.107, h, m)
                        else:
                            b.box(u, cy + t, z, 0.107, l, h, m)

                    length = 4 * D - 1.36 if face else d - 2.281
                    n = 6 if face else 8
                    for i in range(n + 1):
                        frame((i / n - 0.5) * length, 0.236, 0.054, cap - 0.394, "porcelain")
                    for h in [0.239, 1.11, 1.9, 2.66, 3.44, cap - 0.239]:
                        frame(0, h, length + 0.09, 0.071, "cream")
                    frame(0, 0.244, length, 0.227, "plinth")
                u = x + k * 2.12
                for z in [cap - 0.117, cap + 0.841] if idx == E else [cap - 0.117]:
                    b.box(u, cy, z, 0.236, d - 0.51, 0.201, "cream")
                if idx == E:
                    for j in [-1, 1]:
                        b.box(x, cy + j * (d / 2 - 0.318), cap + 0.823, 4 * D, 0.237, 0.205, "cream")
            side = 1 if idx == W else -1
            b.box(x + side * (2 * D - 0.636), cy, 2.67, 1.89, d - 0.59, 0.128, "jade")
            for i in range(5):
                b.box(
                    x + side * (2 * D - 0.65),
                    cy + (i * 0.25 - 0.5) * (d - 0.61),
                    2.815,
                    1.87,
                    0.026,
                    0.018,
                    "silver",
                )
            # Curb islands sit between the motor lanes. Clear path along the centre.
            k = -side
            u = 3 + k * 11.4
            b.solid(
                sg.LineString([(u, -9.57), (u, 1.62)]).buffer(0.58, quad_segs=8), 0.139, 0.228, "cap"
            )
            b.box(u, -6.32, 0.22, 0.976, 1.88, 2.491, "blue")
            b.box(u, -6.32, 0.971, 1.012, 1.922, 1.483, "clearview")
            b.box(u, -6.32, 2.612, 1.11, 2.03, 0.136, "hdublue")
            b.box(u, -6.32, 2.746, 1.18, 2.115, 0.072, "porcelain")
            for s in (-1, 1):
                for g in (-1, 1):
                    b.box(u + s * 0.508, -6.32 + g * 0.972, 0.217, 0.047, 0.054, 2.451, "zinc")
                b.box(u, -6.32 + s * 1.028, 0.257, 0.828, 0.116, 0.582, "hdublue")
                b.cyl(u, -6.32 + s * 1.376, 0.217, 0.978, 0.088, "red", 12)
                for f in range(3):
                    b.cyl(u, -6.32 + s * 1.376, 0.598 + f * 0.2, 0.047, 0.09, "stripe", 12)
                b.box(u + s * 0.54, -8.954, 0.213, 0.221, 0.308, 1.126, "red")
                b.box(u + s * 0.54, -8.954, 1.337, 0.24, 0.312, 0.056, "white")
                for j in range(6):
                    b.box(u + s * (0.956 + 0.412 * j), -3.879, 0.139, 0.211, 0.292, 0.004, "stripe")
                for v in (-5.11, -0.276):
                    b.box(u + s * 2.021, v, 0.14, 2.694, 0.133, 0.007, "stripe")
                b.box(u + s * 1.923, 4.541, 0.141, 2.7, 0.491, 0.008, "yellow")
            # Parked expansion gates folded over to either side of the pedestrian path.
            for j in range(8):
                v = 8.28 - j * 0.21
                center = 3 + k * v
                b.cyl(center, 5.47, 0.158, 1.162, 0.034, "steel", 8)
                for s in (-1, 1):
                    b.rod(
                        (center, 5.47, 0.206 if s == 1 else 1.071),
                        (center - 0.21 * k, 5.47, 1.071 if s == 1 else 0.206),
                        0.014,
                        "steel",
                        6,
                    )
            for s in (1, -1):
                u = 3 + k * (7.63 + 0.148 * s)
                for z in [0.481, 0.794]:
                    b.box(u, -2.174, z, 0.041, 10.41, 0.046, "steel")
                for j in range(10):
                    v = -7.377 + j * 1.157
                    b.cyl(u, v, 0.14, 0.69, 0.037, "silver", 8)
                    b.cyl(u, v, 0.716, 0.076, 0.038, "yellow", 8)


def masonry(b, poly, y, thick, mat):
    start = len(b.v)
    b.solid(poly, -thick, 0.0, mat)
    for i in range(start, len(b.v)):
        x, z, d = b.v[i]
        b.v[i] = (x, y - d, z)


def sail(kit, p):
    x, y, h, w, rz, sx, sy, sh, sw, roof = tower(p)
    with kit.mesh(
        GATE,
        "南门 · 帆形砖墙和洞口",
        reference=REF,
        model_height=h,
        basis="HDU describes nearly 30 m. Underconstrained fit, not a height survey.",
    ) as b:
        b.box(x + 0.62, y + 0.124, -0.18, 9.972, 7.62, 0.329, "plinth")
        poly = box(x - w * 0.5, 0.14, x + w * 0.5, h).difference(
            Point(x, rz).buffer(w * 0.192, quad_segs=36)
        )
        hole = sg.union_all(
            [box(sx - 1.9, 0.138, sx + 0.185, roof + 0.136), box(x - 0.49, roof, x + 0.61, h - 4.73)]
        )
        masonry(b, poly.difference(hole), y, 0.36, "brick2")
        b.box(x, y + 0.18, h, w + 0.067, 0.43, 0.069, "cap")
        b.box(x - w / 2 + 0.183, y + 1.425, 0.14, 0.368, 2.473, roof - 0.273, "brick")
        if kit.info.get("edition", 0) >= 16:
            b.box(x - 1.997, y + 2.447, 0.14, 1.323, 0.35, roof - 0.273, "brick")
            b.box(x - 1.997, y + 2.47, roof - 0.135, 1.42, 0.422, 0.096, "cap")
            b.box(sx + 0.393, y + 1.96, 0.14, 0.373, 1.414, roof + 0.075, "brick")
            b.box(sx + 0.393, y + 1.96, roof + 0.21, 0.456, 1.48, 0.094, "cap")
        else:
            b.box(x - 0.98, y + 2.447, 0.14, 3.359, 0.35, roof - 0.273, "brick")
            b.box(sx - 0.047, y + 1.958, 0.14, 0.444, 1.262, roof + 0.075, "brick")
            b.box(x - 0.97, y + 2.47, roof - 0.135, 3.447, 0.422, 0.096, "cap")
        # The right blade has real square holes and a narrow lit reveal, not painted windows.
        face = box(sx, 0.12, sx + sw, sh)
        for i in range(11):
            z = sh - 3.67 - i * 1.16
            face = face.difference(box(sx + sw - 0.938, z, sx + sw - 0.666, z + 0.296))
        masonry(b, face, sy, 0.348, "brick2")
        b.box(sx + sw - 0.162, sy + 1.281, 0.14, 0.324, 1.997, sh - 0.14, "brick")
        b.box(sx + sw / 2, sy + 2.14, 0.14, sw, 0.281, sh - 0.14, "brick")
        b.box(sx + sw / 2, sy + 1.116, sh - 0.181, sw, 1.797, 0.115, "roof")
        b.box(sx + sw * 0.5, sy + 0.17, sh, sw + 0.06, 0.442, 0.076, "cap")
        b.box(sx + sw - 0.17, sy + 1.329, sh, 0.385, 1.928, 0.071, "cap")
        b.box(sx + sw * 0.5, sy + 2.131, sh, sw + 0.06, 0.353, 0.075, "cap")
        b.box(sx, sy + 0.02, 0.14, 0.133, 0.144, sh + 0.095, "cream")
        b.box(sx, sy + 0.973, sh - 0.721, 0.159, 1.916, 0.23, "cream")
        for dx in (0.26, 1.893, 2.171):
            b.cyl(sx + dx, sy + 0.122, sh + 0.063, 0.124, 0.028, "zinc", 8)
            b.rod(
                (sx + dx, sy + 0.165, sh + 0.206), (sx + dx, sy - 0.043, sh + 0.101), 0.081, "zinc", 10
            )

    with kit.mesh(GATE, "南门 · 通高楼梯和白色窗格", reference="HDU 02 04 06 17 · runs inferred") as b:
        x0, x1 = sx - 1.88, sx + 0.15
        y0, y1 = sy - 0.18, y + 1.21
        mid = (x0 + x1) / 2
        for i in range(9):
            z = roof * (1 - i / 8.25)
            bottom = z - roof / 8.25
            if i == 0:
                b.box(mid, (y0 + y1) * 0.5, z - 0.148, 2.19, y1 - y0 + 0.22, 0.148, "cream")
                b.box(mid, (y0 + y1) * 0.5, z, 1.934, y1 - y0 - 0.116, 0.034, "roof")
            else:
                for v in [y0 + 0.368, y1 - 0.37]:
                    b.box(mid, v, z - 0.116, 2.18, 0.929, 0.123, "cream")
            if i == 8:
                b.box(mid, y0 + 0.36, 0.136, 2.13, 0.814, 0.33, "plinth")
                continue
            for u in (x0 + 0.106, x1 - 0.124):
                for v in [y0 + 0.125, y1 - 0.143]:
                    b.box(u, v, bottom, 0.213, 0.239, z - bottom, "cream")
            b.box(mid, sy + 0.457, bottom, 0.075, 1.311, z - bottom, "cream")
            for v in [y0, y1]:
                b.box(mid, v, bottom - 0.078, 2.249, 0.267, 0.156, "cream")
                for j in range(4):
                    b.box(
                        x0 + 0.227 + (x1 - x0 - 0.439) * j / 3,
                        v,
                        bottom,
                        0.044,
                        0.056,
                        z - bottom,
                        "porcelain",
                    )
                for j in range(1, 6):
                    b.box(mid, v, bottom + j * (z - bottom) / 6, 2.01, 0.062, 0.064, "porcelain")
            for u in (x0, x1):
                b.box(u, (y0 + y1) / 2, bottom - 0.077, 0.15, y1 - y0 + 0.21, 0.156, "cream")
                for j in range(1, 6):
                    b.box(
                        u,
                        (y0 + y1) * 0.5,
                        bottom + j * (z - bottom) / 6,
                        0.065,
                        y1 - y0,
                        0.063,
                        "porcelain",
                    )
            for j in range(2):
                for n in range(7):
                    u = mid + (0.45 if j else -0.45)
                    t = (n + 0.5) / 7
                    v = y0 + 0.673 + (y1 - y0 - 1.346) * (1 - t if j else t)
                    b.box(
                        u,
                        v,
                        bottom + (j * 7 + n + 1) * (z - bottom) / 14 - 0.127,
                        0.87,
                        (y1 - y0 - 1.346) / 7 + 0.011,
                        0.13,
                        "concrete",
                    )
        # low sill and first few steps to grade
        b.box(mid, y0 + 0.18, 0.14, 2.202, 0.586, 0.194, "granite")
        for k in range(3):
            b.box(mid, y0 - 0.53 + k * 0.255, 0.144, 1.911, 0.26, 0.126 * (k + 1), "steps")
    for i in range(8):
        title(
            kit,
            GATE,
            "南门",
            i,
            (
                sx + sw * 0.476,
                sy - 0.014,
                sh - 2.04 - 1.19 * i if kit.info.get("edition", 0) >= 16 else sh - 2.199 - 1.275 * i,
            ),
            1.092,
        )
    logo(kit, GATE, x, y, rz, w * 0.226)


def build(kit, cy):
    p = parameters()
    assert abs(p[1] + p[2] / 2 - cy) < 1.18
    truss(kit, p)
    checkpoint(kit, p)
    sail(kit, p)
