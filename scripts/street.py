import math
import random
from math import cos, pi, sin

import numpy as np
import shapely
from furniture import objects

P = "42 · 道路设施 | Street"


def props(kit, walks, roads, buildings, water):
    objects(kit)
    r = random.Random(519)
    keepout = shapely.union_all([buildings.buffer(0.72), water.buffer(0.63), roads.buffer(0.48)])
    shapely.prepare(keepout)
    placed = []
    apron = None
    if kit.info.get("edition", 0) >= 36:
        from student_lawn import exclusion

        apron = exclusion().buffer(1.2)
        if kit.info.get("edition", 0) >= 44:
            from xinren_plan import reserve

            apron = apron.union(reserve())
        if kit.info.get("edition", 0) >= 49:
            apron = apron.union(shapely.box(-29.597, 148.465, 31.41, 279.184))
        if hasattr(kit, "xinyi"):
            from xinyi_plan import reserve as xinyi_reserve

            apron = apron.union(xinyi_reserve())
            if kit.info["edition"] >= 51:
                from xinyi_court import PAD

                apron = apron.union(PAD.buffer(1.13))
        if hasattr(kit, "xinli"):
            from xinli_plan import reserve as xinli_reserve

            apron = apron.union(xinli_reserve())
        if hasattr(kit, "xinzhi"):
            from xinzhi_plan import reserve as xinzhi_reserve

            apron = apron.union(xinzhi_reserve())
        if hasattr(kit, "eastern"):
            from east_plan import exclusion

            apron = apron.union(exclusion())
        if hasattr(kit, "xincheng"):
            from xincheng_plan import reserve as xincheng_reserve

            apron = apron.union(xincheng_reserve())
        shapely.prepare(apron)
    for uid, g, width in walks:
        if g.length < 23 or min(g.bounds[0], g.bounds[1]) < -1100:
            continue
        for i in np.arange(13, g.length, 30.3):
            p = g.interpolate(i)
            q = g.interpolate(i + 0.23)
            # First reserve their spacing in the original campus-wide plan.
            # Vine lamps and seats replace these proposals before export.
            tag = {"wenyi_proposal": True} if hasattr(kit, "wenyi") and uid == "w855691224" else {}
            if apron is not None and shapely.intersects_xy(apron, p.x, p.y):
                r.random()
                continue
            a = math.atan2(q.y - p.y, q.x - p.x)
            dx, dy = sin(a), -cos(a)
            if -420 < p.x < 445 and 0 < p.y < 926:
                d = width * 0.5 + 0.86
                x = p.x + dx * d
                y = p.y + dy * d
                if (
                    not (
                        kit.info.get("edition", 0) >= 21
                        and (x - 2.5) ** 2 + (y - 48) ** 2 < 16**2
                        or kit.info.get("edition", 0) >= 22
                        and -29.8 < x < 35.1
                        and 285 < y < 353
                        or abs(x - 3) < 8
                        and y < 27
                        or abs(x - 3) < 9
                        and 493 < y < 526
                        or -263 < x < -206
                        and 522 < y < 535
                        or kit.info.get("edition", 0) >= 17
                        and -21 < x < 24
                        and 298 < y < 342
                        or kit.info.get("edition", 0) >= 17
                        and -41 < x < -30
                        and 287 < y < 307
                        or kit.info.get("edition", 0) >= 18
                        and -40 < x < -33
                        and 309 < y < 331
                    )
                    and not shapely.intersects_xy(keepout, x, y)
                    and all((x - j) ** 2 + (y - k) ** 2 > 161 for j, k in placed)
                ):
                    kit.instance(P, "Twin light", (x, y, 0.0), 1, a, **tag)
                    placed.append((x, y))
                if width >= 6:
                    kit.instance(
                        P,
                        "Drain",
                        (p.x + dx * (width / 2 - 0.275), p.y + dy * (width / 2 - 0.275), 0.071),
                        1,
                        a,
                    )
                if r.random() < 0.32 and not shapely.intersects_xy(keepout, p.x - dx * d, p.y - dy * d):
                    seat_x, seat_y = p.x - dx * d, p.y - dy * d
                    if kit.info.get("edition", 0) >= 14 and -255 < seat_x < -199 and 510 < seat_y < 544:
                        continue  # Clear apron in both views of the east entrance.
                    if kit.info.get("edition", 0) >= 17 and -21 < seat_x < 24 and 298 < seat_y < 342:
                        continue
                    if (
                        kit.info.get("edition", 0) >= 21
                        and (seat_x - 2.5) ** 2 + (seat_y - 48) ** 2 < 16**2
                    ):
                        continue
                    kit.instance(P, "Seat", (seat_x, seat_y, 0.009), 1, a, **tag)
    for y in [133, 218, 269, 363, 427, 491]:
        for s in [-1, 1]:
            x = 2.7 + s * (35.2 if y < 280 else 36.7)
            if not shapely.intersects_xy(keepout, x, y):
                kit.instance(P, "Seat", (x, y, 0.052), 1, -s * pi / 2)
                if s == 1:
                    kit.instance(P, "Wayfinder", (x + 0.1, y + 3, 0.02), 1, -pi / 2)
    for x, y in [
        (-41, 123),
        (45, 124),
        (51, 315),
        (-81, 524),
        (-125, 708),
        (135, 710),
        (78, 564),
        (136, 536),
        (-17, 511),
    ]:
        for k in range(10):
            X = x + 0.78 * k
            if not shapely.intersects_xy(keepout, X, y):
                angle = r.uniform(1, 1.43)
                if y == 315 and kit.info.get("edition", 0) >= 53:
                    kit.instance(P, "Bike", (X, 317.148, 0.099), 1, angle, xinli="cycle")
                else:
                    kit.instance(P, "Bike", (X, y, 0.024), 1, angle)
    # Distant scale references; generic people with no individual identity.
    for x, y, a in [
        (18, 39, 0.1),
        (-6, 72, 1.6),
        (-7.3, 73, 1.5),
        (16, 92, 2.1),
        (14.6, 94, 2.14),
        (-22, 125, 3),
        (29, 181, 0.3),
        (20, 287, 2),
        (-9, 297, 2.8),
        (5, 381, 0.5),
        (5, 384, 0.6),
        (-3, 486, 2.9),
        (13, 507, 1.1),
        (-28, 394, 3),
        (11, 767, 0),
        (9, 768, 0),
    ]:
        if not shapely.intersects_xy(water, x, y):
            kit.instance(
                "57 · 行人 | Scale",
                "Walker " + str(r.randrange(4)),
                (x, y, 0.047),
                r.uniform(0.93, 1.074),
                a,
            )
    # Select practical light sources across the core, other lamps use emissive luminaires.
    kit.info["lights"] = [[x, y, 5.66] for x, y in placed if abs(x) < 150 and y < 615][:80]
