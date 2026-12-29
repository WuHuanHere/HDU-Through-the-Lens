"""Tapered perennial climbers on the actual row of folded beams. All seasons
share the structure. Young shoots use the campus leaf atlas and its weather.
"""

from math import cos, hypot, pi, sin, tau
from random import Random

from vine_bays import BARK, BAYS, CANOPY, EVIDENCE, HALF, POST, between, floor


def axis_tube(b, line, radius, material, order=9):
    """Parallel-transport the fluted sections, with a shared ring at each joint."""
    from math import sqrt

    def unit(v):
        mag = sqrt(sum(a * a for a in v))
        return tuple(a / mag for a in v)

    def cross(a, c):
        return (
            a[1] * c[2] - a[2] * c[1],
            a[2] * c[0] - a[0] * c[2],
            a[0] * c[1] - a[1] * c[0],
        )

    prev = None
    first = len(b.v)
    for j, pt in enumerate(line):
        tangent = unit(
            tuple(
                q - p
                for p, q in zip(
                    line[max(0, j - 1)], line[min(j + 1, len(line) - 1)], strict=True
                )
            )
        )
        if prev is None:
            prev = (1.0, 0.0, 0.0) if abs(tangent[0]) < 0.82 else (0.0, 1.0, 0.0)
        across = unit(cross(tangent, prev))
        prev = cross(across, tangent)
        index = len(b.v)
        for i in range(order):
            a = tau * i / order
            r = radius[j] * (
                1 + 0.067 * sin(3 * a + 0.24 * j) + 0.035 * cos(5 * a - 0.12 * j)
            )
            b.v.append(
                tuple(
                    pt[k] + r * (prev[k] * cos(a) + across[k] * sin(a))
                    for k in range(3)
                )
            )
        if j:
            for k in range(order):
                a = index + k
                c = index + (k + 1) % order
                b.face([a - order, c - order, c, a], material)
    last = len(b.v)
    b.face(range(first + order - 1, first - 1, -1), material)
    b.face(range(last - order, last), material)


def parent(b, r, p, z, sign, thick):
    # Roots stay on the verge side of the square shafts. Avoid sweeping a
    # uniformly spaced helix around each identical column.
    n = 79 if thick else 51
    phase = r.uniform(0, tau)
    toe = r.choice((-1, 1)) * r.uniform(0.16, 0.42)
    lean = r.choice((-1, 1)) * r.uniform(0.28, 0.86)
    shoots = 4 if thick else r.choice((1, 1, 2))
    dx, dy = cos(p[2]), sin(p[2])
    leaders = []
    for k in range(shoots):
        phi = phase + tau * k / shoots
        radius = r.uniform(0.029, 0.056) if thick else r.uniform(0.012, 0.026)
        h = r.uniform(3.12, 3.36)
        run = []
        widths = []
        for i in range(n):
            t = i / (n - 1)
            ax = (
                toe * (1 - t) ** 3
                + lean * t**3
                + 0.073 * sin(4.8 * t + phase)
                + 0.054 * cos(17.2 * t + phi)
            )
            side = (
                0.307
                + 0.045 * sin(15 * t + phi)
                + 0.044 * sin(9 * t + phase)
                + 0.23 * (1 - t) ** 4
            )
            side += 0.091 * max(0, 1 - abs((t - 0.51) * 4))
            side -= min(1, max(0, (t - 0.83) / 0.17)) ** 1.4 * (0.42 + 0.098 * k)
            if thick:
                # Several old lianas twist together. Send the first one
                # around the post above the plinth, keeping the inner
                # clearance of the gallery and the seats below intact.
                f = max(0.0, min(1.0, (t * (z + h) - z - 0.502) / 1.97))
                turn = (1.0 if lean > 0 else -1.0) * tau * (f * f * (3 - 2 * f))
                az = turn + 0.36 * sin(phi + f * 11) + 0.27 * sin(f * 4.35)
                envelope = (POST * 0.5 + radius + 0.023 + 0.016 * k) / max(
                    abs(sin(az)), abs(cos(az))
                )
                mix = sin(pi * f) ** 0.34
                ax = ax * (1 - mix) + mix * (
                    sin(az) * envelope + 0.034 * sin(11 * f + phi)
                )
                side = side * (1 - mix) + mix * (
                    cos(az) * envelope + 0.024 * cos(11 * f + phi)
                )
            v = sign * (HALF + side)
            # The roots emerge from soil outside the raised skirt. The
            # first section must still reach grade at the high landing.
            run.append(
                (
                    p[0] + dx * ax - dy * v,
                    p[1] + dy * ax + dx * v,
                    -0.037 + (z + h + 0.037) * t,
                )
            )
            widths.append(radius * (1.08 - 0.709 * t**1.65))
        axis_tube(b, run, widths, BARK, 10 if thick else 7)
        leaders.append(run)
        for j in range(2 if thick else 1):
            root = run[r.randint(28, 40)]
            a = 1 if j else -1
            u = r.uniform(0.26, 0.63)
            branch = []
            for t in (q / 11 for q in range(12)):
                x = a * t * (u + 0.051 * sin(t * 10 + phi))
                y = sign * (0.072 * sin(7 * t + phase) - 0.457 * t * t)
                branch.append(
                    (
                        root[0] + dx * x - dy * y,
                        root[1] + dy * x + dx * y,
                        root[2] + t * (z + 3.02 - root[2]) + 0.096 * sin(7 * t),
                    )
                )
            axis_tube(b, branch, [0.01 - 0.00065 * i for i in range(12)], BARK, 5)
    return leaders


