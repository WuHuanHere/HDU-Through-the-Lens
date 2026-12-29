"""Three check views of Xinda. Solve one approximate ground photo and two local
camera crops, with deliberate residuals where the OSM footprint differs."""

import numpy as np
from detail_fit import crop
from registration import describe, solve_camera
from xinda import (
    ARC,
    CZ,
    DEPTH,
    LANDING,
    MAIL,
    OFFSET,
    RAMP,
    RUN,
    SHIFT,
    SPAN,
    TAB,
    TOP,
    Side,
)


def entrance():
    side = Side(None, *MAIL)
    pts = []
    W = side.length

    def mark(k, u, v, w, xy, use=0):
        pts.append((k, (*side.point(u, v), w), xy, use))

    mid = W * 0.5
    d = DEPTH["east"] - 0.126
    mark("entrance L", 0.077, 0.08, 3.461, (78, 189), 1)
    mark("entrance R", W - 0.077, 0.08, 3.461, (1057, 189), 1)
    mark("landing L", 0.089, LANDING, RAMP, (91, 644))
    # The right-hand newel is occluded.
    mark("transom L", OFFSET, -d, 3.407, (311, 302), 1)
    mark("transom R", W - OFFSET, -d, 3.407, (835, 302), 1)
    mark("threshold L", OFFSET, -d, RAMP, (312, 585), 1)
    mark("threshold R", W - OFFSET, -d, RAMP, (835, 586), 1)
    mark("bottom of beam", mid, 0.15, 3.502, (585, 188))
    for name, t, x in [("left", -TAB * 0.5, 452), ("right", TAB * 0.5, 720)]:
        mark("placard " + name, mid + t, 0.221, CZ + TAB * 42.7 / 267, (x, 101), 1)
        mark("base " + name, mid + t, 0.221, CZ - TAB * 42.7 / 267, (x, 187), 1)
    for j, px in enumerate([534, 587, 639]):
        mark(
            "Chinese " + str(j + 1),
            mid + (j - 1) * TAB * 0.195,
            0.222,
            CZ + 14.045 * TAB / 267,
            (px, 130),
        )
    for j, px in enumerate([441, 533, 616, 708]):
        mark("mail " + str(j + 1), mid + (j - 1.5) * (W - 2 * OFFSET) / 6, -d - 0.021, 2.98, (px, 347))
    mark("ramp L", mid + SHIFT - SPAN * 0.5, LANDING, RAMP, (490, 644), 1)
    mark("ramp R", mid + SHIFT + SPAN * 0.5, LANDING, RAMP, (721, 644), 1)
    mark("ramp toe L", mid + SHIFT - SPAN * 0.5, LANDING + RUN, 0.104, (474, 784))
    mark("ramp toe R", mid + SHIFT + SPAN * 0.5, LANDING + RUN, 0.104, (798, 790))
    guess = np.array([157.15, 578.5, 1.589, -1.566, 0.087, 30, 0])
    span = [1.64, 2.136, 0.686, 0.23, 0.17, 9.0, 0.05]
    size = (1080, 810)
    sol = solve_camera(
        pts,
        guess,
        (guess - span, guess + span),
        size,
        lambda p: (p - guess) / np.array([0.441, 0.217, 0.158, 0.04, 0.038, 1.495, 0.008]),
    )
    return describe(pts, sol, size, "Guide 28")


def west():
    pts = []

    def mark(k, x, y, z, u, v, use=0):
        pts.append((k, (x, y, z), (2878 + u, 1080 + v), use))

    mark("west corner", 66.72, 599.61, TOP, 134, 109, 1)
    mark("west return", 66.712, 592.035, TOP, 191, 152)
    mark("shaft back", 69.366, 591.431, 15.716, 252, 86)
    mark("shaft near", 69.366, 587.427, 15.716, 274, 101, 1)
    mark("shaft east", 72.718, 587.427, 15.716, 333, 101)
    mark("arc head", *ARC[0], TOP, 330, 175, 1)
    mark("upper window", *ARC[1], 10.675, 368, 218)
    mark("upper sill", *ARC[1], 7.926, 365, 265)
    mark("second sill", *ARC[1], 4.262, 358, 331)
    mark("ladder", 85.328, 577.112, TOP, 644, 216)
    mark("blue board", *Side(None, ARC[4], ARC[8]).point(5.463, 0.211), 3.823, 650, 383)
    mark("join", *ARC[-1], TOP, 828, 228, 1)
    mark("trellis rear", 84.92, 598.422, 14.907, 453, 64, 1)
    mark("trellis post", 84.92, 588.661, 14.907, 537, 102)
    mark("trellis base", 84.92, 588.661, 11.295, 524, 165)
    mark("upper turn", 96.44, 585.355, 16.22, 733, 116, 1)
    return pts


