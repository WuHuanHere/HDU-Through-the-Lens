"""Movable, separate roof study pieces. The white object and panel bank
are visible in October 2024. No assertion about their purpose or present use.
"""

from math import cos, pi

import numpy as np
from academic_parts import WHITE, vent
from motor import car
from xinyi_plan import GROUP, OWNER


def panel(b, x, y, z, n, u=1.572, w=1.793, h=0.59):
    for k in range(n):
        a = x + k * (u + 0.062)
        for s in (-1, 1):
            xx = a + 0.314 * u * s
            b.box(xx, y, z, 0.196, w + 0.246, 0.121, "plinth")
            for d in (-1, 1):
                b.box(xx, y + 0.47 * d * w, z + 0.1, 0.053, 0.053, 0.284 + (d + 1) * 0.49 * h, "alloy")

        def point(r, t):
            return (a + (r - 0.5) * u, y + (t - 0.5) * w, z + 0.378 + t * h)

        b.poly([point(0, 0), point(1, 0), point(1, 1), point(0, 1)], "solarBlue")
        b.poly(
            [(r, t, v - 0.042) for r, t, v in (point(0, 1), point(1, 1), point(1, 0), point(0, 0))],
            "alloy",
        )
        for j in range(7):
            b.rod(point(j / 6, 0), point(j / 6, 1), 0.031 if j in (0, 6) else 0.003, "alloy", 6)
        for j in range(11):
            b.rod(point(0, j / 10), point(1, j / 10), 0.031 if j in (0, 10) else 0.003, "alloy", 6)
        b.wire(
            [
                point(0.83, 0.18),
                (a + 0.306, y - 0.404, z + 0.137),
                (a + 0.102, y - 0.388, z + 0.056),
                (a + 0.092, y + 1.4, z + 0.028),
            ],
            0.019,
            "rubber",
            6,
        )


def specimen(kit):
    n = "0070 · 白色车身及支座"
    with kit.mesh("MASTER", n, smooth_shell=True) as b:
        car(b, "busIvory", True, 6, on_stands=True)
    kit.instance(
        GROUP,
        n,
        (-125.43, 199.29, 19.039),
        1,
        pi * 0.482,
        host=OWNER,
        xinyi="stand",
        basis="Visible on the roof in local 0070, 2024-10-29. Purpose unknown.",
    )
    with kit.mesh(GROUP, "信义楼 · 车身基座、小光伏板和明管", host=OWNER, xinyi="roof") as b:
        b.box(-125.431, 199.295, 18.916, 5.447, 2.982, 0.138, "roofRepair", -0.061)
        panel(b, -122.14, 196.36, 18.934, 1, 2.377, 1.342, 0.263)
        # Short upstand, elbow, pipe crossing the roof and white cap.
        b.wire(
            [
                (-115.087, 202.042, 19.279),
                (-115.632, 202.042, 19.279),
                (-115.928, 202.042, 19.154),
                (-143.72, 202.042, 19.154),
                (-143.891, 202.042, 19.083),
                (-143.91, 202.042, 18.911),
            ],
            0.078,
            "oxide",
            12,
        )
        b.wire(
            [(-133.39, 202.07, 19.15), (-133.39, 197.476, 19.15), (-133.39, 197.354, 18.91)],
            0.084,
            "zinc",
            12,
        )
        for x in np.arange(-143.21, -115.44, 2.874):
            b.box(x, 202.042, 18.925, 0.195, 0.316, 0.164, "stone2")
            b.rod((x - 0.031, 202.042, 19.154), (x + 0.031, 202.042, 19.154), 0.099, "brushed", 12)
        for x, y in [(-144.57, 192.902), (-140.341, 202.386), (-132.37, 192.349), (-134.837, 200.215)]:
            b.cyl(x, y, 18.929, 0.481, 0.068, "alloy", 12)
            b.cyl(x, y, 19.377, 0.062, 0.127, WHITE, 12)


