"""East group. The different south stair tower, north lecture wing, bridged drive
and chamfered annexe follow the small local extents, not a fitted facade image."""

from random import Random

import east_plan as P
from academic_bays import jacket
from academic_parts import FRAME, WHITE, chiller, gutter, window
from east_stairs import halls, open_gallery
from letterpress import profile
from mesh import segments
from placards import raised
from shapely import Point
from shapely.geometry.polygon import orient
from xinbo_sign import BLUE, IVORY

RED = "redBlocks"
DARK = "railgrey"
H = P.H


def roundel(s, n, x, z):
    for r, d0, d1, m in [
        (0.723, -0.066, 0.095, "alloy"),
        (0.718, 0.094, 0.116, BLUE),
        (0.68, 0.116, 0.143, IVORY),
    ]:
        s.b.rod((*s.point(x, d0), z), (*s.point(x, d1), z), r, m, 72)
    for k, c in enumerate(next(label for label, number in P.NAMES.values() if number == n)):
        raised(s.b, s, x + 0.373 * (k - 1), 0.142, z + 0.128, profile(c), 0.312, 0.281, BLUE, 0.006)
    for i, c in enumerate(str(n)):
        raised(
            s.b,
            s,
            x + 0.185 * (i - (len(str(n)) - 1) * 0.5),
            0.142,
            z - 0.236,
            profile(c),
            0.157 if c == "1" else 0.17,
            0.244,
            BLUE,
            0.005,
        )


def window_wall(s, r, n, levels, offset=0):
    """White trimmed dark sashes with recessed seats below the top course."""
    w = s.length
    if w < 2.314:
        return
    count = max(1, round(w / 5.867))
    pitch = (w - 0.952) / count
    span = min(4.833, pitch - 0.932)
    if span < 0.881:
        return
    depth = 0.246 if n in (9, 10) else 0.298
    for j, (z, h) in enumerate(segments(levels)):
        if w > 7.58 and (j == len(levels) - 2 or j in (0, 4)):
            s.box(w * 0.5, 0.038, z - 0.133, w - 0.079, 0.237, 0.153, WHITE)
            s.box(w * 0.5, 0.086, h - 0.417, w - 0.075, 0.125, 0.09, "porcelain")
        for k in range(count):
            u = 0.476 + pitch * (k + 0.5)
            door = j == 0 and w > 18 and k == count // 2 and not offset
            if door:
                window(s, u, z, span, 3.331, 4, r, out=0.214, door=True, frame="steel")
                s.box(u, 0.688, z + 3.408, span + 0.587, 1.546, 0.186, BEAM)
                s.box(u, 0.753, z + 3.584, span + 0.642, 1.65, 0.041, "alloy")
                continue
            bottom = z + (0.944 if n in (9, 10) else 1.094)
            ht = h - bottom - (0.821 if n > 0 else 0.974)
            grey = r.choice(
                ("slatesash", "greyglass", "slatesash", "slatesash", "glass2", "draped", "lit")
            )
            window(
                s,
                u,
                bottom,
                span - 0.21,
                ht,
                max(2, round(span / 0.897)),
                r,
                out=0.085,
                depth=depth,
                profile=0.081,
                head=0.583,
                frame=DARK,
                glass=grey,
            )
            if j == len(levels) - 2 or n <= 0 or k in (0, count - 1):
                for dx in (-1, 1):
                    s.box(
                        u + dx * (span / 2 + 0.023),
                        0.099,
                        bottom - 0.112,
                        0.215,
                        0.389,
                        ht + 0.267,
                        WHITE,
                    )
                for rise in (-0.106, ht + 0.031):
                    s.box(u, 0.096, bottom + rise, span + 0.244, 0.378, 0.125, WHITE)
            if j and k and k % 3 == 0 and n != 0 and (j + k) % 4 == 0:
                chiller(s, u + span * 0.556, bottom - 0.766, k, out=0.294, scale=0.863)
    if count >= 3:
        for k in range(1, count, 3):
            gutter(s, 0.475 + k * pitch, levels[-1] + 0.341, bottom=levels[0] + 0.15, depth=0.255)


BEAM = "greycourse"


