"""Clothing, shoes, eyes and hair. Native, packed, editable Cycles shaders."""

from pathlib import Path

import bpy
from shaders import Graph, rgb

ROOT = Path(__file__).resolve().parents[1] / "assets/cache/cast"
UV = "Dress · hm08"
PREFIX = "Campus · "
COLOURS = {
    "Rice": "e3dfd3",
    "Milk": "f2f0e9",
    "InkJeans": "253247",
    "BlueJeans": "446588",
    "Oxblood": "852f38",
    "Jade": "438978",
    "Sea": "28679c",
    "Khaki": "b29671",
    "Charcoal": "252b35",
    "Navy": "202e4e",
    "Iris": "927caa",
    "Violet": "483959",
    "Lemon": "f4bc30",
    "Clay": "b26447",
    "Poppy": "b43a27",
    "Ecru": "e1cdaa",
    "Nightpack": "1a2434",
    "Slatepack": "485365",
    "Moss": "415949",
    "Tape": "22272c",
    "Metal": "838988",
    "Page": "ddd9cf",
    "Elastic": "454449",
    "Bottle": "82c7cd",
}
HAIR = {
    "short01": 0.815,
    "short02": 0.215,
    "short03": 0.214,
    "short04": 0.542,
    "ponytail01": 0.17,
    "bob02": 0.048,
}
ALBEDO = {
    "StudentF": "skins/young_asian_female/young_lightskinned_female_diffuse3.png",
    "StudentM": "skins/young_asian_male/young_lightskinned_male_diffuse3.png",
    "IrisBrown": "eyes/materials/brown_eye.png",
    **{s: f"clothes/{s}/{s}_diffuse.png" for s in ("shoes05", "shoes06")},
    **{s: f"eyebrows/{s}/{s}.png" for s in ("eyebrow005", "eyebrow007")},
    **{s: f"hair/{s}/{s}_diffuse.png" for s in HAIR},
}


def sampled(g, path):
    p = ROOT / path
    im = bpy.data.images.load(str(p), check_existing=True)
    im["material_source"] = "MakeHuman system assets · CC0 1.0 · " + path
    im["campus_cache"] = "cast/" + path
    im.use_half_precision = True
    tex = g.node("TexImage", -913, 280, "CC0 · " + p.stem)
    tex.image = im
    tex.extension = "EXTEND"
    uv = g.node("UVMap", -1151, 244, "Pattern")
    uv.uv_map = UV
    g.feed(tex.inputs[0], uv.outputs[0])
    return tex.outputs[0], tex.outputs[1]


def singlet(g, uv, colour):
    """Two oblique side panels and a narrow piping line in pattern space."""
    p = g.node("SeparateXYZ", -2090, 1462, "Dye · panel and height")
    g.feed(p.inputs[0], uv)
    u, z = p.outputs[:2]
    phi = g.math(u, 12.566371, "MULTIPLY", -1870, 1540)
    angle = g.math(phi, 0.0, "COSINE", -1670, 1540)
    rake = g.math(z, 1.39, "MULTIPLY", -1870, 1340)
    edge = g.math(g.math(angle, rake, "SUBTRACT", -1465, 1540), 1.156, "ADD", -1254, 1540)
    cut = g.math(edge, 0.0, "LESS_THAN", -1038, 1615)
    band = g.math(edge, 0.094, "SUBTRACT", -1038, 1407)
    stripe = g.math(g.math(band, 0.0, "ABSOLUTE", -825, 1407), 0.034, "LESS_THAN", -613, 1407)
    value = g.node("MapRange", -1015, 1105, "Dye · shoulder fade")
    for sock, v in zip(value.inputs, (z, 0.118, 0.498, 0.466, 1.22)):
        g.feed(sock, v)
    pig = g.mix(colour, value.outputs[0], 1.0, -760, 1144, "MULTIPLY")
    panel = g.mix(pig, rgb("1e242d"), cut, -391, 1117)
    return g.mix(panel, rgb("dec592"), stripe, -170, 1166)


