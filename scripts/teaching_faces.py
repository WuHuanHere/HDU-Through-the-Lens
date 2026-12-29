"""Long brick classroom bays in the central teaching precinct. The glazed
stairs, equipment recesses and high bands can be reused without copying a wall.
"""

from academic_bays import RED, guard, joints
from academic_parts import FRAME, WHITE, chiller, gutter, window
from mesh import segments
from shapely import box


def cornice(b, g, z, key="roofFelt", rails=False, colour=WHITE):
    b.solid(g.buffer(0.243, join_style="mitre"), z - 0.355, z + 0.041, colour)
    b.solid(g.buffer(0.087, join_style="mitre"), z + 0.04, z + 0.089, key)
    b.solid(g.boundary.buffer(0.154, join_style="mitre"), z + 0.074, z + 0.166, "porcelain")
    b.solid(g.boundary.buffer(0.157, join_style="mitre"), z + 0.164, z + 0.199, "alloy")
    joints(b, g.buffer(-0.166), z + 0.089, 7.743, 6.294, "slate", 0.162)
    if rails:
        guard(b, list(g.exterior.coords), z + 0.192, 0.784, FRAME)


def spandrel(
    s,
    levels,
    r,
    modules,
    *,
    sashes=2,
    ribbon=True,
    plant=True,
    base=True,
    risers=True,
    openings=None,
):
    """Four grouped pairs per long run, exposed vertical ducts and consoles.
    The lowest strip lights are inset below the limestone band."""
    width = s.length
    n = modules
    pitch = width / n
    fine = s.b.kit.info.get("edition", 0) >= 45
    margin = min(1.671, 0.196 * pitch) if fine else min(1.93, 0.227 * pitch)
    central = pitch - margin * 2
    if base:
        s.box(width * 0.5, 0.031, 0.012, width, 0.102, levels[2] - 0.078, "plinth")
        s.box(width * 0.5, 0.182, levels[2] - 0.432, width, 0.416, 0.461, WHITE)
    for j, (z, top) in enumerate(segments(levels)):
        band = j == len(levels) - 2 and ribbon
        if band and openings is None:
            s.box(width * 0.5, 0.051, z + 0.074, width, 0.119, top - z - 0.205, WHITE)
        if j and not (j == 2 and base):
            s.box(
                width * 0.5,
                0.047,
                z - 0.113,
                width,
                0.247,
                0.128 if fine and j > 1 else 0.243 if j > 1 else 0.192,
                WHITE,
            )
        for k in range(n):
            x = pitch * (k + 0.5)
            if j == 0 and base:
                window(
                    s,
                    x,
                    z + 0.628,
                    central + 0.62,
                    1.029,
                    5,
                    r,
                    out=0.096,
                    head=0,
                    depth=0.248,
                    glass="shutter",
                )
            elif band:
                h = top - z - 1.658
                window(
                    s,
                    x,
                    z + 0.776,
                    pitch - 1.116,
                    h,
                    max(3, round(pitch / 0.829)),
                    r,
                    out=0.161,
                    depth=0.287,
                    head=0.569,
                    openings=openings,
                )
                s.box(x, 0.264, z + 0.612, pitch - 0.755, 0.374, 0.185, FRAME)
            elif j == 1 and base:
                window(s, x, z + 1.116, central + 0.253, 1.87, 5, r, out=0.123, depth=0.272)
                if k % 3 == 0:
                    for t in range(1, 25):
                        s.box(
                            x + (t - 12.5) * (central + 0.129) / 24,
                            0.277,
                            z + 1.116,
                            0.016,
                            0.024,
                            1.88,
                            "railgrey",
                        )
            else:
                gap = 0.378 if pitch < 6.4 else 0.856 if fine else 0.615
                win = (central - gap) * 0.5
                for sign in (-1, 1):
                    window(
                        s,
                        x + sign * (win + gap) * 0.5,
                        z + 0.992,
                        win,
                        top - z - 1.835,
                        sashes,
                        r,
                        depth=0.227,
                        head=0.516,
                        profile=0.068,
                        openings=openings,
                    )
                if not fine:
                    s.box(x, 0.044, z + 0.963, gap + 0.044, 0.217, top - z - 1.783, "chalk")
                else:
                    s.box(x, 0.069, z + 0.937, gap - 0.036, 0.154, top - z - 1.718, RED)
                    s.box(x, 0.173, z + 0.853, central + 0.171, 0.307, 0.104, WHITE)
                # An irregular assortment, avoiding the glass transom.
                if plant:
                    for sign in (-1, 1):
                        if r.random() > (0.41 if fine else 0.642):
                            chiller(
                                s,
                                x + sign * (central * 0.5 + 0.44),
                                top - 0.947,
                                k + j,
                                out=0.222,
                                scale=0.864,
                            )
    for i in range(n + 1):
        u = pitch * i
        outer = i in (0, n)
        s.box(u, 0.144, 0.036, 0.338, 0.509, levels[-1] - 0.218, WHITE)
        if not outer and risers:
            for sign in (-1, 1):
                ax = u + sign * 0.49
                s.box(ax, 0.064, levels[0], 0.669, 0.164, levels[-1] - 0.22, "railgrey")
                for j, (z, top) in enumerate(segments(levels)):
                    if j == 0:
                        continue
                    window(
                        s,
                        ax,
                        z + 0.396,
                        0.576,
                        top - z - 0.994,
                        1,
                        r,
                        out=0.175,
                        depth=0.245,
                        fold=False,
                    )
                    for t in range(4):
                        s.box(ax, 0.381, z - 0.481 + t * 0.221, 0.718, 0.162, 0.059, "alloy")
            if i % 2 == 0:
                gutter(s, u, levels[-1] - 0.354, depth=0.364)
        elif outer:
            gutter(s, u + 0.188 * (1 if i == 0 else -1), levels[-1] - 0.38, depth=0.33)


