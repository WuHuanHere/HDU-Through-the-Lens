"""Clothed background figures, all native geometry, eight variants with a shared stride.
Rings are measured in local metres. The front of the figure is positive Y.
"""

from math import cos, exp, hypot, pi, sin, sqrt, tau

from commute import CAST, STRIDE, loft, roundform


def gather(b, rows, material, w=0.002, n=18, phase=0):
    """Tapered fabric, two slightly twisting wrinkle frequencies across each ring."""
    start = len(b.v)
    loft(b, rows, material, n)
    for i in range(len(rows)):
        for j in range(n):
            a = j * tau / n
            at = start + i * n + j
            x, y, z = b.v[at]
            r = w * (
                sin(6 * a + 0.17 * i + phase) + 0.47 * cos(4 * a - 0.35 * i) + 0.44 * sin(2.4 * i + a)
            )
            b.v[at] = (x + r * cos(a), y + r * sin(a), z + w * 0.64 * sin(3 * a + i * 0.5))


def face(b, k, cx, cy, cz, skin, bag, pony, t):
    start = len(b.v)
    # Jaw, lower lip, upper lip, cheekbones, eye sockets, temple and brow.
    rows = [
        (-0.108, 0.066, 0.018, 0.021),
        (-0.102, 0.051, 0.034, 0.04),
        (-0.086, 0.024, 0.052, 0.068),
        (-0.077, 0.013, 0.059, 0.079),
        (-0.063, 0.006, 0.065, 0.091),
        (-0.057, 0.004, 0.067, 0.09),
        (-0.048, 0.003, 0.069, 0.094),
        (-0.035, 0.001, 0.071, 0.091),
        (-0.018, 0, 0.076, 0.091),
        (0.001, -0.003, 0.077, 0.09),
        (0.012, -0.002, 0.076, 0.087),
        (0.021, -0.002, 0.076, 0.088),
        (0.032, -0.001, 0.077, 0.094),
        (0.061, -0.002, 0.078, 0.092),
        (0.085, -0.006, 0.073, 0.081),
        (0.108, -0.01, 0.059, 0.059),
        (0.12, -0.01, 0.037, 0.039),
        (0.125, -0.01, 0.018, 0.024),
    ]
    loft(b, [(cx, cy + dy, cz + z, w, d) for z, dy, w, d in rows], skin, 36)
    for i in range(start, len(b.v)):
        x, y, z = b.v[i]
        u, v = abs(x - cx), z - cz
        if y > cy:
            cheek = 0.005 * exp(-(((u - 0.047) / 0.016) ** 2) - ((v + 0.012) / 0.016) ** 2)
            chin = -0.009 * exp(-(((u - 0.047) / 0.028) ** 2) - ((v + 0.079) / 0.031) ** 2)
            eye = -0.004 * exp(-(((u - 0.031) / 0.016) ** 2) - ((v - 0.013) / 0.008) ** 2)
            b.v[i] = (x, y + cheek + chin + eye, z)
    loft(
        b,
        [
            (cx, cy + y, cz + z, w, d)
            for z, y, w, d in [
                (-0.037, 0.088, 0.006, 0.005),
                (-0.03, 0.092, 0.013, 0.013),
                (-0.024, 0.099, 0.012, 0.016),
                (-0.016, 0.098, 0.009, 0.016),
                (0.011, 0.086, 0.006, 0.011),
                (0.029, 0.083, 0.008, 0.009),
            ]
        ],
        skin,
        12,
    )
    for a in (-1, 1):
        roundform(b, cx + a * 0.011, cy + 0.095, cz - 0.027, 0.006, 0.008, 0.005, skin)
        roundform(b, cx + a * 0.076, cy - 0.004, cz - 0.012, 0.012, 0.017, 0.029, skin)
        roundform(b, cx + a * 0.084, cy - 0.002, cz - 0.011, 0.004, 0.01, 0.017, "ear")
        b.wire(
            [
                (cx + a * x, cy + y, cz + z)
                for x, y, z in [
                    (0.016, 0.084, 0.024),
                    (0.033, 0.082, 0.028),
                    (0.046, 0.072, 0.028),
                    (0.055, 0.063, 0.024),
                ]
            ],
            0.0027,
            "hair",
            6,
        )
        roundform(b, cx + a * 0.031, cy + 0.074, cz + 0.01, 0.012, 0.006, 0.004, "eyewhite")
        roundform(b, cx + a * 0.03, cy + 0.079, cz + 0.01, 0.0046, 0.003, 0.0047, "hair")
        b.wire(
            [
                (cx + a * x, cy + y, cz + z)
                for x, y, z in [
                    (0.017, 0.081, 0.011),
                    (0.03, 0.08, 0.014),
                    (0.039, 0.076, 0.014),
                    (0.045, 0.071, 0.011),
                ]
            ],
            0.0018,
            "lash",
            6,
        )
        if k in [0, 4, 7]:
            rim = [
                (
                    cx + a * (0.031 + 0.026 * cos(q * pi / 10)),
                    cy + 0.094 - 0.005 * cos(q * pi / 10),
                    cz + 0.009 + 0.018 * sin(q * pi / 10),
                )
                for q in range(21)
            ]
            b.wire(rim, 0.0019, "graphite", 6)
            b.wire(
                [rim[0], (cx + a * 0.072, cy + 0.075, cz + 0.012), (cx + a * 0.082, cy, cz + 0.016)],
                0.0018,
                "graphite",
                6,
            )
    if k in [0, 4, 7]:
        b.rod(
            (cx - 0.008, cy + 0.099, cz + 0.012),
            (cx + 0.008, cy + 0.099, cz + 0.012),
            0.002,
            "graphite",
            6,
        )
    b.wire(
        [
            (cx + x * 0.022, cy + 0.095 - 0.004 * x * x, cz - 0.059 + 0.002 * x * x)
            for x in [-1, -0.5, 0, 0.5, 1]
        ],
        0.0026,
        "lip",
        7,
    )
    # Grow the hair cap from the hairline over the crown to the nape.
    n = 40
    apex = len(b.v)
    b.v.append((cx, cy - 0.011, cz + 0.144))
    for j in range(1, 13):
        for i in range(n):
            a = tau * i / n
            theta = 1.6 - 0.65 * sin(a) + 0.071 * sin(a * 7 + k) + 0.025 * sin(3 * k + a * 5)
            if k in [0, 6, 7]:
                theta += 0.17 * max(0, sin(a)) * (1 + cos(a * 4 + 0.79 * k))
            if pony:
                theta += 0.24 * (1 - sin(a))
            u = theta * j / 12
            w = 0.089 + 0.0014 * sin(11 * a + j * 0.32)
            d = 0.108 + 0.0012 * cos(11 * a - j * 0.3)
            b.v.append(
                (
                    cx + w * sin(u) * cos(a),
                    cy - 0.008 + d * sin(u) * sin(a),
                    cz + 0.007 + 0.137 * cos(u),
                )
            )
        base = apex + 1 + (j - 1) * n
        for i in range(n):
            l, r = base + i, base + (i + 1) % n
            b.face([apex, l, r] if j == 1 else [l - n, l, r, r - n], "hair")
    if pony:
        roundform(b, cx, cy - 0.096, cz - 0.011, 0.055, 0.053, 0.082, "hair")
        drift = 0.027 * sin(t + 0.6)
        loft(
            b,
            [
                (
                    cx + drift * u,
                    cy - 0.131 - 0.037 * u,
                    cz - 0.246 + 0.24 * (1 - u),
                    0.025 + 0.01 * (1 - u),
                    0.019 + 0.019 * (1 - u),
                )
                for u in (1, 0.84, 0.4, 0.15, 0)
            ],
            "hair",
            12,
        )
        roundform(b, cx, cy - 0.13, cz - 0.038, 0.041, 0.046, 0.01, bag)
    if k in (1, 5):
        roundform(b, cx, cy - 0.004, cz + 0.099, 0.097, 0.119, 0.061, bag)
        roundform(b, cx, cy + 0.109, cz + 0.062, 0.087, 0.072, 0.009, bag)
    if b.kit.info.get("edition", 0) >= 67:
        # Varied partings, fine side locks and earlobes, shared topology through gait.
        for sign in (-1, 1):
            modern = b.kit.info.get("edition", 0) >= 68
            for j in range(23 if modern else 11):
                beta = 0.083 + j * 0.047 + 0.018 * sin(1.102 * j + k) if modern else 0.183 + j * 0.072
                locks = []
                for i in range(9):
                    u = i / 8
                    a = 0.21 + u * (1.41 - beta * 0.62 + 0.06 * sin(3 * k + j))
                    yaw = beta + (0.43 if k % 2 else -0.31) * (1 - u)
                    if modern:
                        yaw += 0.052 * sin(3.5 * u + j * 0.27) - 0.155 * u
                        a += 0.095 * sin(4.22 * j + sign) * u
                    locks.append(
                        (
                            cx + sign * (0.0894 if modern else 0.0915) * sin(a) * cos(yaw),
                            cy - 0.008 + (0.1084 if modern else 0.11) * sin(a) * sin(yaw),
                            cz + (0.007 if modern else 0.008) + (0.138 if modern else 0.14) * cos(a),
                        )
                    )
                b.wire(
                    locks,
                    0.000762 + 0.00022 * sin(j) if modern else 0.00191 + 0.0006 * sin(j),
                    "hair",
                    5,
                )
            if k in (2, 3, 7):
                roundform(
                    b, cx + 0.082 * sign, cy + 0.002, cz - 0.034, 0.0036, 0.0039, 0.0046, "silver"
                )
    # Small glance and natural forward inclination.
    yaw = 0.065 * sin(t + 0.4 * k) + 0.108 * sin(k * 3)
    nod = -0.083 + 0.031 * sin(t * 2 + 0.24)
    for i in range(start, len(b.v)):
        x, y, z = b.v[i]
        dx, dy, dz = x - cx, y - cy, z - cz
        dy, dz = dy * cos(nod) - dz * sin(nod), dy * sin(nod) + dz * cos(nod)
        b.v[i] = (cx + dx * cos(yaw) - dy * sin(yaw), cy + dy * cos(yaw) + dx * sin(yaw), cz + dz)


