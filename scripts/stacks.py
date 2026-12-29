"""Library revision from the 2024 orbit. The east service galleries and recessed north
elevation are readable. West return, mechanical plant, interiors and fastenings inferred.
"""

from math import atan, cos, pi, sin, sqrt, tau
from random import Random

from mesh import rings, segments
from reading_room import LAND
from shapely import Point, Polygon, box, union_all
from stacks_fit import (
    BACK,
    BAY,
    DEPTH,
    FRONT,
    GAP,
    REAR_HEAD,
    REAR_PITCH,
    SHAPE,
    SIDE,
    SLOT,
)

HALF, H, POD, PITCH, LOW, HEAD, SPAN, OZ, RADIUS, SAG = SHAPE
STONE = "peachstone"
DARK = "reveal"
WARM = "bookmetal"
SHADES = ("draped", "greyglass", "clearview", "ivoryglass", "blinds", "shutter", "glass3")
REF = "2024 local 0203 / HDU library25, 15 / Commons library26"
C = 3.0
BASE = 15.05
SOUTH = FRONT + 9.63
NORTH = FRONT + 20.62
ELEV = "21a · 书库塔楼 | Stacks"
PLANT = "21b · 设备露台 | Rooftops"


def front(x):
    return FRONT + SAG * (1 - (x / HALF) ** 2)


def glass(rng):
    return rng.choice(SHADES) if rng.random() > 0.064 else "lit"


def wall(b, side, shape, thickness, material=STONE, offset=0):
    """Build a perforated, solid vertical section in a local façade frame."""
    start = len(b.v)
    b.solid(shape, -thickness + offset, offset, material)
    for j in range(start, len(b.v)):
        x, z, out = b.v[j]
        b.v[j] = (*side.point(x, out), z)


def pane(b, side, u, width, base, height, rng, n=1, recess=0.303, material=None, rail=True):
    cell = width / n
    for j in range(n):
        x = u + (j + 0.5) * cell
        tint = material or glass(rng)
        side.box(x, -recess, base, cell + 0.034, 0.095, height, tint)
        side.box(x - cell / 2, -recess + 0.069, base - 0.034, 0.061, 0.092, height + 0.069, "zinc")
        if rail and j % 3 == 1:
            side.box(x, -recess + 0.062, base + height * 0.56, cell, 0.062, 0.058, "zinc")
    side.box(u + width, -recess + 0.065, base, 0.057, 0.092, height, "zinc")
    side.box(u + width / 2, -0.107, base - 0.046, width + 0.112, 0.342, 0.068, "alloy")
    side.box(u + width / 2, -0.128, base + height - 0.046, width + 0.084, 0.27, 0.056, "zinc")


def footprint():
    # Front crescent, a recess for the blue guardrails on each side, two
    # rectangular rear wings separated by a nearly full-height light slot.
    edge = [(C + x, front(x)) for x in (HALF * (2 * i / 44 - 1) for i in range(45))]
    pts = [
        (C + HALF, SIDE[0]),
        (C + HALF - 2.33, SIDE[0]),
        (C + HALF - 2.33, SIDE[1]),
        (C + HALF, SIDE[1]),
        (C + HALF, SIDE[2]),
        (C + BAY, SIDE[2]),
        (C + BAY, BACK),
        (C + GAP, BACK),
        (C + GAP, BACK - DEPTH),
    ]
    return Polygon(edge + pts + [(2 * C - x, y) for x, y in pts[::-1]])


def mass(kit, props, outline):
    with kit.mesh(LAND, "图书馆 · 双翼主楼", **props) as b:
        core = outline.buffer(-0.437, join_style=2).intersection(box(-50, FRONT + 7.35, 56, 576))
        if kit.info.get("edition", 0) >= 74:
            from library_porch import notch

            notch(b, core, H - 3.582)
        else:
            b.solid(core, -0.261, H - 3.582, "slate", "roof")
        slab = outline.buffer(-0.018, join_style=2)
        b.solid(slab, H - 3.59, H - 3.27, STONE, "tar")
        cap = outline.difference(outline.buffer(-0.327, join_style=2))
        if kit.info.get("edition", 0) >= 74:
            # Run the developed stone skin through to the coping. Cut the
            # exposed return back behind it, leaving a buried joint and no
            # separate, nearly coplanar parapet at the top of the south wall.
            lip = [
                (C + x, front(x) + 0.405) for x in (HALF * (i / 22 - 1) for i in range(45))
            ]
            cap = cap.difference(
                Polygon([(C - HALF, FRONT - 0.5), *lip, (C + HALF, FRONT - 0.5)])
            )
        b.solid(cap, H - 3.3, H, STONE, "cap")
        trim = outline.buffer(0.053, join_style=2).difference(outline.buffer(-0.355, join_style=2))
        b.solid(trim, H - 0.067, H + 0.032, "alloy")
        for ring in rings(outline.buffer(-0.319, join_style=2)):
            for p, q in segments(ring.coords):
                b.beam(p, q, H - 3.275, 0.052, 3.133, "chalk")
        # A raised ledge behind the glazed returns, open to the sky on the east and west.
        for k in [-1, 1]:
            x = C + k * (HALF - 1.134)
            for j in range(9):
                level = LOW + j * PITCH - 1.91
                b.box(
                    x, sum(SIDE[:2]) * 0.5, level - 0.26, 2.419, SIDE[1] - SIDE[0] + 0.058, 0.281, STONE
                )
            b.box(x, sum(SIDE[:2]) * 0.5, H - 3.941, 2.387, SIDE[1] - SIDE[0] + 0.08, 0.68, STONE)
            b.box(x, sum(SIDE[:2]) * 0.5, H - 3.259, 2.404, SIDE[1] - SIDE[0] + 0.07, 0.059, "slate")


