"""Plaza studies from images 00, 12, 14 and 19. All motifs are hand approximations."""

from math import cos, hypot, pi, sin, tau

import numpy as np
from mesh import segments

GROUP = "24 · 问鼎广场 | Forum"
FLOWERS = "53 · 灌木 | Understorey"
PINK = "rosegranite"


def reliefs(b, x, y, a, index):
    u, v = cos(a), sin(a)

    def point(start, z, d):
        return (x + d * u - start * v, y + d * v + start * u, z)

    def incision(path, r=0.018, m="oxideink", offset=0.941):
        b.wire([point(s, t, offset) for s, t in path], r, m, 7)

    def oval(px, z, w, h):
        incision([(px + w * cos(t), z + h * sin(t)) for t in np.linspace(0, tau, 33)])

    def raised(path, w=0.103):
        for p, q in segments(path):
            dl, dh = q[0] - p[0], q[1] - p[1]
            r = hypot(dl, dh)
            if r < 0.001:
                continue
            ds, dz = -dh / r * w / 2, dl / r * w / 2
            pts = [
                (s + sign * ds, t + sign * dz) for (s, t), sign in [(p, -1), (q, -1), (q, 1), (p, 1)]
            ]
            top = [point(s, z, 1.042) for s, z in pts]
            bot = [point(s, z, 0.918) for s, z in pts]
            b.poly(top, PINK)
            for i in range(4):
                b.poly([bot[i - 1], bot[i], top[i], top[i - 1]], PINK)

    raised([(-0.874, 4.23), (-0.657, 4.23), (-0.657, 6.82), (-0.84, 6.82)], 0.147)
    raised([(0.76, 4.79), (0.382, 4.41), (0.382, 4.14)], 0.131)
    raised(
        [
            (-0.573, 7.1),
            (-0.184, 7.1),
            (-0.184, 8.27),
            (0.073, 8.27),
            (0.073, 7.1),
            (0.432, 7.1),
            (0.432, 8.67),
            (0.869, 8.67),
        ],
        0.132,
    )
    raised([(0.835, 9.695), (0.317, 9.695), (0.317, 10.014), (0.828, 10.014)], 0.157)
    raised([(-0.88, 9.14), (-0.606, 9.14), (-0.606, 9.9), (-0.861, 9.9)])
    raised(
        [
            (-0.79, 12.851),
            (-0.406, 12.851),
            (-0.406, 13.837),
            (0.562, 13.837),
            (0.562, 13.273),
            (0.856, 13.273),
        ],
        0.162,
    )
    raised([(-0.786, 15.471), (-0.524, 15.471), (0.807, 16.995)], 0.151)
    raised([(-0.822, 15.885), (-0.59, 15.885), (0.73, 17.316)], 0.164)
    raised([(-0.589, 16.432), (-0.589, 17.932), (-0.133, 17.932), (-0.133, 17.224)], 0.155)
    if index % 3 == 0:
        # Vessel, scroll with curled ends and nested square relief seen in the close view.
        oval(-0.121, 6.056, 0.261, 0.337)
        oval(-0.121, 6.371, 0.149, 0.037)
        incision(
            [
                (-0.363, 6.193),
                (0.122, 6.193),
                (0.074, 6.081),
                (-0.032, 6.168),
                (-0.138, 6.083),
                (-0.245, 6.167),
                (-0.348, 6.047),
            ]
        )
        for c in [-1, 1]:
            incision([(-0.121 + c * 0.145, 5.787), (-0.121 + c * 0.224, 5.679), (-0.121, 5.687)])
            incision(
                [
                    (c * (0.148 + 0.113 * sin((z - 10.16) * 5.84)) - 0.102, z)
                    for z in np.linspace(10.16, 12.502, 42)
                ]
            )
        oval(-0.126, 12.563, 0.14, 0.155)
        for j in range(4):
            s = 0.421 - 0.082 * j
            incision(
                [
                    (t * s + 0.047, 14.812 + r * s)
                    for t, r in [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
                ],
                0.014,
            )
        oval(0.047, 14.812, 0.145, 0.145)
        for i in (-1, 1):
            for j in (-1, 1):
                incision(
                    [(0.047 + i * 0.412, 14.812 + j * 0.412), (0.047 + i * 0.117, 14.812 + j * 0.117)],
                    0.012,
                )
    if index % 3 == 1:
        # Two-wheel line drawing and branching traces.
        for j in [-1, 1]:
            oval(0.33 * j, 11.476, 0.214, 0.214)
            for t in np.linspace(0, tau, 9):
                incision(
                    [(0.33 * j, 11.476), (0.33 * j + 0.207 * cos(t), 11.476 + 0.207 * sin(t))], 0.009
                )
        incision(
            [
                (-0.33, 11.476),
                (0.091, 11.476),
                (-0.19, 11.934),
                (-0.33, 11.476),
                (0.271, 11.9),
                (0.33, 11.476),
            ]
        )
        incision([(-0.297, 11.962), (-0.072, 11.962)])
        incision([(0.21, 12.043), (0.361, 12.043)])
        for j in range(7):
            t = tau * j / 7
            p = (0.294 * cos(t), 6.02 + 0.543 * sin(t))
            incision([(0, 6.02), p])
            oval(*p, 0.052, 0.052)
    if index % 3 == 2:
        for base, z, n in [(0, 10.6, 3), (-0.073, 5.304, 5)]:
            for j in [-1, 1]:
                incision(
                    [
                        (base + 0.233 * j * sin(t), z + t * 0.192)
                        for t in np.linspace(0, pi * n * 0.66, 49)
                    ]
                )
            for d in np.arange(0.28, n * pi * 0.66, 0.61):
                incision([(base + 0.225 * j * sin(d), z + d * 0.192) for j in [-1, 1]], 0.012)
        for i in range(3):
            incision(
                [
                    (0.263 * d, 14.322 + i * 0.402 + 0.186 * g)
                    for d, g in [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 0)]
                ]
            )


