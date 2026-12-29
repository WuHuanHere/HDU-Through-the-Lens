"""Xinbo Building. Approximate the wall lettering in 0214_0742.
The signage is modelled for the local scene. No commercial identity inferred.
"""

from functools import lru_cache

from identity import shapes
from letterpress import profile
from placards import cut, raised
from shapely import Polygon, box, union_all
from shapely.affinity import scale, translate

BLUE = "cobaltTab"
IVORY = "porcelainBlue"


def centre(p, flip=False):
    x, y, a, b = p.bounds
    return scale(
        translate(p, -(x + a) * 0.5, -(y + b) * 0.5),
        1 / (a - x),
        (-1 if flip else 1) / (b - y),
        origin=(0, 0),
    )


@lru_cache(maxsize=1)
def bo():
    # Ten radical, compact upper fields and shortened right hook. Match the
    # squared strokes in the two legible characters of the Xinda guide.
    return centre(
        union_all(
            [
                box(3.42, 0.14, 7.58, 33.2),
                box(0.1, 9.17, 10.78, 12.53),
                box(11.06, 2.79, 35.02, 5.46),
                box(20.93, 0, 24.57, 19.61),
                Polygon([(27.06, 0.14), (31.45, 0.14), (33.42, 3.48), (29.53, 3.48)]),
                box(12.41, 7.07, 33.74, 9.45),
                box(12.41, 7.19, 16.08, 19.46),
                box(12.55, 11.43, 33.18, 13.68),
                box(12.55, 15.59, 33.18, 17.79),
                box(30.17, 7.25, 33.74, 19.47),
                box(10.22, 21.31, 35.73, 24.31),
                Polygon([(13.39, 25.59), (17.49, 25.59), (20.01, 30.21), (15.59, 30.21)]),
                Polygon(
                    [
                        (27.37, 18.89),
                        (31.28, 18.89),
                        (31.28, 30.74),
                        (30.95, 31.91),
                        (29.36, 32.94),
                        (23.26, 32.94),
                        (22.22, 30.01),
                        (26.79, 30.01),
                        (27.37, 29.58),
                    ]
                ),
            ]
        ),
        True,
    )


def title(s, x, out, z, step):
    for i, p in enumerate((cut("信"), bo(), cut("楼"))):
        raised(s.b, s, x + (i - 1) * step, out, z, p, step * 0.857, step * 0.779, BLUE, 0.0028)


def marker(s, x, z, out=0.069):
    def disc(r, d, h, m):
        s.b.rod((*s.point(x, d), z), (*s.point(x, d + h), z), r, m, 80)

    disc(0.674, out - 0.117, 0.132, "zinc")
    disc(0.665, out + 0.012, 0.027, BLUE)
    disc(0.606, out + 0.036, 0.009, IVORY)
    title(s, x, out + 0.0445, z + 0.114, 0.358)
    raised(s.b, s, x, out + 0.0446, z - 0.269, profile("7"), 0.235, 0.276, BLUE, 0.0037)


def board(s, x, z, out, w=1.84):
    scale = w / 1.84
    for d, h, t, sz, m in (
        (0.014, -0.295, 0.048, 0.586, "zinc"),
        (0.046, -0.286, 0.028, 0.565, IVORY),
        (0.061, -0.285, 0.006, 0.177, BLUE),
    ):
        s.box(x, out + d, z + h * scale, w if m == "zinc" else w - 0.024, t, sz * scale, m)
    title(s, x, out + 0.0598, z + 0.092 * scale, 0.318 * scale)
    # The Roman name is an editorial reading, not a confirmed transcription.
    starts = -0.423 * scale
    for c in "Xinbo Building":
        width = (0.03 if c in "il" else 0.05 if c == " " else 0.0625) * scale
        if c != " ":
            high = (0.084 if c in "XBild" else 0.061) * scale
            low = 0.019 * scale if c == "g" else 0
            raised(
                s.b,
                s,
                x + starts + width / 2,
                out + 0.0637,
                z - 0.223 * scale + (high - low) * 0.5,
                profile(c),
                width,
                high + low,
                "porcelain",
                0.0017,
            )
        starts += width + 0.009 * scale


def printshop(s, x, z, out):
    s.box(x, out - 0.077, z - 0.765, 5.923, 0.224, 1.552, "railgrey")
    for k in range(-56, 57):
        s.box(x + k * 0.052, out + 0.047, z - 0.755, 0.026, 0.086, 1.535, "alloy")
    for h in [-0.774, 0.766]:
        s.box(x, out + 0.035, z + h, 5.975, 0.209, 0.038, "silver")
    # The white disk is discernible, its interior mark is not legible.
    for r, d, m in ((0.321, 0.087, "porcelain"), (0.154, 0.127, "alloy")):
        s.b.rod((*s.point(x - 2.021, out + d), z), (*s.point(x - 2.021, out + d + 0.051), z), r, m, 42)
    for j, c in enumerate("杭电图文工作室"):
        if j < 2:
            p = centre(shapes()[c])
        else:
            p = profile(c).buffer(0.009, quad_segs=2, join_style="mitre", mitre_limit=1.53)
        raised(
            s.b,
            s,
            x - 1.315 + 0.527 * j,
            out + 0.088,
            z + (0.032 if j == 0 else 0.012),
            p,
            0.486 if j > 1 else 0.535,
            0.492 if j > 1 else 0.544,
            "shutter",
            0.073,
        )
