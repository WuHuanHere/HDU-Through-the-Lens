"""Single-scattering approximation for direct views. The sky and surface shaders share horizon radiance."""

from math import cos, pi, radians, sin

import bpy
import numpy as np
from mathutils import Vector
from shaders import Graph

name = "Xiasha · Air"
horizon = {
    "sun": ((0.46, 0.565, 0.745), 1500),
    "cloud": ((0.45, 0.505, 0.57), 1150),
    "dawn": ((0.43, 0.345, 0.30), 1330),
    "after": ((0.465, 0.486, 0.545), 1610),
    "rain": ((0.265, 0.306, 0.375), 675),
    "dusk": ((0.347, 0.198, 0.148), 1260),
    "blue": ((0.059, 0.099, 0.17), 1190),
    "night": ((0.009, 0.019, 0.037), 1320),
}


def setup(s, group):
    tree = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for socket in ["INPUT", "OUTPUT"]:
        tree.interface.new_socket(name="Surface", in_out=socket, socket_type="NodeSocketShader")
    g = Graph(tree)
    inp = tree.nodes.new("NodeGroupInput")
    inp.location = (-240, -360)
    out = tree.nodes.new("NodeGroupOutput")
    out.location = (640, 50)
    light = g.node("LightPath", -1390, 250)
    inv = g.value("Extinction", -1320, -340)
    scale = g.math(light.outputs["Ray Length"], inv, "MULTIPLY", -1050, 75)
    trans = g.math(scale, 0.0, "EXPONENT", -824, 79)
    haze = g.math(1.0, trans, "SUBTRACT", -620, 84)
    mask = g.math(haze, light.outputs["Is Camera Ray"], "MULTIPLY", -380, 84)
    mix = g.node("MixShader", 320, 60)
    tint = g.node("Emission", -105, 380, "Horizon")
    g.feed(mix.inputs[0], mask)
    g.feed(mix.inputs[1], inp.outputs[0])
    g.feed(mix.inputs[2], tint.outputs[0])
    g.feed(out.inputs[0], mix.outputs[0])
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        if m.name not in ("lit", "lamp"):
            m.cycles.emission_sampling = "NONE"
        graph = m.node_tree
        node = next((n for n in graph.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if node is None or not node.inputs[0].is_linked:
            continue
        link = node.inputs[0].links[0].from_socket
        air = graph.nodes.new("ShaderNodeGroup")
        air.node_tree = tree
        air.location = node.location.copy()
        node.location.x += 251
        graph.links.new(link, air.inputs[0])
        graph.links.new(air.outputs[0], node.inputs[0])
    g = Graph(s.world.node_tree)
    coord = g.node("TexCoord", -345, -571)
    z = g.node("SeparateXYZ", -112, -591)
    g.feed(z.inputs[0], coord.outputs["Generated"])
    edge = g.math(z.outputs[2], 0.0, "ABSOLUTE", 126, -584)
    ratio = g.math(edge, 8.2, "MULTIPLY", 358, -465)
    ratio.node.name = ratio.node.label = "Horizon falloff"
    amount = g.math(1.0, ratio, "SUBTRACT", 579, -401)
    sky = g.tree.nodes["Skylight"]
    out = next(n for n in g.tree.nodes if n.type == "OUTPUT_WORLD")
    out.location.x = 1380
    mix = g.node("MixShader", 1080, 270)
    color = g.node("Background", 811, -100, "Horizon")
    g.feed(mix.inputs[0], amount)
    g.feed(mix.inputs[1], sky.outputs[0])
    g.feed(mix.inputs[2], color.outputs[0])
    g.feed(out.inputs[0], mix.outputs[0])

    def spot(p, q, power, angle=55, c=(1, 0.58, 0.31)):
        l = bpy.data.lights.new("Facade", "SPOT")
        l.energy = 0
        l["peak"] = power
        l.color = c
        l.spot_size = radians(angle)
        l.spot_blend = 0.73
        l.shadow_soft_size = 0.43
        o = bpy.data.objects.new("Facade light", l)
        group("81 · 洗墙灯 | Inferred").objects.link(o)
        o.location = p
        o.rotation_euler = (Vector(q) - Vector(p)).to_track_quat("-Z", "Y").to_euler()

    from gate_profile import EAST, WEST

    if s.get("edition", 0) >= 14:
        WEST, EAST = -16.0, 21.30
    for x in [WEST, EAST]:
        for dx in [-2.32, 2.32]:
            spot((x + dx, -1.42, 0.41), (x + dx, 1.46, 5), 730, 71)
    for x in (-29, -18, -6, 6, 18, 30, 40):
        spot((x, -2.2, 0.27), (x, 3.8, 8.14 + max(0, x - 17) * 0.23), 3050, 72, (1, 0.44, 0.23))
    for x in (34.14, 38.9):
        spot((x, -4, 0.46), (x, 4, 14), 10400, 49)
        spot((x, 12.9, 0.56), (x, 5.6, 16), 6870, 38)
    spot((49.7, 3.1, 0.41), (38.1, 4, 15), 8770, 44)
    if s.get("edition", 0) >= 14:
        spot((36, -4, 10.3), (34.48, 3.3, 23.4), 6200, 36)
    else:
        spot((36, -4, 9.5), (34.6, 5.9, 27), 7300, 36)
    if "forum" in s:
        p = s["forum"]
        cx, cy, r, h, w, z = (
            p[q] for q in ("centre_x", "centre_y", "pier_radius", "top", "pool_r", "platform")
        )
        for j in range(3):
            a = j * 2 * pi / 3 - pi / 6
            x, y = cx + r * cos(a), cy + r * sin(a)
            for sign in (-1, 1):
                # Ground washers follow the radial flights, leaving the walk clear.
                t = a + sign * 0.465
                spot(
                    (
                        cx + 9.55 * cos(t),
                        cy + 9.55 * sin(t),
                        z + (0.73 if s.get("edition", 0) >= 22 else 0.38),
                    ),
                    (x, y, z + 0.48 * h),
                    10180 if s.get("edition", 0) >= 23 else 7162 if s.get("edition", 0) >= 22 else 3055,
                    39,
                    (1, 0.516, 0.19) if s.get("edition", 0) >= 22 else (1, 0.594, 0.327),
                )
                # The downlights below the ring light both the inner basin and the relief.
                t = a + sign * 0.637
                spot(
                    (cx + (r - 0.108) * cos(t), cy + (r - 0.108) * sin(t), z + (h - z) * 0.80),
                    (cx + (w - 0.3) * cos(t), cy + (w - 0.3) * sin(t), z),
                    932 if s.get("edition", 0) >= 22 else 616,
                    31,
                    (1, 0.646, 0.423),
                )
    else:
        for x in (-2, 6.2):
            spot((x, 311.5, 1.36), (x, 318, 11), 7060, 49)
    for x in (-16, -5, 6, 17):
        spot((x, 503, 1.17), (x, 531, 22), 16800, 38)
    rain(group, s)


def rain(group, s):
    # A movable, periodic simulation volume, local to the view. No image overlays.
    rng = np.random.default_rng(135)
    n = 18400
    pos = rng.uniform((-31, -31, -20), (31, 31, 38), (n, 1, 3))
    shapes = np.array([[[0.003, 0.003, 0], [-0.003, -0.003, 0], [0.012, 0, -0.153]]])
    v = (pos + shapes * rng.uniform(0.56, 1.45, (n, 1, 1))).reshape(-1, 3)
    me = bpy.data.meshes.new("Rain streaks")
    me.from_pydata(v.tolist(), [], np.arange(3 * n).reshape(-1, 3).tolist())
    mat = bpy.data.materials.new("Droplets")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.049
    bs.inputs["Alpha"].default_value = 0.278
    bs.inputs["Emission Color"].default_value = (0.5, 0.58, 0.72, 1)
    bs.inputs["Emission Strength"].default_value = 0.66
    me.materials.append(mat)
    obj = bpy.data.objects.new("Rain", me)
    group("80 · Sky").objects.link(obj)
    obj.visible_shadow = False
    con = obj.constraints.new("COPY_LOCATION")
    con.use_offset = True
    for j in (0, 48):
        obj.location = (0.02 * j, 0, -0.28 * j)
        obj.keyframe_insert("location", frame=j)
    for curve in (
        obj.animation_data.action.layers[0].strips[0].channelbag(obj.animation_data.action_slot).fcurves
    ):
        curve.modifiers.new("CYCLES")
        for p in curve.keyframe_points:
            p.interpolation = "LINEAR"
