"""Window grouping by wall orientation and height. Lamps use the shared night key."""

import bpy
from shaders import Graph, rgb

OPAQUE = {
    "ivoryCity": "dedbd3",
    "stoneCity": "b8b5b2",
    "sandCity": "c3ab8e",
    "blueCity": "909fa6",
    "ashCity": "878687",
    "clayCity": "a75d43",
    "mediaInk": "293443",
    "studioYellow": "f4c321",
    "oxblood": "642442",
}
PANE = {
    "courtGlass": "485668",
    "frostGlass": "78868c",
    "blueWindow": "435865",
    "mistWindow": "758488",
    "inkWindow": "243447",
}


def finish(key):
    tint = rgb((PANE | OPAQUE)[key])
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.diffuse_color = tint
    t = m.node_tree
    t.nodes.clear()
    g = Graph(t)
    pos = g.node("NewGeometry", -2300, 950)
    p = pos.outputs["Position"]
    base = g.mix(
        tint,
        (0.817, 0.801, 0.765, 1),
        g.node("ObjectInfo", -1021, 1124).outputs["Random"],
        -797,
        1025,
        "MULTIPLY",
    )
    bs = g.node("BsdfPrincipled", 584, 510)
    if key in OPAQUE:
        grit = g.noise(p, 0.431, -1162, 721, "Patina")
        base = g.mix(base, g.math(grit, 1.95, "MULTIPLY", -771, 646), 0.235, 35, 631, "MULTIPLY")
        bs.inputs["Roughness"].default_value = 0.59
        bs.inputs["Metallic"].default_value = 0.11 if key in ("studioYellow", "oxblood") else 0
    else:
        xyz = g.node("SeparateXYZ", -2076, 983)
        g.feed(xyz.inputs[0], p)
        normals = g.node("SeparateXYZ", -2074, 427)
        g.feed(normals.inputs[0], pos.outputs["Normal"])
        axes = [
            g.math(o, 0, "ABSOLUTE", -1861, 412 + 166 * i)
            for i, o in enumerate(list(normals.outputs)[:2])
        ]
        side = g.math(*axes, "GREATER_THAN", -1632, 471)
        a = g.mix(xyz.outputs[0], xyz.outputs[1], side, -1458, 781)
        hor = g.math(a, 0.673, "MULTIPLY", -1275, 653)
        grid = g.node("CombineXYZ", -886, 247)
        u = g.math(hor, 0, "FLOOR", -1061, 392)
        v = g.math(g.math(xyz.outputs[2], 0.281, "MULTIPLY", -1570, 130), 0, "FLOOR", -1237, 120)
        g.feed(grid.inputs[0], u)
        g.feed(grid.inputs[1], v)
        g.feed(grid.inputs[2], side)
        n = g.node("TexWhiteNoise", -671, 239, "Blind light")
        g.feed(n.inputs[0], grid.outputs[0])
        mask = n.outputs[0]
        trim = g.math(g.math(hor, 0, "FRACT", -905, -134), 0.048, "LESS_THAN", -663, -168)
        base = g.mix(base, (0.321, 0.37, 0.425, 1), mask, -379, 936, "MULTIPLY")
        cloudy = g.math(mask, 0.891, "GREATER_THAN", -388, 586)
        base = g.mix(
            base, (0.476, 0.486, 0.441, 1), g.math(cloudy, 0.473, "MULTIPLY", -164, 694), 53, 814
        )
        base = g.mix(base, (0.163, 0.192, 0.216, 1), trim, 299, 709)
        bs.inputs["Roughness"].default_value = 0.283
        bs.inputs["Metallic"].default_value = 0.274
        bs.inputs["Emission Color"].default_value = rgb("ffe7ba")
        glowing = g.math(
            g.math(mask, 0.256, "LESS_THAN", -403, 295),
            g.math(1, trim, "SUBTRACT", -398, 46),
            "MULTIPLY",
            -117,
            164,
        )
        strength = g.math(glowing, g.value("Night light", -126, -123), "MULTIPLY", 261, 71)
        g.feed(bs.inputs["Emission Strength"], strength)
    g.feed(bs.inputs["Base Color"], base)
    g.feed(g.node("OutputMaterial", 951, 479).inputs[0], bs.outputs[0])
    return m
