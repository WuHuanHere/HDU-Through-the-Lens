"""Small original background figures. Metre-scale two-link leg solve and contact phases.
All characters, clothes and movement are fictitious, independent of photographs.
"""

from math import atan2, cos, hypot, pi, sin, sqrt, tau

import numpy as np
from mesh import Builder

CAST = [
    ("chalk", "denim", "enamel", "bookcloth", False),
    ("seablue", "chino", "chalk", "graphite", False),
    ("spruce", "graphite", "white", "canvas", True),
    ("linen", "denim", "greyshoe", "maroon", True),
    ("maroon", "chino", "white", "bookcloth", False),
    ("graphite", "denim", "greyshoe", "canvas", False),
    ("flax", "slatewear", "enamel", "spruce", True),
    ("mistcoat", "slatewear", "white", "graphite", True),
]
STRIDE = 1.26
PERIOD = 24
PHASES = 12
GROUP = "57 · 过课 | Passing periods"


def loft(b, sections, m, r=12):
    """Elliptical body sections, from ankle to cuff, through sweeps of fabric."""
    start = len(b.v)
    for x, y, z, w, d in sections:
        for j in range(r):
            a = tau * j / r
            b.v.append((x + w * cos(a), y + d * sin(a), z))
    b.face(range(start + r - 1, start - 1, -1), m)
    for j in range(len(sections) - 1):
        off = start + j * r
        for i in range(r):
            p = off + i
            q = off + (i + 1) % r
            b.face([p, q, q + r, p + r], m)
    off = start + (len(sections) - 1) * r
    b.face(range(off, off + r), m)


def roundform(b, x, y, z, w, d, h, m):
    loft(
        b,
        [
            (x, y, z + h * sin(a), w * cos(a), d * cos(a))
            for a in (-1.4, -0.95, -0.48, 0, 0.52, 0.97, 1.396)
        ],
        m,
        10,
    )


