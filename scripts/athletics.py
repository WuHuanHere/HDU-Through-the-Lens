"""Two tracks, three football grounds, distinct supporting sport surfaces.

OSM records the enclosures, not the official playing dimensions. Fit a
pair of semicircles to the bounding box and leave space for inner kerbs.
The estimates below are for visualization, never a race certification.
"""

from math import cos, pi, sin, tau

from shapely import LineString, box, union_all
from sport import SPORT, curved_seats

FIELDS = {"r7814516": "w547180568", "r7814546": "w547182797"}
POST = "后拉式球门"
SOIL = 0.083
PAINT = 0.087
CREDITS = "OSM, HDU 18 and 0203. Surface, painted lines, bulbs and equipment are estimates."


def net(kit):
    """Shared metre-scale goal. Crossbar and net meet, including the
    roof, side returns, slackened back and the support at each end."""
    with kit.mesh("MASTER", POST) as b:
        b.rod((-3.72, 0, 2.5), (3.72, 0, 2.5), 0.059, "white", 16)
        for side in (-1, 1):
            x = side * 3.715
            b.cyl(x, 0, 0, 2.496, 0.057, "white", 16)
            b.wire([(x, 0, 2.5), (x, 0.91, 2.411), (x, 1.81, 0.042), (x, 0, 0.042)], 0.033, "white", 8)
            b.rod((x, 0.481, 0.077), (x, 0.018, 0.642), 0.021, "white")
            b.cyl(x, 1.789, -0.03, 0.083, 0.126, "railgrey")
        b.rod((-3.73, 1.81, 0.043), (3.73, 1.81, 0.043), 0.03, "white")

        def p(u, v):
            slack = 1 - u * u
            if v < 0:
                return (
                    3.714 * u,
                    (v + 1) * 0.91,
                    2.499 - 0.086 * (v + 1) - slack * (0.135 * (v + 1) - 0.14 * v * (v + 1)),
                )
            return (
                3.714 * u,
                0.911 + 0.903 * v + slack * 0.114 * sin(v * pi),
                2.407 - 2.363 * v - 0.135 * slack * (1 - v),
            )

        for i in range(57):
            u = i / 28 - 1
            b.wire([p(u, v) for v in (-1, -0.5, 0, 0.25, 0.5, 0.75, 1)], 0.005, "fieldPaint", 4)
        for i in range(-7, 19):
            v = i / (7 if i < 0 else 18)
            b.wire([p(u / 5, v) for u in range(-5, 6)], 0.006 if i else 0.009, "fieldPaint", 4)
            if v >= 0:
                for s in (-1, 1):
                    x, y, z = p(s, v)
                    b.rod((x, 0, z), (x, y, z), 0.005, "fieldPaint", 4)
        for s in (-1, 1):
            for j in range(1, 14):
                y = j * 0.129
                a = p(s, (y / 0.91 - 1) if j <= 7 else (y - 0.91) / 0.9)
                b.rod(a, (a[0], y, 0.042), 0.005, "fieldPaint", 4)


def arc(b, x, y, r, start, stop, wd=0.104, z=PAINT):
    n = max(6, round(r * (stop - start) / 0.649))

    def pt(i, q):
        a = start + (stop - start) * i / n
        return (x + q * cos(a), y + q * sin(a), z)

    for j in range(n):
        b.poly(
            [pt(j, r - wd / 2), pt(j, r + wd / 2), pt(j + 1, r + wd / 2), pt(j + 1, r - wd / 2)],
            "fieldPaint",
        )


def markings(b, x, y, w, d):
    h = d / 2

    def line(u, v, a, c):
        b.box(x + u, y + v, PAINT - 0.002, a, c, 0.003, "fieldPaint")

    for side in (-1, 1):
        line(side * w / 2, 0, 0.109, d)
        line(0, side * h, w + 0.08, 0.109)
        for width, depth in ((40.32, 16.5), (18.32, 5.5)):
            line(0, side * (h - depth), width, 0.107)
            for k in (-1, 1):
                line(k * width / 2, side * (h - depth / 2), 0.104, depth)
        spot = y + side * (h - 11)
        b.cyl(x, spot, PAINT - 0.002, 0.004, 0.132, "fieldPaint", 18)
        centre = pi * (1 + side / 2)
        arc(b, x, spot, 9.15, centre - 0.9259, centre + 0.9259)
        for k in (-1, 1):
            start = (pi / 2 if k == 1 else 0) if side < 0 else (pi if k > 0 else 3 * pi / 2)
            arc(b, x + k * w / 2, y + side * h, 1, start, start + pi / 2)
    b.cyl(x, y, PAINT - 0.002, 0.004, 0.132, "fieldPaint", 18)
    line(0, 0, w, 0.107)
    arc(b, x, y, 9.15, 0, tau)


