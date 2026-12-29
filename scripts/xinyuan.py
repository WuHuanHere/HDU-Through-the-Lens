"""No.8 (Xinyuan) and its integral coach depot. See xinyuan_survey.py.
The main roof, the recessed classroom court and two stepped service levels
are intentionally independent meshes. The garage has no facade infill.
"""

from math import cos, pi, sin
from random import Random

import numpy as np
from academic_parts import (
    DARK,
    RED,
    WHITE,
    chiller,
    cornice,
    gutter,
    ladder,
    vent,
    window,
)
from letterpress import OFFICE, emit, label
from mesh import rings, segments
from shapely import LineString, Point, Polygon, box, orient_polygons
from traffic import place

OWNER = "w502268389"
GROUP = "30a · 信远楼 | Xinyuan"
TOP = 18.61
SLAB = 18.103
ARCADE = 6.42
GARAGE = 10.07
FACE = 585.575
LEFT = -109.04
RIGHT = -83.91
BACK = 596.93
AXES = [-108.664, -100.517, -92.37, -84.223]
BANDS = [0.173, 5.426, 9.534, 13.642, 18.103]
COURT = box(-178.25, 581.81, -131.01, 592.477)


def annotate(t):
    t.update(
        storeys=4,
        height_m=TOP,
        height_basis="Four rows on the main south wing in 0203. Parapet relative to the garage floor. Side wing two levels, roof enclosure higher.",
        reference="0203 / xinyuan-study",
        status="主楼四层，车库上有一层退台，内院及后侧推断。",
    )


def apron(wide=False):
    # At the right end of the garage, the widening lies beyond the sentry booth.
    # 0203 / 14 and 159. Far kerb checked at two points. Return under the tree
    # crowns inferred by continuing the turn toward the library service road.
    shape = Polygon(
        [
            (-130.18, 558.5),
            (-88.25, 555.74),
            (-79.73, 571.44),
            (-79.32, 596.7),
            (-120.3, 595.1),
            (-124, 575.76),
            (-130.33, 569.62),
        ]
    )
    if wide:
        turn = Polygon(
            [
                (-93.22, 557.633),
                (-89.38, 558.02),
                (-72.98, 560.78),
                (-65.12, 574.15),
                (-69.41, 588.41),
                (-74.92, 597.26),
                (-79.74, 597.22),
                (-84.88, 596.625),
                (-89.42, 579.431),
            ]
        )
        shape = shape.union(turn)
    return shape


# Shorter than the cartographic arc. There is a straight classroom
# bay to the right, not visible in a solids-only depiction of the map.
ELBOW = -123.39
NOSE = -116.93
SEAM = 577.73
APSE = [
    (ELBOW + (NOSE - ELBOW) * sin(i * pi / 24), 585.60 - (585.60 - SEAM) * cos(i * pi / 24))
    for i in range(13)
]


def repair(f, t):
    from dataclasses import replace

    coords = list(f.g.exterior.coords)
    assert abs(coords[4][0] + 119.48) < 0.01 and abs(coords[9][0] - RIGHT) < 0.01
    points = (
        coords[:3]
        + [(ELBOW, 570.69)]
        + APSE
        + [(LEFT, 585.60), (RIGHT, 585.60), (RIGHT, BACK), (-107.84, BACK)]
        + coords[12:]
    )
    g = Polygon(points, holes=[list(COURT.exterior.coords)])
    assert g.is_valid
    t.update(
        area_removed_m2=round(f.g.area - g.area, 3),
        correction="0203 wing setback, straight bay and open court; keep OSM bounding walls",
        status="主楼四层，东南部依据 0203 增加直段、收窄弧面。内院开口与形状、背面和车库退台推断。",
    )
    return replace(f, g=g)


def shape(f, revised=False):
    if revised:
        main = f.g.difference(box(LEFT, 585.60, -80, BACK))
        return orient_polygons(main), APSE
    # Replace three facets with a curved bay between the two OSM returns.
    coords = list(f.g.exterior.coords)
    arc = []
    for i in range(13):
        a = i * pi / 24
        arc.append((-119.48 + 10.44 * sin(a), 585.60 - 10.88 * cos(a)))
    assert np.linalg.norm(np.array(coords[4]) - arc[0]) < 0.014
    assert np.linalg.norm(np.array(coords[8]) - arc[-1]) < 0.014
    main = Polygon(coords[:4] + arc + [(LEFT, BACK), (-107.84, BACK)] + coords[12:])
    assert main.is_valid
    return orient_polygons(main.difference(COURT)), arc


