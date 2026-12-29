"""Recesses, sashes, built-up roof and weathering components for reviewed academic buildings."""

from math import cos, pi, sin

from mesh import rings, segments
from room_front import unit

WHITE = "cloudcoat"
FRAME = "porcelain"
RED = "redSlip"
SLATE = "slatesash"
DARK = "roofFelt"


def window(
    s,
    x,
    z,
    w,
    h,
    n,
    r,
    profile=0.073,
    out=0.067,
    head=0.454,
    frame=FRAME,
    glass=None,
    depth=0.227,
    door=False,
    fold=True,
    openings=None,
):
    """Sill at z. The building face is at 0, glass at out, wall edge at depth."""
    left = x - w / 2
    if n < 1:
        n = 1
    step = w / n
    if glass is None:
        glass = r.choice(
            [SLATE, SLATE, "greyglass", "clearview", "ivoryglass", "draped", "glass2", "lit"]
        )
    panels = []
    for j in range(n):
        colour = (
            glass
            if r.random() > 0.16 or door
            else r.choice([SLATE, "greyglass", "ivoryglass", "draped"])
        )
        panels.append(colour)
    if openings is not None:
        # Keep the exact same random draws in the rest of the elevation.
        openings.append((x, z, w, h, n, head, panels))
        return
    for j, colour in enumerate(panels):
        p = left + step * (j + 0.5)
        s.box(p, out, z + 0.014, step + 0.014, 0.048, h - 0.027, colour)
    for j in range(n + 1):
        t = left + step * j
        s.box(t, out + 0.063, z, profile, 0.114, h, frame)
    for y in (z, z + h - profile):
        s.box(x, out + 0.074, y, w + 0.084, 0.127, profile, frame)
    if head and h > head + 0.21:
        s.box(x, out + 0.069, z + h - head, w, 0.138, profile * 0.94, frame)
    if fold and not door:
        s.box(x, depth * 0.53, z - 0.057, w + 0.185, depth * 1.23, 0.074, "alloy")
        s.box(x, depth + 0.038, z - 0.085, w + 0.165, 0.047, 0.055, "steel")
        s.box(x, depth * 0.53, z + h, w + 0.162, depth * 1.13, 0.036, "soffit")
    if door:
        s.box(x, out + 0.083, z + 0.974, w, 0.082, 0.058, "alloy")
        s.box(x, out + 0.12, z + 0.117, w, 0.142, 0.152, "alloy")
        for u in (-0.116, 0.116):
            a = s.point(x + u, out + 0.235)
            s.b.cyl(*a, z + 0.711, 0.821, 0.023, "silver", 8)
            for dz in [0.743, 1.485]:
                s.b.beam(a, s.point(x + u, out + 0.09), z + dz, 0.038, 0.047, "silver")


def chiller(s, x, z, k=0, out=0.225, scale=1):
    start = len(s.b.v)
    unit(s.b, 0, 0, 0, k)
    for i in range(start, len(s.b.v)):
        a, b, c = s.b.v[i]
        s.b.v[i] = (*s.point(x + a * scale, out + scale * (0.238 - b)), z + c * scale)


def gutter(s, x, top, bottom=0.24, depth=0.255):
    b = s.b
    a = s.point(x, depth + 0.104)
    b.cyl(*a, bottom + 0.159, top - bottom - 0.158, 0.081, "dirtyWhite", 10)
    b.wire(
        [(*a, bottom + 0.26), (*a, bottom + 0.16), (*s.point(x, depth + 0.284), bottom)],
        0.085,
        "alloy",
        9,
    )
    for i in range(round(top / 2.03)):
        z = i * 2.03 + 0.456
        if s.b.kit.info.get("edition", 0) >= 60 and z < bottom + 0.159:
            # A pipe which starts above a staircase or arcade has no
            # lower wall fasteners projecting across that open space.
            continue
        b.cyl(*a, z, 0.061, 0.091, "silver", 10)
        s.box(x, depth + 0.046, z, 0.15, 0.161, 0.061, "aluminium")


def cornice(b, shape, z, thick=0.322, height=0.486, coat=WHITE, cap="alloy", felt=True):
    # Narrow coping, metal flashing and folded waterproof membrane.
    if felt:
        b.plane(shape.buffer(-thick * 0.61), z + 0.014, DARK)
    b.solid(shape.boundary.buffer(thick * 0.5, join_style="mitre"), z - 0.157, z + height, coat)
    b.solid(
        shape.boundary.buffer(thick * 0.5 + 0.054, join_style="mitre"),
        z + height - 0.042,
        z + height + 0.071,
        cap,
    )
    b.solid(
        shape.boundary.buffer(0.052, join_style="mitre"),
        z + height + 0.071,
        z + height + 0.104,
        "silver",
    )


def mask(b, g, z0, z1, coat=WHITE, width=0.223):
    for ring in rings(g):
        for p, q in segments(ring.coords):
            s = b.frame(p, q)
            s.box(s.length * 0.5, width * 0.44, z0, s.length + 0.019, width * 1.12, z1 - z0, coat)


def ladder(s, x, z, h):
    for u in [-0.201, 0.201]:
        s.box(x + u, 0.399, z, 0.032, 0.043, h, "railgrey")
        for i in range(round(h / 1.172) + 1):
            s.box(x + u, 0.287, z + i * (h - 0.36) / round(h / 1.172), 0.043, 0.246, 0.052, "railgrey")
    for j in range(round(h / 0.28)):
        s.box(x, 0.409, z + 0.285 * j, 0.448, 0.047, 0.039, "railgrey")


def vent(b, x, y, z, w=1.27, d=0.873, h=1.071):
    b.box(x, y, z, w, d, 0.153, "zinc")
    b.box(x, y, z + 0.116, w, d, h - 0.116, "enamel")
    b.box(x, y, z + h - 0.02, w + 0.044, d + 0.046, 0.046, "alloy")
    for j in range(round((h - 0.24) / 0.101)):
        for sign in [-1, 1]:
            b.box(x, y + sign * d * 0.5, z + 0.201 + 0.101 * j, w * 0.893, 0.033, 0.05, "railgrey")
    r = min(w, d) * 0.428
    b.cyl(x, y, z + h + 0.021, 0.032, r, "zinc", 14)
    b.cyl(x, y, z + h + 0.052, 0.012, r * 0.847, "slate", 14)
    for j in range(5):
        a = j * pi / 2.5
        b.box(
            x + 0.484 * r * cos(a),
            y + 0.484 * r * sin(a),
            z + h + 0.059,
            r * 0.834,
            0.063,
            0.022,
            "steel",
            a,
        )