def returns(kit, rng):
    for k in [-1, 1]:
        with kit.mesh(
            ELEV,
            "书库 · " + ("东立面和检修廊" if k == 1 else "西面推断与检修廊"),
            basis="0203_1537" if k == 1 else "HDU 15 + inferred from east",
        ) as b:
            X = C + k * HALF
            # The return starts at the back of the curved façade. Otherwise
            # its square toe projects in front of the arc at both corners.
            Y0 = FRONT + (0.405 if kit.info.get("edition", 0) >= 74 else 0)
            Y1 = SIDE[0]
            side = b.frame((X, Y0), (X, Y1)) if k == 1 else b.frame((X, Y1), (X, Y0))

            def u(y):
                return y - Y0 if k == 1 else Y1 - y

            holes = []
            for j in range(9):
                z = LOW + PITCH * j
                a, c = sorted((u(SOUTH), u(NORTH)))
                z0, z1 = z - 0.879, z + 0.892
                if j == 8:
                    z0 -= 0.029
                    z1 += 0.863
                holes.append(box(a, z0, c, z1))
                pane(b, side, a, c - a, z0, z1 - z0, rng, 11, 0.321 if j < 8 else 0.418)
                if j == 8:
                    side.box((a + c) * 0.5, -0.23, z1 - 1.08, c - a, 0.38, 1.08, DARK)
                for off in (-0.361, 0.563):
                    mid = u(FRONT + 7.822)
                    holes.append(box(mid - 0.249, z + off, mid + 0.249, z + off + 0.301))
                    side.box(mid, -0.21, z + off, 0.51, 0.051, 0.317, "shutter")
                    for t in range(3):
                        side.box(
                            mid, -0.083, z + off + 0.081 * t + 0.042, 0.51, 0.155, 0.025, "railgrey"
                        )
            wall(b, side, box(0, -0.132, side.length, H - 2.871).difference(union_all(holes)), 0.51)
            for y in SIDE[:2]:
                b.box(
                    X - 1.154 * k,
                    y + (-0.158 if y == SIDE[0] else 0.158),
                    -0.14,
                    2.414,
                    0.327,
                    H - 2.776,
                    STONE,
                )
            b.box(
                X - 2.348 * k, (SIDE[0] + SIDE[1]) * 0.5, 0, 0.247, SIDE[1] - SIDE[0], H - 3.447, DARK
            )
            for j in range(9):
                z = LOW + j * PITCH
                mid = (SIDE[0] + SIDE[1]) * 0.5
                sill = z - 1.914
                b.box(X - 2.172 * k, mid, sill, 0.12, 4.461, 3.028, "greyglass" if j % 3 else "glass3")
                for dy in [-2.107, -1.039, 0, 1.039, 2.107]:
                    b.box(X - 2.056 * k, mid + dy, sill, 0.129, 0.071, 3.157, "zinc")
                b.box(X - 2.071 * k, mid, sill + 1.963, 0.108, 4.312, 0.061, "zinc")
                b.box(X - 1.202 * k, mid, sill + 3.058, 2.316, 4.556, 0.923, STONE)
                if j < 2:
                    continue
                # Turquoise painted brackets forming nested rectangles in the guardrail.
                rail = X - 0.177 * k
                for line in [0.162, 1.114]:
                    b.box(rail, mid, sill + line, 0.062, 4.556, 0.054, "searail")
                for n in range(5):
                    y = mid + (n - 2) * 0.849
                    b.box(rail, y - 0.391, sill, 0.066, 0.048, 1.151, "searail")
                    b.box(rail, y + 0.391, sill, 0.066, 0.048, 1.151, "searail")
                    for at in (-0.201, 0.201):
                        b.box(rail, y + at, sill + 0.329, 0.057, 0.034, 0.789, "searail")
                    for t in [0.357, 0.687, 0.966]:
                        b.box(rail, y, sill + t, 0.066, 0.431, 0.041, "searail")
            b.box(
                X - 0.267 * k,
                (SIDE[1] + SIDE[2]) * 0.5,
                -0.152,
                0.536,
                SIDE[2] - SIDE[1],
                H - 2.788,
                STONE,
            )
            # Slender window on the turn to the north facade.
            low, high = sorted([X, C + k * (BAY - 0.36)])
            dx = high - low
            turn = b.frame((high, SIDE[2]), (low, SIDE[2]))
            slots = []
            for j in range(9):
                z = LOW + j * PITCH
                start = 0.157 if k < 0 else dx - 1.852
                slots.append(box(start, z - 1.243, start + 1.59, z + 1.376))
                pane(b, turn, start, 1.59, z - 1.24, 2.625, rng, 2, material="glass3")
                for t in [0.523, 0.736, 0.981]:
                    turn.box(start + 0.79, -0.055, z - 1.25 + t, 1.628, 0.041, 0.037, "searail")
            wall(b, turn, box(-0.01, 1.27, dx, H - 3.23).difference(union_all(slots)), 0.455)
            b.box(
                C + k * (BAY - 0.205),
                (SIDE[2] + BACK) * 0.5,
                1.412,
                0.452,
                BACK - SIDE[2] + 0.044,
                H - 4.32,
                STONE,
            )


