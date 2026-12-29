"""Xinda / 综合楼. The upper outline uses the arc visible in 0203. Relative roof
heights are estimated from 0203/0207. Keep the four map extremities. The
recesses are real cuts through the lower volume on both sides of the building.
"""

from dataclasses import replace
from math import pi
from random import Random

from academic_parts import (
    DARK,
    FRAME,
    RED,
    WHITE,
    chiller,
    cornice,
    gutter,
    ladder,
    vent,
    window,
)
from mesh import Side, segments
from placards import BASIS, mail, sign
from shapely import Point, Polygon, box, orient_polygons
from shapely.ops import unary_union
from traffic import place

OWNER = "w502268394"
GROUP = "30b · 信达楼 | Xinda"
TOP = 12.113
DECK = 11.295
BANDS = [3.512, 7.162, 10.792]
SE = (151.21015, 574.998132)
NE = (151.25791, 598.677362)
RAMP = 0.6
# The far threshold and the two ramp edges are visible in Guide 28.
# Include a 126 mm frame return in the recess. Occluded wall widths inferred.
DEPTH = {"east": 3.207, "clinic": 3.931}
OFFSET = 0.593
LANDING = 0.201
RUN = 1.274
SPAN = 1.483
SHIFT = 0.145
TAB = 1.736
CZ = 3.794
MAILSTART = 575.597
MAILEND = 582.009


def bowed(u):
    return (71.67137 + 21.6015 * u, 585.147 - 16.175 * u + 6.13634 * u * u)


BREAKS = [0, 0.083, 0.228, 0.312, 0.437, 0.467, 0.606, 0.694, 0.827, 0.944, 1]
ARC = [bowed(t) for t in BREAKS]
MAIL = ((151.21136, MAILSTART), (151.22431, MAILEND))
HOSP = (bowed(0.437), bowed(0.827))
PORCHES = {"east": MAIL, "clinic": HOSP}


def tag(f, t):
    coords = list(f.g.exterior.coords)
    assert abs(coords[4][1] - 575.11) < 0.01 and abs(coords[5][0] - 151.21) < 0.01
    # Keep the original record in the source extraction. Add the narrow
    # service shaft on the inside of the return in the same local edit.
    g = Polygon(
        coords[:2]
        + [(71.693, 591.398), (69.564, 591.398), (69.564, 587.821), (71.68, 587.821)]
        + ARC
        + coords[5:]
    )
    assert g.is_valid and g.symmetric_difference(f.g).area < 70
    t.update(
        storeys=3,
        height_m=TOP,
        height_basis="0203 and 0207 oblique views. 3 storeys, partly recessed. Roof screens and vent shaft to about 16 m.",
        reference="HDU 2021 guide 28 and 29 / 0203 / 0207",
        status="西翼弧面、东侧蓝白牌位置与屋面高差由照片推断。中段和北侧分格为补全。底层收发厅推定在东面。",
        area_removed_m2=round(f.g.area - g.area, 3),
        correction="0203 curve and shaft at SW corner. Overall map anchors retained.",
    )
    return replace(f, g=g)


def zone(wall, lo, hi, out0, out1):
    return Polygon([wall.point(t, d) for t, d in [(lo, out0), (hi, out0), (hi, out1), (lo, out1)]])


def court():
    east = Side(None, *MAIL)
    clinic = Side(None, *HOSP)
    return unary_union(
        [
            zone(clinic, -4.55, clinic.length + 3.017, -1.2, 12.537),
            zone(east, -0.586, east.length + 0.416, -1.563, 5.045),
            box(92.975, 566.464, 111.427, 576.639),
            box(72.529, 564.895, 89.836, 571.129),
            box(129.61, 565.864, 141.739, 576.184),
        ]
    )


def paving(kit, paving):
    area = court()
    stone = paving.intersection(area)
    with kit.mesh(GROUP, "信达楼 · 青灰砖与浅色门前铺地", host=OWNER, basis=BASIS) as b:
        b.solid(stone, -0.031, 0.099, "xindaPave", bottom=False)
        for key, limits in PORCHES.items():
            s = b.frame(*limits)
            mid = s.length * 0.5
            x0, x1 = mid - 1.524, mid + 1.524
            foot = zone(s, x0, x1, 2.178, 13.123).intersection(stone)
            b.plane(foot, 0.1015, "hallstone")
            for d in [0.561, 1.186, 2.182, 7.36, 10.511]:
                stripe = zone(s, -7, s.length + 4, d, d + 0.191).intersection(stone)
                b.plane(stripe, 0.103, "redSlip")
            # Longitudinal bands continue the limestone path across the medical court.
            for x in [x0, x1]:
                band = zone(s, x - 0.076, x + 0.076, 2.157, 13.199).intersection(stone)
                b.plane(band, 0.102, "rosegranite")
            for x, d in [(1.075, 4.06), (mid + 2.66, 5.089), (s.length + 0.9, 3.27)]:
                xx, yy = s.point(x, d)
                if not stone.contains(Point(xx, yy).buffer(0.416)):
                    continue
                b.cyl(xx, yy, 0.098, 0.009, 0.396, "zinc", 20)
                b.cyl(xx, yy, 0.105, 0.006, 0.329, "railgrey", 22)
                for j in range(7):
                    w = 0.597 - 0.026 * (j - 3) ** 2
                    b.box(xx, yy + (j - 3) * 0.072, 0.11, w, 0.019, 0.006, "steel")
    return paving.difference(area)


