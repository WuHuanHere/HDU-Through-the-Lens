"""Read a common library envelope against six cameras.

Dimensions rounded from a relative 42-view study, using the west and east ends
of the podium for scale. The south step is part of the map footprint. Datum
and alignment are estimated from the wing faces and nearby paving, not GNSS.
"""

from boulder_fit import registration as stone
from registration import describe, historical, library_points, solve_camera
from residence_fit import solve as residence

TAGS = (
    "halfwidth roof wing pitch first_centre lintel half_opening oculus_height oculus_radius sag".split()
)
SHAPE = [22.43, 57.18, 15.93, 4.25, 16.61, 12.29, 14.71, 48.59, 4.467, 3.84]
FRONT = 524.42
EAST = 25.43
BACK = 561.92
SIDE = (547.31, 551.81, 556.24)
BAY = 19.85
GAP = 3.24
DEPTH = 3.13
TOPS = (0.9, 0.92)
SLOT = (4.86, 9.54, 12.25)
REAR_HEAD = 52.74
REAR_PITCH = 4.36


def pilot(k):
    """Manual features on 1000-wide inspection frames. The report uses 1200 × 675."""
    half, h, wing, pitch, low, lintel, span, oz, rad, sag = SHAPE
    size = (1200, 675)
    pts = []

    def add(name, xyz, uv, fit=True):
        pts.append((name, xyz, [round(1.2 * j, 2) for j in uv], fit))

    if k == 0:
        key = 14
        initial = [6.28, 431.73, 59.37, -0.031, -0.228, 26.58, 0]
        add("roof west", (3 - half, FRONT, h), (313, 130))
        add("roof east", (3 + half, FRONT, h), (679, 127))
        add("west wing", (-55.05, 529.16, wing + TOPS[0]), (93, 417))
        add("east wing", (60.7, 529.16, wing + TOPS[1]), (917, 419))
        add("west flank", (-46.71, 529.16, wing + TOPS[0]), (153, 417), False)
        add("east flank", (52.34, 529.16, wing + TOPS[1]), (853, 419), False)
        add("oculus centre", (3, FRONT + sag - 0.25, oz), (496, 194))
        add("oculus above", (3, FRONT + sag - 0.25, oz + rad), (496, 159), False)
        add("oculus below", (3, FRONT + sag - 0.25, oz - rad), (496, 228), False)
        add("reveal west", (3 - span, FRONT + sag * (1 - (span / half) ** 2), lintel), (396, 454))
        add("reveal east", (3 + span, FRONT + sag * (1 - (span / half) ** 2), lintel), (603, 454))
        for i, x in enumerate((466, 499, 533)):
            u = (i - 1) * 4.72
            add(
                "letter " + str(i),
                (3 + u, FRONT + sag * (1 - (u / half) ** 2) - 0.16, 14.07),
                (x, 440),
                False,
            )
        for j, (x, y) in enumerate(
            [
                (359, 432),
                (358, 401),
                (357, 370),
                (355, 341),
                (354, 311),
                (353, 280),
                (351, 248),
                (350, 216),
                (349, 183),
            ]
        ):
            u = -half * 0.826
            add(
                "west course " + str(j),
                (3 + u, FRONT + sag * (1 - (u / half) ** 2), low + pitch * j),
                (x, y),
                False,
            )
    elif k == 1:
        key = 1537
        initial = [112.7, 541.78, 60.28, -1.69, -0.241, 26.58, 0]
        for j, (q, x, y) in enumerate(
            [(FRONT, 441, 128), (SIDE[0], 639, 126), (SIDE[1], 679, 124), (SIDE[2], 719, 124)]
        ):
            add("upper edge " + str(j), (EAST, q, h), (x, y), j != 2)
        add("back edge", (3 + BAY, BACK, h), (768, 124))
        add("side upper reveal", (EAST, FRONT + 9.63, low + pitch * 8 + 1.79), (523, 167))
        add("rear coping", (EAST, SIDE[2], 15.08), (702, 470))
        for j, (x0, y0, x1, y1) in enumerate(
            [
                (523, 447, 607, 450),
                (523, 417, 609, 420),
                (523, 385, 612, 388),
                (523, 353, 612, 356),
                (523, 322, 614, 324),
                (523, 288, 615, 289),
                (523, 253, 616, 255),
                (523, 218, 617, 219),
                (523, 183, 619, 184),
            ]
        ):
            for i, (x, y) in enumerate([(x0, y0), (x1, y1)]):
                add(
                    "side row " + str(j) + " " + str(i),
                    (EAST, FRONT + (9.63, 20.62)[i], low + pitch * j),
                    (x, y),
                    j in (0, 8),
                )
        for j, (x, y) in enumerate(
            [(649, 399), (650, 365), (651, 331), (652, 296), (654, 262), (655, 228), (656, 194)]
        ):
            add(
                "blue guard " + str(j),
                (EAST - 0.265, (SIDE[0] + SIDE[1]) / 2, low + pitch * (j + 2) - 1.032),
                (x, y),
                False,
            )
    else:
        key = 2334
        initial = [57.63, 619.58, 68.21, -2.745, -0.252, 26.58, 0]
        add("rear east", (3 + BAY, BACK, h), (610, 211))
        add("rear west", (3 - BAY, BACK, h), (925, 185))
        add("recess right", (3 - GAP, BACK, h), (809, 198), False)
        add("recess left", (3 + GAP, BACK, h), (756, 198), False)
        add("south eave", (EAST, FRONT, h), (446, 177))
        add("balcony return", (EAST, SIDE[0], h), (517, 196))
        add("top return", (EAST, SIDE[2], h), (555, 208), False)
        for n, (u, points) in enumerate(
            [
                (
                    SLOT[2],
                    [
                        (675.5, 255.5),
                        (674, 298.5),
                        (672, 340),
                        (670.5, 381.5),
                        (669, 422),
                        (667.5, 460.5),
                        (666, 499),
                        (664, 536.5),
                    ],
                ),
                (
                    SLOT[1],
                    [
                        (698.5, 253.5),
                        (697.5, 295.5),
                        (695, 337),
                        (693.5, 377),
                        (690.5, 415.5),
                        (689, 454.5),
                        (688, 493),
                        (685.5, 530.5),
                    ],
                ),
                (
                    SLOT[0],
                    [
                        (737.5, 249),
                        (735, 290),
                        (732, 332),
                        (730, 371),
                        (727.5, 410),
                        (725.5, 447),
                        (723, 484),
                        (721, 520.5),
                        (719, 557),
                    ],
                ),
            ]
        ):
            for j, (x, y) in enumerate(points):
                add(
                    f"rear vent {n} {j}",
                    (3 + u, BACK, REAR_HEAD - REAR_PITCH * j),
                    (x, y),
                    n != 1 and j in (0, 7),
                )
        add("west strip", (3 - SLOT[1], BACK, REAR_HEAD), (851, 236))
    delta = [10, 11, 11, 0.22, 0.19, 4.5, 0.041]
    pose = solve_camera(
        pts,
        initial,
        ([a - b for a, b in zip(initial, delta)], [a + b for a, b in zip(initial, delta)]),
        size,
        lambda p: [(p[5] - 26.58) * 8, p[6] * 142] + [(p[j] - initial[j]) / 1.7 for j in range(3)],
    )
    return describe(pts, pose, size, "Local 0203_" + str(key).zfill(4))


