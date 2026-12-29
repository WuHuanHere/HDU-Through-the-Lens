"""South gallery, HDU stacks. Exterior forms from 0203, library25 and library26.

All distances are local estimates. Keep the fitted wall, lintel, roof and eye
centre. Behind the entrance, all rooms and hardware remain conjectural.
"""

from math import atan, atan2, cos, hypot, sin, sqrt, tau
from random import Random

from mesh import segments
from shapely import LineString, Point, Polygon, box
from stacks import (
    DARK,
    ELEV,
    FRONT,
    HALF,
    HEAD,
    LAND,
    OZ,
    SAG,
    SPAN,
    STONE,
    C,
    footprint,
    front,
)

REF = "Local 0203 14/449/667, cross-check 304/521. HDU library25 and Commons library26."
N = 13
# 0203 high-resolution endpoints of the dressed stone. Keep the original
# fitted centre. The older calibration measures the ring nearer its midline.
RIM = 4.705
# (setback from the curved wall, clear radius). The visible break between
# two bands of stone is also apparent in the oblique 0449 and 0667 views.
REVEAL = ((-0.254, 3.952), (0.472, 3.40), (1.449, 3.34))
ASHLAR = "oculusAshlar"
GROUND = 0.095
RISE = 0.165
LANDING = GROUND + N * RISE
LEVEL = LANDING + N * RISE
MOUTH = 13.06
RETURN = 528.57
PIER = 6.91
SILL = 537.48
WIDTH = 4.16
DOORS = ((-8.08, 3.91), (0.0, WIDTH), (8.08, 3.91))
POTS = (6.91, 11.59)
POT_Y = 529.69
APEX = 524.815
RUN = 0.353
UPPER = 530.945
INNER_RUN = 0.321

# Local estimates from truss projections. The inner pair flank the steps on
# the paved forecourt, the wider pair stand in the reading garden.
LAMPS = {
    "west_outer": (-33.24, 503.29),
    "west_inner": (-22.8, 515.69),
    "east_inner": (28.7, 516.0),
    "east_outer": (38.85, 503.85),
}
BRACKET = 12.16
LANTERN = "书苑 · 广场投光灯"


