"""Background buildings with distinct walls, window ribbons, rooflines and lighting.

Use the same footprints for modelling and the context audit. A single orthogonal
block-out is retained below the road for subway envelopes. Positive layers only
inform hierarchy. No strict floor assignment from the relative layer field.
"""

import json
from random import Random

import shapely as shp
from mesh import polygons, rings, segments
from shapely import box
from skyline_height import ACADEMIC, APARTMENTS, BROADCAST, CIVIC, META, apply, layers

LOCAL = "10 · 周边 | Context"
FAR = "11 · 天际线 | Horizon"
RAIL = "09 · 地下车站 | Context"
FOCUS = box(-426, -26, 414, 928).union(box(2040, 603, 2184, 821))
PANEL = ["ivoryCity", "stoneCity", "sandCity", "blueCity", "ashCity", "clayCity"]
GLASS = ["courtGlass", "frostGlass", "blueWindow", "mistWindow", "inkWindow"]


def height_key(f, t):
    return t["height_m"], min(2, layers().get(f.uid, 0)), -f.g.area, f.uid


def plan(near, far):
    """Keep the highest roof over each patch. Never dissolve a tagged footprint in
    the source data. Retain nested rooms below higher extents in the overlap audit.
    """
    apply(far)
    records = [(f, t) for f, t in near if t["building_type"] == "context"] + far
    order = sorted(records, key=lambda p: height_key(*p), reverse=True)
    shapes = [f.g for f, t in order]
    core = [f.g for f, t in near if t["building_type"] != "context"]
    tree = shp.STRtree(shapes)
    campuses = shp.STRtree(core)
    adjusted = []
    for i, (f, t) in enumerate(order):
        if t["storeys"] == 0:
            adjusted.append((f, t, f.g, []))
            continue
        # For a lower podium, subtract the tower footprints. Hidden walls are
        # not decorated a second time. Preserve original polygon and metadata.
        hits = sorted(j for j in tree.query(f.g, predicate="intersects") if j < i)
        extras = sorted(campuses.query(f.g, predicate="intersects"))
        masks = [shapes[j] for j in hits] + [core[j] for j in extras]
        shape = f.g
        if masks:
            shape = f.g.difference(shp.union_all(masks))
            if not shape.is_valid:
                shape = shp.make_valid(shape)
        adjacent = [
            (order[j][1]["height_m"], shapes[j])
            for j in sorted(tree.query(f.g.buffer(0.8)))
            if j != i and order[j][1]["storeys"] > 0
        ]
        adjacent.extend((500, g) for g in [core[j] for j in extras])
        adjusted.append((f, t, shape, adjacent))
    ground = [g for f, t, g, a in adjusted if t["storeys"] and g.area > 0.001]
    test = shp.STRtree(ground)
    remain = []
    for i, g in enumerate(ground):
        for j in test.query(g):
            if j < i and (area := g.intersection(ground[j]).area) > 0.01:
                remain.append(round(area, 2))
    if remain:
        raise ValueError(("remaining skyline overlaps", remain))
    return sorted(adjusted, key=lambda row: row[0].uid)


def span(b, p, q, w, z, h, mat, d):
    x1, y1 = p
    x2, y2 = q
    dx, dy = (x2 - x1) / w, (y2 - y1) / w
    a, c = x1 + dx * d[0] + dy * d[1], y1 + dy * d[0] - dx * d[1]
    e, f = x2 - dx * d[0] + dy * d[1], y2 - dy * d[0] - dx * d[1]
    b.poly([(a, c, z), (e, f, z), (e, f, z + h), (a, c, z + h)], mat)


