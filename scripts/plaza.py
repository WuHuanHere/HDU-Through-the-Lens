"""Wending Square in metres. OSM r11495343 supplies the outer and inner water edges.
The 2024 local clips show six arc flights, a raised basin, planters and eight bridges.
Stone joints, lamp fixtures, pattern on the stream bed and hidden faces are inferred.
"""

import json
from math import atan2, cos, pi, sin, tau
from pathlib import Path
from random import Random

import numpy as np
from botany import BEDS
from forum import GROUP, stonework
from mesh import rings, segments
from shapely import LineString, Point, Polygon, box

REF = "Local frames 0025-0.6, 0197-15.4, 0197-29.0; HDU 12,14,19"
BRIDGES = (
    "w512993518",
    "w512993522",
    "w836287729",
    "w836292651",
    "w836292653",
    "w836292657",
    "w836292659",
    "w836292661",
)


def profile():
    return json.loads(Path("data/metadata/registration.json").read_text())["forum"]["params"]


def annulus(b, x, y, r0, r1, z0, z1, wall, face, lo=0, hi=tau, segments=112):
    """An indexed annular solid. Real radial and horizontal faces, no billboards."""
    closed = abs(hi - lo - tau) < 1e-6
    start = len(b.v)
    for i in range(segments + int(not closed)):
        a = lo + (hi - lo) * i / segments
        for r, z in [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]:
            b.v.append((x + cos(a) * r, y + sin(a) * r, z))
    for i in range(segments):
        a = start + 4 * i
        c = start + 4 * ((i + 1) % segments if closed else i + 1)
        b.face([a, a + 1, c + 1, c][::-1], wall)
        b.face([a + 1, c + 1, c + 2, a + 2], wall)
        b.face([a + 2, c + 2, c + 3, a + 3], face)
        b.face([a, a + 3, c + 3, c], wall)
    if not closed:
        b.face([start + i for i in range(4)], wall)
        b.face([start + segments * 4 + i for i in range(3, -1, -1)], wall)


def towers(kit, cx, cy, r, h, z):
    """Retain the prior relief studies. Fit the piers and the ring to the same vertical scale."""
    begin = len(kit.info["objects"])
    stonework(kit, cx, cy)
    curved = kit.info.get("edition", 0) >= 22
    for offset in range(1 if curved else 2):
        idx = begin + offset
        v = kit.data["v" + str(idx)]
        v[:, :2] -= [cx, cy]
        if offset == 0:
            angles = np.arctan2(v[:, 1], v[:, 0])
            angle = np.round((angles + pi / 6) / (tau / 3)) * (tau / 3) - pi / 6
            # The three stays meet at the mast. Keep their central ends fixed.
            reach = np.minimum(1, np.linalg.norm(v[:, :2], axis=1) / 3.15)
            v[:, :2] += (r - 4.16) * np.column_stack([np.cos(angle) * reach, np.sin(angle) * reach])
        else:
            v[:, :2] *= r / 4.16
        v[:, :2] += [cx, cy]
        v[:, 2] = (v[:, 2] - 1.658) * ((h - z + 0.185) / (18.832 - 1.658)) + z - 0.185
        kit.info["objects"][idx][2].update(
            reference=REF, basis="Estimated from fitted cap and base. Incisions are approximate."
        )
    if curved:
        from turning import copper

        copper(kit, cx, cy, r, h, z)
    with kit.mesh(GROUP, "三省问天 · 柱顶折面与铜环底灯", reference=REF) as b:
        for k in range(3):
            a = k * tau / 3 - pi / 6
            x, y = cx + r * cos(a), cy + r * sin(a)
            b.box(x, y, h - 1.128, 2.015, 2.015, 0.425, "rosegranite", a)
            b.box(x, y, h - 0.725, 1.976, 1.976, 0.049, "reveal", a)
            annulus(b, x, y, 0.621, 0.759, h - 0.033, h + 0.021, "rosegranite", "reveal", segments=40)
            b.cyl(x, y, h + 0.018, 0.01, 0.618, "oxideink", 40)
        for i in range(36):
            if curved and abs(sin((i * tau / 36 + pi / 6) * 1.5)) < 0.386:
                continue
            a = i * tau / 36
            x, y = cx + (r - 0.091) * cos(a), cy + (r - 0.091) * sin(a)
            base = z - 0.185 + (15.644 - 1.658) * (h - z + 0.185) / (18.832 - 1.658)
            b.cyl(x, y, base - 0.044, 0.059, 0.144, "oxideink", 12)
            b.cyl(x, y, base - 0.051, 0.012, 0.101, "lamp", 12)
        b.cyl(cx, cy, z - 0.23, 0.95, 0.278, "bronzed", 32, 0.166)


