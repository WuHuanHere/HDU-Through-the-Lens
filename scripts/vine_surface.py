"""World-metre finishes for the Wenyi pergola. Shared native weather controls.

No hard photographic projection. Tangential grooves follow plank direction.
Suppress high spatial frequencies where a pixel covers many grains.
"""

import bpy
from film_finish import scale
from shaders import Graph, rgb

# Two reflectance samples, approximate dry roughness, primary spatial scales.
CHIPS = {
    "umber": ("67412c", "a17141", 0.825, (93, 82, 71)),
    "ochre leaf": ("9f6b2c", "c2964b", 0.727, (67, 88, 42)),
    "olive": ("6b6336", "8b8846", 0.82, (78, 74, 58)),
    "white": ("d6dbde", "edf0f0", 0.802, (31, 32, 26)),
    "slate": ("474644", "666260", 0.657, (20, 18, 34)),
    "floor": ("87847d", "a19b92", 0.587, (8, 8, 8)),
    "granite": ("968d86", "c2bab4", 0.486, (51, 53, 48)),
    "plank": ("523127", "916454", 0.486, (53, 1.2, 29)),
    "cross": ("523127", "916454", 0.486, (1.3, 53, 29)),
    "table": ("71362f", "9b5850", 0.381, (54, 1.2, 43)),
    "rail": ("261d18", "503023", 0.629, (26, 3, 31)),
    "fibre": ("34261a", "8c6440", 0.682, (4, 18, 31)),
    "joint": ("383638", "4f4841", 0.819, (34, 35, 35)),
    "cut": ("863524", "b25637", 0.742, (59, 59, 59)),
    "vine": ("2f2219", "776354", 0.816, (51, 51, 3)),
    "riser": ("5a5e58", "8e8e81", 0.757, (17, 13, 23)),
    "nose": ("777b71", "a7a69b", 0.611, (21, 17, 16)),
    "iron": ("26282b", "444645", 0.379, (11, 11, 11)),
    "field": ("9b7d70", "ae9182", 0.54, (54, 54, 54)),
    "incision": ("3b221a", "573527", 0.798, (41, 41, 41)),
    "lime": ("938d7d", "dbd5c8", 0.842, (46, 46, 3.6)),
    "verge": ("38502b", "6a8024", 0.903, (5, 5, 4)),
    "stem": ("44522e", "7e893c", 0.732, (12, 12, 1.9)),
    "reed": ("34372a", "847653", 0.76, (12, 12, 2.4)),
    "ceramic": ("b9afa1", "ddd1bc", 0.668, (19, 19, 16)),
    "concrete": ("7e7368", "8f8378", 0.751, (22, 22, 15)),
    "coping": ("615e54", "a29b94", 0.744, (32, 24, 26)),
    "rubber": ("222329", "454237", 0.809, (19, 27, 13)),
    "ochre": ("ac6722", "deae48", 0.631, (36, 17, 21)),
    "earth": ("453728", "725838", 0.882, (21, 26, 27)),
    "paint": ("acaaa1", "d6d2c8", 0.679, (38, 16, 21)),
    "cabinet": ("897f70", "a29c88", 0.485, (32, 28, 11)),
    "flag": ("96908a", "b2aaa3", 0.686, (27.1, 26.3, 32)),
    "sett": ("4f5351", "797c79", 0.697, (9, 8, 16)),
}


