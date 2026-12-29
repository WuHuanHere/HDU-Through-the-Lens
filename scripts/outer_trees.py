"""Crown and spray meshes for trees outside the campus. Always used at the same sites."""

from math import cos, sin, tau
from random import Random

from botany import leaf


def heart(b, centre, size, r, tone):
    # A porous crown with a dark self-shadowing core and individual sprays.
    x, y, z = centre
    last = []
    for j, (dz, rad) in enumerate(
        ((-0.81, 0.19), (-0.51, 0.77), (0.013, 1), (0.397, 0.951), (0.818, 0.511), (0.973, 0.142))
    ):
        row = []
        for i in range(9):
            a = (i + j * 0.521) * tau / 9
            dr = rad * r.uniform(0.715, 1.119) * size
            row.append(len(b.v))
            b.v.append((x + cos(a) * dr, y + sin(a) * dr, z + size * (dz + r.uniform(-0.114, 0.114))))
        if j == 0:
            b.face(row[::-1], tone)
        if last:
            for i in range(9):
                b.face((last[i - 1], last[i], row[i]), tone)
                b.face((last[i - 1], row[i], row[i - 1]), tone)
        last = row
    b.face(last, tone)


def masters(kit):
    for k in range(7):
        r = Random(522 + k)
        u = r.uniform
        leafmix = [
            ("leaf", "shade", "spring"),
            ("shade", "pine", "leaf"),
            ("olive", "leaf", "sunleaf"),
            ("pine", "leaf", "leaf"),
            ("spruce", "shade", "glossLeaf"),
            ("glossMid", "glossLeaf", "glossBud"),
            ("leafRed", "oldRed", "stemRed"),
        ][k]
        with kit.mesh("MASTER", f"Tree line {k}") as b:
            b.cyl(0, 0, -0.062, 7.971, 0.196, "bark", 7, 0.052)
            for j in range(13):
                a = 2.394 * j + u(-0.26, 0.26)
                rad = (3.127 - j * 0.186) * u(0.586, 1.175)
                h = 3.847 + j * 0.412 + u(0.01, 0.593)
                x, y = cos(a) * rad, sin(a) * rad
                b.rod((0, 0, h - 1.441), (x, y, h), 0.089, "bark", 5, 0.036)
                size = u(1.181, 1.871)
                heart(b, (x, y, h), size, r, leafmix[j % 2])
                for _ in range(35):
                    turn, slant = u(0, tau), u(-1.14, 1.361)
                    radius = u(0.757, 1.043) * size
                    xx, yy = x + cos(turn) * cos(slant) * radius, y + sin(turn) * cos(slant) * radius
                    centre = (xx, yy, h + sin(slant) * radius)
                    for i in range(3):
                        leaf(
                            b,
                            centre,
                            turn + 2.256 * i,
                            u(0.338, 0.693),
                            u(0.143, 0.275),
                            u(-0.36, 0.32),
                            leafmix[r.choice([0, 0, 1, 2])],
                        )