def canes(b, r, p, q, z, w, sign):
    """Crossing perennial stems on the open trellis, including fine laterals."""
    for j in range(9):
        a = r.uniform(-0.16, 0.797)
        end = r.uniform(0.19, 1.135)
        radius = r.uniform(0.006, 0.0189)
        phase = r.uniform(-pi, pi)
        pts = []
        for i in range(17):
            t = i / 16
            u = a + (end - a) * t + 0.09 * sin(t * 8.84 + phase)
            d = 0.043 + 1.734 * t + 0.092 * sin(t * 7.3 + phase)
            height = z + (w - z) * u + 3.49 - 0.396 * min(1.553, d)
            height += (
                0.064 * sin(phase + t * 13.47) + 0.029 * cos(33 * t) + 0.021 * j / 9
            )
            height -= 0.227 * max(0, (d - 1.52) * 4) ** 1.3
            pts.append((*between(p, q, u, d * sign), height))
        axis_tube(b, pts, [radius * (1 - 0.729 * i / 16) for i in range(17)], BARK, 5)
        if j % 3 == 0:
            for i in (5, 10, 13):
                origin = pts[i]
                theta = r.uniform(0, tau)
                dz = r.uniform(-0.202, 0.143)
                sprig = [
                    (
                        origin[0] + 0.401 * t * cos(theta) + 0.034 * sin(t * 8),
                        origin[1] + 0.283 * t * sin(theta) + 0.046 * sin(t * 11),
                        origin[2] + t * dz + 0.043 * sin(t * 13),
                    )
                    for t in (k / 8 for k in range(9))
                ]
                axis_tube(b, sprig, [0.005 - 0.0005 * k for k in range(9)], BARK, 4)