def hand(b, wrist, sign, skin, tilt):
    x, y, z = wrist
    index = len(b.v)
    loft(
        b,
        [
            (x + sign * dx, y + dy, z + dz, w, d)
            for dx, dy, dz, w, d in [
                (0.003, 0.006, -0.092, 0.015, 0.031),
                (0.004, 0.006, -0.064, 0.019, 0.038),
                (0.002, 0.006, -0.029, 0.02, 0.033),
                (0, 0, 0.011, 0.022, 0.029),
            ]
        ],
        skin,
        10,
    )
    for i, dy in enumerate([0.034, 0.016, -0.002, -0.02]):
        length = [0.06, 0.068, 0.062, 0.054][i]
        b.wire(
            [
                (x + sign * dx, y + dy + oy, z - 0.081 + dz)
                for dx, oy, dz in [
                    (0.005, 0, 0),
                    (0.004, 0.002, -length * 0.48),
                    (-0.009, 0.007, -length * 0.89),
                    (-0.012, 0.01, -length),
                ]
            ],
            0.008,
            skin,
            7,
        )
    b.wire(
        [
            (x - sign * 0.013, y + 0.011, z - 0.019),
            (x - sign * 0.019, y + 0.036, z - 0.047),
            (x - sign * 0.024, y + 0.044, z - 0.076),
        ],
        0.012,
        skin,
        8,
    )
    for j in range(index, len(b.v)):
        xx, yy, zz = b.v[j]
        b.v[j] = (
            xx,
            y + (yy - y) * cos(tilt) - (zz - z) * sin(tilt),
            z + (zz - z) * cos(tilt) + (yy - y) * sin(tilt),
        )


