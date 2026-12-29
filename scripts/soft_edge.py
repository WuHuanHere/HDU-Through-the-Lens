"""Inferred ground cover and construction joints along real road edges.

Materials, widths, species and spacings are design estimates. Keep the
sockets on actual ground and leave the surveyed access axes open.
"""

from collections import Counter
from math import cos, hypot, sin, tau
from random import Random

import shapely
from mesh import rings, segments
from shapely import Point, box

STRAP = "Grass · 麦冬"
GROVE = "连廊外缘"
BANK = (291.877, 315.311, 306.601, 363.476)


def grass(kit):
    """Tufts of narrow, curling leaves. Prototypes share the seasonal palette."""
    for variant in range(3):
        r = Random(7205 + 57 * variant)
        with kit.mesh("MASTER", STRAP + str(variant)) as b:
            for i in range(11):
                a = i * 2.39996
                r0 = 0.125 * (i / 10) ** 0.5
                dx = r0 * cos(a)
                dy = r0 * sin(a)
                for j in range(21):
                    angle = a + j * 2.4 + r.uniform(-0.15, 0.15)
                    cosine, sine = cos(angle), sin(angle)
                    chord = r.uniform(0.063, 0.176) * (1 + 0.055 * variant)
                    height = r.uniform(0.137, 0.24) * (1.08 - 0.21 * (chord / 0.17))
                    down = r.uniform(0.44, 0.887) if chord > 0.106 else r.uniform(0.17, 0.49)
                    half = r.uniform(0.0026, 0.0054)
                    twist = r.uniform(-0.941, 0.928)
                    tone = r.choice(("leaf", "shade", "leaf", "spring", "olive", "leaf", "shade"))
                    base = len(b.v)
                    for k in range(7):
                        u = k / 6
                        w = half * (1.04 - u**3.2)
                        z = height * (2 * u - u * u * (1 + down)) - 0.002
                        side = cos(u * twist) * w
                        for sign in (-1, 1):
                            x = dx + cosine * chord * u**1.49 - sine * side * sign
                            y = dy + sine * chord * u**1.49 + cosine * side * sign
                            b.v.append((x, y, z + w * sign * sin(u * twist)))
                        if k:
                            idx = base + (k - 1) * 2
                            b.face((idx, idx + 2, idx + 3, idx + 1), tone)