def next_detail(b):
    return b.kit.info.get("edition", 0) >= 35


def backing(b):
    # Set each plaque tangent to its own facet of the curved wall, with
    # a continuous channel covering the slight cavity at each end.
    for j, centre, width, clinic in [(6, 1.003, 1.82, True), (7, 1.113, 1.871, False)]:
        face = b.frame(ARC[j], ARC[j + 1])
        face.box(centre, 0.153, 3.529, width + 0.047, 0.109, 0.575, WHITE)
        for z in [3.55, 4.023]:
            face.box(centre, 0.214, z, width + 0.042, 0.064, 0.064, "alloy")
        sign(b, face, centre, 3.816, 0.237, width, clinic)
    # A plaque on the straight brick pier beside the entrance, no invented copy.
    s = b.frame(ARC[8], ARC[9])
    s.box(0.514, 0.091, 1.248, 0.605, 0.185, 1.818, "bronzed")
    for j in range(4):
        s.box(0.514, 0.188, 1.501 + j * 0.392, 0.51, 0.019, 0.034, "oldgold")


def jambs(b, key, wall, r):
    s = b.frame(*wall)
    W = s.length
    east = key == "east"
    mid = W * 0.5
    depth = DEPTH[key]
    offset = mid if east else mid - 0.101
    width = TAB if east else 1.81
    # Two flanking returns, a split soffit and a lit service doorway.
    s.box(mid, -depth * 0.5, 0.05, W + 0.164, depth + 0.012, RAMP - 0.05, "hallstone")
    for signum in [-1, 1]:
        x = mid + signum * W * 0.5
        s.box(x - 0.024 * signum, -depth * 0.5, RAMP, 0.163, depth + 0.026, BANDS[0] - RAMP, WHITE)
        s.box(x - 0.041 * signum, -depth * 0.5, RAMP, 0.208, depth + 0.012, 0.111, "ash")
        s.box(x - signum * 0.066, -0.033, 0.172, 0.156, 0.095, 3.355, "cloudcoat")
        s.box(x + 0.203 * signum, 0.011, 0.121, 0.408, 0.211, 0.683, "greycourse")
    s.box(mid, -depth * 0.5, 3.454, W + 0.09, depth + 0.036, 0.103, "cloudcoat")
    s.box(mid, -depth * 0.5, 3.331, 0.237, depth, 0.169, "porcelainBlue")
    for left in [True, False]:
        for d in [1.011, depth - 0.624]:
            fraction = 0.28
            if b.kit.info["edition"] >= 36 and d > 1.014:
                fraction = 0.354
                d = depth - 1.138
            x = W * (fraction if left else 1 - fraction)
            b.cyl(*s.point(x, -d), 3.395, 0.077, 0.115, "steel", 16)
            b.cyl(*s.point(x, -d), 3.363, 0.051, 0.096, "porcelain", 16, 0.075)
            if next_detail(b):
                # Glazed downward fixtures cast light on the aperture even in daylight.
                b.kit.info.setdefault("recess_lights", []).append([*s.point(x, -d), 3.338])
                b.cyl(*s.point(x, -d), 3.347, 0.019, 0.071, "porchBulb", 20, 0.093)
    s.box(mid, -depth - 0.057, 0.506, W + 0.273, 0.122, 3.019, "shutter")
    # Set the side lights and transom behind the individual handles and mullions.
    margin = OFFSET if east else 0.104
    panel = (W - 2 * margin) / 6
    if east:
        for t in [-1, 1]:
            s.box(
                mid + t * (W - margin) * 0.5, -depth + 0.039, 0.534, margin + 0.037, 0.099, 2.913, WHITE
            )
        s.box(mid, -depth + 0.041, 3.394, W, 0.116, 0.068, WHITE)
    for j in range(6):
        x = mid + (j - 2.5) * panel
        if next_detail(b):
            s.box(x, -depth + 0.044, RAMP + 0.036, panel - 0.02, 0.043, 2.695 - RAMP, "mailGlass")
            s.box(x, -depth + 0.044, 2.699, panel - 0.022, 0.043, 0.672, "smokedTransom")
            if j in (2, 3):
                # Paper and appointment slips visible on the doors, no personal content.
                X = x + (1 if j == 2 else -1) * panel * 0.263
                z = 2.048 + (j - 2) * 0.187
                s.box(X, -depth + 0.074, z, 0.178, 0.012, 0.216, "dirtyWhite")
                s.box(X, -depth + 0.081, z + 0.175, 0.146, 0.006, 0.012, "plumEnamel")
                for i in range(5):
                    s.box(
                        X,
                        -depth + 0.081,
                        z + 0.034 + i * 0.024,
                        0.133 - 0.007 * i,
                        0.006,
                        0.004,
                        "railgrey",
                    )
        else:
            s.box(x, -depth + 0.044, RAMP + 0.036, panel - 0.02, 0.043, 3.37 - RAMP, "mailGlass")
        s.box(x, -depth + 0.084, 1.729, panel - 0.035, 0.025, 0.079, "frosted")
        s.box(x, -depth + 0.091, 1.764, panel - 0.035, 0.016, 0.028, "postalGreen")
        for z in [0.581, 2.647, 3.328]:
            s.box(x, -depth + 0.117, z, panel + 0.002, 0.11, 0.085 if z > 0.7 else 0.127, "porcelain")
        if j in [1, 2, 3, 4]:
            d = 1 if j % 2 else -1
            s.box(x, -depth + 0.087, 1.05, panel - 0.015, 0.057, 0.021, "alloy")
            X = x + d * (panel * 0.5 - 0.14)
            org = s.point(X, -depth + 0.271)
            b.cyl(*org, 1.326, 0.687, 0.019, "silver", 8)
            for z in (1.364, 1.979):
                b.beam(s.point(X, -depth + 0.09), org, z, 0.032, 0.032, "alloy")
        if j in [0, 5]:
            s.box(x, -depth + 0.101, 0.56, panel - 0.066, 0.126, 0.29, "alloy")
    for j in range(7):
        s.box(mid + panel * (j - 3), -depth + 0.126, RAMP, 0.091, 0.117, 2.852, "porcelain")
    if east:
        mail(b, s, mid, 2.98, -depth + (0.065 if next_detail(b) else 0.071), panel)
    if next_detail(b) and not east:
        # The doorway returns three modules earlier on the right of the photo.
        divider = mid + 1.975
        s.box(divider, -depth + 0.741, 0.54, 0.417, 1.5, 2.979, "porcelainBlue")
        for j in (2, 3):
            x = mid + (j - 2.5) * panel
            s.box(x, -depth + 0.124, 0.948, 0.655, 0.041, 1.336, "porcelain")
            s.box(
                x, -depth + 0.146, 1.753, 0.616, 0.019, 0.451, ("frosted" if j == 2 else "emeraldTab")
            )
            for i in range(9):
                s.box(
                    x, -depth + 0.147, 1.127 + i * 0.061, r.uniform(0.329, 0.55), 0.012, 0.017, "alloy"
                )
    # South-side light, one small notice case and non-legible paper slips.
    edge = b.frame(s.point(0.102, 0), s.point(0.102, -depth))
    other = b.frame(s.point(W - 0.102, -depth), s.point(W - 0.102, 0))
    window(edge, 0.761, 1.432, 1.314, 1.776, 3, r, out=0.063, head=0.588, fold=False, glass="clearview")
    for wall, centre, span in [(edge, depth - 0.876, 0.508), (other, depth - 1.66, 2.387)]:
        wall.box(centre, 0.065, 1.773, span, 0.125, 1.026, "alloy")
        wall.box(centre, 0.125, 1.824, span - 0.085, 0.051, 0.927, "cobaltTab")
        for j in range(5 if span > 1 else 1):
            step = (span - 0.12) / (5 if span > 1 else 1)
            xx = centre + (j - 2) * step if span > 1 else centre
            wall.box(
                xx,
                0.151,
                1.889,
                step - 0.022,
                0.018,
                0.688,
                r.choice(["porcelain", "dirtyWhite", "porcelainBlue"]),
            )
            for k in range(7):
                wall.box(
                    xx, 0.161, 1.959 + k * 0.081, step * r.uniform(0.415, 0.825), 0.003, 0.014, "acslat"
                )
    # Lapped granite treads and a single, full-depth slope through the centre.
    span = SPAN if east else 1.621
    mid0 = mid + SHIFT if east else mid
    rise = (RAMP - 0.099) / 4
    landing = LANDING if east else 0.826
    s.box(mid, landing * 0.5, 0.058, W + 0.253, landing + 0.041, RAMP - 0.058, "hallstone")
    run = RUN if east else 2.314
    tread = 0.297 if east else 0.341
    for i in range(4):
        for u, v in [(-0.126, mid0 - span * 0.5), (mid0 + span * 0.5, W + 0.126)]:
            y = landing + tread * (i + 0.5)
            h = RAMP - rise * i
            s.box(0.5 * (u + v), y, 0.054, v - u, tread + 0.003, h - 0.054, "steps")
            s.box(0.5 * (u + v), y + 0.019, h - 0.046, v - u, tread + 0.011, 0.047, "hallstone")
            for dy in (0.06, 0.089, 0.116):
                s.box((u + v) * 0.5, y + dy, h + 0.001, v - u, 0.008, 0.002, "riser")
    a, b1 = mid0 - span * 0.5, mid0 + span * 0.5
    c, d = landing, landing + run
    corners = [
        (*s.point(u, v), z)
        for u, v, z in [(a, c, RAMP + 0.002), (b1, c, RAMP + 0.002), (b1, d, 0.104), (a, d, 0.104)]
    ]
    b.poly(corners[::-1], "forestone")
    for p, q in segments(corners + corners[:1]):
        b.poly([p, q, (*q[:2], 0.064), (*p[:2], 0.064)], "riser")
    # The plaques sit on the white beam. The second board at the clinic is green.
    s.box(mid, 0.042, 3.502, W + 0.553, 0.216, 0.578, WHITE)
    return offset, width


