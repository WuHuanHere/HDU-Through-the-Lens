"""Raised three-character placard based on HDU's 2021 Xinda photo.
Optical construction in 35×33 units. Individual strokes and hardware are authored
here. The name of the font on the original has not been established. Local use.
"""

from functools import lru_cache

from inscriptions import tablet
from letterpress import profile
from shapely import Polygon, box, union_all
from shapely.affinity import scale, translate

HEIGHT = 86 / 267
BASIS = "HDU 新生指南 2021 / Xinda Building, 28 and 29"
COLS = [(517, 552), (570, 604), (621, 657)]
LATIN = [
    (524, 534),
    (536, 539),
    (542, 550),
    (552, 561),
    (563, 571),
    (577, 587),
    (590, 598),
    (601, 604),
    (607, 609),
    (612, 620),
    (623, 626),
    (629, 637),
    (639, 647),
]


def strokes(c):
    if c == "信":
        return [
            Polygon(
                [
                    (4.78, 0.15),
                    (9.27, 0.15),
                    (7.13, 6.75),
                    (7.13, 32.98),
                    (2.71, 32.98),
                    (2.71, 11.08),
                    (0, 11.08),
                    (0, 8.41),
                    (1.18, 7.51),
                    (2.186, 5.34),
                ]
            ),
            box(20.13, 0.12, 25.84, 4.16),
            box(10.137, 2.94, 35, 6.075),
            box(10.916, 8.921, 34, 12.165),
            box(10.901, 15.881, 34.12, 19.026),
            box(10.84, 22.277, 34.19, 32.853).difference(box(15.536, 25.391, 29.118, 29.569)),
        ]
    if c == "达":
        return [
            box(0.88, 0.176, 6.927, 5.869),
            Polygon(
                [
                    (0, 11.071),
                    (6.924, 11.071),
                    (6.924, 26.811),
                    (8.166, 28.278),
                    (10.32, 29.026),
                    (34, 29.026),
                    (34, 32.024),
                    (10.981, 32.024),
                    (8.132, 31.777),
                    (5.604, 30.72),
                    (3.403, 32.102),
                    (0, 32.114),
                    (0, 29.071),
                    (1.79, 28.415),
                    (2.367, 26.752),
                    (2.367, 14.578),
                    (0, 14.578),
                ]
            ),
            box(9.241, 2.972, 34, 6.941),
            Polygon(
                [
                    (18.853, 0.134),
                    (24.063, 0.134),
                    (23.39, 6.4),
                    (22.167, 12.62),
                    (20.955, 16.74),
                    (18.06, 23.072),
                    (16.539, 24.946),
                    (9.359, 24.946),
                    (9.359, 22.09),
                    (12.588, 21.327),
                    (13.647, 20.585),
                    (15.856, 15.35),
                    (17.385, 10.8),
                    (18.39, 6.344),
                ]
            ),
            Polygon(
                [
                    (20.84, 9.732),
                    (25.217, 9.732),
                    (30.001, 20.227),
                    (30.998, 21.991),
                    (34, 22.02),
                    (34, 24.706),
                    (26.741, 24.706),
                    (26.122, 23.522),
                    (22.822, 16.461),
                ]
            ),
        ]
    assert c == "楼"
    return [
        box(5.872, 0.04, 9.839, 32.964),
        box(0.063, 3.828, 14.933, 6.987),
        Polygon(
            [
                (2.047, 10.742),
                (4.304, 10.742),
                (3.874, 25.728),
                (3.32, 31.447),
                (0.823, 31.733),
                (1.661, 23.088),
            ]
        ),
        Polygon(
            [
                (11.17, 10.673),
                (13.91, 10.673),
                (14.487, 24.154),
                (15.513, 30.736),
                (12.369, 30.736),
                (11.599, 24.547),
            ]
        ),
        box(15.806, 3.25, 35.843, 6.082),
        box(23.759, 0.028, 27.79, 15.677),
        Polygon([(17.224, 0.551), (20.429, 0.02), (21.894, 4.211), (17.899, 4.211)]),
        Polygon([(31.613, 0.593), (35.14, 0.593), (33.469, 4.125), (29.539, 4.125)]),
        Polygon(
            [
                (18.494, 8.08),
                (21.947, 8.08),
                (20.569, 14.12),
                (19.208, 15.418),
                (15.49, 15.418),
                (15.585, 13.546),
                (16.919, 12.92),
            ]
        ),
        Polygon(
            [
                (29.179, 8.089),
                (32.719, 8.089),
                (34.212, 12.997),
                (35.913, 13.221),
                (35.913, 15.585),
                (32.114, 15.585),
                (30.506, 14.422),
            ]
        ),
        box(15.796, 19.243, 35.986, 22.089),
        Polygon(
            [
                (18.099, 17.559),
                (22.211, 17.559),
                (22.276, 23.711),
                (23.132, 24.835),
                (30.523, 29.278),
                (35.976, 30.152),
                (35.976, 32.984),
                (29.973, 32.343),
                (25.987, 30.667),
                (19.686, 26.352),
                (18.102, 24.319),
            ]
        ),
        Polygon(
            [
                (31.782, 17.655),
                (35.35, 17.655),
                (35.561, 23.812),
                (35.014, 25.249),
                (26.727, 30.829),
                (22.175, 32.31),
                (15.788, 32.982),
                (15.788, 30.15),
                (21.136, 28.93),
                (30.771, 24.573),
                (31.647, 23.537),
            ]
        ),
    ]