def shoe_mesh(b, x, y, z, shoe, sock, sign, roll):
    idx = len(b.v)
    loft(
        b,
        [
            (x, y + 0.052, z + dz, w, d)
            for dz, w, d in [
                (-0.091, 0.053, 0.13),
                (-0.086, 0.057, 0.137),
                (-0.065, 0.059, 0.139),
                (-0.059, 0.057, 0.138),
            ]
        ],
        "rubber",
        16,
    )
    loft(
        b,
        [
            (x, y + dy, z + dz, w, d)
            for dy, dz, w, d in [
                (0.052, -0.061, 0.055, 0.135),
                (0.052, -0.046, 0.056, 0.136),
                (0.051, -0.027, 0.055, 0.127),
                (0.017, -0.012, 0.053, 0.102),
                (0.009, 0.012, 0.051, 0.079),
                (-0.004, 0.028, 0.049, 0.068),
            ]
        ],
        shoe,
        16,
    )
    loft(b, [(x, y - 0.004, z + 0.012, 0.043, 0.054), (x, y, z + 0.088, 0.041, 0.049)], sock, 12)
    for i in range(3):
        row = y + 0.067 + 0.016 * i
        b.rod(
            (x - 0.025, row, z + 0.014 - i * 0.008),
            (x + 0.025, row + 0.005, z + 0.014 - i * 0.008),
            0.003,
            "eyewhite",
            6,
        )
    b.wire(
        [
            (x + sign * 0.054, y + dy, z + dz)
            for dy, dz in [(-0.007, -0.019), (0.027, -0.043), (0.079, -0.03)]
        ],
        0.004,
        sock,
        6,
    )
    for i in range(idx, len(b.v)):
        xx, yy, zz = b.v[i]
        b.v[i] = (
            xx,
            y + cos(roll) * (yy - y) - sin(roll) * (zz - z),
            z + sin(roll) * (yy - y) + cos(roll) * (zz - z),
        )