def sides(kit, group, basis, roads, paving, solids, water, sports, near, brush, existing, put):
    grass(kit)
    rng = Random(8057)
    counts = Counter()
    region = box(*BANK)
    # A separate guard from the large-tree setback. The passage lies
    # beyond the raised approaches. No crossings or stair treads planted.
    keep = shapely.union_all(
        [
            shapely.set_precision(s, 0).intersection(region)
            for s in (roads, paving, solids, water, sports)
        ]
    )
    if kit.info.get("edition", 0) >= 65:
        # Hardware has its own footprint even when the planting bed is
        # continuous. Keep the crown of the plant off bolt pads and slats.
        obstacles = []
        for _, name, xyz, scale, theta, _ in kit.info["instances"]:
            if name not in ("Twin light", "Seat"):
                continue
            pt = Point(*xyz[:2])
            if not region.intersects(pt):
                continue
            if name == "Twin light":
                obstacles.append(pt.buffer(0.274))
            else:
                from shapely.affinity import rotate

                x, y = xyz[:2]
                obstacles.append(
                    rotate(box(x - 1.184, y - 0.483, x + 1.184, y + 0.483), theta, use_radians=True)
                )
        keep = shapely.union_all([keep, *obstacles])
    shapely.prepare(keep)

    def anchor(key, x, y, size, rad, kind):
        if keep.intersects(box(x - rad, y - rad, x + rad, y + rad)) or not region.contains(Point(x, y)):
            return
        if near(existing, x, y, rad + 0.227):
            return
        if kind == "shrubs":
            if near(brush, x, y, 0.777 * rad):
                return
            put(brush, x, y)
        kit.instance(group, key, (x, y, -0.002), size, rng.uniform(0, tau), basis=basis, grove=GROVE)
        counts[kind] += 1

    for side in (-1, 1):
        for i in range(69):
            y = 317.18 + 0.646 * i + rng.uniform(-0.107, 0.129)
            x = 298.71 + 1.1 * (y - 307.71) / 76.55
            border = 2.45
            # Alternate mounds of deep green and copper. Leave gaps.
            wave = sin(y * 0.511 + side * 1.419)
            if wave < 0.789:
                depth = rng.uniform(0.753, 1.12)
                name = (
                    "Laurel"
                    if wave < -0.32
                    else ("Photinia" if sin(y * 0.232) > 0.124 else "Pittosporum")
                )
                size = rng.uniform(0.453, 0.687)
                anchor(
                    name,
                    x + side * (border + depth),
                    y,
                    [size, size * 0.95, size * (0.735 - wave * 0.204)],
                    size * 1.211,
                    "shrubs",
                )
            for j in range(rng.randrange(4, 11)):
                u = rng.uniform(0.214, 2.257)
                v = y + rng.uniform(-0.513, 0.531)
                if u > 1.276 and rng.random() < 0.549:
                    continue
                px = x + side * (border + u)
                sz = rng.uniform(0.461, 1.098)
                key = STRAP + str(rng.randrange(3)) if j % 4 else "Verge"
                anchor(
                    key,
                    px,
                    v,
                    [sz, sz, sz * rng.uniform(0.689, 1.363)],
                    sz * (0.465 if key == "Verge" else 0.342),
                    "tufts",
                )
    print("VERGE", GROVE, counts, flush=True)
    return dict(
        name=GROVE,
        guide="0057. Groundcover spacing inferred.",
        bounds=BANK,
        counts=dict(counts),
        prior=0,
        trees_xyh=[],
    )


def joints(b, asphalt, kerb, boundary, finished=None):
    """Join the stone on long straight runs. Test both ends of every joint."""
    shapely.prepare(kerb)
    if finished is not None and finished is not kerb:
        shapely.prepare(finished)
    # The background map extends kilometres beyond the campus. Individual
    # stone joints are a campus detail, with a small apron past the gates.
    campus = boundary.buffer(18.5)
    shapely.prepare(campus)
    n = 0
    r = Random(541283)
    for ring in rings(asphalt):
        for (x, y), (p, q) in segments(ring.coords):
            length = hypot(p - x, q - y)
            if length < 1.47:
                continue
            tx, ty = (p - x) / length, (q - y) / length
            blocks = round(length / 0.911)
            for j in range(1, blocks):
                u = (j + r.uniform(-0.024, 0.024)) / blocks
                a, c = x + u * (p - x), y + u * (q - y)
                if not shapely.intersects_xy(campus, a, c):
                    continue
                if not all(
                    shapely.intersects_xy(kerb, a - ty * v, c + tx * v) for v in (0.094, -0.094)
                ):
                    continue
                w = r.uniform(0.0027, 0.0051)
                # Finish the draw for each original candidate. A local kerb
                # replacement must not shift the joints on other streets.
                if finished is not None and finished is not kerb and not all(
                    shapely.intersects_xy(finished, a - ty * v, c + tx * v)
                    for v in (0.094, -0.094)
                ):
                    continue

                def node(h, v, z):
                    return a + tx * h - ty * v, c + ty * h + tx * v, z

                b.poly(
                    [
                        node(h, v, 0.18656)
                        for h, v in [(-w, -0.104), (w, -0.104), (w, 0.104), (-w, 0.104)]
                    ],
                    "grout",
                )
                for side in (-1, 1):
                    b.poly(
                        [
                            node(h * side, side * 0.10463, z)
                            for h, z in [(-w, 0.18656), (w, 0.18656), (w, 0.064), (-w, 0.064)]
                        ],
                        "grout",
                    )
                n += 1
    b.kit.info["stone_joints"] = n
    print("KERB JOINTS", n, flush=True)
