"""Wettable resin paint, divided concrete and slate. PBR maps from the shared library."""

from shaders import Graph, material, rgb

COURSES = {
    "yardstone": ("path", "72706b", 0.712),
    "blackfelt": ("road", "2c2929", 0.96),
    "cycle": ("road", "318da9", 0.86),
    "islet": ("road", "32537a", 0.72),
    "foot": ("path", "b4aea8", 0.43),
    "kerb": ("granite", "99958e", 0.44),
    "mastic": ("road", "373637", 0.65),
    "coldpaint": ("road", "d6d5ca", 0.934),
}


def finish(key):
    parent, tint, coverage = COURSES[key]
    m = material(parent).copy()
    m.name = key
    m.diffuse_color = rgb(tint)
    t = m.node_tree
    g = Graph(t)
    bs = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    geo = next(n for n in t.nodes if n.type == "NEW_GEOMETRY")
    p = geo.outputs["Position"]
    src = bs.inputs["Base Color"].links[0].from_socket
    aged = g.noise(p, 1.67, -1420, 1740, "Wear")
    grit = g.noise(p, 67.1, -1420, 1374, "Aggregate")
    streaks = g.math(aged, g.math(grit, 0.56, "MULTIPLY", -1150, 1380), "ADD", -930, 1660)
    scale = g.node("MapRange", -730, 1540, "Pigment remaining")
    g.feed(scale.inputs[0], streaks)
    for i, v in enumerate((0.489, 0.775, 0.19 * coverage, coverage), 1):
        scale.inputs[i].default_value = v
    base = g.mix(rgb(tint), g.math(grit, 1.81, "MULTIPLY", -649, 1240), 0.53, -397, 1320, "MULTIPLY")
    base = g.mix(base, g.math(aged, 1.8, "MULTIPLY", -356, 1701), 0.39, -164, 1450, "MULTIPLY")
    wet = t.nodes["Wetness"].outputs[0]
    base = g.mix(base, (0.54, 0.61, 0.69, 1), wet, 70, 1430, "MULTIPLY")
    base = g.mix(src, base, scale.outputs[0], 345, 1370)
    if key == "foot":
        # Joint mask aligned to the street. Slight wear along the tile edges.
        vec = g.vec(p, (1 / 0.647, 1 / 0.322, 0), -1210, 2150)
        sp = g.node("SeparateXYZ", -975, 2220)
        g.feed(sp.inputs[0], vec)
        mx = [
            g.math(g.math(x, 0, "FRACT", -748, 2240 + i * 173), t0, "LESS_THAN", -552, 2240 + i * 173)
            for i, (x, t0) in enumerate(zip(list(sp.outputs)[:2], (0.014, 0.025)))
        ]
        seam = g.math(*mx, "MAXIMUM", -305, 2215)
        base = g.mix(base, (0.31, 0.29, 0.30, 1), seam, 569, 1594, "MULTIPLY")
        bump = g.node("Bump", 307, 1968, "Recessed joints")
        g.feed(bump.inputs["Normal"], bs.inputs["Normal"].links[0].from_socket)
        g.feed(bump.inputs["Height"], seam)
        bump.invert = True
        bump.inputs["Strength"].default_value = 0.612
        bump.inputs["Distance"].default_value = 0.006
        g.feed(bs.inputs["Normal"], bump.outputs[0])
    g.feed(bs.inputs["Base Color"], base)
    return m