def pose(b, k, phase):
    shirt, jeans, shoe, bag, longhair = CAST[k]
    skin = ("umber", "sandtone", "oat", "sandtone")[k % 4]
    t = phase * tau
    hip = 0.9 - 0.028 * cos(2 * t)
    sway = 0.015 * sin(t)
    shoulder = 0.023 * cos(t)
    neck = hip + 0.502
    for side in [-1, 1]:
        q = (phase + (0 if side == 1 else 0.5)) % 1
        # Both feet alternate at the same cadence. Plant ankle in world space for the stance half.
        if q <= 0.5:
            y = STRIDE * (0.25 - q)
            z = 0.092
            roll = 0
        else:
            u = (q - 0.5) * 2
            y = STRIDE * (-0.25 - 0.5 * u + 3 * u * u - 2 * u**3)
            roll = -0.38 * sin(pi * u) ** 2 + 0.101 * sin(2 * pi * (u - 0.5))
            z = 0.092 + 0.126 * sin(pi * u) ** 2
        x0, x1 = side * 0.094 + sway, side * 0.086
        dy = y
        dz = z - hip
        length = hypot(dy, dz)
        # X excursion from hip adduction is below 3 cm, share it across the knee.
        l1, l2 = 0.445, 0.44
        assert length < l1 + l2
        along = (length * length + l1 * l1 - l2 * l2) / (2 * length)
        h = sqrt(l1 * l1 - along * along)
        kx, ky, kz = (
            (x0 + x1) * 0.5,
            along * dy / length - dz * h / length + 0.002,
            hip + along * dz / length + dy * h / length,
        )
        # Trouser hem, calf, knee and thigh.
        loft(
            b,
            [
                (x1, y, z + 0.032, 0.063, 0.062),
                (x1, y, z + 0.076, 0.066, 0.073),
                ((x1 + kx) / 2, (y + ky) / 2, (z + kz) / 2, 0.062, 0.077),
                (kx, ky, kz - 0.039, 0.069, 0.073),
                (kx, ky + 0.006, kz, 0.073, 0.083),
                (kx, ky + 0.005, kz + 0.05, 0.076, 0.081),
                ((kx + x0) / 2, ky * 0.5, (kz + hip) / 2, 0.086, 0.092),
                (x0, 0.001, hip + 0.062, 0.097, 0.112),
            ],
            jeans,
            10,
        )
        index = len(b.v)
        loft(
            b,
            [(x1, y + 0.052, z - 0.091, 0.066, 0.139), (x1, y + 0.052, z - 0.066, 0.071, 0.142)],
            "rubber",
            10,
        )
        loft(
            b,
            [
                (x1, y + 0.052, z - 0.069, 0.07, 0.141),
                (x1, y + 0.052, z - 0.038, 0.071, 0.136),
                (x1, y + 0.031, z + 0.006, 0.064, 0.109),
                (x1, y, z + 0.045, 0.059, 0.068),
            ],
            shoe,
            10,
        )
        for i in range(index, len(b.v)):
            xx, yy, zz = b.v[i]
            b.v[i] = (
                xx,
                y + cos(roll) * (yy - y) - sin(roll) * (zz - z),
                z + sin(roll) * (yy - y) + cos(roll) * (zz - z),
            )
        # Pendulum arms counter the advancing leg. Elbow flexion largest on the upswing.
        arm = 0.401 * cos(t) * side
        root = (side * 0.181 + sway, 0.032 - side * shoulder, neck - 0.04)
        elbow = (side * 0.236 + sway, root[1] - 0.289 * sin(arm), root[2] - 0.289 * cos(arm))
        wrist = (
            side * 0.226 + sway,
            elbow[1] - 0.243 * sin(arm - 0.226),
            elbow[2] - 0.243 * cos(arm - 0.226),
        )
        b.rod(root, elbow, 0.073, shirt, 10, 0.055)
        roundform(b, *root, 0.069, 0.072, 0.064, shirt)
        m = skin if k % 3 == 0 else shirt
        b.rod(elbow, wrist, 0.054, m, 10, 0.037)
        roundform(b, *elbow, 0.054, 0.054, 0.057, m)
        roundform(b, wrist[0], wrist[1] + 0.012, wrist[2] - 0.041, 0.032, 0.043, 0.075, skin)
    loft(
        b,
        [
            (sway, 0.001, hip - 0.013, 0.171, 0.102),
            (sway, 0, hip + 0.106, 0.167, 0.109),
            (sway, 0.014, hip + 0.169, 0.146, 0.099),
        ],
        jeans,
    )
    loft(
        b,
        [
            (sway, 0.0, hip + 0.07, 0.191, 0.127),
            (sway, 0.013, hip + 0.18, 0.168, 0.122),
            (sway, 0.038, hip + 0.343, 0.184, 0.136),
            (sway, 0.024, hip + 0.451, 0.21, 0.117),
            (sway, 0.031, neck, 0.144, 0.094),
            (sway, 0.036, neck + 0.027, 0.078, 0.073),
        ],
        shirt,
        14,
    )
    # A soft, double-pocket backpack with curved straps and a small zip.
    if k != 3:
        loft(
            b,
            [
                (sway, -0.154, hip + 0.088, 0.117, 0.054),
                (sway, -0.151, hip + 0.127, 0.154, 0.088),
                (sway, -0.14, hip + 0.374, 0.142, 0.09),
                (sway, -0.122, hip + 0.467, 0.116, 0.076),
                (sway, -0.117, hip + 0.508, 0.058, 0.043),
            ],
            bag,
        )
        roundform(b, sway, -0.218, hip + 0.217, 0.118, 0.042, 0.102, bag)
        for sign in [-1, 1]:
            b.wire(
                [
                    (sway + sign * x, y, hip + dh)
                    for x, y, dh in [
                        (0.096, -0.166, 0.45),
                        (0.129, -0.018, 0.518),
                        (0.124, 0.089, 0.5),
                        (0.133, 0.139, 0.366),
                        (0.169, 0.08, 0.259),
                        (0.149, -0.115, 0.142),
                    ]
                ],
                0.019,
                bag,
                7,
            )
        b.box(sway + 0.026, -0.261, hip + 0.235, 0.034, 0.013, 0.014, "silver")
    b.cyl(sway, 0.045, neck, 0.124, 0.058, skin, 12)
    cx = sway
    cy = 0.063 + 0.018 * cos(t + 0.22)
    cz = neck + 0.194
    loft(
        b,
        [
            (cx, cy + 0.033, cz - 0.109, 0.055, 0.067),
            (cx, cy + 0.017, cz - 0.058, 0.084, 0.096),
            (cx, cy, cz + 0.012, 0.092, 0.108),
            (cx, cy, cz + 0.073, 0.081, 0.086),
            (cx, cy, cz + 0.102, 0.052, 0.068),
        ],
        skin,
        14,
    )
    roundform(b, cx, cy - 0.016, cz + 0.043, 0.103, 0.112, 0.1, "hair")
    roundform(b, cx, cy + 0.105, cz - 0.018, 0.016, 0.018, 0.022, skin)
    for side in (-1, 1):
        roundform(b, cx + side * 0.09, cy - 0.003, cz - 0.02, 0.014, 0.019, 0.029, skin)
        b.rod(
            (cx + side * 0.021, cy + 0.104, cz + 0.004),
            (cx + side * 0.051, cy + 0.09, cz + 0.001),
            0.0046,
            "hair",
            6,
        )
    if longhair:
        roundform(b, cx, cy - 0.108, cz - 0.033, 0.072, 0.055, 0.129, "hair")
        roundform(b, cx - 0.007, cy - 0.135, cz - 0.164, 0.04, 0.038, 0.108, "hair")
    if k in (1, 5):
        roundform(b, cx, cy, cz + 0.088, 0.109, 0.124, 0.07, bag)
        roundform(b, cx, cy + 0.128, cz + 0.066, 0.081, 0.064, 0.012, bag)


