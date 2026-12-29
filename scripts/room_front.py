"""Wenyi room pairs. Build both hands upright so Cycles and the viewport agree.

In the southern ranks the left and right window beside each outer condenser
form one strip of render. The next pair face each other across a white jamb.
Units are metres. x to the right, negative y toward outside, z at slab bottom.
"""

from math import cos, sin

from residence import BAY, GLAZING, METAL, WALL, WHITE, laundry

GROUP = "31a · 阳台 | Loggias"
SAND = "honeywash"
PEACH = "rosewash"
ASH = "cloudcoat"
PANE = "bayglass"
TINT = "slatesash"


def opposite(b):
    b.v[:] = [(-x, y, z) for x, y, z in b.v]
    for i, j in zip(b.off, b.off[1:] + [len(b.i)]):
        b.i[i:j] = reversed(b.i[i:j])


def unit(b, x, y, z, k):
    """A folded enclosure, insulated lines, brackets, a recessed fan and separate grille."""
    b.box(x, y, z, 0.804, 0.361, 0.548, "enamel")
    b.box(x, y, z + 0.541, 0.817, 0.369, 0.019, WHITE)
    b.box(x + 0.277, y - 0.187, z + 0.043, 0.162, 0.02, 0.46, WHITE)
    b.box(x + 0.288, y - 0.2, z + 0.392, 0.118, 0.011, 0.041, ["indigo", METAL, "zinc"][k % 3])
    for i in (-1, 1):
        u = x + 0.273 * i
        b.box(u, y + 0.014, z - 0.055, 0.052, 0.448, 0.066, METAL)
        b.box(u, y + 0.238, z - 0.218, 0.052, 0.038, 0.293, METAL)
        b.rod((u, y - 0.108, z - 0.045), (u, y + 0.238, z - 0.206), 0.018, METAL, 6)
    u = x - 0.087
    v = y - 0.2
    h = z + 0.276
    b.rod((u, v, h), (u, v + 0.032, h), 0.224, "zinc", 24)
    b.rod((u, v - 0.005, h), (u, v + 0.022, h), 0.068, "steel", 12)
    for i in range(-6, 7):
        w = 2 * (0.218**2 - (i * 0.0325) ** 2) ** 0.5
        b.box(u, v - 0.021, h + i * 0.0325, w, 0.019, 0.014, "acslat")
    for i in (-1, 1):
        b.box(u + i * 0.08, v - 0.031, h - 0.201, 0.011, 0.012, 0.402, "acslat")
    for i, r in enumerate((0.012, 0.016)):
        x0 = x + 0.4
        z0 = z + 0.235 + 0.074 * i
        b.wire(
            [
                (x0, y, z0),
                (x0 + 0.072, y, z0),
                (x0 + 0.112, y + 0.056, z0 + 0.065),
                (x0 + 0.116, y + 0.113, z0 + 0.132),
                (x0 + 0.126, y + 0.48, z0 + 0.187),
            ],
            r,
            "enamel",
            6,
        )


def grille(b, x, y, z, width, height):
    b.box(x, y, z + height, width, 0.041, 0.043, METAL)
    b.box(x, y, z + 0.088, width, 0.021, 0.022, METAL)
    n = round(width / 0.142)
    for i in range(n + 1):
        b.box(x + width * (i / n - 0.5), y, z, 0.021 if i % 4 else 0.035, 0.026, height, METAL)


def washing(b, k, x, y, w):
    b.box(x, y, 2.72, w, 0.041, 0.044, "silver")
    for t in [-0.368, 0.368]:
        b.box(x + t * w, y, 2.715, 0.025, 0.043, 0.442, "silver")
    if b.kit.info.get("edition", 0) >= 46 and k in (1, 2, 4, 5):
        from laundry import line

        line(b, k, x, y)
        return
    if k in (1, 4, 5):
        colors = [("linen", "indigo"), ("bookcloth", "cotton"), ("chalk", "denim")][(1, 4, 5).index(k)]
        for j, color in enumerate(colors):
            laundry(
                b,
                x + w * (0.16 if j == 0 else -0.236),
                y,
                2.779,
                (0.41 if j else 0.337) * w,
                0.76 + 0.33 * ((k + j) % 3),
                color,
            )
    if k in (2, 4):
        for a in (-0.41, 0.06, 0.29):
            b.wire(
                [
                    (x + a, y - 0.019, 2.757),
                    (x + a, y - 0.019, 2.501),
                    (x + a - 0.19, y, 2.404),
                    (x + a + 0.19, y, 2.404),
                    (x + a, y - 0.019, 2.501),
                ],
                0.011,
                "silver",
                5,
            )


