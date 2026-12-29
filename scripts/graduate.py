"""Standalone eastern residence group. All floor assignments and elevations are
explicit estimates. No undocumented house numbers. Keep the canteen junction clear.
"""

from random import Random

from mesh import polygons, segments
from residence import BAY, DECK, GLAZING, GROUP, METAL, WALL, WHITE, entry
from room_front import grille, opposite, washing
from shapely import Point, Polygon
from wenyi_upper import sash

# The two near-identical southern footprints are lower in both CNBH and GloBFP.
# Use tiers, not the individual raw predictions. See SOURCES and wenyi-levels.
TIERS = {
    "w515985992": 17,
    "w515985993": 13,
    "w515985994": 13,
    "w515985995": 15,
    "w515985996": 19,
    "w515985997": 19,
}
FOOD = "w1124671972"
PITCH = 3.19
BASE = 3.96
COAT = "cloudcoat"


def annotate(f, t):
    n = TIERS[f.uid]
    t.update(
        storeys=n,
        height_m=round(BASE + (n - 1) * PITCH, 2),
        height_basis="Provisional tier inferred from six high rises, relative skyline predictions and a 19-storey construction reference with unknown row identity.",
        status="仅确认高层组团。层数按组估计，楼号不明，浅灰墙、阳台和屋面均为推断。",
        reference="G cluster / 38# secondary copy / Che et al. 3D-GloBFP v3 grid 2434 / CNBH",
    )


def cell(b, k, south):
    # Balcony on the south, narrower Juliet guard and alternating closed sashes on rear.
    depth = 1.217 if south else 0.512
    b.box(0, -depth * 0.5, 0.041, BAY, depth + 0.18, 0.201, "cap")
    b.box(0, -depth, 0.016, BAY, 0.253, 0.259, WHITE)
    b.box(-1.713, -depth * 0.5, 0.141, 0.174, depth + 0.044, 3.159, WALL)
    b.box(1.709, -depth * 0.5, 0.145, 0.181, depth + 0.016, 3.152, COAT)
    b.box(0, -0.079, 0.233, 3.235, 0.093, 2.58, GLAZING[k])
    for i in range(5):
        b.box(0.799 * (i - 2), -0.141, 0.167, 0.054, 0.067, 2.699, "enamel")
    for z in (0.267, 2.357, 2.806):
        b.box(0, -0.137, z, 3.233, 0.068, 0.059, WHITE)
    b.box(0, -depth * 0.5, 2.921, BAY, depth + 0.055, 0.298, COAT)
    b.box(-1.156, -0.168, 0.278, 0.989, 0.141, 0.489, WALL)
    b.box(-0.094, -0.237, 1.061, 0.035, 0.063, 0.281, "steel")
    if south:
        washing(b, k % 6, -0.479, -0.713, 1.958)
        b.box(1.278, -depth * 0.5, 0.25, 0.792, depth - 0.026, 2.73, "plinth")
        b.box(1.228, -depth, 0.189, 0.862, 0.146, 2.769, WHITE)
        b.box(1.221, -depth - 0.084, 0.484, 0.691, 0.061, 1.978, "zinc")
        for i in range(17):
            b.box(1.219, -depth - 0.128, 0.527 + 0.115 * i, 0.713, 0.082, 0.041, "aluminium")
        x, w = -0.381, 2.418
    else:
        x, w = 0, 3.246
        if k in (0, 3, 5, 6):
            b.box(0, -depth, 0.224, 3.26, 0.149, 0.618, WALL)
            b.box(0, -depth, 0.836, 3.31, 0.299, 0.071, WHITE)
    grille(b, x, -depth, 0.252, w, 1.123)
    b.box(x, -depth, 1.345, w, 0.076, 0.052, METAL)


def create(kit, south, k, right):
    key = f"G · {'balcony' if south else 'guard'} {k} {'R' if right else 'L'}"
    if key not in kit.grad_masters:
        with kit.mesh("MASTER", key) as b:
            cell(b, k, south)
            if right:
                opposite(b)
        kit.grad_masters.add(key)
    return key


def clear(s, x, w, depth, avoid):
    if avoid is None:
        return True
    return not Polygon(
        [s.point(x + d, y) for d, y in [(-w / 2, 0.01), (w / 2, 0.01), (w / 2, depth), (-w / 2, depth)]]
    ).intersects(avoid)


