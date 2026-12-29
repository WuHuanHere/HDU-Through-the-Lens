"""Independent access probes for both Blender copies, in the metric campus frame.

No editing or camera motion. Long paths use several narrow lanes with at most
11 cm between samples. Check the change in floor *at* a step on either side,
not by interpolating a fictitious ramp between two treads.
"""

from itertools import pairwise
from math import atan2, ceil, cos, hypot, sin


def station(centre, angle, u, v):
    x, y = centre[:2]
    return (x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle))


def sample(p, q, radius=0.321, pace=0.109):
    """Yield five vertical lines across each station. Skip exact mesh seams."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = max(1, ceil(hypot(dx, dy) / pace))
    ang = atan2(dy, dx)
    for i in range(n):
        t = (i + 0.5) / n
        centre = p[0] + dx * t, p[1] + dy * t
        z = p[2] + (q[2] - p[2]) * t
        for v in (-radius, -0.5 * radius, 0, 0.5 * radius, radius):
            yield (*station(centre, ang, 0, v), z)


def lines(meta):
    """Intervals of ground, stair faces and walkways with independent expected Z."""
    spine = meta["spine"]
    az = meta["spine_angle"]
    floor = meta["floor"]
    high = floor[-1]
    top = meta["stairs"][0][-1][2]
    origin = spine[-1]

    def at(x, y, z):
        return (*station(origin, az, x, y), z)

    west = -(len(spine) - 1) * meta["pitch"]
    yield "west approach", at(west - 0.865, 0, 0.099), at(west - 0.538, 0, 0.099)
    yield "west step", at(west - 0.506, 0, 0.132), at(west - 0.193, 0, 0.132)
    for i, (p, q) in enumerate(pairwise(spine)):
        start = station(p, az, -0.19 if i == 0 else 0, 0)
        end = q if i != len(floor) - 1 else station(q, az, -0.765, 0)
        yield "long row", (*start, floor[i]), (*end, floor[i])
    yield "table access", at(-1.36, 0, high), at(-1.36, 1.502, high)
    yield "table access", at(-1.36, 1.502, top), at(-1.36, 1.989, top)
    yield "dining aisle", at(-1.36, 1.989, top), at(8.844, 1.989, top)

    for side, stairs in zip(
        ("south flight", "north flight"), meta["stairs"], strict=True
    ):
        # One reading along the inboard edge of the woodwork to the last riser.
        dx = stairs[-1][0] - origin[0]
        dy = stairs[-1][1] - origin[1]
        u, v = dx * cos(az) + dy * sin(az), dy * cos(az) - dx * sin(az)
        yield "east apron", at(8.844, 1.989, top), at(8.844, v, top)
        yield "east apron", at(8.844, v, top), at(u - 0.202, v, top)
        for p in stairs:
            yield (
                side,
                (*station(p, az, -0.187, 0), p[2]),
                (*station(p, az, 0.186, 0), p[2]),
            )
        foot = stairs[0]
        yield (
            side,
            (*station(foot, az, 0.256, 0), 0.103),
            (*station(foot, az, 2.01, 0), 0.103),
        )

    turn = meta["return_axis"]
    yield "main turn", at(-1.32, 0, high), (*turn[0], high)
    for i, (p, q) in enumerate(pairwise(turn)):
        z = meta["return_floor"][i]
        # The two end cuts through each curved riser are radial.
        inset = (
            0.135
            if meta["return_tangent"][i] != meta["return_tangent"][i + 1]
            else 0.003
        )
        ang = atan2(q[1] - p[1], q[0] - p[0])
        yield (
            "return",
            (*station(p, ang, inset, 0), z),
            (*station(q, ang, -inset, 0), z),
        )
    yield (
        "low step",
        (*station(turn[-1], az, 0.011, 0), 0.267),
        (*station(turn[-1], az, 0.317, 0), 0.267),
    )
    yield (
        "low step",
        (*station(turn[-1], az, 0.389, 0), 0.103),
        (*station(turn[-1], az, 0.951, 0), 0.103),
    )

    p, q = meta["south_walk"]
    yield (
        "west link",
        (*station(p, az, -0.61, 0), 0.099),
        (*station(p, az, -0.253, 0), 0.099),
    )
    yield (
        "west link",
        (*station(p, az, -0.205, 0), 0.168),
        (*station(p, az, -0.013, 0), 0.168),
    )
    yield "board walk", p, q
    for i, (a, b, c, d) in enumerate(meta["crossings"], 1):
        yield "board walk", a, b
        yield f"crossing {i}", b, c
        yield f"crossing {i}", (*c[:2], d[2]), d
    steps = meta["outer_steps"]
    ang = atan2(steps[1][1] - steps[0][1], steps[1][0] - steps[0][0])
    # Turn to meet the outer flight square-on before climbing it.
    bend = (*station(steps[0], ang, -0.722, 0), q[2])
    yield "east link", q, bend
    yield "east link", bend, (*station(steps[0], ang, -0.185, 0), q[2])
    for p in steps:
        yield (
            "east stairs",
            (*station(p, ang, -0.159, 0), p[2]),
            (*station(p, ang, 0.159, 0), p[2]),
        )
    mid = [(a + b) / 2 for a, b in zip(turn[2], turn[3], strict=True)]
    yield "board return", (*station(p, ang, 0.18, 0), high), (*mid, high)

    # Accessible strip between the north planting and the square tree pits.
    a, b = meta["alley"]["centre"]
    ang = atan2(b[1] - a[1], b[0] - a[0])
    length = hypot(b[0] - a[0], b[1] - a[1])
    slopes = [
        (-0.51, 0.1015),
        (0.855, 0.186),
        (length - 2.965, 0.186),
        (length - 1.6, 0.1015),
    ]
    for (lo, lz), (hi, hz) in pairwise(slopes):
        yield (
            "north walk",
            (*station(a, ang, lo, -4.306), lz),
            (*station(a, ang, hi, -4.306), hz),
        )


def samples(meta):
    for name, p, q in lines(meta):
        for x, y, z in sample(
            p, q, 0.409 if name in ("long row", "north walk") else 0.321
        ):
            yield name, x, y, z
