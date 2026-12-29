"""Clipped planting around the entrance stone and the two striped parterres.
Photo-informed arrangement, not a botanical inventory. All plants are 3-D instances.
"""

from math import cos, pi, sin, sqrt, tau
from random import Random

from botany import BEDS, leaf
from boulder import GROUP, block, inscription
from mesh import rings, segments
from shapely import Point, Polygon

ROW = ("Chartreuse", "Claret", "Goldtip")
PAINT = (
    ("spring", "olive", "sunleaf", "spring"),
    ("wine", "wine", "pine", "wine"),
    ("olive", "spring", "sunleaf", "sunleaf"),
)
TOP = ("Standard laurel", "Box", "Fringe")
MIX = (
    ("shade", "leaf", "olive", "leaf"),
    ("shade", "olive", "leaf", "spring"),
    ("wine", "wine", "shade", "pine"),
)


def rounded(b, r, palette, crown):
    shoulder = 1.16 if crown else (0.212 if b.kit.info.get("edition", 0) >= 21 else 0.63)
    radius = 1 if crown else 0.778
    h = 1.54 if crown else 0.705
    b.rod(
        (0, 0, -0.026),
        (0.025, -0.015, shoulder + h * 0.47),
        0.079 if crown else 0.042,
        "bark",
        8,
        0.032,
    )
    if crown:
        for a in range(5):
            b.rod(
                (0, 0, 0.95),
                (0.41 * sin(a * 2.2), 0.41 * cos(a * 2.2), 1.737),
                0.031,
                "bark",
                7,
                0.013,
            )
    # Core inside the leaf envelope keeps the clipping surface dark and uneven.
    n = 32
    for j in range(17):
        elev = (j - 8) * pi / 17
        off = len(b.v)
        for i in range(n):
            a = i * tau / n
            rr = radius * (0.884 + 0.032 * cos(a * 6 + elev) + r.uniform(-0.029, 0.03)) * cos(elev)
            b.v.append((rr * cos(a), rr * sin(a), shoulder + h * (1 + 0.908 * sin(elev))))
        if j:
            for i in range(n):
                p = off + i
                q = off + (i + 1) % n
                b.face([p - n, q - n, q, p], r.choice(palette[:2]))
    amount = 6850 if crown else 3410
    for k in range(amount):
        a = 2.399963 * k
        u = r.uniform(-1, 1)
        rr = radius * sqrt(1 - u * u) * r.uniform(0.91, 1.037)
        p = (rr * cos(a), rr * sin(a), shoulder + h * (1 + 0.993 * u))
        leaf(
            b,
            p,
            a + r.uniform(-2.32, 2.32),
            r.uniform(0.066, 0.115),
            r.uniform(0.021, 0.045),
            u * 0.043 + r.uniform(-0.034, 0.054),
            r.choice(palette),
        )


def masters(kit):
    r = Random(4062)
    for i, name in enumerate(TOP):
        with kit.mesh("MASTER", name) as b:
            rounded(b, r, MIX[i], i == 0)
    for i, name in enumerate(ROW):
        with kit.mesh("MASTER", name) as b:
            for k in range(966):
                x, y = r.uniform(-0.635, 0.635), r.uniform(-0.63, 0.63)
                top = 0.33 + r.uniform(-0.054, 0.057) - 0.083 * (abs(x) ** 3 + abs(y) ** 3)
                if k % 6 == 1:
                    y = r.choice([-1, 1]) * 0.62
                    top = r.uniform(0.069, 0.341)
                p = (x, y, top)
                leaf(
                    b,
                    p,
                    r.uniform(0, tau),
                    r.uniform(0.068, 0.129),
                    0.044,
                    r.uniform(-0.046, 0.092),
                    r.choice(PAINT[i]),
                )
    for i in range(3):
        with kit.mesh("MASTER", "Phlox " + str(i)) as b:
            for j in range(26):
                x, y = r.uniform(-0.26, 0.26), r.uniform(-0.255, 0.255)
                z = r.uniform(0.16, 0.334)
                head = (x, y, z)
                b.rod((x + 0.029, y - 0.015, -0.01), head, 0.0034, "leaf", 4)
                for k in range(7):
                    leaf(
                        b,
                        (x, y, z * (0.24 + 0.1 * k)),
                        k * 2.39,
                        r.uniform(0.075, 0.15),
                        0.031,
                        r.uniform(0.016, 0.073),
                        r.choice(["leaf", "olive", "spring", "shade"]),
                    )
                colour = r.choice(["violet", "peony", "eyewhite", "peony"]) if i != 2 else "violet"
                for k in range(5):
                    a = tau * k / 5
                    leaf(b, head, a, 0.037, 0.015, 0.016 + r.uniform(-0.008, 0.009), colour)
                b.cyl(x, y, z, 0.014, 0.008, "flax", 6)
    with kit.mesh("MASTER", "Sago palm") as b:
        b.cyl(0, 0, -0.03, 0.81, 0.16, "bark", 9, 0.12)
        for k in range(22):
            a = k * tau / 22 * 9.07
            u, v = cos(a), sin(a)
            length = r.uniform(0.81, 1.37)
            rise = r.uniform(0.23, 0.92)
            points = []
            for j in range(22):
                t = j / 21
                p = (length * u * t, length * v * t, 0.72 + sin(2.25 * t) * rise)
                points.append(p)
                if j > 3:
                    for sign in [-1, 1]:
                        leaf(
                            b,
                            p,
                            a + sign * 0.94,
                            0.21 * sin(0.85 * t * pi) + 0.042,
                            0.019,
                            -0.017 - 0.121 * t,
                            r.choice(["pine", "shade", "leaf"]),
                        )
            b.wire(points, 0.007, "pine", 4)


