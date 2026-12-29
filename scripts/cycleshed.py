"""Campus bicycles. Generic equipment, undated, detailing by analogy."""

from math import cos, sin, tau
from random import Random


def hoop(b, x, y, z, r, thick, m):
    b.wire([(x + r * cos(i * tau / 28), y, z + r * sin(i * tau / 28)) for i in range(29)], thick, m, 6)


def cycle(b, k):
    tone = ["orange", "jade", "mistcoat", "inkbike", "grapefruit", "lemon"][k]
    for i in [-1, 1]:
        x = 0.541 * i
        hoop(b, x, 0, 0.362, 0.328, 0.032, "rubber")
        hoop(b, x, 0, 0.362, 0.295, 0.014, "alloy")
        b.rod((x, -0.071, 0.362), (x, 0.071, 0.362), 0.028, "steel")
        for j in range(20):
            a = j * tau / 20
            b.rod(
                (x, 0.027 * (-1) ** j, 0.362),
                (x + 0.295 * cos(a), 0, 0.362 + 0.295 * sin(a)),
                0.0025,
                "steel",
                4,
            )
        path = [
            (x + 0.382 * cos(a), 0, 0.362 + 0.382 * sin(a))
            for a in [(0.29 + j / 12 * 0.69) * tau / 2 for j in range(13)]
        ]
        b.wire(path, 0.031, tone, 6)
        for s in [-1, 1]:
            b.rod((x, s * 0.053, 0.362), path[10], 0.005, "zinc")
            if i < 0:
                b.rod((x, s * 0.054, 0.362), (-0.153, 0, 0.803), 0.013, tone)
                b.rod((x, s * 0.054, 0.362), (-0.073, 0, 0.327), 0.016, tone)
            else:
                b.rod((x, s * 0.053, 0.362), (0.405, 0, 0.878), 0.016, "zinc")
    b.wire([(-0.13, 0, 0.829), (-0.073, 0, 0.327), (0.22, 0, 0.504), (0.433, 0, 0.787)], 0.029, tone)
    b.rod((-0.11, 0, 0.56), (0.406, 0, 0.81 if k % 2 else 0.644), 0.021, tone)
    b.rod((-0.13, 0, 0.8), (-0.168, 0, 0.949), 0.019, "alloy")
    b.rod((-0.168, -0.075, 0.957), (-0.168, 0.075, 0.957), 0.052, "rubber")
    b.box(-0.104, 0, 0.94, 0.157, 0.087, 0.046, "rubber")
    b.rod((0.429, 0, 0.764), (0.354, 0, 1.109), 0.022, "steel")
    b.rod((0.364, -0.184, 1.109), (0.364, 0.184, 1.109), 0.014, "silver")
    for s in [-1, 1]:
        b.rod((0.365, 0.182 * s, 1.109), (0.291, s * 0.321, 1.147), 0.021, "rubber")
        b.rod((0.365, 0.16 * s, 1.085), (0.335, s * 0.304, 1.079), 0.008, "steel")
        b.wire(
            [(0.334, s * 0.145, 1.094), (0.441, s * 0.192, 0.887), (0.497, s * 0.058, 0.595)],
            0.005,
            "rubber",
            4,
        )
    b.box(0.595, 0, 0.824, 0.292, 0.341, 0.027, "zinc")
    b.box(0.478, 0, 0.773, 0.142, 0.097, 0.079, "steel")
    for s in [-1, 1]:
        b.box(0.598, s * 0.189, 1.047, 0.329, 0.015, 0.016, "zinc")
        b.box(0.598 + s * 0.163, 0, 1.047, 0.015, 0.384, 0.016, "zinc")
        for j in range(9):
            b.rod(
                (0.475 + j * 0.032, s * 0.17, 0.831),
                (0.442 + j * 0.038, s * 0.189, 1.048),
                0.0047,
                "zinc",
                5,
            )
            b.rod(
                (0.595 + s * 0.141, (j - 4) * 0.041, 0.831),
                (0.598 + s * 0.163, (j - 4) * 0.046, 1.048),
                0.0047,
                "zinc",
                5,
            )
        b.rod(
            (-0.078, s * 0.059, 0.324),
            (-0.077 + s * 0.082, s * 0.077, 0.324 - s * 0.139),
            0.012,
            "steel",
        )
        b.box(-0.076 + s * 0.082, s * 0.119, 0.31 - s * 0.139, 0.097, 0.097, 0.021, "rubber")
        b.rod((-0.537, 0.061, 0.361 + 0.028 * s), (-0.078, 0.061, 0.324 + s * 0.089), 0.008, "zinc", 5)
    hoop(b, -0.078, 0.061, 0.324, 0.089, 0.014, "steel")
    b.box(-0.287, 0.076, 0.407, 0.472, 0.029, 0.078, tone)
    b.rod((-0.365, 0, 0.327), (-0.382, 0.167, 0), 0.012, "zinc")
    b.box(-0.51, 0, 0.772, 0.365, 0.185, 0.038, tone)
    for s in [-1, 1]:
        b.rod((-0.54, s * 0.05, 0.36), (-0.575, 0.073 * s, 0.781), 0.009, "steel")


def racks(kit):
    for k in range(6):
        with kit.mesh("MASTER", "City cycle " + str(k)) as b:
            cycle(b, k)
    r = Random(1861)
    for row in kit.info["instances"]:
        if row[1] == "Bike":
            row[1] = "City cycle " + str(r.choices(range(6), weights=[16, 12, 7, 19, 6, 16])[0])
            x, y, z = row[2]
            if -24 < x < 31 and 500 < y < 519:
                row[2] = (x, y, 0.1)
