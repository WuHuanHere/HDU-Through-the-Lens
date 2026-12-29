"""Recognisable off-campus skyline. Yellow stair stack, dark bays and cross braces.
The local 0203 views mainly show the south face and the east return.
"""

from mesh import polygons, segments


def envelope(b, f, g):
    ring = max(polygons(g), key=lambda x: x.area).exterior
    walls = [b.frame(p, q) for p, q in segments(ring.coords)]
    s = max(walls, key=lambda w: w.u)
    w, d = s.length, min(q.length for q in walls)
    assert abs(w - 45.8) < 0.5 and abs(d - 24.4) < 0.5
    z0 = 93.85
    x0 = 0.452 * w
    s.box(w * 0.75, -d / 2, z0, w * 0.5, d, 5.418, "inkWindow")
    s.box(w * 0.676, -d / 2, 99.268, w * 0.21, d * 0.73, 1.46, "ashCity")
    for wall in walls:
        L = wall.length
        front = wall.u > 0.92
        back = wall.u < -0.92
        between = not front and not back
        n = 10 if between else 16
        x = 0 if not back else L * 0.5
        span = L if between else L * 0.5
        # Three tall dark studios with violet structure and crossed struts.
        if not between:
            wall.box(x + span * 0.5, 0.083, 0.1, span - 0.259, 0.243, z0 - 0.11, "mediaInk")
            for index in range(4):
                low = 1.31 + index * 23.149
                high = low + 19.47
                for a, beta in [(0.67, span - 0.625), (span - 0.625, 0.67)]:
                    b.rod(
                        (*wall.point(x + a, 0.481), low),
                        (*wall.point(x + beta, 0.481), high),
                        0.185,
                        "silver",
                        8,
                    )
                for i in range(6):
                    wall.box(x + span / 2, 0.205, low + 3.893 * i, span, 0.326, 0.427, "oxblood")
                    if i < 5:
                        for j in range(5):
                            tag = "lit" if (i * 7 + j + index) % 8 == 2 else "inkWindow"
                            wall.box(
                                x + (j + 0.5) * span / 5,
                                0.253,
                                low + 0.78 + i * 3.893,
                                0.89,
                                0.122,
                                1.03,
                                tag,
                            )
                if index < 3:
                    wall.box(x + span / 2, 0.245, high + 0.26, span, 0.091, 3.1, "courtGlass")
                    for j in range(5):
                        wall.box(
                            x + (j + 0.5) * span / 5,
                            0.379,
                            high + 0.26,
                            0.588,
                            0.376,
                            3.22,
                            "ivoryCity",
                        )
            for j in range(6):
                wall.box(x + (j + 0.5) * span / 6, 0.432, 90.28, 0.41, 0.346, 3.54, "oxblood")
            wall.box(x + span * 0.5, 0.311, z0 - 0.62, span, 0.482, 0.83, "oxblood")
        x = span if front else 0
        high = 99.31 if not between or wall.v > 0.93 else z0
        wall.box(x + span / 2, 0.042, 0, span, 0.112, high - 0.117, "courtGlass")
        for j in range(22):
            z = j * high / 22
            wall.box(x + span / 2, 0.138, z, span, 0.315, 1.075, "ashCity" if j % 2 == 0 else "oxblood")
            wall.box(x + span / 2, 0.226, z + 0.893, span, 0.232, 0.225, "oxblood")
        for i in range(n // 2 + 1):
            u = x + i * span / (n // 2)
            wall.box(u, 0.227, 0.079, 0.412, 0.428, high - 0.09, "oxblood")
            if i % 3 == 1:
                wall.box(u - 0.552, 0.253, 0, 0.589, 0.264, high - 0.3, "ashCity")
        if not between:
            wall.box(x + span * 0.548, 0.279, 0, span * 0.186, 0.495, high, "inkWindow")
            for j in range(1, 11):
                wall.box(x + span * 0.548, 0.53, j * 8.62, span * 0.171, 0.135, 0.276, "oxblood")
            for edge in (0, span, L):
                wall.box(edge, 0.336, 0, 0.628, 0.584, z0, "oxblood")
        if front or back:
            axis = x0 if front else L - x0
            # Two parallel shafts project above the main volume. The round
            # openings are built up with individual dark recesses and a reveal.
            for sign in (-1, 1):
                x = axis + sign * 2.232
                wall.box(x, 1.367, 0.018, 4.41, 2.983, 106.682, "studioYellow")
                wall.box(x, 2.877, 102.145, 4.397, 0.052, 0.112, "sandCity")
                for j in range(23):
                    z = 3.76 + 4.356 * j
                    b.rod((*wall.point(x, 2.845), z), (*wall.point(x, 2.97), z), 0.732, "bronze", 18)
                    b.rod(
                        (*wall.point(x, 2.982), z), (*wall.point(x, 3.003), z), 0.563, "inkWindow", 18
                    )
            wall.box(axis, 2.83, 0, 0.294, 0.15, 106.683, "oxblood")
    s.box(x0, -d * 0.5, 93.84, 8.831, d, 12.846, "studioYellow")
    for i in range(3):
        s.box(w * (0.135 + i * 0.128), -d * 0.6, z0, 0.114 * w, 3.821, 1.283, "slatesash")
    # No independent mast height is claimed. Total nominal height at the yellow roof.