def north(kit, rng):
    with kit.mesh(ELEV, "书库 · 北侧凹槽与两翼竖窗", reference="Local 0203_2334, 2697, 2987") as b:
        for k in [-1, 1]:
            edge = sorted([C + k * GAP, C + k * BAY])
            side = b.frame((edge[1], BACK), (edge[0], BACK))
            holes = []
            for j in range(9):
                z = REAR_HEAD - j * REAR_PITCH
                for i, (u, width) in enumerate(zip(SLOT, [1.024, 2.307, 1.039])):
                    centre = edge[1] - (C + u * k)
                    lo = centre - width / 2
                    holes.extend(
                        [
                            box(lo, z - 2.814, lo + width, z - 1.113),
                            box(lo, z - 0.174, lo + width, z + 0.174),
                        ]
                    )
                    pane(
                        b, side, lo, width, z - 2.814, 1.701, rng, 2 if i == 1 else 1, 0.327, rail=False
                    )
                    pane(b, side, lo, width, z - 0.174, 0.348, rng, 1, 0.338, "shutter")
                    if j % 4 == 0 and i == 1:
                        side.box(centre, -0.084, z - 1.1, width + 0.196, 0.59, 0.044, "pewter")
            wall(
                b,
                side,
                box(-0.014, 1.214, side.length + 0.016, H - 3.186).difference(union_all(holes)),
                0.452,
            )
            b.box(
                C + k * (GAP + 0.193), BACK - DEPTH * 0.5, 1.134, 0.395, DEPTH + 0.067, H - 4.235, STONE
            )
        face = b.frame((C + GAP, BACK - DEPTH), (C - GAP, BACK - DEPTH))
        holes = []
        for j in range(9):
            z = REAR_HEAD - j * REAR_PITCH
            holes.append(box(-0.02, z - 2.828, 2 * GAP + 0.02, z + 0.073))
            pane(b, face, 0, GAP * 2, z - 2.847, 2.936, rng, 6, 0.271, "greyglass")
            for i in range(7):
                face.box(i * GAP / 3, -0.018, z - 2.824, 0.032, 0.04, 1.091, "steel")
            for off in (0.274, 0.587, 1.122):
                face.box(GAP, -0.017, z - 2.821 + off, GAP * 2, 0.071, 0.044, "steel")
        wall(b, face, box(0, 0, 2 * GAP, H - 3.21).difference(union_all(holes)), 0.521)