def stonework(kit, cx, cy):
    with kit.mesh(
        GROUP, "三省问天 · 立柱与刻纹", reference="HDU 12,19 · stylised, other faces inferred"
    ) as b:
        for i, a in enumerate([-pi / 6, pi / 2, 7 * pi / 6]):
            x, y = cx + 4.16 * cos(a), cy + 4.16 * sin(a)
            for k in range(4):
                b.box(x, y, 1.658 + 0.618 * k, 2.153, 2.153, 0.614, PINK, a)
            b.box(x, y, 4.101, 1.872, 1.872, 14.15, PINK, a)
            b.cyl(x, y, 18.244, 0.588, 0.755, PINK, 40)
            for j in range(4):
                reliefs(b, x, y, a + j * pi / 2, i * 2 + j)
            p = (cx + 3.191 * cos(a), cy + 3.191 * sin(a), 15.326)
            b.rod(p, (cx, cy, 15.326), 0.079, "oldgold", 10)
            b.box(x - 0.937 * cos(a), y - 0.937 * sin(a), 15.17, 0.327, 0.327, 0.318, "oldgold", a)
    if kit.info.get("edition", 0) >= 22:
        return
    with kit.mesh(GROUP, "三省问天 · 铜环和天线", reference="HDU 12,19") as b:

        def ring(z, r, w, h, m):
            for j in range(112):

                def pt(angle, d, y):
                    return cx + d * cos(angle), cy + d * sin(angle), y

                u, v = tau * j / 112, tau * (j + 1) / 112
                b.poly([pt(u, r, z), pt(v, r, z), pt(v, r, z + h), pt(u, r, z + h)], m)
                b.poly([pt(v, r - w, z), pt(u, r - w, z), pt(u, r - w, z + h), pt(v, r - w, z + h)], m)
                for zz in (z, z + h):
                    verts = [pt(u, r - w, zz), pt(u, r, zz), pt(v, r, zz), pt(v, r - w, zz)]
                    b.poly(verts if zz > z else verts[::-1], m)

        ring(15.644, 4.38, 0.616, 1.377, "bronzed")
        ring(15.641, 4.421, 0.699, 0.064, "oldgold")
        ring(16.48, 4.423, 0.71, 0.512, "bronzed")
        ring(16.981, 4.421, 0.699, 0.047, "oldgold")
        for i in range(42):
            t = tau * i / 42

            def pt(d):
                return (cx + d * cos(t), cy + d * sin(t), 16.075)

            b.rod(pt(4.368), pt(4.414), 0.12, "pewter", 20)
            b.rod(pt(4.408), pt(4.426), 0.071, "oxideink", 16)
        b.cyl(cx, cy, 1.628, 22.125, 0.113, "silver", 18, 0.051)
        b.cyl(cx, cy, 23.747, 0.233, 0.074, "pewter", 14, 0.026)