def winter_wood(kit):
    """Perennial canes are visible below the leaf sprays in C and D.

    Run each older cane across a half truss. Its local +Y goes from the
    ridge to the verge. Sprigs share the parent's actual junction. Every
    crossing is a stem with a cross-section, so light can pass between them.
    """
    for variant in range(5):
        r = Random(7309135 + variant)
        with kit.mesh("MASTER", f"Twining · {variant}", smooth_sprays=True) as b:
            for j in range(13):
                ax = r.uniform(-0.615, 0.615)
                dx = r.uniform(-0.61, 0.61) - ax
                phase = r.uniform(0, tau)
                shift = r.uniform(-0.034, 0.087)
                end = r.uniform(1.538, 1.972)
                curve = []
                for i in range(23):
                    t = i / 22
                    x = ax + dx * t + 0.113 * sin(t * 8 + phase)
                    y = -0.109 + t * (end + 0.109) + 0.055 * cos(12 * t + phase)
                    h = -0.385 * abs(y) + 0.071 * sin(14 * t + phase) + shift
                    if y > 1.62:
                        h -= (y - 1.62) ** 1.4
                    curve.append((x + 0.054 * sin(21 * t + phase), y, h))
                radius = r.uniform(0.0086, 0.022)
                widths = [radius * (1 - 0.689 * (i / 22) ** 2) for i in range(23)]
                axis_tube(b, curve, widths, BARK, 6)
                for i in (5, 10, 16, 19):
                    u, v, z = curve[i]
                    side = r.choice((-1, 1))
                    period = r.uniform(7.1, 14.4)
                    fall = r.uniform(0.077, 0.214) if i > 16 else 0.057
                    sprig = []
                    for k in range(12):
                        t = k / 11
                        a = t * period
                        sprig.append(
                            (
                                u + side * (0.433 * t + 0.047 * sin(a)),
                                v - 0.156 * t + 0.056 * sin(1.866 * a),
                                z + 0.059 * sin(0.836 * a) - fall * t * t,
                            )
                        )
                    axis_tube(
                        b, sprig, [0.0062 - 0.00042 * k for k in range(12)], BARK, 5
                    )
                if j % 3 == variant % 3:
                    # The silhouettes above the first gable in C show loops
                    # of old wood. Each cane rejoins the woody mat. Use a
                    # separate stream so the old scaffold is unchanged.
                    loop = Random(731919 + variant * 31 + j)
                    start, end = curve[1], curve[loop.randrange(6, 12)]
                    lift = loop.uniform(0.26, 0.57)
                    drift = loop.uniform(-0.505, 0.493)
                    arch = []
                    for n in range(21):
                        t = n / 20
                        u, v, w = (
                            p + t * (q - p) for p, q in zip(start, end, strict=True)
                        )
                        swell = sin(pi * t)
                        arch.append(
                            (
                                u + swell * (drift + 0.073 * cos(t * 12)),
                                v + swell * 0.093 * sin(t * 9),
                                w + swell * (lift + 0.051 * sin(t * 14)),
                            )
                        )
                    axis_tube(
                        b, arch, [0.0102 - 0.00032 * n for n in range(21)], BARK, 6
                    )
                    for n in (4, 11, 15):
                        x, y, z = arch[n]
                        run = loop.uniform(-0.466, 0.384)
                        tail = []
                        for k in range(11):
                            t = k / 10
                            tail.append(
                                (
                                    x + run * t + 0.039 * sin(t * 9),
                                    y + 0.24 * t + 0.056 * sin(t * 7),
                                    z + t * (0.349 - 0.422 * t + 0.084 * sin(t * 18)),
                                )
                            )
                        axis_tube(
                            b, tail, [0.0045 - 0.00033 * k for k in range(11)], BARK, 4
                        )


def trained(b, p, q, z, w, sign, leaders):
    """A fan of woody shoots near a mature plant. Preserve the free aisle."""
    r = Random(f"trained/73/{p[0]:.2f}/{p[1]:.2f}/{sign}")
    for j in range(8):
        theta = r.uniform(-pi, pi)
        end = r.uniform(0.22, 0.98)
        parent = leaders[j % len(leaders)]
        # Use an actual vertex centre on the verge side of the support.
        root = parent[r.randrange(12, 22)]
        h0 = root[2] - z
        curve = []
        for i in range(26):
            t = i / 25
            f = t**1.54 * end + 0.021 * sin(11.71 * t + theta)
            side = HALF + 0.241 - 0.411 * t**2
            side += 0.059 * sin(15.81 * t + theta)
            h = z + (w - z) * f + h0 + t * (3.076 - h0)
            h += 0.041 * sin(13.33 * t + theta)
            tip = (*between(p, q, f, sign * side), h)
            mix = min(1.0, 4 * t)
            curve.append(
                tuple(a + mix * (d - a) for a, d in zip(root, tip, strict=True))
            )
        axis_tube(b, curve, [0.019 * (1 - 0.028 * k) for k in range(26)], BARK, 7)
        for sample in (7, 13, 21):
            x, y, h = curve[sample]
            run = r.uniform(-0.383, 0.313)
            fine = []
            for i in range(14):
                t = i / 13
                u = run * t + 0.071 * sin(10 * t)
                v = 0.067 * sin(12.33 * t)
                fine.append(
                    (
                        x + u * cos(p[2]) - v * sin(p[2]),
                        y + v * cos(p[2]) + u * sin(p[2]),
                        h + t * (0.524 + 0.145 * sin(7 * t)),
                    )
                )
            axis_tube(b, fine, [0.007 - 0.00041 * k for k in range(14)], BARK, 5)