def satchel(b, x, h, k, m, accent, thin):
    if k == 3:
        b.wire(
            [
                (x + 0.101, -0.054, h + 0.491),
                (x + 0.108, 0.04, h + 0.51),
                (x - 0.014, 0.167, h + 0.345),
                (x - 0.165, 0.096, h + 0.22),
                (x - 0.17, -0.038, h + 0.18),
                (x - 0.05, -0.12, h + 0.3),
                (x + 0.101, -0.054, h + 0.491),
            ],
            0.017,
            m,
            9,
        )
        gather(
            b,
            [
                (x - 0.15, -0.112, h + 0.067, 0.07, 0.047),
                (x - 0.152, -0.112, h + 0.108, 0.1, 0.058),
                (x - 0.162, -0.111, h + 0.198, 0.092, 0.051),
                (x - 0.16, -0.111, h + 0.225, 0.08, 0.037),
            ],
            m,
        )
        return
    size = 0.85 if thin else 1
    base = h + (0.015 if k % 3 == 0 else 0)

    def part(d, rows, colour):
        gather(b, [(x, y + d, base + z, w * size, r) for z, w, y, r in rows], colour, 0.0018, 20)

    part(
        0,
        [
            (0.081, 0.107, -0.152, 0.049),
            (0.093, 0.129, -0.156, 0.069),
            (0.128, 0.136, -0.155, 0.077),
            (0.213, 0.133, -0.149, 0.074),
            (0.36, 0.128, -0.14, 0.078),
            (0.421, 0.12, -0.126, 0.071),
            (0.45, 0.108, -0.115, 0.065),
            (0.467, 0.086, -0.11, 0.05),
            (0.474, 0.064, -0.109, 0.032),
        ],
        m,
    )
    part(
        -0.207,
        [
            (0.13, 0.097, 0, 0.021),
            (0.144, 0.117, 0, 0.038),
            (0.237, 0.112, 0.002, 0.045),
            (0.26, 0.104, 0.012, 0.042),
            (0.267, 0.085, 0.013, 0.034),
        ],
        m,
    )
    b.wire(
        [
            (x + i * size, -0.225 - 0.025 * cos(12 * i), base + 0.24 + 0.005 * cos(i * 14))
            for i in [-0.106, -0.07, -0.035, 0, 0.035, 0.07, 0.106]
        ],
        0.003,
        "graphite",
        7,
    )
    b.box(x + 0.027, -0.254, base + 0.221, 0.009, 0.006, 0.026, "silver")
    b.box(x - 0.019, -0.251, base + 0.177, 0.038, 0.006, 0.017, accent)
    b.wire(
        [
            (x + i * size, -0.15, base + 0.458 + 0.033 * cos(i * 27))
            for i in [-0.055, -0.035, 0, 0.035, 0.055]
        ],
        0.008,
        m,
        8,
    )
    for sign in (-1, 1):
        b.wire(
            [
                (x + sign * x0 * size, y, base + z)
                for x0, y, z in [
                    (0.08, -0.152, 0.441),
                    (0.114, -0.069, 0.504),
                    (0.111, 0.036, 0.514),
                    (0.112, 0.101, 0.481),
                    (0.121, 0.15, 0.393),
                    (0.144, 0.114, 0.314),
                    (0.17, 0.059, 0.254),
                    (0.179, -0.039, 0.201),
                    (0.124, -0.121, 0.135),
                ]
            ],
            0.016,
            m,
            9,
        )
        b.rod(
            (x + sign * 0.13 * size, 0.14, base + 0.367),
            (x + sign * 0.14 * size, 0.124, base + 0.331),
            0.018,
            "graphite",
            7,
        )
        b.wire(
            [
                (x + sign * xx * size, y, base + z)
                for xx, y, z in [
                    (0.13, -0.149, 0.121),
                    (0.134, -0.148, 0.237),
                    (0.129, -0.154, 0.344),
                    (0.116, -0.158, 0.411),
                    (0.082, -0.158, 0.451),
                    (0.047, -0.157, 0.46),
                    (0.001, -0.159, 0.464),
                ]
            ],
            0.003,
            "graphite",
            6,
        )
    if k in [1, 4, 6]:
        b.cyl(x + 0.125 * size, -0.17, base + 0.164, 0.184, 0.033, accent, 12)
        b.cyl(x + 0.125 * size, -0.17, base + 0.345, 0.038, 0.024, "silver", 12)


