"""Snow assembly. World-scale Poly Haven scans and editable Geometry Nodes.

The input mesh already describes exposed support, wind drifts and gaps.
No simulation cache, driver, per-frame random seed or instance duplication.
"""

import json
from math import sin, cos
import bpy
from campus_assets import CACHE, manifest
from shaders import Graph
from film_finish import scale
from phenology import START, END, time, year
from cinema import linear

DRIFT = "地表 · 风积雪 | Settling"
HEIGHT = "Snow · accumulation"
AIR = "Snow · falling"
STUDY = {"snowPrint", "snowSoft", "snowAir"}


def scan(g, key, origin_x, origin_y):
    roles = {v["kind"]: (path, v) for path, v in manifest().items() if v.get("material") == key}
    width = roles["Diffuse"][1]["millimetres"][0] * 0.001
    p = g.node("NewGeometry", origin_x - 1604, origin_y + 42, "Metric position").outputs["Position"]
    # Vary footfall direction slightly while keeping the 2 m scan in metres.
    mapping = g.node("Mapping", origin_x - 1305, origin_y + 164, "Flow · metres")
    g.feed(mapping.inputs[0], p)
    mapping.inputs["Rotation"].default_value.z = 1.589 if key == "snowPrint" else 0.39
    mapping.inputs["Scale"].default_value = (1 / width,) * 3
    field = g.node("TexNoise", origin_x - 1053, origin_y - 337, "Footfall drift")
    field.inputs["Scale"].default_value = 0.462
    field.inputs["Detail"].default_value = 1.42
    g.feed(field.inputs[0], p)
    wander = g.vec(field.outputs["Color"], (0.317, 0.742, 0.13), origin_x - 818, origin_y - 236)
    distorted = g.node("VectorMath", origin_x - 574, origin_y + 59, "Broken repeat")
    distorted.operation = "ADD"
    g.feed(distorted.inputs[0], mapping.outputs[0])
    g.feed(distorted.inputs[1], wander)
    result = {}
    for j, (role, (path, row)) in enumerate(roles.items()):
        tex = g.node("TexImage", origin_x - 315, origin_y + 533 - j * 473, role + " · " + key)
        im = bpy.data.images.load(str(CACHE / path), check_existing=True)
        im["material_source"] = "Poly Haven · CC0 · " + row["asset"]
        im["campus_cache"] = path
        im.colorspace_settings.name = row["colour"]
        im.use_half_precision = True
        tex.image = im
        tex.extension = "REPEAT"
        g.feed(tex.inputs[0], distorted.outputs[0])
        result[role] = tex.outputs[0]
    return result