@lru_cache(maxsize=3)
def cut(c):
    p = union_all(strokes(c))
    x, y, a, b = p.bounds
    g = scale(translate(p, -(x + a) * 0.5, -(y + b) * 0.5), 1 / (a - x), -1 / (b - y), origin=(0, 0))
    assert g.is_valid and g.area > 0.324
    return g


def raised(b, s, x, out, z, path, w, h, material, relief=0.006):
    shape = scale(path, w, h, origin=(0, 0))
    tablet(b, shape, (*s.point(x, out), z), s.a, 0, 0.00445 + relief, material, material, False)


def sign(b, s, x, z, out, width, clinic=False):
    """Board centre z, rear wall at out. The colour transition is at row 159."""
    u = width / 267
    text = "校医院" if clinic else "信达楼"
    hue = "emeraldTab" if clinic else "cobaltTab"
    s.box(x, out + 0.012, z - 43 * u, width + 0.018, 0.065, 86 * u + 0.021, "zinc")
    s.box(x, out + 0.051, z - 42.5 * u, width, 0.023, 85.2 * u, "porcelainBlue")
    s.box(x, out + 0.062, z - 42.91 * u, width, 0.006, 28.51 * u, hue)
    for c, (a, d) in zip(text, COLS):
        path = profile(c) if clinic else cut(c)
        raised(
            b,
            s,
            x + ((a + d) * 0.5 - 586) * u,
            out + 0.0623,
            z + 14.045 * u,
            path,
            (d - a) * u,
            32.3 * u,
            hue,
            0.0025,
        )
    # Preserve the cap / x-height and descender of the published English caption.
    if not clinic:
        for c, (a, d) in zip("XindaBuilding", LATIN):
            high = 12.55 if c in "XBild" else 9.82
            low = 3.04 if c == "g" else 0
            raised(
                b,
                s,
                x + ((a + d) * 0.5 - 586) * u,
                out + 0.0648,
                z + (-34.442 + (high - low) * 0.5) * u,
                profile(c),
                (d - a) * u,
                (high + low) * u,
                "porcelain",
                0.0016,
            )
    else:
        # Caption is not legible. This is an editorial translation.
        for j, c in enumerate("Hospital"):
            high = 12.89 if c in "Hilt" else 9.44
            low = 3.12 if c == "p" else 0
            xx = [-31.6, -20.6, -11.35, -2.22, 4.95, 10.11, 18.31, 25.99][j]
            raised(
                b,
                s,
                x + xx * u,
                out + 0.0648,
                z + (-34.442 + (high - low) * 0.5) * u,
                profile(c),
                (2.49 if c in "il" else 6.35 if c == "t" else 8.962) * u,
                (high + low) * u,
                "porcelain",
                0.0016,
            )
    for dx in (-1, 1):
        for dz in (-1, 1):
            b.rod(
                (*s.point(x + dx * (width * 0.5 - 0.024), out + 0.061), z + dz * 39.46 * u),
                (*s.point(x + dx * (width * 0.5 - 0.024), out + 0.068), z + dz * 39.46 * u),
                0.007,
                "alloy",
                6,
            )


def mail(b, s, x, z, out, step):
    for i, c in enumerate("收发大厅"):
        # The individual strokes appear heavier through the shaded transom.
        path = profile(c).buffer(
            [0.012, 0.014, 0.021, 0.019][i], quad_segs=2, join_style="mitre", mitre_limit=1.86
        )
        raised(
            b, s, x + (i - 1.5) * step, out, z, path, 0.466 * step, 0.465 * step, "postalGreen", 0.026
        )