def front_wall(kit, rng):
    revised = kit.info.get("edition", 0) >= 74
    # Develop alcoves in XZ then sweep both front and back surfaces through the curve.
    # Positive depth is into the building. With the inverted extrusion axis the
    # transformation is right-handed. Every jamb, reveal and opening has a return.
    def skin(b, poly, d0, d1, m):
        if poly.is_empty:
            return
        x0, z0, x1, z1 = poly.bounds
        n = max(1, round((x1 - x0) / 0.779))
        start = len(b.v)
        for i in range(n):
            q = poly.intersection(
                box(x0 + (x1 - x0) * i / n, z0 - 0.02, x0 + (x1 - x0) * (i + 1) / n, z1 + 0.02)
            )
            b.solid(q, -d1, -d0, m)
        for j in range(start, len(b.v)):
            u, z, d = b.v[j]
            b.v[j] = C + u, front(u) - d, z

    def strip(b, x0, x1, z, out, w, h, m, cell=0.838):
        n = max(1, round((x1 - x0) / cell))
        for j in range(n):
            u = x0 + (x1 - x0) * j / n
            v = x0 + (x1 - x0) * (j + 1) / n
            b.beam((C + u, front(u) + out), (C + v, front(v) + out), z, w, h, m)

    holes = []
    bays = []
    for j in range(9):
        z = LOW + j * PITCH
        for k in [-1, 1]:
            if j < 7:
                a, c = sorted([k * 0.288, k * 2.316])
                holes.append(box(a, z - 1.379, c, z + 1.443))
            for x0, x1 in [(3.11 if j < 7 else 4.325, HALF * 0.826), (HALF * 0.853, HALF * 0.925)]:
                a, c = sorted([k * x0, k * x1])
                holes.append(box(a, z - 0.871, c, z + 0.885))
                bays.append((a, c, z))
    radius = RADIUS
    if revised:
        from library_porch import RIM

        radius = RIM
    cut = union_all(
        [*holes, Point(0, OZ).buffer(radius - 0.61, quad_segs=48), box(-SPAN, -0.9, SPAN, HEAD)]
    )
    attrs = {"arc_courses": True} if revised else {}
    with kit.mesh(ELEV, "馆藏区 · 弧面石材与洞口", reference=REF, **attrs) as b:
        top = H - 0.047 if revised else H - 3.092
        skin(b, box(-HALF, -0.133, HALF, top).difference(cut), 0, 0.405, STONE)
        if not revised:
            for sign in [-1, 1]:
                x = C + SPAN * sign
                y = front(SPAN)
                b.box(x + sign * 0.22, (y + FRONT + 8.44) * 0.5, 0, 0.45, FRONT + 8.44 - y, HEAD, STONE)
                b.box(x + sign * (HALF - SPAN) * 0.5, FRONT + 7.23, 0, HALF - SPAN, 0.511, HEAD, DARK)
            skin(b, box(-SPAN, HEAD, SPAN, HEAD + 0.533), 0.388, 6.74, DARK)
            for i in range(15):
                u = (i - 7) * 1.919
                b.beam(
                    (C + u, front(u) + 0.344), (C + u, FRONT + 6.922), HEAD - 0.015, 0.03, 0.032, "oxideink"
                )
                if i % 2 == 1:
                    b.cyl(C + u, FRONT + 5.464, HEAD - 0.112, 0.112, 0.141, "brushed", 18)
                    b.cyl(C + u, FRONT + 5.464, HEAD - 0.124, 0.036, 0.109, "lamp", 16)
    with kit.mesh(ELEV, "馆藏区 · 九层窗带与内凹走廊", reference=REF) as b:
        for a, c, z in bays:
            n = max(1, round((c - a) / 1.061))
            tint = glass(rng)
            for k in range(n):
                u = a + (c - a) * k / n
                v = a + (c - a) * (k + 1) / n
                if rng.random() < 0.368:
                    tint = glass(rng)
                if revised and c - a > 7:
                    strip(b, u - 0.009, v + 0.009, z - 0.91, 0.445, 0.016, 1.844, "classGlass", cell=1.18)
                else:
                    strip(b, u - 0.012, v + 0.012, z - 0.91, 0.466, 0.128, 1.844, tint)
                strip(b, u - 0.023, u + 0.026, z - 0.91, 0.375, 0.094, 1.84, "zinc")
                if k % 4 == 1:
                    strip(b, u, v, z + 0.316, 0.354, 0.083, 0.056, "steel")
                if k % 7 == 3:
                    strip(b, u + 0.052, v - 0.071, z - 0.254, 0.31, 0.045, 0.054, "silver")
            if revised:
                strip(b, c - 0.036, c + 0.017, z - 0.91, 0.375, 0.094, 1.84, "zinc")
            strip(b, a, c, z - 0.886, 0.172, 0.52, 0.083, "alloy")
            strip(b, a, c, z + 0.835, 0.257, 0.377, 0.067, "zinc")
        for j in range(7):
            z = LOW + j * PITCH
            skin(b, box(-2.74, z - 1.69, 2.74, z - 1.364), 0.388, 4.198, STONE)
            skin(b, box(-2.61, z - 1.379, 2.61, z + 1.462), 2.526, 2.69, "glass3")
            for i in range(-2, 3):
                b.box(C + i, front(i) + 2.487, z - 1.377, 0.066, 0.109, 2.866, "zinc")
            for k in (-1, 1):
                x = k * 2.316
                b.box(C + x, front(x) + 1.421, z - 1.385, 0.141, 2.321, 2.854, DARK)
                for i in range(4):
                    u = k * (0.346 + i * 0.613)
                    b.cyl(C + u, front(u) + 0.189, z - 1.383, 1.124, 0.026, "steel", 8)
                for i in range(4):
                    strip(
                        b,
                        k * 0.288,
                        k * 2.322,
                        z - 0.297 - i * 0.247,
                        0.184,
                        0.066,
                        0.057 if i == 0 else 0.032,
                        "alloy",
                    )
    if revised:
        from library_porch import oculus
        from library_gallery import gallery

        gallery(kit, bays, strip)

        oculus(kit, skin, strip)
        return
    with kit.mesh(ELEV, "圆窗 · 分块石环、楼板和退进玻璃", reference=REF) as b:
        outer = Point(0, OZ).buffer(RADIUS, quad_segs=48)
        mid = Point(0, OZ).buffer(RADIUS - 0.721, quad_segs=48)
        skin(b, outer.difference(mid), -0.296, 0.432, STONE)
        skin(b, mid.difference(Point(0, OZ).buffer(RADIUS - 0.883, quad_segs=48)), 0.409, 1.668, DARK)
        skin(b, Point(0, OZ).buffer(RADIUS - 0.733, quad_segs=48), 1.596, 1.721, "clearview")
        for i in range(-3, 4):
            u = i * 1.026
            w = sqrt((RADIUS - 0.746) ** 2 - u * u)
            strip(b, u - 0.041, u + 0.041, OZ - w, 1.507, 0.148, 2 * w, "zinc")
            strip(b, -w, w, OZ + u, 1.503, 0.142, 0.083, "zinc")
        for dz in (0.476, -1.536):
            w = sqrt((RADIUS - 0.765) ** 2 - dz * dz)
            strip(b, -w, w, OZ + dz, 1.185, 0.749, 0.217, "alloy")
            for n in range(4):
                strip(b, -w, w, OZ + dz + 0.342 + 0.251 * n, 0.895, 0.042, 0.032, "steel")
            for n in range(-3, 4):
                if abs(n) > w - 0.04:
                    continue
                b.cyl(C + n, front(n) + 0.891, OZ + dz + 0.202, 0.891, 0.017, "silver", 8)
        for i in range(32):
            a = tau * i / 32

            def joint(r):
                x = r * cos(a)
                return C + x, front(x) - 0.302, OZ + r * sin(a)

            b.rod(joint(RADIUS - 0.728), joint(RADIUS), 0.014, "bronzed", 6)


