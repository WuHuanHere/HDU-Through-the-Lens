"""Individual metal letters with folded edges and standoffs, in the wall's tangent plane."""

from math import cos, sin

import numpy as np
import shapely as sg
from identity import PROPS, SCHOOL, shapes
from mesh import polygons
from scipy.interpolate import CubicSpline
from shapely.affinity import scale, translate


def tablet(b, profile, pos, angle, back, face, metal="gilt", side="letteredge", support=True):
    """X on wall, Y upwards in drawn outline. Extrusion points outwards along -Y at angle 0."""
    x, y, z = pos
    boundary = len(b.v)
    b.solid(profile, back, face - 0.004, side, side)
    # A thin bright face sits just inside the darker folded return.
    inset = profile.buffer(-0.003, quad_segs=2)
    b.solid(inset, face - 0.0043, face, metal, metal)
    if support:
        for q in polygons(profile):
            pin = q.representative_point()
            r = min(0.026, pin.distance(q.boundary) * 0.62)
            if r > 0.002:
                b.cyl(*pin.coords[0], -0.208, 0.21 + back, r, "bronze", 10)
    co, si = cos(angle), sin(angle)
    for i in range(boundary, len(b.v)):
        u, v, d = b.v[i]
        b.v[i] = (x + co * u + si * d, y + si * u - co * d, z + v)


def title(kit, group, owner, k, pos, size, angle=0):
    glyph = SCHOOL[k]
    profile = scale(shapes()[glyph], size, size, origin=(0, 0))
    with kit.mesh(group, f"{owner} · 校名 {k + 1:02} {glyph}", **PROPS, letter=glyph) as b:
        tablet(b, profile, pos, angle, 0.054, 0.135)


def logo(kit, group, x, y, z, r):
    """Independent badge and rear frame. The wall opening remains through-cut below the badge."""
    with kit.mesh(
        group, "南门 · 圆孔背架", basis="2026 HDU installation, modelled connections inferred"
    ) as b:
        for a in [-1, 1]:
            b.rod(
                (x + a * r * 0.75, y + 0.316, z - r * 0.79),
                (x - a * r * 0.75, y + 0.316, z + r * 0.79),
                0.042,
                "zinc",
            )
            b.rod(
                (x + a * r * 0.68, y + 0.316, z - r * 0.7),
                (x + a * r * 0.68, y - 0.04, z - r * 0.7),
                0.039,
                "steel",
            )
            b.rod(
                (x + a * r * 0.68, y + 0.316, z + r * 0.7),
                (x + a * r * 0.68, y - 0.04, z + r * 0.7),
                0.039,
                "steel",
            )
    with kit.mesh(group, "南门 · 蓝白校徽（2026 年）", **PROPS, installation="2026-09") as b:
        b.rod((x, y + 0.012, z), (x, y - 0.102, z), r, "zinc", 128)
        b.rod((x, y - 0.102, z), (x, y - 0.132, z), r - 0.008, "porcelain", 128)
        poly = scale(shapes()["emblem"], 2 * (r - 0.029), 2 * (r - 0.029), origin=(0, 0))
        tablet(b, poly, (x, y, z), 0, 0.130, 0.145, "hdublue", "hdublue", False)


