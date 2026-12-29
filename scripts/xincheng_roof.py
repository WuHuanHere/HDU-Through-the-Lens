"""Visible roof groupings from 0064. Approximate solar tables, shafts
and membrane joints remain separate from the parapet and roof surface."""

import xincheng_plan as P
from academic_bays import guard, joints, pergola
from academic_parts import FRAME, WHITE
from mesh import segments
from shapely import box, union_all
from xincheng_hall import part
from xinyi_roof import panel


def deck(b, g, z, h, handrail=False):
    joints(b, g.buffer(-0.118, join_style="mitre"), z, 7.773, 6.251, "roofRepair", 0.11)
    edge = g.boundary.buffer(0.149, join_style="mitre")
    b.solid(edge, z - 0.173, z + h - 0.084, "redBlocks" if h > 0.42 else WHITE)
    b.solid(g.boundary.buffer(0.163, join_style="mitre"), z + h - 0.104, z + h, WHITE, "alloy")
    if handrail:
        for p, q in segments(g.exterior.coords):
            guard(b, [p, q], z + h - 0.016, 0.803, FRAME)


def riser(b, x, y, z, w=0.774, h=1.842):
    b.box(x, y, z - 0.035, w, w, h, WHITE)
    for dx in (-1, 1):
        for i in range(3):
            b.box(x + dx * w * 0.5, y, z + h - 0.245 - 0.111 * i, 0.024, w * 0.816, 0.061, "railgrey")
    b.box(x, y, z + h - 0.033, w + 0.191, w + 0.163, 0.118, "alloy")


def cell_block(b, x, y, z):
    b.box(x, y, z - 0.048, 1.348, 1.274, 0.146, "plinth")
    b.cyl(x, y, z + 0.088, 2.139, 0.584, "porcelain", 18)
    b.cyl(x, y, z + 2.221, 0.101, 0.574, "alloy", 18, 0.481)
    for u in (0.163, 1.623, 2.102):
        b.cyl(x, y, z + u, 0.042, 0.609, "silver", 18)
    b.cyl(x, y, z + 2.313, 0.055, 0.178, "zinc")


def roofs(kit):
    z = P.H
    with part(kit, "低屋面 · 方格修缮、出入口和转折管道") as b:
        deck(b, P.WEST, P.TOP, 0.617)
        for y in (P.NS + 0.719, P.NORTH - 0.552):
            b.box(P.STEP - 0.695, y, P.TOP, 0.237, 0.447, 0.886, "zinc")
        tube = [(-138.103, 496.55), (-173.711, 496.55), (-173.711, 498.97)]
        for p, q in segments(tube):
            b.rod((*p, P.TOP + 0.259), (*q, P.TOP + 0.259), 0.087, FRAME, 12)
        for i in range(14):
            b.box(-138.255 - i * 2.715, 496.55, P.TOP - 0.044, 0.134, 0.38, 0.241, "plinth")
        for j in range(3):
            b.solid(
                box(-178.448 + j * 7.721, 486.841, -174.172 + j * 7.721, 491.351),
                P.TOP - 0.019,
                P.TOP + 0.014,
                "roofRepair",
            )
    with part(kit, "高屋面 · 梯间排架与分段板阵") as b:
        g = union_all([P.SOUTH_WING, P.MIDDLE, P.HIGH_EAST, P.NORTH_WING, P.SPUR])
        assert g.is_valid and g.geom_type == "Polygon"
        deck(b, g, z, 0.297, True)
        for court in P.LOW_EAST.geoms:
            deck(b, court, P.LEVELS[-2], 0.295, True)
        for x, y, w, d in (
            (-130.716, 493.78, 4.096, 10.507),
            (-65.815, 495.574, 4.751, 9.838),
            (-129.161, 446.707, 4.694, 9.214),
            (-66.473, 455.98, 4.602, 9.576),
            (-131.497, 405.781, 5.663, 8.951),
            (-68.575, 405.687, 4.342, 8.419),
        ):
            pergola(b, x, y, z, w, d)
        # Keep a service corridor at the north edge and around each shaft.
        for x, y, n, w in [
            (-126.526, 495.044, 35, 4.492),
            (-124.66, 449.056, 33, 3.748),
            (-124.66, 441.103, 32, 3.624),
            (-149.731, 443.507, 10, 3.212),
            (-149.731, 451.613, 10, 3.348),
            (-125.895, 406.618, 31, 3.426),
        ]:
            panel(b, x, y, z, n, w=w, h=0.476)
        # Stair and shaft shadows can be compared with the offset third wing.
        for x in (-153.037, -151.551, -150.072):
            riser(b, x, 438.642, z, h=2.164 if x < -151 else 1.826)
        for x, y in (
            (-168.851, 410.415),
            (-168.445, 390.493),
            (-52.305, 412.881),
            (-52.136, 419.441),
            (-62.784, 470.746),
            (-72.413, 438.224),
            (-73.912, 459.922),
        ):
            riser(b, x, y, z)
        for i in range(2):
            for j in range(4):
                x = -155.164 - 5.561 * i
                y = 393.029 + 4.452 * j
                b.box(x, y, z - 0.014, 1.695, 1.395, 0.132, "alloy")
                b.box(x, y, z + 0.101, 1.581, 1.269, 0.11, "porcelain")
        for k in range(3):
            cell_block(b, -57.612 + k * 1.643, 421.091, z)
        for x, y, d in [(-64.196, 462.494, 11.681), (-65.584, 429.234, 7.192)]:
            length = d / 12
            for i in range(12):
                b.box(x, y + i * length, z + 0.028, 3.466, length - 0.061, 0.145, "greyglass")
                b.box(x, y + (i + 0.48) * length, z + 0.059, 3.466, 0.066, 0.137, FRAME)
            for j in range(5):
                b.box(x + (j - 2) * 0.867, y + 5.5 * length, z - 0.041, 0.067, d, 0.214, "porcelain")