def casement(b, x, y, sill, w, h, k, wide, opened=False):
    """A fixed transom above the two central opening lights, with a narrow drip sill."""
    mat = [PANE, "greyglass", "ivoryglass", "shutter", "clearview", "draped"][k]
    if not wide and k == 5:
        mat = "blinds"
    see = wide and b.kit.info.get("edition", 0) >= 46
    if see:
        from laundry import screens

        screens(b, k, x, y, sill, w, h)
        mat = "loggiaGlass"
    # Frames and the moving panel use separate z planes. An open light
    # exposes the interior. The frame is turned about its actual hinge.
    count = (3 if w > 1.82 else 2) if wide else 1
    front = y - 0.052
    for offset in (0, h - 0.069, h - 0.412):
        b.box(x, y, sill + offset, w, 0.092, 0.069 if offset == 0 else 0.058, WHITE)
    for i in range(count + 1):
        b.box(x + w * (i / count - 0.5), y, sill, 0.064 if i in (0, count) else 0.041, 0.106, h, WHITE)
    for i in range(count):
        centre = x + w * ((i + 0.5) / count - 0.5)
        width = w / count - 0.035
        b.box(
            centre,
            y + 0.014,
            sill + h - 0.364,
            width,
            0.019,
            0.31,
            mat if see else PANE if wide else TINT,
        )
        if wide and i == 1 and opened:
            a = -0.216 - 0.096 * (k % 3)
            hinge = centre - width * 0.5

            def flap(distance, z, w0, d0, h0, m):
                b.box(hinge + distance * cos(a), front + distance * sin(a), sill + z, w0, d0, h0, m, a)

            flap(width * 0.5, 0.061, width, 0.021, h - 0.48, mat if see else "bayglass")
            for side in (0, width):
                flap(side, 0.056, 0.035, 0.052, h - 0.463, "enamel")
            for z in (0.054, h - 0.469):
                flap(width * 0.5, z, width, 0.054, 0.043, "enamel")
            flap(width - 0.06, h * 0.377, 0.025, 0.076, 0.156, METAL)
        elif not (wide and i in (0, 1) and k in (1, 4)):
            b.box(centre, y + 0.015, sill + 0.056, width, 0.026, h - 0.456, mat)
        elif k == 4 and i == 0:
            b.box(
                centre + 0.09,
                y - 0.027,
                sill + 0.06,
                width * 0.64,
                0.028,
                h - 0.476,
                mat if see else PANE,
            )
    b.box(x, front - 0.034, sill - 0.066, w + 0.111, 0.242, 0.078, WHITE)
    b.box(x, front - 0.145, sill - 0.044, w + 0.115, 0.042, 0.032, "enamel")