def entrances(kit):
    r = Random(9745)
    for key, wall in PORCHES.items():
        east = key == "east"
        with kit.mesh(
            GROUP,
            "收发大厅 · 门斗坡道" if east else "校医院 · 门廊",
            host=OWNER,
            portal=key,
            basis=BASIS,
        ) as b:
            x, width = jambs(b, key, wall, r)
        with kit.mesh(
            GROUP,
            "信达楼 · 东门牌" if east else "信达楼 · 校医院门牌",
            host=OWNER,
            placard=key,
            basis=BASIS,
        ) as b:
            s = b.frame(*wall)
            if not east and next_detail(b):
                backing(b)
            else:
                sign(b, s, x if east else x + 1.041, CZ if east else 3.823, 0.153, width)
            if not east and not next_detail(b):
                sign(b, s, x - 1.059, 3.823, 0.153, width * 0.989, clinic=True)
                s.box(s.length + 0.898, 0.163, 1.096, 0.884, 0.083, 1.749, "bronzed")
                for j in range(3):
                    s.box(s.length + 0.898, 0.211, 1.383 + 0.421 * j, 0.714, 0.019, 0.054, "oldgold")
        # Two anonymous bicycles. All parts are linked to the common bicycle library.
        s = Side(None, *wall)
        if east:
            poses = (
                [(0.754, -1.695, 0.89), (s.length - 0.814, -1.721, -0.617)]
                if kit.info["edition"] >= 35
                else [(0.725, -1.643, 0.131), (s.length - 0.692, -1.839, -0.16)]
            )
            for j, (u, d, a) in enumerate(poses):
                kit.instance(
                    "61 · 路上 | Travel",
                    ("City cycle 3" if kit.info["edition"] >= 35 else "City cycle " + str(3 + j)),
                    (*s.point(u, d), RAMP),
                    1,
                    s.a + pi / 2 + a,
                    basis=BASIS,
                )


