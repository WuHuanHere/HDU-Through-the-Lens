"""Tapered broadleaf shoots for the close-range campus shrubs.

Each branch terminates at a measured fraction of its local envelope. A mesh
carries both the hot and the shaded side of the same folded lamina. Local
detail is shared by all instances, including reflections.
"""

from math import cos, sin, sqrt, tau
from random import Random

from mesh import Kit

MODELS = ("Laurel", "Photinia", "Azalea", "Hedgerow", "Pittosporum")


def blade(b, p, beta, d, w, h, twist, bow, tone, vein):
    x, y, z = p
    u, v = cos(beta), sin(beta)
    side_x, side_y, side_z = -v * cos(twist), u * cos(twist), sin(twist)
    start = len(b.v)
    b.v.append(p)
    rib = [p]
    for j, (along, fat) in enumerate(
        ((0.145, 0.53), (0.349, 0.894), (0.586, 1.0), (0.775, 0.72), (0.922, 0.287))
    ):
        bend = bow * (along - along * along) * 4
        a = along * d
        cx = x + a * u - 0.084 * w * v * j / 4
        cy = y + a * v + 0.084 * w * u * j / 4
        cz = z + h * along + bend - 0.117 * d * along**4
        rib.append((cx, cy, cz))
        for k in (-1, 0, 1):
            r = w * fat * k
            b.v.append(
                (
                    cx + side_x * r,
                    cy + side_y * r,
                    cz + r * side_z + w * fat * abs(k) * (0.226 if along < 0.5 else 0.12),
                )
            )
    b.v.append((x + u * d - 0.083 * w * v, y + v * d + 0.083 * w * u, z + h - 0.116 * d))
    for k in range(2):
        a = start + 1 + k
        b.face((start, a, a + 1), tone)
        for i in range(4):
            b.face((a, a + 3, a + 4, a + 1), tone)
            a += 3
        b.face((a, start + 16, a + 1), tone)
    if vein:
        # A pale midrib has a physical width below a millimetre on the tip.
        n = len(b.v)
        for j, (x, y, z) in enumerate(rib):
            e = 0.00068 * (1.0 - j * 0.152)
            b.v.extend([(x + v * e, y - u * e, z + 0.00022), (x - v * e, y + u * e, z + 0.00022)])
            if j:
                b.face((n - 2, n, n + 1, n - 1), "glossBud")
            n += 2


def shoot(b, p, q, r, kind, lit):
    u = r.uniform
    n = 7 if kind == 2 else 9
    a = r.random() * tau
    b.rod(p, q, 0.0043, "bark", 4, 0.00173)
    for j in range(n):
        t = (j + 1) / n
        beta = a + j * 2.39996 + u(-0.34, 0.34)
        base = tuple(x + (y - x) * t for x, y in zip(p, q))
        length = u(0.088, 0.157) * [0.998, 1.108, 0.789, 0.618, 0.72][kind] * u(0.921, 1.094)
        h = length * u(-0.181, 0.67) * (1.051 if t > 0.58 else 0.84)
        width = length * u(0.153, 0.262)
        if kind == 1 and (lit and j > 5 or r.random() < 0.23):
            tone = r.choice(["stemRed", "leafRed", "rimRed", "wine"])
        elif kind == 2 and j == 6 and lit and r.random() < 0.241:
            tone = "bloom"
        else:
            tone = r.choice(
                [
                    "glossMid",
                    "glossLeaf",
                    "glossBud" if lit else "glossDark",
                    "glossLeaf" if lit else "glossDark",
                ]
            )
        blade(
            b,
            base,
            beta,
            length,
            width,
            h,
            u(-0.85, 0.78),
            u(-0.035, 0.162) * length,
            tone,
            lit and j > 6 and r.random() < 0.54,
        )


def clipped(b, r, kind):
    # Coplanar groups of outer shoots with radiused edges and recessed side branches.
    u = r.uniform
    for i in range(181):
        x = u(-0.52, 0.52)
        y = u(-0.325, 0.325)
        z = u(0.127, 0.659)
        a = r.random()
        if a < 0.38:
            z = u(0.565, 0.665)
        elif a < 0.84:
            y = (-1 if y < 0 else 1) * u(0.262, 0.329)
        else:
            x = (-1 if x < 0 else 1) * u(0.398, 0.527)
        p = (x * 0.667, y * 0.371, z * 0.691)
        b.rod((p[0] * 0.871, p[1] * 0.213, 0.037), p, 0.009, "bark", 4, 0.0039)
        for j in range(2):
            q = (x + u(-0.036, 0.036), y + u(-0.033, 0.033), z + u(-0.05, 0.062))
            shoot(b, p, q, r, kind, z > 0.443)


def shrub(kit, kind):
    r = Random(95186 + kind)
    u = r.uniform
    with kit.mesh("MASTER", MODELS[kind], smooth_sprays=True) as b:
        if kind == 3:
            clipped(b, r, kind)
            return
        # Fibonacci distribution around a low, gently irregular dome.
        n = 127 if kind != 4 else 191
        for i in range(n):
            beta = i * 2.39996 + u(-0.091, 0.091)
            elevation = (i + 0.66) / n
            radius = sqrt(1 - elevation**2) * u(0.864, 1.045)
            x, y = cos(beta) * radius, sin(beta) * radius
            z = 0.167 + elevation * u(0.761, 0.914)
            p = (x * 0.615, y * 0.615, z * 0.655)
            a = (x * 0.17, y * 0.17, 0.013)
            b.rod(a, p, u(0.009, 0.016), "bark", 5, 0.0062)
            b.rod((a[0], a[1], -0.034), a, 0.015, "bark", 5, 0.014)
            for j in range(4):
                along = 1 if j == 0 else u(0.71, 1.026)
                q = (
                    x * along + u(-0.112, 0.12),
                    y * along + u(-0.123, 0.137),
                    z * along + u(-0.129, 0.095),
                )
                shoot(b, p, q, r, kind, z > 0.47 and along > 0.75)


def restock(kit):
    # The compact public library keeps the same source meshes. Generate
    # replacements locally before the NPZ is written. Do not bake instances.
    reserve = Kit()
    for j in range(5):
        shrub(reserve, j)
    index = {
        name: i for i, (layer, name, props, mats) in enumerate(kit.info["objects"]) if layer == "MASTER"
    }
    for j, item in enumerate(reserve.info["objects"]):
        name = item[1]
        if name in index:
            i = index[name]
            kit.info["objects"][i] = item
        else:
            i = len(kit.info["objects"])
            kit.info["objects"].append(item)
        for c in "viof":
            kit.data[c + str(i)] = reserve.data[c + str(j)]
    print("LEAF", sum(len(a) for k, a in reserve.data.items() if k.startswith("v")), flush=True)