def make(key):
    assert key.startswith(PREFIX)
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    name = key[len(PREFIX) :]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    g = Graph(m.node_tree)
    bs = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Roughness"].default_value = 0.665
    bs.inputs["Specular IOR Level"].default_value = 0.214
    if name in ALBEDO:
        col, alpha = sampled(g, ALBEDO[name])
        if name.startswith("Student"):
            tint = (0.837, 0.782, 0.743, 1) if name == "StudentM" else (0.937, 0.919, 0.903, 1)
            col = g.mix(col, tint, 1, -511, 298, "MULTIPLY")
            bs.inputs["Subsurface Weight"].default_value = 0.174
            bs.inputs["Subsurface Scale"].default_value = 0.00138
            bs.inputs["Subsurface Radius"].default_value = (1, 0.46, 0.244)
            uv = g.node("UVMap", -1844, -410, "Skin · metric detail")
            uv.uv_map = UV
            pores = g.noise(uv.outputs[0], 1321.0, -1238, -496, "Skin relief")
            patina = g.noise(uv.outputs[0], 151.0, -1238, -203, "Skin oil")
            sheen = g.math(0.383, g.math(patina, 0.238, "MULTIPLY", -956, -206), "ADD", -737, -206)
            bump = g.node("Bump", -470, -348, "Pores")
            bump.inputs["Distance"].default_value = 0.000083
            bump.inputs["Strength"].default_value = 0.213
            g.feed(bump.inputs["Height"], pores)
            g.feed(bs.inputs["Normal"], bump.outputs[0])
            g.feed(bs.inputs["Roughness"], sheen)
            bs.inputs["Specular IOR Level"].default_value = 0.315
            m.diffuse_color = rgb("cc9f82")
        elif name == "IrisBrown":
            bs.inputs["Coat Weight"].default_value = 0.482
            bs.inputs["Coat Roughness"].default_value = 0.105
            bs.inputs["Roughness"].default_value = 0.21
            bs.inputs["Specular IOR Level"].default_value = 0.377
            m.diffuse_color = rgb("42332b")
        elif name.startswith("shoes"):
            bs.inputs["Sheen Weight"].default_value = 0.052
            m.diffuse_color = rgb("a6a5a3" if name == "shoes05" else "285376")
        else:
            v = HAIR.get(name, 0.91)
            col = g.mix(col, (v, v * 0.896, v * 0.901, 1), 1, -549, 252, "MULTIPLY")
            g.feed(bs.inputs["Alpha"], alpha)
            bs.inputs["Sheen Weight"].default_value = 0.063
            bs.inputs["Roughness"].default_value = 0.526
            m.diffuse_color = rgb("201b19")
        g.feed(bs.inputs[0], col)
    else:
        technical = name.startswith("Vest")
        m.diffuse_color = colour = rgb(COLOURS[name.removeprefix("Kit").removeprefix("Vest")])
        if name in ("Metal", "Bottle", "Page"):
            g.feed(bs.inputs[0], colour)
            bs.inputs["Metallic"].default_value = 0.723 if name == "Metal" else 0.0
            bs.inputs["Roughness"].default_value = 0.376 if name != "Page" else 0.712
        else:
            # UV, rather than world coordinates, keeps dye and weave still on a bent elbow.
            uv = g.node("UVMap", -1315, 87, "Fabric")
            uv.uv_map = UV
            cloth = g.noise(uv.outputs[0], 38.0, -1010, 294, "Dye wash")
            rough = g.noise(uv.outputs[0], 627.0, -1010, -166, "Warp and weft")
            if technical:
                colour = singlet(g, uv.outputs[0], colour)
            weight = g.math(0.654, g.math(cloth, 0.646, "MULTIPLY", -743, 205), "ADD", -556, 205)
            g.feed(bs.inputs[0], g.mix(colour, weight, 0.87, -272, 253, "MULTIPLY"))
            bs.inputs["Sheen Weight"].default_value = 0.094 if name.endswith("Jeans") else 0.047
            bs.inputs["Sheen Roughness"].default_value = 0.645
            bump = g.node("Bump", -319, -175, "Thread")
            bump.inputs["Distance"].default_value = 0.000155
            bump.inputs["Strength"].default_value = 0.225
            g.feed(bump.inputs["Height"], rough)
            g.feed(bs.inputs["Normal"], bump.outputs[0])
    return m
