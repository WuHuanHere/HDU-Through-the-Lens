"""Verify extra planting anchors on actual grade and count by study area."""

import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

s = bpy.context.scene
revision = s["revision"]
s.frame_set(s.get("still_frame", 1002))
with np.load(
    root / "scratch" / (revision.removesuffix("-explore") + ".npz"), allow_pickle=False
) as src:
    study = json.loads(src["manifest"].tobytes())["green_edge"]
items = [o for o in s.objects if o.get("grove") and o.get("basis") == study["note"]]
seen = Counter(o["grove"] for o in items)
for g in study["regions"]:
    assert seen[g["name"]] == sum(g["counts"].values())
    assert len(g["trees_xyh"]) == g["counts"].get("trees", 0)
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-419, -35, -2, 440, 876, 4), pitch=12)
# Test against the actual receiving terrain and all hardscape. A leaf
# or another root is not a floating pavement, skip only plant meshes.
for cell in rays.cells.values():
    cell[:] = [
        r
        for r in cell
        if not r[6].name.startswith(
            (
                "Maple ",
                "Ginkgo ",
                "Camphor ",
                "Tree ",
                "Willow",
                "Laurel",
                "Verge",
                "Grass · ",
                "Pittosporum",
                "Photinia",
                "Azalea",
                "Hedgerow",
            )
        )
    ]
issues = []
for plant in items:
    p = plant.matrix_world.translation
    name, pt = rays.hit(Vector((p.x, p.y, 0.292)), Vector((p.x, p.y, -0.163)), 5)
    if not name or abs(p.z - pt[2]) > 0.009:
        issues.append([plant["grove"], round(p.x, 4), round(p.y, 4), round(p.z, 4), name, pt])
result = dict(**study, revision=revision, anchors=len(items), issues=issues)
(root / "data/metadata" / (revision + "-green.json")).write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n"
)
print("GROVES", len(items), seen, len(issues), issues[:6])
assert not issues