def hazard(b, x, y, wide=0.72):
    b.box(x, y, 0.139, wide, 0.756, 0.938, "railgrey")
    # Mitre the markings at the corners, all four sides have independent faces.
    for axis in range(4):
        a = pi * 0.5 * axis
        span = 0.756 if axis % 2 else wide
        v = (wide if axis % 2 else 0.756) * 0.5 + 0.0021
        clip = box(-span / 2, 0.155, span / 2, 1.049)
        for j in range(-3, 5):
            lo = j * 0.42
            band = Polygon(
                [(-0.541, lo - 0.522), (-0.541, lo - 0.319), (0.541, lo + 0.759), (0.541, lo + 0.556)]
            ).intersection(clip)
            if band.area <= 0.0001:
                continue
            pts = [
                (x + cos(a) * u + sin(a) * v, y + sin(a) * u - cos(a) * v, z)
                for u, z in list(band.exterior.coords)[:-1]
            ]
            b.poly(pts if band.exterior.is_ccw else pts[::-1], "yellow")


def depot(kit):
    # Approximate interior visible through the three bays, columns support a two-level return.
    width = RIGHT - LEFT
    length = BACK - FACE
    x = (LEFT + RIGHT) * 0.5
    y = (BACK + FACE) * 0.5
    face = 589.47
    r = Random(3118)
    with kit.mesh(
        GROUP,
        "车库 · 三开间",
        host=OWNER,
        porter="0203:14,159,449,521",
        bay_count=3,
        lintel=4.186,
        upper=GARAGE,
    ) as b:
        b.box(x, y, -0.043, width, length, 0.168, "darkpave")
        b.box(x, BACK - 0.143, 0.117, width, 0.286, 9.61, RED)
        b.box(RIGHT - 0.143, y, 0.112, 0.286, length, ARCADE - 0.122, RED)
        b.box(LEFT + 0.115, y, 0.12, 0.264, length, ARCADE - 0.124, "soffit")
        for j, xx in enumerate(AXES):
            b.box(xx, FACE + 0.372, -0.134, 0.618, 0.736, 4.574, WHITE)
            hazard(b, xx, FACE + 0.372)
            if j in (1, 2):
                if kit.info.get("edition", 0) < 31:
                    b.box(xx, FACE - 0.011, 1.842, 0.084, 0.022, 1.784, "dryRose")
                b.box(xx, y + 0.33, 3.91, 0.56, length - 0.62, 0.496, "dirtyWhite")
        # No front wall below lintel.
        b.box(x, y, 5.767, width, length, 0.334, "concrete")
        b.box(x, FACE + 0.176, 4.186, width, 0.402, 2.213, WHITE)
        b.box(x, FACE + 0.176, 6.393, width + 0.074, 0.461, 0.054, "alloy")
        b.box(x, y + 0.418, 6.118, width - 0.42, length - 1.213, 0.032, "greycourse")
        b.box(x, face + 0.036, 4.575, width, 0.421, 1.236, "soffit")
        b.box(x, face + 0.028, 6.131, width, 0.31, 3.781, WHITE)
        b.box(x, face - 0.012, 8.371, width, 0.378, 1.514, RED)
        for xx in (LEFT + 0.119, RIGHT - 0.119):
            b.box(xx, (BACK + face) * 0.5, 6.13, 0.26, BACK - face, 3.618, RED)
            b.box(xx, (face + FACE) * 0.5, 5.893, 0.227, face - FACE, 0.54, "redSlip")
        b.box(
            x,
            (BACK + face) * 0.5,
            9.482,
            width,
            BACK - face,
            0.306 if kit.info.get("edition", 0) >= 31 else 0.336,
            DARK,
        )
        cornice(b, box(LEFT, face, RIGHT, BACK), 9.794, 0.213, 0.208, WHITE)
        for p, q in [((LEFT, face), (RIGHT, face)), ((RIGHT, BACK), (LEFT, BACK))]:
            s = b.frame(p, q)
            for i in range(6):
                centre = width * (i + 0.5) / 6
                s.box(centre, 0.183, 6.895, 4.021, 0.092, 1.316, "cloudcoat")
                window(
                    s,
                    centre,
                    6.958,
                    3.15,
                    1.203,
                    3,
                    r,
                    glass="slatesash",
                    out=0.234,
                    head=0,
                    depth=0.313,
                )
            window(s, 7.591, 6.149, 1.392, 2.084, 2, r, glass="glass2", out=0.277, depth=0.385)
        s = b.frame((LEFT, face), (RIGHT, face))
        ladder(s, 21.561, 6.746, 3.768)
        s = b.frame((RIGHT, FACE), (RIGHT, BACK))
        for z in (1.829, 6.875):
            window(s, 8.868, z, 1.144, 1.557, 3, r, head=0)
        s.box(5.228, 0.099, 0.397, 1.841, 0.267, 1.013, "oxide")
        s.box(5.228, 0.414, 1.424, 2.042, 0.808, 0.099, "alloy")
        s = b.frame((RIGHT, BACK), (LEFT, BACK))
        for j in range(5):
            window(s, 2.46 + 5.06 * j, 1.86, 2.621, 1.617, 3, r)
        for xx in [LEFT + 2.618, LEFT + 10.91, LEFT + 17.469, LEFT + 22.69]:
            for yy in (587.260, 592.385):
                b.box(xx, yy, 5.676, 1.663, 0.167, 0.097, "enamel")
                b.box(xx, yy, 5.644, 1.594, 0.14, 0.042, "lamp")
        for j in range(5):
            b.cyl(LEFT + 0.78 + j * 5.82, 592.15, 9.762, 0.427, 0.126, "zinc", 9)
            b.cyl(LEFT + 0.78 + j * 5.82, 592.15, 10.179, 0.049, 0.199, "silver", 10)
        for i in [1.181, 2.461, 3.413, 12.982, 21.691]:
            vent(b, LEFT + i, 588.412, 6.139, 0.811, 0.409, 0.59)
        b.rod((LEFT + 1.185, 588.44, 6.742), (LEFT + 3.13, 589.24, 8.44), 0.038, "steel", 6)
        # Dark rain marks and flashing under the header.
        for j in range(7):
            u = LEFT + 1.312 + 3.572 * j
            b.box(u, FACE + 0.172, 4.193, 0.211, 0.47, 0.042, "dirtyWhite")
        for yy in (591.5, 593.1, 594.7):
            b.box(-107.362, yy, 0.115, 0.611, 1.032, 0.881, "zinc")
            b.box(-107.362, yy, 0.974, 0.632, 1.036, 0.043, "railgrey")
    for j, (glyph, u, w, h, slant, dy) in enumerate(
        zip(
            OFFICE,
            [0.122, 0.231, 0.324, 0.426, 0.563, 0.671, 0.783, 0.885],
            [1.151, 1.004, 1.084, 1.193, 1.144, 1.138, 1.167, 1.126],
            [1.058, 1.164, 1.136, 1.034, 1.089, 1.076, 1.068, 1.01],
            [-5.3, 1.62, 2.94, -3.4, 3.19, -0.6, 1.341, 1.05],
            [0, 0.017, -0.041, -0.012, 0.024, -0.004, -0.026, 0.014],
        )
    ):
        xx = LEFT + width * u
        with kit.mesh(
            GROUP,
            "车库题字 · " + str(j + 1) + glyph,
            host=OWNER,
            letter=glyph,
            order=j,
            source="0203 · visual brush approximation / XiashaBrush OFL",
        ) as b:
            emit(
                b,
                glyph,
                (xx, FACE - 0.025, 5.316 + dy),
                w,
                h,
                "dryRose",
                brush=True,
                slant=slant,
                side="oldRose",
                back=-0.008,
                depth=0.043,
            )
    # Visible positions approximated from 0203. No identifiable passengers.
    for i, (key, x, y) in enumerate(
        [
            (1, -103.9, 589.708),
            (0, -98.521, 590.893),
            (1, -94.584, 588.776),
            (4, -90.185, 590.284),
            (0, -86.286, 590.794),
        ]
    ):
        place(
            kit, key, x, y, 0.127, 0, "0203 · vehicle class and relative position", stall=i, host=OWNER
        )
    with kit.mesh(GROUP, "车库旁工具间", host=OWNER, basis="0203 / inferred size and door") as b:
        x = -82.326
        y = 593.271
        b.box(x, y, 0.011, 2.679, 3.221, 2.781, "zinc")
        b.box(x, y, 2.729, 2.893, 3.498, 0.189, "railgrey")
        for i in range(9):
            b.box(x - 1.28 + i * 0.32, y, 2.908, 0.058, 3.481, 0.037, "alloy")
        for p, q in [
            ((x - 1.334, y - 1.611), (x + 1.334, y - 1.611)),
            ((x + 1.332, y - 1.611), (x + 1.332, y + 1.611)),
        ]:
            s = b.frame(p, q)
            window(
                s,
                s.length * 0.5,
                1.114,
                s.length - 0.536,
                1.218,
                3,
                r,
                out=0.043,
                head=0,
                frame="railgrey",
                glass="glass2",
            )
        b.box(-83.11, 585.64, 0.102, 0.869, 0.517, 1.106, "steel")
        b.box(-83.11, 585.64, 1.206, 0.912, 0.56, 0.091, "porcelain")


