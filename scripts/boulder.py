"""Roundel by the entrance. Shape from HDU 03, dimensions inferred in boulder_fit.
All offsets are local to the artwork. The hidden rear is a sculptural interpretation.
"""

import json
import os
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from identity import PROPS, SCHOOL, shapes
from scipy.interpolate import PchipInterpolator
from shapely import Polygon
from shapely.affinity import scale, translate

GROUP = "21 · 中心花坛 | Name stone"
Z = 0.276
# Normalized silhouette from left to right. Vertical coordinate down from the crest.
TOP = [
    (0, 142),
    (9, 128),
    (21, 118),
    (47, 104),
    (91, 99),
    (110, 98),
    (139, 79),
    (175, 38),
    (202, 22),
    (244, 15),
    (307, 18),
    (353, 26),
    (388, 12),
    (425, 8),
    (481, 6),
    (566, 12),
    (632, 11),
    (728, 10),
    (817, 4),
    (901, 2),
    (962, 3),
    (981, 11),
    (993, 28),
    (1000, 51),
]
BOTTOM = [
    (0, 151),
    (11, 173),
    (37, 208),
    (75, 237),
    (123, 267),
    (217, 274),
    (576, 269),
    (810, 271),
    (897, 262),
    (941, 195),
    (973, 142),
    (992, 95),
    (1000, 71),
]
UP = PchipInterpolator(*zip(*TOP))
LOW = PchipInterpolator(*zip(*BOTTOM))


@lru_cache(maxsize=1)
def dimensions():
    s = json.loads(Path("data/metadata/stone.json").read_text())
    return s["centre_x_m"], s["face_y_m"], s["width_m"], s["height_m"]


def front(x, z):
    # World X,Z -> Y at the face of the stone. The centre has a shallow dressed band.
    cx, cy, w, h = dimensions()
    sx = (x - cx) / w + 0.5
    f = min(1, max(0, sx))
    ridge = 0.048 * sin(0.93 * x + 0.86 * z) + 0.022 * cos(3.36 * x - 0.67 * z) + 0.022 * (z - 1.36)
    edge = min(f - 0.19, 0.857 - f, (z - 0.53) * 0.32, (2.056 - z) * 0.32)
    amount = min(1, max(0, 0.032 - edge) * 8.7)
    relief = (
        0.057 * sin(3.67 * x + 1.73 * z)
        + 0.036 * cos(5.09 * x - 3.7 * z)
        + 0.042 * sin(8.02 * x + 5.16 * z)
    )
    detail = (
        0.017 * sin(11 * x + 8.5 * z)
        + 0.009 * cos(17.34 * x - z * 16.84)
        + 0.005 * sin(43.1 * x + 16 * z)
    )
    return cy + ridge + amount * (0.172 + relief + detail) + amount**3 * (0.099 + 0.14 * sin(2.3 * x))


def block(b):
    cx, cy, width, height = dimensions()
    nx, nz = 206, 60
    # Rounded front and back joined by four intermediate rings around the perimeter.
    grids = []
    for rear in [False, True]:
        grid = np.empty((nx + 1, nz + 1), dtype=np.int32)
        for i in range(nx + 1):
            f = i / nx
            upper = Z + height * (1 - UP(1000 * f) / 258)
            lower = Z + height * (1 - LOW(1000 * f) / 258)
            for j in range(nz + 1):
                u = j / nz
                x = cx + width * (f - 0.5)
                z = lower + (upper - lower) * u
                e = max(0, 1 - 12 * min(f, 1 - f, u * 0.33, (1 - u) * 0.33))
                # Stony silhouette and shoulder chips. Do not alter the fitted lettering belt.
                zz = z + e * 0.014 * (sin(26 * x) + 0.73 * sin(19 * x + 2 * z) + 0.32 * cos(43 * x))
                d = front(x, zz)
                if rear:
                    d = (
                        cy
                        + 1.45
                        + 0.206 * cos(1.81 * x - z)
                        + 0.139 * sin(3.92 * x + 1.21 * z)
                        + 0.035 * cos(8.6 * x + 7.2 * z)
                        - 0.235 * e
                    )
                    x = cx + 0.939 * (x - cx) + 0.051 * sin(3 * z)
                    zz = Z + 0.89 * (zz - Z) + 0.026 * sin(4 * x)
                grid[i, j] = len(b.v)
                b.v.append((x, d, zz))
                if i * j:
                    a, c = grid[i - 1, j - 1], grid[i, j - 1]
                    m, n = grid[i, j], grid[i - 1, j]
                    faces = ([a, c, m], [a, m, n]) if (i + j) % 2 else ([a, c, n], [c, m, n])
                    for face in faces:
                        b.face(face[::-1] if rear else face, "veinrock")
        grids.append(np.r_[grid[:-1, 0], grid[-1, :-1], grid[:0:-1, -1], grid[0, :0:-1]])
    front_ring, back_ring = grids
    older = front_ring
    for u in (0.08, 0.24, 0.46, 0.72, 0.9, 1):
        ring = []
        for i, (j, k) in enumerate(zip(front_ring, back_ring)):
            if u == 1:
                ring.append(k)
                continue
            x, y, z = np.add(np.multiply(b.v[j], 1 - u), np.multiply(b.v[k], u))
            t = sin(u * pi) ** 0.57
            x += t * (x - cx) * (0.039 + 0.008 * sin(3.42 * z + x))
            z += t * ((z - 1.25) * 0.071 + 0.032 * cos(x * 6.29 + y * 2.27))
            ring.append(len(b.v))
            b.v.append((x, y, z))
        for i, j in enumerate(ring):
            b.face([older[i - 1], ring[i - 1], j, older[i]], "veinrock")
        older = ring
    # Make sure the sculpt is one closed body.
    edges = {}
    for start, end in zip(b.off, b.off[1:] + [len(b.i)]):
        f = b.i[start:end]
        for a, c in zip(f, f[1:] + f[:1]):
            key = tuple(sorted((a, c)))
            n, total = edges.get(key, (0, 0))
            edges[key] = (n + 1, total + (1 if a < c else -1))
    assert set(edges.values()) == {(2, 0)}