def narrow(s, r, n, levels):
    """West gables carry a round sign flanked by horizontal vents."""
    mid = s.length / 2
    top = levels[-1]
    for j, (z, h) in enumerate(segments(levels)):
        if j != 4:
            width = min(2.45, s.length * 0.464)
            window(s, mid, h - 1.681, width, 0.577, 3, r, frame="railgrey", head=0, glass="slatesash")
        if j in (3, 5) and not (n == 12 and j == 5 and s.b.kit.info["edition"] >= 62):
            window(
                s,
                mid,
                h - 2.984,
                min(2.45, s.length * 0.464),
                0.517,
                3,
                r,
                frame="railgrey",
                head=0,
                glass="slatesash",
            )
    roundel(s, n, mid, 22.934 if n == 12 else 20.625)
    for d in (0.128, top - 0.242, top - 1.141):
        s.box(mid, 0.018, d, s.length + 0.021, 0.161, 0.091, WHITE)


def face(b, p, q, n, levels, r, revision):
    s = b.frame(p, q)
    a, c = s.point(s.length * 0.5, 0)
    # Shared/masonry ends and the stair exits must not receive an
    # automatic band of windows over the real door.
    if n == 12 and 346.5 < c < 350 and a < 221:
        if q[0] - p[0] > 33:
            s.box(188.367 - p[0], 0.044, 0.132, 9.926, 0.117, H - 0.168, RED)
        return
    if n == 12 and a < 184.4 and s.length > 15:
        if revision >= 62:

            def on_wall(y):
                return (p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]), y)

            narrow(b.frame(on_wall(355.648), on_wall(348.762)), r, n, levels)
        else:
            narrow(b.frame((p[0], 355.648), (q[0], 348.762)), r, n, levels)
        return
    if n == 10 and a < 181.812 and s.length > 7:
        narrow(s, r, n, levels)
        return
    if n == 9 and 313 < a < 315 and 296 < c < 307:
        return
    if n in (11, 9) and a > 404 and s.length > 8:
        narrow(s, r, n, levels)
        return
    if n == 0 and 364 < c < 366.4 and a > 274 and a < 313:
        for start, end in [(277.713, 282.188), (289.751, 293.75), (305.644, 310.445)]:
            t = b.frame((start, 365.79 - 0.01 * (start - 250)), (end, 365.79 - 0.01 * (end - 250)))
            window_wall(t, r, n, levels)
        return
    if n == 0 and 378 < c < 381:
        for x, u in [(324.615, 305.381), (293.818, 250.887)]:
            t = b.frame((x, 379.75 - 0.009 * (x - 250)), (u, 379.75 - 0.009 * (u - 250)))
            window_wall(t, r, n, levels)
        return
    if n == 0 and (c < 351 or abs(a - 324.31) < 0.409 or a < 251.1):
        return
    if n == 10 and abs(c - 286.1) < 0.15 and a > 275:
        return
    if n == 12 and 222.1 < a < 223.2 and 337.7 < c < 349.3:
        return
    if n == 11 and (c >= 363.6 and a < 389 or a <= 324.6 and c >= 348.6):
        if c >= 363.6 and a < 389:
            window_wall(s, r, n, levels[4:], offset=4)
        return
    if n == -1 and c < 365:
        return
    if n == 12 and c > 364.4 and a > 250:
        return
    window_wall(s, r, n, levels)


def passage(b, g, r):
    # Full-thickness bridge, plus a mezzanine on either side of the
    # north-south service road. Full clearance to the two door aprons.
    lower = g.difference(P.GATE)
    b.solid(lower, -0.17, P.SKY + 0.024, RED)
    b.solid(g, P.SKY, P.SKY + 0.379, "soffit")
    b.solid(g, P.SKY + 0.371, H, RED, "roofFelt")
    for x, u in [(P.GATE.bounds[0], 1), (P.GATE.bounds[2], -1)]:
        p, q = (x, 365.713), (x, 379.196)
        s = b.frame(p, q) if u > 0 else b.frame(q, p)
        s.box(s.length / 2, 0.027, -0.081, s.length, 0.209, 0.945, "plinth")
        s.box(s.length / 2, 0.083, 4.587, s.length, 0.33, 0.583, BEAM)
        for i in range(3):
            z = 0.12 if i == 1 else 1.387
            window(s, 2.225 + i * 4.492, z, 3.47, 3.758 - z, 4, r, door=i == 1, frame="railgrey")
        for y in (366.083, 370.36, 374.949, 378.739):
            b.box(x + u * 0.244, y, 0, 0.518, 0.546, P.SKY, BEAM)
    if b.kit.info["edition"] >= 70:
        from east_life import overhead
        overhead(b)
    else:
        for y in [366.864, 370.52, 374.231, 377.839]:
            b.box(299.58, y, P.SKY - 0.281, 11.696, 0.42, 0.291, "greycourse")
            for x in (295.911, 299.58, 303.245):
                b.box(x, y, P.SKY - 0.328, 1.274, 0.25, 0.064, "luminaire")
    for p, q in [((293.882, 365.224), (305.373, 365.104)), ((305.373, 379.232), (293.882, 379.338))]:
        s = b.frame(p, q)
        window_wall(s, r, 0, (P.SKY + 0.399, *P.LEVELS[2:]), offset=1)


