"""South side of No. 2. Real openings in the two volumes facing the gate.

Keep the registered outer wall and sill pitches. Reveals, ventilation, shades
and the first 1.8 m of classroom depth are inferred, not an interior survey.
All dimensions and secondary details are tied to the bay, never to a lens.
"""

from collections import defaultdict
from math import ceil, cos, sin, tau
from random import Random

from academic_bays import RED
from academic_parts import FRAME, WHITE

DEPTH = 1.82
PANE = "classGlass"


def shade(s, r, u, v, z, top, cloth):
    """Pinched top, widening folds and a loose lower hem."""
    width = v - u
    if width <= 0.03:
        return
    n = max(2, ceil(width / 0.172))
    phase = r.uniform(0, tau)
    bias = r.uniform(-0.024, 0.024)
    rows = []
    for i in range(n * 6 + 1):
        f = i / (n * 6)
        row = []
        for t in (0, 0.4, 1):
            run = tau * f * n + phase + 0.24 * sin(7 * f + t)
            x = u + width * f + (1 - t) * bias
            y = -0.351 + (0.032 + 0.016 * t) * cos(run) + 0.016 * sin(8 * f + 1.2 * t)
            h = z + (top - z) * t + (1 - t) * (0.018 * sin(run) + 0.024 * sin(9 * f))
            row.append((*s.point(x, y), h))
        if rows:
            a = rows[-1]
            for j in (0, 1):
                s.b.poly([a[j], row[j], row[j + 1], a[j + 1]], cloth)
        rows.append(row)


def transom(s, x, bottom, w, h, angle):
    """A top-hung vent, with its glazing and frame rotated together."""
    start = len(s.b.v)
    top = bottom + h
    for k in (-1, 1):
        s.box(x + k * (w / 2 - 0.014), -0.028, bottom, 0.028, 0.044, h, "alloy")
    for v in (bottom, top - 0.027):
        s.box(x, -0.027, v, w, 0.049, 0.027, FRAME)
    s.box(x, -0.028, bottom + 0.019, w - 0.044, 0.012, h - 0.035, PANE)
    # Both measured walls face south. Rotation about local X, top edge fixed.
    pivot = s.point(x, -0.028)[1]
    for i in range(start, len(s.b.v)):
        a, y, z = s.b.v[i]
        d = y - pivot
        dz = z - top
        s.b.v[i] = (
            a,
            pivot + d * cos(angle) + dz * sin(angle),
            top + dz * cos(angle) - d * sin(angle),
        )