def build(kit, f, t):
    if not hasattr(kit, "grad_masters"):
        from site_data import fitted, read

        kit.grad_masters = set()
        kit.food = next(q.g for q, r in fitted(list(read())) if q.uid == FOOD).buffer(0.09)
    rng = Random(int(f.uid[1:]))
    h, n = t["height_m"], t["storeys"]
    title = "研究生公寓 · " + f.uid
    poly = f.g.simplify(0.45, preserve_topology=True)
    with kit.mesh(GROUP, title, **t) as b:
        b.solid(f.g, -0.18, h, COAT, "roof")
    with kit.mesh(GROUP, title + " · 楼梯与栏板", osm=f.uid, design="graduate", basis=t["status"]) as b:
        for p in polygons(poly):
            for p0, p1 in segments(p.exterior.coords):
                s = b.frame(p0, p1)
                l = s.length
                long = abs(s.u) > 0.9
                south = s.u > 0
                btm = BASE
                s.box(l * 0.5, -0.059, h - 0.119, l, 0.258, 0.884, WALL)
                s.box(l * 0.5, -0.055, h + 0.762, l + 0.131, 0.471, 0.081, WHITE)
                if clear(s, l / 2, l, 0.291, kit.food):
                    s.box(l * 0.5, 0.015, 0.105, l, 0.151, 0.454, "plinth")
                if not long:
                    for j in range(n):
                        z = 0 if j == 0 else btm + (j - 1) * PITCH
                        rise = btm if j == 0 else PITCH
                        avoid = kit.food if z < 13.68 else None
                        for i in [-1, 1]:
                            u = l * (0.5 + 0.285 * i)
                            w = 0.319 * l
                            if not clear(s, u, w, 0.464, avoid):
                                continue
                            s.box(
                                u,
                                0.021,
                                z + 0.166,
                                w,
                                0.151,
                                rise - 0.191,
                                "aluminium" if j < n - 2 else WALL,
                            )
                            sash(s, u, 0.169, z + 0.606, 1.423, 1.971, GLAZING[rng.randrange(7)])
                            s.box(u, 0.057, z + 0.072, w + 0.176, 0.284, 0.167, WHITE)
                        if clear(s, l * 0.5, l * 0.262, 0.514, avoid):
                            s.box(l * 0.5, 0.044, z + 0.782, l * 0.226, 0.137, 0.959, "greyglass")
                            for i in range(5):
                                s.box(
                                    l * (0.5 + 0.054 * (i - 2)),
                                    0.196,
                                    z + 0.723,
                                    0.063,
                                    0.335,
                                    1.174,
                                    WHITE,
                                )
                    continue
                margin = 3.657
                count = round((l - 2 * margin) / BAY)
                dx = (l - 2 * margin) / count
                for edge in (-1, 1):
                    x = l * 0.5 + edge * (l - margin) * 0.5
                    for j in range(n):
                        z = 0 if j == 0 else btm + (j - 1) * PITCH
                        if z < 13.689 and not clear(s, x, margin, 0.984, kit.food):
                            continue
                        s.box(x, 0.19, z, margin - 0.035, 1.081, PITCH if j else btm, COAT)
                        sash(s, x, 0.765, z + 0.419, 1.577, 2.035, GLAZING[rng.randrange(6)])
                        s.box(x, 0.736, z + 0.129, margin + 0.038, 0.391, 0.173, WHITE)
                        for side in (-1, 1):
                            s.box(
                                x + side * margin * 0.385,
                                0.833,
                                z,
                                0.144,
                                0.202,
                                PITCH if j else btm,
                                WHITE,
                            )
                    s.box(x, -1.592, h - 0.125, margin + 0.036, 4.638, 2.504, WALL)
                    s.box(x, -1.587, h + 2.357, margin + 0.218, 4.876, 0.184, WHITE)
                    for j in range(6):
                        s.box(x, 0.774, h + 0.75 + 0.099 * j, 1.244, 0.121, 0.064, "zinc")
                for i in range(count):
                    x = margin + (i + 0.5) * dx
                    if clear(s, x, dx + 0.487, 2.229, kit.food):
                        if i == count // 2:
                            entry(s, x, dx - 0.196)
                        else:
                            sash(s, x, 0.122, 0.683, dx - 0.517, 2.267, GLAZING[rng.randrange(7)])
                        s.box(x, 0.139, btm - 0.374, dx, 0.484, 0.306, "plinth")
                    for j in range(1, n):
                        z = btm + (j - 1) * PITCH
                        if z < 13.68 and not clear(s, x, dx + 0.047, 1.624, kit.food):
                            continue
                        k = rng.choices(range(8), weights=(11, 21, 16, 13, 14, 11, 8, 6))[0]
                        kit.instance(
                            DECK,
                            create(kit, south, k, bool(i % 2)),
                            (*s.point(x, 0), z),
                            (dx / BAY, 1, PITCH / 3.3),
                            s.a,
                            osm=f.uid,
                            floor=j + 1,
                            bay=i + 1,
                            estimate="unverified G-cluster typology",
                        )
            # Lift machinery and generic ventilation. Remain inside the roof footprint.
            x, y = p.centroid.coords[0]
            if p.contains(Point(x, y).buffer(5.51)):
                b.box(x, y, h, 8.164, 5.602, 3.123, "cap")
                b.box(x, y, h + 3.11, 8.446, 5.869, 0.139, WHITE)
                for i in (-1, 1):
                    for j in range(10):
                        b.box(
                            x + i * 2.627, y - 2.856, h + 0.937 + j * 0.118, 1.817, 0.204, 0.058, "zinc"
                        )
                    b.cyl(x + 1.872 * i, y, h + 3.219, 1.082, 0.095, "enamel", 8)
