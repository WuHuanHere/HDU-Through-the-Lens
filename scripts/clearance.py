"""Conservative walking envelope diagnostic. Evaluate mesh surfaces, not bounding boxes alone."""

import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
s = bpy.context.scene
s.frame_set(1101)
deps = bpy.context.evaluated_depsgraph_get()
z = np.linspace(0.62, 1.62, 6)
# 0.30 m trunk radius, 0.2 m between spine samples. Radius padded for temporal sampling.
stride = 1
routes = {}
for name, first, last in [
    ("Long walk", 1101, s["walk_end"]),
    ("West walk", s["west_start"], s["west_end"]),
]:
    cam = s.objects[name]
    a = cam.animation_data
    curves = sorted(
        (
            c
            for c in a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
            if c.data_path == "location"
        ),
        key=lambda c: c.array_index,
    )
    pts = np.array([[c.evaluate(t) for c in curves[:2]] for t in range(first, last + 1)])
    step = float(np.max(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
    routes[name] = dict(first=first, last=last, max_step=step)
    assert step < 0.10, step
    indices = np.unique(np.r_[np.arange(0, len(pts), stride), len(pts) - 1])
    routes[name].update(stations=len(indices))
    block = np.column_stack([pts[indices], indices + first])
    if name == "Long walk":
        xy = block
    else:
        xy = np.vstack([xy, block])
radius = 0.37
# For each intermediate point, the closest station is at most .05 m away horizontally.
# sqrt((.3+.05)**2 + .10**2) < .37. End caps use only the sampled spine heights.
x, y, frame = xy.T
hits = {}
tests = 0
objects = 0
for o in s.objects:
    if o.type not in ("MESH", "FONT") or o.hide_render or o.name == "Rain":
        continue
    eo = o.evaluated_get(deps)
    mat = eo.matrix_world
    corners = np.array([tuple(mat @ Vector(c)) for c in eo.bound_box])
    a, b, c = np.min(corners, axis=0) - radius
    d, e, f = np.max(corners, axis=0) + radius
    if c > z[-1] or f < z[0]:
        continue
    near = np.flatnonzero((x >= a) & (x <= d) & (y >= b) & (y <= e))
    if not near.size:
        continue
    objects += 1
    inv = mat.inverted()
    minscale = min(map(abs, mat.to_scale()))
    assert minscale > 1e-8
    tree = BVHTree.FromObject(o, deps)
    for j in near:
        for zz in z:
            if not c <= zz <= f:
                continue
            p = Vector((x[j], y[j], zz))
            tests += 1
            q, _, _, dist = tree.find_nearest(inv @ p, radius / minscale)
            if dist is None:
                continue
            # Non-uniform scales make this a conservative candidate, not proof of penetration.
            key = o.name
            row = hits.setdefault(
                key,
                dict(
                    object=key,
                    samples=0,
                    first=int(frame[j]),
                    last=int(frame[j]),
                    min_lower_bound_m=radius,
                ),
            )
            row["last"] = int(frame[j])
            row["samples"] += 1
            if dist * minscale <= row["min_lower_bound_m"]:
                row.update(
                    min_lower_bound_m=round(dist * minscale, 6),
                    nearest_frame=int(frame[j]),
                    height_m=float(zz),
                    xy=list(xy[j, :2]),
                    nearest_surface=list(mat @ q),
                )
    del tree
result = dict(
    revision=s["revision"],
    routes=routes,
    stride=stride,
    radius_m=0.30,
    spine_z_m=z.tolist(),
    test_radius_m=radius,
    objects_near_route=objects,
    queries=tests,
    candidates=list(hits.values()),
    limits="Evaluated surfaces at frame 1101, excluding rain and hidden renders. Conservative padded samples around spine. No feet, physics or dynamic obstacles.",
)
(root / "data/metadata" / (s["revision"] + "-clearance.json")).write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n"
)
print("CLEARANCE", tests, objects, len(hits), list(hits)[:12])