def east():
    pts = []

    def mark(k, x, y, z, u, v, use=0):
        pts.append((k, (x, y, z), (2820 + u, 1000 + v), use))

    mark("SE", 151.21, 575.0, TOP, 75, 327, 1)
    mark("NE", 151.24, 591.43, TOP, 296, 366, 1)
    mark("lower wing", 151.258, 598.677, 8.36, 362, 427)
    mark("lower wing inner", 132.82, 598.71, 8.36, 424, 375)
    mark("canopy south", 146.31, 575.73, 14.98, 94, 269, 1)
    mark("canopy north", 146.31, 591.00, 14.98, 335, 308)
    mark("monitor S", 130.01, 576.44, 16.218, 181, 215)
    mark("monitor N", 130.01, 590.01, 16.218, 347, 238, 1)
    mark("monitor setback", 104.26, 590.01, 16.218, 425, 161)
    mark("monitor west", 96.442, 576.44, 16.218, 296, 124, 1)
    mark("shaft south", 72.718, 587.43, 15.72, 474, 86, 1)
    mark("shaft north", 72.718, 591.431, 15.72, 516, 92)
    return pts


def solve():
    return {
        "xinda": dict(
            since=34,
            source_id="w502268394",
            warning="The door identity is inferred. The 2021 ground photo may precede alterations and the two roof views use the same underlying photogrammetry as the model.",
            cameras={
                "PostStudy": entrance(),
                "ClinicStudy": crop(
                    "0203_0014-clinic",
                    (2848, 1020, 992, 558),
                    [5.55, 431.01, 58.02, -0.032, -0.228],
                    west(),
                ),
                "NorthRack": crop(
                    "0207_0014-rack",
                    (2760, 912, 960, 540),
                    [363.74, 634.31, 79.78, -2.1921, -0.2328],
                    east(),
                ),
            },
        )
    }


if __name__ == "__main__":
    for k, p in solve()["xinda"]["cameras"].items():
        print(k, p["fit_median"], p["review_median"], p["review_max"], p["camera"][0])
        print([(r["point"], r["error_px"]) for r in p["observations"] if r["error_px"] > 18])


def clinic():
    """Ground-level photograph of the Southwest portico. Edges of the boards
    and glazing are reserved for review. The flowers hide both lower jambs."""
    pts = []

    def put(k, xy, z, p, fit=False):
        pts.append((k, (*xy, z), p, int(fit)))

    put("west window", ARC[5], 7.16, (435, 131), 1)
    put("west foot", ARC[5], 4.103, (434, 230))
    put("west sill", ARC[6], 7.16, (510, 135))
    put("vent head", ARC[6], 10.79, (510, 57))
    put("AC base", ARC[7], 4.103, (555, 230), 1)
    put("AC crown", ARC[7], TOP, (556, 11), 1)
    put("east sill", ARC[8], 4.103, (623, 233))
    put("east lintel", ARC[8], 10.79, (623, 68), 1)
    put("east base", ARC[8], 3.51, (623, 250))
    put("corner wing", ARC[9], 7.16, (716, 150), 1)
    side = Side(None, ARC[8], ARC[9])
    for i, px in [(-1, 660), (1, 680)]:
        xy = side.point(side.length * 0.532 + i * 0.55, 0.062)
        put("slot top " + str(i), xy, 10.439, (px, 75))
        put("slot mid " + str(i), xy, 6.839, (px, 166))
        put("slot sill " + str(i), xy, 4.614, (px, 213))
    strut = Side(None, ARC[-1], (151.21, 574.998))
    put("wing pier", strut.point(2.56, 1.692), 7.169, (810, 159), 1)
    put("tangent joint", ARC[-1], TOP, (766, 57))
    side = Side(None, ARC[7], ARC[8])
    put("screen L", side.point(0.294, 0.41), 11.898, (561, 12))
    for text, j, k, x in [("clinic", 6, 1.003, 533), ("building", 7, 1.113, 583)]:
        face = Side(None, ARC[j], ARC[j + 1])
        put(text, face.point(k, 0.302), 3.816, (x, 241))
    guess = np.array([77.16, 556.42, 1.64, 0.407, 0.021, 17.5, 0.0])
    delta = [9, 9, 0.59, 0.6, 0.344, 12, 0.13]
    size = (1080, 595)
    sol = solve_camera(
        pts,
        guess,
        (guess - delta, guess + delta),
        size,
        lambda a: (a - guess) / [2.79, 2.91, 0.17, 0.23, 0.05, 2, 0.027],
    )
    return describe(pts, sol, size, "Guide 29")


def addition():
    return {
        "westclinic": dict(
            source_id="w502268394",
            since=35,
            warning="HDU 2021 guide. The mapping of the clinic to the curved wing is estimated from window profiles, not geodetic control.",
            cameras={"ClinicFront": clinic()},
        )
    }
