"""Components of the long teaching wings. Grouped strip windows, full-height
stair glazing and roof exits are separate, so wall lengths can follow the site.
"""

from math import ceil

from academic_parts import DARK, WHITE, chiller, gutter, window
from mesh import segments
from shapely import LineString, box

RED = "redBlocks"


def jacket(b, g, z0, top, width, m):
    b.solid(g.boundary.buffer(width, join_style="mitre"), z0, top, m)


def stripes(b, g, levels, top):
    # Shallow horizontal courses and a deep projecting head.
    for z in levels[1:-1]:
        jacket(b, g, z - 0.16, z + 0.111, 0.103, WHITE)
    jacket(b, g, top - 1.455, top - 0.972, 0.188, WHITE)
    jacket(b, g, top - 0.071, top, 0.189, "porcelain")


def trim(b, g, z, w=0.18, m=RED):
    jacket(b, g, z - 0.096, z + 0.821, w, m)
    jacket(b, g, z + 0.806, z + 0.882, w + 0.04, "dirtyWhite")
    jacket(b, g, z + 0.881, z + 0.917, w + 0.052, "alloy")


def vestibule(s, x, w, bottom, top, r, out=0.249, n=3, rails=True):
    """Wrapped bay with a metal guard across the lower lights."""
    h = top - bottom
    s.box(x, out * 0.45, bottom, w, out * 1.135, h, "soffit")
    window(
        s,
        x,
        bottom + 0.045,
        w - 0.094,
        h - 0.19,
        n,
        r,
        out=out,
        head=h * 0.26,
        depth=out + 0.19,
        glass="slatesash",
        profile=0.088,
    )
    s.box(x, out * 0.56, top - 0.141, w + 0.1, out * 1.24 + 0.421, 0.26, WHITE)
    if rails:
        for y in [0.287, 0.595, 0.998]:
            s.box(x, out + 0.31, bottom + y, w, 0.038, 0.042, "silver")
        for i in range(n + 1):
            s.box(x + w * (i / n - 0.5), out + 0.311, bottom + 0.038, 0.038, 0.045, 0.964, "alloy")


def gallery(s, levels, r, n=None, start=0.17, end=None, plant=False, ribbon=False, grille=False):
    """Alternating condenser docks or projecting structural fins."""
    end = s.length - 0.17 if end is None else end
    w = end - start
    if n is None:
        n = max(1, round(w / 7.341))
    step = w / n
    pilaster = 1.06 if plant else 0.49
    gl = step - pilaster - 0.051
    m = max(2, round(gl / 0.86))
    for i in range(n + 1):
        x = start + i * step
        if i == 0 or i == n:
            if plant:
                s.box(x, 0.053, levels[0], 0.401, 0.266, levels[-1] - levels[0] - 0.12, WHITE)
            continue
        if not plant:
            s.box(x, 0.166, levels[0], pilaster, 0.87, levels[-1] - levels[0] + 0.111, WHITE)
            if i % 4 == 0:
                gutter(s, x + 0.06, levels[-1] - 0.092, levels[0] + 0.021, 0.582)
        else:
            s.box(x, 0.09, levels[0], 0.127, 0.201, levels[-1] - levels[0] - 0.04, WHITE)
    for j, (z, z1) in enumerate(segments(levels)):
        tall = ribbon or (not plant and j == len(levels) - 2)
        sill = 0.481 if tall else 0.973
        top = z1 - (0.423 if tall else 0.883)
        u = z + sill
        height = top - u
        s.box(start + w * 0.5, 0.108, u - 0.127, w - 0.081, 0.616, 0.201, WHITE)
        s.box(start + w * 0.5, 0.086, top - 0.014, w - 0.059, 0.616, 0.19, WHITE)
        for i in range(n):
            x = start + step * (i + 0.5)
            window(
                s,
                x,
                u,
                gl,
                height,
                m,
                r,
                head=min(0.66, height * 0.3),
                out=0.145,
                depth=0.413,
                profile=0.06,
            )
            if grille and j == 0:
                for k in range(1, round(gl / 0.14)):
                    s.box(
                        x - gl * 0.5 + k * gl / round(gl / 0.14),
                        0.354,
                        u,
                        0.019,
                        0.024,
                        height,
                        "alloy",
                    )
                for k in (0.44, 1.379):
                    s.box(x, 0.359, u + k, gl, 0.032, 0.048, "alloy")
            if i and plant:
                xx = x - 0.5 * step
                s.box(xx, 0.154, u - 0.014, pilaster, 0.341, height + 0.039, WHITE)
                for t in [-0.476, 0.476]:
                    s.box(xx + t, 0.403, u, 0.114, 0.397, height, WHITE)
                if r.random() < 0.84:
                    chiller(s, xx, u + 0.225, i + j, out=0.309, scale=0.966)
            if ribbon:
                for k in range(max(2, m * 2)):
                    s.box(x - gl / 2 + gl * (k + 0.5) / (m * 2), 0.372, u, 0.024, 0.02, 0.699, "alloy")
                s.box(x, 0.373, u + 0.689, gl + 0.03, 0.032, 0.047, "alloy")
        if plant and j > 0:
            for i in range(n):
                if r.random() > 0.69:
                    # Aged blind pressed against a single light.
                    xx = start + (i + 0.5) * step + (r.randrange(m) - m / 2 + 0.5) * gl / m
                    s.box(xx, 0.176, top - 0.8, gl / m - 0.075, 0.018, 0.769, "draped")


