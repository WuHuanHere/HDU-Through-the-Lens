"""Original, low-speed road and parked vehicles in metres, front pointing south.
Derived from block proportions only. No manufacturer badge, route or plate numbers.
"""

from math import cos, pi, sin, tau

GROUP = "51 · 交通 | Vehicles"


def contour(a, front, rear, z, r, n=5):
    r = min(r, a * 0.97, (rear - front) * 0.4)
    for x, y, k in [
        (a - r, front + r, -1),
        (a - r, rear - r, 0),
        (r - a, rear - r, 1),
        (r - a, front + r, 2),
    ]:
        for i in range(n + 1):
            t = pi * 0.5 * (k + i / n)
            yield x + r * cos(t), y + r * sin(t), z


def shell(b, stations, m, n=5):
    old = None
    for j, (z, a, front, rear, r) in enumerate(stations):
        pts = list(contour(a, front, rear, z, r, n))
        row = list(range(len(b.v), len(b.v) + len(pts)))
        b.v.extend(pts)
        if not old:
            b.face(row[::-1], m)
        else:
            for k, p in enumerate(row):
                b.face([old[k - 1], old[k], p, row[k - 1]], m)
        old = row
    b.face(old, m)


def wheel(b, x, y, r, w, s, z=0):
    # Widen towards the sidewall, leaving a narrow raised silver ring.
    for t, d, q, rad, mat in [
        (0, w, 0.89, 1, "rubber"),
        (0.10, w + 0.008, 1, 0.877, "rubber"),
        (0.30, w + 0.016, 0.64, 0.62, "railgrey"),
        (0.55, w + 0.024, 0.55, 0.53, "silver"),
        (0.88, w + 0.032, 0.43, 0.42, "zinc"),
        (0.90, w + 0.04, 0.23, 0.25, "alloy"),
    ]:
        b.rod((x + s * t * w, y, r + z), (x + s * d, y, r + z), r * q, mat, 20, r * rad)
    for k in range(7):
        a = tau * k / 7
        h = x + s * (w + 0.035)
        b.rod(
            (h, y + cos(a) * r * 0.118, r + z + sin(a) * r * 0.118),
            (h, y + cos(a) * r * 0.539, r + z + sin(a) * r * 0.539),
            0.033,
            "alloy",
            5,
            0.024,
        )