def canopy(kit, g):
    """The map contains the extents of both wings and the curved rear terrace."""
    rng = Random(10075)
    with kit.mesh(
        LAND,
        "阅览裙楼 · 窗廊和屋顶绿坪",
        reference=REF,
        basis="w502268388, rear curve and service deck from 0203",
    ) as b:
        b.solid(g, -0.202, BASE - 0.13, STONE, "cap")
        rear = g.intersection(box(-80, BACK - 0.3, 80, 600))
        turf = g.difference(rear).buffer(-0.359, join_style=2)
        b.solid(turf, BASE - 0.152, BASE + 0.031, "soil", "greenroof")
        b.solid(rear, BASE - 0.176, BASE + 0.025, "cap", "rooftile")
        for i in range(-5, 6):
            x = C + i * 5.38
            b.plane(box(x - 0.149, BACK, x + 0.149, 592).intersection(rear), BASE + 0.031, "jade")
        for j in range(6):
            y = BACK + 0.157 + j * 5.263
            b.plane(box(-41, y - 0.13, 44, y + 0.13).intersection(rear), BASE + 0.032, "jade")
        for ring in rings(g):
            for a, d in segments(ring.coords):
                side = b.frame(a, d)
                w = side.length
                if w < 0.125:
                    continue
                side.box(w / 2, -0.132, BASE - 0.18, w, 0.367, POD - BASE + 0.18, STONE)
                side.box(w / 2, -0.123, POD, w + 0.026, 0.409, 0.072, "cap")
                if min(a[1], d[1]) < 556:
                    n = max(1, round(w / 2.074))
                    for j in range(n):
                        side.box(j * w / n, -0.472, POD - 0.91, 0.044, 0.042, 1.71, "steel")
                    for i in range(5):
                        side.box(w / 2, -0.48, POD + 0.132 + i * 0.145, w, 0.019, 0.027, "steel")
                if w < 3.7:
                    continue
                gaps = max(1, round((w - 1.234) / 3.79))
                cell = (w - 1.234) / gaps
                for i in range(gaps):
                    u = 0.617 + (i + 0.5) * cell
                    if min(a[1], d[1]) < 532 and abs(side.point(u, 0)[0] - C) < HALF + 1.62:
                        continue
                    pane(
                        b,
                        side,
                        u - cell * 0.311,
                        cell * 0.622,
                        1.151,
                        5.736,
                        rng,
                        2,
                        -0.032,
                        material="glass3",
                        rail=True,
                    )
                    for dz in (4.264, 5.141, 6.291):
                        side.box(u, 0.136, dz, 0.622 * cell, 0.133, 0.081, "alloy")
                    for offset in (-1, 1):
                        side.box(u + 0.315 * cell * offset, 0.18, 1.04, 0.115, 0.42, 6.036, DARK)
                    side.box(u, 0.182, 6.97, cell * 0.761, 0.459, 0.173, "alloy")
                    pane(
                        b,
                        side,
                        u - cell * 0.34,
                        cell * 0.68,
                        8.93,
                        3.72,
                        rng,
                        2,
                        -0.032,
                        material="greyglass",
                        rail=True,
                    )
                    side.box(u, 0.243, 8.844, 0.27, 0.595, 3.986, STONE)
                    side.box(u, 0.23, 11.874, cell * 0.657, 0.551, 0.169, "alloy")
                    side.box(u, 0.318, 12.659, cell * 0.71, 0.642, 0.182, "plinth")
                    side.box(u, 0.234, 8.823, cell * 0.727, 0.55, 0.157, DARK)
        for k in (-1, 1):
            x = C + 53.773 * k - 0.143
            b.box(x, 533.4, -0.21, 8.36, 8.479, POD + 1.083, STONE)
            b.box(x, 533.4, POD + 0.853, 8.39, 8.51, 0.046, "tar")
            for dx in (-4.08, 4.08):
                b.box(x + dx, 533.4, POD + 0.88, 0.199, 8.481, 0.124, "cap")
            for dy in (-4.14, 4.14):
                b.box(x, 533.4 + dy, POD + 0.88, 8.382, 0.195, 0.124, "cap")
            for z, w, height in [(2.34, 1.263, 5.295), (9.585, 2.804, 2.086)]:
                b.box(x, 529.13, z, w, 0.117, height, "greyglass")
                for j in (-1, 0, 1):
                    b.box(x + 0.49 * w * j, 529.042, z, 0.083, 0.097, height, "zinc")
                b.box(x, 529.019, z + height * 0.49, w, 0.077, 0.064, "steel")
                b.box(x, 529.053, z, height * 0.01 + w + 0.183, 0.311, 0.093, "plinth")
            for j in range(4):
                a = pi / 4 + j * pi / 2
                b.cyl(
                    x + 3.31 * cos(a), 533.4 + 3.31 * sin(a), POD + 0.868, 0.241, 0.203, "railgrey", 14
                )
        for k in (-1, 1):
            # Street-facing, narrow box visible on the edge of each green wing.
            x = C + 47.919 * k
            b.box(x, 535, BASE + 0.02, 1.211, 5.576, 0.894, STONE)
            b.box(x, 535, BASE + 0.891, 1.263, 5.653, 0.126, "cap")
            for j in range(3):
                b.cyl(
                    C + k * (42.33 - 5.17 * j),
                    537.25 + j * 2.24,
                    BASE + 0.01,
                    0.076,
                    0.399,
                    "slate",
                    20,
                )


