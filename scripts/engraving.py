"""Native Blender finishes and editable groups for the Xiasha inscription.

The manifold mesh, masks and tool paths have already been made in stone_cut.
The mineral masks carry no photographic data, occlusion or baked illumination.
"""

import json

import bpy
import numpy as np
from shaders import Graph, rgb

MASK = "Rock · quartz, rain, moisture"
LETTER = "Inscription · group"
DEPTH = "Inscription · depth (m)"
TINT = {
    "roundelGneiss": "685f55",
    "roundelLip": "948476",
    "roundelCut": "682f24",
    "roundelOxide": "8d3025",
}


def attach(s, data, src):
    rec = data["name_stone"]
    index = rec["index"]
    _, title, _, mats = data["objects"][index]
    ob = s.objects[title]
    me = ob.data
    key = str(index)
    kind = src["f" + key]
    group = src["incision" + key].astype("i4")
    depth = src["depth" + key]
    assert [m.name for m in me.materials] == mats
    assert len(me.polygons) == len(group) == len(kind) == rec["polygons"]
    assert len(me.vertices) == len(depth) == rec["body_vertices"]
    assert set(mats) == set(TINT)
    me.attributes.new(LETTER, "INT", "FACE").data.foreach_set("value", group)
    me.attributes.new(DEPTH, "FLOAT", "POINT").data.foreach_set("value", depth)
    mask = me.color_attributes.new(name=MASK, type="FLOAT_COLOR", domain="POINT")
    mask.data.foreach_set("color", src["patina" + key].ravel())
    # Stop averaged normals at both sharp corners of the chisel.
    me.polygons.foreach_set(
        "use_smooth",
        np.isin(kind, [mats.index("roundelGneiss"), mats.index("roundelOxide")]),
    )
    i = src["i" + key]
    counts = np.diff(np.r_[src["o" + key], len(i)])
    corner = np.repeat(group, counts)
    for k, name in enumerate(rec["groups"], 1):
        ids = np.unique(i[corner == k])
        assert len(ids) > 0
        ob.vertex_groups.new(name=f"{k:02} · {name}").add(ids.tolist(), 1.0, "REPLACE")
    ob["depth_range_mm"] = [0.0, round(float(depth.max()) * 1000, 3)]
    ob["stone_masks"] = "R quartz / G runoff / B moisture. Model estimates, HDU 03"
    s["name_stone"] = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    me.update()