def basin(kit, cx, cy, w, z):
    rng = Random(57143)
    with kit.mesh(GROUP, "三省问天 · 中央浅水与环石", reference=REF) as b:
        b.cyl(cx, cy, 0.094, z - 0.294, w + 0.03, "oxideink", 144)
        b.cyl(cx, cy, z - 0.213, 0.101, w + 0.012, "basinwater", 144)
        for i, (rr, top, width) in enumerate([(2.395, 0.433, 0.278), (1.253, 0.742, 0.274)]):
            annulus(b, cx, cy, rr - width, rr, z - 0.229, z + top, "bronzed", "plinth")
            annulus(
                b,
                cx,
                cy,
                rr - width - 0.014,
                rr + 0.014,
                z + top - 0.059,
                z + top + 0.01,
                "alloy",
                "alloy",
            )
            for j in range(24):
                a = j * tau / 24
                b.cyl(
                    cx + (rr - width / 2) * cos(a),
                    cy + (rr - width / 2) * sin(a),
                    z + top + 0.001,
                    0.026,
                    0.045,
                    "lamp",
                    10,
                )
        annulus(b, cx, cy, w - 0.106, w + 0.09, z - 0.178, z + 0.014, "oxideink", "alloy", segments=144)
        # Reeds rise from the basin rather than from the terrace passing around it.
        for i in range(182):
            d = rng.uniform(2.72, w - 0.19)
            a = rng.uniform(0, tau)
            if abs(sin((a + pi / 6) * 1.5)) < 0.461:
                continue
            x, y = cx + d * cos(a), cy + d * sin(a)
            for j in range(9):
                q = rng.uniform(0, tau)
                u, v = cos(q), sin(q)
                h = rng.uniform(0.19, 0.921)
                px, py = x + u * 0.075, y + v * 0.075
                stem = z - 0.173
                reach = rng.uniform(0.058, 0.216)
                b.poly(
                    [
                        (px - 0.025 * v, py + 0.025 * u, stem),
                        (px + 0.025 * v, py - 0.025 * u, stem),
                        (px + reach * u, py + reach * v, stem + h),
                    ],
                    rng.choice(["spring", "olive", "pine", "shade"]),
                )