def coach(b, accent="coachBlue"):
    # Two axles, five side windows and a shallow crown. Glazed belt has its own geometry.
    body = "busIvory"
    shell(
        b,
        [
            (0.316, 1.126, -5.291, 5.179, 0.341),
            (0.459, 1.221, -5.419, 5.25, 0.322),
            (0.834, 1.232, -5.453, 5.261, 0.317),
            (0.948, 1.221, -5.445, 5.24, 0.314),
        ],
        accent,
        7,
    )
    shell(
        b,
        [
            (0.671, 1.223, -5.459, 5.256, 0.329),
            (0.914, 1.252, -5.457, 5.267, 0.312),
            (1.386, 1.247, -5.403, 5.213, 0.289),
            (1.813, 1.236, -5.316, 5.178, 0.279),
        ],
        body,
        7,
    )
    shell(
        b,
        [
            (1.253, 1.221, -5.423, 5.196, 0.271),
            (1.541, 1.248, -5.404, 5.198, 0.254),
            (2.844, 1.226, -5.209, 5.17, 0.246),
            (3.042, 1.194, -5.125, 5.127, 0.257),
        ],
        "busGlass",
        8,
    )
    shell(
        b,
        [
            (2.973, 1.206, -5.181, 5.137, 0.238),
            (3.139, 1.156, -5.105, 5.094, 0.23),
            (3.267, 0.914, -5.02, 5.04, 0.256),
            (3.321, 0.667, -4.963, 4.967, 0.198),
        ],
        body,
        6,
    )
    shell(b, [(3.232, 0.69, -0.74, 3.263, 0.177), (3.482, 0.563, -0.49, 3.153, 0.117)], "porcelain")
    for y in [0.148, 1.167, 2.122]:
        b.cyl(0, y, 3.479, 0.031, 0.403, "steel", 16)
        b.cyl(0, y, 3.51, 0.012, 0.357, "railgrey", 16)
        for i in range(7):
            b.box(0, y + 0.093 * (i - 3), 3.528, 0.662, 0.034, 0.02, "cap")
    b.box(0, -5.286, 1.191, 2.12, 0.305, 0.108, "busNavy")
    b.box(0, -5.462, 0.676, 0.421, 0.032, 0.125, "plateHoney")
    for j in range(4):
        b.box(0, -5.464, 0.834 + 0.065 * j, 1.162, 0.032, 0.033, "railgrey")
    for s in [-1, 1]:
        # One tall service door and dark, solid windscreen margins.
        for i, y in enumerate([-5.007, -3.853, -2.34, -0.88, 0.53, 1.926, 3.371, 4.932]):
            b.box(s * 1.233, y, 1.505, 0.043, 0.085 if i else 0.144, 1.52, "busNavy")
        if s == -1:
            b.box(s * 1.247, -4.478, 0.485, 0.045, 0.996, 2.478, "railgrey")
            for j in [-1, 1]:
                b.box(s * 1.274, -4.478 + 0.22 * j, 0.81, 0.035, 0.413, 2.077, "busGlass")
            for i in range(3):
                b.box(s * 1.265, -4.478, 0.501 + 0.073 * i, 0.008, 0.98, 0.028, "silver")
        b.box(1.248 * s, 0.521, 1.769, 0.026, 8.845, 0.081, "black")
        b.box(1.24 * s, 0.518, 2.846, 0.028, 8.877, 0.038, "slate")
        b.box(1.252 * s, 0.493, 1.287, 0.022, 8.718, 0.103, accent)
        for y in [-3.127, 3.183]:
            wheel(b, 0.953 * s, y, 0.463, 0.297, s)
        for y in [-2.121, -0.66, 0.803, 2.019, 4.019]:
            b.box(1.246 * s, y, 0.802, 0.021, 0.027, 0.476, "alloy")
            b.box(1.237 * s, y - 0.452, 0.688, 0.022, 0.123, 0.02, "yellow")
        for j in range(9):
            b.box(1.253 * s, 4.52, 0.813 + j * 0.044, 0.025, 0.926, 0.022, "zinc")
        b.rod((1.153 * s, -5.071, 2.859), (1.43 * s, -5.553, 2.654), 0.04, "busNavy", 7)
        b.rod((1.43 * s, -5.553, 2.661), (1.442 * s, -5.586, 2.247), 0.074, body, 9)
        b.box(0.86 * s, -5.417, 0.784, 0.437, 0.141, 0.197, "busNavy")
        for lamp in (0.75, 0.947):
            b.rod((s * lamp, -5.471, 0.886), (s * lamp, -5.509, 0.886), 0.081, "headlamp", 12)
        b.box(s * 0.971, 5.242, 0.781, 0.231, 0.046, 0.502, "stopLens")
        b.rod((0.066 * s, -5.451, 1.428), (s * 0.921, -5.401, 1.616), 0.018, "rubber", 6)
        b.rod((0.572 * s, -5.383, 1.36), (0.828 * s, -5.428, 1.596), 0.018, "silver", 5)
        b.box(1.039 * s, -5.188, 2.249, 0.061, 0.063, 0.924, "busIvory")
    b.box(0, -5.196, 2.776, 1.478, 0.074, 0.248, "busNavy")
    b.box(0, -5.239, 2.836, 1.309, 0.026, 0.103, "plateHoney")
    b.box(0, 5.248, 0.734, 0.479, 0.046, 0.138, "plateHoney")


