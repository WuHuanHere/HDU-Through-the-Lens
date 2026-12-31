"""Shared animated phenology and directional deposition, before the aerial perspective.

No camera-space mapping. Street abscissae come from the same matched w515737240
that generated the asphalt. Unpainted paths and roofs also collect snow. Only
the optional seasonal study uses time compression. All other light presets
retain their chosen leaf colour and snow-free surfaces.
"""

import bpy
from film_finish import scale, socket
from phenology import CONTROLS, END, START, time, year
from seasonal_foliage import (
    AUTUMN_OPENNESS_WEIGHT,
    DORMANCY_NORMALIZER,
    is_evergreen,
    MAX_WINTER_OPENNESS,
    SHED_OPENNESS_WEIGHT,
    record as foliage_record,
)
from shaders import Graph, rgb
from surface_classes import GROUND

YEAR = "学林 · 一年 | Calendar"
FROST = "小雪 · 积留 | Retention"
PAVEMENT = "小雪 · 融化 | Melt"
TARMAC = {"road", "mastic", "patch", "cycle", "stripe", "yellow", "coldpaint"}
CAPS = {
    "border",
    "islet",
    "steps",
    "cap",
    "coping",
    "soil",
    "grass",
    "kerb",
    "greenroof",
    "roof",
    "roofRepair",
    "rooftile",
    "roofFelt",
    "blackfelt",
    "sill",
    "railgrey",
}
BARK = {"bark", "kamBark", "planeBark", "cedarBark", "willowBark"}


def layer(name, outputs):
    t = bpy.data.node_groups.new(name, "ShaderNodeTree")
    g = Graph(t)
    for label in outputs:
        t.interface.new_socket(name=label, in_out="OUTPUT", socket_type="NodeSocketFloat")
    return g, t.nodes.new("NodeGroupOutput")


def group(g, name, x, y):
    n = g.node("Group", x, y, name)
    n.node_tree = bpy.data.node_groups[name]
    return n


def point(s, frame, setv, active):
    controls, lighting = year(time(s.frame_current if frame is None else frame))
    nodes = bpy.data.node_groups[YEAR].nodes
    for label, v in zip(CONTROLS, controls):
        setv(nodes[label].outputs[0], "default_value", v if active else 0.0)
    return lighting


def mask(g, v, lo, hi, x, y):
    return scale(g, v, lo, hi, 0.0, 1.0, x, y, "Accumulation")


def calendar():
    g, out = layer(YEAR, CONTROLS)
    out.location = 400, 50
    for j, label in enumerate(CONTROLS):
        g.feed(out.inputs[j], g.value(label, -41, 362 - 157 * j))


def street(line):
    """Wet road through the thaw. Fresh accumulation between wheel tracks and at curbs."""
    g, out = layer(PAVEMENT, ("Retention",))
    out.location = (1777, 53)
    p = g.node("NewGeometry", -2930, 128).outputs["Position"]
    x, y = g.node("SeparateXYZ", -2688, 254).outputs[:2]
    g.feed(x.node.inputs[0], p)
    # Small, piecewise-linear street profile. Avoid assuming that the street
    # parallels an axis. Beyond the last supplied span, the verge term is zero.
    h = line[0][1]
    for i, ((u, v), (w, z)) in enumerate(zip(line, line[1:])):
        a = g.node("MapRange", -2351 + 201 * i, 633 + 226 * (i % 2), f"OSM · {i + 1}")
        a.clamp = True
        for pin, num in zip(a.inputs, (x, u, w, 0.0, z - v)):
            g.feed(pin, num)
        h = g.math(h, a.outputs[0], "ADD", -2164 + 201 * i, 377)
    dy = g.math(y, h, "SUBTRACT", -211, 52)
    d = g.math(dy, 0.0, "ABSOLUTE", 8, 46)
    off = g.noise(g.vec(p, (0.41, 2.2, 0.69), -141, -437), 1.37, 68, -367, "Tyre edges")
    drift = g.math(off, 1.55, "MULTIPLY", 286, -203)
    r = g.math(d, drift, "ADD", 519, 48)
    edge = mask(g, r, 4.526, 5.356, 748, 360)
    belt = mask(g, r, 5.1, 6.7, 753, -10)
    fringe = g.math(edge, belt, "SUBTRACT", 986, 328)
    centre = mask(g, r, 0.614, 1.19, 756, -346)
    stripe = g.math(1.0, centre, "SUBTRACT", 985, -344)
    raw = g.math(fringe, g.math(stripe, 0.24, "MULTIPLY", 1198, -209), "ADD", 1415, 115)
    g.feed(out.inputs[0], raw)


