"""Facade modules in tangent frames. Retain courtyards and roof perimeters."""

import math
import random
from math import pi

from facade import facade
from landmarks import gym, library, shelter
from mesh import polygons, rings, segments
from shapely.geometry import box


def context(kit, f, t):
    h = t["height_m"]
    with kit.mesh("10 · 周边 | Context", f.name or f.uid, **t) as b:
        b.solid(f.g, -0.3, h, ["context", "city", "far"][int(f.uid[1:]) % 3], "roof")
        for ring in rings(f.g.simplify(0.52)):
            for p, q in segments(ring.coords):
                wall = b.frame(p, q)
                l = wall.length
                if l < 7.5:
                    continue
                if math.dist(f.xy, (0, 385)) > 885:
                    for j in range(t["storeys"]):
                        wall.box(
                            l * 0.5, 0.05, 1.02 + j * h / t["storeys"], l * 0.84, 0.14, 1.51, "glass3"
                        )
                    continue
                for j in range(t["storeys"]):
                    wall.box(
                        l * 0.5,
                        0.05,
                        1.02 + j * h / t["storeys"],
                        l * 0.88,
                        0.14,
                        1.54,
                        "glass3" if j % 4 else "glass",
                    )
                for j in range(1, int(l / 5)):
                    wall.box(l * j / int(l / 5), 0.14, 0, 0.42, 0.15, h, "context")


