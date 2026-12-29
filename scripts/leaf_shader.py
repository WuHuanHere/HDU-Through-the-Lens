"""Bind the folded lamina to the shared autumn and wetness controls."""

from boulevard_trees import PALETTE
from shaders import Graph, leaves, rgb

UV = "Blade · local"


def glaze(m, image):
    if m.name not in leaves and m.name not in PALETTE:
        return False
    t = m.node_tree
    g = Graph(t)
    bs = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    tr = next(n for n in t.nodes if n.type == "BSDF_TRANSLUCENT")
    mix = next(n for n in t.nodes if n.type == "MIX_SHADER")
    base = bs.inputs["Base Color"].links[0].from_socket
    # Keep all the original palette switches intact.
    for node in t.nodes:
        node.location.x -= 1710
    bs.location = (631, 146)
    tr.location = (679, 531)
    mix.location = (1043, 421)
    next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").location = (1270, 425)
    uv = g.node("UVMap", -2200, -300, "叶脉坐标")
    uv.uv_map = UV
    tex = g.node("TexImage", -1970, -286, "色素 · 叶脉 · 枯缘")
    tex.image = image
    tex.interpolation = "Linear"
    tex.extension = "EXTEND"
    g.feed(tex.inputs["Vector"], uv.outputs[0])
    node = g.node("SeparateColor", -1610, -205, "Blade channels")
    g.feed(node.inputs[0], tex.outputs[0])
    pigment, vein, spot = node.outputs[:3]
    facet = g.node("NewGeometry", -1588, 1018, "Blade sides")
    # Veins are a fraction of a millimetre high. Diffuse colour depends on
    # whether the observer and the sun are on opposite sides of the leaf.
    relief = g.node("Bump", 316, -582, "Midrib")
    relief.inputs["Distance"].default_value = 0.00042
    relief.inputs["Strength"].default_value = 0.277
    g.feed(relief.inputs["Height"], vein)
    for shader in (bs, tr):
        g.feed(shader.inputs["Normal"], relief.outputs[0])
    wet = g.value("Wetness", -1502, -617)
    wet.default_value = 0
    fac = g.math(g.math(pigment, 1.521, "MULTIPLY", -1295, 105), 0.519, "ADD", -1051, 115)
    base = g.mix(base, fac, 1, -792, 260, "MULTIPLY")
    fade = g.math(spot, 0.494, "MULTIPLY", -1262, -154)
    base = g.mix(base, rgb("936328"), fade, -554, 188)
    base = g.mix(base, rgb("b6ba6d"), g.math(vein, 0.184, "MULTIPLY", -990, -142), -315, 174)
    lower = g.math(facet.outputs["Backfacing"], 0.147, "MULTIPLY", -1235, 916)
    base = g.mix(base, (1.27, 1.43, 1.89, 1), lower, -85, 276, "MULTIPLY")
    base = g.mix(base, (0.759, 0.818, 0.812, 1), wet, 142, 215, "MULTIPLY")
    g.feed(bs.inputs["Base Color"], base)
    warm = g.mix(base, (1.64, 1.46, 0.875, 1), 0.675, 372, 512, "MULTIPLY")
    g.feed(tr.inputs[0], warm)
    amount = 0.286 if m.name.startswith("gloss") else 0.326
    mix.inputs[0].default_value = amount
    bs.inputs["Specular IOR Level"].default_value = 0.169
    grain = g.math(pigment, 0.238, "MULTIPLY", -1069, -405)
    rain = g.math(wet, 0.123, "MULTIPLY", -864, -611)
    dry = g.math(grain, 0.325 if m.name.startswith("gloss") else 0.451, "ADD", -738, -387)
    g.feed(bs.inputs["Roughness"], g.math(dry, rain, "SUBTRACT", -471, -381))
    g.feed(bs.inputs["Coat Weight"], g.math(wet, 0.268, "MULTIPLY", -383, -624))
    bs.inputs["Coat Roughness"].default_value = 0.237
    m["leaf_layer"] = "Pigment · profile · senescence"
    return True
