"""Validate native marker switching and the editable walking path against evaluated meshes."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from reel import cuts

s = bpy.context.scene
checks = {}
for title, key, a, b, *rest in cuts():
    for j in [a, (a + b) // 2, b] if s.get("edition", 0) >= 14 else [a, b]:
        s.frame_set(j)
        assert s.camera.name == title, (j, s.camera.name, title)
        checks[str(j)] = [
            s.camera.name,
            round(s.objects["Sun"].data.energy, 3),
            round(s.view_settings.exposure, 3),
        ]
west = "--west" in sys.argv
first = s["west_start"] if west else 1101
lastframe = s["west_end"] if west else s["walk_end"]
s.frame_set(first)
assert s.camera.name == ("West walk" if west else "Long walk")
cam = s.camera
curves = (
    cam.animation_data.action.layers[0].strips[0].channelbag(cam.animation_data.action_slot).fcurves
)
loc = sorted([f for f in curves if f.data_path == "location"], key=lambda c: c.array_index)
assert len(loc) == 3
deps = bpy.context.evaluated_depsgraph_get()


def hit(a, b):
    dv = b - a
    ok, pt, normal, face, obj, matrix = s.ray_cast(deps, a, dv.normalized(), distance=dv.length)
    return (obj.name, tuple(round(c, 3) for c in pt)) if ok else (None, None)


use_grid = (s.get("edition", 0) >= 30 or "--grid" in sys.argv) and "--native" not in sys.argv
if use_grid:
    from sightlines import LocalRays

    # Cover the entire evaluated camera path with additional headroom and ground depth.
    samples = [tuple(c.evaluate(t) for c in loc) for t in range(first, lastframe + 1)]
    xv, yv, zv = zip(*samples)
    grid = LocalRays(
        s, deps, [min(xv) - 1, min(yv) - 1, min(zv) - 3, max(xv) + 1, max(yv) + 1, max(zv) + 1]
    )
    hit = grid.hit
errors = []
ground = {}
last = None
minimum = 10
maximum = -10
# Evaluate every rendered frame, including any Bezier curvature between knots.
for j in range(first, lastframe + 1):
    v = Vector(tuple(f.evaluate(j) for f in loc))
    if last is not None:
        name, pt = hit(last, v)
        if name:
            errors.append([j, "hit", name, pt])
    last = v
    if (j - first) % 4:
        continue
    name, pt = hit(v, v - Vector((0, 0, 2.3)))
    ground[name] = ground.get(name, 0) + 1
    if not pt or pt[2] < -0.01 or pt[2] > 0.215:
        errors.append([j, "ground", name, pt])
    if pt:
        minimum = min(minimum, pt[2])
        maximum = max(maximum, pt[2])
audit = dict(
    revision=s["revision"],
    cameras=checks,
    objects=len(s.objects),
    walk_start=first,
    walk_end=lastframe,
    camera_segments=lastframe - first,
    downward_rays=sum(ground.values()),
    support=ground,
    lowest=minimum,
    highest=maximum,
    issues=errors,
)
if use_grid:
    audit["tested"] = dict(
        rays=grid.calls, bounds_passed=grid.intersections, evaluated_meshes=len(grid.cache)
    )
out = root / ("scratch" if "--trial" in sys.argv else "data/metadata")
(out / (s["revision"] + ("-west" if west else "") + "-audit.json")).write_text(
    json.dumps(audit, ensure_ascii=False, indent=2)
)
print("AUDIT", len(errors), errors[:3], ground, minimum, maximum)
