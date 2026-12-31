"""Apply the shared winter-reference leaf mask to an existing Blender scene.

This is a non-rendering derivative step. It leaves the source blend untouched
and writes a clearly named local copy. Use it when a full assembly is not yet
worth repeating, then run the normal inspection scripts before any render.
"""

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from seasonal_foliage import (  # noqa: E402
    AUTUMN_OPENNESS_WEIGHT,
    DORMANCY_NORMALIZER,
    MAX_WINTER_OPENNESS,
    SHED_OPENNESS_WEIGHT,
    is_evergreen,
    record,
)
from shaders import Graph  # noqa: E402


def patch_material(m):
    if not m.get("leaf_layer") or not m.node_tree or m.get("winter_leaf_mask") or is_evergreen(m.name):
        return False
    tree = m.node_tree
    g = Graph(tree)
    air = next(
        n for n in tree.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name == "Xiasha · Air"
    )
    clock = g.node("Group", air.location.x - 1090, air.location.y + 1920, "Seasonal calendar")
    clock.node_tree = bpy.data.node_groups["学林 · 一年 | Calendar"]
    incoming = air.inputs[0].links[0].from_socket
    autumn = clock.outputs["Autumn"]
    shed = clock.outputs["Shed"]
    dormancy = g.math(autumn, AUTUMN_OPENNESS_WEIGHT, "MULTIPLY", air.location.x - 862, air.location.y + 1920)
    shed_dormancy = g.math(shed, SHED_OPENNESS_WEIGHT, "MULTIPLY", air.location.x - 862, air.location.y + 1810)
    dormancy = g.math(dormancy, shed_dormancy, "MAXIMUM", air.location.x - 634, air.location.y + 1870)
    dormancy = g.math(dormancy, DORMANCY_NORMALIZER, "MULTIPLY", air.location.x - 406, air.location.y + 1810)
    opening = g.math(dormancy, MAX_WINTER_OPENNESS, "MULTIPLY", air.location.x - 178, air.location.y + 1870)
    position = g.node("NewGeometry", air.location.x - 1080, air.location.y + 2205, "Dormant leaf field").outputs["Position"]
    noise = g.noise(position, 2.71, air.location.x - 836, air.location.y + 2205, "Dormant leaf gaps")
    gaps = g.math(noise, opening, "LESS_THAN", air.location.x - 588, air.location.y + 2205)
    empty = g.node("BsdfTransparent", air.location.x - 320, air.location.y + 2240, "Dormant air")
    sparse = g.node("MixShader", air.location.x - 60, air.location.y + 1960, "Winter dormancy gaps")
    g.feed(sparse.inputs[0], gaps)
    g.feed(sparse.inputs[1], incoming)
    g.feed(sparse.inputs[2], empty.outputs[0])
    for link in list(air.inputs[0].links):
        tree.links.remove(link)
    g.feed(air.inputs[0], sparse.outputs[0])
    m["winter_leaf_mask"] = "position-noise / shared-camera"
    m["winter_max_openness"] = MAX_WINTER_OPENNESS
    return True


def main():
    if "--" not in sys.argv or len(sys.argv) != sys.argv.index("--") + 2:
        raise SystemExit("usage: blender -b scenes/xiasha76.blend --python scripts/patch_foliage_scene.py -- OUTPUT.blend")
    out = Path(sys.argv[-1]).resolve()
    if out.exists():
        raise FileExistsError(out)
    s = bpy.context.scene
    changed = sum(patch_material(m) for m in bpy.data.materials)
    s["seasonal_foliage"] = json.dumps(record(), ensure_ascii=False, sort_keys=True)
    s["seasonal_foliage_source_revision"] = s.get("revision", "")
    s["seasonal_foliage_patch"] = "2026-12-31 winter reference calibration"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print("FOLIAGE PATCH", s.get("revision"), changed, out, flush=True)


if __name__ == "__main__":
    main()
