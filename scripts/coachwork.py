"""Clearcoated, unbranded bodywork and single-sheet automotive glazing."""

finishes = {
    "radial": ("202120", 0.017, 0.681),
    "sidewall": ("323431", 0.049, 0.597),
    "rimMetal": ("ced2d4", 0.781, 0.252),
    "windowGasket": ("121412", 0.047, 0.38),
    "underpan": ("171717", 0.043, 0.609),
    "shellSilver": ("c8cdcd", 0.843, 0.177),
    "discSteel": ("858682", 0.792, 0.329),
    "brake": ("813821", 0.322, 0.341),
    "triplex": ("d1d8d4", 1.0, 0.043),
    "reflector": ("deded8", 0.797, 0.148),
    "rearLens": ("a40b11", 0.328, 0.129),
    "reflection": ("c9d2db", 0.969, 0.047),
    "demister": ("926c4f", 0.337, 0.367),
    "clothSeat": ("292a28", 0.01, 0.791),
    "oatSeat": ("826651", 0.014, 0.688),
    "liner": ("8c8984", 0.01, 0.788),
    "blinker": ("f0a231", 0.557, 0.147),
    "plateGreen": ("5eb594", 0.178, 0.311),
}
paints = {"coachInk", "coachWine", "cabBlue", "tinPaint", "busIvory"}


def enamel(m, key):
    from shaders import Graph, rgb

    g = Graph(m.node_tree)
    bs = m.node_tree.nodes.get("Principled BSDF")
    if key in paints:
        pos = g.node("TexCoord", -1237, 694).outputs["Generated"]
        grit = g.noise(pos, 306, -990, 719, "Flake")
        dust = g.noise(pos, 6.13, -966, 1000, "Road film")
        parts = g.node("SeparateXYZ", -956, 1371, "Sill height")
        g.feed(parts.inputs[0], pos)
        base = bs.inputs[0].default_value[:]
        colour = g.mix(base, grit, 0.103, -768, 720, "MULTIPLY")
        lower = g.math(0.369, parts.outputs[2], "SUBTRACT", -721, 1315)
        mask = g.math(lower, dust, "MULTIPLY", -489, 1021)
        g.feed(bs.inputs[0], g.mix(colour, rgb("5a5346"), mask, -218, 897))
        for link in list(bs.inputs["Roughness"].links):
            m.node_tree.links.remove(link)
        shade = g.math(grit, 0.058, "MULTIPLY", -563, 339)
        g.feed(bs.inputs["Roughness"], g.math(shade, 0.206, "ADD", -188, 334))
        bs.inputs["Coat Weight"].default_value = 0.646
        bs.inputs["Coat Roughness"].default_value = 0.088
        bs.inputs["Coat IOR"].default_value = 1.483
        bs.inputs["Metallic"].default_value = 0.161 if key == "busIvory" else 0.383
    if key in {"rearLens", "blinker", "reflector", "reflection", "triplex"}:
        bs.inputs["Coat Weight"].default_value = 0.607
        bs.inputs["Coat Roughness"].default_value = 0.066
        # Remove the heavy architectural roughness modulation on clear optics.
        for ln in list(bs.inputs["Roughness"].links):
            m.node_tree.links.remove(ln)
        bs.inputs["Roughness"].default_value = finishes[key][2]
    if key == "triplex":
        bs.inputs["Coat Weight"].default_value = 0
        glass = g.node("BsdfTransparent", 231, 582, "Glazing")
        glass.inputs[0].default_value = (0.461, 0.544, 0.527, 1.0)
        fre = g.node("Fresnel", -191, 888)
        fre.inputs[0].default_value = 1.54
        mix = g.node("MixShader", 613, 279)
        out = m.node_tree.nodes.get("Material Output")
        out.location = (896, 285)
        g.feed(mix.inputs[0], g.math(fre.outputs[0], 0.046, "ADD", 165, 838))
        g.feed(mix.inputs[1], glass.outputs[0])
        g.feed(mix.inputs[2], bs.outputs[0])
        g.feed(out.inputs[0], mix.outputs[0])
    return m
