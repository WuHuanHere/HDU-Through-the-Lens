"""Instanced three-dimensional crowns inferred from the November canopy at Xuelin St.
Species names are shape references only. No tree-level inventory is available.
"""

from math import cos, sin, tau
from random import Random

# Summer and late autumn endpoints. Use different colours on sun shoots, inner foliage and tips.
PALETTE = {
    "plumDark": ("39212f", "34202c"),
    "plumLeaf": ("633344", "512c3a"),
    "plumTip": ("823b4b", "743343"),
    "stemRed": ("416130", "663632"),
    "rimRed": ("769548", "ac4b38"),
    "leafRed": ("54763c", "882d26"),
    "oldRed": ("3e5433", "542d34"),
    "rimFan": ("afbd4b", "d6b438"),
    "stemFan": ("6e852e", "938528"),
    "leafFan": ("899d35", "c1a230"),
    "glossDark": ("244331", "273d2c"),
    "glossBud": ("779438", "788539"),
    "glossMid": ("406729", "3b592c"),
    "glossLeaf": ("4c7938", "456534"),
}
TINTS = {
    "Camphor": ("glossDark", "glossMid", "glossLeaf", "glossBud"),
    "Maple": ("oldRed", "stemRed", "leafRed", "rimRed"),
    "Ginkgo": ("stemFan", "stemFan", "leafFan", "rimFan"),
}


def sprig(b, k, p, a, length, twist, lift, tone, dense=False):
    """Simple folded, lobed and fanned leaf shapes. Petioles follow the supporting shoot."""
    u, v = cos(a), sin(a)
    h = length
    r = 0.078 * cos(twist)
    z = 0.077 * sin(twist)
    if k == "Camphor" and not dense:
        from botany import leaf

        leaf(b, p, a, h, h * 0.217, lift, tone)
        return

    def at(d, w, dz):
        return (
            p[0] + u * h * d - v * w * r,
            p[1] + v * h * d + u * w * r,
            p[2] + dz * h + lift * d + w * z,
        )

    start = len(b.v)
    if dense and k == "Camphor":
        b.v.extend(
            [
                p,
                at(0.291, -0.581, 0.093),
                at(0.627, -0.711, 0.177),
                at(1, 0, 0.024),
                at(0.546, 0.697, 0.081),
                at(0.284, 0.53, 0.122),
                at(0.521, 0, 0.159),
            ]
        )
        for order in [(0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6), (5, 0, 6)]:
            b.face([start + i for i in order], tone)
    elif dense and k == "Maple":
        b.v.extend(
            [
                p,
                at(0.262, -0.687, 0.081),
                at(0.462, -0.492, 0.157),
                at(0.703, -0.918, 0.175),
                at(0.654, -0.289, 0.054),
                at(1.124, 0, 0.142),
                at(0.69, 0.316, 0.037),
                at(0.672, 0.879, 0.205),
                at(0.454, 0.455, 0.044),
                at(0.29, 0.696, 0.173),
                at(0.448, 0, 0.115),
            ]
        )
        for k0 in range(10):
            b.face((start + k0, start + (k0 + 1) % 10, start + 10), tone)
    elif k == "Ginkgo":
        b.v.extend(
            [
                p,
                at(0.821, -0.774, 0.12),
                at(1.0, -0.096, 0.015),
                at(0.989, 0.182, 0.192),
                at(0.770, 0.753, 0.041),
            ]
        )
        for l in (1, 2, 3):
            b.face((start, start + l, start + l + 1), tone)
    else:
        b.v.extend(
            [
                p,
                at(0.49, -0.803, 0.159),
                at(0.672, -0.254, 0.044),
                at(1.10, 0, 0.126),
                at(0.651, 0.271, -0.03),
                at(0.523, 0.774, 0.139),
            ]
        )
        for l in (1, 2, 3, 4):
            b.face((start, start + l, start + l + 1), tone)


def move(p, a, d, z):
    return (p[0] + d * cos(a), p[1] + d * sin(a), p[2] + z)


def along(p, q, t):
    return tuple(u + (v - u) * t for u, v in zip(p, q))