def library():
    pts = library_points(SHAPE, front=FRONT)
    side = library_points(SHAPE, True, FRONT)
    face = solve_camera(
        pts,
        [4, 422, 36, -0.011, -0.1, 30, 0],
        ([-18, 280, 9, -0.24, -0.48, 16, -0.05], [19, 465, 71, 0.22, 0.19, 80, 0.05]),
        (1280, 720),
        lambda p: [p[6] * 210],
    )
    corner = solve_camera(
        side,
        [35, 483, 2, -0.57, 0.67, 22, 0],
        ([-8, 405, 0.75, -1.4, 0.01, 11, -0.21], [72, 517, 5, 0.25, 1.5, 60, 0.21]),
        (960, 720),
        lambda p: [(p[2] - 1.65) * 8, (p[5] - 24) * 1.45, p[6] * 24],
    )
    cams = {
        "Library25": describe(pts, face, (1280, 720), "library25"),
        "Library26": describe(side, corner, (960, 720), "library26"),
        "Library15": historical(SHAPE, FRONT),
        "StacksFront": pilot(0),
        "StacksEast": pilot(1),
        "StacksRear": pilot(2),
    }
    for name, rec in cams.items():
        print(
            name,
            "FIT",
            round(rec["fit_median"], 2),
            "REVIEW",
            round(rec["review_median"], 2),
            "MAX",
            round(rec["review_max"], 2),
        )
    return dict(
        source_id="w502268388",
        units="m",
        since=23,
        warning="42 relative views of the building, one focal and radial coefficient, arbitrary datum. OSM wing span supplies scale. Image residuals are not measurements of real-world accuracy.",
        params=dict(zip(TAGS, SHAPE)),
        front=FRONT,
        back=BACK,
        side=list(SIDE),
        notch_halfwidth=GAP,
        notch_depth=DEPTH,
        rear_halfwidth=BAY,
        cameras=cams,
    )


def models(gate):
    envelope = library()
    return dict(library=envelope, residence=residence(envelope), roundel=stone(gate, envelope))