def squares(kit, roads, paving, water, solids):
    """Replace two generic street proposals and the old entrance pair.

    Keep the site-wide proposal sequence stable. Determine attachment and
    setbacks on the actual plane before inserting the four mast instances.
    """
    from shapely import union_all

    old = [
        row
        for row in kit.info["instances"]
        if row[1] == "Twin light" and 496 < row[2][1] < 499 and 23 < abs(row[2][0]) < 32
    ]
    assert len(old) == 2
    for row in old:
        kit.info["instances"].remove(row)
    kit.info["lights"] = [
        p
        for p in kit.info["lights"]
        if all(hypot(p[0] - row[2][0], p[1] - row[2][1]) > 0.05 for row in old)
    ]
    with kit.mesh("MASTER", LANTERN, reference=REF) as b:
        b.cyl(0, 0, -0.052, 0.126, 0.295, "greycourse", 24)
        b.cyl(0, 0, 0.067, 0.044, 0.243, "zinc", 24)
        b.cyl(0, 0, 0.08, BRACKET, 0.119, "alloy", 16, 0.069)
        for j in range(8):
            a = j * tau / 8
            b.cyl(0.195 * cos(a), 0.195 * sin(a), 0.1, 0.052, 0.022, "steel", 6)
        b.cyl(0, 0, BRACKET, 0.856, 0.082, "silver", 14)
        b.cyl(0, 0, BRACKET + 0.823, 1.138, 0.029, "steel", 12, 0.012)
        for h in [0.31, BRACKET - 0.34, BRACKET + 0.8]:
            b.cyl(0, 0, h, 0.086, 0.138, "brushed", 16)
        corners = [(0.844, 0.74), (-0.844, 0.74), (-0.844, -0.74), (0.844, -0.74)]
        for a, c in segments(corners + [corners[0]]):
            b.beam(a, c, BRACKET, 0.064, 0.066, "alloy")
            b.beam((0, 0), a, BRACKET, 0.058, 0.06, "silver")
            b.rod((0, 0, BRACKET - 0.323), (*a, BRACKET + 0.019), 0.016, "silver")
        for j in range(4):
            x = (j - 1.5) * 0.469
            angle = -0.24 * (j - 1.5)
            b.box(x, 0.736, BRACKET + 0.053, 0.086, 0.081, 0.19, "steel")
            b.box(x, 0.74, BRACKET + 0.215, 0.347, 0.097, 0.344, "zinc", angle)
            b.box(
                x - 0.052 * sin(angle),
                0.74 + 0.052 * cos(angle),
                BRACKET + 0.237,
                0.298,
                0.013,
                0.297,
                "lamp",
                angle,
            )
    window = box(-41, 495, 45, 521)
    blocked = union_all([g.intersection(window) for g in (roads, water, solids)])
    paved = paving.intersection(window)
    roots = [
        row[2][:2]
        for row in kit.info["instances"]
        if row[1].startswith(
            ("Camphor ", "Ginkgo ", "Tree ", "Maple ", "Seat", "Wayfinder")
        )
        and abs(row[2][0]) < 49
        and 491 < row[2][1] < 524
    ]
    plan = {}
    for key, (x, y) in LAMPS.items():
        court = key.endswith("_inner")
        # Plane of the existing paths and forestone in landscape.grounds.
        # Allow a base on the plaza, never a base bridging its outer kerb.
        grade = 0.099 if court else 0.0
        for dx, dy in sorted(
            ((0.16 * i, 0.16 * j) for i in range(-18, 19) for j in range(-18, 19)),
            key=lambda t: hypot(*t),
        ):
            a, c = x + dx, y + dy
            pad = Point(a, c)
            if paved.covers(pad) != court or paved.boundary.distance(pad) < 0.423:
                continue
            if blocked.distance(pad) < 0.423 or any(
                hypot(u - a, v - c) < 1.84 for u, v in roots
            ):
                continue
            kit.instance(
                "42 · 道路设施 | Street",
                LANTERN,
                (a, c, grade),
                1,
                atan2(a - C, 518 - c),
                mast=key,
                basis="0203 trusses. Grade, lamp tilt, splays and ironwork inferred.",
            )
            kit.info["lights"].append([a, c, grade + BRACKET - 0.6])
            plan[key] = [a, c, grade, round(hypot(dx, dy), 3)]
            break
        if key not in plan:
            raise ValueError("Review lamp base against local paving: " + key)
    kit.info["library_lights"] = plan
    print("LIBRARY LIGHTS", plan)


def entrance_void():
    return Polygon(
        [
            (C - SPAN, FRONT - 6),
            (C - SPAN, front(SPAN)),
            (C - MOUTH, RETURN),
            (C - MOUTH, SILL + 4.23),
            (C + MOUTH, SILL + 4.23),
            (C + MOUTH, RETURN),
            (C + SPAN, front(SPAN)),
            (C + SPAN, FRONT - 6),
        ]
    )


def notch(b, core, roof):
    """Recess the base of the real core, keeping a full floor overhead."""
    # Leave the dressed stone proud of the inner leaf. Coincident faces at
    # the back of the splay and ceiling would shimmer during the approach.
    hollow = entrance_void().buffer(0.171, join_style=2)
    b.solid(core.difference(hollow), -0.261, HEAD + 0.117, "slate")
    b.solid(core, HEAD + 0.117, roof, "slate", "roof")


