"""Local-metre bark, Poly Haven CC0 photographs with measured texture span."""

import json
from pathlib import Path

import bpy
from campus_assets import CACHE, ROOT, manifest
from shaders import Graph, rgb
from film_finish import scale

BARK = {
    "kamBark": ("5d5845", 0.785),
    "planeBark": ("82735e", 0.759),
    "willowBark": ("685b49", 0.817),
    "cedarBark": ("7d5b46", 0.776),
}
SHARED = {"kamBark": "japanese_camphor_bark", "planeBark": "bark_platanus"}


def maps(name):
    # Keep one datablock per map, even when bark is assembled before the
    # general finish library. surfaces_install adds credits to shared images.
    if name in SHARED:
        asset = SHARED[name]
        record = json.loads((ROOT / "data/metadata/finishes.json").read_text())["surfaces"][asset]
        paths = {kind: "finishes/" + Path(row["url"]).name for kind, row in record["maps"].items()}
        return asset, record["dimensions_mm"][0] * 0.001, paths
    rows = {
        item["kind"]: (key, item) for key, item in manifest().items() if item.get("material") == name
    }
    diffuse = rows["Diffuse"][1]
    return diffuse["asset"], diffuse["millimetres"][0] * 0.001, {k: r[0] for k, r in rows.items()}


def make(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tone, ratio = BARK[name]
    m.diffuse_color = rgb(tone)
    g = Graph(m.node_tree)
    bs = next(n for n in g.tree.nodes if n.type == "BSDF_PRINCIPLED")
    asset, span, roles = maps(name)
    m["cortex"] = asset
    m["repeat_width_m"] = span
    p = g.node("TexCoord", -2042, 421, "Local · metres").outputs["Object"]
    seed = g.node("ObjectInfo", -2024, 937, "Natural offset").outputs["Random"]
    d = g.vec(p, (1.0 / span, 1.0 / span, 1.0 / span), -1816, 431)
    offset = g.node("VectorMath", -1560, 478, "Across trees")
    offset.operation = "ADD"
    g.feed(offset.inputs[0], d)
    g.feed(offset.inputs[1], seed)
    samples = {}
    for j, (role, path) in enumerate(roles.items()):
        im = bpy.data.images.load(str(CACHE / path), check_existing=True)
        if name not in SHARED:
            im["material_source"] = "Poly Haven · CC0 · " + asset
            im["campus_cache"] = path
        im.colorspace_settings.name = "sRGB" if role == "Diffuse" else "Non-Color"
        im.use_half_precision = True
        tex = g.node("TexImage", -1270, 930 - 479 * j, "PBR · " + role)
        tex.image = im
        tex.projection = "BOX"
        tex.projection_blend = 0.318
        tex.extension = "REPEAT"
        g.feed(tex.inputs[0], offset.outputs[0])
        samples[role] = tex.outputs[0]
    local = g.node("SeparateXYZ", -1486, -636)
    g.feed(local.inputs[0], p)
    drip = g.noise(p, 3.66, -1214, -713, "Collar · splashback")
    up = g.math(local.outputs[2], g.math(drip, 0.29, "MULTIPLY", -987, -707), "ADD", -779, -613)
    damp = scale(g, up, 0.228, 0.728, 0.713, 0.0, -564, -602, "Root darkening")
    wet = g.value("Wetness", -1063, 145)
    col = g.mix(rgb(tone), samples["Diffuse"], ratio, -864, 794)
    col = g.mix(col, (0.632, 0.698, 0.641, 1), damp, -591, 829, "MULTIPLY")
    col = g.mix(col, (0.548, 0.557, 0.553, 1.0), wet, -331, 948, "MULTIPLY")
    g.feed(bs.inputs[0], col)
    wet_r = g.math(wet, 0.264, "MULTIPLY", -857, 78)
    r = scale(g, samples["Rough"], 0.12, 0.88, 0.474, 0.932, -803, 489, "Dry bark")
    g.feed(bs.inputs["Roughness"], g.math(r, wet_r, "SUBTRACT", -566, 479))
    bs.inputs["Specular IOR Level"].default_value = 0.214
    bump = g.node("Bump", -305, 47, "Relief · mm")
    bump.inputs["Distance"].default_value = 0.0086
    bump.inputs["Strength"].default_value = 0.527
    g.feed(bump.inputs["Height"], samples["Displacement"])
    g.feed(bs.inputs["Normal"], bump.outputs[0])
    return m
