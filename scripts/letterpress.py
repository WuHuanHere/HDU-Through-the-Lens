"""Mesh lettering cut from OFL fonts. Captions are stored as shapes, not executable text.
Apply in local wall space. Do not confuse lettering inferred from a frame with an
identified typeface or any of the university's own vector originals.
"""

import hashlib
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely as sg
from fontTools import subset
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from inscriptions import tablet
from shapely.affinity import scale, skew, translate

FACE = Path("assets/props/XiashaBrush.ttf")
OFFICE = "谨慎驾驶确保安全"
CAPTION = "梅花·江南"
BOLD = Path(os.getenv("HDU_SANS_FONT", "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc"))


def reissue():
    original = Path("references/lettering/MaShanZheng-Regular.ttf")
    assert (
        hashlib.sha256(original.read_bytes()).hexdigest()
        == "6d2546bb189c732a8ca29af9e22457b152387d158aa459e4ac2ce1e51788b7fb"
    )
    tt = TTFont(original, recalcTimestamp=False)
    select = subset.Subsetter()
    select.populate(text=OFFICE + " ")
    select.subset(tt)
    assert all(ord(c) in tt.getBestCmap() for c in OFFICE)
    for record in tt["name"].names:
        if record.nameID in (1, 3, 4, 6, 16):
            record.string = "XiashaBrush".encode(record.getEncoding())
    tt.save(FACE)
    print(FACE, hashlib.sha256(FACE.read_bytes()).hexdigest())


class Contour(BasePen):
    def __init__(self, gs):
        super().__init__(gs)
        self.edges = []
        self.points = []

    def _moveTo(self, pt):
        self.points = [pt]

    def _lineTo(self, pt):
        self.points.append(pt)

    def subdivide(self, *args):
        coords = np.array((self.points[-1], *args), float)
        n = max(3, min(18, round(np.linalg.norm(np.diff(coords, axis=0), axis=1).sum() / 24)))
        t = np.arange(1, n + 1, dtype=float)[:, None, None] / n
        q = coords[None, :, :]
        while q.shape[1] > 1:
            q = q[:, 1:] * t + q[:, :-1] * (1 - t)
        self.points.extend(map(tuple, q[:, 0]))

    def _curveToOne(self, a, b, c):
        self.subdivide(a, b, c)

    def _qCurveToOne(self, a, b):
        self.subdivide(a, b)

    def _closePath(self):
        if len(self.points) > 2:
            p = sg.Polygon(self.points)
            if not p.is_valid:
                p = p.buffer(0)
            if p.area:
                self.edges.append(p)
        self.points = []

    _endPath = _closePath


@lru_cache(maxsize=2)
def load(brush):
    if brush:
        return TTFont(FACE)
    return TTFont(BOLD, fontNumber=int(os.getenv("HDU_FONT_INDEX", "2")))


@lru_cache(maxsize=200)
def profile(c, brush=False):
    tt = load(brush)
    gs = tt.getGlyphSet()
    pen = Contour(gs)
    gs[tt.getBestCmap()[ord(c)]].draw(pen)
    # All counters alternate with their parents in the non-overlapping OFL outlines.
    shape = sg.Polygon()
    for q in pen.edges:
        shape = shape.symmetric_difference(q)
    p = sg.set_precision(shape, 0.025)
    x, y, a, b = p.bounds
    assert p.is_valid and not p.is_empty and a > x and b > y
    return scale(
        translate(p, -(x + a) / 2, -(y + b) / 2), 1 / (a - x), 1 / (b - y), origin=(0, 0)
    ).simplify(0.00055)


def emit(
    b,
    c,
    pos,
    w,
    h,
    material,
    angle=0,
    brush=False,
    slant=0,
    side=None,
    back=0.003,
    depth=0.024,
    pins=False,
):
    prof = scale(profile(c, brush), w, h, origin=(0, 0))
    if slant:
        prof = skew(prof, xs=slant, origin=(0, 0))
    tablet(b, prof, pos, angle, back, back + depth, material, side or material, pins)


def label(b, text, centre, target, width, colour="shutter", angle=0, aspect=1.0):
    x, y, z = centre
    for j, c in enumerate(text):
        t = width * (j - (len(text) - 1) * 0.5)
        if c.strip():
            emit(
                b,
                c,
                (x + t * np.cos(angle), y + t * np.sin(angle), z),
                target * aspect,
                target,
                colour,
                angle,
                depth=0.011,
            )


if __name__ == "__main__":
    reissue()
    for c in OFFICE + CAPTION + "信远楼8":
        p = profile(c, c in OFFICE)
        print(c, sg.get_num_coordinates(p), round(p.area, 3))