def span(kit, site, b, r, p, q, z, w, n):
    base = len(b.v)
    angle = p[2] + 0.5 * (q[2] - p[2]) + site.angle
    length = hypot(q[0] - p[0], q[1] - p[1])
    leaves = 0
    for sign in (-1, 1):
        sprouts = Random(f"arcade/73/{p[0]:.2f}/{p[1]:.2f}/{sign}")
        wood = Random(f"wood/73/{p[0]:.2f}/{p[1]:.2f}/{sign}")
        terminal = n >= 20 or p[1] < -5.2
        count = max(2, round(length / (0.558 if terminal else 0.861)))
        for j in range(count):
            t = (j + wood.uniform(0.334, 0.699)) / count
            point = site.world(*between(p, q, t))
            h = z + (w - z) * t + wood.uniform(3.409, 3.527)
            size = wood.uniform(0.936, 1.026)
            kit.instance(
                CANOPY,
                f"Twining · {wood.randrange(5)}",
                (*point, h),
                [wood.uniform(0.883, 1.116), size, size],
                site.angle
                + p[2]
                + t * (q[2] - p[2])
                + (pi if sign < 0 else 0)
                + wood.uniform(-0.094, 0.094),
                basis=EVIDENCE,
                bay=n,
            )
        canes(b, sprouts, p, q, z, w, sign)
        for j in range(4):
            phase = r.uniform(0, tau)
            lane = 0.19 + 0.375 * j
            curve = []
            for k in range(18):
                t = k / 17
                y = (
                    lane
                    + 0.114 * sin(6 * t + phase)
                    + 0.05 * sin(14 * t + sign + phase)
                )
                h = z + (w - z) * t + 3.525 - 0.399 * y + 0.041 * cos(9 * t + 2 * phase)
                curve.append((*between(p, q, t, y * sign), h))
            rad = r.uniform(0.0091, 0.022)
            axis_tube(b, curve, [rad * (1 - 0.29 * k / 17) for k in range(18)], BARK, 6)
            if j < 2:
                continue
            for k in range(r.randrange(1, 4)):
                start = r.choice(curve[2:-2])
                depth = r.uniform(0.209, 0.671)
                axis_tube(
                    b,
                    [
                        (
                            start[0] + 0.116 * sin(i * 0.52),
                            start[1] + 0.043 * sin(i * 0.83),
                            start[2] - i / 11 * depth,
                        )
                        for i in range(12)
                    ],
                    [0.0051 - 0.000316 * i for i in range(12)],
                    BARK,
                    5,
                )
        # The paired tendril templates sit on the ridge. Their local
        # slope and vertical level are scaled to the newly fitted frame.
        for j in range(round(length / 0.484)):
            t = (j + r.uniform(0.34, 0.66)) / round(length / 0.484)
            if r.random() < (0.29 if n in (6, 7, 9, 17, 18) else 0.125):
                continue
            x, y = site.world(*between(p, q, t))
            sz = r.uniform(0.782, 0.871)
            h = 3.524 + z + (w - z) * t + r.uniform(-0.042, 0.049) - 3.972 * sz
            kit.instance(
                CANOPY,
                f"Wisteria {r.randrange(6)}",
                (x, y, h),
                [r.uniform(0.74, 1.06), r.uniform(0.756, 0.884), sz],
                angle + (pi if sign < 0 else 0) + r.uniform(-0.044, 0.044),
                basis=EVIDENCE,
                bay=n,
            )
            leaves += 1
        # Leaves large enough to throw a silhouette over the eaves. The
        # first and last pairs in the east and the return are denser in B.
        # Keep the centre intermittently open to the sky in the long run.
        for j in range(3):
            if sprouts.random() < (0.09 if n >= 19 or p[1] < 0 else 0.336):
                continue
            t = (j + sprouts.uniform(0.16, 0.84)) / 3
            side = sprouts.uniform(0.472, 0.913)
            x, y = site.world(*between(p, q, t, sign * side))
            sz = sprouts.uniform(0.696, 0.887)
            height = (
                z + (w - z) * t + 3.576 - 0.397 * side + sprouts.uniform(-0.019, 0.233)
            )
            kit.instance(
                CANOPY,
                f"Wisteria {sprouts.randrange(6)}",
                (x, y, height - 3.972 * sz),
                [sprouts.uniform(0.809, 1.347), sprouts.uniform(0.67, 0.915), sz],
                angle + (pi if sign < 0 else 0) + sprouts.uniform(-0.386, 0.384),
                basis=EVIDENCE,
                bay=n,
            )
            leaves += 1
    site.roof.guide(b, base)
    return leaves


