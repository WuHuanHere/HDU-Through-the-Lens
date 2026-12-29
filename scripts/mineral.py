"""Metre-scaled weathering for the roundel monolith. No images or baked shadows."""

import bpy
from shaders import Graph, rgb


def rock(key):
    m = bpy.data.materials.new(key)
    m.diffuse_color = rgb("716355")
    m.use_nodes = True
    net = m.node_tree
    graph = Graph(net)
    bs = net.nodes.get("Principled BSDF")
    bs.location = (735, 113)
    net.nodes.get("Material Output").location = (1093, 113)
    p = graph.node("NewGeometry", -1750, 210).outputs["Position"]
    long = graph.vec(p, (3.7, 1.26, 0.32), -1490, 270)
    run = graph.noise(long, 2.53, -1260, 366, "Oxide streaks")
    cut = graph.noise(p, 0.83, -1266, 692, "Weathered patches")
    grain = graph.noise(p, 29.1, -1101, -169, "Aggregate")
    mica = graph.noise(p, 146, -1101, -527, "Flecks")

    def band(source, x, y, colours, stops, name):
        sw = graph.node("ValToRGB", x, y, name)
        sw.color_ramp.interpolation = "EASE"
        elements = sw.color_ramp.elements
        for i, (h, c) in enumerate(zip(stops, colours)):
            point = elements[i] if i < 2 else elements.new(h)
            point.position = h
            point.color = rgb(c)
        graph.feed(sw.inputs[0], source)
        return sw.outputs[0]

    a = band(
        run, -866, 418, ["28211e", "53463f", "857362", "bcb097"], [0.233, 0.423, 0.583, 0.744], "Rust"
    )
    b = band(cut, -836, 721, ["46392d", "847265", "c7bc9e"], [0.34, 0.556, 0.67], "Lighter layer")
    c = band(grain, -673, 3, ["291b14", "837466", "d5c29f"], [0.36, 0.512, 0.646], "Crystals")
    d = band(mica, -649, -456, ["46433f", "fff4dc"], [0.378, 0.64], "Calcite")
    base = graph.mix(a, b, 0.46, -345, 617)
    base = graph.mix(base, c, 0.436, -69, 511)
    base = graph.mix(base, d, 0.74, 261, 366, "MULTIPLY")
    graph.feed(bs.inputs["Base Color"], base)
    graph.feed(bs.inputs["Roughness"], graph.math(grain, 0.21, "ADD", 123, 97))
    fine = graph.node("Bump", -315, -526)
    graph.feed(fine.inputs["Height"], mica)
    fine.inputs["Strength"].default_value = 0.46
    fine.inputs["Distance"].default_value = 0.0021
    n = graph.node("Bump", 37, -363)
    graph.feed(n.inputs["Height"], grain)
    graph.feed(n.inputs["Normal"], fine.outputs[0])
    n.inputs["Distance"].default_value = 0.008
    n.inputs["Strength"].default_value = 0.42
    wide = graph.node("Bump", 349, -248)
    graph.feed(wide.inputs["Height"], run)
    graph.feed(wide.inputs["Normal"], n.outputs[0])
    wide.inputs["Distance"].default_value = 0.063
    wide.inputs["Strength"].default_value = 0.261
    graph.feed(bs.inputs["Normal"], wide.outputs[0])
    return m
