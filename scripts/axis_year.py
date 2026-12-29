"""Seasonal response of the central campus. All weights follow the shared calendar.

The species mix is an interpretation, not a botanical survey. Restrict colour
and leaf drop to local broadleaf slots. Leave camphor, ginkgo, shrubs, support
wood, branch UVs and the vine court's separate habits alone.
"""

import bpy
from film_finish import scale, socket
from seasons import YEAR, group
from shaders import Graph, rgb


def foliage(leaf):
    leaf["axis_leaf"] = True
    g = Graph(leaf.node_tree)
    nodes = g.tree.nodes
    clock = next(n for n in nodes if n.type == "GROUP" and n.node_tree.name == YEAR).outputs
    air = next(n for n in nodes if n.type == "GROUP" and n.node_tree.name == "Xiasha · Air")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    # Across trees use a stable object seed. Within a tree vary the flush in
    # metre-scale sprays. Keep the midrib, translucency and diffuse structure.
    # One uniform per tree. Material overrides on individual instances
    # make Cycles expand the very dense geometry for every affected object.
    code = g.node("Attribute", -3450, 4160, "Central grove · habit")
    code.attribute_type = "OBJECT"
    code.attribute_name = "axis_season"
    habit = code.outputs["Fac"]
    active = g.math(habit, 0.5, "GREATER_THAN", -3140, 4340)
    red = g.math(habit, 1.5, "GREATER_THAN", -3140, 4080)
    blossom = g.math(habit, 2.5, "GREATER_THAN", -3140, 3780)
    obj = g.node("ObjectInfo", -2850, 3580, "Specimen").outputs["Random"]
    geo = g.node("NewGeometry", -2850, 3150, "Leaf and twig")
    field = g.noise(geo.outputs["Position"], 1.36, -2590, 3640, "Bud sprays")
    order = g.math(field, g.math(obj, 0.23, "MULTIPLY", -2590, 3200), "ADD", -2350, 3470)
    buds = scale(
        g,
        order,
        0.452,
        0.85,
        0.06,
        g.math(0.32, g.math(blossom, 0.51, "MULTIPLY", -2790, 3890), "ADD", -2560, 3910),
        -2120,
        3650,
        "Early growth",
    )
    bloom = g.math(buds, clock["New leaves"], "MULTIPLY", -1890, 3560)
    amber = scale(g, order, 0.32, 0.96, 0.14, 0.79, -2120, 3220, "Crown exposure")
    fall = g.math(amber, clock["Autumn"], "MULTIPLY", -1890, 3200)
    honey = ("c9801b", "df9a24")
    copper = ("af491c", "db6824")
    petals = ("f4c2c4", "ffdad4")
    tips = ("9ac845", "c7d979")
    bloom = g.math(bloom, active, "MULTIPLY", -1840, 3860)
    fall = g.math(fall, active, "MULTIPLY", -1840, 2900)
    for j, kind in enumerate(("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT")):
        node = next(n for n in nodes if n.type == kind)
        pin = node.inputs[0]
        green = socket(node, pin.name)
        pink = g.mix(
            green,
            g.mix(rgb(tips[j]), rgb(petals[j]), blossom, -2060, 4770 - 310 * j),
            bloom,
            -1620,
            3810 - 360 * j,
        )
        tint = g.mix(
            pink,
            g.mix(rgb(honey[j]), rgb(copper[j]), red, -1840, 4770 - 310 * j),
            fall,
            -1350,
            3810 - 360 * j,
        )
        g.feed(pin, tint)
    # Island-based shedding with continuous transitions. A small proportion
    # of late leaves remains after the first snowfall.
    offset = g.math(geo.outputs["Random Per Island"], obj, "ADD", -1970, 4160)
    phase = g.math(offset, 0, "FRACT", -1730, 4120)
    rate = g.math(phase, 0.89, "MULTIPLY", -1480, 4120)
    state = g.math(rate, clock["Shed"], "ADD", -1240, 4120)
    amount = scale(g, state, 0.977, 1.29, 0, 1, -990, 4190, "Leaf fall")
    x, y = air.location
    thin = g.node("MixShader", x + 65, y + 182, "Open crown")
    bare = g.node("BsdfTransparent", x - 115, y + 476, "Twigs and sky")
    g.feed(thin.inputs[0], g.math(amount, active, "MULTIPLY", -750, 4190))
    g.feed(thin.inputs[1], air.inputs[0].links[0].from_socket)
    g.feed(thin.inputs[2], bare.outputs[0])
    air.location.x += 408
    out.location.x += 408
    g.feed(air.inputs[0], thin.outputs[0])
    return leaf


def winter_light():
    # A passing shower, with a clearer interval under the broken cloud.
    # Vary extinction for the whole scene, not by subject or image region.
    g = Graph(bpy.data.node_groups["Xiasha · Air"])
    density = g.tree.nodes["Extinction"].outputs[0]
    pins = [link.to_socket for link in density.links]
    snow = group(g, YEAR, -2110, -720).outputs["Snow"]
    multiplier = scale(g, snow, 0.09, 0.97, 1.0, 0.52, -1820, -710, "Clearing after snow")
    correction = g.math(density, multiplier, "MULTIPLY", -1110, -451)
    for pin in pins:
        g.feed(pin, correction)
    # Moist warm sandstone, retaining texture, normal and original base tint.
    stone = bpy.data.materials["peachstone"]
    g = Graph(stone.node_tree)
    bs = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    snow = group(g, YEAR, -750, 3080).outputs["Snow"]
    damp = g.mix(socket(bs, "Base Color"), (0.816, 0.745, 0.708, 1), snow, -500, 3070, "MULTIPLY")
    g.feed(bs.inputs["Base Color"], damp)


def install(s):
    import json
    from collections import Counter

    materials = {}
    counts = Counter()
    for ob in s.objects:
        if ob.type != "MESH" or not ob.data.name.startswith("Tree "):
            continue
        x, y, _ = ob.location
        if ob.get("reading_plant") == "canopy" or (350 < y < 501 and abs(x - 2.495) < 42):
            form = "honey" if ob.data.name in {"Tree 0", "Tree 2"} else "copper"
        elif 195 < y < 280 and abs(x - 2.495) < 57:
            form = "blossom" if ob.data.name in {"Tree 1", "Tree 3"} else "honey"
        else:
            continue
        assert not ob.get("wenyi_pit") and not ob.get("wenyi_crown")
        n = 0
        for slot in ob.material_slots:
            src = slot.material
            if not src.get("leaf_layer") or src.name == "pine":
                continue
            materials[src.name] = src
            n += 1
        assert n > 0
        counts[form] += 1
        ob["axis_habit"] = form
        ob["axis_season"] = float({"honey": 1, "copper": 2, "blossom": 3}[form])
    for leaf in materials.values():
        foliage(leaf)
    assert len(counts) == 3
    s["axis_phenology"] = json.dumps({"trees": counts, "materials": len(materials)}, sort_keys=True)
    winter_light()
    print("AXIS YEAR", s["axis_phenology"], flush=True)