def lightslot(s, x, z, h, r):
    for k in (-1, 1):
        window(
            s,
            x + k * 0.55,
            z,
            0.392,
            h,
            1,
            r,
            head=0.585,
            out=0.062,
            glass="slatesash",
            profile=0.045,
            fold=False,
        )


def railing(s, x, w, z):
    s.box(x, 0.393, z - 0.07, w + 0.083, 0.807, 0.085, "porcelain")
    for j in range(3):
        s.box(x, 0.753, z + 0.215 + 0.292 * j, w, 0.058, 0.082, "alloy")
        s.box(x, 0.783, z + 0.265 + 0.292 * j, w, 0.066, 0.044, "porcelain")
    for d in [-0.484, 0.484]:
        s.box(x + w * d, 0.745, z, 0.067, 0.073, 0.872, "zinc")


def band(b, plan, main):
    # Courses follow the complete profile. A single broad tangent would flatten the arc.
    for z, d in zip(BANDS, [0.572, 0.596, 0.525]):
        g = plan if z < 10 else main
        line = g.boundary.buffer(0.121, join_style="mitre")
        b.solid(line, z, z + d, WHITE)
        b.solid(g.boundary.buffer(0.146, join_style="mitre"), z - 0.037, z + 0.017, "porcelainBlue")