def plants(kit, r):
    def put(i, x, y, w, h):
        sz = (w, w * 0.955, h)
        kit.instance(BEDS, TOP[i], (x, y, 0.267), sz, r.random() * tau)

    for x, y, w, h in [
        (-8.4, 56.2, 2.31, 1.04),
        (-4.7, 52.78, 2.51, 1.13),
        (8.57, 57.4, 2.13, 1.02),
    ]:
        put(0, x, y, w, h)
    for i, x, y, w, h in [
        (1, -2.28, 48.26, 1.021, 0.61),
        (2, -2.05, 46.01, 1.018, 0.38),
        (1, -3.25, 44.41, 0.79, 0.55),
        (1, -3.64, 47.33, 1.27, 0.53),
        (1, -6.47, 45.67, 1.22, 0.7),
        (2, -6.99, 43.51, 1.25, 0.57),
        (1, -5.67, 43.36, 0.76, 0.31),
        (2, 7.18, 46.61, 1.16, 0.73),
        (2, 8.435, 47.56, 1.48, 0.74),
        (1, 6.961, 45.04, 1.022, 0.519),
        (1, 8.729, 43.05, 0.867, 0.538),
        (2, 9.557, 44.172, 0.89, 0.51),
        (1, 11.152, 42.671, 0.835, 0.371),
        (1, 11.38, 45.1, 1.19, 0.66),
        (1, 10.2, 48.5, 1.02, 0.55),
        (1, 10.507, 51.272, 1.326, 0.64),
        (2, 12.01, 52.861, 1.06, 0.649),
        (1, 12.913, 50.178, 0.721, 0.427),
        (1, 14.59, 47.581, 0.926, 0.564),
        (2, 15.51, 46.477, 0.878, 0.431),
        (1, 7.395, 52.44, 1.047, 0.63),
        (1, -1.45, 53, 1.011, 0.57),
        (1, 1.85, 51.11, 0.921, 0.577),
    ]:
        # The smaller bushes are clipped lower; stems reach the lawn.
        put(i, x, y, w, h)
    for x, y, w in [
        (-5.42, 44.296, 0.82),
        (-1.89, 50.388, 0.83),
        (7.91, 44.24, 0.95),
        (10.24, 46.62, 1.15),
    ]:
        kit.instance(BEDS, "Sago palm", (x, y, 0.27), w, r.random() * tau)
    # Annual flowers follow a shallow arc in front of the monolith.
    for k in range(-14, 15):
        for j in range(4):
            x = 2.4 + k * 0.454 + r.uniform(-0.11, 0.11)
            y = 41.24 + 0.472 * j + 0.028 * (x - 2.4) ** 2 + r.uniform(-0.1, 0.1)
            kit.instance(
                BEDS,
                "Phlox " + str(r.randrange(3)),
                (x, y, 0.285 if kit.info.get("edition", 0) >= 69 else 0.297),
                r.uniform(0.89, 1.23),
                r.random() * tau,
            )