def sedan(b, colour="coachInk", tall=False):
    h = 0.22 if tall else 0
    shell(
        b,
        [
            (0.218, 0.808, -2.062, 2.102, 0.255),
            (0.32, 0.895, -2.204, 2.201, 0.309),
            (0.664, 0.933, -2.219, 2.224, 0.324),
            (0.804, 0.921, -2.095, 2.205, 0.343),
            (0.93, 0.826, -1.224, 2.084, 0.373),
        ],
        colour,
    )
    shell(
        b,
        [
            (0.889, 0.864, -1.39, 1.979, 0.275),
            (0.971, 0.854, -1.187, 1.908, 0.246),
            (1.398 + h, 0.726, -0.566, 1.31 + h * 1.9, 0.296),
            (1.443 + h, 0.694, -0.477, 1.259 + h * 1.986, 0.315),
        ],
        "busGlass",
        7,
    )
    shell(
        b,
        [
            (1.418 + h, 0.727, -0.523, 1.276 + 1.8 * h, 0.274),
            (1.495 + h, 0.665, -0.45, 1.188 + 1.86 * h, 0.208),
            (1.523 + h, 0.473, -0.293, 1.089 + 1.89 * h, 0.188),
        ],
        colour,
    )
    b.box(0, -2.216, 0.419, 1.182, 0.031, 0.193, "rubber")
    for j in range(3):
        b.box(0, -2.237, 0.457 + j * 0.051, 0.961, 0.019, 0.023, "alloy")
    for y in [-2.244, 2.226]:
        b.box(0, y, 0.487, 0.356, 0.024, 0.117, "coachBlue")
    for s in [-1, 1]:
        for y in [-1.438, 1.424]:
            wheel(b, s * 0.693, y, 0.328, 0.231, s)
        b.box(0.692 * s, -2.115, 0.648, 0.371, 0.161, 0.107, "headlamp", s * 0.22)
        b.box(0.685 * s, 2.185, 0.62, 0.451, 0.091, 0.168, "stopLens", -s * 0.095)
        for y, off in [(-1.188, 0.715), (0.258, 0), (1.816, h * 1.75 - 0.61)]:
            b.rod(
                (s * 0.848, y, 0.901),
                (s * 0.709, y + off, 1.433 + h),
                0.051 if y < 1 else 0.078,
                colour,
                7,
            )
        b.box(s * 0.884, -0.686, 1.017, 0.195, 0.161, 0.096, colour)
        b.box(s * 0.895, -0.612, 1.022, 0.156, 0.04, 0.081, "slatesash")
        b.box(s * 0.882, 0.195, 0.851, 0.021, 2.515, 0.023, "silver")
        for y in (-0.05, 1.026):
            b.box(s * 0.931, y, 0.769, 0.033, 0.167, 0.044, "railgrey")
        for y in [-0.871, 0.348, 1.216]:
            b.box(s * 0.929, y, 0.412, 0.012, 0.008, 0.31, "slate")


def windscreen(b):
    # Curved windscreen edge, sun band and separate rubber surround.
    def line(x, z):
        return x, -5.42 + 0.146 * (z - 1.45) + 0.07 * x * x, z

    for k in range(12):
        x = -1.014 + 0.169 * k
        y = x + 0.169
        for lo, hi, m in [
            (1.429, 1.524, "busNavy"),
            (1.524, 2.57, "busGlass"),
            (2.57, 2.771, "slatesash"),
        ]:
            b.poly([line(x, lo), line(y, lo), line(y, hi), line(x, hi)], m)
    for s in (-1, 1):
        b.rod(line(s * 1.022, 1.478), line(s * 1.022, 2.846), 0.035, "rubber", 8)
        b.rod((s * 0.849, -5.415, 1.536), (s * 0.609, -5.333, 1.947), 0.023, "busNavy", 6)
        b.rod((s * 0.259, -5.365, 1.723), (s * 0.91, -5.3, 2.036), 0.022, "rubber", 6)
        b.rod((s * 0.918, -5.426, 1.493), (s * 0.677, -5.343, 1.973), 0.015, "zinc", 5)
        for i in (0, 1, 2):
            b.rod(
                (s * 1.044, -5.399, 0.517 + 0.05 * i),
                (s * 1.049, -5.421, 0.517 + 0.05 * i),
                0.018,
                "headlamp",
                8,
            )
        for j in range(5):
            b.box(s * 1.241, -4.6 + 1.984 * j, 2.691, 0.033, 0.558, 0.113, "slatesash")
    b.box(0, -5.452, 1.176, 0.478, 0.038, 0.026, "alloy")
    for i in range(13):
        b.box(-0.558 + i * 0.093, -5.254, 2.855, 0.044, 0.014, 0.069, "oldRose")


def masters(kit):
    labels = []
    for i, (prefix, paint) in enumerate(
        [
            ("Coach", "coachBlue"),
            ("Car", "coachInk"),
            ("Car", "busIvory"),
            ("Car", "tinPaint"),
            ("Van", "tinPaint"),
            ("Car", "cabBlue"),
            ("Van", "busIvory"),
            ("Car", "coachWine"),
        ]
    ):
        key = prefix + " " + str(i)
        labels.append(key)
        with kit.mesh("MASTER", key) as b:
            if not i:
                coach(b, paint)
                if kit.info.get("edition", 0) >= 31:
                    windscreen(b)
            elif kit.info.get("edition", 0) >= 38:
                from motor import car

                b.item[2]["smooth_shell"] = True
                car(b, paint, prefix == "Van", i)
            else:
                sedan(b, paint, prefix == "Van")
    kit.cars = labels


def place(kit, index, x, y, z, angle=0, source="inferred street life", **props):
    if not hasattr(kit, "cars"):
        masters(kit)
    kit.instance(GROUP, kit.cars[index], (x, y, z), 1, angle, basis=source, vehicle=index, **props)
