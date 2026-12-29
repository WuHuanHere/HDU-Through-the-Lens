"""Court modules. Keep every sideline within its own mapped enclosure.
Only the outer extent and sport are mapped. All subdivisions are inferred.
"""

from math import cos, dist, pi, sin, tau

from athletics import arc
from mesh import segments
from shapely import box
from sport import SPORT

NET = "网球场 · 球网"
VOLLEY = "排球场 · 球网"
BASKET = "篮球架 · 篮圈与编网"
FLOOR = 0.092


def masters(kit):
    with kit.mesh("MASTER", BASKET) as b:
        b.box(0, 1.342, 0, 1.286, 1.427, 0.341, "jade")
        b.box(0, 1.231, 0.224, 0.231, 0.229, 2.914, "jade")
        b.rod((0, 1.238, 2.27), (0, 0.214, 3.334), 0.086, "jade")
        b.rod((0, 1.238, 3.044), (0, -1.217, 3.323), 0.086, "jade")
        for i in (-1, 1):
            b.rod((0, 0.496, 3.256), (i * 0.64, -1.176, 3.671), 0.037, "jade", 7)
        b.box(0, -1.214, 2.914, 1.819, 0.096, 1.052, "daylight")
        for width, h, z, color in [(1.856, 1.103, 2.89, "white"), (0.598, 0.452, 3.038, "fieldPaint")]:
            for side in (-1, 1):
                b.box(side * width / 2, -1.267, z, 0.049, 0.057, h, color)
            for zz in (z, z + h):
                b.box(0, -1.267, zz, width + 0.04, 0.055, 0.049, color)
        b.box(0, -1.353, 2.954, 0.153, 0.192, 0.09, "truss")
        b.ring(0, -1.606, 3.028, 0.234, 0.022, 0.022, "truss", 32)

        # Counterwound strands.
        def pt(k, j):
            t = k * tau / 12
            r = (0.227, 0.173, 0.141, 0.148)[j]
            return (r * cos(t), -1.606 + r * sin(t), 3.033 - 0.137 * j)

        for i in range(12):
            for d in (-1, 1):
                b.wire([pt(i + d * j / 2, j) for j in range(4)], 0.0045, "fieldPaint", 4)
            b.rod(pt(i, 3), pt(i + 1, 3), 0.005, "fieldPaint", 4)
    for name, length, ht, drop in [(NET, 12.798, 1.068, 0.158), (VOLLEY, 10.42, 2.395, 0.035)]:
        with kit.mesh("MASTER", name) as b:
            for s in (-1, 1):
                b.cyl(s * length / 2, 0, -0.051, ht + 0.156, 0.054, "railgrey", 10)
                b.cyl(s * length / 2, 0, 0.015, 0.15, 0.133, "jade", 8)
            mat = "black" if name == NET else "white"

            def pt(u, z=0):
                return u * length / 2, 0, ht - drop * (1 - u * u) - z

            for k in range(11):
                b.wire(
                    [pt(i / 10, k * 0.087) for i in range(-10, 11)],
                    0.018 if k == 0 else 0.004,
                    "fieldPaint" if k == 0 else mat,
                    4,
                )
            for i in range(-65, 66):
                b.rod(pt(i / 65), pt(i / 65, 0.872), 0.0041, mat, 4)
            if name == NET:
                b.box(0, 0, -0.014, 0.059, 0.027, 0.947, "white")