def guard(b, path, z, h=0.997, colour="alloy", dense=False):
    line = LineString(path)
    n = ceil(line.length / (0.157 if dense else 1.389))
    for i in range(n + 1):
        x, y = line.interpolate(i / n, normalized=True).coords[0]
        b.cyl(x, y, z - 0.023, h + 0.026, 0.012 if dense else 0.024, colour, 7)
        if not dense or not i % 6:
            b.cyl(x, y, z - 0.012, 0.078, 0.046, colour, 8)
    for a in [0.125, 0.94, 1.0] if dense else [0.198, 0.469, 0.746, 1.0]:
        b.wire([(*p, z + h * a) for p in path], 0.027 if a == 1 else 0.017, colour, 7)


def pergola(b, x, y, z, w, d, reverse=False):
    """Exit block and an open comb continuing beyond the enclosed roof."""
    h = 4.374
    start = len(b.v)
    b.box(0.047, -d * 0.152, z - 0.097, w - 0.288, d * 0.706, h - 0.01, WHITE)
    b.box(0, -d * 0.152, z + h - 0.181, w + 0.056, d * 0.729, 0.164, WHITE)
    b.box(0, -d * 0.152, z + h - 0.016, w - 0.268, d * 0.706, 0.061, DARK)
    for sign in (-1, 1):
        b.box(sign * (w * 0.5 - 0.121), 0, z - 0.03, 0.262, d, h + 0.151, WHITE)
        b.box(sign * (w * 0.5 - 0.121), 0, z + h + 0.12, 0.302, d, 0.062, "alloy")
        b.box(sign * (w * 0.5 - 0.121), d * 0.474, z - 0.066, 0.329, 0.413, h + 0.086, WHITE)
        for i in range(4):
            b.box(sign * 1.081, d * 0.207, z + 0.842 + 0.183 * i, 0.16, 0.04, 0.038, "steel")
    b.box(0.047, d * 0.205, z, 1.62, 0.238, 2.372, "porcelain")
    b.box(0.047, d * 0.302, z, 1.364, 0.063, 2.206, "railgrey")
    b.box(0.568, d * 0.309, z + 0.958, 0.152, 0.116, 0.047, "silver")
    b.box(0, d * 0.48, z + h - 0.378, w + 0.036, 0.303, 0.453, WHITE)
    n = ceil(d * 0.539 / 0.947)
    for i in range(n):
        b.box(0, d * 0.477 - (i + 1) * d * 0.528 / n, z + h - 0.144, w, 0.209, 0.179, WHITE)
    if reverse:
        for i in range(start, len(b.v)):
            dx, dy, h = b.v[i]
            b.v[i] = (x - dy, y + dx, h)
    else:
        for i in range(start, len(b.v)):
            dx, dy, h = b.v[i]
            b.v[i] = (x + dx, y + dy, h)


def joints(b, g, z, dx, dy, m="slate", w=0.087):
    """Flashings cropped to the actual deck, including holes."""
    x, y, u, v = g.bounds
    n = ceil((u - x) / dx)
    k = ceil((v - y) / dy)
    for i in range(1, n):
        xx = x + i * (u - x) / n
        b.solid(box(xx - w / 2, y, xx + w / 2, v).intersection(g), z - 0.017, z + 0.027, m)
    for i in range(1, k):
        yy = y + i * (v - y) / k
        b.solid(box(x, yy - w / 2, u, yy + w / 2).intersection(g), z - 0.016, z + 0.029, m)
