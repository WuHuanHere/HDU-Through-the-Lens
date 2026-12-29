"""The two southern Wenyi dining halls.
Use the measured spans within the unshifted mapped envelopes. Kitchen service
runs, rear doors, and unobserved north and east walls are approximations.
"""

from contextlib import contextmanager
from math import atan2, cos, dist, pi, sin
from random import Random

import numpy as np
from academic_parts import (
    DARK,
    FRAME,
    RED,
    WHITE,
    cornice,
    gutter,
    ladder,
    vent,
    window,
)
from inscriptions import tablet
from letterpress import CAPTION, profile
from shapely import box
from shapely.affinity import scale

EAST = "w512991381"
WEST = "w512991392"
NORTH = "w512991375"
GROUP = "31a · 文一苑 | 餐厅"
WALL = "buffcoat"
MAIN = 14.181
BROW = 16.102
EAVE = 15.967
# The left two-storey stair enclosure is ahead of the main hall and beyond
# the rectangular map envelope. The third floor here is on the balcony line.
XP = (10.07, 19.21, 43.864, 52.987)
FACE = 0.892
SIGN = (28.363, 31.164, 33.099, 35.119, 37.99)
CENTRE = 13.134
HEM = 11.697
GLAZING = "slatesash"


def annotate(f, t):
    if f.uid == EAST:
        t.update(
            height_m=BROW,
            storeys=3,
            height_basis="0203 / three courses, service roof above main eaves. Height to top of near red riser.",
            reference="HDU international dining guide B1 / 0203 14 159 231 304 376",
            status="B1 楼。大字近似重排，原有楼名用地图字段，屋顶设备、东侧和后勤面按可见分区推断。",
        )
    if f.uid == WEST:
        t.update(
            height_m=EAVE,
            storeys=3,
            height_basis="0203 / three levels, height to white cornice. Two rooftop boxes higher.",
            reference="HDU international dining guide B17 / 0203 376 449 521 667",
            status="B17 楼。南向宽度相符，局部重建偏西约 7 米，沿用地图位置。按校方资料记楼层用途。背面推断。",
        )
    if f.uid == NORTH:
        t.update(
            reference="HDU international dining guide B9 / OSM",
            status="B9 楼。缺少足够实拍细节，层高仍用类型估计。",
        )


def aprons(buildings):
    for f, t in buildings:
        if f.uid in (EAST, WEST):
            # A continuous landing between the colonnades and the mapped lanes.
            g = f.g
            x, y, a, b = g.bounds
            if f.uid == EAST:
                yield box(x - 7.89, y - 6.32, a + 4.18, y + 5.31)
                yield box(x - 7.61, y + 4.51, x + 1.38, b + 1.553)
                yield box(a - 2.32, y - 0.4, a + 8.31, y + 23.196)
            else:
                yield box(x - 4.12, y - 3.38, x + 6.41, b + 0.68)
                yield box(a - 3.11, y - 2.01, a + 8.72, b + 3.341)
                yield box(x + 1.42, b - 0.43, a + 2.04, b + 8.293)


class Hall:
    def __init__(self, kit, f, t):
        self.kit, self.f, self.t = kit, f, t
        self.west = f.uid == WEST
        self.tag = "B17" if self.west else "B1"
        self.r = Random(12578 if self.west else 12581)
        a = np.asarray(f.g.minimum_rotated_rectangle.exterior.coords)[:4]
        p, q = sorted(sorted(a, key=lambda v: v[1])[:2], key=lambda v: v[0])
        self.theta = atan2(q[1] - p[1], q[0] - p[0])
        self.p = p
        self.w = dist(q, p)
        self.l = f.g.minimum_rotated_rectangle.area / self.w
        assert abs(self.w - (55.78 if self.west else 58.69)) < 0.21 and abs(self.theta) < 0.01

    @contextmanager
    def part(self, name, primary=False, **tags):
        values = (
            self.t
            if primary
            else dict(host=self.f.uid, basis="0203 / detail inferred from visible arrangement")
        )
        with self.kit.mesh(GROUP, self.tag + " · " + name, hall=self.tag, **values, **tags) as b:
            yield b
            if b.v:
                v = np.asarray(b.v, float)
                c, s = cos(self.theta), sin(self.theta)
                v[:, :2] = v[:, :2] @ np.array([[c, s], [-s, c]]) + self.p
                b.v = v