def make(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (0.77, 0.826, 0.87, 1)
    g = Graph(m.node_tree)
    bs = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Specular IOR Level"].default_value = 0.236
    bs.inputs["Roughness"].default_value = 0.741
    if name == "snowAir":
        bs.inputs["Base Color"].default_value = (0.743, 0.804, 0.842, 1.0)
        bs.inputs["Emission Color"].default_value = (0.815, 0.853, 0.926, 1.0)
        bs.inputs["Emission Strength"].default_value = 0.673
        g.feed(bs.inputs["Alpha"], g.value(AIR, -408, -217))
    else:
        samples = scan(g, name, -979, 527)
        frost = g.mix(samples["Diffuse"], (0.734, 0.81, 0.862, 1.0), 0.486, -664, 932)
        grain = scale(g, samples["Displacement"], 0.19, 0.65, 0.627, 1.076, -672, 677, "Compaction")
        # More liquid water, crushed aggregate and soot in the first 18 mm.
        meter = g.node("TexCoord", -1763, 1921, "Height above support")
        local = g.node("SeparateXYZ", -1502, 1967)
        g.feed(local.inputs[0], meter.outputs["Object"])
        ridges = g.noise(meter.outputs["Object"], 22.7, -1485, 1693, "Frozen grit")
        grit = g.math(ridges, 0.037, "MULTIPLY", -1182, 1657)
        depth = g.math(local.outputs[2], grit, "ADD", -924, 1827)
        dry = scale(g, depth, 0.016, 0.049, 0.0, 1.0, -697, 1850, "Dry core")
        colour = g.mix(frost, grain, 1.0, -394, 856, "MULTIPLY")
        g.feed(bs.inputs[0], g.mix((0.189, 0.211, 0.238, 1), colour, dry, -159, 1563))
        rough = scale(g, samples["Rough"], 0.07, 0.945, 0.419, 0.955, -754, 229, "Melt")
        span = g.math(rough, 0.266, "SUBTRACT", -532, 188)
        g.feed(
            bs.inputs["Roughness"],
            g.math(0.266, g.math(span, dry, "MULTIPLY", -281, 189), "ADD", -72, 185),
        )
        height = g.node("Bump", -307, 172, "Pressed snow")
        height.inputs["Distance"].default_value = 0.063 if name == "snowPrint" else 0.034
        height.inputs["Strength"].default_value = 0.739
        g.feed(height.inputs["Height"], samples["Displacement"])
        slush = g.node("Bump", -185, -365, "Loose ice")
        slush.inputs["Strength"].default_value = 0.463
        slush.inputs["Distance"].default_value = 0.017
        g.feed(slush.inputs["Normal"], height.outputs[0])
        g.feed(slush.inputs["Height"], ridges)
        g.feed(bs.inputs["Normal"], slush.outputs[0])
    return m


def geo():
    t = bpy.data.node_groups.new(DRIFT, "GeometryNodeTree")
    t.is_modifier = True
    t.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    height = t.interface.new_socket(name="雪深 · Depth", in_out="INPUT", socket_type="NodeSocketFloat")
    height.default_value = 1.0
    height.min_value = 0.0
    height.max_value = 1.7
    t.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    g = Graph(t)

    def node(name, x, y):
        n = t.nodes.new(name)
        n.location = (x, y)
        return n

    group = node("NodeGroupInput", -1328, 684)
    out = node("NodeGroupOutput", 775, 612)
    pos = node("GeometryNodeInputPosition", -1493, -263).outputs[0]
    sep = g.node("SeparateXYZ", -1283, 16)
    g.feed(sep.inputs[0], pos)
    # Original levels are encoded in pivot Z. Recess at the exposed edge
    # and let clumps grow out of the substrate instead of fading in.
    original = sep.outputs[2]
    depth = g.math(group.outputs[1], 1.0, "SUBTRACT", -1102, 530)
    change = g.math(depth, original, "MULTIPLY", -871, 526)
    noise = g.noise(pos, 7.89, -1268, -288, "Snow crystals · 13 cm")
    relief = g.math(g.math(noise, 0.5, "SUBTRACT", -964, -181), 0.019, "MULTIPLY", -757, -177)
    mass = g.value(HEIGHT, -1376, 290)
    melt = g.math(1.0, mass, "SUBTRACT", -1125, 272)
    state = g.math(melt, 1.765, "POWER", -896, 272)
    shift = g.math(state, -0.121, "MULTIPLY", -674, 288)
    field = g.math(change, shift, "ADD", -462, 491)
    total = g.math(field, relief, "ADD", -234, 333)
    move = g.node("CombineXYZ", -33, 225)
    g.feed(move.inputs[2], total)
    alter = node("GeometryNodeSetPosition", 203, 626)
    g.feed(alter.inputs["Geometry"], group.outputs[0])
    g.feed(alter.inputs["Offset"], move.outputs[0])
    smooth = node("GeometryNodeSetShadeSmooth", 492, 620)
    smooth.domain = "FACE"
    g.feed(smooth.inputs["Geometry"], alter.outputs[0])
    g.feed(out.inputs[0], smooth.outputs[0])
    t["climate"] = True
    return t


def install(s, summary, src=None):
    from campus_edit import ease

    t = geo()
    mist = bpy.data.materials["snowAir"].node_tree
    mist["climate"] = True
    mask = t.nodes[HEIGHT].outputs[0]
    vis = mist.nodes[AIR].outputs[0]
    effects = [o for o in s.objects if o.get("weather_effect")]
    wood = {}
    for o in effects:
        if o["weather_effect"] == "bank":
            mod = o.modifiers.new("积雪 · 厚度与颗粒", "NODES")
            mod.node_group = t
        elif o["weather_effect"] == "bough":
            if o.data not in wood:
                o.shape_key_add(name="Beneath bark", from_mix=False)
                key = o.shape_key_add(name="Branch snow", from_mix=False)
                key.data.foreach_set("co", src[o["exposed"]].ravel())
                wood[o.data] = key
        elif o["weather_effect"] == "flurry":
            o.visible_shadow = False
            o.visible_diffuse = False
            o.visible_glossy = False
            o.visible_transmission = False
        else:
            raise ValueError(o["weather_effect"])
    first = START + 117
    hidden = True
    bases = {obj.name: obj.location.copy() for obj in effects}
    for f in range(first - 1, END + 2):
        hidden = f < first or f > END
        controls = year(time(f))[0]
        mask.default_value = 0.0 if hidden else controls[4]
        vis.default_value = 0.0 if hidden else ease((time(f) - 2.511) / 0.524)
        for socket in (mask, vis):
            socket.keyframe_insert("default_value", frame=f)
        for key in wood.values():
            key.value = 0.0 if hidden else controls[4] ** 0.579
            key.keyframe_insert("value", frame=f)
        for obj in effects:
            if f in (first - 1, first, END, END + 1):
                obj.hide_render = obj.hide_viewport = hidden
                obj.keyframe_insert("hide_render", frame=f)
                obj.keyframe_insert("hide_viewport", frame=f)
            if obj["weather_effect"] == "flurry":
                q = (f - first) / 24.0
                speed = obj["speed"]
                a = obj["phase"]
                base = bases[obj.name]
                obj.location = (
                    base.x + q * speed[0] + 0.242 * sin(a + 1.85 * q),
                    base.y + q * speed[1] + 0.116 * cos(a + 2.195 * q),
                    base.z + q * speed[2] + 0.105 * sin(a + 1.772 * q),
                )
                obj.keyframe_insert("location", frame=f)
    for owner in [*effects, mist, t, *(me.shape_keys for me in wood)]:
        linear(owner)
    s["winter_meshes"] = json.dumps(summary, ensure_ascii=False)
    s["winter_active"] = [first, END]
    s.frame_set(s.frame_current)
    print("WINTER", len(effects), first, END, flush=True)