# Freehand approximations of the library inscription, independent of the emblem artwork.
# Control tuples contain pen centre and local half-width, positive Y downwards.
PENS = [
    [
        [(15, 88, 1), (12, 81, 4), (13, 51, 4), (15, 27, 3.3), (18, 20, 1.2)],
        [
            (16, 28, 2),
            (30, 17, 3.2),
            (55, 8, 3.8),
            (71, 8, 4.3),
            (81, 14, 4.4),
            (83, 40, 3.3),
            (82, 77, 5.5),
            (77, 89, 4.7),
            (66, 88, 1.1),
        ],
        [(19, 92, 1.0), (29, 88, 4.1), (50, 84, 3.5), (76, 84, 3.1)],
        [(39, 19, 1.3), (40, 23, 3.1), (35, 35, 3.5), (25, 48, 1.9)],
        [
            (28, 33, 1.05),
            (36, 34, 2.7),
            (64, 23, 4.2),
            (65, 28, 4.2),
            (48, 49, 3.7),
            (34, 60, 2.5),
            (19, 68, 0.6),
        ],
        [(28, 40, 0.7), (37, 42, 2.7), (62, 53, 4.8), (73, 52, 1.3)],
        [(41, 58, 1.3), (52, 61, 4), (57, 64, 0.85)],
        [(27, 63, 0.65), (37, 71, 3.2), (51, 75, 3.8), (61, 74, 1.1)],
    ],
    [
        [(48, 4, 1.4), (52, 9, 4.8), (50, 21, 4.2), (46, 55, 3.3), (49, 63, 1.2)],
        [(33, 18, 0.9), (39, 19, 3.1), (62, 14, 3.3), (68, 17, 4.1), (61, 31, 3.5), (53, 37, 1.0)],
        [(12, 36, 1.0), (21, 36, 3.9), (56, 25, 3.8), (80, 19, 4.1), (86, 20, 0.8)],
        [(36, 40, 0.85), (43, 40, 2.5), (61, 35, 3.4), (68, 35, 0.8)],
        [(31, 50, 1.1), (42, 50, 3.2), (57, 47, 3.7), (65, 44, 1.1)],
        [(23, 60, 0.8), (31, 62, 4.1), (54, 56, 3.1), (76, 55, 1.6)],
        [(31, 71, 0.7), (36, 74, 3.3), (37, 89, 4.5), (39, 95, 1.6)],
        [(36, 72, 2.4), (56, 66, 3.3), (68, 67, 4.0), (65, 79, 3.6), (60, 91, 4.3), (54, 92, 1.0)],
        [(39, 81, 1.7), (51, 78, 2.7), (62, 77, 2.2)],
        [(38, 92, 1.4), (48, 89, 3.4), (60, 88, 2.8)],
    ],
    [
        [(19, 13, 0.8), (20, 20, 3.9), (13, 36, 4.1), (5, 49, 0.8)],
        [(17, 30, 2), (32, 24, 3.8), (35, 28, 3.6), (30, 38, 1.4)],
        [(22, 39, 1.2), (23, 48, 3.9), (20, 75, 4.1), (22, 87, 4.5), (38, 74, 0.91)],
        [(48, 5, 1), (58, 11, 4.3), (61, 15, 1.5)],
        [(43, 20, 1.4), (41, 26, 3.1), (37, 37, 3.4), (37, 39, 0.8)],
        [(46, 23, 1.4), (67, 19, 3.8), (85, 16, 3.3), (91, 20, 5.2), (81, 31, 1.3)],
        [(48, 37, 1.2), (49, 45, 3.6), (45, 84, 4.4), (46, 95, 1.8)],
        [(49, 40, 2.6), (70, 34, 3.9), (77, 37, 3.8), (74, 48, 4.2), (65, 52, 2.1), (49, 56, 3.3)],
        [(49, 67, 2.6), (72, 61, 4.1), (81, 64, 4.3), (78, 84, 4.3), (73, 88, 3.2), (67, 87, 1.4)],
        [(49, 89, 1.5), (63, 84, 3.7), (77, 84, 2.8)],
    ],
]


def ink(lines, thickness=1, pad=0.54):
    strokes = []
    for marks in lines:
        pts = np.array(marks)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1))]
        coords = CubicSpline(t, pts, bc_type="natural")(
            np.linspace(0, t[-1], max(6, int(t[-1] / 1.26)))
        )
        balls = sg.buffer(
            sg.points(coords[:, :2]),
            np.clip(coords[:, 2] * thickness, 0.59 * thickness, 5.5),
            quad_segs=4,
        )
        strokes.extend(sg.convex_hull(sg.union(balls[:-1], balls[1:])))
    return sg.union_all(strokes).buffer(pad, quad_segs=4).simplify(0.13)