def block(b, x0, x1, y0, y1, z0, z1, m):
    assert min(x1 - x0, y1 - y0, z1 - z0) > 0
    b.box(0.5 * (x0 + x1), 0.5 * (y0 + y1), z0, x1 - x0, y1 - y0, z1 - z0, m)


def glazing(s, start, end, low, high, cols, rows, r, glass=GLAZING, transom=False, doors=()):
    # Paired curtain wall / narrower transom band. The enamel returns go past the glass.
    step = (end - start) / cols
    dz = (high - low) / rows
    for i in range(cols):
        x = start + step * (i + 0.5)
        for j in range(rows):
            z = low + j * dz
            if i in doors and j == 0:
                window(
                    s,
                    x,
                    z,
                    step,
                    dz,
                    2,
                    r,
                    head=0.46,
                    frame="alloy",
                    glass="clearview",
                    out=0.138,
                    door=True,
                    fold=False,
                )
                continue
            g = (
                glass
                if r.random() > 0.23
                else r.choice(["slatesash", "clearview", "greyglass", "blinds"])
            )
            s.box(x, 0.084, z, step + 0.003, 0.042, dz + 0.002, g)
            if transom:
                s.box(x, 0.149, z + dz * 0.79, step, 0.092, 0.044, "alloy")
    for j in range(rows + 1):
        s.box(
            (start + end) * 0.5, 0.173, low + j * dz - 0.044, end - start + 0.111, 0.128, 0.089, FRAME
        )
    for i in range(cols + 1):
        s.box(
            start + i * step,
            0.186,
            low - 0.033,
            0.112 if i % 4 == 0 else 0.075,
            0.138,
            high - low + 0.072,
            FRAME,
        )
    for x in (start - 0.14, end + 0.14):
        s.box(x, 0.093, low - 0.113, 0.184, 0.364, high - low + 0.231, WHITE)


def door_bank(s, c, z, n, w, h, r):
    for i in range(n):
        x = c + (i - (n - 1) * 0.5) * w
        window(s, x, z, w, h, 2, r, out=0.117, door=True, glass="slatesash", fold=False)
        s.box(x, 0.188, z + 1.423, w - 0.111, 0.02, 0.056, "porcelain")
        s.box(x, 0.202, z + 1.352, w - 0.111, 0.021, 0.036, "hdublue")
    s.box(c, 0.19, z - 0.068, n * w + 0.332, 0.758, 0.084, "greycourse")
    s.box(c, 0.39, z - 0.087, n * w + 0.616, 0.88, 0.032, "steps")
    for i in (-1, 1):
        s.box(c + i * (w * n / 2 + 0.148), 0.127, z, 0.234, 0.461, h + 0.071, "alloy")


