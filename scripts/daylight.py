"""One direct solar source, plus the measured cloudy sky dome.

Kloofendal is a full HDR sun exposure. Above 6 linear luminance units
its concentrated disk already acts as a second directional light. Use
one bounded source for the whole dome, with the same colour ratio and
one independently controllable Cycles sun for a consistent time of day.
"""

from math import radians

import bpy

# Direct irradiance, angular diameter, sky strength, cloud weight, camera EV.
BALANCE = {
    "sun": (4.87, 0.649, 1.077, 0.134, 0.128),
    "cloud": (0.256, 14, 0.732, 1, 0.288),
    "rain": (0.083, 17, 0.463, 1, 0.542),
    "after": (3.81, 1.356, 0.748, 0.44, 0.368),
    "dawn": (3.024, 1.284, 0.58, 0.37, 0.405),
    "dusk": (3.92, 1.143, 0.493, 0.245, 0.403),
    "blue": (0.216, 5, 0.231, 0.32, 0.878),
    "night": (0.071, 3, 0.062, 0.39, 1.245),
}


def install(s):
    tree = s.world.node_tree
    sky = next(n for n in tree.nodes if n.type == "TEX_ENVIRONMENT" and "kloofendal" in n.image.name)
    old = list(sky.outputs[0].links)
    if "Solar limit" in tree.nodes:
        return
    from shaders import Graph

    g = Graph(tree)
    # Move source nodes as a group for an editable node tree.
    for n in tree.nodes:
        if n.location.x < -300 and n.location.y >= -45:
            n.location.x -= 928
    luma = g.node("RGBToBW", -1026, 637, "Luminance")
    g.feed(luma.inputs[0], sky.outputs[0])
    limit = g.node("Math", -801, 637, "Solar limit")
    limit.operation = "MAXIMUM"
    limit.inputs[1].default_value = 6.0
    g.feed(limit.inputs[0], luma.outputs[0])
    gain = g.math(6.0, limit.outputs[0], "DIVIDE", -587, 637)
    corrected = g.node("VectorMath", -357, 428, "Sunless light field")
    corrected.operation = "SCALE"
    g.feed(corrected.inputs[0], sky.outputs[0])
    g.feed(corrected.inputs["Scale"], gain)
    for link in old:
        dest = link.to_socket
        tree.links.remove(link)
        g.feed(dest, corrected.outputs[0])
    s["directional_dome"] = True
    s.view_settings.look = "AgX - Medium High Contrast"
    s.cycles.diffuse_bounces = 3


def point_sky(s, az, setv):
    # Brightest sample u=1218.5/2048 in the measured equirectangular sky.
    origin = 90 + 360 * (1218.5 / 2048 - 0.5)
    node = s.world.node_tree.nodes["Sky rotation"]
    setv(node.inputs["Rotation"], "default_value", (0.0, 0.0, radians(az - origin)))


def foyer(s):
    if "Entry lights" in bpy.data.collections:
        return
    col = bpy.data.collections.new("Entry lights")
    s.collection.children.link(col)

    def area(p, w, h, watts):
        lamp = bpy.data.lights.new("廊灯", "AREA")
        lamp.shape = "RECTANGLE"
        lamp.size = w
        lamp.size_y = h
        lamp.color = (1.0, 0.851, 0.684)
        lamp.energy = watts
        lamp["day_power"] = watts
        o = bpy.data.objects.new("檐下 · 推定照明", lamp)
        col.objects.link(o)
        o.location = p

    for x in (47.013, 50.616):
        area((x, 275.573, 10.609), 0.235, 1.192, 28.0)
    for x in (-92.617, -98.191, -104.684):
        for i in range(7):
            y = 312.803 + i * 4.447
            if y < 340.014:
                area((x, y, 10.492), 0.527, 1.102, 7.58)
