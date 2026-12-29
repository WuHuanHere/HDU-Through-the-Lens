"""Cycles shaders, with dimensional texture coordinates and independent weather controls."""

import json
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[1]
catalog = json.loads((root / "data/metadata/surfaces.json").read_text())


def asset(slug, k):
    fn = catalog[slug][k]["url"].split("/")[-1]
    img = bpy.data.images.load(str(root / "assets/cache" / fn), check_existing=True)
    if k not in ("Diffuse", "hdri"):
        img.colorspace_settings.name = "Non-Color"
    return img


def rgb(h):
    return tuple((int(h[i : i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)) + (1.0,)


palette = dict(
    brick="ad553d",
    scarlet="973b27",
    brick2="c77052",
    clay="bf6a4c",
    cream="e5dfd1",
    white="dfded7",
    stone="b7886e",
    granite="aeaaa3",
    cap="c3c1b8",
    concrete="9c9892",
    road="626263",
    path="b5ac9f",
    pale="d6cbb8",
    darkpave="716e69",
    grout="737272",
    patch="484848",
    stripe="e7dfce",
    yellow="dfb54c",
    roof="746f68",
    steel="88969a",
    silver="b4bfc2",
    zinc="49555b",
    black="262931",
    gold="dda858",
    truss="c52819",
    red="a62f21",
    bronze="654433",
    grass="62753c",
    turf="598257",
    track="a84938",
    court="4a806c",
    soil="59442f",
    water="194344",
    lake="235452",
    pool="238aa2",
    daylight="ddedef",
    bark="514231",
    timber="795336",
    leaf="4a6d2b",
    spring="72913d",
    sunleaf="92a743",
    shade="304b22",
    pine="234933",
    olive="717632",
    willow="789445",
    wine="843634",
    bloom="ce5d70",
    glass="243746",
    glass2="23313a",
    glass3="384c51",
    reflect="4a6976",
    lit="403c37",
    lamp="f3e5b9",
    blue="33587b",
    tile="9ea8a9",
    screen="313f46",
    context="ada69f",
    far="b5b5ab",
    city="9faaa9",
    jade="2f7666",
    stone2="a78874",
    orange="d67833",
    cloth="59768b",
    rubber="1c1e23",
    sand="d2bb87",
)
maps = {
    "turf": ("grass_path_2", 5.5),
    "track": ("asphalt_02", 3.1),
    "road": ("asphalt_02", 3.4),
    "patch": ("asphalt_02", 2.35),
    "path": ("concrete_floor_02", 3.4),
    "granite": ("concrete_floor_02", 2.6),
    "pale": ("concrete_floor_02", 3.5),
    "grass": ("grass_path_2", 4.5),
    "bark": ("bark_brown_02", 1.9),
    "brick": ("brick_wall_001", 3.1),
    "brick2": ("brick_wall_001", 3.1),
    "scarlet": ("brick_wall_001", 3.1),
}
metals = {"steel", "zinc", "gold", "silver", "bronze", "truss"}
glazing = {"glass", "glass2", "glass3", "reflect", "lit"}
leaves = {"leaf", "spring", "sunleaf", "shade", "pine", "olive", "willow", "wine", "bloom"}


class Graph:
    def __init__(self, tree):
        self.tree = tree

    def node(self, key, x, y, label=""):
        n = self.tree.nodes.new("ShaderNode" + key)
        n.location = x, y
        if label:
            n.label = n.name = label
        return n

    def feed(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.tree.links.new(v, sock)
        else:
            sock.default_value = v

    def noise(self, v, scale, x, y, label):
        n = self.node("TexNoise", x, y, label)
        self.feed(n.inputs[0], v)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 3.4
        return n.outputs[0]

    def mix(self, a, b, f, x, y, op="MIX"):
        n = self.node("MixRGB", x, y)
        n.blend_type = op
        for s, v in zip(n.inputs, (f, a, b)):
            self.feed(s, v)
        return n.outputs[0]

    def vec(self, v, k, x, y):
        n = self.node("VectorMath", x, y)
        n.operation = "MULTIPLY"
        self.feed(n.inputs[0], v)
        n.inputs[1].default_value = k
        return n.outputs[0]

    def math(self, a, b, op, x, y):
        n = self.node("Math", x, y)
        n.operation = op
        self.feed(n.inputs[0], a)
        self.feed(n.inputs[1], b)
        return n.outputs[0]

    def value(self, label, x, y):
        n = self.node("Value", x, y, label)
        n.outputs[0].default_value = 0
        return n.outputs[0]


def material(key):
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    c = rgb(palette[key])
    m = bpy.data.materials.new(key)
    m.diffuse_color = c
    m.use_nodes = True
    tree = m.node_tree
    tree.nodes.clear()
    g = Graph(tree)
    out = g.node("OutputMaterial", 1000, 180)
    bs = g.node("BsdfPrincipled", 650, 200)
    g.feed(out.inputs[0], bs.outputs[0])
    pos = g.node("NewGeometry", -1810, 370).outputs["Position"]
    rough = 0.68
    metal = 0.0
    base = c
    bump = None
    if key in maps:
        slug, size = maps[key]
        v = g.vec(pos, (1 / size,) * 3, -1570, 640)

        def tex(k, y):
            n = g.node("TexImage", -1280, y, k)
            n.image = asset(slug, k)
            n.projection = "BOX"
            n.projection_blend = 0.08
            g.feed(n.inputs[0], v)
            return n.outputs[0]

        color = tex("Diffuse", 750)
        high = tex("Displacement", -150)
        rough = tex("Rough", 305)
        grit = g.noise(pos, 0.19, -940, 1060, "Large surface variation")
        base = g.mix(
            c,
            color,
            0.19
            if key in ("turf", "track")
            else 0.29
            if key in ("brick", "brick2", "scarlet", "grass")
            else 0.59,
            -850,
            600,
        )
        base = g.mix(base, g.math(grit, 1.78, "MULTIPLY", -625, 820), 0.45, -425, 550, "MULTIPLY")
        bump = (high, 0.36, 0.005 if key != "bark" else 0.027)
        if key in ("road", "patch", "path", "granite", "pale"):
            wet = g.value("Wetness", -830, -640)
            pocket = g.noise(pos, 0.47, -1200, -740, "Shallow depressions")
            a = g.node("MapRange", -770, -890)
            g.feed(a.inputs[0], pocket)
            a.inputs[1].default_value = 0.38
            a.inputs[2].default_value = 0.62
            a.inputs[3].default_value = 0.32
            mask = g.math(wet, a.outputs[0], "MULTIPLY", -430, -540)
            rough = g.mix(rough, (0.043, 0.043, 0.043, 1), mask, 30, -15)
            base = g.mix(base, (0.45, 0.48, 0.5, 1), mask, 120, 650, "MULTIPLY")
            g.feed(bs.inputs["Coat Weight"], mask)
            bs.inputs["Coat Roughness"].default_value = 0.095
    if key in (
        "brick",
        "brick2",
        "scarlet",
        "cream",
        "white",
        "concrete",
        "stone",
        "stone2",
        "roof",
        "context",
        "city",
        "truss",
    ):
        stretch = g.vec(pos, (1.1, 1.1, 0.091), -1410, -1160)
        bleed = g.noise(stretch, 2.1, -1080, -1170, "Runoff")
        base = g.mix(base, bleed, 0.24, 5, 361, "MULTIPLY")
        if bump is None:
            bump = (g.noise(pos, 32, -720, -170, "Mineral grain"), 0.28, 0.0025)

    if key in ("stone", "stone2", "granite", "pale", "white", "cream", "tile", "path"):
        # Thin horizontal reveals on wall cladding and open pavement joints, mapped at actual scale.
        split = g.node("SeparateXYZ", -1540, 1250)
        g.feed(split.inputs[0], pos)
        joint = None
        for j in [0, 1] if key in ("path", "granite", "pale") else [2]:
            scale = (1.66 if j == 2 else 0.833) if key != "white" else 0.48
            z = g.math(split.outputs[j], scale, "MULTIPLY", -1250, 1600 + j * 220)
            repeat = g.math(z, 1.0, "FRACT", -1040, 1600 + j * 220)
            edge = g.math(repeat, 0.008 if j == 2 else 0.005, "LESS_THAN", -824, 1600 + j * 220)
            joint = (
                edge
                if joint is None
                else g.math(joint, edge, "MAXIMUM", -580 + j * 154, 1540 + j * 156)
            )
        # Avoid darkening a whole wall if its plane coincides with a joint.
        base = g.mix(base, (0.55, 0.55, 0.52, 1), joint, 280, 1080, "MULTIPLY")
    if key in metals:
        rough = 0.32
        metal = 0.69 if key != "truss" else 0.28
    if key in glazing:
        rough = 0.091 if key != "reflect" else 0.053
        metal = 0.51
        bs.inputs["IOR"].default_value = 1.58
        bs.inputs["Coat Weight"].default_value = 0.94
        bs.inputs["Coat Roughness"].default_value = 0.085
        bump = (g.noise(pos, 0.94, -500, 20, "Pane deflection"), 0.2, 0.018)
    if key == "daylight":
        # Thin architectural glazing. A Fresnel reflection and tinted, straight-through rays
        # keep transmitted daylight available to the path tracer without caustic sampling.
        rough = 0.069
        metal = 1
        tr = g.node("BsdfTransparent", 590, 580, "Tinted transmission")
        tr.inputs[0].default_value = (0.88, 0.94, 0.95, 1)
        angle = g.node("Fresnel", 635, 805)
        angle.inputs[0].default_value = 1.51
        mix = g.node("MixShader", 965, 470)
        g.feed(mix.inputs[0], angle.outputs[0])
        g.feed(mix.inputs[1], tr.outputs[0])
        g.feed(mix.inputs[2], bs.outputs[0])
        out.location = (1220, 440)
        g.feed(out.inputs[0], mix.outputs[0])
    if key in ("water", "lake", "pool"):
        v = g.vec(pos, (0.7, 2.4, 0.28), -1530, 400)
        n1 = g.noise(v, 1.32, -1240, 50, "Breeze")
        n2 = g.noise(pos, 9.5, -935, 410, "Capillary waves")
        bump = (g.mix(n1, n2, 0.125, -500, 15), 0.55, 0.034)
        rough = 0.065
        bs.inputs["IOR"].default_value = 1.333
        metal = 0.27
        bs.inputs["Transmission Weight"].default_value = 0.23
    if key in leaves:
        info = g.node("ObjectInfo", -840, 580)
        base = g.mix(c, (0.69, 0.78, 0.56, 1), info.outputs["Random"], -340, 460, "MULTIPLY")
        bs.inputs["Sheen Weight"].default_value = 0.12
        bs.inputs["Specular IOR Level"].default_value = 0.25
        tr = g.node("BsdfTranslucent", 615, 481)
        g.feed(tr.inputs[0], base)
        mix = g.node("MixShader", 965, 470)
        mix.inputs[0].default_value = 0.21
        g.feed(mix.inputs[1], bs.outputs[0])
        g.feed(mix.inputs[2], tr.outputs[0])
        out.location = (1220, 440)
        g.feed(out.inputs[0], mix.outputs[0])
    if key in ("lit", "lamp"):
        bs.inputs["Emission Color"].default_value = rgb("ffd19b" if key == "lit" else "ffe0ba")
        g.feed(bs.inputs["Emission Strength"], g.value("Night light", 225, -930))
    if bump is not None:
        b = g.node("Bump", 220, -415)
        g.feed(b.inputs["Height"], bump[0])
        b.inputs["Strength"].default_value = bump[1]
        b.inputs["Distance"].default_value = bump[2]
        g.feed(bs.inputs["Normal"], b.outputs[0])
    g.feed(bs.inputs["Base Color"], base)
    g.feed(bs.inputs["Roughness"], rough)
    bs.inputs["Metallic"].default_value = metal
    return m


def world(s, group):
    w = bpy.data.worlds.new("Xiasha sky")
    s.world = w
    w.use_nodes = True
    tree = w.node_tree
    tree.nodes.clear()
    g = Graph(tree)
    out = g.node("OutputWorld", 850, 250)
    bg = g.node("Background", 595, 250, "Skylight")
    coord = g.node("TexCoord", -940, 200).outputs["Generated"]
    rot = g.node("Mapping", -670, 280, "Sky rotation")
    g.feed(rot.inputs[0], coord)
    skies = []
    for i, slug in enumerate(["kloofendal_48d_partly_cloudy_puresky", "overcast_soil_puresky"]):
        n = g.node("TexEnvironment", -372, 430 - 405 * i)
        n.image = asset(slug, "hdri")
        g.feed(n.inputs[0], rot.outputs[0])
        skies.append(n.outputs[0])
    sky = g.mix(*skies, g.value("Cloud", -230, 740), -25, 325)
    tint = g.node("MixRGB", 300, 400, "Tint")
    tint.blend_type = "MULTIPLY"
    tint.inputs[0].default_value = 1
    g.feed(tint.inputs[1], sky)
    g.feed(bg.inputs[0], tint.outputs[0])
    g.feed(out.inputs[0], bg.outputs[0])
    light = bpy.data.lights.new("Sun", "SUN")
    sun = bpy.data.objects.new("Sun", light)
    sun.location = (0, 0, 160)
    group("80 · Sky").objects.link(sun)
