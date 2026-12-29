"""Object-space definitions, independent of placement."""

from math import cos, sin, tau


def objects(kit):
    with kit.mesh("MASTER", "Twin light") as b:
        b.cyl(0, 0, 0.02, 0.27, 0.223, "zinc")
        b.cyl(0, 0, 0.29, 5.92, 0.097, "silver", 10, 0.057)
        for side in (-1, 1):
            b.rod((0, 0, 5.31), (0.75 * side, 0, 5.91), 0.045, "silver")
            b.box(0.76 * side, 0, 5.86, 0.73, 0.31, 0.085, "lamp")
            b.box(0.76 * side, 0, 5.94, 0.79, 0.35, 0.108, "zinc")
    with kit.mesh("MASTER", "Seat") as b:
        for dx in (-0.68, 0.68):
            for y in [-0.18, 0.18]:
                b.box(dx, y, 0.0, 0.078, 0.078, 0.46, "zinc")
            b.box(dx, 0, 0.39, 0.091, 0.51, 0.071, "zinc")
            b.rod((dx, 0.18, 0.43), (dx, 0.26, 0.92), 0.045, "zinc")
        for j in range(5):
            b.box(0, -0.215 + j * 0.105, 0.45, 1.88, 0.089, 0.046, "timber")
        for j in range(3):
            b.box(0, 0.19 + 0.018 * j, 0.586 + j * 0.108, 1.88, 0.046, 0.096, "timber")
    with kit.mesh("MASTER", "Bike") as b:
        for x in (-0.55, 0.55):
            wheel = [
                (x + 0.324 * cos(i * tau / 24), 0, 0.359 + 0.324 * sin(i * tau / 24)) for i in range(25)
            ]
            b.wire(wheel, 0.026, "rubber")
            for p in wheel[::2]:
                b.rod((x, 0, 0.359), p, 0.004, "silver", 4)
        pts = [
            (-0.55, 0, 0.359),
            (-0.143, 0, 0.796),
            (0.408, 0, 0.778),
            (-0.013, 0, 0.317),
            (-0.55, 0, 0.359),
        ]
        b.wire(pts, 0.031, "orange")
        b.rod(pts[1], pts[3], 0.034, "orange")
        b.rod((0.55, 0, 0.359), (0.38, 0, 0.986), 0.028, "silver")
        b.rod((-0.15, 0, 0.8), (-0.175, 0, 0.94), 0.026, "silver")
        b.rod((0.38, -0.27, 0.986), (0.38, 0.27, 0.986), 0.019, "black")
        b.box(-0.16, 0, 0.93, 0.245, 0.16, 0.059, "black")
        b.rod((0, 0, 0.35), (0, 0.26, 0.02), 0.017, "zinc")
    with kit.mesh("MASTER", "Wayfinder") as b:
        b.box(0, 0, 0.02, 1.29, 0.32, 0.24, "granite")
        b.box(0, 0, 0.26, 1.09, 0.17, 1.8, "blue")
        for j in range(4):
            b.box(0, -0.097, 0.59 + j * 0.314, 0.91, 0.047, 0.028, "cream")
        b.box(0, 0, 2.06, 1.14, 0.21, 0.09, "silver")
    with kit.mesh("MASTER", "Drain") as b:
        b.box(0, 0, 0.0, 0.68, 0.32, 0.021, "black")
        for j in range(12):
            b.box(-0.31 + 0.056 * j, 0, 0.016, 0.024, 0.32, 0.022, "steel")
    for i in range(4):
        with kit.mesh("MASTER", "Walker " + str(i)) as b:
            top = ["cream", "blue", "red", "cloth"][i]
            for side in (-1, 1):
                x = side * 0.09
                b.rod((x, 0, 0.93), (x, side * 0.133, 0.51), 0.095, "zinc", 8, 0.076)
                b.rod((x, side * 0.133, 0.51), (x, side * 0.24, 0.109), 0.069, "zinc", 8, 0.052)
                b.box(x, side * 0.24 + 0.065, 0.027, 0.128, 0.251, 0.092, "white")
                b.rod((side * 0.19, 0, 1.36), (side * 0.235, -side * 0.12, 1.084), 0.079, top, 7, 0.059)
                b.rod(
                    (side * 0.235, -side * 0.12, 1.084),
                    (side * 0.225, -side * 0.22 + 0.07, 0.863),
                    0.057,
                    "stone2",
                    7,
                    0.044,
                )
            b.cyl(0, 0, 0.845, 0.535, 0.182, top, 9, 0.211)
            b.cyl(0, 0, 1.38, 0.075, 0.211, top, 9, 0.102)
            b.cyl(0, 0, 1.44, 0.134, 0.067, "stone2")
            b.cyl(0, 0.01, 1.521, 0.105, 0.074, "stone2", 10, 0.114)
            b.cyl(0, 0.01, 1.626, 0.12, 0.114, "stone2", 10, 0.091)
            b.cyl(0, -0.012, 1.68, 0.1, 0.129, "black", 10, 0.089)
            b.box(0, -0.18, 0.98, 0.293, 0.139, 0.354, "zinc")
