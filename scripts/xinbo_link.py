"""w514960909 joins the two halves of No.7. Only the deck projects over
the middle of w545022483. Inner courtyard beds from 0134, individual trees
and low-voltage fixtures inferred. No shop operator or commercial identity.
"""

from math import pi
from random import Random

from academic_parts import WHITE, window
from botany import BEDS, TREES
from shapely import LineString, box
from xinbo import GROUP

LINK = "w514960909"


def tag(t):
    t.update(
        label="信博楼南北连桥",
        building_type="link",
        height_m=5.197,
        storeys=1,
        height_basis="Span aligned with the separate OSM ring over w545022483. Single raised level inferred.",
        reference="0134, 0207, w514960909",
        status="架空连桥，桥下原有步道。层高、柱位和两端出入口为推断。",
    )


def build(kit, f, t):
    r = Random(2715)
    g = f.g
    with kit.mesh(GROUP, "内院 · 架空连桥与两翼连门", **t) as b:
        b.solid(g, 3.552, 4.048, WHITE, "forestone")
        for x in (120.746, 125.977):
            b.box(x, 465.224, 3.282, 0.484, 21.884, 0.492, WHITE)
            b.box(x, 465.238, 4.022, 0.236, 21.741, 0.947, WHITE)
            b.box(x, 465.238, 4.966, 0.274, 21.761, 0.056, "alloy")
            for y in [454.739, 459.412, 465.5, 471.849, 475.894]:
                b.box(x, y, 4.022, 0.345, 0.356, 1.175, "porcelain")
            for y in (459.39, 472.06):
                b.box(x, y, -0.108, 0.556, 0.618, 3.684, WHITE)
                b.box(x, y, -0.109, 0.652, 0.739, 0.614, "greycourse")
                b.box(x, y, 3.073, 0.623, 1.913, 0.259, "porcelain")
        for y in [459.402, 464.295, 468.26, 472.06]:
            b.box(123.363, y, 3.301, 5.368, 0.378, 0.257, "oldWhite")
        for x, y, sign in [(123.369, 454.401, -1), (123.369, 476.071, 1)]:
            s = b.frame((x - sign * 1.426, y), (x + sign * 1.426, y))
            if kit.info.get("edition", 0) >= 41:
                # Shallow reveal. Allow a full landing before the glazed doors.
                s.box(1.426, 0.154, 3.971, 3.395, 0.589, 3.039, WHITE)
                window(s, 1.426, 4.048, 2.417, 2.561, 2, r, out=0.463, door=True, depth=0.731)
                s.box(1.426, 0.393, 6.701, 3.58, 0.991, 0.161, "alloy")
            else:
                s.box(1.426, 0.337, 3.971, 3.395, 0.923, 3.039, WHITE)
                window(s, 1.426, 4.045, 2.417, 2.561, 2, r, out=0.804, door=True, depth=1.266)
        for x in (121.675, 125.181):
            for y in (463.326, 469.618):
                b.cyl(x, y, 3.449, 0.118, 0.178, "alloy")
                b.cyl(x, y, 3.443, 0.018, 0.142, "lamp")
                kit.info.setdefault("teaching_lights", []).append([x, y, 3.395])
        b.solid(box(72.34, 465.746, 75.166, 467.973), -0.011, 0.101, "path")
        b.solid(box(119.511, 465.756, 127.112, 467.947), -0.033, 0.101, "path")
    with kit.mesh(
        GROUP, "内院 · 树池、雨水沟与便道", host=LINK, basis="0134 / tree groups inferred"
    ) as b:
        line = LineString(
            [
                (77.41, 459.024),
                (117.884, 458.644),
                (118.091, 474.407),
                (109.591, 474.829),
                (109.776, 483.274),
                (76.886, 483.344),
                (77.41, 459.024),
            ]
        )
        b.solid(line.buffer(0.794, join_style="mitre"), -0.092, 0.102, "forestone")
        b.solid(line.offset_curve(-0.771, join_style="mitre").buffer(0.054), 0.093, 0.114, "zinc")
        for x in [77.54, 117.921]:
            b.box(x, 466.833, 0.087, 1.494, 2.41, 0.021, "forestone")
        for x, y, m in [
            (81, 463, 0.94),
            (86.4, 471.3, 1.31),
            (93.9, 476.41, 1.16),
            (106.9, 471.11, 1.29),
            (100.1, 462.4, 1.01),
            (113.3, 462.9, 0.91),
            (133.91, 471.421, 0.986),
            (145.22, 470.693, 1.024),
            (137.633, 462.321, 0.867),
        ]:
            kit.instance(
                TREES,
                "Camphor " + str(r.randrange(2)),
                (x, y, 0.013),
                m,
                r.random() * 2 * pi,
                basis="0134 / suggested planting",
                quadrangle=True,
            )
            for j in range(6):
                kit.instance(
                    BEDS,
                    "Laurel",
                    (x + r.uniform(-1.653, 1.832), y + r.uniform(-1.273, 1.321), 0.007),
                    r.uniform(0.488, 0.833),
                    r.random() * 2 * pi,
                    quadrangle=True,
                )
        for x in (80.45, 94.478, 101.63):
            kit.instance("42 · 道路设施 | Street", "Seat", (x, 468.951, 0.021), 1, 0, basis="inferred")
            b.box(x, 468.951, -0.074, 2.99, 1.049, 0.094, "forestone")