def room(b, k, coat, kind):
    """A 3.6 by 3.3 m module. Glazing at both the recessed door and outer reveal."""
    detailed = b.kit.info.get("edition", 0) >= 25
    open_bay = kind in ("flat", "high")
    paired = detailed and kind == "paired"
    tower = detailed and kind == "high"
    depth = 1.284 if open_bay else 1.153
    finish = WHITE if coat == WHITE else coat
    # Full slab and fascia run under the complete pair.
    b.box(0, -depth * 0.5 + 0.011, 0, BAY, depth + 0.144, 0.181, "cap")
    b.box(0, -depth - 0.046, -0.092, BAY, 0.164, 0.364, WHITE)
    b.box(0, -depth - 0.091, 0.269, BAY, 0.146, 0.032, "enamel")
    b.box(0, -depth * 0.5, 3.083, BAY, depth + 0.06, 0.144, WALL)
    b.box(0, -depth - 0.041, 3.031, BAY, 0.156, 0.193, WHITE)
    # A white party wall with a projecting outer pier on either side of a pair.
    b.box(-1.733, -depth / 2, 0.174, 0.134, depth + 0.031, 2.951, WALL)
    b.box(-1.704, -depth + 0.052, 0.176, 0.192, 0.28, 2.981, WHITE)
    b.box(1.75, -depth / 2, 0.176, 0.101, depth + 0.011, 2.966, WALL)
    b.box(-0.625, -0.086, 0.191, 2.019, 0.098, 2.641, GLAZING[(k + 3) % 8])
    for offset in (-1.596, -0.718, 0.315):
        b.box(offset, -0.135, 0.18, 0.063, 0.076, 2.659, "enamel")
    for z in (0.218, 2.316, 2.76):
        b.box(-0.638, -0.14, z, 1.968, 0.077, 0.058, "enamel")
    b.box(-0.788, -0.192, 1.137, 0.029, 0.052, 0.182, "steel")
    b.box(-0.202, -0.128, 0.18, 1.024, 0.134, 0.662, WALL)
    washing(b, k, -0.641, -0.676, 1.83)
    # Solid utility window bay, in front of the shared bathroom/plant wall.
    width = 1.374 if not open_bay else 1.339
    if paired:
        width = 1.618
    if tower:
        width = 1.478
    mid = BAY * 0.5 - width * 0.5
    span = 0.699 if kind != "paired" else 0.958
    if tower:
        span = 0.408
    if paired:
        span = 1.084
    sill = 1.486 if not open_bay else 1.335
    wy = -depth - 0.038
    if open_bay:
        wy += 0.147
    centre = mid + (0.161 if kind == "paired" else 0.038)
    # Through opening in the colour panel. Inset dark backing, white return.
    if paired and coat != WHITE:
        b.box(mid, wy - 0.109, -0.202, width, 0.057, 0.506, finish)
        b.box(mid, wy - 0.085, 2.99, width, 0.085, 0.227, finish)
    b.box(mid, wy + 0.149, 0.241, width, 0.207, 2.831, WALL)
    b.box(mid, wy - 0.013, 0.281, width, 0.134, sill - 0.281, finish)
    b.box(mid, wy - 0.013, 2.756, width, 0.134, 0.299, finish)
    for edge0, edge1 in [(mid - width * 0.5, centre - span * 0.5), (centre + span * 0.5, 1.8)]:
        b.box((edge0 + edge1) * 0.5, wy - 0.013, sill, edge1 - edge0, 0.134, 2.756 - sill, finish)
    b.box(centre, wy + 0.012, sill, span + 0.038, 0.041, 2.754 - sill, TINT)
    casement(b, centre, wy - 0.09, sill, span, 2.774 - sill, k, False)
    if kind == "paired":
        b.box(centre, wy - 0.142, sill + 0.071, 0.043, 0.052, 1.222, "enamel")
    if kind != "paired" or k % 3:
        b.box(1.712, wy - 0.121, 0, 0.081, 0.069, 3.296, "enamel")
        for z in (0.535, 2.353):
            b.box(1.712, wy - 0.156, z, 0.138, 0.041, 0.044, "silver")
    if not tower:
        b.box(
            0.405 - (width - 1.374 if paired else 0),
            wy - 0.079,
            0.22,
            0.078 if paired else 0.118,
            0.227,
            2.913,
            WHITE,
        )
    # Full-depth window guard at the open bay. Common white horizontal string course.
    x = -0.628
    w = 2.016
    if paired or tower:
        shrink = width - 1.374
        x -= shrink * 0.5
        w -= shrink
    b.box(x, -depth + 0.032, 0.208, w, 0.158, 0.306 if not open_bay else 0.365, WALL)
    b.box(x, -depth - 0.023, 0.501 if not open_bay else 0.565, w + 0.012, 0.238, 0.052, WHITE)
    grille(
        b,
        x,
        -depth + 0.013 if not open_bay else -depth - 0.057,
        0.532 if not open_bay else 0.59,
        w,
        0.649,
    )
    if not open_bay:
        y = -depth - 0.067
        casement(b, x, y, 1.174, w - 0.037, 1.601, k, True, opened=k in (2, 5))
        b.box(x, y - 0.024, 2.798, w + 0.062, 0.216, 0.236, WHITE)
        b.box(x, y - 0.128, 2.799, w + 0.103, 0.106, 0.045, "enamel")
        for i in (-1, 1):
            b.box(x + i * (w / 2 - 0.019), y - 0.019, 0.261, 0.129, 0.213, 2.754, WHITE)
        for i in (-0.326, 0.326):
            b.box(x + w * i, y, 0.482, 0.044, 0.089, 0.711, "enamel")
        b.box(x, y - 0.021, 1.058, w, 0.105, 0.071, WHITE)
    # The ubiquitous condenser is low on the outer wall. Model the two
    # neighbouring units separately, with individual shelves and hose bends.
    u = 0.663 if kind == "paired" else 0.871 if not open_bay else 1.002
    base = 0.427 if not open_bay else 0.496
    b.box(u, wy - 0.256, base - 0.121, 0.977, 0.529, 0.088, WHITE)
    unit(b, u, wy - 0.289, base, k)
    if open_bay:
        b.box(u, wy - 0.248, base + 0.557, 0.976, 0.506, 0.073, WHITE)
        if tower:
            b.box(1.693, wy - 0.262, 0.266, 0.183, 0.604, 1.238, WHITE)
            for j in range(10):
                b.box(
                    u,
                    wy - 0.576,
                    base - 0.125 + j * 0.082,
                    0.974,
                    0.051,
                    0.051,
                    "zinc" if j % 3 else "silver",
                )
        else:
            b.box(1.717, wy, 0.249, 0.156, 0.312, 2.961, WHITE)
        if not tower:
            b.box(0.319, wy, 0.284, 0.145, 0.213, 2.806, WHITE)


def install(kit, kind, coat, k, right):
    name = f"Wenyi {kind} {coat} {k} " + ("R" if right else "L")
    if name not in kit.wenyi_rooms:
        with kit.mesh("MASTER", name) as b:
            room(b, k, coat, kind)
            if right:
                opposite(b)
        kit.wenyi_rooms.add(name)
    return name