def pose(b, k, phase):
    shirt, jeans, shoe, bag, thin = CAST[k]
    skin = ("umber", "sandtone", "oat", "sandtone")[k % 4]
    sock = "eyewhite" if k % 2 else "graphite"
    # Narrower at the waist. Body rotation opposes the pelvis.
    size = 0.905 if thin else 1.0
    t = phase * tau
    hip = 0.9 - 0.028 * cos(2 * t)
    sway = 0.021 * sin(t)
    shoulder = 0.025 * cos(t)
    neck = hip + 0.505
    for side in (-1, 1):
        q = (phase + (0 if side == 1 else 0.5)) % 1
        if q <= 0.5:
            y = STRIDE * (0.25 - q)
            z = 0.092
            roll = 0
        else:
            u = (q - 0.5) * 2
            y = STRIDE * (-0.25 - 0.5 * u + 3 * u * u - 2 * u**3)
            roll = -0.51 * sin(pi * u) ** 2 - 0.166 * sin(2 * pi * u)
            z = 0.092 + 0.141 * sin(pi * u) ** 2 + 0.048 * sin(pi * u)
        x0, x1 = side * 0.087 * size + sway, side * 0.063
        dz = z - hip
        dy = y - side * 0.013 * cos(t)
        length = hypot(dy, dz)
        l1, l2 = 0.426, 0.422
        assert length < l1 + l2, (q, length)
        along = (length**2 + l1**2 - l2**2) / (2 * length)
        h = sqrt(l1 * l1 - along * along)
        kx = (x0 + x1) * 0.5
        ky = along * dy / length - dz * h / length + side * 0.013 * cos(t)
        kz = hip + along * dz / length + dy * h / length
        rows = [
            (x1, y, z + 0.044, 0.052, 0.063),
            (x1, y, z + 0.06, 0.055, 0.064),
            (0.96 * x1 + 0.04 * kx, y * 0.95 + ky * 0.05, z + 0.08, 0.05, 0.059),
            (0.86 * x1 + 0.14 * kx, y * 0.85 + ky * 0.15, z + 0.102, 0.056, 0.064),
            (0.67 * x1 + 0.33 * kx, y * 0.67 + ky * 0.33, z * 0.67 + kz * 0.33, 0.057, 0.071),
            (0.43 * x1 + 0.57 * kx, y * 0.43 + ky * 0.57, z * 0.43 + kz * 0.57, 0.06, 0.074),
            (kx, ky - 0.015, kz - 0.054, 0.063, 0.065),
            (kx, ky + 0.003, kz - 0.03, 0.067, 0.068),
            (kx, ky + 0.009, kz - 0.013, 0.061, 0.064),
            (kx, ky + 0.011, kz + 0.018, 0.065, 0.066),
            (kx, ky, kz + 0.047, 0.066, 0.072),
            (0.85 * kx + 0.15 * x0, ky * 0.87, kz + 0.064, 0.068, 0.071),
            (0.52 * kx + 0.48 * x0, ky * 0.52, kz * 0.52 + hip * 0.48, 0.079, 0.087),
            (0.22 * kx + 0.78 * x0, ky * 0.23, kz * 0.22 + hip * 0.78, 0.084, 0.096),
            (x0, side * 0.013 * cos(t), hip + 0.054, 0.086, 0.101),
        ]
        gather(b, [(x, y, z, w * size, d * size) for x, y, z, w, d in rows], jeans, 0.003, 16, k)
        shoe_mesh(b, x1, y, z, shoe, sock, side, roll)
        arm = (0.39 + 0.025 * (k % 3)) * cos(t) * side
        root = (side * 0.167 * size + sway, 0.028 - side * shoulder, neck - 0.031)
        el = (side * 0.217 * size + sway, root[1] - 0.294 * sin(arm), root[2] - 0.294 * cos(arm))
        tilt = 0.31 - arm + 0.075 * sin(t) * side
        wi = (side * 0.212 * size + sway, el[1] + 0.248 * sin(tilt), el[2] - 0.248 * cos(tilt))

        def line(p, q, items, m, rumple):
            gather(
                b,
                [
                    (*(v + (w - v) * a for v, w in zip(p, q)), r * size, r * size * 1.13)
                    for a, r in items
                ],
                m,
                rumple,
                13,
            )

        line(
            wi,
            el,
            [(-0.045, 0.025), (0.12, 0.031), (0.4, 0.037), (0.74, 0.043), (0.9, 0.047), (1.061, 0.04)],
            skin,
            0.0008,
        )
        if k in [0, 3, 6]:
            line(el, root, [(-0.04, 0.041), (0.27, 0.047), (0.69, 0.048)], skin, 0.0007)
            line(
                el,
                root,
                [
                    (0.28, 0.062),
                    (0.321, 0.066),
                    (0.38, 0.061),
                    (0.59, 0.064),
                    (0.82, 0.066),
                    (0.96, 0.066),
                    (1.099, 0.051),
                    (1.173, 0.023),
                ],
                shirt,
                0.0028,
            )
        else:
            line(
                wi,
                el,
                [
                    (-0.005, 0.035),
                    (0.077, 0.036),
                    (0.095, 0.046),
                    (0.17, 0.051),
                    (0.26, 0.043),
                    (0.35, 0.049),
                    (0.74, 0.054),
                    (0.88, 0.057),
                    (1.02, 0.054),
                ],
                shirt,
                0.0024,
            )
            line(
                el,
                root,
                [
                    (-0.027, 0.054),
                    (0.071, 0.057),
                    (0.14, 0.053),
                    (0.28, 0.059),
                    (0.57, 0.061),
                    (0.77, 0.066),
                    (0.94, 0.064),
                    (1.084, 0.051),
                    (1.154, 0.022),
                ],
                shirt,
                0.0027,
            )
        hand(b, wi, side, skin, tilt * 0.72)
    gather(
        b,
        [
            (sway, -0.006, hip - 0.004, 0.16 * size, 0.1),
            (sway, -0.007, hip + 0.081, 0.171 * size, 0.113),
            (sway, 0, hip + 0.152, 0.148 * size, 0.102),
        ],
        jeans,
    )
    gather(
        b,
        [
            (sway, y, hip + dz, w * size, d)
            for y, dz, w, d in [
                (0, 0.042, 0.183, 0.124),
                (0, 0.062, 0.184, 0.126),
                (0.002, 0.091, 0.167, 0.121),
                (0.005, 0.114, 0.176, 0.124),
                (0.008, 0.142, 0.165, 0.113),
                (0.006, 0.165, 0.177, 0.114),
                (0.003, 0.202, 0.163, 0.105),
                (0.01, 0.24, 0.156, 0.113),
                (0.013, 0.309, 0.168, 0.121),
                (0.02, 0.365, 0.178, 0.126),
                (0.025, 0.423, 0.186, 0.116),
                (0.024, 0.465, 0.201, 0.103),
                (0.029, 0.49, 0.182, 0.091),
                (0.031, 0.507, 0.125, 0.079),
                (0.038, 0.523, 0.077, 0.066),
            ]
        ],
        shirt,
        0.0026,
        28,
        k * 0.76,
    )
    # Cuffs, crew neck, jacket seam and an optional hood.
    loft(
        b,
        [
            (sway, 0.036, hip + 0.511, 0.082 * size, 0.077),
            (sway, 0.038, hip + 0.528, 0.077 * size, 0.072),
        ],
        shirt,
        20,
    )
    if k in (2, 4, 7):
        b.wire(
            [
                (sway, y, hip + dh)
                for y, dh in [
                    (0.127, 0.06),
                    (0.122, 0.18),
                    (0.126, 0.274),
                    (0.149, 0.361),
                    (0.139, 0.419),
                    (0.124, 0.483),
                    (0.111, 0.524),
                ]
            ],
            0.003,
            "graphite",
            7,
        )
        roundform(b, sway, -0.054, hip + 0.48, 0.132, 0.089, 0.065, shirt)
    if b.kit.info.get("edition", 0) >= 67:
        # Double stitched hems and individual zip pulls, sewn into each animated pose.
        for dz in (0.049, 0.057):
            b.wire(
                [
                    (
                        sway + 0.185 * size * cos(a * tau / 28),
                        0.127 * sin(a * tau / 28),
                        hip + dz + 0.002 * sin(a * 0.73 + k),
                    )
                    for a in range(29)
                ],
                0.0015,
                shirt,
                5,
            )
        if k in (2, 4, 7):
            b.rod((sway, 0.142, hip + 0.43), (sway + 0.003, 0.161, hip + 0.402), 0.0043, "silver", 7)
    satchel(b, sway, hip, k, bag, shirt, thin)
    loft(
        b,
        [
            (sway, 0.033, hip + 0.492, 0.062, 0.062),
            (sway, 0.049, hip + 0.564, 0.048, 0.053),
            (sway, 0.061, hip + 0.636, 0.052, 0.051),
        ],
        skin,
        16,
    )
    face(b, k, sway, 0.065 + 0.006 * cos(t + 0.22), neck + 0.189, skin, bag, thin, t)
    # Different statures while preserving the world-space stride and plantar contact.
    factor = (1.04, 1.005, 0.971, 0.949, 1.011, 1.023, 0.984, 0.959)[k]
    b.v = [(x, y, z * factor) for x, y, z in b.v]