def make(key):
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    variant = key.removeprefix("Wenyi · ")
    low, high, roughness, spatial = CHIPS[variant]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    m.diffuse_color = tuple(
        0.5 * (a + b) for a, b in zip(rgb(low), rgb(high), strict=True)
    )
    tree = m.node_tree
    tree.nodes.clear()
    g = Graph(tree)
    out = g.node("OutputMaterial", 1480, 302)
    bs = g.node("BsdfPrincipled", 1133, 302)
    g.feed(out.inputs[0], bs.outputs[0])
    g.feed(bs.inputs["Metallic"], 0.62 if variant == "iron" else 0)
    geo = g.node("NewGeometry", -2794, 360)
    pos = geo.outputs["Position"]
    depth = g.node("CameraData", -2800, -232).outputs["View Distance"]
    # Estimate the projected spatial footprint using distance and incidence.
    dot = g.node("VectorMath", -2462, -17)
    dot.operation = "DOT_PRODUCT"
    g.feed(dot.inputs[0], geo.outputs["Normal"])
    g.feed(dot.inputs[1], geo.outputs["Incoming"])
    incidence = g.math(dot.outputs["Value"], 0, "ABSOLUTE", -2192, -17)
    denom = g.math(incidence, 0.12, "MAXIMUM", -1969, -17)
    ray = g.math(depth, denom, "DIVIDE", -1755, -17)
    keep = scale(g, ray, 2.83, 12.81, 1, 0, -1558, -93, "Optical falloff")
    aligned = pos
    if variant in ("plank", "cross", "table", "concrete", "ceramic"):
        rot = g.node("VectorRotate", -2600, 1701, "Grain alignment")
        rot.rotation_type = "Z_AXIS"
        g.feed(rot.inputs["Vector"], pos)
        # Negatives of the mapped w855691224 and w512992124 headings.
        g.feed(
            rot.inputs["Angle"],
            0.01176839 if variant in ("ceramic", "concrete") else 0.0146907,
        )
        aligned = rot.outputs["Vector"]
    base = g.vec(aligned, spatial, -2332, 791)
    pigment = g.noise(base, 1, -2127, 779, "Mineral and fibre")
    grain = scale(g, pigment, 0.24, 0.76, 0.12, 0.92, -1888, 720, "Wear")
    colour = g.mix(rgb(low), rgb(high), grain, -1499, 681)
    macro = g.noise(pos, 1.973, -2177, 1270, "Slow staining")
    mottling = scale(
        g,
        macro,
        0.171,
        0.859,
        0.956 if variant in ("white", "flag") else 0.885,
        1.013 if variant in ("white", "flag") else 1.06,
        -1883,
        1209,
        "Bloom",
    )
    colour = g.mix(colour, mottling, 0.812, -1112, 798, "MULTIPLY")
    # Tight grain only on nearby surfaces, generated at millimetre size.
    fine = g.noise(pos, 316 if variant != "granite" else 247, -2079, -535, "Grains")
    if variant in ("granite", "slate", "field", "incision", "sett", "flag"):
        contrast = 0.481
    elif variant in ("riser", "nose", "plank", "cross"):
        contrast = 0.287
    else:
        contrast = 0.122
    salt = scale(
        g, fine, 0.351, 0.676, 1 - contrast, 1 + contrast, -1792, -532, "Chips"
    )
    colour = g.mix(colour, salt, keep, -721, 671, "MULTIPLY")
    height = g.math(keep, fine, "MULTIPLY", -1217, -381)
    if variant in ("plank", "cross", "table", "flag", "sett", "floor"):
        # A board or a paving slab is one continuous mesh island. Random
        # per island is constant over both its cap and edge, also in motion.
        contrast = {
            "plank": 0.205,
            "cross": 0.205,
            "table": 0.093,
            "flag": 0.079,
            "sett": 0.201,
            "floor": 0.091,
        }[variant]
        piece = scale(
            g,
            geo.outputs["Random Per Island"],
            0,
            1,
            1 - contrast,
            1 + contrast,
            -997,
            1122,
            "Variation between pieces",
        )
        colour = g.mix(colour, piece, 1, -690, 1113, "MULTIPLY")
    if variant in ("concrete", "ceramic"):
        xy = g.node("SeparateXYZ", -2194, 1774)
        g.feed(xy.inputs[0], aligned)
        if variant == "concrete":
            line = g.math(xy.outputs["X"], 398.4, "MULTIPLY", -1934, 1764)
            scallop = g.math(line, 0, "SINE", -1680, 1826)
            relief = scale(
                g, scallop, 0.45, 0.89, 0.0, 0.95, -1417, 1826, "Broom finish"
            )
            stain = (0.884, 0.866, 0.86, 1)
        else:
            edges = []
            for k, axis in enumerate(("X", "Y")):
                p = g.math(xy.outputs[axis], 10.98, "MULTIPLY", -1981, 1952 - 246 * k)
                frac = g.math(p, 0, "FRACT", -1782, 1952 - 246 * k)
                edges.append(g.math(frac, 0.035, "LESS_THAN", -1536, 1952 - 246 * k))
            relief = g.math(*edges, "MAXIMUM", -1311, 1791)
            stain = (0.454, 0.436, 0.423, 1)
        stop = scale(
            g,
            ray,
            4.7,
            21 if variant == "concrete" else 34,
            1,
            0,
            -1356,
            -826,
            "Joint falloff",
        )
        line = g.math(relief, stop, "MULTIPLY", -894, 1497)
        height = g.math(height, line, "SUBTRACT", -743, -626)
        colour = g.mix(colour, stain, line, -481, 735, "MULTIPLY")
    if variant in ("plank", "cross", "table"):
        # Actual routed grooves occupy part of each separate board, at lower
        # contrast than the open gap between boards.
        vec = g.node("SeparateXYZ", -1847, 1651)
        g.feed(vec.inputs[0], aligned)
        v = vec.outputs["Y" if variant == "cross" else "X"]
        corrugation = g.math(
            g.math(v, 738.12, "MULTIPLY", -1641, 1658), 0, "SINE", -1439, 1688
        )
        line = scale(g, corrugation, 0.63, 0.93, 0, 1, -1204, 1554, "Groove")
        stop = scale(g, ray, 3.2, 14.6, 1, 0, -1321, -837, "Unresolved grooves")
        groove = g.math(line, stop, "MULTIPLY", -923, 1461)
        height = g.math(height, groove, "SUBTRACT", -898, -616)
        colour = g.mix(colour, (0.61, 0.59, 0.57, 1), groove, -481, 735, "MULTIPLY")
        if variant != "table":
            # Scattered faded areas in the dark stain at the foot of the
            # colonnade (view D). Reduce both density and contrast with range.
            pore = g.noise(pos, 127, -2020, -1201, "Raised wood fibres")
            wear = scale(g, pore, 0.602, 0.73, 0, 1, -1785, -1192, "Abrasion")
            chip = g.math(wear, stop, "MULTIPLY", -978, -1042)
            colour = g.mix(colour, rgb("aa8a68"), chip, -223, 898)
    if variant in (
        "slate",
        "floor",
        "granite",
        "field",
        "plank",
        "cross",
        "riser",
        "nose",
        "table",
        "white",
        "vine",
        "ceramic",
        "concrete",
        "coping",
        "ochre",
        "paint",
        "rubber",
        "sett",
        "flag",
    ):
        wetness = g.value("Wetness", -659, 259)
        patch = scale(g, macro, 0.26, 0.67, 0.34, 0.98, -483, 172, "Damp patches")
        wet = g.math(wetness, patch, "MULTIPLY", -142, 202)
        dark = (
            (0.922, 0.934, 0.953, 1) if variant == "white" else (0.62, 0.638, 0.689, 1)
        )
        colour = g.mix(colour, dark, wet, 320, 625, "MULTIPLY")
        rough = scale(
            g,
            wet,
            0.02,
            1,
            roughness,
            0.312 if variant == "white" else 0.178,
            140,
            109,
            "Weather",
        )
    else:
        rough = roughness
    pores = scale(
        g, pigment, 0.269, 0.733, -0.047, 0.058, 140, -183, "Roughness detail"
    )
    g.feed(bs.inputs["Roughness"], g.math(rough, pores, "ADD", 623, 115))
    g.feed(bs.inputs["Base Color"], colour)
    bump = g.node("Bump", 623, -241, "Finish relief")
    g.feed(bump.inputs["Height"], height)
    g.feed(bump.inputs["Strength"], 0.153 if variant == "white" else 0.245)
    g.feed(
        bump.inputs["Distance"],
        0.00132 if variant in ("plank", "cross", "vine", "slate") else 0.00077,
    )
    g.feed(bs.inputs["Normal"], bump.outputs[0])
    return m