def ends(s, levels, base=True):
    if base:
        s.box(s.length * 0.5, 0.044, 0.015, s.length + 0.02, 0.147, 1.817, "plinth")
    for h in levels[1:-1]:
        s.box(s.length * 0.5, 0.061, h - 0.174, s.length + 0.04, 0.175, 0.36, WHITE)
    for t in (0.224, s.length - 0.224):
        s.box(t, 0.069, 0.058, 0.46, 0.208, levels[-1] - 0.12, WHITE)


def stair(b, x0, y0, x1, y1, roof, r, invert=False):
    """Projecting wraparound panes and stair tread silhouettes behind the rail."""
    d = y1 - y0
    w = x1 - x0
    top = roof - 0.625
    sg = -1 if invert else 1
    face = x0 if invert else x1
    rear = x1 if invert else x0
    centre = (y0 + y1) * 0.5
    shell = box(min(rear, face - sg * 0.34), y0, max(rear, face - sg * 0.34), y1)
    b.solid(shell, -0.141, top, RED, "roofFelt")
    for sign, u in ((-1, y0), (1, y1)):
        b.box((x0 + x1) / 2, u, -0.03, w + 0.123, 0.266, roof + 0.979, RED)
        b.box((x0 + x1) / 2, u, roof + 0.911, w + 0.193, 0.304, 0.107, "porcelain")
        for j in range(3):
            b.box(rear + sg * w * 0.674, u, roof - 1.713 - j * 2.129, w * 0.634, 0.317, 0.323, WHITE)
    s = b.frame((face - sg * 0.339, centre - sg * d * 0.5), (face - sg * 0.339, centre + sg * d * 0.5))
    n = round((top - 0.12) / 2.053)
    for i in range(n):
        z = 0.12 + i * (top - 0.12) / n
        step = (top - 0.12) / n
        s.box(
            d / 2, 0.04, z, d - 0.204, 0.176, step - 0.021, "slatesash" if i % 2 == 1 else "clearview"
        )
        s.box(d / 2, 0.158, z, d - 0.209, 0.151, 0.093, FRAME)
        s.box(d / 2, 0.154, z + 0.095, d - 0.203, 0.065, 0.232, "bayglass" if i % 2 else "ivoryglass")
        if i % 2:
            s.box(d / 2, 0.17, z + 0.324, d - 0.226, 0.063, 0.041, "alloy")
        if i % 3 != 1:
            x = 0.187 + (d - 0.392) * r.random()
            s.box(x, 0.149, z + 0.459, 0.014, 0.032, step - 0.571, "silver")
    for i in range(4):
        s.box(0.139 + i * (d - 0.278) / 3, 0.178, 0.099, 0.081, 0.183, top - 0.114, FRAME)
    s.box(d / 2, 0.065, top - 0.103, d - 0.048, 0.514, 0.666, WHITE)
    s.box(d / 2, 0.076, top + 0.569, d + 0.023, 0.663, 0.086, "alloy")
    b.box((x0 + x1) / 2, centre, top - 0.048, w - 0.527, d - 0.214, 0.482, WHITE)
    b.box((x0 + x1) / 2, centre, top + 0.433, w - 0.521, d - 0.248, 0.073, "roofFelt")
    b.box(face - sg * 0.197, centre, 0.031, 0.765, d, 0.202, "greycourse")