def cheeks(kit):
    with kit.mesh(
        LAND,
        "南廊 · 八字门洞与格顶",
        reference=REF,
        detail="porch-cheeks",
        basis="Open mouth, covered threshold. Ceiling lining and fittings inferred.",
    ) as b:
        # The first 40 cm of the facade already have a continuous skin.
        # Set the side masses back, leaving the short flared faces exposed.
        for s in (-1, 1):
            u = C + s * SPAN
            v = C + s * MOUTH
            g = Polygon(
                [
                    (u, front(SPAN) + 0.009),
                    (u + s * 0.32, front(SPAN) + 0.305),
                    *[
                        (C + s * a, front(a) + 0.365)
                        for a in [16, 18, 20, 22, HALF - 0.22]
                    ],
                    (C + s * (HALF - 0.22), FRONT + 7.37),
                    (v + 0.32 * s, FRONT + 7.37),
                    (v + 0.32 * s, RETURN + 0.16),
                ]
            )
            b.solid(g, -0.11, HEAD, DARK)
            # Two-panel chamfer with a thin polished plinth. Back wall fits
            # tightly against the real side of the recessed core.
            join = [
                (u, front(SPAN)),
                (u - 0.657 * s, front(SPAN) + 0.647),
                (v, RETURN),
                (v, SILL + 4.31),
            ]
            return_wall = Polygon(
                join + [(x + s * 0.376, y) for x, y in reversed(join)]
            )
            b.solid(return_wall, -0.11, HEAD, STONE)
            b.beam(join[-2], join[-1], LANDING, 0.045, 0.142, "plinth")
            for a, c in segments(join):
                b.beam(a, c, HEAD - 0.036, 0.061, 0.04, "reveal")
        edge = [
            (C + u, front(u) + 0.398) for u in [SPAN * (j / 28 - 1) for j in range(57)]
        ]
        covered = Polygon(edge + [(C + SPAN, SILL + 0.36), (C - SPAN, SILL + 0.36)])
        b.solid(covered, HEAD, HEAD + 0.425, "soffit")
        for j in range(-11, 12):
            x = C + j * 1.088
            y = front(x - C) + 0.406
            b.box(x, (SILL + y) * 0.5, HEAD - 0.011, 0.019, SILL - y, 0.022, "zinc")
            if j % 3 == 0:
                for yp in [530.14, 533.12, 536.08]:
                    b.cyl(x, yp, HEAD - 0.057, 0.063, 0.146, "brushed", 16)
                    b.cyl(x, yp, HEAD - 0.062, 0.013, 0.106, "stackTube", 16)
        for y in [530.85, 532.93, 535.01]:
            b.box(C, y, HEAD - 0.014, MOUTH * 2, 0.022, 0.021, "zinc")


def edge(i):
    """Continuous, curved tread with a folded end on each side."""
    d = APEX + RUN * i
    return [
        (C - 22.04, d + 1.45),
        *[(C + t * 14.83, d - 2.054 * t * t) for t in (j / 34 for j in range(-34, 35))],
        (C + 22.04, d + 1.45),
    ]


def stair_approach():
    """The old OSM exclusion ends before the centre and folded ends.

    Continue the existing plaza beneath the first tread by 15 cm, bounded
    laterally by the curved wall. Clip the paving mask only. Leave the
    surveyed choices in the original footprint and inventory intact.
    """
    lip = [(x, y + 0.15) for x, y in edge(0)]
    apron = Polygon([(lip[0][0], 520), *lip, (lip[-1][0], 520)])
    return apron.difference(footprint())


def flights():
    clear = (
        box(C - HALF, FRONT - 8, C + HALF, SILL + 0.5)
        .difference(footprint())
        .union(entrance_void())
    )
    outer = []
    for i in range(N):
        lip = edge(i)
        # Top tread and intermediate landing are a single level. The back
        # edge of every other nosing follows the next curve without a gap.
        back = edge(i + 1) if i < N - 1 else [(C - 22.04, UPPER), (C + 22.04, UPPER)]
        q = Polygon(lip + back[::-1]).intersection(clear)
        outer.append((q, LineString(lip).intersection(clear)))
    inner = []
    for i in range(N):
        y = UPPER + i * INNER_RUN
        q = box(C - MOUTH, y, C + MOUTH, y + INNER_RUN if i < N - 1 else SILL + 0.63)
        inner.append((q, LineString([(C - MOUTH, y), (C + MOUTH, y)])))
    return outer, inner