def stair(kit, cx, cy):
    """Central flights and raised planter cheeks. Sides without a clear view are estimated."""
    with kit.mesh(GROUP, "三省问天 · 园台和踏步", basis="HDU 12/14/19 · layout estimate") as b:
        b.cyl(cx, cy, 0.045, 1.607, 7.448, "plinth", 80)
        b.cyl(cx, cy, 1.634, 0.052, 7.473, "steps", 80)
        for j in range(4):
            a = pi * j / 2
            x, y = cos(a), sin(a)

            def at(u, v):
                return cx + x * u - y * v, cy + y * u + x * v

            for i in range(11):
                u = 10.63 - i * 0.352
                b.box(*at(u, 0), 0.043, 0.449, 6.221, 0.129 + 0.142 * i, "riser", a)
                b.box(*at(u + 0.014, 0), 0.159 + 0.142 * i, 0.425, 6.244, 0.078, "steps", a)
            for t in [-1, 1]:
                b.box(*at(8.441, t * 3.211), 0.091, 4.711, 0.247, 1.556, "plinth", a)
                b.box(*at(8.441, t * 3.211), 1.637, 4.741, 0.287, 0.098, "forestone", a)
            # diagonal stone planters and low clipped planting
            rad = 8.031
            theta = a + pi / 4
            u, v = cx + rad * cos(theta), cy + rad * sin(theta)
            b.box(u, v, 0.057, 3.876, 6.422, 1.697, "plinth", theta)
            b.box(u, v, 1.75, 3.94, 6.49, 0.127, "forestone", theta)
            b.box(u, v, 1.876, 3.634, 6.184, 0.021, "soil", theta)
            for m in [-1, 0, 1]:
                for n in range(-3, 4):
                    kit.instance(
                        FLOWERS,
                        "Laurel",
                        (
                            u + m * 1.01 * cos(theta) - n * 0.867 * sin(theta),
                            v + m * 1.01 * sin(theta) + n * 0.867 * cos(theta),
                            1.88,
                        ),
                        (0.952, 0.873, 0.86 + 0.07 * sin(n)),
                        theta + n,
                    )
        for s in (-1, 1):
            for k in range(-6, 7):
                for x, y in ((cx + s * 17, cy + k * 2.55), (cx + k * 2.55, cy + s * 17)):
                    if min(abs(x - cx), abs(y - cy)) < 5:
                        continue
                    b.box(x, y, 0.067, 0.488, 0.494, 0.693, "plinth")
                    for z in (0.228, 0.587, 0.744):
                        b.box(x, y, z, 0.515, 0.521, 0.072, "forestone")
                    b.box(x, y, 0.808, 0.541, 0.548, 0.04, "cap")
                    for a in range(4):
                        u, v = cos(a * pi / 2), sin(a * pi / 2)
                        b.rod(
                            (x + 0.239 * u, y + 0.239 * v, 0.439),
                            (x + 0.263 * u, y + 0.263 * v, 0.439),
                            0.104,
                            "railgrey",
                            12,
                        )
                        b.rod(
                            (x + 0.262 * u, y + 0.262 * v, 0.439),
                            (x + 0.272 * u, y + 0.272 * v, 0.439),
                            0.061,
                            "enamel",
                            12,
                        )
                    if abs(k) in (4, 6):
                        b.cyl(x, y, 0.844, 0.318, 0.245, "plinth", 8, 0.369)
                        b.cyl(x, y, 1.161, 0.038, 0.377, "forestone", 8)
                        kit.instance(FLOWERS, "Azalea", (x, y, 1.192), (0.547, 0.547, 0.414), k + s)


def forum(kit, cx, cy):
    stair(kit, cx, cy)
    stonework(kit, cx, cy)


