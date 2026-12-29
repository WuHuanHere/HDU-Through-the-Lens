"""Detail studies for the Wending pool from local clips 0025, 0028 and 0197.
The cast profile, hardware counts and construction behind the metal are estimated.
"""

from math import cos, pi, sin, tau
from random import Random

from forum import GROUP
from mesh import segments


def copper(kit, cx, cy, r, h, z):
    base = z - 0.185 + (15.644 - 1.658) * (h - z + 0.185) / (18.832 - 1.658)
    with kit.mesh(
        GROUP, "三省问天 · 青铜鼓腹圆环", reference="Local 0197, 0028 / HDU 12,19 · approximate section"
    ) as b:

        def pt(a, d, dz):
            return cx + cos(a) * d, cy + sin(a) * d, base + dz

        # Section in the vertical/radial plane. Dark top edge, folded interior,
        # rounded lower belly and inset rebate parallel to the perimeter.
        section = [
            (-0.684, 0),
            (0.139, 0),
            (0.23, 0.039),
            (0.289, 0.124),
            (0.334, 0.236),
            (0.378, 0.411),
            (0.402, 0.587),
            (0.392, 0.861),
            (0.343, 1.05),
            (0.241, 1.31),
            (0.132, 1.457),
            (0.114, 1.498),
            (0.108, 1.567),
            (-0.004, 1.582),
            (-0.086, 1.542),
            (-0.097, 1.46),
            (-0.633, 1.434),
            (-0.697, 1.419),
            (-0.746, 1.287),
            (-0.746, 0.13),
            (-0.684, 0),
        ]
        for i in range(288):
            a0, a1 = i * tau / 288, (i + 1) * tau / 288
            for j, ((d, u), (e, v)) in enumerate(segments(section)):
                surface = "castiron" if j not in (1, 2, 11, 12, 13, 16) else "pewter"
                b.poly(
                    [pt(a0, r + d, u), pt(a1, r + d, u), pt(a1, r + e, v), pt(a0, r + e, v)], surface
                )
        for k in range(48):
            a = k * tau / 48 + pi / 48
            if abs(sin((a + pi / 6) * 1.5)) < 0.313:
                continue
            # Curtain seams and a folded vertical band facing into the ring.
            for (d, u), (e, v) in segments(section[2:13]):
                b.rod(pt(a, r + d + 0.006, u), pt(a, r + e + 0.006, v), 0.013, "bronzed", 6)
            b.box(*pt(a, r - 0.755, 0.036), 0.142, 0.141, 1.68, "castiron", a)
            b.box(*pt(a, r - 0.71, 1.512), 0.239, 0.151, 0.193, "railgrey", a)
            b.cyl(*pt(a, r - 0.673, 1.692), 0.033, 0.066, "oldgold", 10)
        for k in range(36):
            a = k * tau / 36
            if abs(sin((a + pi / 6) * 1.5)) < 0.357:
                continue
            # The lower visible row switches on in clip 0028.
            for x0, x1, r0, r1, mat in [
                (0.287, 0.421, 0.159, 0.148, "bronzed"),
                (0.415, 0.441, 0.132, 0.124, "alloy"),
                (0.438, 0.448, 0.092, 0.094, "luminaire"),
            ]:
                b.rod(pt(a, r + x0, 0.402), pt(a, r + x1, 0.39), r0, mat, 18, r1)
        b.cyl(cx, cy, z - 0.105, h - z + 5.293, 0.168, "silver", 32, 0.084)
        b.cyl(cx, cy, h + 5.187, 0.123, 0.164, "pewter", 18, 0.072)
        b.cyl(cx, cy, h + 5.294, 0.529, 0.061, "silver", 12, 0.015)
        for k in range(6):
            a = tau * k / 6
            b.cyl(
                cx + 0.169 * cos(a),
                cy + 0.169 * sin(a),
                z + 0.431,
                base - z - 0.67,
                0.049,
                "pewter",
                14,
                0.031,
            )
        for k in range(3):
            a = tau * k / 3 - pi / 6
            b.cyl(cx + r * cos(a), cy + r * sin(a), h + 0.025, 0.411, 0.043, "silver", 9, 0.03)
            b.rod(pt(a, r - 0.851, 1.898), pt(a, r - 0.466, 3.033), 0.023, "pewter", 8)


def channels(kit):
    """Low curb strips outside the water, fountain plumbing visible just below the surface."""
    from botany import BEDS

    rng = Random(42086)
    with kit.mesh(
        GROUP, "问鼎广场 · 草缘与水下喷管", reference="Local 0025/0197, pipe spacing inferred"
    ) as b:
        for k in range(4):
            a = k * tau / 4
            u, v = cos(a), sin(a)

            def at(x, y):
                return 2.512 + x * u - y * v, 319.797 + x * v + y * u

            for side in (-1, 1):
                x = 30.896 + (0.56 if k in (1, 3) else 0.19)
                y = side * 19.923
                b.box(*at(x, y), 0.051, 1.958, 20.436, 0.132, "greycourse", a)
                b.box(*at(x, y), 0.176, 1.868, 20.28, 0.023, "turf", a)
                b.box(*at(x + 1.02, y), 0.066, 0.17, 20.423, 0.137, "plinth", a)
                b.box(*at(x - 1.048, y), 0.052, 0.238, 20.347, 0.153, "ash", a)
                for j in range(16):
                    pos = at(x + rng.uniform(-0.52, 0.52), y + rng.uniform(-9.78, 9.78))
                    kit.instance(
                        BEDS, "Verge", (*pos, 0.17), rng.uniform(0.458, 0.879), rng.uniform(0, tau)
                    )
                # Narrow slits through the longitudinal perimeter drains.
                for j in range(116):
                    b.box(
                        *at(x + 1.022, y + 0.174 * (j - 57.5)), 0.202, 0.102, 0.049, 0.003, "slate", a
                    )
            for d in (24.817, 25.163):
                for j in range(3):
                    y0, y1 = [(-24.1, -9.83), (-4.92, 4.92), (9.83, 24.1)][j]
                    b.beam(at(d, y0), at(d, y1), -0.378, 0.061, 0.061, "bronzed")
                    for i in range(7):
                        pos = at(d, y0 + (y1 - y0) * i / 6)
                        b.cyl(*pos, -0.34, 0.06, 0.056, "bronzed", 10, 0.036)
            for i in range(12):
                a0, a1 = i * tau / 12, (i + 1) * tau / 12
                b.beam(
                    at(25.17 + 3.07 * cos(a0), 3.07 * sin(a0)),
                    at(25.17 + 3.07 * cos(a1), 3.07 * sin(a1)),
                    -0.361,
                    0.058,
                    0.063,
                    "bronzed",
                )