def flood(b, x, y, side):
    b.cyl(x, y, -0.07, 0.413, 0.312, "cap", 12)
    b.cyl(x, y, 0.303, 0.128, 0.28, "railgrey", 12)
    b.cyl(x, y, 0.406, 19.76, 0.184, "silver", 12, 0.092)
    b.box(x, y, 19.811, 0.225, 3.126, 0.105, "steel")
    b.box(x, y, 20.765, 0.121, 3.126, 0.057, "steel")
    for i in (-1, 1):
        b.rod((x, y, 18.959), (x, y + i * 1.416, 19.882), 0.043, "steel")
        b.box(x, y + i * 1.326, 19.799, 0.076, 0.08, 1.105, "steel")
    for j in range(5):
        v = y + (j - 2) * 0.597
        b.box(x, v, 19.874, 0.254, 0.561, 0.698, "railgrey")
        for dz in (19.924, 20.252):
            b.box(x - side * 0.134, v, dz, 0.042, 0.487, 0.291, "lamp")
            b.box(x - side * 0.203, v, dz + 0.291, 0.201, 0.536, 0.014, "silver")
    for i in (-1, 1):
        for k in (-1, 1):
            b.cyl(x + 0.155 * i, y + 0.155 * k, 0.423, 0.056, 0.027, "railgrey", 6)


def oval(f):
    a, c, d, e = f.g.bounds
    x, y = (a + d) / 2, (c + e) / 2
    r = (d - a) / 2
    h = (e - c) / 2 - r
    return x, y, r, h, LineString([(x, y - h), (x, y + h)])


def aprons(items):
    """The public walkway finishes flush where it meets the playing surface.
    The mapped centreline continues to run across this change of finish."""
    from courts import basketball

    cuts = []
    for f in items:
        if f.uid in FIELDS:
            _, _, radius, _, stem = oval(f)
            cuts.append(stem.buffer(radius + 0.077, quad_segs=60))
        for x, y in basketball(f.uid):
            cuts.append(box(x - 7.408, y - 13.938, x + 7.408, y + 13.938))
    return union_all(cuts)


def circuit(kit, f):
    x, y, r, h, stem = oval(f)
    lane = min(1.22, r / 39.5)
    inner = r - 8 * lane

    def loop(radius):
        return stem.buffer(radius, quad_segs=60)

    def edge(radius, size):
        return loop(radius + size / 2).difference(loop(radius - size / 2))

    ground = loop(r + 0.077)
    apron = loop(r + (0.986 if x < 0 else 1.87))
    centre = loop(inner - 0.151)
    assert f.g.is_valid
    with kit.mesh(SPORT, "西跑道" if x < 0 else "东跑道", track=f.uid, basis=CREDITS) as b:
        b.plane(apron.difference(ground), 0.069, "runOff")
        b.plane(ground.difference(centre), 0.072, "cinder")
        paint = kit.info.get("edition", 0) >= 68
        for i in range(9):
            b.plane(
                edge(r - i * lane, 0.066),
                0.07238 if paint else 0.076,
                "laneChalk" if paint else "stripe",
            )
        b.plane(centre, 0.073, "laneRed")
        if x < 0 and kit.info.get("edition",0) >= 70:
            from track_paint import linework

            linework(b,x,y,r,h,lane)
        # White inner sill with gaps beside the two access points.
        rail = edge(inner - 0.092, 0.073)
        for u in (-1, 1):
            rail = rail.difference(box(x - r, y + u * (h - 2) - 1.65, x, y + u * (h - 2) + 1.65))
        b.solid(rail, 0.07, 0.117, "fieldPaint", bottom=False)
        for i in range(8):
            xx = x - r + (i + 0.5) * lane
            b.box(xx, y - h + 10, 0.075, lane, 0.096, 0.002, "fieldPaint")
            b.box(xx, y + h - 6, 0.075, lane, 0.083, 0.002, "fieldPaint")
            # Stagger on bends, tangential stagger width for lanes 2-8.
            r0 = r - (7.5 - i) * lane
            angle = pi + tau * i * lane / r0
            b.box(
                x + cos(angle) * r0,
                y - h + sin(angle) * r0,
                0.075,
                lane,
                0.081,
                0.002,
                "fieldPaint",
                angle,
            )
            for k in range(4):
                b.box(
                    xx,
                    y - h + 11.74 + 2.21 * k,
                    0.075,
                    0.23,
                    0.062,
                    0.002,
                    "yellow" if k == 1 else "stripe",
                )
        for side in (-1, 1):
            for dy in (-h - 4.875, 0, h + 5.249):
                if side < 0 and x < 0 and dy == 0:
                    continue
                flood(b, x + side * (r + 1.47), y + dy, side)
    if x < 0:
        with kit.mesh(SPORT, "南北弧形看台", basis="HDU 18, seats inferred") as b:
            curved_seats(b, x, y, r, h)
            # Continuous rear walk and waist-high guard following the
            # same ellipse. The two centres are open to the apron.
            for side in (-1, 1):

                def at(t, rad, z=2.353):
                    return (x + cos(t) * rad, y + side * (h + sin(t) * rad), z)

                for i in range(68):
                    lo = pi * (0.105 + 0.79 * i / 68)
                    hi = pi * (0.105 + 0.79 * (i + 1) / 68)
                    mid = (lo + hi) * 0.5
                    u, v, _ = at(mid, r + 6.21)
                    b.box(u, v, 0.024, 2.027, 2.012, 2.341, "concrete", side * mid)
                    b.box(u, v, 2.361, 2.029, 2.021, 0.048, "cap", side * mid)
                    for z in (2.749, 3.427):
                        b.rod(at(lo, r + 7.135, z), at(hi, r + 7.135, z), 0.038, "silver", 6)
                    b.cyl(*at(lo, r + 7.135), 1.084, 0.041, "silver", 6)
    return (
        dict(uid=f.uid, x=x, y=y, r=r, h=h, lane=lane, inner=inner),
        centre,
        loop(r + (7.301 if x < 0 else 1.97)),
    )


