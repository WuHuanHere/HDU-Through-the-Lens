"""Campus-wide surface adjustments in real units. No camera-visibility changes."""

import json

import bpy
from shaders import Graph, rgb


def socket(bs, name):
    pin = bs.inputs[name]
    if pin.is_linked:
        return pin.links[0].from_socket
    v = pin.default_value
    return tuple(v) if hasattr(v, "__len__") else v


def scale(g, v, lo, hi, a, b, x, y, label):
    node = g.node("MapRange", x, y, label)
    node.clamp = True
    node.interpolation_type = "SMOOTHERSTEP"
    for pin, value in zip(node.inputs, [v, lo, hi, a, b]):
        g.feed(pin, value)
    return node.outputs[0]


def rubber(m, image, span):
    g = Graph(m.node_tree)
    bs = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    geo = next(n for n in g.tree.nodes if n.type == "NEW_GEOMETRY")
    position = geo.outputs["Position"]
    # 0.237 mm per texel. Domain warp breaks the repeat over long straights.
    warp = g.node("TexNoise", -2440, 2611, "Binder drift")
    g.feed(warp.inputs[0], position)
    warp.inputs["Scale"].default_value = 0.57
    warp.inputs["Detail"].default_value = 1.7
    offset = g.vec(warp.outputs["Color"], (0.079, 0.079, 0), -2200, 2660)
    add = g.node("VectorMath", -1960, 2632, "Mixed surface")
    add.operation = "ADD"
    g.feed(add.inputs[0], position)
    g.feed(add.inputs[1], offset)
    tex = g.node("TexImage", -1540, 2566, "EPDM · pigment / relief / porosity")
    tex.image = image
    tex.interpolation = "Linear"
    tex.extension = "REPEAT"
    g.feed(tex.inputs[0], g.vec(add.outputs[0], (1 / span, 1 / span, 1), -1745, 2572))
    channels = g.node("SeparateColor", -1200, 2544, "Granule response")
    g.feed(channels.inputs[0], tex.outputs[0])
    value, height, rough = channels.outputs[:3]
    # Fade only the subpixel relief and colour modulation, never the track itself.
    # Grazing footprint increases sharply, even on a very low pass.
    distance = g.node("CameraData", -1500, 2025, "Footprint").outputs["View Distance"]
    ray = g.node("VectorMath", -1250, 2111, "View slope")
    ray.operation = "DOT_PRODUCT"
    g.feed(ray.inputs[0], geo.outputs["Incoming"])
    g.feed(ray.inputs[1], geo.outputs["Normal"])
    grazing = g.math(
        g.math(ray.outputs["Value"], 0, "ABSOLUTE", -1047, 2110), 0.17, "MAXIMUM", -856, 2182
    )
    d = g.math(distance, grazing, "DIVIDE", -668, 2140)
    weight = scale(g, d, 1.4, 13.4, 1, 0, -425, 2160, "Filter aggregate")
    paint = m.name == "laneChalk"
    grain = scale(
        g,
        value,
        0.109,
        0.929,
        0.71 if paint else 0.575,
        1.18 if paint else 1.625,
        -941,
        2552,
        "Crumb pigment",
    )
    base = socket(bs, "Base Color")
    roughness = socket(bs, "Roughness")
    patch = g.noise(position, 31.7, -890, 3014, "Roller wear")
    variation = scale(g, patch, 0.215, 0.773, 0.823, 1.199, -668, 2940, "Pigment clusters")
    tint = g.mix(base, variation, 0.84, -165, 2612, "MULTIPLY")
    g.feed(bs.inputs["Base Color"], g.mix(tint, grain, weight, 78, 2596, "MULTIPLY"))
    g.feed(
        bs.inputs["Roughness"],
        g.mix(roughness, rough, g.math(weight, 0.67, "MULTIPLY", -292, 1861), 33, 1979),
    )
    bump = next(x for x in g.tree.nodes if x.type == "BUMP")
    fine = g.tree.nodes["Granules"]
    fine.inputs["Scale"].default_value = 68.9
    fine.inputs["Detail"].default_value = 1.25
    g.feed(bump.inputs["Height"], g.mix(fine.outputs[0], height, weight, -123, -654))
    g.feed(
        bump.inputs["Strength"],
        g.math(0.087, g.math(weight, 0.693, "MULTIPLY", -638, -1159), "ADD", -337, -1108),
    )
    bump.inputs["Distance"].default_value = 0.00141 if paint else 0.00215
    if paint:
        # Worn paint reveals a fraction of the red material in the binder valleys.
        factor = scale(g, height, 0.093, 0.274, 0.525, 0, -490, 3318, "Pigment breaks")
        amount = g.math(factor, weight, "MULTIPLY", -207, 3248)
        g.feed(
            bs.inputs["Base Color"], g.mix(socket(bs, "Base Color"), rgb("8c3932"), amount, 53, 3236)
        )
    bs.inputs["Specular IOR Level"].default_value = 0.205
    m["rubber_span_m"] = span
    m["rubber_source"] = "Original inferred EPDM grains, in metres"