def steps(kit, cx, cy, s, l, w, z):
    with kit.mesh(GROUP, "三省问天 · 八级弧形步道与平台", reference=REF) as b:
        annulus(b, cx, cy, w, l + 0.018, 0.087, z, "ash", "greycourse", segments=192)
        # Split narrow radial joints at a true stair nosing.
        for d in [w + 0.24, l - 0.427, l - 0.092]:
            annulus(b, cx, cy, d, d + 0.034, z - 0.014, z + 0.004, "ash", "ash", segments=168)
        for i in range(84):
            a = i * tau / 84
            b.beam(
                (cx + (w + 0.103) * cos(a), cy + (w + 0.103) * sin(a)),
                (cx + l * cos(a), cy + l * sin(a)),
                z - 0.021,
                0.014,
                0.024,
                "ash",
            )
        for i in range(8):
            rad = l + (s - l) * i / 8
            r1 = l + (s - l) * (i + 1) / 8
            top = z - i * (z - 0.125) / 8
            annulus(b, cx, cy, rad, r1, 0.086, top - 0.045, "ash", "ash", segments=204)
            annulus(
                b, cx, cy, rad, r1 + 0.021, top - 0.051, top, "greycourse", "greycourse", segments=204
            )
            annulus(
                b,
                cx,
                cy,
                r1 - 0.047,
                r1 + 0.023,
                top - 0.015,
                top + 0.004,
                "plinth",
                "plinth",
                segments=204,
            )
            for j in range(66):
                a = (j + 0.5 * (i % 2)) * tau / 66
                b.beam(
                    (cx + rad * cos(a), cy + rad * sin(a)),
                    (cx + (r1 - 0.047) * cos(a), cy + (r1 - 0.047) * sin(a)),
                    top - 0.01,
                    0.012,
                    0.0124,
                    "ash",
                )
        for i in range(6):
            a = i * tau / 6
            u, v = cos(a), sin(a)

            def at(d, t):
                return cx + d * u - t * v, cy + d * v + t * u

            centre = (s + l) * 0.5
            length = s - l + 0.163
            b.box(*at(centre, 0), 0.09, length, 2.491, z + 0.282, "ash", a)
            for j in range(4):
                b.box(
                    *at(centre, 0),
                    0.13 + (z + 0.193) * j / 4,
                    length + 0.028,
                    2.526,
                    (z + 0.168) / 4,
                    "greycourse",
                    a,
                )
            b.box(*at(centre, 0), z + 0.338, length + 0.21, 2.693, 0.133, "plinth", a)
            if kit.info.get("edition", 0) >= 22:
                for side in [-1, 1]:
                    b.box(*at(l - 0.043, side * 0.52), z + 0.496, 0.446, 0.572, 0.133, "castiron", a)
                    b.box(*at(l - 0.126, side * 0.52), z + 0.619, 0.275, 0.54, 0.037, "luminaire", a)
            b.box(*at(centre, 0), z + 0.469, length - 0.136, 2.358, 0.026, "soil", a)
            for j in range(3):
                for k in (-1, 1):
                    kit.instance(
                        BEDS,
                        ("Claret" if i % 3 == 2 else "Chartreuse"),
                        (*at(centre + (j - 1) * 1.371, k * 0.525), z + 0.465),
                        (1.013, 0.84, 0.959),
                        a,
                    )
            x, y = at(s + 0.626, 1.473)
            b.cyl(x, y, 0.113, 0.232, 0.432, "bronzed", 16, 0.453)
            b.cyl(x, y, 0.295, 0.565, 0.39, "bronzed", 16, 0.588)
            b.cyl(x, y, 0.798, 0.081, 0.613, "oldgold", 24)
            b.cyl(x, y, 0.877, 0.031, 0.576, "soil", 24)
            kit.instance(BEDS, "Sago palm", (x, y, 0.888), 1.08, a)
            for k in [-1, 1]:
                b.box(*at(s + 0.137, k * 0.41), 0.222, 0.145, 0.52, 0.156, "bronzed", a)
                b.box(*at(s + 0.197, k * 0.41), 0.298, 0.129, 0.403, 0.094, "lamp", a)


