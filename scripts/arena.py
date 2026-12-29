"""Revolved hall, entrance stair and roof. Local X points to the eastern OSM stair."""

import json
from contextlib import contextmanager
from math import cos, pi, sin, tau
from pathlib import Path

from arena_fit import place, polar

land = "22 · 体育馆 | Arena"


def parameters():
    return json.loads(Path("data/metadata/registration.json").read_text())["arena"]


def blade(b, r0, r1, z0, z1, w0, w1, d0, d1, theta, m):
    """Tapering planar fin aligned with a radial plane."""

    def corners(r, z, w, d):
        dx, dy = cos(theta), sin(theta)
        for dr, offset in ((-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2)):
            yield ((r + dr) * dx - offset * dy, (r + dr) * dy + offset * dx, z)

    k = len(b.v)
    b.v.extend(corners(r0, z0, w0, d0))
    b.v.extend(corners(r1, z1, w1, d1))
    b.face([k + 3, k + 2, k + 1, k], m)
    b.face([k + 4, k + 5, k + 6, k + 7], m)
    for j in range(4):
        q = (j + 1) % 4
        b.face((k + j, k + q, k + q + 4, k + j + 4), m)


def sign(kit, datum, text, z, r, sz, spread, m="gold"):
    for i, glyph in enumerate(text):
        angle = (i - (len(text) - 1) / 2) * spread / r
        pos = place(polar(r, angle, z), datum)
        orientation = datum[2] + pi / 2 + angle
        if kit.info.get("edition", 0) >= 14 and text == "杭州电子科技大学":
            from inscriptions import title

            title(kit, land, "体育馆", i, pos, 1.226, orientation)
        else:
            kit.text(land, glyph, pos, sz, m, orientation)