def walkup(kit):
    for k, run in enumerate(flights()):
        with kit.mesh(
            LAND,
            ("南廊 · 外弧扇阶", "南廊 · 廊内直阶")[k],
            reference=REF,
            detail=("outer-flight", "inner-flight")[k],
            visible_lips=N,
            basis="13 nosings visible on each run. Assumed rise and paving datum.",
        ) as b:
            for i, (q, lip) in enumerate(run):
                h = (LANDING if k else GROUND) + (i + 1) * RISE
                b.solid(q, GROUND - 0.104, h - 0.036, "riser")
                b.solid(
                    q.buffer(0.008, join_style=2),
                    h - 0.037,
                    h,
                    "riser",
                    "steps" if not k else "greycourse",
                )
                for line in getattr(lip, "geoms", [lip]):
                    for a, c in segments(line.coords):
                        b.beam(a, c, h - 0.008, 0.046, 0.012, "plinth")
                # Stagger paving joints, staying inside the actual treads.
                for j in range(-9, 10):
                    x = C + j * 1.73 + (i % 2) * 0.865
                    seam = LineString([(x, FRONT - 4), (x, SILL)]).intersection(q)
                    if (
                        seam.is_empty
                        or seam.length < 0.12
                        or seam.geom_type != "LineString"
                    ):
                        continue
                    a, c = seam.coords[0], seam.coords[-1]
                    b.beam(a, c, h - 0.005, 0.013, 0.007, "ash")


def lights_over_doors():
    """Fixed panes above the doors, clipped sidelights below the transom.

    Coordinates are relative to the centre. Keep the upper vertical rhythm
    across all three door heads without placing a mullion inside a door.
    """
    edges = [MOUTH * j / 12 for j in range(-12, 13)]
    limits = [(x - width / 2, x + width / 2) for x, width in DOORS]
    for a, b in segments(edges):
        yield a, b, LEVEL + 2.66, LEVEL + 5.41
        yield a, b, LEVEL + 5.41, HEAD
        left = a
        for lo, hi in limits:
            if hi <= left or lo >= b:
                continue
            if left < lo:
                yield left, lo, LEVEL, LEVEL + 2.66
            left = hi
        if left < b:
            yield left, b, LEVEL, LEVEL + 2.66


