"""Inspect built street assets, not generator inputs. No save or camera changes."""

import json
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
root = Path(__file__).resolve().parents[1]
deps = bpy.context.evaluated_depsgraph_get()
marks = scene.objects["学林街 · 斑马线与分道"]
layers = ["学林街 · 蓝带与步道", "学林街 · 树池与侧石", "道路 · 中心线扩宽", marks.name]
pavers = [(scene.objects[k], BVHTree.FromObject(scene.objects[k], deps)) for k in layers]


def support(x, y, paint=False):
    high = None
    for o, mesh in pavers[: 4 if paint else 3]:
        hit, _, i, _ = mesh.ray_cast(Vector((x, y, 0.75)) - o.location, (0, 0, -1), 1)
        if hit is None:
            continue
        z = hit.z + o.location.z
        if high is None or z > high[0]:
            high = z, o.data.materials[o.data.polygons[i].material_index].name
    return high or (-10, "absent")


issues = []
objs = [o for o in scene.objects if o.get("verge")]
counts = Counter(o["verge"] for o in objs)
trees = []
for o in objs:
    x, y, z = o.location
    side = o["verge"]
    if side == "outer":
        assert z < 0.012
        continue
    level, mat = support(x, y)
    if side in ("north", "south"):
        trees.append([x, y])
        if mat != "soil" or abs(level - z) > 0.012:
            issues.append([o.name, side, mat, level, z])
    elif mat != "islet" or abs(level - z) > 0.002:
        issues.append([o.name, side, mat, level, z])
# Identify the paint strokes separately from arrows, stop bars and lane boundaries.
samples = []
for poly in marks.data.polygons:
    if poly.normal.z < 0.98 or abs(poly.area - 4.058 * 0.387) > 0.001:
        continue
    centre = marks.matrix_world @ poly.center
    level, mat = support(centre.x, centre.y)
    if abs(level - centre.z) > 0.014 or level > 0.09:
        issues.append(["stripe", list(centre), level, mat])
    samples.append(list(centre))
assert len(samples) == 6 * 23
groups = np.array(sorted(samples)).reshape((-1, 23, 3))
centres = groups.mean(axis=1)
print("MARK SPANS", np.ptp(groups[:, :, 0], axis=1).round(3))
assert np.ptp(groups[:, :, 0], axis=1).max() < 0.46
paths = []
for x, y, _ in centres:
    for dx in (-1.812, 0, 1.812):
        ray = [support(x + dx, y + d, True)[0] for d in np.linspace(-12.3, 12.3, 101)]
        near = float(np.linalg.norm(np.array(trees) - [x + dx, y], axis=1).min())
        paths.append(
            dict(
                x=round(x + dx, 2),
                y=round(y, 2),
                levels_m=[round(min(ray), 4), round(max(ray), 4)],
                samples=len(ray),
            )
        )
        if min(ray) < 0.068 or max(ray) > 0.144 or near < 2.5:
            issues.append(paths[-1])
summary = dict(
    revision=scene["revision"], counts=counts, paint_strokes=len(samples), paths=paths, issues=issues
)
out = root / "data/metadata" / (scene["revision"] + "-xuelin.json")
out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
print("XUELIN", counts, "issues", len(issues), issues[:5])
assert not issues