def structure(kit, f, t):
    plan = orient_polygons(f.g)
    low = box(132.812, 591.429, 151.5, 600.817)
    main = plan.difference(low)
    cutouts = []
    for k, limits in PORCHES.items():
        s = Side(None, *limits)
        cutouts.append(zone(s, -0.06, s.length + 0.06, -DEPTH[k] - 0.079, 1.331))
    with kit.mesh(GROUP, "信达楼 · 综合楼", **t) as b:
        ground = plan.difference(unary_union(cutouts))
        assert ground.is_valid
        b.solid(ground, -0.203, 3.463, RED)
        b.solid(plan, 3.459, 7.158, RED)
        b.solid(main, 7.152, DECK, RED, DARK)
        b.solid(plan.intersection(low), 7.151, 7.834, WHITE, DARK)
        cornice(b, plan.intersection(low), 7.839, 0.215, 0.422, RED, FRAME)
        cornice(b, main, DECK, 0.214, TOP - DECK - 0.104, RED, FRAME)
        if next_detail(b):
            # Clip resurfacing to the parapet. White on the inside, brick on the outside.
            stroke = main.buffer(-0.223, join_style="mitre").boundary.buffer(0.029, join_style="mitre")
            b.solid(stroke, DECK - 0.008, TOP - 0.094, WHITE, "alloy")
        band(b, plan, main)
        # The west return carries a separate, much taller light stone shaft.
        shaft = box(69.366, 587.427, 72.718, 591.431)
        b.solid(shaft, -0.102, 15.552, "hallstone")
        cornice(b, shaft, 15.55, 0.167, 0.062, "porcelainBlue", "porcelain")
        for p, q in segments(orient_polygons(shaft).exterior.coords):
            s = b.frame(p, q)
            for i in range(10):
                s.box(s.length * 0.5, 0.001, 0.327 + 1.512 * i, s.length + 0.004, 0.016, 0.014, "riser")
            for j in range(1, 3):
                s.box(s.length * j / 3, 0.005, 0.163, 0.018, 0.013, 15.407, "riser")
        # Protect the exposed ends of the north wing.
        b.solid(ground.boundary.buffer(0.073, join_style="mitre"), 0.051, 0.457, "greycourse")
        # Thresholds remain open, and all wall coatings turn into the reveals.
        for key, limits in PORCHES.items():
            s = b.frame(*limits)
            # Bridge the setback left by the landscaped paving mask at the foot of the steps.
            b.solid(
                zone(s, -0.115, s.length + 0.113, -DEPTH[key] - 0.118, 1.121),
                -0.036,
                0.098,
                "forestone",
            )
    entrances(kit)


