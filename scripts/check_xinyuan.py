"""Re-open the actual production meshes; check the bay openings and parked traffic.
The diagnostic reads finite camera-space-independent samples. No scene edits or saves.
"""

import json
from itertools import combinations
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

s = bpy.context.scene
root = Path(__file__).resolve().parents[1]
owner = "w502268389"
linked = [o for o in s.objects if o.get("host") == owner]
hall = next(o for o in s.objects if o.get("osm") == owner and o.get("storeys"))
assert hall.get("storeys") == 4 and hall.get("height_m") == 18.61
garage = next(o for o in linked if o.get("bay_count"))
vehicles = [o for o in linked if "stall" in o]
letters = sorted([o for o in linked if "letter" in o], key=lambda q: q["order"])
assert len(vehicles) == 5 and sum(o["vehicle"] == 0 for o in vehicles) == 2
assert "".join(o["letter"] for o in letters) == "谨慎驾驶确保安全"
assert not any(o.hide_render for o in linked)


def coords(o):
    v = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
    o.data.vertices.foreach_get("co", v)
    p = np.asarray(o.matrix_world, dtype=np.float64)
    return v.reshape(-1, 3) @ p[:3, :3].T + p[:3, 3]


def tree(o):
    return BVHTree.FromPolygons(coords(o).tolist(), [tuple(p.vertices) for p in o.data.polygons])


def mm(arr):
    return np.round(arr, 3).tolist()


dimensions = []
issues = []
last = -111
for ob in letters:
    q = coords(ob)
    lo = q.min(axis=0)
    hi = q.max(axis=0)
    dimensions.append(dict(letter=ob["letter"], centre=mm((lo + hi) / 2), size=mm(hi - lo)))
    if min(lo[0] - last, lo[2] - 4.186, 6.399 - hi[2]) < 0.28:
        issues.append([ob.name, "clearance"])
    if not 585.543 <= hi[1] <= 585.57:
        issues.append([ob.name, "backing"])
    last = hi[0]
    assert {m.name for m in ob.data.materials} == {"oldRose", "dryRose"}
gr = tree(garage)
cars = {o: tree(o) for o in vehicles}
for a, b in combinations(cars, 2):
    if cars[a].overlap(cars[b]):
        issues.append([a.name, b.name, "clash"])
heights = []
for o, t in cars.items():
    v = coords(o)
    lo = v.min(0)
    hi = v.max(0)
    top = float(hi[2])
    floor = gr.ray_cast(Vector((o.location.x, o.location.y, 1)), Vector((0, 0, -1)), 2)[0]
    if floor is None or abs(floor.z - lo[2]) > 0.01:
        issues.append([o.name, "ground", lo.tolist()])
    if t.overlap(gr):
        issues.append([o.name, "collision with structure"])
    lintel = gr.ray_cast(Vector((o.location.x, 585.756, 0.5)), Vector((0, 0, 1)), 12)[0]
    if lintel is None or lintel.z - top < 0.18:
        issues.append([o.name, "available height"])
    else:
        heights.append(round(lintel.z - top, 3))
# Cross-section measured by rays crossing the facade from south to north.
spans = []
for xx in (-104.59, -96.44, -88.296):
    for k in np.linspace(-2.8, 2.8, 19):
        front = Vector((xx + k, 584.95, 1))
        for z in (1.1, 2.41, 3.93):
            front.z = z
            if gr.ray_cast(front, Vector((0, 1, 0)), 1.45)[0] is not None:
                issues.append([xx, float(k), z])
    q = gr.ray_cast(Vector((xx, 585.711, 1)), Vector((0, 0, 1)), 8)[0]
    spans.append(round(q.z - 0.125, 3))
    if abs(q.z - 0.125 - 4.061) > 0.021:
        issues.append([xx, q.z])
hi = tree(hall)
for x in [-175.21, -151.77, -132.01]:
    p = hi.ray_cast(Vector((x, 587.6, 39)), Vector((0, 0, -1)), 42)[0]
    if p is None or abs(p.z - 0.114) > 0.012:
        issues.append([x, "atrium"])
report = dict(
    revision=s["revision"],
    four_storeys=True,
    vehicles=len(cars),
    headroom_m=sorted(heights),
    door_samples=171,
    clear_m=spans,
    letters=dimensions,
    issues=issues,
)
(root / "data/metadata" / (s["revision"] + "-depot.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print("DEPOT", len(cars), spans, heights, len(issues), issues[:5])
assert not issues