def finish(key):
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    mat.diffuse_color = rgb(TINT[key])
    tree = mat.node_tree
    g = Graph(tree)
    bs = tree.nodes["Principled BSDF"]
    bs.location = (1260, 175)
    tree.nodes["Material Output"].location = (1620, 175)
    bs.inputs["Metallic"].default_value = 0
    bs.inputs["Specular IOR Level"].default_value = 0.253
    bs.inputs["Coat Roughness"].default_value = 0.39
    wet = g.value("Wetness", -97, 1332)
    g.feed(bs.inputs["Coat Weight"], g.math(wet, 0.33, "MULTIPLY", 862, 1270))

    field = g.node("VertexColor", -1760, 977, "石英 · 水线 · 返潮")
    field.layer_name = MASK
    separate = g.node("SeparateXYZ", -1480, 977)
    g.feed(separate.inputs[0], field.outputs[0])
    vein, runoff, damp = separate.outputs
    xyz = g.node("TexCoord", -2010, -115, "Stone · metres").outputs["Object"]

    def noise(p, scale, x, y, label, detail):
        n = g.noise(p, scale, x, y, label)
        n.node.inputs["Detail"].default_value = detail
        n.node.inputs["Roughness"].default_value = 0.56
        return n

    def colours(socket, x, y, label, stops):
        ramp = g.node("ValToRGB", x, y, label)
        ramp.color_ramp.interpolation = "EASE"
        elements = ramp.color_ramp.elements
        for k, (h, tint) in enumerate(stops):
            e = elements[k] if k < 2 else elements.new(h)
            e.position = h
            e.color = rgb(tint)
        g.feed(ramp.inputs[0], socket)
        return ramp.outputs[0]

    flow = g.vec(xyz, (1, 0.49, 0.131), -1740, 408)
    run = noise(flow, 13.3, -1470, 516, "Rain · channels", 3.1)
    mass = noise(xyz, 3.56, -1460, 46, "Cleavage", 3.9)
    mineral = noise(xyz, 38.1, -1440, -445, "Quartz and feldspar", 2.7)
    flake = noise(xyz, 157, -1440, -918, "Mica", 1.7)
    grain = colours(
        mineral,
        -985,
        -452,
        "Minerals",
        [(0.362, "272421"), (0.555, "685f57"), (0.701, "b8aa95")],
    )
    if key in ("roundelGneiss", "roundelLip"):
        base = colours(
            mass,
            -1010,
            170,
            "Warm granite",
            [(0.296, "2e2c2b"), (0.504, "494441"), (0.732, "6a625c")],
        )
        pale = colours(
            run,
            -1008,
            623,
            "Pale intrusions",
            [(0.342, "685b4d"), (0.546, "ae9c83"), (0.716, "c4b499")],
        )
        base = g.mix(base, pale, vein, -570, 412)
        amount = g.math(runoff, 1.092, "MULTIPLY", -671, 958)
        stain = colours(
            run,
            -543,
            780,
            "Iron and rain",
            [(0.36, "f8eee0"), (0.491, "917f72"), (0.633, "383331")],
        )
        base = g.mix(base, stain, amount, -174, 658, "MULTIPLY")
        base = g.mix(base, grain, 0.255, 83, 402)
        base = g.mix(base, (0.268, 0.27, 0.184, 1), damp, 343, 690, "MULTIPLY")
        if key == "roundelLip":
            base = g.mix(base, rgb("a08d75"), 0.191, 512, 372)
        rough = 0.7
    else:
        # A porous red mineral wash at the bottom only. Cooler brown
        # occluded walls and the thin bare arris belong to the actual cut.
        colors = (
            [(0.302, "61251e"), (0.495, "852f25"), (0.729, "983e30")]
            if key == "roundelOxide"
            else [(0.268, "4e2821"), (0.523, "742f21"), (0.756, "92432e")]
        )
        base = colours(mass, -992, 164, "Oxide pigment", colors)
        gaps = g.math(g.math(mineral, 0.57, "SUBTRACT", -532, -115), 2.6, "MULTIPLY", -351, -102)
        base = g.mix(base, rgb("836453"), gaps, -110, 158)
        base = g.mix(base, (0.73, 0.704, 0.728, 1), runoff, 147, 510, "MULTIPLY")
        rough = 0.787
    dust = colours(flake, -591, -788, "Flecks", [(0.393, "403c38"), (0.629, "fff7e2")])
    base = g.mix(base, dust, 0.443, 616, 127, "MULTIPLY")
    # Sparse inclusions remain brightest on the unpainted field.
    speck = g.math(g.math(flake, 0.637, "SUBTRACT", -212, -1056), 2.18, "MULTIPLY", 122, -954)
    base = g.mix(base, rgb("a4957a" if key == "roundelOxide" else "c5b497"), speck, 750, 287)
    base = g.mix(base, (0.59, 0.58, 0.558, 1), wet, 912, 559, "MULTIPLY")
    g.feed(bs.inputs["Base Color"], base)
    g.feed(
        bs.inputs["Roughness"],
        g.math(
            g.math(mineral, 0.184, "MULTIPLY", 493, -144),
            rough - 0.092,
            "ADD",
            803,
            -91,
        ),
    )
    normal = None
    for j, (h, dist, strength) in enumerate(
        ((run, 0.027, 0.278), (mineral, 0.0059, 0.369), (flake, 0.00189, 0.284))
    ):
        bump = g.node(
            "Bump",
            23 + 359 * j,
            -443 - 126 * j,
            ("Fine channels", "Grain", "Mica relief")[j],
        )
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = dist
        g.feed(bump.inputs["Height"], h)
        if normal is not None:
            g.feed(bump.inputs["Normal"], normal)
        normal = bump.outputs[0]
    g.feed(bs.inputs["Normal"], normal)
    return mat