def lobby(kit):
    from library_gallery import TUBE, entrance_lights

    entrance_lights(kit)
    with kit.mesh(
        LAND,
        "南廊 · 立柱与门厅",
        reference=REF,
        detail="south-lobby",
        basis="Two stone piers, entrance beyond the upper landing. Interior and hardware inferred.",
    ) as b:
        for s in [-1, 1]:
            x = C + PIER * s
            b.box(
                x, 531.55, LANDING - 0.024, 1.362, 1.427, HEAD - LANDING + 0.064, STONE
            )
            b.box(x, 531.55, LANDING, 1.398, 1.47, 0.144, DARK)
            for dx in POTS:
                px = C + dx * s
                b.cyl(px, POT_Y, LANDING, 0.526, 0.271, "castiron", 24, 0.363)
                b.cyl(px, POT_Y, LANDING + 0.489, 0.091, 0.39, "alloy", 24)
                b.cyl(px, POT_Y, LANDING + 0.579, 0.019, 0.342, "soil", 24)
                kit.instance(
                    "53 · 灌木 | Understorey",
                    "Sago palm",
                    (px, POT_Y, LANDING + 0.59),
                    0.926 if dx == POTS[0] else 1.008,
                    s * (0.217 + dx),
                    basis="0203. Four pots. Species estimated.",
                )
        # The lobby recedes behind the piers. Split the glass into separate
        # frames, including the central folding gate visible in the orbit.
        b.box(C, SILL + 4.16, LEVEL, 2 * MOUTH, 0.16, HEAD - LEVEL, "slate")
        b.box(C, SILL + 2.34, LEVEL - 0.194, 2 * MOUTH, 3.46, 0.19, "greycourse")
        b.box(C, SILL + 2.12, HEAD - 0.095, 2 * MOUTH, 4.24, 0.108, "soffit")
        # A shallow enclosed loggia beyond real transparent panes. No room
        # dimensions, contents or furniture are asserted as surveyed facts.
        for j in (-2, -1, 1, 2):
            x = C + j * 5.424
            b.box(x, SILL + 2.95, LEVEL, 0.495, 0.677, HEAD - LEVEL, "plinth")
            b.box(x, SILL + 3.92, LEVEL + 3.15, 3.46, 0.257, 2.834, "mailGlass")
        for j in (-1, 1):
            for i in range(4):
                x = C + j * (2.88 + 0.67 * i)
                b.box(x, SILL + 1.85, LEVEL, 0.236, 1.14, 0.93, "zinc")
                b.box(x, SILL + 1.85, LEVEL + 0.927, 0.261, 1.18, 0.049, "brushed")
                b.box(x, SILL + 1.28, LEVEL + 0.58, 0.135, 0.038, 0.175, "steel")
        for j in range(-2, 3):
            b.box(C + j * 4.86, SILL + 1.93, HEAD - 0.132, 2.21, 0.398, 0.043, TUBE)
        for a, c, lo, hi in lights_over_doors():
            b.box(C + (a + c) / 2, SILL + 0.26, lo, c - a, 0.019, hi - lo, "classGlass")
        for j in range(-12, 13):
            x = MOUTH * j / 12
            inside = any(abs(x - dx) < width / 2 for dx, width in DOORS)
            foot = LEVEL + 2.66 if inside else LEVEL
            b.box(C + x, SILL + 0.19, foot, 0.062, 0.157, HEAD - foot, "zinc")
        for h in [LEVEL + 2.66, LEVEL + 5.41]:
            b.box(C, SILL + 0.153, h, 2 * MOUTH, 0.155, 0.093, "bronze")
        for offset, width in DOORS:
            x = C + offset
            b.box(x, SILL + 0.072, LEVEL, width, 0.019, 2.579, "classGlass")
            b.box(x, SILL - 0.188, LEVEL + 2.521, width + 0.25, 0.694, 0.178, "silver")
            for i in range(-5, 6):
                b.box(
                    x + i * width / 10,
                    SILL,
                    LEVEL,
                    0.058 if i in (-5, 0, 5) else 0.027,
                    0.117,
                    2.599,
                    "aluminium",
                )
            b.box(x, SILL - 0.032, LEVEL + 0.018, width, 0.061, 0.103, "silver")
            for sign in [-1, 1]:
                dx = x + sign * width / 2
                b.box(dx, SILL - 0.023, LEVEL, 0.117, 0.578, 2.588, "aluminium")
                b.cyl(
                    x + sign * 0.157,
                    SILL - 0.141,
                    LEVEL + 0.54,
                    1.324,
                    0.024,
                    "alloy",
                    9,
                )
                for dz in [0.663, 1.74]:
                    b.box(
                        x + sign * 0.157,
                        SILL - 0.062,
                        LEVEL + dz,
                        0.036,
                        0.171,
                        0.042,
                        "steel",
                    )
            if offset:
                b.box(
                    C + (3.65 if offset > 0 else -3.65),
                    SILL - 0.27,
                    LEVEL,
                    0.558,
                    0.682,
                    HEAD - LEVEL,
                    "alloy",
                )