def front(kit):
    r = Random(61052)
    with kit.mesh(
        GROUP, "信达楼 · 西弧面与南向窗带", host=OWNER, basis="guide21 29 / 0203-14 / 0207-398"
    ) as b:
        for j, (p, q) in enumerate(segments(ARC)):
            s = b.frame(p, q)
            n = s.length
            if j in (1, 3, 5, 7):
                for z in (4.103, 7.769):
                    s.box(n * 0.5, 0.071, z, n + 0.038, 0.183, 3.081, WHITE)
                    window(
                        s,
                        n * 0.5,
                        z + 0.159,
                        n - 0.226,
                        2.764,
                        4,
                        r,
                        out=0.203,
                        head=0.647,
                        profile=0.082,
                        glass=r.choice(["clearview", "greyglass", "draped"]),
                    )
                    for x in [n * 0.298, n * 0.703]:
                        s.box(x, 0.329, z + 0.293, 0.042, 0.043, 1.111, "alloy")
                    for k in range(2):
                        s.box(n * 0.5, 0.344, z + 0.18 + k * 0.801, n, 0.067, 0.071, "porcelain")
                    for i in range(16):
                        s.box((i + 0.5) * n / 16, 0.341, z + 0.203, 0.023, 0.026, 0.79, "alloy")
                if j <= 3:
                    window(s, n * 0.5, 0.892, n - 0.516, 2.352, 4, r, out=0.13, glass="blinds")
                    for i in range(20):
                        s.box((i + 1) * n / 21, 0.266, 0.859, 0.018, 0.018, 2.411, "railgrey")
            if j in (2, 6):
                for k, z in enumerate((4.102, 7.764)):
                    s.box(n * 0.5, 0.069, z, n + 0.041, 0.164, 3.103, "cloudcoat")
                    chiller(s, n * 0.5, z + 0.197, k, 0.152, 1.079)
                    if j == 6 and k == 0:
                        chiller(s, n * 0.5, z + 1.369, 1, 0.172, 1.033)
                    railing(
                        s,
                        n * 0.5,
                        n - 0.081,
                        z + (0.173 if j == 6 and k == 0 and kit.info["edition"] >= 36 else 0.024),
                    )
            elif j in (4,):
                s.box(n * 0.5, 0.037, 4.075, n + 0.012, 0.18, 6.762, "porcelain")
            elif j == 8:
                for z in (0.836, 4.614, 8.214):
                    lightslot(s, n * 0.532, z, 2.225, r)
                chiller(s, n - 0.512, 4.327, 2, 0.109, 0.905)
            elif j == 9:
                s.box(n * 0.5, 0.091, 4.013, n + 0.055, 0.204, 6.882, "porcelainBlue")
                for z in [4.345, 7.996]:
                    window(s, n * 0.5, z, n - 0.016, 2.437, 3, r, out=0.244)
        # Horizontal railing and white cladding at the junction with the upper monitor.
        s = b.frame(ARC[-1], SE)
        w = 4.134
        for k in range(14):
            x = (k + 0.5) * w
            for i, z in enumerate((0.792, 4.374, 8.014)):
                if i == 0 and k in (2, 3, 10):
                    continue
                span = w - 0.522 if k not in (1, 6, 9) else w - 0.245
                s.box(x, 0.081, z - 0.258, span + 0.21, 0.214, 2.914, WHITE)
                window(
                    s,
                    x,
                    z,
                    span - 0.183,
                    2.454,
                    5,
                    r,
                    out=0.229,
                    head=0.561,
                    glass=r.choice(["greyglass", "blinds", "draped"]),
                )
                if i == 1 and k in (0, 1, 3, 4, 7, 9):
                    chiller(s, x + 0.291, z - 0.515, k % 3, 0.369, 0.941)
                if i == 1:
                    for n in range(3):
                        s.box(x, 0.541, z + 0.07 + 0.241 * n, span + 0.112, 0.059, 0.047, "alloy")
                    for u in (-1, 0, 1):
                        s.box(
                            x + u * (span * 0.5 - 0.015), 0.54, z - 0.152, 0.051, 0.065, 0.831, "alloy"
                        )
            if k in (1, 6, 11):
                gutter(s, x + w * 0.5, 11.809, depth=0.376)
            if k in (2, 3, 10):
                window(
                    s,
                    x,
                    0.152,
                    w - 0.667,
                    3.215,
                    4,
                    r,
                    out=0.183,
                    door=True,
                    glass="mailGlass",
                    fold=False,
                )
                s.box(x, 0.93, 3.339, w + 0.011, 1.894, 0.174, WHITE)
        # High corner post. The gap behind it runs parallel to the strip windows.
        s.box(2.561, 1.142, 0.095, 0.976, 1.101, 15.872, WHITE)
        s.box(2.561, 1.17, 0.092, 1.051, 1.162, 0.641, "greycourse")
        s.box(2.561, 0.986, 10.811, 1.531, 2.02, 0.512, WHITE)
        s.box(2.561, 0.545, 14.904, 1.313, 2.221, 0.389, WHITE)
        # Ladder to the bend, based on the 0203 roof silhouette.
        side = b.frame(ARC[6], ARC[7])
        if next_detail(b):
            side = b.frame(ARC[7], ARC[8])
        side.box(0.286, 0.341, 11.831, 1.009, 0.794, 0.493, "dirtyWhite")
        side.box(0.286, 0.811, 11.898, 0.766, 0.051, 0.359, "railgrey")
        for i in range(2):
            x = 0.09 + i * 0.296
            side.box(x, 0.443, 10.291, 0.029, 0.063, 1.569, "steel")
            for z in (10.499, 11.767):
                side.box(x, 0.246, z, 0.031, 0.508, 0.043, "steel")
        for i in range(5):
            side.box(0.231, 0.464, 10.361 + i * 0.298, 0.368, 0.051, 0.034, "steel")