def reading(kit, group, k, pos, angle):
    glyph = "图书馆"[k]
    orbit = kit.info.get("edition", 0) >= 23
    if orbit:
        from library_hand import PENS as paths

        if kit.info["edition"] >= 24:
            from library_hand import spaced

            poly = ink(spaced(k), (0.82, 0.795, 0.913)[k], (0.249, 0.209, 0.254)[k])
        else:
            poly = ink(paths[k])
    else:
        poly = ink(PENS[k])
    a, b, c, d = poly.bounds
    w, h = [(1.58, 1.886), (1.46, 2.19), (1.86, 1.998)][k]
    if orbit:
        w, h = [(1.798, 2.033), (1.677, 2.253), (2.013, 2.078)][k]
    poly = scale(translate(poly, -(c + a) / 2, -(b + d) / 2), w / (c - a), -h / (d - b), origin=(0, 0))
    with kit.mesh(
        group,
        "门楣 · " + glyph,
        reference="Local 0203-3.5, checked against library26. Approximate metal lettering."
        if orbit
        else "HDU 15, library25/26. Hand-constructed approximation.",
        letter=glyph,
    ) as wall:
        if kit.info.get("edition", 0) >= 24:
            # Rounded returns assembled as receding sections. The bearing
            # profile keeps internal counters open all the way to the back.
            tablet(wall, poly, pos, angle, 0.043, 0.128, "booksheen", "bronze")
            for i in range(4):
                step = poly.buffer(-0.00128 * (i + 1) ** 1.85, quad_segs=2)
                tablet(
                    wall,
                    step,
                    pos,
                    angle,
                    0.126 + i * 0.0047,
                    0.132 + i * 0.0047,
                    "bookmetal" if i == 3 else "booksheen",
                    "booksheen",
                    False,
                )
        else:
            tablet(wall, poly, pos, angle, 0.048, 0.167, "bookmetal" if orbit else "oldgold", "bronze")


def centre(kit, group):
    """West of the plaza, eastern stone wall. HDU image 0. Partial signature omitted."""
    from math import pi

    hand = kit.info.get("edition", 0) >= 19
    with kit.mesh(
        group,
        "信智楼 · 东墙铭牌与校徽",
        **PROPS,
        reference="HDU 00",
        font_basis="Individually redrawn from photo 00" if hand else "Ma Shan Zheng approximation",
    ) as b:
        b.box(-39.966, 295.783, 0.076, 1.37, 12.447, 7.974, "hallstone")
        b.box(-39.954, 295.801, 8.028, 1.561, 12.686, 0.115, "zinc")
        for y in [290.343]:
            b.box(-39.227, y, 0.12, 0.994, 0.138, 7.907, "clearview")
            for j in range(10):
                b.box(-39.15, y, 0.786 * j + 0.125, 1.04, 0.068, 0.049, "zinc")
            for a in [-1, 1]:
                b.box(-39.142, y + a * 0.51, 0.113, 0.075, 0.079, 7.925, "zinc")
        x, y, z = -39.29, 296.38, 6.946
        b.rod((x, y, z), (x + 0.113, y, z), 0.655, "pewter", 128)
        b.rod((x + 0.113, y, z), (x + 0.122, y, z), 0.643, "metalback" if hand else "porcelain", 128)
        tablet(
            b,
            scale(shapes()["emblem"], 1.266, 1.266, origin=(0, 0)),
            (x, y, z),
            pi / 2,
            0.121,
            0.148,
            "shield",
            "shield",
            False,
        )
    if hand:
        from hall_script import install

        install(kit, group)
    else:
        kit.text(group, "前沿科学技术研究中心", (-39.24, 296.39, 5.611), 0.94, "pewter", pi / 2)
    kit.text(
        group,
        "Research Center for Advanced Science and Technology",
        (-39.247, 296.39, 4.89),
        0.379 if hand else 0.36,
        "brushed" if hand else "pewter",
        pi / 2,
    )
