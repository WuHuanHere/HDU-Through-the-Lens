"""Curved reading gallery, first row of desks and shallow light wells.

Geometry is inferred from the distant bands of glazing, curtains and dark
openings in 0203 and library25. Furniture, books, fittings, lighting and
curtain movements are illustrations. No image or camera-dependent masking.
"""

from math import atan, pi, sin
from random import Random

import numpy as np
from stacks import ELEV, HALF, LOW, PITCH, SAG, C, front

SHEET = "stackLinen"
TUBE = "stackTube"
CLOSED = {(0, -1), (2, 1), (5, -1), (7, 1), (8, -1)}


def unwrap(xyz, normals, lengths, uv):
    """Develop the parabola onto one continuous stone course in metric space.

    Projecting campus-scale xyz onto a separate local tangent per triangle
    offsets the joints by metres even for small normal differences. Return
    faces stay in their own metric frames. Only the two long skins are bent.
    """
    take = np.repeat(np.abs(normals[:, 1]) > 0.92, lengths)
    x, y, z = xyz[take].T
    delta = y - front(x - C)
    assert np.max(np.minimum(np.abs(delta), np.abs(delta - 0.405))) < 0.00015
    k = 2 * SAG / HALF**2
    a = k * (x - C)
    arc = 0.5 * (a * np.hypot(a, 1) + np.arcsinh(a)) / k
    uv[take, 0] = arc + 0.538
    uv[take, 1] = z - LOW + 0.784
    return int(take.sum())


def curtain(b, xmin, xmax, z, jitter):
    # Vertical folds are real, returned at the ends. The opening width varies
    # continuously across a casement. Façade depth follows the wall.
    count = max(2, round((xmax - xmin) / 0.12))
    step = (xmax - xmin) / count
    phase = jitter.random() * pi

    def vertex(j):
        x = xmin + step * j
        d = 0.787 + (0.036 if j % 2 else -0.031) + 0.014 * sin(phase + j * 0.61)
        return C + x, front(x) + d

    for j in range(count):
        b.beam(vertex(j), vertex(j + 1), z - 0.818, 0.016, 1.734, SHEET)