def games(kit, items):
    from courts import courts
    from grandstand import footprint

    idx = {f.uid: f for f in items}
    areas = [footprint()]
    meta = kit.info["athletics"] = dict(grounds=[], fields=[], courts=[])
    net(kit)
    for oid, pid in [*FIELDS.items(), (None, "w362972610")]:
        f = idx[pid]
        if oid:
            ring, limit, apron = circuit(kit, idx[oid])
            x, y = ring["x"], ring["y"]
            assert abs(x - f.xy[0]) < 1 and abs(y - f.xy[1]) < 1
            w, d = (67.568, 101.82) if x < 0 else (64.208, 100.589)
            meta["grounds"].append(ring)
            areas.append(apron)
        else:
            limit = f.g
            x, y = f.xy
            w, d = 62.335, 97.723
            areas.append(limit)
        lines = box(x - w / 2, y - d / 2, x + w / 2, y + d / 2)
        grass = lines.buffer(2.435, quad_segs=10).intersection(limit)
        # A grass plane never reaches a running lane, even at a corner flag.
        assert grass.covers(lines.buffer(0.438)), (
            pid,
            x,
            y,
            w,
            d,
            limit.bounds,
            lines.difference(grass).bounds,
        )
        delta = lines.boundary.distance(limit.boundary)
        meta["fields"].append(dict(uid=f.uid, x=x, y=y, w=w, d=d, margin=delta, area=grass.area))
        with kit.mesh(SPORT, f.name or "西北田径场 · 天然草坪", field=f.uid, basis=CREDITS) as b:
            b.plane(grass, SOIL, "matchGrass")
            if oid is None:
                b.plane(limit.difference(grass), 0.076, "runOff")
            markings(b, x, y, w, d)
        for side in (-1, 1):
            kit.instance(
                SPORT, POST, (x, y + side * d / 2, SOIL), theta=pi if side < 0 else 0, goal=f.uid
            )
    for f in items:
        if (
            f["leisure"] == "pitch"
            and f["sport"] in ("basketball", "tennis", "volleyball")
            and -415 < f.xy[0] < 465
            and 0 < f.xy[1] < 904
        ):
            areas.append(courts(kit, f, meta))
        if f["leisure"] == "swimming_pool":
            areas.append(f.g)
            if f.uid != "w512992156":
                with kit.mesh(SPORT, f.name or "露天游泳池") as b:
                    b.solid(f.g, 0, 0.19, "white", "lake")
    if kit.info.get("edition",0) >= 70:
        from field_team import race
        race(kit)
    return union_all(areas)