def court(kit, b, uid, kind, x, y, w, d):
    tennis = kind == "tennis"
    volley = kind == "volleyball"

    def mark(u, v, a, c):
        b.box(x + u, y + v, FLOOR + 0.002, a, c, 0.002, "fieldPaint")

    b.box(
        x,
        y,
        FLOOR - 0.016,
        w + 0.122,
        d + 0.122,
        0.016,
        ("holdGreen" if tennis else "acrylic") if not volley else "laneRed",
    )
    for s in (-1, 1):
        mark(s * w * 0.5, 0, 0.063, d)
        mark(0, s * d * 0.5, w + 0.052, 0.067)
        if tennis:
            mark(0, s * 6.401, 8.23, 0.058)
            mark(4.115 * s, 0, 0.053, d)
            mark(0, s * d * 0.25, 0.063, d * 0.48)
        elif volley:
            mark(0, s * 3, w, 0.058)
        else:
            free = d / 2 - 5.793
            mark(0, s * free, 4.886, 0.072)
            mark(0, 0, w, 0.062)
            for k in (-1, 1):
                mark(k * 2.443, s * (free + 2.9), 0.068, 5.8)
                mark(k * 6.519, s * (d / 2 - 1.438), 0.064, 2.876)
            a = pi * (1 + s / 2)
            arc(b, x, y + s * free, 1.804, a - pi * 0.5, a + pi * 0.5, 0.067, FLOOR + 0.004)
            arc(b, x, y + s * (d / 2 - 1.606), 6.646, a - 1.378, a + 1.378, 0.067, FLOOR + 0.004)
            kit.instance(
                SPORT, BASKET, (x, y + s * d / 2, FLOOR - 0.017), theta=0 if s > 0 else pi, court=uid
            )
    if tennis or volley:
        if volley:
            mark(0, 0, w, 0.064)
        kit.instance(SPORT, NET if tennis else VOLLEY, (x, y, FLOOR - 0.017), court=uid)
    else:
        arc(b, x, y, 1.796, 0, tau, 0.066, FLOOR + 0.005)


def rain_hall(b):
    """Ribbed barrel vault. The scalloped edge and narrow north service
    band are seen from 0064. Bay count and wall section are estimates."""
    a, c, d, e = -279.436, 330.197, -217.115, 427.611
    bays = 14
    pitch = (e - c) / bays

    def pt(t, s, dz=0):
        return (
            a + (d - a) * t - 1.699 * cos(pi * t) ** 9 * (0.336 + 0.664 * cos(s * tau)),
            c + pitch * s,
            9.784 + 6.1 * 4 * t * (1 - t) + 0.13 * cos(s * tau) + dz,
        )

    for j in range(bays + 1):
        for x in (a + 1.076, d - 1.076):
            b.cyl(x, c + pitch * j, 0, 10.979, 0.269, "alloy", 12, 0.216)
            b.cyl(x, c + pitch * j, -0.034, 1.223, 0.446, "redBlocks", 12)
            b.cyl(x, c + pitch * j, 9.873, 0.36, 0.4, "railgrey", 10)
        for k in range(28):
            t = k / 28
            u = (k + 1) / 28
            b.rod(pt(t, j, -0.021), pt(u, j, -0.021), 0.113, "silver", 7)
            b.rod(pt(t, j, -0.895), pt(u, j, -0.895), 0.083, "steel", 7)
            b.rod(
                pt(t, j, -0.075 if k % 2 else -0.89),
                pt(u, j, -0.888 if k % 2 else -0.069),
                0.05,
                "steel",
                6,
            )
            if j < bays:
                for m in range(4):
                    v = j + m * 0.25
                    b.poly([pt(t, v), pt(u, v), pt(u, v + 0.25), pt(t, v + 0.25)], "shadeSkin")
                    if k in (0, 27):
                        end = 0 if k == 0 else 1
                        b.rod(pt(end, v), pt(end, v + 0.25), 0.141, "silver")
                b.rod(pt(t, j, 0.069), pt(t, j + 1, 0.069), 0.039, "silver", 6)
                if not k % 4:
                    b.rod(pt(t, j, -0.518), pt(u, j + 1, -0.515), 0.053, "alloy")
            else:
                b.poly(
                    [
                        pt(t, j, -0.072),
                        pt(u, j, -0.072),
                        (*pt(u, j)[:2], 8.515),
                        (*pt(t, j)[:2], 8.515),
                    ],
                    "zinc",
                )
        if j < bays:
            for t in (0.172, 0.427, 0.638, 0.828):
                x, y, z = pt(t, j + 0.49, -1.293)
                b.cyl(x, y, z, 0.67, 0.036, "steel", 7)
                b.box(x, y, z - 0.082, 0.844, 0.379, 0.194, "luminaire")
    x = (a + d) * 0.5
    b.box(x, e - 2.494, -0.041, 58.537, 5.673, 8.462, "redBlocks")
    b.box(x, e - 2.493, 8.387, 58.724, 5.832, 0.219, "soffit")
    for j in range(13):
        u = x + (j - 6) * 4.408
        for s in (-1, 1):
            v = e - 2.494 + s * 2.837
            b.box(u, v + s * 0.068, 0.186, 1.264, 0.166, 8.015, "glass")
            for k in (2.317, 4.875, 7.346):
                b.box(u, v + s * 0.144, k, 1.395, 0.094, 0.076, "railgrey")
        b.box(u, e - 2.778, 8.517, 2.138, 1.237, 0.708, "silver")
    for i in range(4):
        b.box(x, e - 2.734 - 0.363 * i, 8.726, 54, 0.288, 0.217, "cap")