def trunk(b, r, height, base, diam):
    bark = "bark"
    for i in range(9):
        a = tau * i / 9 + r.uniform(-0.085, 0.085)
        mid = move((0, 0, 0.176), a, diam * 0.72, -0.088)
        b.rod((0, 0, 0.32), mid, 0.125, bark, 10, 0.074)
        b.rod(mid, move(mid, a, 0.327, -0.143), 0.073, bark, 8, 0.013)
    p = (0, 0, -0.08)
    lean = r.uniform(0, tau)
    path = [p]
    for j in range(1, 12):
        h = (0.26, 1.25, base * 0.76)[j - 1] if j <= 3 else base + (height - base) * (j - 4) / 7
        q = move((0, 0, h), lean + 0.384 * sin(1.32 * j), 0.018 * h * (1 + 0.65 * sin(j)), 0)
        d = diam * 0.5

        def width(l):
            return d * max(0.117, (1.04 - l * 0.083) ** 0.95) * (1.32 if l == 0 else 1)

        b.rod(p, q, width(j - 1), bark, 14, width(j))
        path.append(q)
        p = q
    return path


def tree(kit, kind, variant):
    r = Random(227 + 171 * variant + 19 * list(TINTS).index(kind))
    u = r.uniform
    dense = getattr(kit, "info", {}).get("edition", 0) >= 27
    tall = kind == "Ginkgo"
    rounded = kind == "Camphor"
    height = 11.391 if tall else 9.133 if rounded else 8.84
    span = 3.741 if rounded else 2.119 if tall else 2.489
    base = 2.838 if rounded else 2.654
    diam = 0.389 if rounded else 0.285
    mats = TINTS[kind]
    main_count = 26 if not rounded else 24
    if dense and kind != "Ginkgo":
        main_count = 33 if rounded else 31
    with kit.mesh("MASTER", f"{kind} {variant}") as b:
        path = trunk(b, r, height, base, diam)
        crown=None
        if getattr(kit, "info", {}).get("edition", 0)>=70:
            from boughs import Crown
            crown=Crown(b,kind,variant)
        for i in range(main_count):
            t = (i + 0.67) / main_count
            j = 4 + int(t * 7)
            p = along(path[j], path[j + 1], t * 7 % 1)
            a = 2.399963 * i + u(-0.295, 0.295)
            radius = (
                span
                * (
                    (1 - t) ** 0.626
                    if tall
                    else (0.918 - 0.65 * t**2 if rounded else 0.978 - 0.745 * t)
                )
                * u(0.6, 1.024)
            )
            rise = u(0.632, 1.724) * (1 if t < 0.87 else 0.34)
            mid = move(p, a + 0.186, radius * 0.39, rise * 0.61)
            q = move(p, a, radius, rise)
            thick = (0.06 if not rounded else 0.095) * (1.14 - 0.735 * t)
            if crown:
                branch=crown.sweep(p,mid,q,(thick,thick*.691,.017),large=True)
            else:
                b.rod(p, mid, thick, "bark", 9, thick * 0.71)
                b.rod(mid, q, thick * 0.733, "bark", 7, 0.021)
            # Irregular sprays toward the sky, with weaker pendant shoots below.
            for j in range(7 if rounded else 6):
                point_on_branch=0.24 + 0.759 * j / (6 if rounded else 5)
                d = branch(point_on_branch) if crown else along(mid, q, point_on_branch)
                direction = a + (-1) ** j * (1.64 - 0.184 * j) + u(-0.375, 0.375)
                l = (1 if rounded else 0.77) * u(0.59, 1.356)
                h = u(-0.383, 0.947) if j < 5 else u(0.584, 1.484)
                elbow = move(d, direction - 0.12, l * 0.53, h * 0.348)
                outer = move(d, direction, l, h)
                if crown:
                    spray_axis=crown.sweep(d,elbow,outer,(.0238,.0158,.0076))
                else:
                    b.rod(d, elbow, 0.029, "bark", 6, 0.019)
                    b.rod(elbow, outer, 0.02, "bark", 5, 0.009)
                for twig in range(6):
                    v = direction + twig * 2.42 + u(-0.383, 0.383)
                    ratio=u(0.046,1.)
                    q0 = spray_axis(ratio) if crown else along(elbow, outer, ratio)
                    spread = (1 if rounded else 0.8) * u(0.197, 0.655)
                    end = move(q0, v, spread, u(-0.196, 0.441))
                    b.rod(q0, end, 0.012, "bark", 4, 0.0042)
                    for spray in range(4):
                        a0 = v + (-1) ** spray * u(0.463, 1.293)
                        beg = along(q0, end, (spray + 0.74) / 4)
                        li = u(0.184, 0.389)
                        # Slightly elevated leaves on the outside of the crown.
                        top = move(beg, a0, li, u(-0.175, 0.34))
                        b.rod(beg, top, 0.0045, "bark", 3, 0.001)
                        d0 = r.random()
                        tint = 0 if d0 < 0.16 else 1 if d0 < 0.511 else 2 if d0 < 0.922 else 3
                        for m in range(6 if rounded else 4):
                            ratio = (m + 0.77) / (6 if rounded else 4)
                            point = along(beg, top, ratio)
                            angle = a0 + (-1) ** m * u(0.65, 1.471)
                            ang = u(-0.78, 0.82)
                            h = u(0.112, 0.196) if rounded else u(0.094, 0.157)
                            color = mats[tint if r.random() < 0.77 else min(tint + 1, 3)]
                            sprig(
                                b,
                                kind,
                                point,
                                angle,
                                h * (1.16 if dense and not tall else 1),
                                ang,
                                u(-0.085, 0.072),
                                color,
                                dense,
                            )