def whitewash(obj):
    """Instance-only finish. Preserve bark relief, exposure and unpainted copies."""
    for slot in obj.material_slots:
        src = slot.material
        if not src.name.endswith("Bark"):
            continue
        key = "Wenyi · " + src.name + " / base"
        coat = bpy.data.materials.get(key)
        if not coat:
            coat = src.copy()
            coat.name = key
            g = Graph(coat.node_tree)
            bs = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
            old = bs.inputs["Base Color"].links[0].from_socket
            pos = g.node("NewGeometry", -1869, -1324).outputs["Position"]
            axis = g.node("SeparateXYZ", -1554, -1160)
            g.feed(axis.inputs[0], pos)
            grain = g.noise(pos, 49, -1551, -1372, "Dry brush")
            seed = g.node("ObjectInfo", -1541, -1893).outputs["Random"]
            bias = g.math(seed, 0.198, "MULTIPLY", -1215, -1751)
            shift = g.math(grain, 0.155, "MULTIPLY", -1214, -1524)
            z = g.math(axis.outputs["Z"], bias, "ADD", -973, -1238)
            z = g.math(z, shift, "ADD", -731, -1238)
            layer = scale(
                g, z, 1.361, 1.396, 0.795, 0, -526, -1233, "Irregular whitewash line"
            )
            stain = scale(g, grain, 0.256, 0.622, 0.601, 1, -518, -1542, "Skips")
            paint = g.mix(rgb("ccc5b4"), stain, 0.856, -233, -1467, "MULTIPLY")
            bs.location.x += 537
            next(
                n for n in g.tree.nodes if n.type == "OUTPUT_MATERIAL"
            ).location.x += 537
            g.feed(bs.inputs["Base Color"], g.mix(old, paint, layer, 94, 959))
        slot.link = "OBJECT"
        slot.material = coat