def roundel(b, s, dist, z):
    # The site outline identifies the building. Typeface and small line are estimates.
    cx, cy = s.point(dist, 0.251)
    b.rod((cx, cy, z), (*s.point(dist, 0.301), z), 0.702, "railgrey", 48)
    b.rod((*s.point(dist, 0.296), z), (*s.point(dist, 0.317), z), 0.651, "porcelain", 48)
    x, y = s.point(dist, 0.317)
    label(b, "信远楼", (x, y, z + 0.033), 0.268, 0.311, "slate", s.a)
    emit(b, "8", (*s.point(dist, 0.317), z - 0.329), 0.137, 0.191, "oldRose", s.a, depth=0.012)


def curved(b, arc, r):
    # An open fan over the main entrance, twelve separate tangent-plane bays.
    wing = LineString(arc)
    roof = wing.buffer(2.293, cap_style="flat").difference(wing.offset_curve(2.3).buffer(1.846))
    b.solid(roof, 5.417, 5.617, "soffit", "oxide")
    lip = wing.offset_curve(-2.242)
    b.solid(lip.buffer(0.089, cap_style="flat"), 5.397, 6.203, WHITE, "alloy")
    for i, (p, q) in enumerate(segments(arc)):
        s = b.frame(p, q)
        w = s.length
        s.box(w / 2, 0.031, 0.192, w + 0.014, 0.165, 4.956, "glass2")
        window(
            s,
            w * 0.5,
            0.23,
            w,
            4.945,
            1,
            r,
            profile=0.092,
            head=1.32,
            depth=0.325,
            glass="glass2",
            out=0.159,
            door=4 <= i < 8,
        )
        s.box(w * 0.5, 0.217, 2.663, w + 0.014, 0.164, 0.119, "porcelain")
        s.box(w * 0.5, 0.084, 5.155, w + 0.016, 0.331, 0.412, WHITE)
        s.box(w * 0.5, 0.18, 5.518, w + 0.086, 0.381, 1.011, "brownCoat")
        for j, z in enumerate(BANDS[1:-1]):
            s.box(w / 2, 0.137, z, w + 0.051, 0.347, 1.178, "redSlip")
            s.box(w / 2, 0.124, z + 3.391, w + 0.072, 0.381, 0.904, WHITE if j == 2 else "redSlip")
            window(
                s,
                w / 2,
                z + 1.196,
                w + 0.026,
                2.176,
                1,
                r,
                profile=0.079,
                fold=False,
                glass=["glass2", "glass", "ivoryglass"][j],
            )
            s.box(w / 2, 0.227, z + 1.127, w + 0.113, 0.265, 0.123, "porcelain")
        if i in (1,):
            chiller(s, w / 2, 9.847, i, out=0.331)
            chiller(s, w / 2, 13.934, i + 4, out=0.331)
        if i % 2 == 0:
            b.beam(s.point(0, -0.113), s.point(0, 2.234), 5.583, 0.138, 0.407, "railgrey")
        for u in (1.316, 2.104):
            b.beam(s.point(0, u), s.point(w, u), 5.614, 0.071, 0.192, "railgrey")
        s.box(w / 2, 0.111, 17.255, w + 0.064, 0.37, 0.971, WHITE)
    for i in range(3):
        strip = wing.buffer(1.388 - i * 0.376, cap_style="flat")
        b.solid(strip, 0.091 + i * 0.037, 0.143 + i * 0.038, "plinth", "granite")