def vestibule(kit):
    from inscriptions import reading

    cheeks(kit)
    walkup(kit)
    lobby(kit)
    for i in range(3):
        x = (i - 1) * 4.72
        reading(
            kit,
            LAND,
            i,
            (C + x, front(x) - 0.021, 14.046),
            atan(-2 * SAG * x / HALF**2),
        )


def reveal_band(b, angles, start, end, backing=False):
    """Sweep a closed section on the curved facade with a sloping inner edge."""
    lo = len(b.v)
    for a in angles:
        for d, rad in (start, end):
            for v in (rad + 0.029, 4.054) if backing else (rad, rad + 0.038):
                x = v * cos(a)
                b.v.append((C + x, front(x) + d, OZ + v * sin(a)))
    m = DARK if backing else ASHLAR
    # Share vertices along each stone, so every block has a closed back
    # even in a close view from inside the window.
    hi = len(b.v) - 4
    b.face([lo, lo + 2, lo + 3, lo + 1], m)
    b.face([hi, hi + 1, hi + 3, hi + 2], m)
    for i in range(lo, hi, 4):
        for j, k in ((0, 2), (2, 3), (3, 1), (1, 0)):
            b.face([i + j, i + 4 + j, i + 4 + k, i + k], m)


def oculus(kit, skin, strip):
    """One floor behind a six-bay curtain wall and a small exterior balustrade."""
    r = RIM
    clear = REVEAL[0][1]

    def disk(rad):
        return Point(0, OZ).buffer(rad, quad_segs=48)

    def point(rad, angle):
        return rad * cos(angle), OZ + rad * sin(angle)

    with kit.mesh(
        ELEV,
        "圆窗 · 楔形面石与退台",
        reference=REF,
        detail="oculus-stone",
        basis="Segmented face with deep curved return. Individual inclinations estimated.",
    ) as b:
        # A continuous stone core and a darker recessed bed at the joints.
        skin(b, disk(r - 0.009).difference(disk(clear + 0.043)), -0.237, 0.447, DARK)
        for start, end in segments(REVEAL):
            reveal_band(b, [tau * i / 192 for i in range(193)], start, end, True)
        rng = Random(7418)
        for i in range(32):
            a = tau * (i - 0.5) / 32 + 0.0027
            c = tau * (i + 0.5) / 32 - 0.0027
            angles = [a + (c - a) * j / 6 for j in range(7)]
            wedge = Polygon(
                [point(r, u) for u in angles]
                + [point(clear, u) for u in reversed(angles)]
            )
            protrusion = -0.295 + rng.uniform(-0.004, 0.005)
            skin(b, wedge, protrusion, -0.229, ASHLAR)
            for start, end in segments(REVEAL):
                reveal_band(b, angles, start, end)
    with kit.mesh(
        ELEV,
        "圆窗 · 分格玻璃与层间窗",
        reference=REF,
        detail="oculus-glass",
        basis="0203 central bars, bright lower header, separate opaque spandrel and upper railing. "
        "Glazing state inferred.",
    ) as b:
        rad = REVEAL[-1][1] + 0.071
        glass = disk(rad)
        skin(b, glass.buffer(0.065), 3.176, 3.245, "mailGlass")
        skin(b, disk(rad + 0.065).difference(disk(rad - 0.062)), 1.423, 3.205, DARK)
        skin(
            b,
            glass.intersection(box(-rad, OZ - 0.113, rad, OZ + 0.153)),
            1.888,
            3.19,
            "slate",
        )
        for s in [-1, 1]:
            b.box(
                C + s * 1.977, front(0) + 2.619, OZ + 0.135, 0.105, 1.112, 2.98, "zinc"
            )
            b.box(
                C + s * 1.977,
                front(0) + 2.609,
                OZ + 0.932,
                2.976,
                0.985,
                0.081,
                "timber",
            )
        for i in range(-2, 3):
            b.box(
                C + i * 1.054, front(0) + 2.575, OZ + 0.296, 0.131, 0.13, 0.856, "zinc"
            )
            b.box(
                C + i * 1.054, front(0) + 2.575, OZ + 1.065, 0.59, 0.074, 0.396, "steel"
            )
        # The low lip sits behind the window. No tall white bands across
        # the centre. The upper balustrade reads through the individual bays.
        xs = [-rad, -3.26, -2.169, -1.085, 0, 1.085, 2.169, 3.26, rad]
        rows = [-rad, -1.536, -0.919, 0.163, 1.118, 1.956, rad]
        for n, (lo, hi) in enumerate(segments(rows)):
            for j, (u, v) in enumerate(segments(xs)):
                if n == 2:
                    m = "smokedTransom" if j in [1, 3, 5, 6] else "bayglass"
                else:
                    m = "classGlass"
                shape = glass.intersection(box(u, OZ + lo, v, OZ + hi))
                skin(b, shape, 1.717 + (j % 3) * 0.006, 1.747, m)
                if n < 2 and j not in [3, 4]:
                    skin(b, shape, 2.468, 2.545, "draped")
            if lo > -rad:
                w = sqrt(rad * rad - lo * lo)
                strip(b, -w, w, OZ + lo - 0.039, 1.61, 0.202, 0.078, "zinc")
        for x in xs[1:-1]:
            h = sqrt(rad * rad - x * x)
            strip(b, x - 0.04, x + 0.04, OZ - h, 1.594, 0.233, h * 2, "zinc")
        # Short guard within the upper storey and its dark toe board.
        for k in range(4):
            strip(
                b, -3.067, 3.067, OZ + 0.411 + k * 0.266, 1.978, 0.041, 0.031, "alloy"
            )
        for x in (-2.15, -1.074, 0.0, 1.074, 2.15):
            b.cyl(C + x, front(x) + 1.974, OZ + 0.135, 1.103, 0.022, "steel", 9)
        for x in [-1.69, 0.09, 1.672]:
            strip(
                b, x - 0.384, x + 0.384, OZ + 0.151, 2.115, 0.095, 0.855, "ivoryglass"
            )
        strip(b, -2.815, 2.815, OZ - 1.92, 1.413, 0.404, 0.344, "alloy")
        strip(b, -2.931, -2.036, OZ - 1.915, 1.181, 0.105, 0.332, "bronzed")
        # Retain a path between sill, central post and inner floor. The
        # exterior handrail crosses the lower throat rather than the glass.
        r0 = rad + 0.073
        slab = disk(r0).intersection(box(-2.111, OZ - r0, 2.111, OZ - 3.248))
        skin(b, slab, 0.447, 1.728, DARK)
    with kit.mesh(
        ELEV,
        "圆窗 · 中柱与外栏",
        reference=REF,
        detail="oculus-post",
        basis="Central stone post and a low guard at the bottom of the opening. Fittings inferred.",
    ) as b:
        post = OZ - r + 2.369
        b.box(C, front(0) + 0.283, OZ - clear, 0.59, 0.612, post - OZ + clear, ASHLAR)
        b.box(C, front(0) + 0.283, post - 0.034, 0.644, 0.637, 0.059, DARK)
        rail = post - 0.628
        for z in [rail, rail - 0.359]:
            strip(
                b,
                -2.129,
                2.129,
                z,
                0.216,
                0.085,
                0.052 if z == rail else 0.028,
                "bronze",
            )
        for j in [-3, -2, -1, 1, 2, 3]:
            x = j * 0.646
            base = min(rail - 0.34, OZ - sqrt(3.613**2 - x * x) - 0.045)
            b.cyl(
                C + x, front(x) + 0.216, base, rail - base + 0.033, 0.024, "bronze", 8
            )
            b.rod(
                (C + x, front(x) + 0.201, base),
                (C + x, front(x) + 0.487, base - 0.065),
                0.026,
                "bronzed",
                7,
            )