def flue(s, x, z0, z1, lead, r=0, span=1.116):
    # Square folded duct with a segmented elbow and independent creased seam flanges.
    d = span * 0.84
    out = 0.313 + 0.5 * d
    s.box(x, out, z0, span, d, z1 - z0, "tinPaint" if r % 2 else "aluminium")
    for z in np.arange(z0 + 0.3, z1, 0.913):
        s.box(x, out, z, span + 0.088, d + 0.091, 0.044, "alloy")
    for z in np.arange(z0 + 0.81, z1, 2.487):
        for sign in (-1, 1):
            s.box(x + sign * (span * 0.5 + 0.031), out - 0.13, z, 0.05, d + 0.373, 0.089, "zinc")
    route = [(out, z1 - 0.084)]
    radius = out + 0.48
    for i in range(1, 7):
        a = pi * 0.5 * i / 6
        route.append((out - radius * (1 - cos(a)), z1 - 0.084 + radius * sin(a)))
    route.append((-lead, route[-1][1]))
    # Loft cross-sections in the plane normal to the turn.
    prev = None
    for j, (u, z) in enumerate(route):
        angle = min(6, j) * pi / 12
        pts = [
            (
                *s.point(x + 0.5 * span * sx, u + 0.5 * d * sy * cos(angle)),
                z + 0.5 * d * sy * sin(angle),
            )
            for sx, sy in [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        ]
        if prev is not None:
            for i in range(4):
                k = (i + 1) % 4
                b = s.b
                b.poly([prev[i], prev[k], pts[k], pts[i]], "alloy" if j % 3 else "tinPaint")
            s.b.rod(pts[0], pts[1], 0.029, "silver", 6)
        prev = pts
    s.box(x, -lead, z - 0.5 * d - 0.144, span + 0.21, 1.121, d + 0.341, "zinc")
    for t in np.arange(0.83, lead, 0.953):
        s.box(x, -t, z - 0.5 * d - 0.041, span + 0.101, 0.057, d + 0.086, "alloy")
    for t in np.arange(1.63, lead, 1.719):
        s.box(x, -t, z1 - 0.37, span + 0.183, 0.181, max(0.1, z - 0.5 * d - z1 + 0.371), "steel")


def rear_service(s, h, coat, r):
    L = s.length
    n = max(4, round(L / 5.01))
    pitch = L / n
    s.box(0.5 * L, 0.071, 0.142, L, 0.212, 0.629, "greycourse")
    for j in range(n):
        x = (j + 0.5) * pitch
        for i, (z, height) in enumerate([(1.35, 2.112), (5.668, 2.218), (10.382, 2.392)]):
            if i == 0 and j in [1, n - 2]:
                door_bank(s, x, 0.169, 2, 1.687, 3.271, r)
                s.box(x, 1.157, 3.631, pitch - 0.13, 2.38, 0.217, "alloy")
                for a in (-1, 1):
                    s.b.rod(
                        (*s.point(x + 1.535 * a, 2.08), 3.784),
                        (*s.point(x + 1.535 * a, 0.02), 4.331),
                        0.027,
                        "steel",
                        6,
                    )
            else:
                window(s, x, z, pitch - 1.213, height, 4, r, head=0.637)
        if j in (0, n - 3):
            gutter(s, x + 0.5 * pitch - 0.19, h - 0.29)
    for z in [4.364, 9.168, h - 0.64]:
        s.box(L * 0.5, 0.101, z, L + 0.041, 0.287, 0.377, coat)
        s.box(L * 0.5, 0.132, z + 0.364, L + 0.084, 0.422, 0.092, "porcelain")


def stairbox(b, x, y, w, d, z, h, r, coat):
    b.box(x + w * 0.5, y + d * 0.5, z, w, d, h, coat)
    cornice(b, box(x, y, x + w, y + d), z + h, 0.214, 0.233)
    s = b.frame((x, y), (x + w, y))
    door_bank(s, w * 0.742, z + 0.045, 1, 1.403, 2.512, r)
    s.box(w * 0.742, 0.326, z + 2.677, 1.792, 0.853, 0.104, "steel")
    window(s, w * 0.301, z + 0.582, w * 0.272, 1.794, 3, r)
    end = b.frame((x + w, y), (x + w, y + d))
    window(end, d * 0.51, z + 0.718, d * 0.5, 1.634, 2, r)
    for i in range(5):
        end.box(d * 0.51, 0.235, z + 0.961 + 0.231 * i, d * 0.52, 0.234, 0.082, "dirtyWhite")
    ladder(b.frame((x + w, y + d), (x, y + d)), w * 0.712, z, h + 0.45)


def collectors(b, x, y, z, n):
    # Inclined cobalt collectors within frames. No claim on the fluid or power connection.
    for i in range(n):
        u = x + i * 1.888
        f = len(b.v)
        b.box(0, 0, 0, 1.843, 2.231, 0.062, "alloy")
        b.box(0, 0, 0.061, 1.772, 2.153, 0.015, "solarBlue")
        for j in range(13):
            b.box(-0.831 + 0.1385 * j, 0, 0.075, 0.012, 2.13, 0.012, "cabBlue")
        for j in range(3):
            b.box(0, -1.083 + j * 1.083, 0.074, 1.853, 0.014, 0.014, "silver")
        c, s = cos(0.598), sin(0.598)
        for k in range(f, len(b.v)):
            xx, yy, zz = b.v[k]
            b.v[k] = (u + xx, y + yy * c - zz * s, z + 0.824 + zz * c + yy * s)
        for a in [-0.731, 0.731]:
            b.box(u + a, y, z, 0.064, 2.212, 0.095, "alloy")
            for d in (-1, 1):
                b.box(u + a, y + d * 0.812, z + 0.028, 0.04, 0.044, 0.815 + d * 0.555, "silver")
            b.rod((u + a, y - 0.856, z + 0.031), (u + a, y + 0.819, z + 1.225), 0.043, "zinc", 6)
    b.rod(
        (x - 0.916, y + 0.873, z + 1.39),
        (x + (n - 1) * 1.888 + 0.915, y + 0.873, z + 1.39),
        0.137,
        "steel",
        10,
    )


def south_east(h):
    w, l, r = h.w, h.l, h.r
    a, b0, c, d = XP
    deck = 14.421
    with h.part("梅花餐厅与教工餐厅", True) as b:
        # Recessed ground floor along the whole of the southwest lobby.
        block(b, 0.13, w - 0.11, 4.893, l - 0.08, -0.166, deck, RED)
        # Continue the finish out past the mapped threshold. The old slab
        # stopped short of the sidewalk clipped at the building footprint.
        if h.kit.info["edition"] >= 34:
            block(b, -0.047, w + 0.048, -0.097, 5.129, -0.103, 0.141, "forestone")
        else:
            block(b, 0.12, w - 0.12, 0.1, 5.1, -0.103, 0.141, "forestone")
        cornice(b, box(0.106, 4.91, w - 0.109, l - 0.07), deck, 0.35, 0.464, WHITE, "porcelain")
        # The centre of the south elevation is set back between two higher bays.
        block(b, b0 - 0.025, c + 0.024, FACE, 5.027, 0.116, MAIN - 0.816, WHITE)
        block(
            b,
            b0 - 0.013,
            c + 0.012,
            FACE - 0.211,
            5.083 if h.kit.info.get("edition", 0) < 33 else FACE + 0.041,
            MAIN - 1.216,
            MAIN - 0.077,
            WHITE,
        )
        for j in range(15):
            b.box(b0 + (c - b0) * (j + 0.5) / 15, FACE - 0.213, MAIN - 1.028, 0.012, 0.015, 0.85, "ash")
        cornice(
            b, box(b0 + 0.02, FACE - 0.189, c - 0.02, 5.46), MAIN - 0.812, 0.231, 0.71, WHITE, FRAME
        )
        s = b.frame((0, FACE), (w, FACE))
        cuts = np.linspace(b0 + 0.084, c - 0.084, 4)
        for j, (p, q) in enumerate(zip(cuts, cuts[1:])):
            x = (p + q) * 0.5
            m = q - p - 0.624
            window(s, x, 12.522, m, 0.692, 6, r, out=0.117, head=0, glass="shutter", fold=False)
            glazing(s, p + 0.336, q - 0.336, 9.153, 12.267, 5, 4, r)
            glazing(s, p + 0.336, q - 0.336, 4.626, 8.104, 5, 4, r)
            window(s, x, 8.168, m, 0.51, 6, r, out=0.117, head=0, glass="shutter", fold=False)
            if j == 1:
                door_bank(s, x, 0.176, 4, 1.633, 3.325, r)
                s.box(x, 1.105, 3.784, m + 0.784, 2.418, 0.223, "alloy")
                for i in range(5):
                    xx = x - 3.42 + 1.71 * i
                    s.box(xx, 1.112, 3.72, 0.078, 2.416, 0.083, "zinc")
                    b.rod((*s.point(xx, 2.232), 3.93), (*s.point(xx, 0.12), 4.439), 0.023, "silver", 6)
            else:
                glazing(s, p + 0.336, q - 0.336, 0.61, 3.883, 6, 3, r)
        for xx in cuts:
            s.box(xx, 0.126, 0.213, 0.526, 0.533, 13.24, WHITE)
            s.box(xx, 0.173, 0.146, 0.662, 0.684, 0.457, "greycourse")
        for zz in [4.029, 8.742, 12.266]:
            s.box(0.5 * (b0 + c), 0.138, zz, c - b0, 0.371, 0.209, WHITE)
        # White portal at the far left is raised, leaving the 4.3 m loggia free below.
        for x0, x1 in [(0.328, a - 0.789), (d + 0.789, w - 0.289)]:
            xx = (x1 + x0) / 2
            block(b, x0, x1, 0.218, 4.946, 4.341, 9.847, WHITE)
            cornice(b, box(x0 + 0.01, 0.221, x1 - 0.01, 4.978), 9.846, 0.279, 0.24, WHITE, FRAME)
            outer = b.frame((x0, 0.21), (x1, 0.21))
            window(
                outer,
                outer.length * 0.5,
                6.526,
                outer.length - 0.917,
                2.67,
                8,
                r,
                head=0.582,
                glass="clearview",
            )
            outer.box(outer.length * 0.5, 0.213, 8.61, outer.length - 0.638, 0.224, 0.333, WHITE)
            outer.box(outer.length * 0.5, 0.093, 4.177, outer.length, 0.281, 0.207, "railgrey")
            outer.box(outer.length * 0.5, 0.176, 4.042, outer.length, 0.186, 0.142, FRAME)
            face = b.frame((x0, 4.842), (x1, 4.842))
            door_bank(face, face.length * 0.5, 0.185, 3, min(1.68, face.length * 0.25), 3.377, r)
            pier = x0 + 0.29 if x0 < a else x1 - 0.29
            b.box(pier, 0.689, 0.119, 0.578, 0.889, 4.237, WHITE)
            b.box(pier, 0.689, 0.119, 0.643, 0.942, 0.238, "darkpave")
            for t in [0.86, 2.64, 4.18]:
                b.box(xx, t, 4.312, 1.316, 0.135, 0.053, "enamel")
        for side in [
            b.frame((0.319, 4.733), (0.319, 0.349)),
            b.frame((w - 0.279, 0.349), (w - 0.279, 4.733)),
        ]:
            window(
                side,
                side.length * 0.5,
                6.54,
                side.length - 0.44,
                2.642,
                5,
                r,
                head=0.539,
                glass="clearview",
            )
        # Clerestory on the set-back plane.
        for x0, x1 in [(0.121, a), (d, w - 0.125)]:
            s = b.frame((x0, 4.732), (x1, 4.732))
            block(b, x0, x1, 4.732, 5.436, 9.751, 14.364, RED)
            window(
                s, s.length * 0.5, 10.791, s.length - 0.85, 2.611, 7, r, head=1.071, glass="clearview"
            )
            s.box(0.5 * s.length, 0.101, 13.873, s.length, 0.374, 0.536, WHITE)
            s.box(0.5 * s.length, 0.148, 14.402, s.length + 0.157, 0.445, 0.087, FRAME)
        # Two brick piers, twin grids of white inlays, and two glazed stair towers.
        for x0, x1 in [(a, b0), (c, d)]:
            block(b, x0, x1, -0.315, 7.19, 0.13, BROW - 0.3, RED)
            cornice(b, box(x0, -0.316, x1, 7.194), BROW - 0.307, 0.256, 0.203, WHITE, FRAME)
            xx = (x0 + x1) * 0.5 + (1.206 if x0 == a else -1.206)
            for i in (-1, 1):
                for j in range(4):
                    x = xx + 0.811 * (j - 1.5)
                    b.box(x, -0.386, 13.918 + i * 0.396, 0.413, 0.187, 0.414, FRAME)
                    b.box(x, -0.463, 13.971 + i * 0.396, 0.306, 0.045, 0.307, "enamel")
            s = b.frame((x0, 6.695), (x0, -0.32)) if x0 == a else b.frame((x1, -0.32), (x1, 6.695))
            pos = s.length - 1.135 if x0 == a else 1.135
            s.box(pos, 0.19, 13.97, 0.137, 0.447, 4.454, FRAME)
            for j in range(3):
                s.box(pos, 0.32, 14.277 + 0.473 * j, 1.43 + 0.17 * j, 0.346, 0.169, FRAME)
            x0 += -0.753 if x0 == a else 2.329
            x1 += -2.329 if x1 == b0 else 0.753
            block(b, x0, x1, -2.958, -0.222, 0.16, HEM - 0.332, "shutter")
            cornice(b, box(x0, -2.956, x1, -0.262), HEM - 0.35, 0.237, 0.245, WHITE, FRAME)
            for p, q, n in [
                ((x0, -0.311), (x0, -2.96), 2),
                ((x0, -2.961), (x1, -2.961), 4),
                ((x1, -2.96), (x1, -0.311), 2),
            ]:
                s = b.frame(p, q)
                glazing(s, 0.087, s.length - 0.087, 0.365, 11.186, n, 13, r, "greyglass")
                s.box(0.5 * s.length, 0.124, 0.161, s.length, 0.298, 0.242, "greycourse")
        # Deep side glazing and shadow lines behind the exhaust runs.
        for side in [
            b.frame((0.125, l - 0.081), (0.125, 4.893)),
            b.frame((w - 0.105, 4.893), (w - 0.105, l - 0.08)),
        ]:
            length = side.length
            side.box(0.5 * length, 0.125, 13.834, length, 0.41, 0.584, WHITE)
            side.box(0.5 * length, 0.301, 14.257, length, 0.207, 0.101, "porcelain")
            for j in range(6):
                lo = length * j / 6 + 0.306
                hi = length * (j + 1) / 6 - 0.297
                glazing(side, lo, hi, 0.708, 8.305, 5, 7, r)
                window(side, (lo + hi) * 0.5, 10.67, hi - lo, 2.611, 6, r, head=0.551)
                side.box(lo - 0.308, 0.079, 0.151, 0.449, 0.356, 13.924, RED)
                side.box(lo - 0.308, 0.108, 0.153, 0.492, 0.44, 0.51, "greycourse")
            side.box(0.5 * length, 0.143, 8.391, length, 0.34, 0.478, WHITE)
            side.box(0.5 * length, 0.321, 8.713, length, 0.37, 0.17, "porcelain")
            gutter(side, 0.65, 14.44)
        rear = b.frame((w - 0.105, l - 0.067), (0.117, l - 0.067))
        rear_service(rear, deck, RED, r)
    with h.part("厨房外排管及天台机组") as b:
        s = b.frame((0.124, l - 0.079), (0.124, 4.891))
        for j, (y, z) in enumerate([(9.553, 7.189), (22.841, 2.813), (42.265, 5.97)]):
            flue(s, l - y, z, 14.813, 5.32 + j, j, 1.12 if j else 0.96)
            vent(b, 6.617 + j, y, deck + 0.014, 1.838, 1.018, 1.721)
        for j in range(7):
            for i in (0, 1):
                vent(
                    b,
                    14.117 + j * 4.696,
                    35.814 + i * 2.625,
                    deck + 0.021,
                    1.421,
                    1.132,
                    1.195 + i * 0.231,
                )
            b.box(14.117 + j * 4.696, 36.986, deck + 0.148, 0.411, 2.321, 0.315, "tinPaint")
        for j in range(5):
            vent(b, 11.273, 12.671 + j * 1.345, deck + 0.023, 1.143, 0.867, 1.229)
        for j in range(9):
            vent(b, w - 2.787, 9.65 + j * 2.211, deck + 0.022, 1.221, 0.995, 1.451)
        for j in range(3):
            collectors(b, 20.198, 7.884 + j * 3.738, deck + 0.017, 12)
        for xx in [11.08, 44.384]:
            for i in range(3):
                vent(b, xx + 1.365 * i, 1.883, BROW - 0.286, 1.082, 0.97, 0.989)
        for yy in [19.173, 32.306]:
            b.box(0.5 * w, yy, deck + 0.261, w - 6.447, 0.251, 0.212, "alloy")
            for xx in np.arange(3.912, w - 2.915, 3.24):
                b.box(xx, yy, deck, 0.206, 0.519, 0.282, "zinc")
        for xx in (1.249, w - 15.419):
            stairbox(b, xx, l - 7.276, 11.973, 5.664, deck + 0.014, 4.515, r, RED)
            for t in range(2):
                b.box(xx + 2.249 + t * 1.292, l - 3.61, deck + 4.536, 1.014, 1.151, 2.025, "dirtyWhite")
                b.box(xx + 2.249 + t * 1.292, l - 3.61, deck + 6.555, 1.118, 1.252, 0.137, FRAME)
    # Traces of original characters in 0203. No reproduction of the operator's logo.
    for k, (glyph, x) in enumerate(zip(CAPTION, SIGN)):
        with h.part("梅花餐厅 · " + glyph, inscription=glyph, sequence=k) as b:
            size = 0.276 if glyph == "·" else 1.263
            form = scale(profile(glyph), size * 0.941, size, origin=(0, 0))
            p = (x, FACE - 0.294, CENTRE)
            tablet(b, form.buffer(0.037, quad_segs=2), p, 0, 0.091, 0.223, "alloy", "zinc", True)
            tablet(b, form, p, 0, 0.22, 0.246, "plumEnamel", "oldRose", False)
            if glyph != "·":
                b.box(x, FACE - 0.459, CENTRE + 0.47, 1.296, 0.055, 0.067, "aluminium")


def south_west(h):
    w, l, r = h.w, h.l, h.r
    deck = EAVE - 0.664
    opening = 10.015
    limit = 39.201
    back = w - 4.781
    with h.part("第一餐厅与东门廊", True) as b:
        # Recess into the long side, with a full-height colonnade returned at the ends.
        g = box(0.075, 0.061, w - 0.148, l - 0.1)
        if h.kit.info["edition"] >= 34:
            block(b, -0.051, w + 0.071, -0.061, l + 0.075, -0.135, 0.139, "greycourse")
        else:
            block(b, 0.075, w - 0.148, 0.061, l - 0.1, -0.135, 0.139, "greycourse")
        b.solid(g.difference(box(back, opening, w, limit)), 0.129, deck, WALL)
        block(b, back - 0.124, w - 0.148, opening - 0.021, limit + 0.019, 11.414, deck, WALL)
        # Concealed returns under the overhang. The balcony is supported by the two end bays.
        block(b, back - 0.117, w + 0.617, opening - 0.157, limit + 0.127, 4.886, 5.231, "soffit")
        block(b, back - 0.117, w + 0.617, opening - 0.166, limit + 0.139, 11.328, 11.618, "soffit")
        b.plane(box(back - 0.061, opening, w + 0.61, limit), 5.234, "greycourse")
        b.plane(box(back - 0.061, opening, w + 0.608, limit), 11.621, DARK)
        cornice(b, g, deck, 0.315, 0.501, WHITE, "porcelain", False)
        b.plane(g.buffer(-0.152), deck + 0.024, "roofChalk")
        for j in range(7):
            b.box(0.5 * w, 4.347 + 7.594 * j, deck + 0.033, w - 0.504, 0.196, 0.063, "alloy")
        for j in range(18):
            b.box(2.01 + j * 3.001, 0.5 * l, deck + 0.027, 0.03, l - 0.578, 0.012, "dirtyWhite")
        # Wind-scooped roof edge, return soffit and the putty-coloured wall.
        front = b.frame((0.072, 0.061), (w - 0.146, 0.061))
        front.box(0.5 * front.length, 0.068, 14.96, front.length + 0.174, 0.384, 0.763, WHITE)
        front.box(0.5 * front.length, 0.281, 15.662, front.length + 1.03, 1.35, 0.103, FRAME)
        front.box(0.5 * front.length, 0.156, 15.763, front.length + 0.989, 1.201, 0.154, "alloy")
        front.box(0.5 * front.length, 0.142, 0.126, front.length, 0.357, 0.591, "greycourse")
        for idx, (x0, x1, n) in enumerate(
            [
                (5.109, 8.36, 4),
                (8.835, 15.233, 8),
                (17.339, 24.394, 8),
                (25.107, 29.534, 5),
                (33.457, 40.001, 8),
                (40.811, 46.093, 6),
                (47.991, 49.93, 2),
                (50.854, 54.071, 4),
            ]
        ):
            xx = (x0 + x1) / 2
            for j, z in enumerate((1.272, 6.063, 12.386)):
                if j == 0 and idx in [2, 4]:
                    door_bank(front, xx, 0.187, 3, 1.753, 3.289, r)
                    front.box(xx, 0.66, 3.718, x1 - x0 + 0.211, 1.454, 0.191, WHITE)
                else:
                    window(
                        front,
                        xx,
                        z,
                        x1 - x0,
                        2.225 if j == 2 else 2.462,
                        n,
                        r,
                        head=0.678,
                        glass="greyglass",
                    )
            if idx == 7:
                front.box(xx, 0.184, 7.011, x1 - x0 + 0.25, 0.119, 0.258, FRAME)
        for y in [4.88, 10.401]:
            front.box(0.5 * w, 0.113, y, w, 0.316, 0.197, "buffcoat")
        front.box(26.681, 0.296, 5.726, 42.361, 0.763, 0.142, "porcelain")
        gutter(front, 3.633, 15.131)
        # Recessed entry and sheltered walk on the east, with separate piers.
        s = b.frame((back, opening), (back, limit))
        for j in range(4):
            c = s.length * (j + 0.5) / 4
            if j in [0, 2]:
                door_bank(s, c, 0.173, 3, 1.821, 3.286, r)
            else:
                window(s, c, 0.793, 5.714, 2.737, 6, r, glass="clearview")
            if j == 1:
                door_bank(s, c, 5.279, 3, 1.644, 3.198, r)
            else:
                window(s, c, 5.945, 5.819, 2.531, 7, r, glass="slatesash")
            s.box(c - 0.117, 2.561, 4.842, 1.333, 0.286, 0.068, "porcelain")
        s = b.frame((w - 0.146, opening), (w - 0.146, limit))
        for j in range(5):
            y = 0.35 + (s.length - 0.697) * j / 4
            s.box(y, 0.536, 0.119, 0.694, 0.758, 11.412, WHITE)
            s.box(y, 0.543, 0.123, 0.781, 0.813, 0.413, "greycourse")
            s.box(y, 0.711, 4.267, 0.732, 0.633, 0.818, WHITE)
            # The columns connect into the beams and gallery slab.
            if j < 4:
                span = (s.length - 0.697) / 4
                yy = y + 0.5 * span
                window(s, yy, 12.429, span - 0.416, 2.22, 8, r, head=0.684, glass="greyglass")
                s.box(yy, 0.593, 10.184, span, 0.999, 1.44, WHITE)
                s.box(yy, 0.583, 4.533, span, 0.763, 0.711, WHITE)
                s.box(yy, 0.595, 5.191, span, 0.477, 0.276, WHITE)
                for k in range(1, 21):
                    s.box(y + span * k / 21, 0.824, 5.407, 0.037, 0.034, 0.89, "steel")
                for z in [5.447, 5.869, 6.286]:
                    s.box(yy, 0.821, z, span, 0.066, 0.057, "alloy")
        for p, q in [(0.131, opening), (limit, l - 0.244)]:
            side = b.frame((w - 0.148, p), (w - 0.148, q))
            if p < 1:
                gutter(side, 0.184, 15.15)
                # The tiny two-line credit is unresolved. Preserve tile variation,
                # and store likely uses in metadata without putting guessed letters on the wall.
                continue
            for j in range(3):
                window(side, (j + 0.5) * side.length / 3, 1.187, 4.6, 2.811, 6, r)
                window(side, (j + 0.5) * side.length / 3, 6.074, 4.6, 2.285, 5, r)
                window(side, (j + 0.5) * side.length / 3, 12.404, 4.6, 2.231, 5, r)
        for y in [opening, limit]:
            for z in [4.892, 10.177]:
                b.box(w - 0.735, y, z, 3.237, 0.523, 0.412 if z < 5 else 1.537, WHITE)
        side = b.frame((w - 0.145, 0.061), (w - 0.145, l - 0.104))
        side.box(side.length * 0.5, 0.13, 14.913, side.length, 0.437, 0.796, WHITE)
        side.box(side.length * 0.5, 0.224, 15.671, side.length + 0.261, 1.207, 0.117, FRAME)
        side.box(side.length * 0.5, 0.187, 15.763, side.length + 0.543, 1.102, 0.134, "alloy")
        rear_service(b.frame((w - 0.148, l - 0.084), (0.084, l - 0.084)), deck, WALL, r)
        rear_service(b.frame((0.075, l - 0.112), (0.075, 0.06)), deck, WALL, r)

    with h.part("浅色隔热屋面外排烟管与机房") as b:
        wall = b.frame((0.072, 0.061), (w - 0.143, 0.061))
        for i, (x, z) in enumerate([(16.287, 6.151), (30.794, 3.71), (32.32, 6.191), (47.031, 8.729)]):
            flue(wall, x, z, 15.472, 6.887 if i != 3 else 4.631, i, 1.122 if i < 3 else 0.784)
            vent(b, x, 8.191 if i != 3 else 6.293, deck + 0.034, 1.213, 0.924, 1.14)
        for i in range(5):
            vent(b, 34.962 + i * 1.447, 10.693, deck + 0.042, 1.267, 0.829, 1.178)
        for i in range(7):
            vent(b, 3.287 + i * 2.049, 23.768, deck + 0.031, 1.619, 1.347, 1.294)
        stairbox(b, 0.383, 0.521, 9.743, 8.052, deck + 0.034, 4.276, r, WALL)
        stairbox(b, 9.594, l - 15.066, 9.152, 12.749, deck + 0.034, 4.509, r, WALL)
        for i in range(2):
            b.box(13.644 + i * 2.75, l - 5.452, deck + 4.567, 1.343, 1.811, 2.17, FRAME)
            b.box(13.644 + i * 2.75, l - 5.452, deck + 6.713, 1.457, 1.955, 0.124, "dirtyWhite")
        for y in [16.744, 31.015, 39.623]:
            b.box(16.174, y, deck + 0.195, 30.15, 0.234, 0.111, "zinc")
            for j in range(9):
                b.box(1.639 + j * 3.436, y, deck, 0.173, 0.389, 0.249, "alloy")


def build(kit, f, t):
    h = Hall(kit, f, t)
    if h.west:
        south_west(h)
    else:
        south_east(h)
