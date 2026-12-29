"""Approximate right-to-left inset under an inclined surround. No photograph textures."""

from hashlib import sha256
from math import hypot
from pathlib import Path

import shapely as sh
from fontTools import subset
from fontTools.ttLib import TTFont
from letterpress import Contour
from shapely.affinity import scale, translate
from vine_bays import FILL, GRIT, HIGH, LANDING, MARK, MORTAR, SLAB

LABEL = "藤廊寄梦"
FILE = Path("assets/props/WenyiBrush.ttf")


def subset_font():
    src = Path("references/lettering/MaShanZheng-Regular.ttf")
    assert (
        sha256(src.read_bytes()).hexdigest()
        == "6d2546bb189c732a8ca29af9e22457b152387d158aa459e4ac2ce1e51788b7fb"
    )
    font = TTFont(src, recalcTimestamp=False)
    s = subset.Subsetter()
    s.populate(text=LABEL + " ")
    s.subset(font)
    assert all(ord(c) in font.getBestCmap() for c in LABEL)
    for r in font["name"].names:
        if r.nameID in (1, 3, 4, 6, 16):
            r.string = "WenyiBrush".encode(r.getEncoding())
    with FILE.open("xb") as f:
        font.save(f)


def inscription():
    font = TTFont(FILE)
    glyphs = font.getGlyphSet()
    letters = []
    # Keep the small variation in footprint seen on the oblique stone. The
    # seal and dedication have no independently available reading.
    for c, (u, v, w, h) in zip(
        LABEL,
        [
            (0.624, -0.036, 0.325, 0.487),
            (0.230, 0.018, 0.308, 0.476),
            (-0.152, 0.034, 0.321, 0.419),
            (-0.545, 0.061, 0.351, 0.449),
        ],
        strict=True,
    ):
        pen = Contour(glyphs)
        glyphs[font.getBestCmap()[ord(c)]].draw(pen)
        shape = sh.Polygon()
        for p in pen.edges:
            shape = shape.symmetric_difference(p)
        x, y, a, b = shape.bounds
        shape = translate(shape, -(x + a) / 2, -(y + b) / 2)
        shape = translate(scale(shape, w / (a - x), h / (b - y), origin=(0, 0)), u, v)
        letters.append(shape.simplify(0.00058))
    return sh.set_precision(sh.union_all(letters), 0.00015)


def plaque(kit, site):
    x, y = site.cx, site.cy
    margin = 1.288
    face = 1.023
    end = x + 0.826
    start = site.stairs

    # Slope in the XZ plane. +u is geographic north, +v points up and west.
    def slope(b, g, back, front, side, colour, x0, x1, h0, h1):
        first = len(b.v)
        b.solid(g, back, front, side, colour)
        dx, dz = x0 - x1, h1 - h0
        length = hypot(dx, dz)
        for k in range(first, len(b.v)):
            u, v, n = b.v[k]
            b.v[k] = (
                (x0 + x1) * 0.5 + (-dx * v + dz * n) / length,
                y + u,
                (h0 + h1) * 0.5 + (dz * v + dx * n) / length,
            )

    with site.mesh(
        kit, LANDING, "藤廊寄梦 · 斜石座", bevel=0.0029, osm="n7979233390"
    ) as b:
        b.box(
            (start + end) * 0.5,
            y,
            -0.019,
            end - start - 0.049,
            2 * margin - 0.009,
            0.603,
            MORTAR,
        )
        for k in range(3):
            b.box(
                end - 0.028,
                y + (k - 1) * 2 * margin / 3,
                SLAB,
                0.054,
                2 * margin / 3 - 0.004,
                0.512,
                GRIT,
            )
        b.box(end - 0.068, y, 0.610, 0.15, 2 * margin, 0.042, GRIT)
        b.box(start + 0.062, y, 0.579, 0.124, 2 * margin, HIGH - 0.579, GRIT)
        for sign in (-1, 1):
            u, v = sorted([sign * (face + 0.004), sign * margin])
            length = hypot(end - start - 0.118, HIGH - 0.649)
            slope(
                b,
                sh.box(u, -length / 2, v, length / 2),
                -0.344,
                0.002,
                MORTAR,
                GRIT,
                end - 0.126,
                start + 0.008,
                0.649,
                HIGH,
            )
        length = hypot(end - start - 0.262, 0.166)
        slope(
            b,
            sh.box(-face, -length / 2, face, length / 2),
            -0.156,
            -0.011,
            GRIT,
            GRIT,
            end - 0.139,
            start + 0.123,
            0.629,
            0.795,
        )
        for sign in (-1, 1):
            b.box(
                (start + end) * 0.5,
                y + sign * (margin - 0.052),
                0.376,
                end - start - 0.09,
                0.098,
                0.252,
                GRIT,
            )
    with site.mesh(
        kit,
        LANDING,
        "藤廊寄梦 · 凹刻",
        reading=LABEL,
        order="right to left",
        font="WenyiBrush · OFL 1.1",
    ) as b:
        g = inscription()
        side = sh.box(-face, -length / 2, face, length / 2)
        assert side.contains(g)
        args = (end - 0.139, start + 0.123, 0.629, 0.795)
        slope(
            b, side.difference(g), -0.013, 0, MARK + "incision", MARK + "field", *args
        )
        slope(b, g, -0.013, -0.005, MARK + "incision", FILL, *args)


if __name__ == "__main__":
    if not FILE.exists():
        subset_font()
    print("OFL", FILE, sha256(FILE.read_bytes()).hexdigest(), len(inscription().geoms))
