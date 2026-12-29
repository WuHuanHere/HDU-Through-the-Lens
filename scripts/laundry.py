"""Small clothes and curtains for the southern rooms. Detail by analogy.
No photographed resident or identifiable belongings. In module space the
stairward bay is positive X before mirroring, and the street is negative Y.
"""

from math import cos, pi, sin, tau


def pleat(b, x, y, sill, width, height, k, m, lift=0):
    """An irregular hanging sheet, gathered at the top with a stitched lower hem."""
    panels = 24

    def strip(i, j):
        u = i / panels
        phase = u * (4.5 + k * 0.25) * tau
        fold = 0.021 * sin(phase) + 0.01 * cos(phase * 1.98 + j) + 0.004 * sin(11.0 * u)
        return (
            x + (u - 0.5) * width * (1 - 0.111 * j) + 0.018 * cos(pi * j),
            y + fold * (1 + 0.235 * j),
            sill + j * height + (1 - j) * (lift * (u - 0.5) ** 2 + 0.008 * cos(phase)),
        )

    for i in range(panels):
        for a, c in zip((0, 0.015, 0.45), (0.015, 0.45, 1)):
            b.poly(
                [strip(i, a), strip(i + 1, a), strip(i + 1, c), strip(i, c)], "cotton" if not a else m
            )


def line(b, k, x, y):
    """Bent hangers, narrow towels, and short or long sleeved tops."""
    for j in range(1 if k == 2 else 3 if k == 4 else 2):
        a = x + (-0.413, 0.176, 0.497)[j]
        h = 2.746 - 0.013 * j
        p = y + (0.121, -0.139, 0.164)[j]
        m = ("denim", "bookcloth", "cotton", "chalk", "indigo", "linen")[(2 * k + j + j // 2) % 6]
        # Balanced on the same rail. Hangers turn around their own hook.
        th = ((j + k) % 3 - 1) * 0.429 + (0.721 if j == 2 else -0.17)

        def q(u, z, v=0):
            return a + u * cos(th) - v * sin(th), p + u * sin(th) + v * cos(th), h - z

        b.wire(
            [
                (a - 0.034, y - 0.018, h - 0.011),
                (a - 0.028, y, h + 0.047),
                (a + 0.024, y, h + 0.047),
                (a + 0.031, y, h - 0.006),
                q(0, 0.111),
                q(-0.209, 0.209),
                q(0.209, 0.209),
                q(0, 0.111),
            ],
            0.009,
            "silver",
            5,
        )
        if (j + k) % 3 == 0:
            pleat(b, a, p, 0.687, 0.346, 1.898, k, m, 0.081)
            continue
        drop = (0.971, 1.34, 0.78, 0.836)[(j + k) % 4]
        dz = 0.042 + 0.018 * (k % 3)

        def edge(i, h0, w0):
            t = tau * i / 16
            return q(
                w0 * cos(t) + 0.037 * h0,
                h0 + 0.011 * sin(3 * t) * h0,
                (0.032 + 0.023 * h0) * sin(t) + 0.019 * sin(11 * cos(t) - h0) + 0.006 * sin(4 * t),
            )

        rows = [
            (0.116, 0.058),
            (0.157, 0.137),
            (0.212, 0.238),
            (0.324, 0.194),
            (0.469, 0.182),
            (drop - 0.021, 0.216),
            (drop, 0.21),
        ]
        for u, v in zip(rows, rows[1:]):
            for i in range(16):
                b.poly([edge(i, *u), edge(i, *v), edge(i + 1, *v), edge(i + 1, *u)], m)
        for d in (-1, 1):
            end = 0.066 + 0.026 * (j + 1)
            b.rod(q(d * 0.189, 0.237), q(d * (0.204 + end), 0.373 + dz), 0.079, m, 8, 0.061)


def screens(b, k, x, y, sill, w, h):
    """Behind the outer casement, with space for the sliding tracks."""
    if k in (0, 3, 5):
        side = 1 if k != 5 else -1
        width = w * (0.57 if k == 3 else 0.28 if k == 5 else 0.18)
        pleat(
            b,
            x + side * 0.49 * (w - width),
            y + 0.104,
            sill + 0.026,
            width,
            h - 0.081,
            k,
            ("cotton", "linen", "denim")[(0, 3, 5).index(k)],
            0.135,
        )
    b.box(x, y + 0.041, sill + 0.013, w - 0.041, 0.072, 0.021, "zinc")
    b.box(x, y - 0.049, sill + 0.153, w - 0.074, 0.024, 0.011, "silver")
    if k in (2, 5):
        b.box(x - w * 0.19, y - 0.062, sill + 0.641, 0.038, 0.058, 0.141, "zinc")