def people(kit):
    if kit.info.get("edition", 0) >= 70:
        from body_motion import walking
        from student_kit import Character
        from student_mesh import CLOSET, Figure

        assert len(CLOSET) == len(CAST)
        for k, fit in enumerate(CLOSET):
            fig = Figure(fit)
            model = Character(fig, pack=True, tailored=kit.info["edition"] >= 74)
            cycle = [model.shape(walking(fig, k / 8 + j / PERIOD)) for j in range(PERIOD)]
            model.write(kit, "Commuter " + str(k), cycle[0])
            kit.data["cycle" + str(k)] = np.stack(cycle[1:])
        return
    if kit.info.get("edition", 0) >= 19:
        from passers import pose as sample
    else:
        sample = pose
    # Topology is invariant. Only numeric positions cross the Python/Blender boundary.
    phases = PERIOD if kit.info.get("edition", 0) >= 67 else PHASES
    for k in range(len(CAST)):
        name = "Commuter " + str(k)
        with kit.mesh("MASTER", name) as model:
            sample(model, k, k / 8.0)
        states = []
        for j in range(1, phases):
            shape = Builder(kit, "MASTER", name, {})
            sample(shape, k, (k / 8 + j / phases) % 1)
            assert shape.i == model.i and shape.f == model.f
            states.append(shape.v)
        kit.data["cycle" + str(k)] = np.asarray(states, dtype=np.float32)