def crown(kit, site, p, z, offset, variant):
    """Layer short lateral shoots and fine woody tendrils over the terminal truss."""
    r = Random(732045 + variant)
    leaves = 0
    dx, dy = cos(p[2]), sin(p[2])
    with site.mesh(kit, CANOPY, f"藤梢 · 端架 {variant + 1}", smooth_sprays=True) as b:
        for sign in (-1, 1):
            for branch in range(10):
                a = r.uniform(-0.63, 0.022)
                end = r.uniform(0.05, 0.551)
                phase = r.uniform(0, tau)
                depth = r.uniform(0.031, 0.243)
                line = []
                for t in (i / 23 for i in range(24)):
                    along = offset * (a + t * (end - a) + 0.114 * sin(t * 10 + phase))
                    side = sign * (1.569 * (1 - t) + 0.08 * sin(t * 9.621))
                    h = (
                        z
                        + 3.492
                        - 0.384 * abs(side)
                        + 0.073 * sin(t * 11.77 + phase)
                        + depth
                    )
                    line.append(
                        (
                            p[0] + dx * along - dy * side,
                            p[1] + dy * along + dx * side,
                            h,
                        )
                    )
                axis_tube(b, line, [0.018 - 0.00064 * i for i in range(24)], BARK, 6)
                if branch % 2:
                    last = line[10]
                    for k in range(3):
                        phi = k * 2.399 + phase
                        shoot = [
                            (
                                last[0] + 0.195 * t * cos(phi) + 0.024 * sin(16 * t),
                                last[1] + 0.211 * t * sin(phi) + 0.044 * sin(10 * t),
                                last[2]
                                + 0.109 * t
                                - 0.346 * t * t
                                + 0.035 * sin(14 * t),
                            )
                            for t in (i / 14 for i in range(15))
                        ]
                        axis_tube(
                            b, shoot, [0.0053 - 0.00027 * i for i in range(15)], BARK, 5
                        )
                if branch < 6:
                    extent = 0.416 if branch % 2 else 0.042
                    along = offset * r.uniform(-0.446, 0.311)
                    x, y = site.world(
                        p[0] + dx * along - dy * extent * sign,
                        p[1] + dy * along + dx * extent * sign,
                    )
                    lift = r.uniform(0.66, 0.858)
                    angle = (
                        site.angle
                        + p[2]
                        + (pi if sign < 0 else 0)
                        + r.uniform(-0.227, 0.231)
                    )
                    h = z + 3.592 - 0.371 * extent + depth - 3.972 * lift
                    kit.instance(
                        CANOPY,
                        f"Wisteria {r.randrange(6)}",
                        (x, y, h),
                        [r.uniform(0.813, 1.296), 0.941, lift],
                        angle,
                        basis=EVIDENCE,
                        terminal=variant + 1,
                    )
                    leaves += 1
    return leaves


def grow(kit, site, alt):
    from vine_roof import Roof

    site.roof = Roof(site, alt)
    winter_wood(kit)
    r = Random(721738)
    count = 0
    long = [(site.x(i), 0, 0) for i in range(BAYS + 1)]
    for part, (axis, level) in enumerate(((long, floor), (site.arc, alt))):
        for group in range(0, len(axis), 5):
            with site.mesh(
                kit, CANOPY, f"老藤 · {part + 1} / {group // 5 + 1}", smooth_sprays=True
            ) as b:
                for i, p in enumerate(axis[group : group + 5], group):
                    z = level(i)
                    for sign in (-1, 1):
                        # Full platform on north at the east end. Only train a
                        # branch from below where an actual verge exists.
                        if (not part and sign > 0 and i > 19) or (
                            part and sign > 0 and i < 8
                        ):
                            continue
                        if (not part and i >= BAYS - 1 and sign < 0) or (
                            part and i == 0
                        ):
                            continue
                        if part and i == len(axis) - 1 and sign < 0:
                            continue
                        thick = (
                            i
                            in ((1, 6, 13, 18, 21) if sign < 0 else (2, 6, 10, 15, 18))
                        ) or (part and i == len(axis) - 1)
                        if r.random() < 0.45 or thick:
                            leaders = parent(b, r, p, z, sign, thick)
                            if thick and not part and i + 1 < len(axis):
                                trained(
                                    b, p, axis[i + 1], z, level(i + 1), sign, leaders
                                )
                    if i + 1 < len(axis):
                        count += span(
                            kit, site, b, r, p, axis[i + 1], z, level(i + 1), i
                        )
    for variant, (p, z, offset) in enumerate(
        (
            (long[-1], floor(BAYS), 1),
            (site.arc[-1], alt(len(site.arc) - 1), 1),
            (long[0], floor(0), -1),
        )
    ):
        count += crown(kit, site, p, z, offset, variant)
    return count - site.roof.train(kit)
