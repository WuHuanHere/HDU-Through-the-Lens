"""Verify saved elevations and clearances against evaluated mesh surfaces.

Read only numeric path stations prepared in the geometry pass. No terrain model in Blender.
"""

import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
s = bpy.context.scene
s.frame_set(1101)
deps = bpy.context.evaluated_depsgraph_get()
import numpy as np

with np.load(
    root / "scratch" / (s["revision"].removesuffix("-explore") + ".npz"), allow_pickle=False
) as a:
    info = json.loads(a["manifest"].tobytes())
    if "hill_stations" not in info:
        points = json.loads((root / "scratch" / "hill17.json").read_text())
    else:
        points = info["hill_stations"]
out = {
    "revision": s["revision"],
    "paths": {},
    "issues": [],
    "scope": "Actual stone path and hill surfaces on centre lines inside the local patch. Includes crossovers, excludes walking under the pavilion.",
}
objs = []
for title in ["逸凡坡 · 兰亭台地", "兰亭 · 随坡石径"]:
    obj = s.objects[title]
    tree = BVHTree.FromObject(obj, deps)
    objs.append((obj, tree))
for uid, rows in points.items():
    errors = []
    for x, y, z in rows:
        heights = []
        for o, bvh in objs:
            p = Vector((x, y, 14.0)) - o.location
            q, *_ = bvh.ray_cast(p, Vector((0, 0, -1)), 15.0)
            if q is None:
                break
            heights.append(q.z + o.location.z)
        if len(heights) != 2:
            out["issues"].append([uid, x, y, z, "missing"])
            continue
        h, w = heights
        errors.append(abs(w - z - 0.099))
        if abs(w - z - 0.099) > 0.045 or w - h < 0.045 or w - h > 0.165:
            out["issues"].append([uid, x, y, z, h, w])
    out["paths"][uid] = {"samples": len(rows), "max_height_difference_m": max(errors, default=None)}
print("HILL", sum(len(p) for p in points.values()), len(out["issues"]), out["issues"][:3])
(root / "data/metadata" / (s["revision"] + "-hill.json")).write_text(json.dumps(out, indent=2))
assert len(out["issues"]) == 0 and len(points) >= 8
