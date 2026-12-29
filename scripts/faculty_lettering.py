"""Draw the middle glyph separately. Optical weights follow the 2021 blue
Xinda plaque. Aerial footage resolves the disk but not these small strokes.
"""

from functools import lru_cache

from letterpress import profile
from placards import cut, raised, strokes
from shapely import Polygon, box, union_all
from shapely.affinity import scale
from xinbo_sign import BLUE, IVORY, centre


@lru_cache(None)
def glyph(c):
    if c in ("信", "楼"):
        return cut(c)
    if c == "仁":
        strokes0 = strokes("信")
        return centre(
            union_all(
                [
                    scale(strokes0[0], 1.17, 1.0, origin=(0, 0)),
                    box(13.4, 3.1, 33.38, 7.13),
                    box(10.1, 26.2, 35.12, 30.45),
                ]
            ),
            True,
        )
    if c == "义":
        # The dot and tapered crossing arms match the proportions of the
        # white-on-blue / blue-on-white faculty series, no typeface claim.
        return centre(
            union_all(
                [
                    Polygon([(11.348, 1.419), (15.214, 0.224), (20.443, 6.695), (16.132, 8.592)]),
                    Polygon(
                        [
                            (2.145, 4.817),
                            (6.372, 3.271),
                            (10.281, 10.901),
                            (16.114, 18.04),
                            (23.683, 24.292),
                            (34.621, 29.105),
                            (32.384, 33.21),
                            (23.512, 29.83),
                            (15.226, 24.133),
                            (8.221, 16.315),
                            (4.131, 9.408),
                        ]
                    ),
                    Polygon(
                        [
                            (26.525, 2.766),
                            (31.194, 4.061),
                            (28.37, 10.924),
                            (24.578, 17.287),
                            (18.336, 23.862),
                            (10.303, 29.684),
                            (2.001, 33.485),
                            (0.104, 29.331),
                            (8.538, 25.368),
                            (15.571, 20.429),
                            (21.775, 13.488),
                            (25.28, 7.591),
                        ]
                    ),
                ]
            ),
            True,
        )
    if c == "诚":
        # Fit an OFL outline to the width of the adjacent geometric
        # glyphs. Only the white disk is resolved on the western gable.
        return profile(c)
    if c == "礼":
        return centre(
            union_all(
                [
                    box(6, 0, 10.99, 5.07),
                    Polygon(
                        [
                            (0.258, 5.09),
                            (16.29, 5.09),
                            (16.29, 8.39),
                            (12.38, 14.24),
                            (17.18, 18.97),
                            (17.18, 23.97),
                            (11.14, 18.63),
                            (11.14, 33),
                            (6.77, 33),
                            (6.77, 19.151),
                            (0.15, 24.11),
                            (0.15, 19.73),
                            (6.29, 14.39),
                            (10.17, 8.73),
                            (0.258, 8.73),
                        ]
                    ),
                    Polygon(
                        [
                            (19.62, 0.14),
                            (24.37, 0.14),
                            (24.37, 27.64),
                            (25.11, 28.57),
                            (29.34, 28.57),
                            (30.22, 27.69),
                            (30.93, 22.89),
                            (35, 24.33),
                            (34.32, 29.87),
                            (33.06, 31.71),
                            (30.83, 32.67),
                            (23.09, 32.67),
                            (20.78, 31.77),
                            (19.62, 29.78),
                        ]
                    ),
                ]
            ),
            True,
        )
    raise KeyError(c)


def signs(s, x, out, z, c, step=0.358):
    for k, key in enumerate(("信", c, "楼")):
        raised(s.b, s, x + (k - 1) * step, out, z, glyph(key), step * 0.86, step * 0.779, BLUE, 0.0035)


def disk(s, x, z, c, number, out=0.084, r=0.675):
    factor = r / 0.675
    for radius, d0, d1, m in [
        (r, -0.117, 0.015, "zinc"),
        (r - 0.009, 0.013, 0.042, BLUE),
        (r - 0.065, 0.041, 0.049, IVORY),
    ]:
        s.b.rod((*s.point(x, out + d0), z), (*s.point(x, out + d1), z), radius, m, 96)
    signs(s, x, out + 0.0487, z + 0.124 * factor, c, 0.364 * factor)
    raised(
        s.b,
        s,
        x,
        out + 0.0488,
        z - 0.249 * factor,
        profile(str(number)),
        0.185 * factor if number == 1 else 0.235 * factor,
        0.283 * factor,
        BLUE,
        0.004,
    )


def board(s, x, z, c, roman, out, w=1.875):
    scale = w / 1.84
    for d, h, t, sz, m in [
        (0.014, -0.295, 0.048, 0.586, "zinc"),
        (0.046, -0.286, 0.028, 0.565, IVORY),
        (0.061, -0.285, 0.006, 0.177, BLUE),
    ]:
        s.box(x, out + d, z + h * scale, w if m == "zinc" else w - 0.024, t, sz * scale, m)
    signs(s, x, out + 0.0602, z + 0.092 * scale, c, 0.323 * scale)
    widths = [(0.028 if a in "il" else 0.05 if a == " " else 0.0625) * scale for a in roman]
    dx = -(sum(widths) + 0.009 * (len(roman) - 1) * scale) * 0.5
    for a, t in zip(roman, widths):
        if a != " ":
            high = (0.084 if a in "XBild" else 0.061) * scale
            low = 0.019 * scale if a == "g" else 0
            raised(
                s.b,
                s,
                x + dx + t * 0.5,
                out + 0.0638,
                z - 0.222 * scale + (high - low) * 0.5,
                profile(a),
                t,
                high + low,
                "porcelain",
                0.0017,
            )
        dx += t + 0.009 * scale