def install(s, cache, data):
    for key in ("laneRed", "cinder", "runOff", "laneChalk"):
        if key not in bpy.data.materials:
            continue
        rubber(bpy.data.materials[key], cache["epdm"], data["epdm"]["span_m"])
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        g = Graph(m.node_tree)
        bs = next((n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bs:
            continue
        if m.get("leaf_layer"):
            # Reuse the vascular map and the seasonal and wetness controls. A colour
            # change here must reach the translucent underside as well as the front.
            rand = g.node("ObjectInfo", -1201, 1551, "Canopy variation").outputs["Random"]
            tint = g.mix((0.89, 0.957, 0.879, 1), (1.145, 1.074, 0.956, 1), rand, -906, 1534)
            for node in [bs, next(x for x in g.tree.nodes if x.type == "BSDF_TRANSLUCENT")]:
                pin = node.inputs[0]
                if pin.is_linked:
                    g.feed(
                        pin,
                        g.mix(
                            pin.links[0].from_socket,
                            tint,
                            0.97,
                            345,
                            1531 if node == bs else 1218,
                            "MULTIPLY",
                        ),
                    )
            bs.inputs["Specular IOR Level"].default_value = 0.158
            bs.inputs["Sheen Weight"].default_value = 0.023
        if m.name in ("sandtone", "oat", "umber", "ear"):
            bs.inputs["Subsurface Weight"].default_value = 0.167
            bs.inputs["Subsurface Scale"].default_value = 0.00132
            bs.inputs["Subsurface Radius"].default_value = (1, 0.462, 0.247)
            bs.inputs["Specular IOR Level"].default_value = 0.27
        if m.name in (
            "denim",
            "chino",
            "spruce",
            "slatewear",
            "canvas",
            "seablue",
            "mistcoat",
            "bookcloth",
            "flax",
            "maroon",
        ):
            coord = g.node("TexCoord", -1880, 931, "Garment space")
            n = g.noise(coord.outputs["Generated"], 7.8, -1566, 915, "Faded fibres")
            mod = scale(g, n, 0.265, 0.738, 0.843, 1.114, -1286, 879, "Dyed threads")
            tint = g.mix(socket(bs, "Base Color"), mod, 0.96, -898, 910, "MULTIPLY")
            rand = g.node("ObjectInfo", -903, 1496, "Clothing variation").outputs["Random"]
            g.feed(
                bs.inputs["Base Color"],
                g.mix(
                    tint,
                    g.mix((0.69, 0.775, 0.91, 1), (1.18, 1.06, 1.03, 1), rand, -661, 1321),
                    1,
                    -368,
                    918,
                    "MULTIPLY",
                ),
            )
            bs.inputs["Sheen Weight"].default_value = 0.187
            bs.inputs["Specular IOR Level"].default_value = 0.217
        if data["edition"] >= 68 and m.name == "hair":
            coord = g.node("TexCoord", -2214, 1038, "Hair roots")
            streak = g.vec(coord.outputs["Generated"], (1.45, 1.2, 0.137), -1891, 1046)
            fibre = g.noise(streak, 122, -1550, 1074, "Long hair fibres")
            shade = scale(g, fibre, 0.225, 0.743, 0.47, 1.59, -1265, 989, "Strand tone")
            g.feed(bs.inputs["Base Color"], g.mix(rgb("271e1b"), shade, 1, -913, 1015, "MULTIPLY"))
            bs.inputs["Sheen Weight"].default_value = 0.109
            bs.inputs["Specular IOR Level"].default_value = 0.202
        if m.name == "timber":
            coord = g.node("TexCoord", -2000, 922, "Board grain")
            p = g.vec(coord.outputs["Object"], (0.8, 26, 37), -1740, 990)
            rings = g.noise(p, 2.37, -1490, 939, "Timber fibres")
            shade = scale(g, rings, 0.23, 0.77, 0.33, 1.58, -1201, 858, "Pore contrast")
            g.feed(bs.inputs["Base Color"], g.mix(rgb("91623e"), shade, 0.84, -869, 912, "MULTIPLY"))
            rough = scale(g, rings, 0.24, 0.73, 0.82, 0.45, -593, 1024, "Worn grain")
            g.feed(bs.inputs["Roughness"], rough)
            bump = g.node("Bump", -263, 918, "Pores")
            bump.inputs["Strength"].default_value = 0.31
            bump.inputs["Distance"].default_value = 0.00063
            g.feed(bump.inputs["Height"], rings)
            g.feed(bs.inputs["Normal"], bump.outputs[0])
        if m.name in ("glass", "glass2", "glass3", "greyglass", "slatesash", "loggiaGlass"):
            # Mild irregularity of the reflective normal on large panes.
            geo = g.node("NewGeometry", -2011, 1966, "Facade glazing")
            warp = g.noise(geo.outputs["Position"], 0.57, -1733, 1950, "Float glass waviness")
            bump = g.node("Bump", -1291, 1976, "Glass bow")
            bump.inputs["Strength"].default_value = 0.38
            bump.inputs["Distance"].default_value = 0.012
            if bs.inputs["Normal"].is_linked:
                g.feed(bump.inputs["Normal"], socket(bs, "Normal"))
            g.feed(bump.inputs["Height"], warp)
            g.feed(bs.inputs["Normal"], bump.outputs[0])
    s["reading_grove"] = json.dumps(data["reading_grove"], ensure_ascii=False)