def facade(b, f, t, g, adjoining):
    dist = FOCUS.distance(f.g)
    h = t["height_m"]
    n = t["storeys"]
    typ = f["building"]
    commercial = typ in CIVIC
    dorm = typ in APARTMENTS
    campus = typ in ACADEMIC
    r = Random(int(f.uid[1:]))
    tone = r.choice(PANEL[:3] if dorm else PANEL[1:3] + PANEL[5:] + PANEL[:1] if campus else PANEL[:5])
    frame = r.choice([PANEL[0], PANEL[1], "alloy"])
    glass = r.choice(GLASS[1:4] if dorm else GLASS)
    # Taper the amount of construction detail with distance to either campus.
    close = dist < 300
    medium = dist < 753
    b.solid(g, -0.233, 93.85 if f.uid == BROADCAST else h, tone, "roof", bottom=False)
    if f.uid == BROADCAST:
        from telecast import envelope

        return envelope(b, f, g)
    if typ in ("roof", "grandstand", "industrial", "transportation", "train_station", "service"):
        n = max(1, min(2, n))
    fullheight = commercial and not dorm and n > 5 and r.random() < 0.65
    pitch = h / n
    for ring in rings(g):
        for p, q in segments(ring.coords):
            wall = b.frame(p, q)
            L = wall.length
            if L < 2.55 or (not medium and L < 5):
                continue
            test = shp.LineString([wall.point(L * 0.087, 0.164), wall.point(L * 0.913, 0.164)])
            base = max((z for z, other in adjoining if test.intersects(other)), default=0)
            if base > h - 0.77:
                continue
            rim_width = 0.137 if close else 0.12
            if medium:
                wall.box(L / 2, 0.027, h - 0.031, L, 0.208, 0.285 if close else 0.183, "cap")
                wall.box(L / 2, 0.093, h - 0.237, L, 0.101, 0.154, frame)
                if base == 0:
                    wall.box(L / 2, 0.054, 0.04, L, 0.13, 0.55, "stoneCity")
            # Glazing is split by recessed edges and elevated opaque bands.
            col = max(1, int(L / (3.43 if dorm else 4.02)))
            module = L / col
            border = min(1.38, L * 0.082) if not close else min(0.89, L * 0.082)
            if L < 4.1 and (dorm or campus):
                continue
            start = max(0, int(base / pitch))
            for j in range(start, n):
                z = j * pitch
                foot = max(base + 0.13, z + pitch * (0.171 if fullheight else 0.29))
                head = z + pitch * (0.94 if fullheight else 0.804)
                if head - foot < 0.47:
                    continue
                if not medium:
                    span(b, p, q, L, foot, head - foot, glass, (border, 0.09))
                    continue
                if close and (dorm or campus or L < 14.8 or not fullheight):
                    for i in range(col):
                        off = (i + 0.5) * module
                        size = module * r.uniform(0.542, 0.668) if dorm else module * 0.703
                        y = 0.039
                        paint = r.choice([glass] * 8 + GLASS + ["lit"] * 3)
                        wall.box(off, y, foot, size, 0.093, head - foot, paint)
                        if dist < 149:
                            wall.box(off, y + 0.047, foot, 0.068, 0.062, head - foot, frame)
                            wall.box(off, 0.087, foot - 0.079, size + 0.17, 0.257, 0.097, "cap")
                    if j % 3 == 0 and L > 13:
                        wall.box(L / 2, 0.029, head + 0.065, L, 0.203, 0.131, frame)
                else:
                    span(b, p, q, L, foot, head - foot, glass, (border, 0.076))
                    if close:
                        wall.box(L / 2, 0.068, foot - 0.12, L - 0.112, 0.152, 0.178, frame)
            if medium and col > 1 and h - base > 1.5:
                for k in range(1, col):
                    at = k * module
                    wall.box(
                        at,
                        0.041,
                        base,
                        module * (0.108 if fullheight or close else 0.235),
                        0.201,
                        h - base,
                        frame if k % 4 == 0 and close else tone,
                    )
                    if close and fullheight:
                        wall.box(
                            at - 0.5 * module, 0.081, base, rim_width * 0.77, 0.078, h - base, "zinc"
                        )
            if close and dorm and L > 12.5 and n >= 5:
                for i in range(1, col, 4):
                    for j in range(start, n):
                        z = j * pitch + 0.834
                        if z < base:
                            continue
                        wall.box((i + 0.5) * module, 0.326, z, module * 0.855, 0.686, 0.451, frame)
                        wall.box(
                            (i + 0.5) * module,
                            0.631,
                            z + 0.442,
                            module * 0.855,
                            0.092,
                            0.59,
                            "blueWindow",
                        )
                        wall.box(
                            (i + 0.5) * module, 0.635, z + 1.03, module * 0.88, 0.134, 0.071, "steel"
                        )
            if close and L > 11 and base <= 0 and typ not in ("roof", "service", "industrial"):
                wall.box(L / 2, 0.121, 0.075, 3.384, 0.239, 2.583, "slatesash")
                wall.box(L / 2, 0.339, 2.716, 4.117, 1.72, 0.246, frame)
                for dx in [-1.599, 0, 1.599]:
                    wall.box(L / 2 + dx, 0.228, 0.098, 0.08, 0.077, 2.561, "steel")
    if f.g.area > 226 and n >= 3:
        for part in polygons(g):
            if part.area < 136:
                continue
            # Use an inset, not a bounding box across a courtyard.
            inner = part.buffer(-1.87, quad_segs=2)
            if inner.area < 32:
                continue
            c = inner.representative_point()
            machine = inner.intersection(box(c.x - 4.5, c.y - 3.8, c.x + 4.5, c.y + 3.8))
            b.solid(machine, h - 0.061, h + min(3.08, h * 0.091), frame, "cap")
            if close and machine.area > 48:
                b.box(c.x, c.y, h + min(3.08, h * 0.091), 2.9, 1.71, 0.786, "zinc")


def build(kit, near, far):
    nearby = {f.uid for f, t in near}
    changes = []
    rows = plan(near, far)
    for f, t, g, adjacent in rows:
        group = LOCAL if f.uid in nearby else FAR
        if f.g.area - g.area > 0.01:
            changes.append([f.uid, round(f.g.area, 2), round(g.area, 2)])
        if g.area < 0.01:
            # One nested amenity, an interior toilet within a community building.
            # Keep the mapped volume as an editable element, fully inside its host.
            assert f.uid == "w1064009037", f.uid
            with kit.mesh(group, "室内服务用房 · 层位待核", **t) as b:
                b.solid(f.g, 0.112, t["height_m"], "concrete")
            continue
        if t["storeys"] == 0:
            with kit.mesh(RAIL, f.name + " · 车站体量示意", **t) as b:
                b.solid(g, -13.81, -4.17, "concrete")
            continue
        name = "浙传演播高楼 · 位置推定" if f.uid == BROADCAST else f.name or f.uid
        with kit.mesh(group, name, **t) as b:
            facade(b, f, t, g, adjacent)
    detail = dict(
        total=len(rows),
        underground=sum(not t["storeys"] for f, t, g, a in rows),
        overlaps_above_001m2=[],
        top_union="Visible footprints above grade. Higher volumes take precedence. Source and height ledger untouched.",
        nested=sum(g.area < 0.01 for f, t, g, a in rows),
        clipped_source_and_exposed_m2=changes,
    )
    (META / f"skyline-{kit.info['edition']}.json").write_text(json.dumps(detail, indent=2) + "\n")
    print("SKYLINE", len(rows), "adjusted", len(changes), "nested", detail["nested"], flush=True)
