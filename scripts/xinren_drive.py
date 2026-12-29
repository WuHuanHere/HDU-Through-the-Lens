"""Basement approaches beneath both eastern stairs. The images in 0140 show
a shadowed soffit and four circular markers. The depth, slight grade, screens
and restricted access beyond the entrances are approximations. No regulatory
values or specific traffic instructions are asserted."""

from academic_bays import RED
from academic_parts import FRAME, WHITE, chiller, window
from mesh import segments
from shapely import Polygon, box, union_all
from xinren_plan import LEVELS, piece, site

# u at exterior wall, lane centre v, u at top of slope, throat, half width
S = (102.27, 144.898, 100.462, 90.783, 2.136)
N = (128.01, 188.466, 127.603, 118.317, 2.315)
PORTALS = (S, N)
HEAD = 2.605


def interior(portal, maxu=None):
    x, y, a, c, w = portal
    return box(c, y - w, (x + 0.011 if maxu is None else maxu), y + w)


def trench():
    return site(union_all([interior(q, q[2] + 0.123) for q in PORTALS]))


def opening():
    return site(union_all([interior(q) for q in PORTALS]))


def mass(b, g, portal, base, roof):
    socket = interior(portal)
    b.solid(g.difference(socket), base, roof, RED)
    b.solid(g.intersection(socket), HEAD, roof, RED)


def ribbon(b, x0, x1, y, w, h0, h1, d, m):
    start = len(b.v)
    for x, h in ((x0, h0), (x1, h1)):
        b.v.extend(((x, y - w / 2, h - d), (x, y + w / 2, h - d), (x, y + w / 2, h), (x, y - w / 2, h)))
    for f in ((3, 2, 1, 0), (4, 5, 6, 7), (1, 5, 4, 0), (2, 6, 5, 1), (3, 7, 6, 2), (0, 4, 7, 3)):
        b.face([start + i for i in f], m)


def flight(b, q, high=False):
    x, y, a, c, w = q
    h = -0.932
    ribbon(b, c - 0.186, a, y, 2 * w + 0.157, h, 0.074, 0.16, "road")
    # Asphalt tapers against a short threshold where the old centreline ended.
    b.box((x + a) / 2, y, -0.179, x - a + 0.068, 2 * w, 0.2532, "road")
    b.box((x + c) / 2, y, HEAD - 0.058, x - c + 0.183, 2 * w + 0.076, 0.113, "soffit")
    b.box(c + 0.051, y, h - 0.08, 0.351, 2 * w + 0.105, HEAD - h + 0.126, "greycourse")
    for sign in (-1, 1):
        v = y + sign * w
        b.box((x + c) / 2, v, -1.16, x - c + 0.119, 0.211, HEAD + 1.161, "soffit")
        b.box((x + c) / 2, v, -1.111, x - c + 0.126, 0.258, 1.787, "greycourse")
        b.box((x + c) / 2, v, 0.666, x - c + 0.127, 0.298, 0.184, "oxide")
        ribbon(b, c, a, v - sign * 0.161, 0.244, h + 0.175, 0.245, 0.209, "cap")
        ribbon(b, c, a, v - sign * 0.396, 0.092, h + 0.003, 0.078, 0.009, "stripe")
        b.box((a + x) / 2, v - sign * 0.396, 0.071, x - a + 0.02, 0.096, 0.006, "stripe")
        for j in range(4):
            u = x - 0.426 - (x - c - 0.983) * j / 3
            b.box(u, v - sign * 0.131, 0.461, 0.31, 0.206, 2.091, WHITE)
            b.box(u, v - sign * 0.229, 0.472, 0.331, 0.087, 0.684, "zinc")
            b.box(u, v - sign * 0.151, 0.545, 0.322, 0.065, 0.158, "stripe")
        offset, z = (0.313, 2.475) if high else (0.436, 2.263)
        b.rod(
            (c + 0.287, v - sign * offset, z),
            (x - 0.204, v - sign * offset, z),
            0.064,
            "oxide",
            12,
        )
    for j in range(3):
        u = a - 1.082 - (a - c - 2.164) * j / 2
        b.box(u, y, 2.464, 0.18, 1.372, 0.127, "zinc")
        b.box(u, y, 2.449, 0.147, 1.111, 0.024, "luminaire")
    for j in range(46):
        b.box(c + 0.278, y, h + j * 0.0737, 0.133, w * 2 - 0.719, 0.075, "railgrey")
        b.box(c + 0.353, y, h + 0.054 + j * 0.0737, 0.027, w * 2 - 0.714, 0.015, "zinc")
    for j in range(14):
        b.box(a + 0.151, y + (j - 6.5) * 0.201, 0.075, 0.206, 0.176, 0.007, "graphite")
        for k in range(3):
            b.box(a + 0.081 + k * 0.066, y + (j - 6.5) * 0.201, 0.081, 0.021, 0.177, 0.005, "alloy")
    # Stylised discs only; original numerals unresolved at 4K.
    f = b.frame((x, y - w), (x, y + w))
    f.box(w, 0.04, 2.597, 2 * w + 0.083, 0.237, 0.651, RED)
    for j in range(4):
        u = w + (j - 1.5) * 0.539
        for shift, radius, mat in (
            (0.138, 0.219, "steel"),
            (0.179, 0.204, "oxide"),
            (0.188, 0.163, "porcelain"),
        ):
            b.rod((*f.point(u, shift), 2.927), (*f.point(u, shift + 0.048), 2.927), radius, mat, 36)
        if j % 2:
            f.box(u, 0.24, 2.887, 0.194, 0.018, 0.061, "graphite")
        else:
            for k in (-1, 1):
                f.box(u + k * 0.067, 0.239, 2.851, 0.036, 0.017, 0.163, "graphite")
        for k in (-1, 1):
            f.box(u + k * 0.157, 0.201, 2.988, 0.018, 0.031, 0.023, "zinc")