def service(kit):
    r = Random(9961)
    with kit.mesh(
        GROUP,
        "信达楼 · 东端设备窗与北立面",
        host=OWNER,
        basis="0207 / 14 and 398, rear pattern by inference",
    ) as b:
        s = b.frame(SE, NE)
        for z in (0.868, 4.319, 7.982):
            lightslot(s, 8.353, z, 2.21, r)
            for d in (0, 1.37):
                window(s, 12.971, z + 0.211 + d, 2.617, 0.453, 4, r, head=0, fold=False)
                if z < 6:
                    window(s, 18.124, z + 0.323 + d, 2.803, 0.411, 5, r, head=0, fold=False)
        s.box(8.199, 0.101, 0.161, 2.129, 0.246, 0.673, "greycourse")
        gutter(s, 15.54, 11.6)
        # West end visible on the far left of the faculty study.
        s = b.frame((66.723, 599.611), (66.711, 592.051))
        for z in (0.857, 4.325, 8.078):
            lightslot(s, s.length * 0.666, z, 2.251, r)
        side = b.frame((66.709, 592.037), (71.699, 592.026))
        for z in (0.991, 4.521, 8.235):
            window(side, 2.185, z, 1.346, 2.159, 2, r)
        for p, q, height in [
            ((151.253, 591.43), (132.811, 591.43), 3),
            ((151.257, 598.679), (132.82, 598.711), 2),
            ((132.82, 598.711), (132.801, 592.935), 2),
            ((132.801, 592.935), (102.766, 593.0), 3),
            ((102.766, 593.0), (102.776, 599.533), 3),
            ((102.775, 599.531), (66.728, 599.611), 3),
        ]:
            s = b.frame(p, q)
            cols = max(1, round(s.length / 4.212))
            module = s.length / cols
            for j in range(cols):
                x = module * (j + 0.5)
                for k, z in enumerate((0.98, 4.636, 8.331)[:height]):
                    if height == 3 and p[1] < 592 and k < 2:
                        continue
                    if k == 0 and s.length > 21 and j == cols // 2:
                        window(
                            s, x, 0.145, 3.159, 3.137, 4, r, door=True, glass="mailGlass", fold=False
                        )
                        s.box(x, 1.142, 3.388, 3.824, 2.446, 0.123, "porcelain")
                    else:
                        window(s, x, z, module - 0.917, 2.041, 4, r)
                        s.box(x, 0.075, z - 0.516, module - 0.749, 0.173, 0.472, WHITE)
                        if j % 3 == 1 and k > 0:
                            chiller(s, x - 0.051, z - 0.698, k, 0.242, 0.819)
                if j == 1 and p[1] > 592:
                    gutter(s, module * j + 0.14, 7.68 if height == 2 else 11.477)


def rack(b, x0, y0, x1, y1, top, m, axis=0):
    """Slatted open steel trellis. No textured roof substitute."""
    if axis:
        p, q = (x0, y0), (x0, y1)
        d = x1 - x0
    else:
        p, q = (x0, y1), (x1, y1)
        d = y1 - y0
    s = b.frame(p, q)
    L = s.length
    n = max(1, round(L / 3.553))
    k = max(1, round(d / 3.087))
    for i in range(n + 1):
        u = i * L / n
        s.box(u, d * 0.5, top - 0.249, 0.157, d + 0.145, 0.249, m)
        for j in range(k + 1):
            v = j * d / k
            if i == 0 or j == k:
                s.box(u, v, DECK, 0.211, 0.204, top - DECK - 0.145, m)
                s.box(u, v, DECK, 0.316, 0.303, 0.221, "alloy")
    for j in range(k + 1):
        v = j * d / k
        s.box(L * 0.5, v, top - 0.145, L + 0.247, 0.17, 0.18, m)
    if next_detail(b):
        # Long narrow tubes. The original high beams read as a solid sheet obliquely.
        n = max(2, round(d / 0.597))
        for j in range(n):
            v = d * (j + 0.5) / n
            s.box(L * 0.5, v, top + 0.034, L + 0.216, 0.101, 0.047, "oldWhite")
            s.box(L * 0.5, v - 0.044, top + 0.071, L + 0.203, 0.017, 0.016, "alloy")
            for k in range(1, round(L / 2.706)):
                x = k * L / round(L / 2.706)
                s.box(x, v, top + 0.081, 0.041, 0.124, 0.01, "railgrey")
        return
    for j in range(round(d / 0.429)):
        v = d * (j + 0.5) / round(d / 0.429)
        s.box(0.5 * L, v, top - 0.01, L + 0.303, 0.124, 0.089, "porcelainBlue")
        s.box(0.5 * L, v - 0.061, top + 0.072, L + 0.301, 0.024, 0.037, "alloy")