def room(s, params, counters):
    x, z, w, h, n, head, tints = params
    r = Random(f"{s.p[1]:.3f}/{x:.4f}/{z:.4f}")
    left, right = x - w / 2, x + w / 2
    upper = z + h
    line = upper - head
    pitch = w / n
    # Painted rear surface, warm desktop and a shallow ceiling return. The
    # reveal sides reach all the way back so that no exterior brick leaks in.
    s.box(x, -DEPTH + 0.022, z, w, 0.059, h, "soffit")
    s.box(x, -1.049, z, w, DEPTH - 0.254, 0.023, "railgrey")
    s.box(x, -1.049, upper - 0.019, w, DEPTH - 0.254, 0.027, "linen")
    for a in (left, right):
        s.box(a, -1.04, z, 0.043, 1.568, h, "soffit")
    if "lit" in tints:
        s.box(x, -1.016, upper - 0.105, w * 0.741, 0.351, 0.068, "lit")
        counters["lamps"] += 1
    if r.random() > 0.33:
        s.box(x, -1.235, z + 0.137, w - 0.109, 0.493, 0.054, "timber")
        for j in range(1 + int(w // 1.45)):
            u = x + r.uniform(-0.419, 0.419) * w
            s.box(u, -1.463, z + 0.193, 0.327, 0.051, r.uniform(0.18, 0.31), "railgrey")
    # Drawn to different widths. Several rooms have clear openings, others
    # have one continuous roller blind, not a new fabric per small sheet.
    colour = r.choice(["linen", "canvas", "linen", "mistcoat"])
    setting = r.random()
    if setting < 0.68:
        width = r.uniform(0.12, 0.68) if setting > 0.16 else r.uniform(0.72, 0.925)
        if n > 4:
            width *= 0.72
        mode = r.uniform(0.08, 0.92)
        low = z + r.uniform(0.058, 0.141)
        shade(s, r, left, left + w * width * mode, low, upper - 0.02, colour)
        shade(s, r, right - w * width * (1 - mode), right, low, upper - 0.02, colour)
        counters["curtains"] += 1
    elif setting < 0.805:
        for j in range(0, n, 2):
            a = left + j * pitch
            ww = min(2, n - j) * pitch
            yl = z + h * r.uniform(0.12, 0.59)
            s.box(a + ww / 2, -0.337, yl, ww - 0.031, 0.011, upper - yl, colour)
            s.box(a + ww / 2, -0.338, yl, ww - 0.019, 0.018, 0.027, "alloy")
        counters["rollers"] += 1

    # The frame sits behind the outer face, gasket behind the frame. The
    # headlight catches a different strip of sky when it is open.
    for a in (left, right):
        s.box(a, -0.016, z - 0.016, 0.081, 0.174, h + 0.037, FRAME)
    for ht, thick in [(z, 0.073), (line - 0.035, 0.069), (upper - 0.071, 0.071)]:
        s.box(x, -0.014, ht, w, 0.146, thick, FRAME)
    for j in range(1, n):
        s.box(left + j * pitch, -0.011, z, 0.068, 0.139, h, FRAME)
    for j in range(n):
        u = left + (j + 0.5) * pitch
        lower = z + 0.063
        length = line - lower - 0.028
        depth = -0.082 + 0.042 * (j % 2)
        for side in (-1, 1):
            s.box(
                u + side * (pitch / 2 - 0.042),
                depth + 0.024,
                lower,
                0.019,
                0.04,
                length,
                "railgrey",
            )
        s.box(u, depth, lower, pitch - 0.052, 0.014, length, PANE)
        if j % 2:
            s.box(
                u - pitch / 2 + 0.063,
                -0.009,
                lower + 0.557,
                0.031,
                0.028,
                0.153,
                "silver",
            )
        angle = (
            r.uniform(0.159, 0.412) if r.random() < 0.164 else r.uniform(-0.004, 0.011)
        )
        transom(s, u, line + 0.031, pitch - 0.062, head - 0.094, angle)
        counters["vents"] += int(angle > 0.1)
        counters["lights"] += 1
    s.box(x, 0.012, z - 0.079, w + 0.166, 0.465, 0.082, "alloy")
    s.box(x, 0.244, z - 0.101, w + 0.159, 0.036, 0.076, "railgrey")
    s.box(x, 0.054, upper, w + 0.141, 0.331, 0.036, WHITE)
    counters["rooms"] += 1


def facade(s, shape, bottom, band, top, lights):
    """Partition the masonry into disjoint piers, lintels and spandrels."""
    x0, y0, x1, y1 = shape.bounds
    assert s.u == 1 and s.v == 0 and y0 == s.p[1] and y1 - y0 > DEPTH
    left = x0 - s.p[0]
    right = x1 - s.p[0]
    st = defaultdict(int)
    b = s.b
    b.box(
        (x1 + x0) / 2,
        (y0 + DEPTH + y1) / 2,
        bottom,
        x1 - x0,
        y1 - y0 - DEPTH,
        top - bottom,
        RED,
    )

    def block(lo, hi, a, c):
        assert hi >= lo and c >= a
        if hi - lo < 1e-5 or c - a < 1e-5:
            return
        mid = (lo + hi) / 2
        s.box(mid, -DEPTH / 2, a, hi - lo, DEPTH, c - a, RED)
        if c > band:
            s.box(mid, 0.049, max(band, a), hi - lo, 0.118, c - max(band, a), WHITE)

    rows = defaultdict(list)
    for x, z, w, h, *_ in lights:
        rows[(z, z + h)].append((x - w / 2, x + w / 2))
    last = bottom
    for (a, c), intervals in sorted(rows.items()):
        block(left, right, last, a)
        end = left
        for lo, hi in sorted(intervals):
            block(end, lo, a, c)
            end = hi
        block(end, right, a, c)
        last = c
    block(left, right, last, top)
    # Separate editable mesh for the assemblies within each registered wing.
    group, label, tags = b.item
    with b.kit.mesh(
        group,
        label + " · 窗内",
        host=tags["host"],
        classroom=True,
        basis="0059/0070 window rows. Interior depth, cloth and opening angles inferred.",
    ) as interior:
        side = interior.frame(s.p, s.point(s.length, 0))
        for lightspec in lights:
            room(side, lightspec, st)
    assert st["rooms"] == len(lights) and st["vents"] > 0
    b.kit.info.setdefault("classrooms", {})[label] = {**st, "depth_m": DEPTH}
