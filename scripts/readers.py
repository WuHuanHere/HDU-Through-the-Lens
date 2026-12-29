"""Original clothed students and reading furniture. Local forward +Y, ground 0.

Seat boards at 0.45 m, desk at 0.753 m. Body, fingers, footwear, facing pages,
stationery and bags are editable geometry. Poses and layout are design estimates.
"""

from math import cos, pi, sin, tau

import numpy as np
from commute import CAST, loft, roundform
from passers import face, gather, shoe_mesh

# Within the two lobes of the OSM path network in front of the library.
stations = [
    (-9.95, 447.58, -1.21),
    (-12.36, 456.28, -0.58),
    (-6.43, 421.58, 0.76),
    (12.5, 449.3, 0.65),
    (15.56, 417.62, -0.42),
    (10.89, 472.07, 0.04),
    (-4.12, 474.9, 1.22),
    (16.82, 391.18, 0.92),
    (-14.19, 384.79, 0.82),
]


def sweep(b, start, end, shape, mat, phase=0, n=18):
    """Elliptical sleeve or trouser with the section normal to the bone."""
    a = np.array(start)
    d = np.array(end) - a
    tangent = d / np.linalg.norm(d)
    side = np.cross(tangent, [0.0, 0.0, 1.0] if abs(tangent[0]) > 0.9 else [1.0, 0.0, 0.0])
    side /= np.linalg.norm(side)
    other = np.cross(tangent, side)
    base = len(b.v)
    for j, (u, r, w) in enumerate(shape):
        for k in range(n):
            theta = tau * k / n
            crease = 1 + 0.032 * sin(5 * theta + j * 0.44 + phase) + 0.018 * sin(9 * theta - 0.731 * j)
            b.v.append(tuple(a + u * d + crease * (r * cos(theta) * side + w * sin(theta) * other)))
        if j:
            for k in range(n):
                v = base + (j - 1) * n + k
                v2 = base + (j - 1) * n + (k + 1) % n
                b.face((v, v2, v2 + n, v + n), mat)
    b.face(range(base + n - 1, base - 1, -1), mat)
    b.face(range(len(b.v) - n, len(b.v)), mat)