def plant(kit):
    with kit.mesh("MASTER", "Library · condenser") as b:
        for k in (-1, 1):
            b.box(k * 0.516, 0, -0.036, 0.096, 1.322, 0.232, "steel")
        b.box(0, 0, 0.192, 1.22, 0.922, 1.55, "enamel")
        b.box(0, 0, 1.734, 1.245, 0.949, 0.066, "alloy")
        b.cyl(0, 0, 1.795, 0.019, 0.394, "inkbike", 24)
        for j in (0.14, 0.28, 0.388):
            b.ring(0, 0, 1.82, j, 0.012, 0.022, "zinc", 18)
        for j in range(-5, 6):
            for k in (-1, 1):
                b.box(0, 0.468 * k, 0.968 + j * 0.12, 1.06, 0.018, 0.087, "railgrey")
        for k in (-1, 1):
            b.box(0.618 * k, 0, 0.916, 0.049, 0.862, 0.811, "chalk")
    with kit.mesh(
        PLANT, "北台 · 机阵与汇管", reference="0203_2044 · service connections inferred"
    ) as b:
        for j in range(3):
            y = BACK + 4.45 + 2.882 * j
            b.box(C - 4, y, BASE + 0.007, 15.452, 1.739, 0.194, "plinth")
            for i in range(11):
                x = C - 4 + (i - 5) * 1.316
                kit.instance(PLANT, "Library · condenser", (x, y, BASE + 0.199), 1, 0)
                b.cyl(x, y + 0.724, BASE + 0.322, 0.515, 0.091, "silver", 10)
                b.rod((x, y + 0.724, BASE + 0.815), (x, y + 0.45, BASE + 0.86), 0.091, "alloy", 10)
            b.rod(
                (C - 11.48, y + 0.724, BASE + 0.352),
                (C + 5.54, y + 0.724, BASE + 0.352),
                0.153,
                "alloy",
                16,
            )
        for s in (-1, 1):
            x = C + s * 0.217 + 5.373
            b.rod((x, BACK + 0.22, BASE + 0.341), (x, BACK + 11.145, BASE + 0.341), 0.151, "alloy", 16)
            for i in range(9):
                b.cyl(x, BACK + 0.89 + 1.161 * i, BASE + 0.021, 0.255, 0.094, "bronzed", 10)
            for j in range(3):
                kit.instance(
                    PLANT,
                    "Library · condenser",
                    (C + s * (HALF + 1.043), FRONT + 9.49 + j * 1.39, BASE + 0.037),
                    0.768,
                    s * pi / 2,
                )
        b.box(C + 11.442, BACK + 1.363, BASE - 0.021, 5.491, 2.374, 0.579, "slate")
        for j in range(20):
            b.box(
                C + 11.44 + 0.255 * (j - 9.5), BACK + 1.35, BASE + 0.56, 0.135, 2.274, 0.063, "inkbike"
            )
    with kit.mesh(PLANT, "塔顶 · 压顶、设备及检修通道", reference="Local 0203_2697,2987") as b:
        level = H - 3.267
        for k in [-1, 1]:
            x = C + HALF * k
            b.box(C + k * 10.703, FRONT + 14.341, level - 0.018, 17.282, 11.396, 0.072, "slate")
            for j in range(6):
                b.box(
                    C + k * 10.703,
                    FRONT + 9.043 + 2.103 * j,
                    level + 0.053,
                    17.336,
                    0.088,
                    0.021,
                    "railgrey",
                )
            b.box(x - 1.455 * k, FRONT + 8.216, level - 0.012, 0.912, 6.247, 0.375, "alloy")
            b.box(x - 1.458 * k, FRONT + 5.101, level + 0.287, 1.126, 0.672, 1.073, "chalk")
            b.cyl(x - 0.194 * k, SIDE[0] - 0.318, H - 0.264, 2.784, 0.026, "steel", 8, 0.017)
        # Three compact blue service housings are visible above the northern recess.
        for i in range(3):
            y = BACK - 6.59 - 3.32 * i
            b.box(C - 4.444, y, level - 0.03, 4.156, 3.204, 0.549, "plinth")
            b.box(C - 4.444, y, level + 0.513, 3.566, 2.963, 2.619, "plantblue")
            for x in (C - 6.28, C - 2.61):
                b.box(x, y, level + 0.524, 0.143, 3.325, 2.719, "alloy")
                b.cyl(x, y, level + 2.967, 0.944, 0.086, "bronzed", 12)
            b.cyl(C - 4.444, y, level + 3.123, 0.22, 1.302, "steel", 32)
            b.cyl(C - 4.444, y, level + 3.329, 0.04, 1.178, "inkbike", 32)
            for j in range(13):
                a = tau * j / 13
                b.beam(
                    (C - 4.444, y),
                    (C - 4.444 + 1.182 * cos(a), y + 1.182 * sin(a)),
                    level + 3.356,
                    0.04,
                    0.058,
                    "steel",
                )
        for x in (C - 7.224, C - 1.592):
            b.rod(
                (x, BACK - 15.2, level + 1.183),
                (x, BACK - 4.229, level + 1.183),
                0.227,
                "aluminium",
                16,
            )
            for j in range(4):
                b.cyl(x, BACK - 15 + j * 3.4, level + 0.009, 1.224, 0.161, "silver", 12)
        for i in range(19):
            b.box(C + 2.793, BACK - 5.13 - i * 1.196, level - 0.002, 1.24, 1.067, 0.068, "concrete")
        for i in range(5):
            b.box(C + 9.67, FRONT + 21.662 + i * 2.063, level + 0.021, 2.576, 1.352, 0.265, "railgrey")