def frost():
    g, out = layer(FROST, ("Snow", "Pigment"))
    t = g.tree
    for label in ("Deposit", "Needles", "Porosity"):
        t.interface.new_socket(name=label, in_out="INPUT", socket_type="NodeSocketFloat")
    inp = t.nodes.new("NodeGroupInput")
    inp.location = (-1484, 791)
    out.location = 1400, 442
    clock = group(g, YEAR, -1493, 1185)
    geom = g.node("NewGeometry", -1741, 147, "Orientation")
    p = geom.outputs["Position"]
    z = g.node("SeparateXYZ", -1476, 213)
    g.feed(z.inputs[0], geom.outputs["True Normal"])
    # Correct backface flips. A thin leaf can catch powder on either side.
    neg = g.math(geom.outputs["Backfacing"], 2.0, "MULTIPLY", -1470, -34)
    n = g.math(1.0, neg, "SUBTRACT", -1259, -20)
    sign = g.math(z.outputs[2], n, "MULTIPLY", -1036, 183)
    ab = g.math(z.outputs[2], 0.0, "ABSOLUTE", -1027, 422)
    up = g.math(sign, g.math(ab, inp.outputs[1], "MULTIPLY", -814, 460), "MAXIMUM", -615, 249)
    slope = mask(g, up, 0.176, 0.911, -426, 231)
    blot = g.noise(p, 0.886, -1270, -382, "Melt pools · m")
    grit = g.noise(p, 12.8, -1019, -593, "Fresh crystals · cm")
    mass = g.noise(g.vec(p, (0.227, 0.341, 0.496), -1542, -1066), 1.46, -1223, -876, "Lee side · gusts")
    drift = g.math(g.math(mass, 0.5, "SUBTRACT", -991, -966), 1.125, "MULTIPLY", -782, -861)
    body = g.math(blot, drift, "ADD", -748, -267)
    field = g.math(body, g.math(grit, 0.522, "MULTIPLY", -764, -481), "ADD", -556, -278)
    cov = g.math(field, inp.outputs[0], "ADD", -343, -194)
    threshold = g.math(clock.outputs["Snow"], 0.962, "MULTIPLY", -474, 816)
    cover = mask(g, g.math(cov, threshold, "ADD", -92, -76), 1.537, 1.946, 124, 16)
    amount = g.math(slope, cover, "MULTIPLY", 380, 318)
    over = g.math(amount, inp.outputs[2], "MULTIPLY", 666, 441)
    g.feed(out.inputs[0], g.math(over, clock.outputs["Snow"], "MULTIPLY", 941, 577))
    g.feed(out.inputs[1], g.math(0.647, g.math(grit, 0.633, "MULTIPLY", 241, -438), "ADD", 927, -204))