def build(kit, f, t):
    specs = parameters()
    D = specs["datum"]
    p = specs["params"]
    R = p["R"]
    rc = p["rc"]
    eaves = p["canopy"]
    fascia = p["fascia"]
    skirt = p["soffit"]
    deck = p["deck"]
    head, belt = p["head"], p["belt"]
    assert abs(D[0] - f.xy[0]) + abs(D[1] - f.xy[1]) < 1e-4

    @contextmanager
    def local(part_name, angle=0, **props):
        if not props:
            props = dict(reference="arena26 + HDU 07, OSM. Height and spacing inferred.")
        with kit.mesh(land, "体育馆 · " + part_name, **props) as b:
            yield b
            datum = [D[0], D[1], D[2] + angle]
            b.v[:] = [place(v, datum) for v in b.v]

    with local("弧形入口和地层", **t) as b:
        # Continuous ground-level plinth and inset lobby.
        b.cyl(0, 0, -0.18, deck - 0.29, rc - 0.35, "plinth", 160, rc - 0.89)
        b.cyl(0, 0, deck - 0.47, 0.464, 50.42, "alloy", 160)
        b.cyl(0, 0, deck - 0.006, 0.025, 50.31, "steps", 160)
        b.cyl(0, 0, deck, head - deck, rc - 1.37, "glass2", 160, rc - 1.05)
        for i in range(160):
            a = tau * i / 160
            if min(i, 160 - i) > 10 and abs(i - 40) > 8:
                # Exposed columns and glass at ground level.
                b.rod(polar(rc - 0.33, a, 0.34), polar(rc - 0.87, a, deck - 0.51), 0.16, "soffit", 6)
                b.rod(
                    polar(46.92, a, 0.13),
                    polar(47.15, a, deck - 0.43),
                    0.39 if i % 4 == 0 else 0.065,
                    "alloy",
                    10,
                )
                if i % 4 in (0, 1):
                    b.box(*polar(rc - 0.4, a, 0.25), 0.22, 1.66, 3.15, "glass", a)
                    b.box(*polar(rc - 0.29, a, 3.36), 0.51, 1.69, 0.108, "zinc", a)
            if min(i, 160 - i) not in (0, 1):
                b.rod(polar(rc - 1.28, a, deck), polar(rc - 0.96, a, head), 0.057, "silver", 6)
            if i % 8 == 0 and i not in [0, 8, 32, 40, 48, 152]:
                b.cyl(*polar(49.5, a, -0.04), deck - 0.33, 0.513, "concrete", 14)
        for j in range(4):
            # Place four radial entrances as an estimate outside the documented east face.
            a = j * pi / 2

            def wp(x, y, z):
                return (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z)

            for side in [-1, 1]:
                col = wp(rc - 0.35, side * 4.44, deck)
                b.cyl(*col, head - deck, 0.598, "alloy", 24)
                b.cyl(*col, 0.17, 0.62, "zinc", 24)
                b.box(*wp(rc - 0.26, side * 2.43, deck), 0.62, 0.24, 2.73, "silver", a)
                b.box(*wp(rc - 0.07, side * 3.68, deck + 0.82), 0.31, 0.276, 0.22, "blue", a)
                for k in range(4):
                    b.box(
                        *wp(rc - 0.82, side * (3.01 + k * 1.98), deck + 0.797),
                        0.145,
                        1.99,
                        0.098,
                        "jade",
                        a,
                    )
            b.box(*wp(rc - 0.3, 0, deck + 2.62), 0.63, 5.1, 0.27, "alloy", a)
            for i in range(-2, 3):
                b.box(*wp(rc - 0.66, 1.171 * i, deck), 0.091, 0.082, 2.73, "silver", a)
            for i in [-1.5, -0.5, 0.5, 1.5]:
                b.box(*wp(rc - 0.73, 1.171 * i, deck), 0.094, 1.145, 2.61, "shutter", a)
                b.box(*wp(rc - 0.627, 1.171 * i, deck + 0.917), 0.04, 1.11, 0.104, "blue", a)
                b.box(*wp(rc - 0.556, 1.171 * i + 0.41, deck + 0.736), 0.046, 0.041, 0.88, "silver", a)
        # Transparent gallery behind the handrail. Leave both stair openings.
        for j in range(224):
            a = tau * (j + 0.5) / 224
            if min(j + 0.5, 223.5 - j) < 9 or abs(j + 0.5 - 56) < 6:
                continue
            b.cyl(*polar(50.3, a, deck), 1.09, 0.033, "zinc", 8)
            b.rod(
                polar(50.3, a, deck + 1.09), polar(50.3, a + tau / 224, deck + 1.09), 0.043, "silver", 7
            )
            for h in [0.2, 0.56, 0.83]:
                b.rod(
                    polar(50.3, a, deck + h), polar(50.3, a + tau / 224, deck + h), 0.017, "silver", 5
                )

    with local("挑檐、铝板与白色支柱") as b:
        b.cyl(0, 0, head, belt - head, rc - 0.13, "alloy", 192, rc)
        b.cyl(0, 0, belt, skirt - belt, rc, "aluminium", 192, rc + 0.22)
        b.cyl(0, 0, skirt, eaves - fascia - skirt, rc + 0.32, "soffit", 192, R - 0.37)
        b.cyl(0, 0, eaves - fascia, fascia, R - 0.14, "aluminium", 192, R)
        # Disc-like ring in three parts and a dark slot near the cornice.
        for rr, z, w, h, m in [
            (rc - 0.12, head, 0.11, 0.068, "zinc"),
            (rc, belt - 0.057, 0.12, 0.098, "steel"),
            (rc + 0.24, skirt - 0.084, 0.1, 0.091, "steel"),
            (R - 0.18, eaves - fascia - 0.042, 0.19, 0.146, "silver"),
            (R - 0.03, eaves - 0.947, 0.19, 0.158, "zinc"),
            (R, eaves - 0.135, 0.25, 0.191, "silver"),
        ]:
            b.ring(0, 0, z, rr, w, h, m, 192)
        for j in range(192):
            a = tau * j / 192
            b.rod(polar(R - 0.14, a, eaves - fascia), polar(R, a, eaves), 0.015, "zinc", 5)
            b.rod(
                polar(rc + 0.31, a, skirt - 0.028),
                polar(R - 0.34, a, eaves - fascia - 0.016),
                0.014,
                "zinc",
                5,
            )
            b.rod(polar(rc, a, belt), polar(rc + 0.229, a, skirt), 0.014, "zinc", 4)
            if j % 6 == 0:
                r = (rc + R) / 2
                z = (skirt + eaves - fascia) / 2 - 0.107
                b.cyl(*polar(r, a, z), 0.16, 0.273, "zinc", 16)
                b.cyl(*polar(r, a, z - 0.034), 0.06, 0.155, "lamp", 16)
            if j % 18 == 1:
                for k in range(7):
                    da = a + k * 0.0034
                    b.rod(
                        polar(rc + 1.68, da, skirt + 0.405),
                        polar(rc + 3.22, da, skirt + 0.973),
                        0.03,
                        "zinc",
                        4,
                    )
        for j in range(4):
            for a in (p["c1"], -p["c1"], p["c2"], -p["c2"]):
                a += j * pi / 2
                blade(b, rc + 1.01, rc + 1.05, deck - 0.24, head, 0.91, 0.78, 1.46, 1.15, a, "cream")
                blade(b, rc + 1.05, rc + 1.44, head, skirt + 0.88, 0.78, 0.76, 1.15, 1.38, a, "cream")
                b.box(*polar(rc + 1.75, a, deck + 1.49), 0.045, 0.55, 0.24, "blue", a)
        b.box(rc - 0.017, 0, (belt + head) / 2 - 0.214, 0.09, 2.51, 0.43, "blue")
    sign(kit, D, "杭州电子科技大学", skirt * 0.66 + belt * 0.34, rc + 0.265, 1.174, 1.57)
    sign(kit, D, "体育馆", belt + 0.98, rc + 0.177, 1.113, 1.88)
    sign(kit, D, "东区门", head + 0.388, rc + 0.148, 0.362, 0.49, "white")

    with local("轻钢顶板、采光锥与索塔") as b:
        b.cyl(0, 0, eaves, eaves * 0.121, R - 0.17, "alloy", 192, 20.05)
        high = eaves * 1.121
        b.cyl(0, 0, high, 0.127, 20.12, "roof", 144)
        b.ring(0, 0, high - 0.022, 20.16, 0.3, 0.37, "silver", 144)
        for k in range(144):
            a = k * tau / 144
            b.rod(polar(20.1, a, high + 0.03), polar(R - 0.14, a, eaves + 0.03), 0.042, "silver", 5)
        for j in range(8):
            a = j * pi / 4
            blade(b, 40.3, 40.3, eaves + 0.175, p["apex"], 9.04, 0.042, 8.78, 0.037, a, "alloy")
            for zoff in (1.7, 3.1):
                w = 9.05 * (1 - (zoff - 0.175) / (p["apex"] - eaves - 0.175))
                b.box(*polar(40.3, a, eaves + zoff), w, w + 0.03, 0.097, "steel", a)
            for sign_ in [-1, 1]:
                b.rod(
                    polar(40.3 + sign_ * 4.49, a, eaves + 0.19),
                    polar(40.3, a, p["apex"]),
                    0.072,
                    "silver",
                )
        for j in range(4):
            for side in [-1, 1]:
                # Match the inner pair in both historical photographs. The farther
                # uprights follow by quarter-turn symmetry and remain an estimate.
                for off in [p["a1"], (p["a2"] + pi / 2 - p["a3"]) / 2]:
                    a = j * pi / 2 + side * off
                    base = p["radius_spire"] - 4.3
                    tip = p["radius_spire"]
                    z0 = eaves - 0.49
                    z1 = p["zspire"]
                    blade(b, base, tip, z0, z1, 1.94, 0.374, 2.26, 0.612, a, "cream")
                    for k in range(1, 6):
                        d = k / 6
                        u = base * (1 - d) + tip * d
                        v = z0 * (1 - d) + z1 * d
                        b.box(*polar(u, a, v), 2.31 - 1.61 * d, 1.982 - 1.56 * d, 0.043, "silver", a)
                    b.cyl(*polar(tip, a, z1), 0.17, 0.083, "zinc", 8)
                    for k in [1, 2]:
                        cable = polar(tip - k * 0.58, a, z1 - k * 1.37)
                        anchor = polar(39.21, a - side * (0.146 * k), eaves + 1.0)
                        b.rod(cable, anchor, 0.047, "steel", 7)
                        b.cyl(*anchor, 1.11, 0.11, "zinc", 7)

    for north in [False, True]:
        angle = pi / 2 + 0.0207 if north else 0
        with local("北阶梯（位置参照路网，形式推断）" if north else "东门大阶梯与扶手", angle) as b:
            stair(b, p, north)
    with local("东区门北侧 · 玻璃井", reference="arena26 · upper and rear structure inferred") as b:
        lift(b, deck)
        if kit.info.get("edition", 0) >= 14:
            b.v[:] = [(x, 20.51 + (y - 20.51) * 0.866, z) for x, y, z in b.v]
    # East approach has a single tree near the southern parapet in arena26.
    xy = place((58.0, -19.92, 0.0), D)
    kit.instance(
        "52 · 树阵 | Trees", "Tree 1", xy, (1.12, 1.12, 1.46), 0.44, basis="arena26, approximate"
    )


