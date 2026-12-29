"""One procedural bay sequence in a local wall frame."""


def facade(b, wall, n, h, kind, rand, door):
    l = wall.length
    fh = h / n
    if l < 1:
        return
    dorm = kind == "dorm"
    curtain = kind in ("admin", "student", "hotel", "science", "canteen", "annex", "link")
    fin = kind == "fins"
    long = l >= 10
    wall.box(l * 0.5, 0.087, h - 0.19, l + 0.12, 0.54, 0.27, "cap")
    wall.box(l * 0.5, -0.01, h, l, 0.32, 0.73, "brick2" if long and not curtain else "white")
    wall.box(l * 0.5, 0.02, h + 0.71, l + 0.11, 0.48, 0.1, "steel")
    wall.box(l * 0.5, 0.042, 0.08, l, 0.16, 0.63, "granite")
    if l < 3.3:
        return
    if fin:
        if l < 5:
            return
        for z, height in ((0.7, 3.12), (4.2, 7.85), (12.42, 4.08), (17.02, 9.15)):
            wall.box(l / 2, 0.035, z, l - 0.21, 0.16, height, "glass2" if z != 12.42 else "reflect")
            wall.box(l / 2, 0.45, z - 0.28, l, 1.21, 0.46, "scarlet")
            count = max(2, round(l / 2.09))
            for i in range(count + 1):
                wall.box(
                    0.27 + i * (l - 0.54) / count,
                    0.47,
                    z,
                    0.52 if z != 12.42 else 0.083,
                    1.14 if z != 12.42 else 0.23,
                    height,
                    "brick" if z != 12.42 else "silver",
                )
            if height > 6:
                wall.box(l / 2, 0.5, z + height * 0.5, l, 1.14, 0.44, "brick")
        return
    if not long and kind == "school" and l > 5.7:
        wall.box(l * 0.23, 0.035, 0.78, l * 0.29, 0.22, h + 0.33, "reflect")
        for i in range(n):
            wall.box(l * 0.24, 0.162, i * fh + 0.77, l * 0.35, 0.31, 0.16, "white")
            wall.box(l * 0.78, 0.11, i * fh + fh * 0.67, l * 0.44, 0.16, 0.148, "cream")
        wall.box(l * 0.136, 0.193, 0.78, 0.113, 0.19, h + 0.33, "silver")
        wall.box(l * 0.34, 0.193, 0.78, 0.113, 0.19, h + 0.33, "silver")
        wall.box(l * 0.69, 0.08, h, l * 0.61, 0.42, 1.55, "brick")
        return
    margin = 0.53 if l > 6 else 0.23
    count = max(1, round((l - 2 * margin) / (3.83 if dorm else 3.65)))
    spacing = (l - 2 * margin) / count

    def bay(i):
        return margin + (i + 0.5) * spacing

    if long:
        for dx in [0.31, l - 0.31]:
            wall.box(dx, 0.098, 0.11, 0.44, 0.36, h - 0.18, "white" if kind == "school" else "brick2")
        for i in range(2, count, 2):
            wall.box(margin + i * spacing, 0.14, 0.1, 0.33, 0.42, h - 0.1, "cream")
        for dx in [l - 0.89] if l < 28 else [0.93, l - 0.92]:
            b.cyl(*wall.point(dx, 0.35), 0.08, h - 0.12, 0.076, "silver", 8)
            for j in range(n):
                b.cyl(*wall.point(dx, 0.35), j * fh + 0.36, 0.12, 0.10, "zinc", 8)
    for j in range(n):
        z = fh * j
        head = z + fh - 0.46
        sill = z + (0.92 if not curtain else 0.58)
        if long:
            wall.box(
                l * 0.5,
                0.122,
                z + fh - 0.28,
                l + 0.05,
                0.51,
                0.26,
                "white" if kind != "admin" else "silver",
            )
            if curtain:
                wall.box(l * 0.5, 0.07, z + 0.21, l - 0.53, 0.165, 0.47, "steel")
        for i in range(count):
            x = bay(i)
            if i == count // 2 and door and j == 0:
                w = min(spacing - 0.25, 3.3)
                wall.box(x, 0.11, 0.12, w, 0.34, 3.03, "glass")
                for dx in [-0.46, 0, 0.46]:
                    wall.box(x + dx * w, 0.31, 0.11, 0.083, 0.135, 3.08, "silver")
                wall.box(x, 0.314, 2.53, w, 0.146, 0.101, "silver")
                for dx in [-0.158, 0.158]:
                    wall.box(x + dx, 0.48, 1.03, 0.048, 0.048, 0.72, "gold")
                for k in range(3):
                    wall.box(
                        x,
                        0.97 - 0.28 * k,
                        0.07 + k * 0.113,
                        w + 1.3 - k * 0.23,
                        2.06 - 0.56 * k,
                        0.12,
                        "granite",
                    )
                wall.box(x, 1.15, 3.24, w + 1.57, 2.61, 0.202, "steel")
                for dx in [-1, 1]:
                    b.rod(
                        (*wall.point(x + dx * w * 0.45, 2.4), 3.33),
                        (*wall.point(x + dx * w * 0.45, 0), 4.29),
                        0.028,
                        "silver",
                    )
                continue
            w = spacing * (0.58 if dorm else 0.93 if curtain else 0.76)
            if j == n - 1 and kind == "school":
                w = spacing * 0.91
            glaze = rand.choices(["glass", "glass2", "glass3", "lit"], weights=[33, 22, 23, 22])[0]
            wall.box(x, 0.038, sill, w, 0.11, head - sill, glaze)
            if not dorm and rand.random() < 0.41:
                wall.box(
                    x - w * 0.246,
                    0.105,
                    sill + 0.194,
                    w * 0.46,
                    0.025,
                    head - sill - 0.83,
                    rand.choice(["glass2", "reflect", "glass3"]),
                )
            if not curtain:
                wall.box(x, 0.134, sill - 0.115, w + 0.27, 0.378, 0.151, "cream")
            wall.box(
                x, 0.108, head - 0.021, w + 0.11, 0.213, 0.104, "white" if not curtain else "steel"
            )
            for dx in (-0.5, 0, 0.5):
                wall.box(
                    x + dx * w, 0.113, sill, 0.085, 0.188, head - sill, "silver" if curtain else "cream"
                )
            wall.box(x, 0.133, head - 0.56, w, 0.152, 0.069, "silver" if curtain else "cream")
            if dorm:
                wall.box(x, 0.39, z + 0.028, w + 0.38, 0.84, 0.143, "cap")
                for dz in [0.54, 0.97]:
                    wall.box(x, 0.788, z + dz, w + 0.3, 0.052, 0.058, "zinc")
                for dx in [-0.48, -0.24, 0, 0.24, 0.48]:
                    wall.box(x + dx * (w + 0.27), 0.77, z + 0.15, 0.049, 0.052, 0.85, "silver")
            if (dorm or kind == "school") and i % 2 == 1 and j > 0 and rand.random() < 0.54:
                wall.box(x - w * 0.49, 0.292, sill - 0.78, 0.78, 0.44, 0.51, "tile")
                wall.box(x - w * 0.49, 0.52, sill - 0.71, 0.61, 0.017, 0.34, "zinc")
                if abs(wall.p[0]) < 180 and wall.p[1] < 540:
                    for k in range(5):
                        wall.box(
                            x - w * 0.49, 0.537, sill - 0.69 + k * 0.067, 0.606, 0.022, 0.019, "silver"
                        )