def glaze(m):
    name = m.name
    blade = bool(m.get("leaf_layer"))
    g = Graph(m.node_tree)
    t = g.tree
    bs = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bs:
        return False
    leaf = t.nodes.get("Autumn")
    deciduous = name.endswith(("Red", "Fan")) or name.startswith("plum")
    clock = group(g, YEAR, -2683, 1731)
    c = clock.outputs
    wet = t.nodes.get("Wetness")
    if wet:
        consumers = [link.to_socket for link in wet.outputs[0].links]
        melt = g.mix(wet.outputs[0], c["Wet"], c["Key"], -1946, 1548)
        for pin in consumers:
            g.feed(pin, melt)
    if blade and not is_evergreen(name):
        if leaf:
            # Preserve the manual autumn slider for all other takes.
            pin = leaf.outputs[0].links[0].to_socket
            active = g.mix(leaf.outputs[0], c["Autumn"], c["Key"], -1019, 1601)
            g.feed(pin, active)
        # Break up simultaneous budburst into showers of pale blossom,
        # pale tips and darker interior wood. Pigment retains the vein map.
        tr = next(n for n in t.nodes if n.type == "BSDF_TRANSLUCENT")
        loc = g.node("NewGeometry", -2462, 2316).outputs["Position"]
        var = g.noise(loc, 0.91, -2202, 2258, "Spring · bud clusters")
        blossom = mask(g, var, 0.393, 0.628, -1958, 2128)
        pink = name.endswith("Red") or name.startswith("plum")
        target = (0.91, 0.497, 0.562, 1.0) if pink else (0.332, 0.502, 0.092, 1.0)
        mix = g.math(blossom, 0.749 if pink else 0.284, "MULTIPLY", -1742, 2228)
        fix = g.math(mix, 0.069 if pink else 0.024, "ADD", -1535, 2228)
        weight = g.math(fix, c["New leaves"], "MULTIPLY", -1259, 2298)
        # Mixed-species canopy. Ginkgo turns honey yellow before shedding.
        senesce = g.math(c["Autumn"], 0.43 if "Fan" in name else 0.095, "MULTIPLY", -1290, 2597)
        for j, n in enumerate((bs, tr)):
            colour = socket(n, n.inputs[0].name)
            colour = g.mix(colour, target, weight, -734 + 496 * j, 2597)
            if deciduous:
                colour = g.mix(
                    colour, rgb("dc9821" if "Fan" in name else "ce4813"), senesce, -472 + 490 * j, 2504
                )
            g.feed(n.inputs[0], colour)
    # Mix on the surface side of the common air group.
    air = next(n for n in t.nodes if n.type == "GROUP" and n.node_tree.name == "Xiasha · Air")
    incoming = air.inputs[0].links[0].from_socket
    x, y = air.location
    air.location.x += 804
    next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").location.x += 804
    frost = group(g, FROST, x - 257, y + 1207)
    deposit = 0.234 if name in CAPS else -0.055
    if name in {"islet", "kerb", "border", "steps"}:
        deposit = 0.013
    porosity = 0.965
    if blade:
        deposit = 0.045 if name.startswith("gloss") else 0.097
        porosity = 0.879
    # The residual frost breaks at the edges of thicker, modelled snow.
    if name in BARK:
        deposit = -0.117
    if name in TARMAC:
        verge = group(g, PAVEMENT, x - 1003, y + 1201).outputs[0]
        power = g.math(verge, 0.424, "MULTIPLY", x - 740, y + 1290)
        deposit = g.math(power, -0.204 if name == "cycle" else -0.481, "ADD", x - 531, y + 1280)
    if name == "foot":
        deposit = -0.078
    g.feed(frost.inputs[0], deposit)
    g.feed(frost.inputs[1], float(blade))
    g.feed(frost.inputs[2], porosity)
    snow = g.node("BsdfDiffuse", x + 158, y + 818, "Snow · grains")
    snow.inputs["Roughness"].default_value = 0.92
    if not blade and name not in BARK:
        relief = g.node("Bump", x - 197, y + 476, "Wind crust")
        relief.inputs["Distance"].default_value = 0.039
        relief.inputs["Strength"].default_value = 0.826
        g.feed(relief.inputs["Height"], frost.outputs[1])
        g.feed(snow.inputs["Normal"], relief.outputs[0])
    g.feed(
        snow.inputs[0],
        g.mix((0.749, 0.812, 0.871, 1.0), frost.outputs[1], 1.0, x - 108, y + 856, "MULTIPLY"),
    )
    blend = g.node("MixShader", x + 332, y + 212, "Deposited snow")
    g.feed(blend.inputs[0], frost.outputs[0])
    g.feed(blend.inputs[1], incoming)
    g.feed(blend.inputs[2], snow.outputs[0])
    surface = blend.outputs[0]
    if blade:
        # The supplied 2026-12-31 photographs are winter references. Keep
        # spring/summer crowns full and reveal only a small, deterministic
        # fraction of twigs as dormancy rises. A position-and-object mask gives
        # natural gaps and remains identical across cameras and adjacent frames.
        dormancy = g.math(c["Autumn"], AUTUMN_OPENNESS_WEIGHT, "MULTIPLY", x - 1098, y + 1924)
        shed_dormancy = g.math(c["Shed"], SHED_OPENNESS_WEIGHT, "MULTIPLY", x - 1098, y + 1818)
        dormancy = g.math(dormancy, shed_dormancy, "MAXIMUM", x - 860, y + 1870,)
        dormancy = g.math(dormancy, DORMANCY_NORMALIZER, "MULTIPLY", x - 631, y + 1818)
        opening = g.math(dormancy, MAX_WINTER_OPENNESS, "MULTIPLY", x - 402, y + 1870)
        leaf_pos = g.node("NewGeometry", x - 1178, y + 2208, "Dormant leaf field").outputs["Position"]
        leaf_noise = g.noise(leaf_pos, 2.71, x - 932, y + 2208, "Dormant leaf gaps")
        gaps = g.math(leaf_noise, opening, "LESS_THAN", x - 682, y + 2208)
        sparse = g.node("MixShader", x - 56, y + 1964, "Winter dormancy gaps")
        empty = g.node("BsdfTransparent", x - 319, y + 2248, "Dormant air")
        g.feed(sparse.inputs[0], gaps)
        g.feed(sparse.inputs[1], surface)
        g.feed(sparse.inputs[2], empty.outputs[0])
        surface = sparse.outputs[0]
        m["winter_leaf_mask"] = "position-noise / shared-camera"
        m["winter_max_openness"] = MAX_WINTER_OPENNESS
    if blade and deciduous:
        # Spatial clusters thin progressively. Coordinates stick to the tree
        # and the transition is deterministic for adjacent frames.
        local = g.math(var, 0.59, "MULTIPLY", x - 751, y + 1666)
        n = g.math(c["Shed"], local, "ADD", x - 511, y + 1754)
        shed = mask(g, n, 0.921, 1.254, x - 266, y + 1734)
        trans = g.node("BsdfTransparent", x + 205, y + 1598, "Winter twigs")
        drop = g.node("MixShader", x + 561, y + 361, "Abscission")
        g.feed(drop.inputs[0], shed)
        g.feed(drop.inputs[1], surface)
        g.feed(drop.inputs[2], trans.outputs[0])
        surface = drop.outputs[0]
    g.feed(air.inputs[0], surface)
    m["season_response"] = "canopy" if blade else "surface"
    return True


def install(s, line):
    assert not s.get("calendar") and len(line) > 2
    calendar()
    street(line)
    frost()
    names = GROUND | CAPS | TARMAC | BARK | {"cap", "granite"}
    used = [
        m.name
        for m in bpy.data.materials
        if m.node_tree and (m.get("leaf_layer") or m.name in names) and glaze(m)
    ]
    s.cycles.transparent_max_bounces = 28
    s["calendar"] = YEAR
    s["year_span"] = [START, END]
    s["seasonal_foliage"] = foliage_record()
    print("YEAR", START, END, len(used), used, flush=True)