def paving(kit, g, cx, cy, stair, landing, water, platform):
    r = Random(9438)
    with kit.mesh(GROUP, "问鼎广场 · 暖色拼石和曲线卵石带", source="w649459025", reference=REF) as b:
        b.solid(g, 0.084, 0.131, "stone2", "plazaslab")
        for ring in rings(g.simplify(0.1)):
            for p, q in segments(ring.coords):
                b.beam(p, q, 0.105, 0.192, 0.057, "plinth")
        for i in range(-3, 4):
            for j in range(-3, 4):
                if max(abs(i), abs(j)) < 2:
                    continue
                x, y = cx + i * 5.216, cy + j * 5.216
                # Thin warm inlays delimit square panels across the island.
                for d in [
                    box(x - 2.633, y + 2.476, x + 2.633, y + 2.746),
                    box(x + 2.476, y - 2.61, x + 2.746, y + 2.61),
                ]:
                    patch = d.intersection(g).difference(Point(cx, cy).buffer(stair - 0.06))
                    b.plane(patch, 0.1341, "border")
        # Mosaic flowing down the southern flight. A second narrow strip continues on the far side.
        for sign in (-1, 1):

            def track(v):
                return cx + 0.543 * sin(v * 0.951) + 0.17 * sin(v * 1.377), cy + sign * v

            # The band changes height at the nosings, continuing over each riser.
            # Starting just inside the southern and northern edges keeps both ends on the stone.
            levels = [(water + 0.11, platform + 0.012)]
            for i in range(1, 9):
                d = landing + (stair - landing) * i / 8 + 0.023
                levels.append((d, platform + 0.012 - (i - 1) * (platform - 0.125) / 8))
                levels.append((d + 0.007, max(0.146, platform + 0.012 - i * (platform - 0.125) / 8)))
            levels.append((21.143 if sign > 0 else 21.293, 0.146))
            sequence = []
            for (a, h0), (b1, h1) in segments(levels):
                n = max(1, round((b1 - a) * 5.5))
                sequence.extend((a + j * (b1 - a) / n, h0 + j * (h1 - h0) / n) for j in range(n))
            sequence.append(levels[-1])
            for (f0, h0), (f1, h1) in segments(sequence):
                w0 = 0.19 + 0.061 * (f0 - water)
                w1 = 0.19 + 0.061 * (f1 - water)
                x0, y0 = track(f0)
                x1, y1 = track(f1)

                for a in (-1, 1):
                    b.rod(
                        (x0 + w0 * a, y0, h0 + 0.006),
                        (x1 + w1 * a, y1, h1 + 0.006),
                        0.057,
                        "bronzed",
                        6,
                    )
                b.poly(
                    [(x0 - w0, y0, h0), (x0 + w0, y0, h0), (x1 + w1, y1, h1), (x1 - w1, y1, h1)][
                        ::sign
                    ],
                    "riverbed",
                )
                if abs(h1 - h0) > 0.1:
                    continue
                for k in range(round(6 * w0)):
                    xmu = r.uniform(-0.9, 0.9)
                    b.cyl(
                        (x0 + x1) * 0.5 + w0 * xmu,
                        (y0 + y1) * 0.5,
                        (h0 + h1) * 0.5 - 0.014,
                        0.038,
                        r.uniform(0.031, 0.066),
                        r.choice(["oxide", "bronzed", "steps", "pewter"]),
                        7,
                        0.022,
                    )
    with kit.mesh(GROUP, "问鼎广场 · 矮池和花钵", reference=REF) as b:
        for x in (-13.68, 18.27):
            for y in (298.814, 341.034):
                for dx, dy in [
                    (0, 0),
                    (0, 3.62 if y < 320 else -3.62),
                    (4.36 if x > 0 else -4.36, 4.53 if y < 320 else -4.53),
                ]:
                    a, m = x + dx, y + dy
                    b.box(a, m, 0.103, 1.166, 1.166, 0.18, "greycourse")
                    b.box(a, m, 0.283, 1.026, 1.026, 0.279, "greycourse")
                    b.box(a, m, 0.556, 1.148, 1.148, 0.079, "plinth")
                    b.box(a, m, 0.631, 1.046, 1.046, 0.017, "soil")
                    kit.instance(BEDS, "Azalea", (a, m, 0.647), (0.6, 0.6, 0.374), r.uniform(0, tau))
                dx = 1 if x < 0 else -1
                dy = 1 if y < 320 else -1
                a, m = x + 1.84 * dx, y + 1.76 * dy
                b.cyl(a, m, 0.127, 0.433, 0.397, "bronzed", 16, 0.488)
                kit.instance(BEDS, "Box", (a, m, 0.492), (0.92, 0.94, 0.593), r.uniform(0, tau))


