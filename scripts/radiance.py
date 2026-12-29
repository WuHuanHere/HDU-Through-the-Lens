"""Native world nodes for low sun and twilight, shared by all cameras.

The HDRIs are light sources, not location records. Keep their actual
horizons level. Place the Cycles sun on the dominant lobe of the sky.
The disk limit stops it casting two superimposed sets of hard shadows.
"""

from math import radians

import bpy
from shaders import Graph
from sky_maps import entries, validate

# Sun, angular diameter, dome, tint, direct colour, EV, approximate horizon, slope.
# The brightest part of the twilight sky is a reflection on clouds. The
# direct source goes out after sunset. The same field lights the night sky.
BALANCE = {
    "dawn": (
        3.269,
        1.12,
        0.372,
        (1, 0.887, 0.796),
        (1, 0.644, 0.408),
        0.624,
        (0.583, 0.483, 0.436),
        18.7,
    ),
    "after": (
        3.56,
        1.44,
        0.619,
        (1, 0.981, 0.923),
        (1, 0.782, 0.562),
        0.449,
        (0.576, 0.545, 0.568),
        16.7,
    ),
    "dusk": (
        3.847,
        0.934,
        0.333,
        (1, 0.891, 0.813),
        (1, 0.504, 0.224),
        0.662,
        (0.491, 0.363, 0.327),
        21.4,
    ),
    "blue": (0, 6, 0.079, (0.723, 0.953, 1), (1, 1, 1), 0.938, (0.112, 0.143, 0.246), 15.5),
    "night": (
        0.058,
        3,
        0.029,
        (0.442, 0.619, 1),
        (0.53, 0.699, 1),
        1.254,
        (0.012, 0.022, 0.045),
        12.75,
    ),
}


def install(s):
    tree = s.world.node_tree
    if s.get("typed_skies"):
        return
    g = Graph(tree)
    nodes = tree.nodes
    daylight = nodes["Tint"].inputs[1].links[0].from_socket
    rotation = nodes["Sky rotation"]
    for n in nodes:
        if n.location.y > -100 and n.location.x <= 99:
            n.location.x -= 2020
    # Four independent cards, one shared azimuth control. Keep the existing
    # cloud blend and sun normalization intact for cloudy and sunny days.
    mix = daylight
    for i, (key, path, rec) in enumerate(entries()):
        if not validate(path.read_bytes(), rec):
            raise ValueError("Unexpected HDRI " + str(path))
        img = bpy.data.images.load(str(path), check_existing=True)
        img.use_half_precision = True
        assert list(img.size) == rec["pixels"] and img.colorspace_settings.name.startswith("Linear")
        img["sky_source"] = "Poly Haven"
        img["attribution"] = " / ".join(rec["authors"]) + " · CC0 · " + rec["page"]
        img["sha256"] = rec["sha256"]
        info = rec["measurement"]
        x = info["peak_pixel_xy"][0]
        s["bearing_" + key] = 90 + 360 * ((x + 0.5) / img.size[0] - 0.5)
        s["altitude_" + key] = info["altitude_deg"]
        y = 1110 - 493 * i
        n = g.node("TexEnvironment", -1870, y, rec["id"])
        n.image = img
        g.feed(n.inputs[0], rotation.outputs[0])
        luminance = g.node("RGBToBW", -1577, y + 52)
        g.feed(luminance.inputs[0], n.outputs[0])
        bounded = g.math(luminance.outputs[0], 6.0, "MAXIMUM", -1366, y + 52)
        scale = g.math(6.0, bounded, "DIVIDE", -1155, y + 52)
        rgb = g.node("VectorMath", -936, y, "Sky colour · " + key)
        rgb.operation = "SCALE"
        g.feed(rgb.inputs[0], n.outputs[0])
        g.feed(rgb.inputs["Scale"], scale)
        alpha = g.value("Sky · " + key, -696, y + 87)
        mix = g.mix(mix, rgb.outputs[0], alpha, -444, y)
    g.feed(nodes["Tint"].inputs[1], mix)
    s["typed_skies"] = True


def point(s, key, az, elevation, setv):
    tree = s.world.node_tree.nodes
    choice = "blue" if key == "night" else key
    for label in ("dawn", "after", "dusk", "blue"):
        setv(tree["Sky · " + label].outputs[0], "default_value", float(choice == label))
    slope = BALANCE[key][-1] if key in BALANCE else 8.2
    setv(tree["Horizon falloff"].inputs[1], "default_value", slope)
    if key in BALANCE:
        origin = s["bearing_" + choice]
        rot = (0.0, 0.0, radians(az - origin))
        setv(tree["Sky rotation"].inputs["Rotation"], "default_value", rot)
        if key != "night":
            elevation = s["altitude_" + choice]
    return elevation