def masters(kit):
    for k in TINTS:
        for seed in range(2):
            tree(kit, k, seed)


def material(key, edition=26):
    """Reference tones can be switched without altering prisms, lighting or weather."""
    import bpy
    from shaders import Graph, rgb

    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    summer, autumn = [rgb(k) for k in PALETTE[key]]
    if edition >= 27:
        pigment = {
            "rimRed": "a44a41",
            "stemRed": "634140",
            "leafRed": "772f30",
            "oldRed": "512834",
            "leafFan": "b4a646",
            "rimFan": "ceb737",
            "glossLeaf": "426938",
            "glossBud": "6c8438",
        }
        autumn = rgb(pigment.get(key, PALETTE[key][1]))
    mat.diffuse_color = autumn
    mat["fall_rgb"] = autumn
    mat["summer_rgb"] = summer
    t = mat.node_tree
    t.nodes.clear()
    g = Graph(t)
    info = g.node("ObjectInfo", -1280, 460)
    season = g.value("Autumn", -1290, 90)
    season.default_value = 1
    base = g.mix(summer, autumn, season, -1040, 290)
    base = g.mix(base, (0.71, 0.74, 0.54, 1), info.outputs["Random"], -759, 295, "MULTIPLY")
    geo = g.node("NewGeometry", -1240, 963)
    variation = g.noise(geo.outputs["Position"], 1.13, -989, 1011, "Shoot variation")
    base = g.mix(base, g.math(variation, 1.857, "MULTIPLY", -668, 836), 0.397, -399, 415, "MULTIPLY")
    bs = g.node("BsdfPrincipled", -65, 132, "Waxy cuticle")
    g.feed(bs.inputs["Base Color"], base)
    bs.inputs["Specular IOR Level"].default_value = 0.227
    bs.inputs["Roughness"].default_value = 0.463 if key.startswith("gloss") else 0.63
    tr = g.node("BsdfTranslucent", -68, 508)
    g.feed(tr.inputs[0], base)
    mix = g.node("MixShader", 302, 432)
    mix.inputs[0].default_value = 0.193 if key.startswith("gloss") else 0.291
    g.feed(mix.inputs[1], bs.outputs[0])
    g.feed(mix.inputs[2], tr.outputs[0])
    out = g.node("OutputMaterial", 579, 441)
    g.feed(out.inputs[0], mix.outputs[0])
    return mat