def fans(kit, b, beds, r):
    for sign, p in zip((-1, 1), beds[1:]):
        inset = p.buffer(-0.24)
        b.solid(inset, 0.284, 0.679, "olive", "spring")

        def xy(a, y):
            return (2.6 + sign * a, y)

        for j in range(4):
            # Diagonal planting. Fill the entire fan in a sequence of colour bands.
            pair = (
                [(8, 80), (9, 114)],
                [(16, 79), (12, 119)],
                [(29, 81), (17, 120)],
                [(44, 83), (23, 119)],
            )
            (xa, ya), (xb, yb) = pair[j]
            sx = [(16, 79), (29, 81), (44, 83), (60, 86)][j]
            ex = [(12, 119), (17, 120), (23, 119), (50, 119)][j]
            strip = Polygon([xy(xa, ya), xy(*sx), xy(*ex), xy(xb, yb)]).intersection(inset)
            if strip.is_empty:
                continue
            name = ROW[j % 3 if j < 3 else 1]
            m = PAINT[j % 3 if j < 3 else 1][0]
            top = 0.724 + r.random() * 0.107
            b.solid(strip, 0.647, top, m, m)
            g = strip.buffer(-0.354)
            a, c, d, e = strip.bounds
            x = a + 0.521
            while x < d:
                y = c + 0.534
                while y < e:
                    if g.contains(Point(x, y)):
                        kit.instance(
                            BEDS,
                            name,
                            (
                                x + r.uniform(-0.106, 0.107),
                                y + r.uniform(-0.116, 0.116),
                                top - 0.245,
                            ),
                            (r.uniform(1.25, 1.51), r.uniform(1.23, 1.41), r.uniform(0.859, 1.12)),
                            r.uniform(-0.28, 0.28),
                        )
                    y += 1.42
                x += 1.433
        for ring in rings(inset):
            for a, c in segments(ring.coords):
                b.beam(a, c, 0.23, 0.079, 0.124, "granite")
        for j in range(4):
            x, y = xy(12 + 8.9 * j, 114.56 - 3.9 * j)
            if p.contains(Point(x, y)):
                kit.instance(BEDS, "Fringe", (x, y, 0.471), (0.969, 0.97, 0.61), r.uniform(0, tau))
        # Larger topiary alongside the entrance path.
        for j in range(5):
            x, y = xy(6.559, 84.95 + 6.998 * j)
            kit.instance(BEDS, "Box", (x, y, 0.037), (1.37, 1.62, 0.982), r.uniform(-0.153, 0.153))


def landscape(kit, beds, garden):
    r = Random(171114)
    masters(kit)
    carved = kit.info.get("edition", 0) >= 69
    if carved:
        from stone_cut import carve

        carve(kit)
    else:
        with kit.mesh(
            GROUP, "题名石 · 岩体", reference="HDU 02, 03, 06", basis="Surface and back inferred"
        ) as b:
            block(b)
        inscription(kit)
    with kit.mesh(GROUP, "花坛 · 台缘与碎步石", reference="HDU 02,03,06") as b:
        for p in beds:
            b.solid(p, 0.002, 0.286, "granite", "turf")
        b.ring(2.5, 48, 0.102, 15.526, 0.142, 0.197, "granite", 192)
        # A dotted path through the grass and the stepping stones behind the rock.
        for i in range(-25, 26):
            x = 2.54 + 0.561 * i
            y = 46.27 - 0.023 * (x - 2.6) ** 2 + 0.41 * sin(0.37 * x)
            if abs(x - 2.6) < 6 or abs(x - 2.6) > 9.99:
                b.box(x, y, 0.273, 0.177, 0.575, 0.053, "forestone", -0.032 * (2.6 - x))
        for x in [-1.35, 2.27, 5.914]:
            if carved:
                # Low swivel washers in HDU 03. Housings and tilt inferred.
                y = 46.916
                b.cyl(x, y, 0.278, 0.029, 0.113, "roofFelt")
                for hand in (-1, 1):
                    xx = x + hand * 0.083
                    b.box(xx, y, 0.296, 0.012, 0.043, 0.102, "alloy")
                    b.rod((xx, y, 0.383), (xx + hand * 0.014, y, 0.383), 0.016, "brushed")
                a, c = (x, y - 0.046, 0.349), (x, y + 0.043, 0.414)
                b.rod(a, c, 0.061, "roofFelt", 16, 0.078)
                b.rod(c, (x, y + 0.048, 0.418), 0.066, "lamp", 16)
                continue
            b.box(x, 46.916, 0.29, 0.18, 0.133, 0.189, "graphite")
            b.box(x, 46.992, 0.399, 0.143, 0.023, 0.069, "lamp")
        fans(kit, b, beds, r)
    plants(kit, r)
    if carved:
        # Reuse the seven clipped grass tufts from the student lawn.
        seed = Random(60269)
        patch = beds[0].buffer(-0.86)
        for j in range(-15, 10):
            for i in range(-14, 15):
                x = 2.45 + i + seed.uniform(-0.082, 0.082)
                y = 48.1 + j + seed.uniform(-0.082, 0.082)
                if not patch.contains(Point(x, y)) or (47.7 < y < 50.6 and -1.7 < x < 6.2):
                    continue
                kit.instance(
                    BEDS,
                    f"Bentgrass {seed.randrange(7)}",
                    (x, y, 0.286),
                    (1.083, 1.079, seed.uniform(0.83, 1.36)),
                    seed.randrange(4) * pi / 2 + seed.uniform(-0.089, 0.089),
                )
    # Existing path centre lines and side water channels remain open.
    for sign in (-1, 1):
        for j in range(11):
            garden.bush(3 + 5 * sign, 78 + j * 4, 1.07, "Laurel")
        if hasattr(kit, "rill"):
            continue
        for y in [167, 192, 227, 254]:
            for j in range(18):
                garden.bush(
                    3 + sign * (3.2 + 9.7 * j / 18),
                    y + 0.42 * j,
                    1.06,
                    "Photinia" if j % 5 else "Laurel",
                )
        for y in range(165, 270, 7):
            garden.bush(3 + 15 * sign, y, 1.59)