def student(b, k):
    shirt, trouser, shoe, bag, thin = CAST[k]
    skin = ("umber", "sandtone", "oat", "sandtone")[k % 4]
    width = 0.91 if thin else 1
    lean = (0.14, 0.114, 0.152, 0.126, 0.167, 0.13, 0.104, 0.138)[k]
    # Contact with seat, curved lower back and turned shoulders.
    gather(
        b,
        [
            (0, y, z, w * width, d)
            for y, z, w, d in [
                (-0.006, 0.453, 0.119, 0.071),
                (-0.01, 0.468, 0.157, 0.109),
                (-0.025, 0.504, 0.179, 0.125),
                (-0.011, 0.554, 0.176, 0.133),
                (0.0, 0.622, 0.155, 0.112),
            ]
        ],
        trouser,
        0.002,
        28,
        k,
    )
    gather(
        b,
        [
            (0.009 * sin(k), lean * t, z, w * width, d)
            for t, z, w, d in (
                (0.01, 0.546, 0.184, 0.132),
                (0.061, 0.568, 0.186, 0.133),
                (0.13, 0.584, 0.167, 0.126),
                (0.145, 0.603, 0.178, 0.139),
                (0.158, 0.631, 0.171, 0.127),
                (0.23, 0.642, 0.175, 0.13),
                (0.32, 0.684, 0.164, 0.112),
                (0.47, 0.764, 0.16, 0.116),
                (0.64, 0.832, 0.179, 0.123),
                (0.72, 0.894, 0.182, 0.124),
                (0.83, 0.94, 0.207, 0.106),
                (0.89, 0.973, 0.189, 0.101),
                (0.96, 1.013, 0.117, 0.077),
                (1, 1.019, 0.077, 0.065),
            )
        ],
        shirt,
        0.0035,
        30,
        k,
    )
    if b.kit.info.get("edition", 0) >= 68:
        # Stitched side seams, hood and twin collar. Knit rumples vary with lean.
        if k in (1, 2, 4, 5, 7):
            gather(
                b,
                [
                    (0, lean - 0.135, 0.906, 0.111, 0.064),
                    (0, lean - 0.123, 0.94, 0.155, 0.085),
                    (0, lean - 0.091, 0.998, 0.145, 0.082),
                    (0, lean - 0.053, 1.035, 0.096, 0.063),
                ],
                shirt,
                0.0058,
                22,
                k,
            )
            for side in (-1, 1):
                b.wire(
                    [
                        (side * 0.052, lean + 0.065, 1.00),
                        (side * 0.064, lean + 0.102, 0.939),
                        (side * 0.053, lean + 0.119, 0.912),
                        (side * 0.062, lean + 0.095, 0.867 + 0.022 * side),
                    ],
                    0.0027,
                    bag,
                    6,
                )
        for j in range(2):
            b.wire(
                [
                    (
                        0.18 * width * cos(tau * t / 40),
                        0.009 + 0.13 * sin(tau * t / 40),
                        0.563 + j * 0.006 + 0.004 * sin(k + t * 0.6),
                    )
                    for t in range(41)
                ],
                0.00159,
                shirt,
                5,
            )
    for sign in (-1, 1):
        x = sign * 0.092 * width
        anchor = (x, 0.013, 0.548)
        knee = (sign * (0.115 + 0.012 * cos(k)), 0.394 + 0.022 * sign * cos(k), 0.522)
        ankle = (sign * 0.136, 0.358 + 0.06 * sign * sin(k + 0.4), 0.092)
        sweep(
            b,
            anchor,
            knee,
            [
                (-0.153, 0.079, 0.079),
                (-0.054, 0.093, 0.093),
                (0.1, 0.101, 0.097),
                (0.42, 0.093, 0.089),
                (0.79, 0.078, 0.076),
                (0.95, 0.075, 0.07),
                (1.06, 0.066, 0.064),
                (1.122, 0.049, 0.055),
                (1.16, 0.012, 0.034),
            ],
            trouser,
            k,
        )
        sweep(
            b,
            ankle,
            knee,
            [
                (0.079, 0.064, 0.057),
                (0.121, 0.068, 0.064),
                (0.145, 0.059, 0.059),
                (0.25, 0.062, 0.058),
                (0.48, 0.067, 0.06),
                (0.68, 0.07, 0.063),
                (0.84, 0.064, 0.061),
                (0.94, 0.071, 0.066),
                (1.066, 0.06, 0.061),
            ],
            trouser,
            k,
        )
        shoe_mesh(b, *ankle, shoe, "eyewhite", sign, 0)
        # Padded upper sleeve, cuff and resting forearm. Both hands clear the underside.
        shoulder = (sign * 0.159 * width, lean * 0.82, 0.946)
        elbow = (sign * 0.227, 0.312 + 0.017 * cos(k + sign), 0.796)
        wrist = (sign * 0.144, 0.535 + 0.017 * sin(k + sign), 0.801)
        sweep(
            b,
            shoulder,
            elbow,
            [
                (-0.162, 0.028, 0.035),
                (-0.09, 0.061, 0.061),
                (0.02, 0.071, 0.073),
                (0.22, 0.068, 0.071),
                (0.61, 0.064, 0.058),
                (0.74, 0.062, 0.061),
                (0.88, 0.055, 0.052),
                (1.09, 0.048, 0.05),
            ],
            shirt,
            k,
        )
        roundform(b, *elbow, 0.052, 0.052, 0.05, shirt)
        sweep(
            b,
            elbow,
            wrist,
            [
                (-0.08, 0.048, 0.047),
                (0.17, 0.054, 0.05),
                (0.5, 0.049, 0.047),
                (0.68, 0.046, 0.042),
                (0.8, 0.049, 0.045),
                (0.869, 0.04, 0.038),
                (0.911, 0.042, 0.034),
                (0.963, 0.034, 0.03),
            ],
            shirt,
            k,
        )
        roundform(b, wrist[0], wrist[1] + 0.038, 0.795, 0.034, 0.061, 0.021, skin)
        for finger in range(4):
            xx = wrist[0] + sign * (finger - 1.5) * 0.014
            yy = wrist[1] + 0.063
            b.wire(
                [
                    (xx, yy, 0.797),
                    (xx - 0.014 * sign, yy + 0.043, 0.789),
                    (xx - 0.019 * sign, yy + 0.074 - 0.005 * abs(finger - 1), 0.779),
                ],
                0.0072,
                skin,
                7,
            )
        b.rod(
            (wrist[0] - sign * 0.018, wrist[1] + 0.021, 0.796),
            (wrist[0] - sign * 0.054, wrist[1] + 0.082, 0.784),
            0.011,
            skin,
            9,
            0.009,
        )
    loft(
        b,
        [
            (0, lean + 0.009, 0.99, 0.061, 0.058),
            (0, lean + 0.053, 1.052, 0.051, 0.054),
            (0, lean + 0.075, 1.103, 0.056, 0.052),
        ],
        skin,
        18,
    )
    start = len(b.v)
    y0 = lean + 0.088
    z0 = 1.142
    haircut = {1: 0, 5: 6}.get(k, k) if b.kit.info.get("edition", 0) >= 68 else k
    face(b, haircut, 0, y0, z0, skin, bag, thin, 0.44 * k)
    tilt = -0.391 - 0.096 * cos(k * 2.017)
    for i in range(start, len(b.v)):
        x, y, z = b.v[i]
        dy = y - y0
        dz = z - z0
        b.v[i] = (x, y0 + dy * cos(tilt) - dz * sin(tilt), z0 + dy * sin(tilt) + dz * cos(tilt))
    # Visible earbud and curved stitching at the back of a cotton collar.
    if k % 3 == 1:
        for sign in (-1, 1):
            roundform(b, 0.083 * sign, y0, 1.124, 0.009, 0.011, 0.01, "chalk")
            b.rod((0.084 * sign, y0, 1.122), (0.083 * sign, y0 - 0.006, 1.093), 0.004, "chalk", 8)
    b.wire(
        [
            (
                0.096 * cos(i * pi / 16),
                lean - 0.067 * sin(i * pi / 16),
                1.003 - 0.012 * sin(i * pi / 16),
            )
            for i in range(17)
        ],
        0.006,
        shirt,
        7,
    )


