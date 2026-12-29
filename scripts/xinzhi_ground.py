"""The east stone inscription belongs to the LOWER block set back from
the flower terraces. Through views remain open at grade on the opposite side.
The paths under the west wing and the raised east entry are separate.
"""

from math import pi
from random import Random

import numpy as np
from academic_bays import guard, joints
from hall_script import install
from identity import PROPS, shapes
from inscriptions import tablet
from shapely import box
from shapely.affinity import scale
from street import P
from xinzhi import lattice
from xinzhi_plan import (
    ABUT,
    APRON,
    BADGE_Y,
    BASE,
    BASIS,
    DECK,
    EAST_WALL,
    FOOT,
    GROUP,
    LOW,
    LOW_N,
    LOW_S,
    LOW_SE,
    LOW_SW,
    WALL_H,
    WALL_N,
    WALL_S,
)
from xinzhi_roof import bank


def component(kit, name, **t):
    return kit.mesh(GROUP, "四教 · " + name, host=BASE, basis=BASIS, **t)


def sign(kit):
    x, y, z = EAST_WALL, BADGE_Y, 9.038
    with kit.mesh(
        GROUP,
        "信智楼 · 东墙铭牌与校徽",
        **PROPS,
        reference="HDU 00, 0197",
        font_basis="Ten individual profiles from photo 00",
    ) as b:
        b.rod((x - 0.02, y, z), (x + 0.11, y, z), 0.639, "pewter", 96)
        b.rod((x + 0.11, y, z), (x + 0.123, y, z), 0.628, "metalback", 96)
        tablet(
            b,
            scale(shapes()["emblem"], 1.233, 1.233, origin=(0, 0)),
            (x, y, z),
            pi / 2,
            0.122,
            0.148,
            "shield",
            "shield",
            False,
        )
    install(kit, GROUP, (x, y - 0.046, 7.928), 0.843)
    kit.text(
        GROUP,
        "Research Center for Advanced Science and Technology",
        (x + 0.053, y - 0.045, 7.307),
        0.325,
        "brushed",
        pi / 2,
    )


def wrap(b, g, z, cap=True, wall="hallstone"):
    b.solid(g, -0.26, z - 0.241, wall, "roofFelt")
    crown = g.difference(g.buffer(-0.186, join_style="mitre"))
    b.solid(crown, z - 0.25, z - 0.059, wall)
    if cap:
        b.solid(crown.buffer(0.049, join_style="mitre"), z - 0.063, z, "zinc")
    joints(b, g.buffer(-0.192, join_style="mitre"), z - 0.241, 7.11, 6.34, "roofRepair", 0.075)


def slots(s, xx, h):
    for j, x in enumerate(xx):
        # Tall lights punctuate a low wall. Add a single ventilator in
        # each pair, hinged at the head like the photograph.
        lattice(s, x - 0.419, x + 0.419, 0.131, h - 0.122, 0.038, 1, "slatesash", 14, 0.071)
        if j < 2:
            s.b.poly(
                [
                    (*s.point(a, t), z)
                    for a, t, z in [
                        (x - 0.385, 0.402, 3.65),
                        (x + 0.385, 0.402, 3.65),
                        (x + 0.385, 0.107, 4.298),
                        (x - 0.385, 0.107, 4.298),
                    ]
                ],
                "ivoryglass",
            )
            s.box(x, 0.401, 3.625, 0.772, 0.049, 0.062, "steel")
            for k in (x - 0.391, x + 0.391):
                s.b.rod((*s.point(k, 0.401), 3.665), (*s.point(k, 0.105), 4.302), 0.028, "zinc", 6)


def clerestory(s, levels, bays, rng, width=1.136):
    n = (s.length - 1.34) / bays
    for j in range(bays):
        x = 0.67 + (j + 0.5) * n
        for level in levels:
            s.box(x, 0.048, level, width + 0.115, 0.144, 2.349, "greycourse")
            s.box(
                x,
                0.109,
                level + 0.063,
                width,
                0.064,
                2.175,
                rng.choice(["greyglass", "slatesash", "clearview", "lit", "shutter"]),
            )
            for h in (0.098, 1.716, 2.244):
                s.box(x, 0.145, level + h, width, 0.052, 0.045, "railgrey")
            s.box(x, 0.143, level + 0.098, 0.053, 0.061, 2.112, "steel")
            s.box(x, 0.096, level - 0.022, width + 0.163, 0.194, 0.113, "forestone")