def plant(b, r):
    z = 27.526
    for x in [
        -117.649,
        -113.819,
        -109.153,
        -106.869,
        -98.139,
        -93.726,
        -86.486,
        -78.226,
        -76.71,
        -71.58,
    ]:
        # Facing the roof with flexible tubes exiting under the outer guard.
        b.box(x, 143.237, z - 0.009, 1.103, 0.42, 1.144, "porcelain")
        for j in range(18):
            b.box(x, 143.019, z + 0.092 + 0.054 * j, 0.909, 0.042, 0.043, "grilleIron")
        b.wire(
            [
                (x + 0.219, 143.137, z + 0.101),
                (x + 0.24, 142.291, z + 0.046),
                (x + 0.348, 142.235, z - 0.297),
                (x + 0.492, 142.238, z - r.uniform(1.451, 3.994)),
            ],
            0.031,
            "railgrey",
            7,
        )
    panel(b, -93.856, 153.981, z, 7, 1.488, 1.717, 1.082)
    for x, y in [(-79.817, 157.103), (-74.35, 158.007)]:
        panel(b, x, y, z + 1.04, 2, 1.386, 1.598, 0.841)
        for dx in (-0.37, 1.774):
            b.box(x + dx, y, z, 0.372, 1.545, 0.243, "plinth")
            for dy in (-0.691, 0.681):
                b.box(x + dx, y + dy, z + 0.135, 0.084, 0.087, 1.017, "steel")
    for x in (-76.66, -74.44, -72.1):
        vent(b, x, 153.26, z, w=1.476, h=1.164)
    b.wire(
        [(-116.975, 158.556, z + 0.193), (-72.985, 158.556, z + 0.193), (-72.983, 153.196, z + 0.197)],
        0.095,
        "brushed",
        12,
    )
    for x in np.arange(-115.71, -73, 4.583):
        b.box(x, 158.556, z - 0.006, 0.28, 0.498, 0.141, "plinth")
    for x, y in ((-122.03, 144.656), (-69.244, 144.466)):
        b.box(x, y, z - 0.031, 0.882, 0.821, 2.899, WHITE)
        b.box(x, y, z + 2.865, 0.983, 0.881, 0.089, "alloy")
        for j in range(4):
            b.box(x, y - 0.425, z + 2.133 + j * 0.148, 0.713, 0.076, 0.064, "slate")
    # Raised experimental frame. The interior equipment is left unspecified.
    for x in (-81.272, -79.441):
        for y in (148.393, 150.115):
            b.cyl(x, y, z, 1.522, 0.048, "oxide", 8)
    for y in (148.393, 150.115):
        b.box(-80.356, y, z + 1.406, 2.05, 0.081, 0.081, "oxide")


def cell_wall(b):
    """Segmented south-facing brick screen. The transverse openings go through."""

    def at(t):
        return (
            -106.477 + 32.79 * t,
            140.527 - 6.271 * (0.5 - 0.5 * cos(pi * t)),
            5.431 + 1.273 * cos(pi * t),
        )

    for j in range(7):
        for i in range(8):
            u = j / 7 + i / 56
            v = u + 1 / 56
            x, y, z = at(u)
            X, Y, Z = at(v)
            a, c = (x, y), (X, Y)
            head = (z + Z) / 2
            if i in (1, 2):
                b.beam(a, c, 2.453, 0.664, 0.451, "redBlocks")
                b.beam(a, c, 3.932, 0.664, head - 3.921, "redBlocks")
                b.beam(a, c, 2.924, 0.724, 0.065, "stone2")
            else:
                b.beam(a, c, -0.142, 0.664, head + 0.156, "redBlocks")
                b.beam(a, c, -0.029, 0.717, 0.323, "greycourse")
            b.beam(a, c, head - 0.051, 0.701, 0.315, WHITE)
            b.beam(
                a, c, head + 0.263, 0.744, 0.084, "oxide" if j < 5 and (i + j) % 4 != 0 else "gardenCap"
            )
    for t in [0, 0.99]:
        x, y, _ = at(t)
        b.box(x, y - 0.097, -0.047, 0.691, 0.798, 3.947, "redBlocks")