def paths(kit, elements):
    from random import Random

    from routes import anchors
    from shapely import LineString, Point, STRtree, box, polygons, prepare, union_all
    from shapely.geometry.polygon import orient
    from walk import trace

    r = Random(32182)
    excluded = [trace(elements, markers)[0].buffer(1.41) for markers in [None, anchors]]
    # Keep each actor on one real, level surface. The trajectory itself is staging.
    i = next(i for i, o in enumerate(kit.info["objects"]) if o[1] == "道路 · 中心线扩宽")
    v, indices, off, f = [kit.data[k + str(i)] for k in "viof"]
    rows = np.flatnonzero(np.diff(np.r_[off, len(indices)]) == 3)
    face = v[indices[off[rows, None] + np.arange(3)]]
    solid = box(-420, -45, 360, 929)
    planes = []
    for z in [0.099, 0.074]:
        g = (
            union_all(polygons(face[np.all(abs(face[:, :, 2] - z) < 0.0001, axis=1), :, :2]))
            .intersection(solid)
            .buffer(-0.34)
        )
        if z == 0.099:
            g = g.difference(box(-25, -40, 29, 25))
        prepare(g)
        planes.append((g, z))
    planes.append((box(-3.92, -34.3, 9.92, 20.99), 0.135))
    if hasattr(kit, "xuelin_walk"):
        prepare(kit.xuelin_walk)
        planes.append((kit.xuelin_walk, 0.136))
    avoid = []
    for group, name, p, scale, *_ in kit.info["instances"]:
        if (
            p[2] > 2.3
            or name in ["Drain", "Verge", "雨水 · 铸铁"]
            or name.startswith(("Room", "Walker"))
        ):
            continue
        size = scale[0] if type(scale) not in (int, float) else scale
        radius = (
            1.17
            if name in ("Seat", "Bike", "Wayfinder") or name.startswith("City cycle ")
            else max(0.58, size)
            if name in ("Laurel", "Photinia", "Azalea")
            else 0.51
        )
        avoid.append(Point(*p[:2]).buffer(radius, quad_segs=4))
    # Detect railings, stairs, columns and all physical structures near pedestrian head/feet.
    for i, (group, n, t, mat) in enumerate(kit.info["objects"]):
        if group == "MASTER" or group.split()[0] in ("01", "04", "10", "11", "23", "38"):
            continue
        verts = kit.data["v" + str(i)]
        if verts[:, 2].min() > 2.301 or verts[:, 2].max() <= 0.18:
            continue
        loop, starts = [kit.data[k + str(i)] for k in "io"]
        vs = verts[loop]
        high = np.maximum.reduceat(vs, starts, axis=0)
        low = np.minimum.reduceat(vs, starts, axis=0)
        # Use conservative projected face extents. Ignore perimeter spans far from the candidate sites.
        useful = (
            (high[:, 2] > 0.18)
            & (low[:, 2] < 2.301)
            & ((high[:, 0] - low[:, 0]) < 34)
            & ((high[:, 1] - low[:, 1]) < 34)
        )
        avoid.extend(box(*low[useful, :2].T, *high[useful, :2].T))
    avoid.extend(excluded)
    avoid.extend(
        [
            box(-11, 30, 18, 64),
            box(-6, 75, 16, 116),
            box(-18, 300, 23, 340),
            box(-38, 289, -34, 363),
            box(27, 1, 41, 12),
            box(-271, 504, -227, 548),
        ]
    )
    tree = STRtree(avoid)
    # Nominal centre, direction, length, search radius and number of people per loop.
    sites = [
        ("门厅", -1, -4, pi / 2, 21, 1.35, 3),
        ("门东", 8, -7, pi / 2, 22, 0.85, 2),
        ("入口西", -18, 0, pi / 2, 22, 2, 3),
        ("入口东", 22, 9, pi / 2, 19, 2.34, 2),
        ("花坛", 1, 24, 0, 17, 4, 3),
        ("湖边", 42, 77, 0.3, 15, 8, 2),
        ("正轴", -3, 131, 0, 23, 9, 3),
        ("东教", 59, 123, 0, 18, 9, 2),
        ("西教", -55, 123, 0, 22, 9, 2),
        ("东西路", 3, 147, 0, 25, 7, 3),
        ("林荫", 30, 189, pi / 2, 27, 9, 3),
        ("树阵", -28, 192, pi / 2, 32, 8, 3),
        ("水边", -30, 263, pi / 2, 21, 8, 2),
        ("问鼎南", 3, 292, 0, 21, 4, 3),
        ("问鼎北", 3, 348, 0, 23, 5, 2),
        ("题字", -30, 313, pi / 2, 23, 8, 3),
        ("东路", 30, 305, pi / 2, 21, 4, 2),
        ("六教", 28, 408, pi / 2, 31, 8, 3),
        ("馆前", -2, 497, 0, 17, 3, 3),
        ("书径", 3, 504, 0, 15, 2, 3),
        ("书厅", 3, 512.5, 0, 16, 1, 2),
        ("馆东", 16, 491, 0, 11, 5, 2),
        ("图西", -49, 510, 0, 22, 6, 3),
        ("体育馆", -219, 522, pi / 2, 26, 8, 3),
        ("体育馆南", -231, 497, 0, 19, 6, 2),
        ("馆北", -245, 557, 0, 20, 5, 2),
        ("生活区东", 105, 763, 0, 19, 8, 3),
        ("藤廊北", -45, 789, 0, 27, 9, 3),
        ("餐厅", -132, 675, pi / 2, 18, 6, 3),
        ("宿舍东", 157, 704, pi / 2, 27, 8, 2),
        ("宿舍西", -95, 631, 0, 27, 9, 3),
        ("北入口", 9, 673, pi / 2, 27, 7, 2),
        ("田径场", -230, 715, pi / 2, 24, 7, 3),
    ]
    if hasattr(kit, "xuelin_walk"):
        sites.extend(
            [
                ("学林东", 115, 630.748, 0, 24, 3, 3),
                ("学林西", -167, 631.388, 0, 18, 2, 3),
                ("学林南", 32, 608.195, 0, 19, 2, 2),
                ("学林北", 56, 631.251, 0, 19, 1, 3),
            ]
        )
    if kit.info.get("edition",0)>=70:
        sites.extend([
            ("东区穿堂",299.54,359.12,pi/2,35.2,.314,5),
            ("北翼课间",279.368,383.921,.009,20.156,.698,3),
        ])
    taken = []
    summary = {}
    kit.info["instances"] = [row for row in kit.info["instances"] if not row[1].startswith("Walker ")]
    for idx, (name, x, y, theta, length, search, n) in enumerate(sites):
        if kit.info.get("edition", 0) >= 33:
            r = Random(f"foot traffic/{name}")
        for test in range(270):
            u, v = cos(theta), sin(theta)
            shift = min(1, test / 72)
            x0 = x + r.uniform(-1, 1) * shift * search
            y0 = y + r.uniform(-1, 1) * shift * search
            length0 = length * (1 - 0.48 * min(1, test / 230))
            radius = r.uniform(0.976, 1.43)
            p, q = (
                (x0 - u * length0 / 2, y0 - v * length0 / 2),
                (x0 + u * length0 / 2, y0 + v * length0 / 2),
            )
            line = LineString([p, q])
            bounds = line.buffer(radius, quad_segs=18)
            if any(bounds.distance(other) < 1.317 for other in taken):
                continue
            h0 = next((z for g, z in planes if g.covers(bounds)), None)
            if h0 is None:
                continue
            if len(tree.query(bounds, predicate="dwithin", distance=0.622)):
                continue
            boundary = orient(bounds).exterior
            taken.append(bounds)
            a = round(boundary.length / STRIDE)
            scale = boundary.length / (STRIDE * a)
            steps = a * PERIOD
            summary[name] = dict(
                centre=[round(x0, 2), round(y0, 2)], surface=h0, period=steps, actors=n
            )
            # Match stride and loop closure, separate each walker by arc length.
            offset = r.random()
            for j in range(n):
                k = (3 * idx + j) % len(CAST)
                start = round(steps * ((offset + j / n + r.uniform(-0.057, 0.057)) % 1))
                samples = []
                for frame in range(0, steps + 1, 3):
                    d = ((frame + start) % steps) * boundary.length / steps
                    x1, y1 = boundary.interpolate(d).coords[0]
                    p0, q0 = (boundary.interpolate((d + w) % boundary.length) for w in (-0.17, 0.17))
                    samples.append([frame + 1, x1, y1, atan2(q0.y - p0.y, q0.x - p0.x) - pi / 2])
                samples = np.asarray(samples)
                samples[:, 3] = np.unwrap(samples[:, 3])
                _, x1, y1, ang = samples[0]
                route = "stride" + str(len(kit.info.setdefault("motions", [])))
                kit.data[route] = samples
                kit.info["motions"].append(route)
                kit.instance(
                    GROUP,
                    "Commuter " + str(k),
                    (x1, y1, h0 + 0.004),
                    scale,
                    ang,
                    walk_cycle=route,
                    place=name,
                    period=steps,
                )
            break
    print(
        "LOOPS",
        len(summary),
        "WALKERS",
        sum(q["actors"] for q in summary.values()),
        list(summary),
        flush=True,
    )
    kit.info["street_life"] = summary
    return summary
