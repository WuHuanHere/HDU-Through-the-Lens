"""Check all eight Wending crossings at three lateral offsets and each of the six flights."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
s = bpy.context.scene
s.frame_set(s["still_frame"])
deps = bpy.context.evaluated_depsgraph_get()
grid = None
if s.get("edition", 0) >= 31 and "--native" not in sys.argv:
    sys.path.insert(0, str(root / "scripts"))
    from sightlines import LocalRays

    grid = LocalRays(s, deps, (-62, 260, -1, 62, 373, 5))
out = dict(
    revision=s["revision"],
    frame=s.frame_current,
    sections={},
    issues=[],
    scope="Downward rays through the full scene on three lines per OSM bridge and at one azimuth per arc stair. Not a pedestrian simulation.",
)
with np.load(root / "scratch" / "crossings.npz", allow_pickle=False) as paths:
    for uid in paths:
        line = paths[uid]
        bridge = uid.startswith("w")
        ground = []
        surfaces = set()
        for x, y, z in line:
            if grid is not None:
                label, hit = grid.hit(Vector((x, y, 3.55)), Vector((x, y, -0.45)), digits=6)
                height = hit[2] if hit else -4.0
            else:
                ok, hit, n, idx, obj, mat = s.ray_cast(
                    deps, Vector((x, y, 3.55)), Vector((0, 0, -1)), distance=4
                )
                height = hit.z if ok else -4.0
                label = obj.name if ok else None
            ground.append(height)
            surfaces.add(label if label else "void")
            # Allow slightly raised nosings. The bridge continues across its bank edge.
            threshold = 0.084 if bridge else 0.186
            if abs(z - height) > threshold:
                out["issues"].append(
                    [
                        uid,
                        round(x, 3),
                        round(y, 3),
                        round(z, 3),
                        round(height, 3),
                        label,
                    ]
                )
        step = float(np.max(np.abs(np.diff(np.array(ground).reshape(3 if bridge else 1, -1), axis=1))))
        if step > (0.089 if bridge else 0.192):
            out["issues"].append([uid, "jump", step])
        out["sections"][uid] = dict(
            samples=len(line),
            height_range_m=[min(ground), max(ground)],
            max_step_m=step,
            hit=sorted(surfaces),
        )
print(
    "FORUM CHECK",
    len(out["sections"]),
    sum(i["samples"] for i in out["sections"].values()),
    len(out["issues"]),
    out["issues"][:3],
)
(root / "data/metadata" / (s["revision"] + "-plaza.json")).write_text(
    json.dumps(out, indent=2, ensure_ascii=False) + "\n"
)
assert len(out["sections"]) == 14 and not out["issues"]