def hall(kit):
    """Steps at the building in HDU 0 & 19. Rising westward to the 8 m podium."""
    from inscriptions import centre

    centre(kit, GROUP)
    with kit.mesh(GROUP, "四教 · 石阶与休息平台", reference="HDU 00 14 19 · inferred spacing") as b:
        start = -40.361
        z0 = 0.094
        x = start
        step = (8.0 - z0) / 48
        for i in range(48):
            depth = 0.554 if i not in (0, 12, 24, 36) else 2.68
            z = z0 + (i + 1) * step
            b.box(x - depth / 2, 320, 0.036, depth + 0.023, 12.819, z - 0.086, "riser")
            b.box(x - depth / 2 + 0.023, 320, z - 0.062, depth + 0.034, 12.803, 0.062, "steps")
            for j in (-1, 0, 1):
                y = 320 + j * 6.348
                if i % 3 == 0 or depth > 0.7:
                    b.cyl(x - 0.064, y, z, 0.95, 0.032, "silver", 10)
                    b.cyl(x - 0.064, y, z, 0.052, 0.092, "steel", 10)
                for offset in (0, 0.431):
                    h1 = z + 0.943 - offset
                    h2 = z + 0.943 - offset + step if i < 47 else h1
                    if depth > 0.7:
                        b.rod((x, y, h1), (x - depth + 0.51, y, h1), 0.046, "silver", 8)
                    b.rod(
                        (x, y, h1) if depth < 0.7 else (x - depth + 0.51, y, h1),
                        (x - depth, y, h2),
                        0.046,
                        "silver",
                        8,
                    )
            x -= depth
        b.box((x - 76.15) / 2, 320, 0.071, x + 76.21, 12.801, 7.929, "steps")
        for y in (313.52, 326.48):
            for j in range(49):
                u = start - 0.726 * j
                b.box(u, y, 0.049, 0.748, 0.392, 0.51 + j * 0.163, "plinth")
        for j in range(9):
            x = start - 1.964 - j * 3.924
            h = (j + 1) * 0.852
            for sign in (-1, 1):
                y = 320 + sign * 12.126
                b.box(x, y, 0.037, 3.961, 11.247, h, "plinth")
                b.box(x, y, h + 0.036, 3.975, 11.318, 0.157, "forestone")
                b.box(x, y, h + 0.188, 3.728, 10.989, 0.067, "turf")
                for k in range(11):
                    kit.instance(
                        FLOWERS,
                        "Photinia" if j in (1, 5) else "Laurel",
                        (x + 1.248, y - 4.99 + k * 0.998, h + 0.23),
                        (0.725, 0.886, 0.523),
                        j * k + 0.63,
                    )
        for j in range(8):
            y = 339.05 + j * 3.932
            b.box(-58.19, y, 7.994, 34.85, 3.34, 0.081, "turf")
            for x in (-73, -64, -57, -52, -44):
                kit.instance(FLOWERS, "Laurel", (x, y, 8.073), (1.432, 1.155, 0.76), x * y)
        for i in range(4):
            u = 340.061 + i * 7.982
            b.box(-40.63, u, 0.075, 1.086, 7.953, 7.965, "hallstone")
            b.box(-40.54, u, 8.018, 1.402, 8.0, 0.124, "zinc")
            b.box(-40.042, u - 3.34, 0.136, 0.166, 1.127, 7.875, "clearview")
            for j in range(10):
                b.box(-39.954, u - 3.34, 0.149 + 0.78 * j, 0.103, 1.158, 0.054, "zinc")
        # Tall small planting beds in front of the inscription, beyond the stair approach.
        for j in range(3):
            d = 1.196
            x = -35.61 - j * d
            b.box(x, 294.76, 0.052, d, 10.008, 0.463 + j * 0.428, "plinth")
            b.box(x, 294.76, 0.5 + j * 0.428, d + 0.068, 10.09, 0.114, "steps")
            b.box(x, 294.76, 0.613 + j * 0.428, d - 0.136, 9.874, 0.052, "soil")
            for k in range(15):
                kit.instance(
                    FLOWERS,
                    "Azalea" if j == 2 else "Laurel",
                    (x, 290.22 + k * 0.648, 0.669 + j * 0.428),
                    (0.641, 0.604, 0.453 + 0.063 * sin(k)),
                    j * 0.82 + k,
                )