def east(kit):
    x = EAST_WALL
    with component(kit, "东南 · 三道窄窗和刻字墙") as b:
        # Separate slab over the forecourt, inset open stair light court
        # behind the last bay. The pillar screen faces the raised access.
        well = box(-82.613, 303.593, -75.332, 308.307)
        body = LOW_SE.difference(well)
        wrap(b, body, WALL_H, wall="galleryStone" if kit.info.get("edition", 0) >= 57 else "hallstone")
        b.solid(well, 0.113, 5.196, "hallstone", "roofFelt")
        slots(b.frame((x, WALL_S), (x, WALL_N)), [3.728, 5.414, 12.084], WALL_H)
        s = b.frame((x, WALL_N), (-108.441, WALL_N))
        for k in range(5):
            u = 0.71 + 1.464 * k
            s.box(u, 0.066, DECK, 0.811, 0.148, 2.963, "shutter")
            s.box(u, 0.149, DECK, 0.149, 0.055, 2.886, "steel")
        lattice(s, 7.333, 32.627, DECK + 0.006, 9.184, 0.148, 21, "slatesash", 3, 0.085)
        for k in range(6):
            s.box(7.31 + 5.068 * k, 0.237, DECK, 0.556, 0.421, 3.605, "hallstone")
        # The road-facing return has much sparser openings.
        clerestory(b.frame((-108.442, WALL_S), (x, WALL_S)), (1.114, 5.836), 14, Random(74), 1.318)
        bank(b, -86.419, 291.842, WALL_H - 0.241, 10, True, True)
        bank(b, -88.411, 291.856, WALL_H - 0.241, 8, True)
    sign(kit)
    with component(kit, "东北 · 五条阶状采光带") as b:
        # Face of the easternmost parapet is almost over the first riser.
        # Each roof section has its own flashing and rear strip of glass.
        depth = 5.703
        for j in range(5):
            front = FOOT - depth * j
            rear = front - depth
            z = 7.166 + j * 0.552
            y = 365.642
            slab = box(rear - 0.013, ABUT, front, y)
            wrap(b, slab, z)
            b.solid(slab.buffer(-0.297, join_style="mitre"), z - 0.242, z - 0.149, "soil", "greenroof")
            if j:
                s = b.frame((front, ABUT), (front, y))
                lattice(
                    s, 0.163, s.length - 0.161, z - 0.531, z - 0.083, 0.027, 14, "greyglass", 1, 0.079
                )
            s = b.frame((rear, y), (front, y))
            for k in range(3):
                s.box(0.917 + 1.921 * k, -0.059, 1.259, 0.913, 0.137, 1.584, "greyglass")
        # Lateral gaps have low stone parapets against the stair.
        b.solid(box(-89.291, ABUT, FOOT - depth * 5, 365.633), -0.128, 9.363, "hallstone", "roofFelt")
        s = b.frame((FOOT, ABUT), (-88.745, ABUT))
        for k in range(5):
            s.box(
                k * depth + 2.794, 0.147, 0.167, depth - 0.321, 0.348, 7.029 + k * 0.522, "greycourse"
            )
            s.box(k * depth + 2.794, 0.337, 4.671 + k * 0.552, depth - 0.363, 0.046, 1.129, "shutter")
        clerestory(b.frame((-88.619, 365.642), (FOOT, 365.642)), (1.133, 4.78), 12, Random(77))


def west(kit, t):
    r = Random("Fourth/behind")
    with component(kit, "西北角 · 设备层与折墙", **t) as b:
        # The western footway passes below the suspended wing.
        wrap(b, LOW_N, 9.816)
        slots(b.frame((-178.427, 365.642), (-178.427, 349.715)), [5.144, 6.463, 11.758], 9.816)
        clerestory(b.frame((-89.119, 365.642), (-162.407, 365.642)), (1.107, 5.388), 30, r, 1.357)
        s = b.frame((-178.427, 349.715), (-161.018, 339.43))
        lattice(s, 0.561, s.length - 0.734, 1.654, 3.562, 0.05, 12, "greyglass", 2)
        bank(b, -166.931, 347.284, 9.575, 11, True, True)
        bank(b, -164.673, 346.029, 9.575, 10, True)
        s = b.frame((-161.018, 339.43), (-148.552, 339.43))
        clerestory(s, (1.127, 6.435), 4, r, 1.243)
        s = b.frame((-148.552, 340.874), (-90.137, 340.874))
        clerestory(s, (1.236, 6.378), 23, r, 1.421)
    with component(kit, "西南角 · 玻璃倒角和窄窗") as b:
        wrap(b, LOW_SW, 9.835)
        slots(b.frame((-169.107, 302.444), (-169.107, 286.372)), [4.349, 5.661, 12.52], 9.835)
        s = b.frame((-162.033, 307.692), (-169.107, 302.444))
        lattice(s, 0.189, s.length - 0.219, 0.162, 9.446, 0.061, 6, "greyglass", 8)
        for j in range(2):
            s = b.frame((-149.383, 307.692), (-162.033, 307.692))
            s.box(7.546, 0.057, 2.751 + 4.114 * j, 2.864, 0.107, 0.612, "zinc")
            s.box(7.546, 0.114, 2.818 + 4.114 * j, 2.717, 0.057, 0.461, "shutter")
            s.box(7.546, 0.113, 2.782 + 4.114 * j, 2.964, 0.216, 0.054, "forestone")
        clerestory(b.frame((-169.107, 286.372), (-149.123, 286.372)), (1.523, 5.974), 7, r)
        bank(b, -166.705, 298.616, 9.594, 4, False, True)
        bank(b, -166.974, 296.517, 9.594, 4, False)
    with component(kit, "南面 · 裙房与西廊柱网") as b:
        wrap(b, LOW_S, 9.581)
        clerestory(b.frame((-148.946, 287.328), (-108.804, 287.328)), (1.314, 5.625), 16, r)
        clerestory(b.frame((-108.804, 307.711), (-148.946, 307.711)), (1.014, 5.819), 16, r)
        # West bridge at intermediate level with a pedestrian walk below.
        deck = box(-159.916, 306.856, -149.647, 340.567)
        b.solid(deck, DECK - 0.386, DECK, "soffit", "forestone")
        for x in (-159.413, -150.182):
            for y in (312.833, 319.042, 327.584, 334.132):
                b.box(x, y, 0.049, 0.518, 0.534, LOW + 0.031, "soffit")
                b.box(x, y, 0.031, 0.591, 0.596, 0.591, "greycourse")
            b.box(x, 323.619, LOW - 0.524, 0.675, 33.182, 0.568, "soffit")
        for x in (-159.85, -149.71):
            guard(b, [(x, 307.698), (x, 339.432)], DECK, 1.108, "railgrey", True)
        for y in (307.67, 339.478):
            b.box(-154.879, y, DECK, 4.991, 0.231, 3.763, "railgrey")
            b.box(-154.879, y, DECK + 0.028, 4.761, 0.292, 3.444, "clearview")
            b.box(-154.879, y, DECK, 0.047, 0.362, 3.47, "zinc")
        # The ring projects above the low roofs. The dark set-back belt
        # is closed except over the two deliberately open access galleries.
        for x1, x2, y1, y2, z in [
            (-160.913, -149.041, 290.986, 307.427, 9.488),
            (-149.149, -108.861, 290.986, 306.856, 9.292),
            (-108.889, -90.42, 290.973, 308.91, 9.582),
            (-160.884, -90.152, 341.079, 359.184, 9.521),
        ]:
            b.solid(box(x1, y1, x2, y2), z, LOW + 0.026, "railgrey")