def hall(kit, f, t):
    revised = kit.info.get("edition", 0) >= 31
    g, arc = shape(f, revised)
    r = Random(74197)
    with kit.mesh(GROUP, "信远楼 · 主楼与内院", **t, opening="0203 / size and depth estimated") as b:
        b.solid(g, -0.196, SLAB, WHITE, DARK)
        b.solid(COURT, -0.018, 0.114, "plinth", "darkpave")
        cornice(b, g, SLAB, 0.397, 0.437, "cloudcoat")
        # Interior court and return are inferred from the visible roof opening.
        for ring in rings(g):
            for p, q in segments(ring.coords):
                s = b.frame(p, q)
                L = s.length
                if (
                    (-123.4 if revised else -119.5) <= p[0] < -109.044
                    and (-123.5 if revised else -120) < q[0] <= -109.031
                    and p[1] > 574.707
                    and p[1] < 585.601
                    and L < 1.8
                ):
                    continue
                inside = COURT.boundary.distance(Point(*s.point(0.5 * L, 0))) < 0.005
                south = s.u > 0.96 and p[1] < 573 and L > 33
                panel = s.v > 0.989 and p[0] < -118 and 570 < p[1] < 571
                east = s.v > 0.99 and abs(p[0] - LEFT) < 0.03
                west = s.v < -0.91 and p[0] < -190
                s.box(L * 0.5, 0.084, 0.092, L + 0.051, 0.235, 18.017, RED if west else WHITE)
                s.box(L * 0.5, 0.136, 0.094, L + 0.057, 0.295, 0.541, "greycourse")
                for z in [5.368, 9.448, 13.594, 17.84]:
                    s.box(L / 2, 0.205, z, L + 0.041, 0.035, 0.035, "alloy")
                if panel:
                    roundel(b, s, 2.772 if revised else 1.352, 15.715)
                    for z in [6.5, 10.611, 14.716]:
                        s.box(L - 1.107, 0.209, z, 0.953, 0.11, 1.766, "redSlip")
                    continue
                if revised and s.u > 0.99 and abs(p[1] - 585.6) < 0.034:
                    for j, z in enumerate(BANDS[:-1]):
                        window(
                            s,
                            L / 2,
                            z + (0.193 if j == 0 else 1.166),
                            L - 0.504,
                            4.959 if j == 0 else 2.138,
                            7,
                            r,
                            profile=0.084,
                            door=not j,
                            out=0.266,
                            depth=0.419,
                            head=1.48 if not j else 0.526,
                        )
                    s.box(L / 2, 0.249, 12.96, 2.451, 0.117, 0.39, "porcelain")
                    label(b, "信远楼", (*s.point(0.5 * L, 0.307), 13.154), 0.243, 0.426, "shutter", s.a)
                    continue
                if L < 3.9:
                    continue
                if east:
                    for z in (10.65, 14.723):
                        for k in (-1, 1):
                            window(
                                s,
                                L / 2 + 1.512 * k,
                                z,
                                1.194,
                                1.468,
                                2,
                                r,
                                out=0.279,
                                depth=0.467,
                                head=0,
                            )
                        s.box(L / 2, 0.248, z, 1.888, 0.127, 1.465, RED)
                    continue
                count = 7 if south else max(1, round(L / (4.4 if inside else 7.8)))
                bay = L / count
                for i in range(count):
                    x = bay * (i + 0.5)
                    if west:
                        s.box(x - bay / 2, 0.274, 0.11, 0.419, 0.432, 18.128, WHITE)
                    for j, z in enumerate(BANDS[:-1]):
                        span = BANDS[j + 1] - z
                        if not j and not inside and ((i == (count - 1) // 2 and L > 32) or L < 6):
                            window(
                                s,
                                x,
                                z,
                                min(bay - 0.471, 4.188),
                                span - 0.677,
                                4,
                                r,
                                head=1.339,
                                door=True,
                                glass="glass3",
                                out=0.283,
                                depth=0.418,
                            )
                            continue
                        if inside:
                            window(
                                s, x, z + 1.019, bay - 0.392, span - 1.777, 4, r, out=0.267, depth=0.405
                            )
                            continue
                        w = bay * 0.803
                        if not west and bay > 6 and not (i == 2 and south):
                            gap = min(1.988, w * 0.285)
                            each = (w - gap) * 0.5
                            sill = z + (1.287 if not j else 1.127)
                            wh = span - (2.569 if not j else 2.201)
                            for k in [-1, 1]:
                                window(
                                    s,
                                    x + k * (gap + each) * 0.5,
                                    sill,
                                    each,
                                    wh,
                                    3,
                                    r,
                                    out=0.265,
                                    depth=0.415,
                                    head=0.451,
                                )
                            s.box(x, 0.221, sill, gap - 0.06, 0.178, wh, RED)
                        else:
                            window(
                                s,
                                x,
                                z + 1.146,
                                w,
                                span - 2.04,
                                max(2, round(w / 0.978)),
                                r,
                                out=0.268,
                                depth=0.415,
                            )
                        if j and r.random() > 0.24 and L > 14:
                            chiller(s, x + w * 0.431, z + 0.225, 7 * j + i, 0.214, 1.193)
                            if r.random() > 0.43:
                                chiller(s, x - w * 0.406, z + 0.249, i, 0.224, 1.152)
                if L > 14:
                    for u in [0.219, L - 0.242] if not inside else [0.25]:
                        gutter(s, u, 18.29, depth=0.27)
                if south:
                    s.box(1.228, 0.319, 1.023, 0.392, 0.218, 16.839, WHITE)
                    s.box(L - 1.249, 0.319, 1.023, 0.392, 0.218, 16.839, WHITE)
                if west:
                    for z in [4.781, 8.94, 13.037]:
                        s.box(L * 0.5, 0.233, z, L + 0.184, 0.366, 0.386, WHITE)
        curved(b, arc, r)
    with kit.mesh(GROUP, "信远楼 · 屋面梯间及线架", host=OWNER, source="0203, inferred rear") as b:
        x = -117.495
        y = 590.92 if revised else 594.137
        b.box(x, y, SLAB, 10.847, 9.583, 5.753, RED)
        b.box(x, y, SLAB + 0.05, 11.071, 9.797, 0.304, WHITE)
        b.box(x, y, SLAB + 5.711, 11.014, 9.841, 0.172, "alloy")
        b.box(x, y, SLAB + 5.881, 10.515, 9.44, 0.056, DARK)
        cornice(b, box(x - 5.397, y - 4.753, x + 5.397, y + 4.753), 23.933, 0.153, 0.179, WHITE)
        wall = b.frame((x - 5.4235, y - 4.7915), (x + 5.4235, y - 4.7915))
        window(wall, 8.768, SLAB + 0.28, 1.213, 2.391, 2, r, head=0.492, door=True)
        for j in range(4):
            wall.box(10.147, 0.022, SLAB + 0.209 + j * 1.271, 0.127, 0.117, 0.87, "oxide")
        for i in (-1, 1):
            s = b.frame((x + 5.431 * i, y - 4.768 * i), (x + 5.431 * i, y + 4.768 * i))
            s.box(s.length / 2, 0.021, 21.57, s.length - 0.72, 0.061, 0.061, "oxideink")
        for q in [(-120.229, 592), (-118.98, 592), (-114.254, 596)]:
            vent(b, *q, 23.989)
        if revised:
            # The north-west corner of this roof service room is seen at
            # an oblique angle. Only the reviewed width and height change.
            for j, (u, v, z) in enumerate(b.v):
                b.v[j] = (-112.071 + (u + 112.071) * 0.857, v, SLAB + (z - SLAB) * 0.88)
        for i in range(6):
            b.cyl(-182.38 + 9.41 * i, 575.248, SLAB, 0.384, 0.078, "steel", 8)
            b.cyl(-182.38 + 9.41 * i, 575.248, SLAB + 0.382, 0.042, 0.126, "alloy", 9)
        # Thin service mast and bracing visible against A1. Count and brackets approximate.
        mast_start = len(b.v)
        x = -118.062
        y = 593.49
        for j in range(3):
            a = j * 2 * pi / 3
            xx = x + 0.546 * cos(a)
            yy = y + 0.546 * sin(a)
            b.cyl(xx, yy, 23.914, 7.655, 0.041, "railgrey", 7)
            for k in range(5):
                t = 23.993 + k * 1.487
                right = (x + 0.546 * cos(a + 2 * pi / 3), y + 0.546 * sin(a + 2 * pi / 3))
                b.rod((xx, yy, t), (*right, t), 0.039, "steel", 6)
                b.rod((xx, yy, t), (*right, t + 1.487), 0.031, "steel", 5)
            b.box(x + 0.681 * cos(a), y + 0.681 * sin(a), 29.987, 0.293, 0.156, 1.67, "enamel", a)
        b.cyl(x, y, 24, 0.269, 0.684, "steel", 10)
        b.cyl(x, y, 24.134, 9.88, 0.052, "steel", 7)
        if revised:
            for j in range(mast_start, len(b.v)):
                u, v, z = b.v[j]
                b.v[j] = (u, v, z - 0.709)


def build(kit, f, t):
    hall(kit, f, t)
    depot(kit)
    if kit.info.get("edition", 0) >= 31:
        details(kit)


def forecourt(kit, paving):
    """The original service road remains connected to this broad, worn apron."""
    yard = apron(kit.info["edition"] >= 32)
    patch = paving.intersection(yard)
    with kit.mesh(
        GROUP,
        "车库 · 排水与旧铺面",
        host=OWNER,
        basis="0203 / joints, storm drains and staining inferred",
    ) as b:
        b.solid(patch, -0.025, 0.099, "yardstone", bottom=False)
        # Two large inspection covers by the entrance, joint tar, and a shallow grated inlet.
        r = Random(9187)
        for x, y in [(-112.41, 580.37), (-114.89, 578.661), (-85.37, 583.19), (-104.338, 564.883)]:
            if not patch.contains(Point(x, y).buffer(0.543)):
                continue
            b.cyl(x, y, 0.096, 0.011, 0.456, "granite", 36)
            b.cyl(x, y, 0.105, 0.008, 0.354, "zinc", 36)
            b.cyl(x, y, 0.112, 0.009, 0.322, "railgrey", 36)
            b.ring(x, y, 0.122, 0.293, 0.021, 0.006, "steel", 32)
            for k in range(6):
                for j in range(5):
                    b.box(
                        x + (k - 2.5) * 0.069,
                        y + (j - 2) * 0.072,
                        0.12,
                        0.044,
                        0.027,
                        0.009,
                        "slate",
                        pi * 0.25,
                    )
        for j in range(7):
            u = -127.36 + 7.54 * j
            d = LineString([(u, 560.495), (u + 0.293, 598.24)])
            stripe = d.buffer(0.011, cap_style="flat").intersection(patch)
            b.plane(stripe, 0.1019, "ash")
        for j in range(5):
            v = 562.68 + 5.195 * j
            line = LineString([(-128.88, v), (-80.09, v - 0.097)])
            b.plane(line.buffer(0.007).intersection(patch), 0.1013, "oxide")
        for x, y in [(-110.24, 583.66), (-88.17, 583.511), (-127.54, 568.2)]:
            if not patch.contains(box(x - 0.68, y - 0.21, x + 0.68, y + 0.21)):
                continue
            b.box(x, y, 0.094, 1.243, 0.378, 0.015, "zinc")
            for sign in (-1, 1):
                b.box(x, y + 0.178 * sign, 0.099, 1.287, 0.044, 0.022, "steel")
            for j in range(25):
                b.box(x - 0.566 + j * 0.0471, y, 0.106, 0.025, 0.327, 0.01, "railgrey")
        for x, y in [(-84.306, 574.064), (-108.377, 573.14), (-125.17, 565.839), (-91.44, 584.24)]:
            pts = [(x, y)]
            for j in range(11):
                x += r.uniform(-0.18, 0.202)
                y += r.uniform(0.052, 0.401)
                pts.append((x, y))
            b.plane(LineString(pts).buffer(0.009).intersection(patch), 0.103, "railgrey")
        # Concrete aprons often patch at the turning line.
        for j in range(3):
            corner = box(-85.16 + j * 1.376, 575.444, -83.851 + j * 1.376, 578.267)
            b.plane(corner.intersection(patch), 0.1024, "forestone")
    return paving.difference(yard)


def details(kit):
    # Open roof with equipment and a ladder. Keep both operable vehicle bays clear.
    with kit.mesh(GROUP, "信远楼 · 屋面收口和检修平台", host=OWNER, basis="0203, approximate") as b:
        r = Random(7035)
        for xx in [-185.61, -182.18, -172.691, -164.724, -145.468, -126.181]:
            b.box(xx, 577.34, SLAB + 0.025, 0.44, 0.487, 0.122, "steel")
            b.cyl(xx, 577.34, SLAB + 0.137, 0.204, 0.141, "alloy", 10)
        for yy in (572.231, 578.324, 597.421):
            b.box(-154.286, yy, SLAB + 0.019, 53.47, 0.076, 0.073, "railgrey")
        for xx in [-183.19, -153.621, -133.776]:
            b.box(xx, 575.237, SLAB + 0.019, 0.093, 8.64, 0.061, "railgrey")
        # Service housings on the lower ledge and water return lines.
        for x, y in [(-90.46, 593.66), (-105.148, 591.92)]:
            b.box(x, y, 9.802, 0.68, 0.65, 0.114, "steel")
            b.cyl(x, y, 9.911, 0.297, 0.158, "zinc", 10)
            b.cyl(x, y, 10.197, 0.11, 0.203, "alloy", 12, 0.071)
        b.box(-105.928, 591.088, 9.81, 2.347, 1.159, 0.224, "oxide")
        b.box(-105.928, 591.088, 10.033, 2.431, 1.261, 0.058, "jade")
        for u in [-108.226, -94.881, -85.774]:
            b.cyl(u, 588.04, 6.147, 0.395, 0.137, "steel", 9)
            b.cyl(u, 588.04, 6.524, 0.061, 0.204, "alloy", 12)
        for i in range(2):
            b.rod(
                (-107.422, 588.167, 6.2 + i * 0.05),
                (-89.13, 588.167, 6.2 + i * 0.05),
                0.022,
                "steel",
                7,
            )
        for j in range(14):
            x = -104.73 + j * 1.44
            b.box(x, 587.994, 6.148, 0.12, 0.729, 0.106, "plinth")
        for j in range(7):
            for u in (LEFT + 0.29, RIGHT - 0.29):
                v = 590.212 + j * 0.947
                b.box(u, v, 9.804, 0.316, 0.084, 0.076, "railgrey")
        # Return canopy to the east, beam and supports visible in 0203.
        b.box(-115.505, 585.422, 5.448, 3.09, 1.071, 0.177, "soffit")
        b.box(-115.511, 585.154, 5.639, 3.017, 0.165, 0.522, "porcelain")
        for j in [-0.941, -0.208, 0.564, 1.309]:
            b.box(-115.491 + j, 585.477, 5.578, 0.061, 1.119, 0.202, "railgrey")
        # Low, leafy planter in the angle of the wing.
        x = -111.132
        y = 583.46
        b.cyl(x, y, 0.095, 0.347, 0.915, "plinth", 18, 0.963)
        b.cyl(x, y, 0.441, 0.031, 0.908, "soil", 18)
        for j in range(3):
            a = j * 2 * pi / 3
            kit.instance(
                "48 · 花坛 | Beds",
                "Laurel",
                (x + 0.444 * cos(a), y + 0.444 * sin(a), 0.444),
                r.uniform(0.928, 1.113),
                a,
                basis="0203 shrub",
            )