class Roman(BasePen):
    """Flatten the small capitals in the same OFL font used for wall plaques."""

    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.outline = Polygon()

    def _moveTo(self, p):
        self.loop = [np.asarray(p, float)]

    def _lineTo(self, p):
        self.loop.append(np.asarray(p, float))

    def _curveToOne(self, p1, p2, p3):
        p0 = self.loop[-1]
        for t in np.linspace(0.125, 1, 8):
            self.loop.append(
                (1 - t) ** 3 * p0
                + 3 * t * (1 - t) ** 2 * np.array(p1)
                + 3 * t * t * (1 - t) * np.array(p2)
                + t**3 * np.array(p3)
            )

    def _closePath(self):
        self.outline = self.outline.symmetric_difference(Polygon(self.loop).buffer(0))


def footprint(glyph, px, py, w, h):
    """Fitted vector outlines in the vertical X,Z plane, shared by both editions."""
    cx, cy, width, height = dimensions()
    a, c, d, e = glyph.bounds
    target = scale(
        translate(glyph, -(a + d) / 2, -(c + e) / 2),
        w * 0.001 * width / (d - a),
        h * height / 258 / (e - c),
        origin=(0, 0),
    )
    x = cx + width * (px * 0.001 - 0.5)
    z = Z + height * (1 - py / 258)
    return translate(target, x, z)


def artwork():
    yield "圆形印记", PROPS, [footprint(shapes()["emblem"], 267, 103, 76, 76)]
    for name, (x, y, w, h) in zip(
        SCHOOL,
        [
            (368, 104, 64, 66),
            (442, 98, 65, 39),
            (514, 103, 53, 62),
            (572, 106, 43, 42),
            (629, 107, 63, 55),
            (694, 104, 45, 48),
            (748, 97, 44, 41),
            (806, 85, 54, 77),
        ],
        strict=True,
    ):
        props = dict(**PROPS, letter=name, reference="HDU 03")
        yield name, props, [footprint(shapes()[name], x, y, w, h)]
    face = os.getenv("HDU_SANS_FONT", "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc")
    roman = []
    with TTFont(face, fontNumber=int(os.getenv("HDU_FONT_INDEX", "2"))) as font:
        glyphs = font.getGlyphSet()
        cmap = font.getBestCmap()
        for word, x0, x1, yy in [
            ("HANGZHOU", 343, 497, 158),
            ("DIANZI", 520, 620, 159),
            ("UNIVERSITY", 647, 829, 152),
        ]:
            widths = {"I": 0.339, "T": 0.868, "A": 1.06, "U": 1.021, "G": 1.043, "O": 1.064, "Z": 0.944}
            gap = 0.22
            inc = (x1 - x0) / (sum(widths.get(c, 1) for c in word) + gap * (len(word) - 1))
            for k, c in enumerate(word):
                pen = Roman(glyphs)
                glyphs[cmap[ord(c)]].draw(pen)
                w = inc * widths.get(c, 1)
                roman.append(footprint(pen.outline, x0 + w / 2, yy - 1.42 * sin(1.13 * k), w, 16))
                x0 += w + gap * inc
    props = {"font_basis": "Noto Sans CJK Bold, width fitted to the photo"}
    yield "HANGZHOU DIANZI UNIVERSITY", props, roman


def inscription(kit):
    """Raised enamel used by the historical editions through 68."""
    for name, props, outlines in artwork():
        with kit.mesh(GROUP, "校名石 · " + name, **props) as b:
            for target in outlines:
                idx = len(b.v)
                ink = "inkedge" if name == "圆形印记" else "stoneink"
                b.solid(target, -0.009, 0.009, "inkedge", ink)
                for i in range(idx, len(b.v)):
                    a, c, d = b.v[i]
                    b.v[i] = (a, front(a, c) - d, c)