def shaft(b, x, y, w, d, h):
    b.box(x, y, H - 0.221, w, d, h - H, RED)
    for k, (z, c) in enumerate(
        [(H + 3.703, WHITE), (h - 0.729, WHITE), (h - 0.452, WHITE), (h - 0.192, "alloy")]
    ):
        b.box(x, y, z, w + 0.066, d + 0.062, 0.081 if k < 3 else 0.168, c)
    for i in (-1, 1):
        b.box(x + i * w / 2, y, H, 0.087, 0.183, h - H - 0.321, "railgrey")
        b.box(x, y + i * d / 2, H, 0.12, 0.227, h - H - 0.277, "railgrey")
    b.box(x, y, h - 0.061, w - 0.352, d - 0.381, 0.076, "roofFelt")


def roof(b, g, n, r):
    # Notched, light-coloured head over the high side. Rectangular gaps
    # are actual open space between deep piers.
    h = P.HIGH[n]
    top = H if n >= 0 else 14.826
    jacket(b, g, top - 0.1, top + 0.647, 0.124, RED)
    jacket(b, g, top + 0.644, top + 0.709, 0.151, WHITE)
    jacket(b, g, top + 0.718, top + 0.746, 0.159, "alloy")
    if n in (9, 10):
        # Both southern return wings have visibly deeper masonry at the
        # parapet. Leave the maintenance deck open inside it.
        from shapely import box

        lip = 28.682 if n == 10 else 28.926
        raised = g.intersection(
            box(253.571, 266.3, 291.87, 286.296) if n == 10 else box(304.522, 265, 339.281, 284.77)
        )
        rim = raised.boundary.buffer(0.134, join_style="mitre")
        b.solid(rim, H + 0.542, lip - 0.07, RED)
        b.solid(raised.boundary.buffer(0.19, join_style="mitre"), lip - 0.092, lip, "alloy")
    if n in (9, 10, 11, 12):
        a, c, d, e, i, j = {
            10: (180.179, 287.872, 231.845, 297.24, 193.927, 225.453),
            12: (183.953, 348.84, 231.761, 363.967, 193.642, 218.618),
            11: (344.192, 343.548, 405.662, 360.723, 351.12, 388.459),
            9: (315.453, 286.016, 364.712, 298.315, 321.713, 351.222),
        }[n]
        b.box((a + d) / 2, (c + e) / 2, top - 0.092, d - a, e - c, 0.286, "soffit")
        b.box((a + i) / 2, (c + e) / 2, top + 0.125, i - a, e - c, h - top - 0.373, RED)
        b.box((d + j) / 2, (c + e) / 2, top + 0.117, d - j, e - c, h - top - 0.365, RED)
        for y in (c + 0.195, e - 0.197):
            count = round((j - i) / 6.408)
            for k in range(1, count):
                x = i + (j - i) * k / count
                b.box(x, y, H + 0.163, 1.213, 0.384, h - top - 1.177, RED)
            b.box((i + j) / 2, y, h - 1.225, j - i + 0.152, 0.409, 1.028, RED)
            if n == 12 and y < c + 1:
                for m in range(6):
                    x = i + (j - i) * (m + 0.52) / 6
                    s = b.frame((x - 1, y - 0.218), (x + 1, y - 0.218))
                    window(s, 1, h - 1.203, 0.877, 0.887, 1, r, head=0, frame=FRAME, glass="slatesash")
        b.box((a + d) / 2, (c + e) / 2, h - 0.274, d - a + 0.077, e - c + 0.068, 0.242, RED)
        b.box((a + d) / 2, (c + e) / 2, h - 0.034, d - a + 0.132, e - c + 0.111, 0.052, WHITE)
        for x, y, w, t in [
            ((a + d) / 2, c, d - a + 0.093, 0.066),
            ((a + d) / 2, e, d - a + 0.095, 0.076),
            (a, (c + e) / 2, 0.082, e - c),
            (d, (c + e) / 2, 0.082, e - c),
        ]:
            b.box(x, y, h - 0.998, w, t, 0.084, WHITE)
        if n in (11, 12):
            x, y = (329.479, 346.984) if n == 11 else (268.116, 345.64)
            shaft(b, x, y, 8.781, 9.716, 35.472 if n == 11 else 35.166)
        if n in (9, 10):
            x, y = (348.917, 296.545) if n == 9 else (257.882, 295.101)
            b.box(x, y, H - 0.092, 7.134, 8.173, 4.812, RED)
            b.box(x, y, H + 4.69, 7.229, 8.254, 0.123, "alloy")
            s = b.frame((x - 3.587, y - 4.105), (x + 3.587, y - 4.105))
            window(s, 3.587, H, 1.628, 2.794, 2, r, door=True)
    for i in range(int((g.bounds[2] - g.bounds[0]) // 7.423)):
        x = g.bounds[0] + 3.687 + i * 7.423
        y = g.bounds[3] - 4.631 if n != 12 else 366.337
        if n == 11:
            y = 362.104
        if n in (9, 10):
            y = g.bounds[1] + 4.287
        if n <= 0:
            y = g.bounds[3] - 4.217
        if not g.contains(Point(x, y).buffer(1.903)):
            continue
        if n == 0 and x > 295:
            continue
        for k in (-1, 1):
            b.box(x + k * 0.576, y, top, 0.136, 0.953, 0.175, "soffit")
        b.box(x, y, top + 0.148, 1.596, 0.756, 0.938, "dirtyWhite")
        for k in [-1, 1]:
            b.cyl(x + k * 0.396, y, top + 1.088, 0.082, 0.295, DARK, 12)
        b.wire(
            [
                (x, y + 0.409, top + 0.458),
                (x + 0.36, y + 0.813, top + 0.311),
                (x + 0.36, y + 0.813, top + 0.029),
            ],
            0.04,
            "alloy",
            7,
        )


def build(kit, f, t):
    name, n = P.NAMES[f.uid]
    g = orient(f.g, 1)
    r = Random(9952 + int(f.uid[1:]))
    levels = P.LEVELS if n >= 0 else (P.LO, 4.998, 9.944, 14.826)
    with kit.mesh(P.GROUP, name + " · 体量与转折", host=f.uid, basis=P.REF, **t) as b:
        if n == 0:
            passage(b, g, r)
        elif n == 9:
            b.solid(g.difference(P.LANDING), -0.156, 8.541, RED)
            b.solid(g, 8.533, 8.774, "soffit")
            b.solid(g, 8.766, H, RED, "roofFelt")
        else:
            b.solid(g.difference(P.COURT) if n == 12 else g, -0.157, levels[-1], RED, "roofFelt")
    with kit.mesh(P.GROUP, name + " · 分格、深窗与题名", host=f.uid, basis=P.REF) as b:
        # Three nearly collinear mapped edges form one gable on 11.
        # Keep the raw polygon in the volume and continuous sills outside.
        hull = g.simplify(0.045) if kit.info["edition"] >= 62 and n == 11 else g
        for p, q in segments(hull.exterior.coords):
            face(b, p, q, n, levels, r, kit.info["edition"])
    with kit.mesh(P.GROUP, name + " · 通道和室外梯", host=f.uid, basis=P.REF) as b:
        if n == 12:
            open_gallery(b, r)
        halls(b, r, n)
    with kit.mesh(P.GROUP, name + " · 高侧墙、设备和檐口", host=f.uid, basis=P.REF) as b:
        roof(b, g, n, r)
    if n==0 and kit.info["edition"]>=70:
        from east_life import build as furnish
        furnish(kit)