def stair(b, p, north=False):
    z0 = 0.099
    z1 = p["deck"] + 0.02
    base = 64.63 if north else p["base"]
    run = 14.66 if north else p["run"]
    top = base - run
    bottom_w, top_w = (7.2, 6.74) if north else (p["wbottom"], p["wtop"])
    n = 36
    # The 2012 image has two intervening landings. Width and step count are estimates.
    flat = 1.08 if north else 0.93
    step = (run - 2 * flat) / n
    dz = (z1 - z0) / n

    def wd(d):
        return bottom_w + (top_w - bottom_w) * (d / run)

    b.box((top + 44) / 2, 0, 0.012, top - 44 + 0.04, top_w * 2 + 0.36, z1 - 0.064, "plinth")
    b.box((top + 44) / 2, 0, z1 - 0.052, top - 44 + 0.05, 2 * top_w + 0.452, 0.052, "steps")
    for side in [-1, 1]:
        b.box((top + 46.7) / 2, side * (top_w + 0.196), z1 - 0.02, top - 46.6, 0.42, 0.363, "cream")
        b.rod(
            (top, side * (top_w + 0.196), z1 + 1.25),
            (46.63, side * (top_w + 0.196), z1 + 1.25),
            0.045,
            "silver",
        )
        for j in range(6):
            b.cyl(
                top - (top - 46.65) * j / 5, side * (top_w + 0.196), z1 + 0.31, 0.94, 0.036, "silver", 8
            )
    d = 0.0
    stairlines = [[], [], [], []]
    for j in range(n):
        w = wd(d)
        x = base - d
        z = z0 + (j + 1) * dz
        length = step + (flat if j in (14, 26) else 0.0)
        b.box(x - length / 2, 0, -0.043, length + 0.005, 2 * w, z + 0.01, "riser")
        b.box(x - length / 2 + 0.008, 0, z - 0.033, length + 0.018, 2 * w + 0.028, 0.033, "steps")
        b.box(x - 0.015, 0, z - 0.008, 0.025, 2 * w + 0.03, 0.011, "oxide")
        # Distinct individual nosings retain contrast at grazing angles.
        b.box(x + 0.013, 0, z - 0.061, 0.011, 2 * w, 0.022, "oxide")
        if b.kit.info.get("edition", 0) >= 14:
            # Solid sloping cheeks to grade. Form a level coping across each intermediate landing.
            for side in (-1, 1):

                def cheek(u, v, lo, hi):
                    for thick, h0, h1, base, mat in [
                        (0.433, lo + 0.281, hi + 0.281, 0.01, "plinth"),
                        (0.477, lo + 0.352, hi + 0.352, None, "cream"),
                    ]:
                        # Section runs towards -X. Local Y points left of each stair.
                        b.box((u + v) * 0.5, 0, 0.01, abs(u - v), thick, 1, mat)
                        for n in range(len(b.v) - 8, len(b.v)):
                            X, Y, Z = b.v[n]
                            high = h0 if abs(X - u) < 1e-4 else h1
                            b.v[n] = (
                                X,
                                Y + side * (wd(base_x - X) + 0.212),
                                high if Z > 0.5 else (base if base else high - 0.071),
                            )

                base_x = base
                limit = z if j == n - 1 else z + dz
                cheek(x, x - step, z, limit)
                if length > step + 0.01:
                    cheek(x - step, x - length, limit, limit)
        for k in [-0.12, 0.12] if b.kit.info.get("edition", 0) < 14 else []:
            for side in [-1, 1]:
                b.box(
                    x - length / 2,
                    side * (w + k + 0.174),
                    z - 0.164,
                    length + 0.051,
                    0.273,
                    0.558,
                    "cream",
                )
        for i in range(-int(w / 1.69), int(w / 1.69) + 1):
            b.box(x + 0.007, 1.69 * i + 0.27 * (j % 2), z - dz, 0.008, 0.009, dz - 0.035, "grout")
        if j % 3 == 0 or j in [14, 15, 26, 27, 35]:
            for s in [-1, 1]:
                for boundary in [True, False]:
                    if north and not boundary:
                        continue
                    y = s * (w + 0.17 if boundary else 0.58 * w)
                    h = z + (0.34 if boundary else 0.0)
                    b.cyl(x - 0.094, y, h, 0.97, 0.031, "silver", 8)
                    b.cyl(x - 0.094, y, h, 0.071, 0.082, "steel", 10)
                    points = stairlines[(s + 1) + int(boundary)]
                    points.append((x - 0.094, y, h + 0.97))
                    if j in (14, 26):
                        y1 = s * (wd(d + length) + 0.17 if boundary else 0.58 * wd(d + length))
                        b.cyl(x - length + 0.052, y1, h, 0.971, 0.031, "silver", 8)
                        points.append((x - length + 0.052, y1, h + 0.97))
        d += length
    assert abs(d - run) < 1e-6
    for points in stairlines:
        for h, r in [(0, 0.044), (0.28, 0.026), (0.59, 0.024)]:
            b.wire([(x, y, z - h) for x, y, z in points], r, "silver", 8)


