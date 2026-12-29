"""Playing surfaces in metres. Pigment wear survives a change in light.

Separate material IDs avoid imposing mowing stripes on grass elsewhere.
On natural turf, retain the megastructure of the ground scan but remove
its pale gravel tint. Paint stays in the linework, independent of mowing.
"""

from shaders import Graph, asset, rgb

CHIPS = dict(
    matchGrass="52752c",
    cinder="823a36",
    runOff="2b7060",
    playBlue="3b7479",
    acrylic="8b473f",
    laneRed="8c3b38",
    laneChalk="e3ded1",
    holdGreen="39704f",
    seatRed="af2639",
    seatRose="a42338",
    seatSky="24729b",
    seatApricot="e68934",
    claret="72233b",
    fieldPaint="d8d7c3",
    hydroClay="b76a58",
    shadeSkin="a2a8a8",
)
SURFACES = (
    "matchGrass",
    "cinder",
    "runOff",
    "playBlue",
    "acrylic",
    "laneRed",
    "holdGreen",
    "laneChalk",
)


def finish_pitch(m):
    """Specialise the basic shader inside the campus assembly only."""
    g = Graph(m.node_tree)
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    pos = next(n for n in m.node_tree.nodes if n.type == "NEW_GEOMETRY").outputs["Position"]
    base, rough, bump = surface(m.name, g, pos, bs)
    b = g.node("Bump", 220, -415)
    g.feed(b.inputs["Height"], bump[0])
    b.inputs["Strength"].default_value = bump[1]
    b.inputs["Distance"].default_value = bump[2]
    g.feed(bs.inputs["Normal"], b.outputs[0])
    if m.name == "laneChalk":
        base = g.mix(
            rgb("ddd7c3"), rgb("f0ede0"), g.noise(pos, 1.47, -1132, 900, "Paint weathering"), -250, 807
        )
        wet = g.tree.nodes["Wetness"].outputs[0]
        base = g.mix(base, (0.64, 0.62, 0.58, 1), wet, 18, 853, "MULTIPLY")
    g.feed(bs.inputs["Base Color"], base)
    g.feed(bs.inputs["Roughness"], rough)


def surface(key, g, position, bs):
    c = rgb(CHIPS[key])
    natural = key == "matchGrass"
    fine = g.noise(
        position, 184 if natural else 326, -1290, -550, "Blade tips" if natural else "Granules"
    )
    weathered = g.noise(position, 0.39, -1320, 876, "Oxidation")

    def bounds(x, low, hi, out0, out1, label, a, b):
        n = g.node("MapRange", a, b, label)
        for sock, q in zip(n.inputs, (x, low, hi, out0, out1)):
            g.feed(sock, q)
        return n.outputs[0]

    if natural:
        xyz = g.node("SeparateXYZ", -1530, 358)
        g.feed(xyz.inputs[0], position)
        tint = g.noise(position, 0.146, -1540, 1251, "Drainage")
        level = bounds(tint, 0.283, 0.694, 0.049, 0.94, "Soil moisture", -1220, 1212)
        grass = g.mix(rgb("3d5f25"), rgb("667e37"), level, -946, 1110)
        t = g.math(xyz.outputs["Y"], 0.6347, "MULTIPLY", -1322, 326)
        t = g.math(t, 0, "SINE", -1110, 330)
        t = bounds(t, -0.23, 0.23, 0.90, 1.018, "Direction of cut", -901, 316)
        grain = bounds(weathered, 0.342, 0.596, 0.847, 1.142, "Tufts", -991, 779)
        tint = g.mix(grass, grain, 0.764, -684, 976, "MULTIPLY")
        tint = g.mix(tint, t, 1, -420, 895, "MULTIPLY")
        v = g.vec(position, (0.16, 0.16, 0.16), -1547, 33)
        top = g.node("TexImage", -1132, -91, "Ground scan")
        top.image = asset("grass_path_2", "Displacement")
        g.feed(top.inputs[0], v)
        height = g.mix(top.outputs[0], fine, 0.31, -651, -400)
        small = bounds(height, 0.211, 0.649, 0.857, 1.179, "Clumps", -431, -247)
        base = g.mix(tint, small, 0.78, -170, 737, "MULTIPLY")
        bs.inputs["Sheen Weight"].default_value = 0.041
        bs.inputs["Specular IOR Level"].default_value = 0.173
        r = 0.86
    else:
        macro = g.noise(position, 0.083, -1418, 448, "Resurfacing")
        height = fine
        stain = bounds(macro, 0.281, 0.709, 0.72, 1.141, "Repair tone", -1041, 353)
        fade = bounds(weathered, 0.359, 0.712, 0.058, 0.416, "Faded pigment", -934, 809)
        tint = g.mix(
            c, rgb("ac6c56" if key in ("cinder", "acrylic", "laneRed") else "568b7b"), fade, -626, 768
        )
        base = g.mix(tint, stain, 0.883, -338, 716, "MULTIPLY")
        r = 0.759
        bs.inputs["Specular IOR Level"].default_value = 0.276
    # Mid-frequency colour survives the denoiser from the stand. Long
    # blades follow the mowing direction, rubber is roughly isotropic.
    q = g.vec(position, (1.0, 1.78 if natural else 1.0, 1), -1520, 1645)
    tufts = g.noise(
        q, 3.621 if natural else 7.236, -1280, 1639, "Small turf patches" if natural else "Pigment loss"
    )
    wear = bounds(
        tufts,
        0.312,
        0.71,
        0.751 if natural else 0.838,
        1.214 if natural else 1.125,
        "Rain wear",
        -1060,
        1678,
    )
    base = g.mix(base, wear, 0.83, -180, 1258, "MULTIPLY")
    wet = g.value("Wetness", -758, -844)
    mask = g.math(
        wet, bounds(weathered, 0.219, 0.612, 0.31, 0.944, "Wear", -791, -593), "MULTIPLY", -497, -694
    )
    wet_base = g.mix(base, (0.48, 0.472, 0.45, 1), mask, 138, 924, "MULTIPLY")
    g.feed(bs.inputs["Coat Weight"], g.math(mask, 0.054 if natural else 0.47, "MULTIPLY", 217, -652))
    rough = g.math(
        g.math(mask, -0.334 if natural else -0.591, "MULTIPLY", -230, -735), r, "ADD", 39, -438
    )
    return wet_base, rough, (height, 0.527 if natural else 0.386, 0.014 if natural else 0.0027)