def causeways(kit, items):
    from shapely import get_parts

    local = {f.uid: f.g for f in items if f.uid in BRIDGES or f.uid == "r11495343"}
    pond = local["r11495343"]
    assert len(local) == 9 and len(pond.interiors) == 1
    island = Polygon(pond.interiors[0])
    with kit.mesh(
        GROUP,
        "问鼎广场 · 八座短桥与矮柱",
        source="r11495343",
        basis="OSM centre lines, deck and edge fittings inferred from local clips",
    ) as b:
        for key in BRIDGES:
            g = local[key]
            # Extend the surveyed line to the bank if the tagged node is inset.
            line = LineString([g.interpolate(-0.001), g.interpolate(0.001)])
            a, c = line.coords
            angle = atan2(c[1] - a[1], c[0] - a[0])
            u, v = cos(angle), sin(angle)
            span = LineString([(a[0] - 1.1 * u, a[1] - 1.1 * v), (c[0] + 1.1 * u, c[1] + 1.1 * v)])
            water = max(get_parts(span.intersection(pond)), key=lambda q: q.length)
            start, end = water.coords[0], water.coords[-1]
            mid = (np.array(start) + end) * 0.5
            length = water.length
            b.box(*mid, -0.141, length + 0.773, 4.622, 0.266, "greycourse", angle)
            for side in (-1, 1):
                x, y = mid[0] - 2.206 * v * side, mid[1] + 2.206 * u * side
                b.box(x, y, 0.103, length + 0.704, 0.212, 0.037, "plinth", angle)
                for j in range(5):
                    t = (j / 4 - 0.5) * (length - 0.343)
                    b.box(x + t * u, y + t * v, 0.134, 0.256, 0.274, 0.229, "plinth", angle)
                    b.box(x + t * u, y + t * v, 0.356, 0.292, 0.306, 0.067, "alloy", angle)
                    if j % 2 == 0:
                        b.box(x + t * u, y + t * v, 0.423, 0.216, 0.227, 0.032, "lamp", angle)
                for m in range(8):
                    t = (m / 7 - 0.5) * (length - 0.432)
                    b.cyl(
                        x + t * u - 1.07 * v * side,
                        y + t * v + 1.07 * u * side,
                        -0.419,
                        0.214,
                        0.079,
                        "bronzed",
                        10,
                    )
        # Low clipped planting between causeways, outside the pedestrian passages.
        for i in range(4):
            a = i * pi / 2
            u, v = cos(a), sin(a)
            x, y = 2.46 + u * 30.024, 319.88 + v * 30.024
            b.box(x, y, -0.501, 1.357, 9.565, 0.715, "stone2", a)
            b.box(x, y, 0.21, 1.296, 9.455, 0.125, "soil", a)
            for j in range(8):
                d = (j - 3.5) * 1.174
                kit.instance(BEDS, "Chartreuse", (x - v * d, y + u * d, 0.27), (1.04, 0.998, 1.072), a)
        for i in (-1, 1):
            for j in (-1, 1):
                x, y = 2.475 + i * 27.179, 319.88 + j * 27.167
                b.box(x, y, -0.452, 4.997, 4.976, 0.723, "greycourse")
                b.box(x, y, 0.263, 4.839, 4.824, 0.072, "soil")
                for u in (-1.734, -0.576, 0.576, 1.734):
                    for v in (-1.733, -0.576, 0.576, 1.733):
                        kit.instance(
                            BEDS, "Chartreuse", (x + u, y + v, 0.304), (0.933, 0.928, 0.673), 0
                        )
    return island


def build(kit, items):
    p = profile()
    cx, cy, r, h, s, l, w, z = [
        p[k] for k in "centre_x centre_y pier_radius top stair_r landing_r pool_r platform".split()
    ]
    island = causeways(kit, items)
    paving(kit, island, cx, cy, s, l, w, z)
    steps(kit, cx, cy, s, l, w, z)
    basin(kit, cx, cy, w, z)
    towers(kit, cx, cy, r, h, z)
    if kit.info.get("edition", 0) >= 22:
        from turning import channels

        channels(kit)
    kit.info["forum"] = p


def stations(items):
    data = {}
    for f in items:
        if f.uid not in BRIDGES:
            continue
        line = f.g
        coords = np.array([line.coords[0], line.coords[-1]])
        direction = (coords[1] - coords[0]) / line.length
        sideways = np.array([-direction[1], direction[0]])
        rows = []
        for offset in (-1.52, 0, 1.52):
            for d in np.linspace(0, line.length, 68):
                rows.append((*map(float, coords[0] + d * direction + offset * sideways), 0.125))
        data[f.uid] = rows
    assert len(data) == 8
    p = profile()
    cx, cy, s, l, z = [p[k] for k in "centre_x centre_y stair_r landing_r platform".split()]
    for i in range(6):
        a = (i + 0.365) * tau / 6
        rows = []
        for d in np.linspace(7.2, s + 0.452, 143):
            step = max(0, min(8, int((d - l) * 8 / (s - l))))
            rows.append((cx + d * cos(a), cy + d * sin(a), z - step * (z - 0.125) / 8))
        data["arc" + str(i + 1)] = rows
    return data


if __name__ == "__main__":
    from site_data import read

    # No third-party Python types cross the Blender boundary.
    np.savez(
        "scratch/crossings.npz",
        **{key: np.asarray(a, dtype="float64") for key, a in stations(read(False)).items()},
    )