def lift(b, deck):
    # Rounded twin curtain walls with recessed varying panels, flat back and a covered landing.
    x = 53.95
    y = 20.51
    width = 5.19
    b.box(x - 0.24, y, 0.016, 4.33, width, 9.969, "shutter")
    for i in [-1, 1]:
        cy = y + i * width * 0.247
        b.cyl(x + 1.69, cy, 0.136, 9.78, 1.28, "clearview", 32)
        b.cyl(x + 1.69, cy, 9.88, 0.196, 1.36, "silver", 32)
        for k in range(9):
            a = k * pi / 8 - pi / 2
            b.cyl(
                x + 1.69 + 1.287 * cos(a),
                cy + 1.288 * sin(a),
                0.1,
                9.84,
                0.029 if b.kit.info.get("edition", 0) >= 14 else 0.046,
                "zinc" if b.kit.info.get("edition", 0) >= 14 else "alloy",
                9,
            )
        for z in [0.23, 1.46, 2.87, 4.84, 6.32, 7.94, 9.85]:
            b.ring(x + 1.69, cy, z, 1.293, 0.045, 0.068, "silver", 28)
        for j in range(3):
            for k in range(7):
                b.box(
                    x - 1.73 + j * 1.473,
                    y + i * width * 0.508,
                    0.115 + k * 1.4,
                    1.451,
                    0.099,
                    1.376,
                    "greyglass" if k % 2 else "clearview",
                )
            b.box(x - 2.439 + j * 1.473, y + i * width * 0.523, 0.108, 0.089, 0.136, 9.936, "silver")
        for z in [0.12, 4.874, 9.886]:
            b.box(x - 0.235, y + i * width * 0.516, z, 4.49, 0.167, 0.124, "silver")
    b.box(x - 0.26, y, 9.926, 4.47, width + 0.23, 0.13, "silver")
    # Enclosed bridge lands on the outer gallery rather than hanging unsupported.
    b.box(47.6, y, 0.014, 8.11, 3.48, deck - 0.146, "plinth")
    b.box(47.6, y, deck - 0.132, 8.17, 3.6, 0.147, "cream")
    for sign in [-1, 1]:
        b.box(47.6, y + 1.65 * sign, deck, 8.23, 0.17, 1.14, "daylight")
        b.box(47.6, y + 1.65 * sign, deck + 1.14, 8.23, 0.195, 0.08, "silver")
        for j in range(6):
            b.cyl(43.7 + j * 1.6, y + sign * 1.65, deck, 1.2, 0.049, "silver", 8)