def desk(b):
    for j in range(8):
        b.box(0, (j - 3.5) * 0.093, 0.708, 1.932, 0.087, 0.045, "timber")
    for sign in (-1, 1):
        for j in range(4):
            b.box(0, sign * (0.617 + j * 0.102), 0.408, 1.932, 0.096, 0.042, "timber")
        for x in (-0.711, 0.711):
            for y in (0.162, 0.888):
                b.box(x, sign * y, 0.015, 0.072, 0.054, 0.387 if y > 0.5 else 0.689, "graphite")
                b.box(x, sign * y, 0, 0.138, 0.108, 0.017, "zinc")
            b.box(x, sign * 0.765, 0.356, 0.071, 0.455, 0.052, "graphite")
            b.box(x, sign * 0.269, 0.667, 0.066, 0.202, 0.041, "graphite")
            for y in (0.66, 0.866):
                b.cyl(x, y * sign, 0.447, 0.004, 0.009, "silver", 10)
            b.rod((x, sign * 0.168, 0.287), (x, sign * 0.889, 0.148), 0.022, "graphite", 10)
    for x in (-0.711, 0.711):
        b.box(x, 0, 0.659, 0.071, 0.749, 0.049, "graphite")
    b.box(0, 0, 0.629 if b.kit.info.get("edition", 0) >= 68 else 0.532, 1.466, 0.072, 0.063, "graphite")


def pages(b, k):
    # Book centre is 0.58 m beyond seat centre. Surface arches over the binding.
    b.box(0, 0.585, 0.7535, 0.346, 0.238, 0.005, ("maroon", "spruce", "bookcloth")[k % 3])
    for sign in (-1, 1):
        b.box(sign * 0.084, 0.585, 0.7585, 0.163, 0.226, 0.009, "chalk")

        def xyz(u, v):
            return (
                sign * (0.004 + 0.162 * u),
                0.585 + 0.225 * v,
                0.768 + 0.008 * sin(pi * u) - 0.002 * u,
            )

        for j in range(12):
            b.poly(
                [xyz(j / 12, -0.5), xyz((j + 1) / 12, -0.5), xyz((j + 1) / 12, 0.5), xyz(j / 12, 0.5)],
                "linen",
            )
        for j in range(13):
            y = (j - 6) * 0.059
            b.wire(
                [
                    (x, c, z + 0.0006)
                    for x, c, z in [xyz(u / 12, y) for u in range(1, 10 if j % 4 == 0 else 12)]
                ],
                0.00054,
                "slatewear",
                4,
            )
    if k % 2:
        b.cyl(0.239, 0.628, 0.754, 0.166, 0.034, "steel", 16)
        b.cyl(0.239, 0.628, 0.913, 0.035, 0.033, "bookmetal", 16, 0.026)
        b.cyl(0.239, 0.628, 0.947, 0.023, 0.027, "graphite", 16)
    b.rod((-0.21, 0.483, 0.759), (-0.249, 0.624, 0.759), 0.0049, "maroon", 8)