def vestibule(kit):
    if kit.info.get("edition", 0) >= 74:
        from library_porch import vestibule as revised

        return revised(kit)
    rng = Random(8481)
    with kit.mesh(
        LAND,
        "南廊 · 扇阶与挑檐",
        reference=REF,
        basis="Arc steps visible, interior arrangement inferred",
    ) as b:
        # The front lips of the steps follow a shallow crescent, with sloping
        # ends meeting the two wings instead of spanning across the façade.
        def edge(r, t):
            half = 20.307 - 5.682 * r
            d = FRONT - 5.74 + 9.046 * r
            extra = max(0, abs(t) - 0.747) * 4.616
            return C + t * half, d + 1.117 * (1 - t * t) + extra

        n = 18
        top = 3.037
        for i in range(n):
            h = 0.099 + (top - 0.099) * (i + 1) / n
            r0 = i / n
            r1 = (i + 1) / n
            a = [edge(r0, 2 * j / 44 - 1) for j in range(45)]
            c = [edge(r1, 2 * j / 44 - 1) for j in range(45)]
            step = Polygon(a + c[::-1]).buffer(0)
            b.solid(step, 0.071, h - 0.038, "riser")
            b.solid(step.buffer(0.016), h - 0.043, h, "riser", "steps")
            for p, q in segments(a):
                b.beam(p, q, h - 0.002, 0.041, 0.007, "plinth")
            for j in range(14):
                b.beam(a[3 * j + 2], c[3 * j + 2], h - 0.005, 0.014, 0.007, "ash")
        topedge = [edge(1, 2 * j / 44 - 1) for j in range(45)]
        b.solid(
            Polygon(topedge + [(C + SPAN, FRONT + 7.423), (C - SPAN, FRONT + 7.423)]),
            0.074,
            top,
            "steps",
            "greycourse",
        )
        for s in (-1, 1):
            x = C + 6.974 * s
            b.box(x, FRONT + 4.639, top - 0.015, 1.296, 1.534, HEAD - top + 0.059, STONE)
            b.box(x, FRONT + 4.639, top, 1.379, 1.58, 0.246, DARK)
            for t in [4.53, 11.42]:
                px = C + t * s
                py = FRONT + 4.224
                b.cyl(px, py, top - 0.057, 0.611, 0.39, "castiron", 16, 0.546)
                b.cyl(px, py, top + 0.541, 0.085, 0.58, "alloy", 16)
                b.cyl(px, py, top + 0.62, 0.033, 0.524, "soil", 24)
                kit.instance(
                    "53 · 灌木 | Understorey", "Sago palm", (px, py, top + 0.615), 1.09, s * 0.79
                )
        # A second set of steps is visible within the shadow of the lintel.
        for i in range(6):
            z = top + (i + 1) * 0.145
            b.box(C, FRONT + 5.261 + i * 0.313, top - 0.045, 27.361, 0.315, z + 0.044 - top, "riser")
            b.box(C, FRONT + 5.247 + i * 0.313, z - 0.03, 27.399, 0.34, 0.035, "greycourse")
        floor = top + 0.874
        b.box(C, FRONT + 7.371, top - 0.012, 28.361, 1.18, 0.89, "greycourse")
        for i in range(-10, 11):
            u = C + 1.368 * i
            b.box(
                u,
                FRONT + 7.233,
                floor,
                1.39,
                0.113,
                HEAD - floor,
                glass(rng) if abs(i) > 3 else "clearview",
            )
            b.box(u - 0.685, FRONT + 7.134, floor, 0.083, 0.163, HEAD - floor, "bronze")
        for j in range(4):
            b.box(C, FRONT + 7.1, floor + 2.21 * j, 28.807, 0.207, 0.101, "bronze")
        for j in range(-2, 3):
            x = C + j * 5.132
            b.box(x, FRONT + 7.072, floor, 3.787, 0.095, 2.861, "greyglass")
            b.box(x, FRONT + 6.889, floor + 2.852, 3.972, 0.557, 0.264, "silver")
            for i in (-1, 0, 1):
                b.box(x + i * 1.89, FRONT + 6.98, floor, 0.092, 0.14, 2.878, "aluminium")
            for sign in (-1, 1):
                b.cyl(x + sign * 0.169, FRONT + 6.84, floor + 0.54, 1.431, 0.026, "alloy", 9)
    from inscriptions import reading

    for i in range(3):
        x = (i - 1) * 4.72
        reading(kit, LAND, i, (C + x, front(x) - 0.021, 14.046), atan(-2 * SAG * x / HALF**2))


def build(kit, f, t):
    outline = footprint()
    rng = Random(24561)
    mass(kit, t, outline)
    returns(kit, rng)
    north(kit, rng)
    front_wall(kit, rng)
    vestibule(kit)
    # The low original building keeps the verified OSM extents. Do not add
    # another floor underneath the entrance or seal the outdoor loggias.
    foot = f.g.intersection(box(-80, 530.29, 80, 600)).difference(outline.buffer(-0.218, join_style=2))
    canopy(kit, foot)
    plant(kit)
    from reading_room import surroundings

    surroundings(kit, rng, C)
