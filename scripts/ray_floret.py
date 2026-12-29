"""Local optical profiles for the optional Helianthus planting."""

COLOURS = {
    "rayAmber": ("e47b04", "ffb209"),
    "rayGold": ("ff9b05", "ffe122"),
    "rayYellow": ("ffc600", "ffec43"),
    "pollen": ("a24c11", "df7822"),
    "diskFloret": ("301305", "83400d"),
    "seedHeart": ("1c0d06", "42210b"),
    "hairyStem": ("476426", "91a73d"),
}


def finish(key):
    import bpy
    from shaders import Graph, rgb

    m = bpy.data.materials.new(key)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    x, y = map(rgb, COLOURS[key])
    m.diffuse_color = y
    petal = key.startswith("ray")
    g = Graph(t)
    geo = g.node("TexCoord", -1120, 714)
    noise = g.noise(geo.outputs["Object"], 53 if petal else 468, -831, 644, "Pigment")
    pigment = g.mix(x, y, noise, -558, 422)
    bump = g.node("Bump", -344, -41)
    g.feed(bump.inputs["Height"], noise)
    bump.inputs["Strength"].default_value = 0.153 if petal else 0.619
    bump.inputs["Distance"].default_value = 0.00048 if petal else 0.00207
    skin = g.node("BsdfPrincipled", -21, 233)
    g.feed(skin.inputs["Base Color"], pigment)
    g.feed(skin.inputs["Normal"], bump.outputs[0])
    skin.inputs["Roughness"].default_value = 0.571
    skin.inputs["Specular IOR Level"].default_value = 0.152
    light = g.node("BsdfTranslucent", -43, 509)
    g.feed(light.inputs[0], pigment)
    mix = g.node("MixShader", 303, 361)
    mix.inputs[0].default_value = 0.32 if petal else 0.072
    g.feed(mix.inputs[1], skin.outputs[0])
    g.feed(mix.inputs[2], light.outputs[0])
    out = g.node("OutputMaterial", 578, 378)
    g.feed(out.inputs[0], mix.outputs[0])
    return m
