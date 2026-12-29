"""Soft sky fill and one global daylight response. Scene-linear, prior to AgX.

The luminance curve is exposure invariant within a weather preset. No frame
statistics, view masks, artificial local lights or previous-frame history.
The same response is used on the older cuts, both walks and still cameras.
"""

import bpy
from film_finish import socket
from shaders import Graph

# direct, angular diameter (degrees), sky, overcast fraction, exposure
SUN = (5.9, 0.66, 0.868, 0.032, 0.113)
LIGHT = (1.0, 0.914, 0.796)
TINT = (0.927, 0.969, 1.0)
KNEE = 0.026
POWER = 1.78
# Sharper, sunlit pools in the vine pergola. The enclosed pedestrian
# passage instead needs diffuse bounce and a more generous response below
# 3% linear luminance. Neither setting is animated within a take.
PROFILES = {
    "sun": (SUN, 0.71, 0.57, 0.014),
    "dapple": ((6.27, 0.571, 0.738, 0.025, 0.136), 1.28, 0.0, 0.0043),
    "passage": ((5.59, 0.72, 1.038, 0.043, 0.107), 2.34, 1.0, 0.024),
}

SCALE = "Clear sky · optical density"
LIFT = "Shade · toe"
WIDTH = "Shade · inverse pivot"
GROUP = "Xiasha · Day print"


def materials():
    def multiply(m, node, tint, y):
        g = Graph(m.node_tree)
        pin = node.inputs[0]
        prior = socket(node, pin.name)
        g.feed(pin, g.mix(prior, tint, 1, 491, y, "MULTIPLY"))

    for m in bpy.data.materials:
        if not m.node_tree or not (m.get("leaf_layer") or m.name == "peachstone"):
            continue
        bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if m.name == "peachstone":
            # Sandstone, referenced against the front-on daylight photograph.
            multiply(m, bs, (0.846, 0.749, 0.61, 1), 2321)
            bs.inputs["Specular IOR Level"].default_value = 0.245
        else:
            tr = next(n for n in m.node_tree.nodes if n.type == "BSDF_TRANSLUCENT")
            multiply(m, tr, (1.53, 1.496, 1.38, 1), 1981)
            multiply(m, bs, (1.19, 1.162, 1.181, 1), 1719)
            mix = next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER")
            mix.inputs[0].default_value += 0.059


def install(s):
    assert not s.compositing_node_group and not s.get("day_print")
    materials()
    # Rein in the apparent brightness of clear sky, with the lighting and
    # reflections still using the calibrated undimmed dome.
    g = Graph(s.world.node_tree)
    colour = g.tree.nodes["Skylight"].inputs[0]
    original = colour.links[0].from_socket
    view = g.node("LightPath", -410, -920, "Ray · incident").outputs["Is Camera Ray"]
    density = g.value(SCALE, -400, -732)
    weight = g.math(view, density, "MULTIPLY", -141, -826)
    g.feed(colour, g.mix(original, (0.69, 0.732, 0.819, 1), weight, 108, -852, "MULTIPLY"))
    t = bpy.data.node_groups.new(GROUP, "CompositorNodeTree")
    t.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    s.compositing_node_group = t
    s.render.use_compositing = True
    g = Graph(t)
    layers = t.nodes.new("CompositorNodeRLayers")
    layers.location = (-1134, 571)
    image = layers.outputs["Image"]
    y = t.nodes.new("CompositorNodeRGBToBW")
    y.location = (-831, 120)
    g.feed(y.inputs[0], image)
    # y' = y * (1 + lift / (1 + y/knee)^power). Black stays black, same
    # multiplier for R,G,B, strictly increasing through the whole range.
    gain = g.value(LIFT, -200, 383)
    v = g.math(y.outputs[0], 0.0, "MAXIMUM", -633, 125)
    v = g.math(v, g.value(WIDTH, -631, -112), "MULTIPLY", -432, 125)
    v = g.math(v, 1.0, "ADD", -231, 125)
    v = g.math(v, POWER, "POWER", -30, 125)
    v = g.math(gain, v, "DIVIDE", 171, 125)
    v = g.math(1.0, v, "ADD", 372, 125)
    scale = g.node("VectorMath", 595, 513, "Linear RGB · scale")
    scale.operation = "SCALE"
    g.feed(scale.inputs[0], image)
    g.feed(scale.inputs["Scale"], v)
    out = t.nodes.new("NodeGroupOutput")
    out.location = (860, 513)
    g.feed(out.inputs[0], scale.outputs[0])
    s["day_print"] = True


def point(s, key, setv):
    _, gain, density, knee = PROFILES.get(key, (None, 0.0, 0.0, KNEE))
    setv(s.compositing_node_group.nodes[WIDTH].outputs[0], "default_value", 1 / knee)
    setv(s.compositing_node_group.nodes[LIFT].outputs[0], "default_value", gain)
    setv(s.world.node_tree.nodes[SCALE].outputs[0], "default_value", density)