def basketball(uid):
    # Within the mapped outer fence, keep the longitudinal and
    # transverse paths free, including behind both baskets.
    if uid == "w502268393":
        return [(315.9, 452.107), (319.749, 484.149)] + [
            (324.322, 519.854 + 33.087 * i) for i in range(3)
        ]
    if uid == "w546241394":
        return [
            (x, y)
            for y in (221.65, 255.71, 288.412)
            for x in (-344.95, -325.9, -307.7, -289.0, -261.65, -242.0, -223.0)
        ]
    return []


def courts(kit, f, meta):
    if not meta["courts"]:
        masters(kit)
    sport = f["sport"]
    g = f.g
    a, c, d, e = g.bounds
    rain = f.uid == "w362975661"
    tennis = sport == "tennis"
    volleyball = sport == "volleyball"
    data = []
    with kit.mesh(
        SPORT, f.name + " · 场线", basis="OSM outline. Court subdivisions estimated.", court=f.uid
    ) as b:
        b.plane(g, 0.075, "runOff" if sport != "basketball" else "playBlue")
        if rain:
            e -= 7.681
            a += 1.458
            d -= 1.576
        if kit.info.get("edition", 0) >= 64 and basketball(f.uid):
            cells = basketball(f.uid)
        elif f.uid == "w502268393":
            cells = [(317.118, 451.904), (321.016, 484.149), (337.045, 484.149)]
            cells.extend((x, 517.229 + 33.595 * i) for i in range(3) for x in (321.564, 337.407))
        else:
            n, m = (6, 2) if tennis else (4, 3) if volleyball else (3, 3) if rain else (8, 3)
            cells = [
                (a + (i + 0.5) * (d - a) / n, c + (j + 0.5) * (e - c) / m)
                for j in range(m)
                for i in range(n)
            ]
        for x, y in cells:
            w, l = (
                (10.97, 23.77)
                if tennis
                else (9.0, 18.0)
                if volleyball
                else (14.63, 25.684 if rain else 27.723)
            )
            cell = box(x - w / 2, y - l / 2, x + w / 2, y + l / 2)
            assert g.covers(cell), (f.uid, x, y)
            court(kit, b, f.uid, sport, x, y, w, l)
            data.append([x, y, w, l])
        if not rain:
            for p, q in segments(g.exterior.coords):
                length = dist(p, q)
                if length < 0.05:
                    continue
                step = max(1, round(length / 2.792))
                b.beam(p, q, 2.891, 0.087, 0.062, "jade")
                for k in range(step):
                    t = k / step
                    b.cyl(
                        p[0] * (1 - t) + q[0] * t,
                        p[1] * (1 - t) + q[1] * t,
                        0.022,
                        2.92,
                        0.047,
                        "jade",
                        7,
                    )
        else:
            with kit.mesh(
                SPORT,
                "风雨球场 · 波形挑檐与北侧设备带",
                basis="0064. Roof and service frontage inferred.",
            ) as roof:
                rain_hall(roof)
    meta["courts"].append(dict(uid=f.uid, sport=sport, cells=data))
    return g