def porch(kit):
    with component(kit, "入口架空层 · 柱与顶板") as b:
        b.solid(APRON, -0.212, DECK, "greycourse", "forestone")
        # Internal monumental columns line up with the V seats above.
        for x in (-90.516, -100.578, -107.822):
            for y in (310.194, 316.727, 324.626, 332.571, 340.248):
                if x > -96 and y in (324.626, 332.571):
                    continue
                b.box(x, y, DECK - 0.072, 0.706, 0.701, LOW - DECK + 0.158, "soffit")
                b.box(x, y, DECK - 0.028, 0.791, 0.793, 1.017, "greycourse")
            b.box(x, 325.472, LOW - 0.434, 0.891, 31.352, 0.491, "soffit")
        for y in np.arange(312.803, 340.014, 4.447):
            for x in (-92.617, -98.191, -104.684):
                b.box(x, y, LOW - 0.211, 0.666, 1.219, 0.177, "aluminium")
                b.box(x, y, LOW - 0.236, 0.54, 1.123, 0.029, "luminaire")
        for y in (309.347, 340.648):
            for j in range(3):
                x = -96.393 - j * 4.49
                b.box(x, y, DECK - 0.009, 3.894, 0.138, 3.264, "zinc")
                b.box(x, y, DECK, 3.651, 0.161, 3.118, "greyglass")
                b.box(x, y, DECK, 0.078, 0.212, 3.246, "zinc")
                for dx in (-0.223, 0.223):
                    b.box(x + dx, y, DECK + 0.86, 0.043, 0.364, 0.662, "alloy")
        for y in (310.227, 339.804):
            kit.instance(P, "Seat", (-91.833, y, DECK), 1, 0 if y < 330 else pi, xinzhi="gallery")
    with component(kit, "院内 · 下行楼梯和扶手") as b:
        # Inferred topography: the descending diagonal seen under the
        # trusses leads to the lower courtyard. Keep a transverse route
        # at both ends. Align the upper end with the open entrance bay.
        x0 = -109.123
        y = 328.671
        width = 5.921
        tread = 0.434
        z0 = 0.099
        for j in range(33):
            step = tread + (2.113 if j in (10, 21) else 0)
            z = DECK - (j + 1) * (DECK - z0) / 33
            b.box(x0 - step * 0.5, y, -0.112, step + 0.014, width, z + 0.041, "greycourse")
            b.box(x0 - step * 0.5, y, z - 0.078, step + 0.024, width, 0.078, "steps")
            for s in (-1, 1):
                y0 = y + width * 0.488 * s
                dz = (DECK - z0) / 33 if j < 32 else 0
                if j % 2 == 0 or step > 1.0:
                    b.cyl(x0 - 0.094, y0, z, 1.062, 0.034, "zinc", 7)
                for h in (0.392, 0.708, 1.027):
                    b.rod((x0, y0, z + h + dz), (x0 - step, y0, z + h), 0.027, "zinc", 7)
            x0 -= step
        for a, c in [(309.116, y - width / 2), (y + width / 2, 340.733)]:
            guard(b, [(-109.032, a), (-109.032, c)], DECK, 1.073, "zinc", True)


def floors(kit, t):
    east(kit)
    west(kit, t)
    porch(kit)
