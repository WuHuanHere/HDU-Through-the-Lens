"""Local leaf retention for four different habits in the Wenyi garden.

The autumn and shedding curves are shared by the campus. The percentage of
retained leaflets is an artistic estimate from the winter field views. Keep
the woody axes, support material, vein atlas and UVs intact in every season.
"""

from film_finish import scale
from seasons import YEAR
from shaders import Graph, rgb

# Early and late onset of thinning. The fork E and pavement trees A
# retain more green than the trained vines or the upright trees in B/D.
DROP = {
    "vine": (0.809, 0.338),
    "row": (0.765, 0.266),
    "fork": (0.756, 0.362),
    "shade": (0.723, 0.255),
}


# Permanent gaps in the crowns use the same stable ordering as winter
# shedding. The two losses overlap rather than thinning twice in December.
PRUNE = {"row": 0.055, "fork": 0.326, "shade": 0.326, "vine": 0.196}


def seasonal_copy(src, form):
    leaf = src.copy()
    leaf.name = f"Wenyi · {form} · {src.name}"
    leaf["wenyi_leaf"] = form
    nodes = leaf.node_tree.nodes
    g = Graph(leaf.node_tree)
    calendar = next(n for n in nodes if n.type == "GROUP" and n.node_tree.name == YEAR)
    air = next(
        n for n in nodes if n.type == "GROUP" and n.node_tree.name == "Xiasha · Air"
    )
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    base = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    through = next(n for n in nodes if n.type == "BSDF_TRANSLUCENT")
    assert leaf["season_response"] == "canopy"
    x, y = air.location
    # Each leaf blade is a connected mesh island. Start at a repeatable
    # time per island, never using screen position or a new per-frame seed.
    island = g.node("NewGeometry", x - 1890, y - 1690, "Leaf island")
    instance = g.node("ObjectInfo", x - 1890, y - 2050, "Spray")
    phase = g.math(
        island.outputs["Random Per Island"],
        instance.outputs["Random"],
        "ADD",
        x - 1570,
        y - 1670,
    )
    phase = g.math(phase, 0, "FRACT", x - 1355, y - 1670)
    training = form == "vine"
    green = form in ("fork", "shade")
    early = scale(
        g,
        phase,
        0,
        1,
        *DROP[form],
        x - 1182,
        y - 1675,
        "Leaf drop order",
    )
    clock = g.math(early, calendar.outputs["Shed"], "ADD", x - 938, y - 1733)
    drop = scale(g, clock, 1.31, 1.49, 0, 1, x - 664, y - 1733, "Winter leaf loss")
    cut = g.math(phase, PRUNE[form], "LESS_THAN", x - 692, y - 1980)
    drop = g.math(drop, cut, "MAXIMUM", x - 336, y - 1757)
    # Preserve the photographic variation of hue. Thin clusters turn ochre
    # as the larger upright crowns turn to rust.
    factor = g.math(phase, 0.21 if green else 0.44, "MULTIPLY", x - 1360, y - 2312)
    minimum = 0.034 if green else (0.164 if training else 0.242)
    tone = g.math(factor, minimum, "ADD", x - 1162, y - 2312)
    weight = g.math(tone, calendar.outputs["Autumn"], "MULTIPLY", x - 861, y - 2270)
    for j, node in enumerate((base, through)):
        pin = node.inputs[0]
        colour = pin.links[0].from_socket
        target = rgb(
            ("938636", "bb9e36")[j] if training or green else ("974a22", "c77536")[j]
        )
        mixed = g.mix(
            colour, target, weight, node.location.x - 250, node.location.y + 340
        )
        pigment = (1.171, 1.116, 1.093, 1) if j == 0 else (1.753, 1.548, 1.551, 1)
        g.feed(
            pin,
            g.mix(
                mixed,
                pigment,
                1,
                node.location.x - 185,
                node.location.y + 514,
                "MULTIPLY",
            ),
        )
    tr_mix = next(
        n
        for n in nodes
        if n.type == "MIX_SHADER"
        and len(n.inputs[2].links)
        and n.inputs[2].links[0].from_node == through
    )
    tr_mix.inputs[0].default_value = 0.456 if training else 0.422
    summer = air.inputs[0].links[0].from_socket
    bare = g.node("BsdfTransparent", x - 244, y - 847, "Uncovered twigs")
    switch = g.node("MixShader", x + 75, y - 227, "Leaf retention")
    g.feed(switch.inputs[0], drop)
    g.feed(switch.inputs[1], summer)
    g.feed(switch.inputs[2], bare.outputs[0])
    air.location.x += 467
    out.location.x += 467
    g.feed(air.inputs[0], switch.outputs[0])
    return leaf


def install(scene, meshes):
    if scene.get("edition", 0) < 73:
        return
    clones = {}
    counts = dict.fromkeys(DROP, 0)

    def local_leaf(source, form):
        key = (form, source.name)
        if key not in clones:
            clones[key] = seasonal_copy(source, form)
        return clones[key]

    for name, mesh in meshes.items():
        if name.startswith("Wisteria "):
            form = "vine"
        elif name.startswith("Upright · "):
            form = "row"
        elif name.startswith("Windward · "):
            form = "fork"
        else:
            continue
        changed = 0
        for i, source in enumerate(mesh.materials):
            if not source.get("leaf_layer"):
                continue
            mesh.materials[i] = local_leaf(source, form)
            changed += 1
        assert changed > 0, name
        counts[form] += 1
    # These trees occur outside Wenyi too. Change only local material
    # slots. Trunk coatings and other instances keep their own finish.
    for obj in scene.objects:
        if not (obj.get("wenyi_pit") or obj.get("wenyi_crown")):
            continue
        changed = 0
        for slot in obj.material_slots:
            source = slot.material
            if not source.get("leaf_layer"):
                continue
            assert not source.get("wenyi_leaf")
            slot.link = "OBJECT"
            slot.material = local_leaf(source, "shade")
            changed += 1
        assert changed, obj.name
        counts["shade"] += 1
    assert all(counts.values()), counts
    scene["wenyi_leaf_layers"] = len(clones)
    print("WENYI SEASONS", counts, len(clones), flush=True)