def build(kit, f, t):
    kind = t["building_type"]
    if kind == "stand" and kit.info.get("edition", 0) >= 62:
        from grandstand import build as stand_2024

        return stand_2024(kit, f, t)
    if kit.info.get("edition", 0) >= 61:
        from east_plan import NAMES

        if f.uid in NAMES:
            from east_wings import build as east

            return east(kit, f, t)
    if kit.info.get("edition", 0) >= 58 and f.uid in ("w502268387", "w514960907", "w514960908"):
        from xincheng import build as sixth

        return sixth(kit, f, t)
    if kit.info.get("edition", 0) >= 55 and f.uid in ("r9743568", "w700999811"):
        from xinzhi import build as fourth

        return fourth(kit, f, t)
    if kit.info.get("edition", 0) >= 52 and f.uid == "w502268384":
        from xinli import build as third

        return third(kit, f, t)
    if kit.info.get("edition", 0) >= 50 and f.uid in ("w502268386", "w512993535", "w512993536"):
        from xinyi import build as second
        from xinyi import link

        return (second if f.uid == "w502268386" else link)(kit, f, t)
    if kit.info.get("edition", 0) >= 44 and f.uid == "w502268385":
        from xinren import build as first

        return first(kit, f, t)
    if kit.info.get("edition", 0) >= 40 and f.uid == "w514960909":
        from xinbo_link import build as footbridge

        return footbridge(kit, f, t)
    if kit.info.get("edition", 0) >= 39 and f.uid == "w362975664":
        from xinbo import build as seven

        return seven(kit, f, t)
    if kit.info.get("edition", 0) >= 36 and f.uid == "w502268395":
        from student import build as hall

        return hall(kit, f, t)
    if kit.info.get("edition", 0) >= 34 and f.uid == "w502268394":
        from xinda import build as xinda

        return xinda(kit, f, t)
    if kit.info.get("edition", 0) >= 32 and kind == "canteen":
        from dining import EAST, WEST
        from dining import build as dining

        if f.uid in [EAST, WEST]:
            return dining(kit, f, t)
    if kit.info.get("edition", 0) >= 30 and f.uid == "w502268389":
        from xinyuan import build as eighth

        return eighth(kit, f, t)
    if kind == "dorm" and kit.info.get("edition", 0) >= 16:
        if kit.info["edition"] >= 24:
            from lodging import housing

            if kit.info["edition"] >= 25 and housing(f) == "graduate":
                from graduate import build as graduate

                return graduate(kit, f, t)
            if housing(f) in ("court", "east", "tower"):
                from wenyi import build as rank

                return rank(kit, f, t)
        from residence import build as residence

        return residence(kit, f, t)
    if kind == "shelter" and kit.info.get("edition", 0) >= 17:
        from orchid import pavilion

        return pavilion(kit, f, t)
    if kind == "shelter":
        return shelter(kit, f, t)
    if kind == "arena" and kit.info.get("edition", 0) >= 13:
        from arena import build as arena

        return arena(kit, f, t)
    if kind == "arena":
        return gym(kit, f, t)
    if kind == "library" and kit.info.get("edition", 0) >= 12:
        from reading_room import build as reading

        return reading(kit, f, t)
    if kind == "library":
        return library(kit, f, t)
    if kind == "context":
        return context(kit, f, t)
    group = "31 · 生活区 | Residence" if kind in ("dorm", "canteen") else "30 · 教研 | Faculty"
    if kind in ("annex", "stand", "service", "student", "link"):
        group = "32 · 服务 | Facilities"
    n, h = t["storeys"], t["height_m"]
    g = f.g if "correction" in t else f.g.simplify(0.27)
    if kind == "podium":
        g = g.difference(box(-76.6, 302, -38, 338))
    rand = random.Random(int(f.uid[1:]))
    title = f.name or f.uid
    mat = {
        "link": "cream",
        "podium": "cream",
        "annex": "zinc",
        "dorm": "brick2",
        "stand": "cream",
        "hotel": "scarlet",
    }.get(kind, "brick")
    living = kind == "link" and f.xy[1] > 625 and kit.info.get("edition", 0) >= 16
    if living:
        mat = "limewash"
    if kind == "dorm" and n > 10:
        mat = "cream"
    if kind == "dorm" and rand.random() < 0.26:
        mat = "clay"
    with kit.mesh(group, title, **t) as b:
        if kind == "stand":
            from sport import stand

            return stand(b, f)
        b.solid(g, 4.4 if kind == "link" else -0.25, h, mat, "roof")
        if kind == "link":
            for ring in rings(g):
                for p, q in segments(ring.coords):
                    wall = b.frame(p, q)
                    l = wall.length
                    if l < 4:
                        continue
                    wall.box(l * 0.5, 0.05, 5.13, l - 0.61, 0.139, h - 5.48, "glass3")
                    wall.box(l * 0.5, 0.07, h, l, 0.36, 0.14, "white")
                    wall.box(l * 0.5, 0.07, 4.96, l, 0.31, 0.18, "buffcoat" if living else "brick2")
                    cells = max(1, round(l / 1.48))
                    for j in range(cells):
                        wall.box(
                            0.37 + j * (l - 0.74) / cells, 0.187, 5.13, 0.089, 0.16, h - 5.48, "silver"
                        )
                    for j in range(1, 3):
                        wall.box(j * l / 3, -0.55, 0, 0.58, 0.58, 4.41, "cream")
            return
        if kind == "podium":
            return
        if g.area > 500:
            core = g.buffer(-5.4)
            for p in polygons(core):
                if p.area < 8:
                    continue
                x, y = p.representative_point().coords[0]
                b.box(x, y, h, 6.75, 5.33, 2.17, mat)
                b.box(x, y, h + 2.17, 7.19, 5.81, 0.24, "cap")
                for i in [-1, 1]:
                    b.box(x + 1.4 * i, y - 2.68, h + 0.34, 1.84, 0.14, 1.27, "zinc")
                if kind != "dorm":
                    b.cyl(x + 1, y, h + 2.41, 3.6, 0.049, "silver", 7)
    with kit.mesh(group, title + " · 立面", osm=f.uid, basis="procedural reconstruction") as b:
        for ring in rings(g):
            for p, q in segments(ring.coords):
                side = b.frame(p, q)
                facade(b, side, n, h, kind, rand, side.length > 23 and kind not in ("link", "podium"))
                if kind == "school" and side.length > 21 and side.u > 0.98:
                    length = side.length
                    # Light upper-storey screen and interrupted roof rails visible in HDU 2/5/14.
                    if (
                        f.uid in ("w502268385", "w502268386") and max(p[1], q[1]) < 137
                    ) or f.uid == "w362975664":
                        side.box(length * 0.5, 0.36, h - 0.86, length + 0.76, 1.21, 0.36, "cream")
                        for i in range(round(length / 1.22) + 1):
                            d = i * length / round(length / 1.22)
                            side.box(d, 0.63, h - 3.75, 0.074, 0.65, 2.89, "white")
                        for i in range(5):
                            x = length * (i + 0.5) / 5
                            side.box(x, 0.175, 0.14, 0.56, 0.735, h - 3.74, "cream")
                            side.box(x, 0.36, h - 4.02, 1.01, 1.01, 0.285, "white")
                        for z in (h - 3.87, h - 3.58, h - 3.31):
                            side.box(length * 0.5, 0.69, z, length, 0.585, 0.11, "white")
                        for j in range(2):
                            side.box(0.61 + 1.2 * j, 0.63, 0.1, 0.745, 1.15, h + 1.64, "scarlet")
                        side.box(0.86, 0.63, h + 1.73, 3.06, 1.25, 0.17, "cream")
                    if length > 26:
                        for dz in (1.11, 1.52):
                            side.box(length * 0.5, -0.16, h + dz, length - 0.7, 0.059, 0.048, "silver")
                        for i in range(round(length / 1.78)):
                            side.box(0.51 + i * 1.78, -0.16, h + 0.72, 0.057, 0.057, 0.83, "silver")
    if kind == "fins":
        if kit.info.get("edition", 0) >= 17:
            from forum import hall

            return hall(kit)
        with kit.mesh(group, "四教 · 东台阶与连廊", ref="19") as b:
            for k in range(26):
                b.box(-41.82 - k * 1.32, 320, 0.06, 1.36, 13.32, 0.29 * (k + 1), "granite")
                for dy in (-12, 12):
                    b.box(-41.82 - k * 1.32, 320 + dy, 0.06, 1.36, 9.68, 0.296 * (k + 1), "grass")
            for y in (
                (339.5, 351.5, 364.5)
                if kit.info.get("edition", 0) >= 16
                else (290.8, 301, 339.5, 351.5, 364.5)
            ):
                b.box(-40.14, y, 0.09, 1.2, 1.55, 7.93, "stone2")
            for y in (313.5, 320, 326.5):
                b.rod((-41.2, y, 1.13), (-75.1, y, 8.55), 0.063, "silver")
                for j in range(9):
                    b.cyl(-41.42 - j * 4.1, y, 0.29 + 0.87 * j, 0.936, 0.043, "silver")
            for j in range(8):
                b.box(-58.55, 343 + j * 3.38, 8.005, 33.4, 2.91, 0.083, "turf")
            if kit.info.get("edition", 0) >= 16:
                from inscriptions import centre

                return centre(kit, group)
            b.box(-39.91, 296, 0.11, 1.24, 12, 6.84, "granite")
        kit.text(group, "前沿科学技术研究中心", (-39.24, 296, 5.1), 0.78, "gold", pi / 2)
