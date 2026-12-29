"""Permanently installed library fittings. No dependence on a view or shot."""

import bpy
from shaders import Graph, rgb

GROUP = "21c · 阅览灯具 | Reading lights"
# Type, size, cross dimension, power and CCT-inspired linear tint.
FIXTURES = {
    ("shelf", 0): ("RECTANGLE", 2.11, 0.166, 13.2, (1, 0.831, 0.621)),
    ("shelf", 1): ("RECTANGLE", 2.11, 0.166, 15.2, (1, 0.946, 0.853)),
    ("porch", 0): ("DISK", 0.21, 0, 26.0, (1, 0.875, 0.716)),
    ("porch", 1): ("DISK", 0.21, 0, 32.5, (1, 0.895, 0.775)),
    ("foyer", 0): ("RECTANGLE", 2.17, 0.371, 65.0, (1, 0.895, 0.797)),
}


def fittings(scene, group, data):
    circuits = {}
    assert len(data["reading_rooms"]) == 18 and data["stack_loops"] > 2000
    for i, (key, xyz, code, angle, length) in enumerate(data["reading_lamps"]):
        spec = key, code, length
        if spec not in circuits:
            shape, x, y, energy, tint = FIXTURES[key, code]
            lamp = bpy.data.lights.new("Library · " + key + str(code), "AREA")
            lamp.shape = shape
            lamp.size = length
            if y:
                lamp.size_y = y
            lamp.energy = energy * length / x
            lamp.color = tint
            circuits[spec] = lamp
        obj = bpy.data.objects.new(f"阅览 · {key} {i + 1:02}", circuits[spec])
        group(GROUP).objects.link(obj)
        obj.location = xyz
        obj.rotation_euler.z = angle
        obj["reading_fixture"] = key
        obj["basis"] = "Local architectural approximation. Operating levels inferred."
    scene["reading_lights"] = len(data["reading_lamps"])
    scene["stack_loops"] = data["stack_loops"]


def make(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    g = Graph(tree)
    out = g.node("OutputMaterial", 515, 156)
    bs = g.node("BsdfPrincipled", 154, 147)
    g.feed(out.inputs[0], bs.outputs[0])
    if name == "stackLinen":
        m.diffuse_color = rgb("b6b1a6")
        pos = g.node("NewGeometry", -1540, 108).outputs["Position"]
        thread = g.noise(
            g.vec(pos, (1, 1, 0.134), -1170, 216), 125, -894, 206, "Plain weave"
        )
        g.feed(
            bs.inputs["Base Color"],
            g.mix(rgb("9d9583"), rgb("d7d6cd"), thread, -463, 391),
        )
        bs.inputs["Sheen Weight"].default_value = 0.286
        bs.inputs["Roughness"].default_value = 0.76
        bump = g.node("Bump", -264, 32)
        bump.inputs["Distance"].default_value = 0.00065
        bump.inputs["Strength"].default_value = 0.27
        g.feed(bump.inputs["Height"], thread)
        g.feed(bs.inputs["Normal"], bump.outputs[0])
    else:
        assert name == "stackTube"
        # Each matching area light does the irradiance sampling. Do not also
        # sample the small opal cover as a second light in the same housing.
        m.diffuse_color = rgb("f9e7c9")
        bs.inputs["Base Color"].default_value = rgb("f1eee3")
        bs.inputs["Roughness"].default_value = 0.452
        bs.inputs["Emission Color"].default_value = rgb("ffe6c8")
        bs.inputs["Emission Strength"].default_value = 1.814
        m.cycles.emission_sampling = "NONE"
    return m