def plant(kit):
    r = Random(988)
    with kit.mesh(
        GROUP,
        "信达楼 · 高窗与屋面机房",
        host=OWNER,
        basis="0207 oblique, height and vent pattern inferred",
    ) as b:
        g = unary_union([box(96.442, 576.44, 130.011, 590.013), box(93.61, 585.355, 104.262, 598.638)])
        height = 15.323
        b.solid(g, DECK - 0.216, height, "porcelainBlue", DARK)
        cornice(b, g, height, 0.271, 0.793, WHITE, "porcelain")
        for e, (p, q) in enumerate(
            [
                ((96.436, 576.437), (130.013, 576.437)),
                ((130.011, 590.01), (104.261, 590.01)),
                ((96.431, 585.343), (96.431, 576.451)),
                ((93.612, 598.64), (93.612, 585.353)),
                ((93.612, 585.354), (96.442, 585.354)),
            ]
        ):
            s = b.frame(p, q)
            n = max(1, round(s.length / 3.627))
            for i in range(n):
                x = s.length * (i + 0.5) / n
                window(s, x, 12.346, s.length / n - 0.745, 2.112, 4 if n > 1 else 2, r, head=0.57)
                if i % 5 == 2:
                    chiller(s, x, 11.673, i % 4, 0.232, 0.914)
        # Larger stains and rectangular patches in otherwise dark membranes.
        for j in range(26):
            u, v = r.uniform(97.127, 129.119), r.uniform(577.24, 589.215)
            b.box(
                u,
                v,
                height + 0.013,
                r.uniform(0.181, 1.15),
                r.uniform(0.232, 0.91),
                0.012,
                "roofRepair",
                r.normalvariate(0, 0.092),
            )
        for j in range(7):
            x = 76.934 + j * 2.599
            b.cyl(x, 594.831, DECK, 0.267, 0.069, "zinc", 8)
            b.cyl(x, 594.831, DECK + 0.268, 0.045, 0.11, "alloy", 8)
        for x in (75.283, 79.885, 83.938):
            b.wire(
                [
                    (x, 593.931, DECK + 0.083),
                    (x + 1.015, 592.861, DECK + 0.076),
                    (x + 2.547, 592.14, DECK + 0.095),
                ],
                0.034,
                "railgrey",
            )
        # Two shadowed ventilation cabinets under the eastern lattice, details conjectural.
        for y in [579.189, 585.866]:
            b.box(142.083, y, DECK, 4.615, 5.484, 0.337, "railgrey")
            b.box(142.083, y, DECK + 0.315, 4.177, 5.061, 1.839, "acslat")
            for j in range(15):
                b.box(144.168, y, DECK + 0.37 + j * 0.115, 0.114, 4.892, 0.04, "alloy")
            b.box(142.083, y, DECK + 2.153, 4.406, 5.287, 0.114, "silver")
        for j in range(3):
            vent(b, 138.11 + j * 1.91, 596.739, 7.846, 1.714, 0.973, 1.236)
        ladder(b.frame((130.014, 576.436), (130.014, 590.011)), 3.19, DECK, 4.84)
    with kit.mesh(
        GROUP, "信达楼 · 屋顶透空格架", host=OWNER, basis="0203 west rack, 0207 side and east runs"
    ) as b:
        rack(b, 84.92, 588.661, 93.52, 598.422, 14.827, "porcelain")
        rack(b, 130.405, 575.735, 146.313, 591.003, 14.892, "porcelain")
        rack(b, 96.449, 574.694, 130.315, 576.385, 14.882, "porcelain", 1)
        rack(b, 104.683, 590.224, 130.11, 592.46, 14.88, "porcelain", 1)


def arrival(kit):
    # Vehicle in 2021 HDU guide. No markings, registrations or personal property.
    place(kit, 5, 78.363, 569.988, 0.099, -pi / 2 - 0.138, source=BASIS, arrival=OWNER)
    s = Side(None, *HOSP)
    with kit.mesh(
        GROUP, "信达楼 · 引道树池与边石", host=OWNER, basis="2021 image 29, approximate shape"
    ) as b:
        if next_detail(b):
            # Garden edge and the pair of shrubs that partly screen the service returns.
            east = b.frame(*MAIL)
            for u in [-0.311, east.length + 0.321]:
                p = east.point(u, 1.103)
                b.cyl(*p, 0.059, 0.391, 0.342, "ash", 20, 0.463)
                b.cyl(*p, 0.448, 0.046, 0.462, "greycourse", 20)
                b.cyl(*p, 0.488, 0.018, 0.411, "soil", 20)
                for j in range(3):
                    a = u + (j - 1) * 0.152
                    kit.instance(
                        "53 · 灌木 | Understorey",
                        "Laurel",
                        (*east.point(a, 1.067 + j * 0.106), 0.495),
                        1.277 - 0.136 * j,
                        0.715 + j * 2 + 0.05 * u,
                        basis=BASIS,
                    )
        for i in [0, 1]:
            x = (-2.673, s.length + (0.879 if next_detail(b) and kit.info["edition"] >= 36 else 0.239))[
                i
            ]
            for j in range(2):
                p = s.point(x + j * 1.303, 2.375)
                g = Point(p).buffer(0.789, quad_segs=6)
                b.solid(g, 0.062, 0.269, "granite", "soil")
                kit.instance(
                    "53 · 灌木 | Understorey", "Laurel", (*p, 0.248), 1.352, i + j * 0.835, basis=BASIS
                )
        x, y = s.point(s.length + (2.474 if kit.info["edition"] >= 36 else 1.5), 3.76)
        b.box(x, y, 0.085, 0.548, 0.609, 0.798, "railgrey")
        b.box(x, y, 0.863, 0.651, 0.714, 0.083, "aluminium")
        b.box(x, y, 0.948, 0.576, 0.584, 0.061, "zinc")
        b.box(x, y, 1.008, 0.433, 0.397, 0.014, "shutter")


def build(kit, f, t):
    structure(kit, f, t)
    front(kit)
    service(kit)
    plant(kit)
    arrival(kit)