def gallery(kit, bays, strip):
    spec = kit.info.setdefault("reading_lamps", [])
    summary = []
    for j in range(9):
        z = LOW + j * PITCH
        open_bays = [(a, c) for a, c, h in bays if abs(h - z) < 0.01 and c - a > 7]
        assert len(open_bays) == 2
        for a, c in open_bays:
            side = -1 if a < 0 else 1
            r = Random(74123 + j * 6 + side)
            sign = "西" if side < 0 else "东"
            label = f"阅览窗 · 第{j + 1:02d}带 · {sign}"
            occupied = (j, side) not in CLOSED
            count = max(1, round((c - a) / 1.061))
            pitch = (c - a) / count
            lights = []
            covered = 0
            with kit.mesh(
                ELEV,
                label,
                reference="Local 0203, library25. Depth, screens and contents estimated.",
                detail="reading-gallery",
                reading_row=j,
                reading_side=side,
                lamps=occupied,
            ) as b:
                strip(b, a - 0.09, c + 0.09, z - 1.62, 2.953, 0.102, 2.871, "soffit")
                strip(b, a - 0.08, c + 0.08, z - 1.67, 1.718, 2.62, 0.096, "railgrey")
                strip(b, a - 0.08, c + 0.08, z + 1.134, 1.705, 2.6, 0.115, "linen")
                # Closed jambs and occasional solid dividers.
                for x in [a - 0.036, c + 0.036]:
                    b.box(
                        C + x, front(x) + 1.69, z - 1.633, 0.084, 2.646, 2.805, "soffit"
                    )
                for k in range(4, count - 1, 5):
                    x = a + k * pitch
                    b.box(C + x, front(x) + 2.385, z - 1.59, 0.094, 1.08, 2.71, "chalk")
                for k in range(0, count, 3):
                    u = a + k * pitch
                    v = min(c, u + 3 * pitch)
                    if v - u < 0.8:
                        continue
                    if r.random() < 0.73:
                        strip(
                            b,
                            u + 0.084,
                            v - 0.078,
                            z - 0.798,
                            1.464,
                            0.622,
                            0.061,
                            "timber",
                        )
                        strip(
                            b,
                            u + 0.09,
                            v - 0.09,
                            z - 0.968,
                            1.771,
                            0.038,
                            0.184,
                            "steel",
                        )
                        # Slender, dark monitor backs seen obliquely.
                        if r.random() < 0.53:
                            x = (u + v) * 0.5
                            b.box(
                                C + x,
                                front(x) + 1.44,
                                z - 0.748,
                                0.057,
                                0.082,
                                0.234,
                                "alloy",
                            )
                            b.box(
                                C + x,
                                front(x) + 1.457,
                                z - 0.567,
                                0.471,
                                0.055,
                                0.296,
                                "railgrey",
                                r.uniform(-0.25, 0.25),
                            )
                        else:
                            for t in range(3):
                                x = u + 0.392 + t * 0.063
                                b.box(
                                    C + x,
                                    front(x) + 1.47,
                                    z - 0.737,
                                    0.056,
                                    0.211,
                                    r.uniform(0.22, 0.303),
                                    r.choice(("oxide", "slate", "soffit", "bronze")),
                                )
                    else:
                        for h in (-0.811, -0.437, -0.072, 0.309, 0.676):
                            strip(
                                b,
                                u + 0.103,
                                v - 0.11,
                                z + h,
                                2.356,
                                0.445,
                                0.033,
                                "timber",
                            )
                            x = u + 0.197
                            while x < v - 0.205:
                                w = r.uniform(0.07, 0.224)
                                b.box(
                                    C + x,
                                    front(x) + 2.292,
                                    z + h + 0.032,
                                    w,
                                    0.274,
                                    r.uniform(0.21, 0.321),
                                    r.choice(
                                        (
                                            "slate",
                                            "oxide",
                                            "soffit",
                                            "railgrey",
                                            "bronzed",
                                        )
                                    ),
                                )
                                x += w + 0.027
                    if occupied and v - u > 1.6:
                        # Each suspended diffuser has its own matching
                        # downward emitter. A straight luminaire follows the
                        # tangent at its mid-point, not a segmented chord.
                        x = (u + v) * 0.5
                        y = front(x) + 1.627
                        yaw = atan(-2 * SAG * x / HALF**2)
                        length = 2.14 if v - u > 2.55 else 1.36
                        b.box(
                            C + x,
                            y,
                            z + 1.067,
                            length + 0.045,
                            0.213,
                            0.073,
                            "alloy",
                            yaw,
                        )
                        b.box(C + x, y, z + 1.029, length, 0.186, 0.042, TUBE, yaw)
                        lights.append(
                            ("shelf", [C + x, y, z + 1.009], 0, yaw, length - 0.03)
                        )
                mode = 0
                for k in range(count):
                    u = a + k * pitch
                    if r.random() < 0.41 or k == 0:
                        mode = r.choices([0, 1, 2, 3], weights=(48, 23, 17, 12))[0]
                    if mode in (1, 2):
                        covered += 1
                        width = (
                            pitch * r.uniform(0.74, 0.98)
                            if mode == 1
                            else pitch * r.uniform(0.21, 0.58)
                        )
                        lo = u + 0.012 if side < 0 else u + pitch - 0.012 - width
                        curtain(b, lo, lo + width, z, r)
                    elif mode == 3:
                        h = r.uniform(0.476, 1.119)
                        strip(
                            b,
                            u + 0.021,
                            u + pitch - 0.021,
                            z + 0.888 - h,
                            0.766,
                            0.02,
                            h,
                            "linen",
                        )
                        strip(
                            b,
                            u + 0.01,
                            u + pitch - 0.01,
                            z + 0.866 - h,
                            0.751,
                            0.042,
                            0.041,
                            "zinc",
                        )
                for i, (key, pos, _, yaw, span) in enumerate(lights):
                    lights[i] = (key, pos, r.choice((0, 0, 1)), yaw, span)
            summary.append([j, side, label, count, covered, len(lights)])
            spec.extend(lights)
    assert len(summary) == 18
    kit.info["reading_rooms"] = summary


def entrance_lights(kit):
    lamps = kit.info.setdefault("reading_lamps", [])
    from library_porch import HEAD, SILL

    for j in range(-3, 4):
        for idx, y in enumerate([530.14, 533.12, 536.08]):
            lamps.append(
                ("porch", [C + j * 3.264, y, HEAD - 0.09], int(idx == 2), 0, 0.21)
            )
    for j in range(-2, 3):
        lamps.append(("foyer", [C + j * 4.86, SILL + 1.93, HEAD - 0.168], 0, 0, 2.17))