def bands(b, r):
    # Recessed fronts with large runs of sash windows above the gates.
    for port, low, high in [(S, 142.33, 147.55), (N, 183.05, 191.54)]:
        x, y, a, c, w = port
        f = b.frame((x, low), (x, high))
        width = f.length
        if port == S:
            b.solid(box(100.59, 142.33, 102.27, 147.55).difference(interior(port)), -0.176, 4.327, RED)
            b.solid(box(100.59, 142.33, 102.27, 147.55), HEAD, 4.288, RED)
        for i, (z, t) in enumerate(list(segments(LEVELS))[1:]):
            f.box(width * 0.5, 0.085, z + 0.034, width + 0.084, 0.151, 0.152, WHITE)
            window(
                f,
                width * 0.474,
                z + 0.644,
                width - 0.816,
                t - z - 1.332,
                6 if port == N else 4,
                r,
                head=0.585,
                profile=0.055,
                out=0.09,
                depth=0.158,
            )
            if i in (0, 1, 3):
                chiller(f, width * 0.785, z + 0.065, i, out=0.237, scale=0.747)
        if port == S:
            f.box(width * 0.5, 0.12, 22.921, width, 0.217, 0.453, WHITE)
            window(f, 0.94, 23.876, 1.674, 2.542, 2, r, head=0.622)
        for sign in (-1, 1):
            outside = (y - w - low) if sign == -1 else (high - y - w)
            if outside > 0.094:
                f.box(
                    outside * 0.5 if sign == -1 else width - outside * 0.5,
                    0.082,
                    -0.085,
                    outside,
                    0.16,
                    0.912,
                    "greycourse",
                )
    # The glass risers return around the corner in the aerial detail.
    for x, y0, y1, cap in [(107.92, 147.55, 151.52, 29.013), (134.04, 191.54, 195.52, 29.735)]:
        for j, v in enumerate((y0, y1)):
            s = (
                b.frame((x - 1.28, v), (x + 0.032, v))
                if not j
                else b.frame((x + 0.032, v), (x - 1.28, v))
            )
            n = 14
            for k in range(n):
                step = (cap - 0.733) / n
                window(
                    s,
                    0.644,
                    0.122 + k * step,
                    1.263,
                    step - 0.016,
                    2,
                    r,
                    head=0.489,
                    fold=False,
                    profile=0.046,
                    out=0.233,
                    frame=FRAME,
                    glass="clearview",
                )


def street_paint(b):
    for port, x1 in [(S, 120.514), (N, 151.371)]:
        x, y, a, c, w = port
        half = 1.64 if port == S else 1.557
        for sign in (-1, 1):
            y0 = y + half * sign
            if port == N:
                b.beam((x, y0), (136.0, y0), 0.072, 0.103, 0.005, "stripe")
                b.beam((136.0, y0), (x1, y0 - 1.581), 0.072, 0.103, 0.005, "stripe")
            else:
                b.beam((x, y0), (x1, y0 - 0.241), 0.072, 0.103, 0.005, "stripe")
            u = x1 - 3.055
            v = y + sign * 0.836 - (1.241 if port == N else 0.137)
            p = Polygon(
                [
                    (u + sign * du, v + dv)
                    for du, dv in (
                        (-1.733, -0.111),
                        (0.411, -0.111),
                        (0.39, -0.392),
                        (1.587, 0),
                        (0.39, 0.392),
                        (0.411, 0.111),
                        (-1.733, 0.111),
                    )
                ]
            )
            b.solid(p, 0.072, 0.078, "stripe", bottom=False)
        if port == S:
            for j in range(7):
                b.box(x1 + 0.729, y + (j - 3) * 0.712, 0.072, 2.326, 0.404, 0.007, "stripe")


def build(kit, r):
    with piece(
        kit,
        "一教 · 东侧两处低位车道和格栅",
        estimate="0140. Lower floor depths and shutters inferred, signs abstracted.",
    ) as b:
        for q in PORTALS:
            flight(b, q, kit.info.get("edition", 0) >= 46)
        bands(b, r)
        street_paint(b)