def modules(kit):
    with kit.mesh("MASTER", "庭园 · 木条书桌与双面长凳") as b:
        desk(b)
    if kit.info.get("edition", 0) >= 68:
        with kit.mesh("MASTER", "书袋 · 帆布与皮带", smooth_sprays=True) as b:
            gather(
                b,
                [
                    (0, 0, 0.002, 0.126, 0.065),
                    (0, 0, 0.014, 0.153, 0.079),
                    (0, 0.018, 0.11, 0.16, 0.095),
                    (0, 0.033, 0.31, 0.134, 0.064),
                    (0, 0.039, 0.355, 0.106, 0.044),
                    (0, 0.046, 0.372, 0.042, 0.026),
                ],
                "canvas",
                0.004,
                26,
            )
            roundform(b, 0, -0.065, 0.136, 0.119, 0.045, 0.096, "bookcloth")
            for side in (-1, 1):
                b.wire(
                    [
                        (side * 0.079, 0.044, 0.319),
                        (side * 0.067, 0.068, 0.37),
                        (side * 0.092, 0.136, 0.214),
                        (side * 0.137, 0.046, 0.031),
                    ],
                    0.013,
                    "bookcloth",
                    8,
                )
            b.wire(
                [
                    (0.127 * cos(pi * j / 15), -0.011, 0.239 + 0.117 * sin(pi * j / 15))
                    for j in range(16)
                ],
                0.0042,
                "graphite",
                6,
            )
            b.box(0.097, -0.022, 0.267, 0.015, 0.011, 0.044, "silver")
    for k in range(8):
        if kit.info.get("edition", 0) >= 70:
            from body_motion import studying
            from student_kit import Character
            from student_mesh import CLOSET, Figure

            fig = Figure(CLOSET[k])
            actor = Character(fig)
            actor.write(kit, f"自习 · {k}", actor.shape(studying(fig, k)))
        else:
            with kit.mesh("MASTER", f"自习 · {k}", smooth_sprays=True) as b:
                student(b, k)
        with kit.mesh("MASTER", f"书页 · {k}") as b:
            pages(b, k)


def place(kit, group, people, basis):
    total = 0
    for j, (x, y, angle) in enumerate(stations):
        kit.instance(group, "庭园 · 木条书桌与双面长凳", (x, y, 0), 1, angle, desk_index=j, basis=basis)
        for side, dx in [(-1, 0.296), (1, -0.283), (-1, -0.472)][: (2, 1, 0, 2, 1, 3, 1, 0, 2)[j]]:
            dx = dx if side == -1 else -0.318
            dy = side * 0.748
            loc = (x + dx * cos(angle) - dy * sin(angle), y + dy * cos(angle) + dx * sin(angle), 0)
            a = angle + (pi if side > 0 else 0)
            k = (total * 3 + 2) % 8
            kit.instance(
                people,
                f"自习 · {k}",
                loc,
                1,
                a,
                reader=total,
                desk_index=j,
                basis="Fictitious clothed reader. Original seated pose.",
            )
            kit.instance(group, f"书页 · {k}", loc, 1, a, book_index=total, desk_index=j, basis=basis)
            if kit.info.get("edition", 0) >= 68 and side == 1:
                sx, sy = 0.45, 0.755
                bag_position = (
                    x + sx * cos(angle) - sy * sin(angle),
                    y + sy * cos(angle) + sx * sin(angle),
                    0.45,
                )
                kit.instance(
                    group, "书袋 · 帆布与皮带", bag_position, 1, angle + 0.11, desk_index=j, basis=basis
                )
            total += 1
    return total
