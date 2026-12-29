"""Compare the inserted distant meshes with the original, rounded proxy table.
Only Blender, NumPy and the standard library are required.
"""

import csv
import json
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
s = bpy.context.scene
meta = root / "data/metadata"
with (meta / "horizon-29.csv").open() as fp:
    rows = {int(r["row"]): r for r in csv.DictReader(fp)}
support = json.loads((meta / "horizon-29.json").read_text())
offsets = []
tops = []
issues = []
seen = set()
trees = []
masters = set()
for ob in s.objects:
    if ob.get("basis") == "regional inferred":
        assert not ob.hide_render and ob.data.name.startswith("Tree ")
        masters.add(ob.data.name)
        trees.append(list(ob.location))
    uid = ob.get("grid_index")
    if uid is None:
        continue
    r = rows[uid]
    assert uid not in seen and ob.type == "MESH" and not ob.hide_render
    seen.add(uid)
    assert "osm" not in ob and ob["support"] == r["support"]
    x, y, w, d, h = [int(r[k]) for k in ("x_m", "y_m", "width_m", "depth_m", "height_m")]
    a = radians(int(r["yaw_deg"]))
    co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", co)
    v = co.reshape((-1, 3)).astype(np.float64) + np.array(ob.location)
    assert np.isfinite(v).all() and ob["base_height"] == h
    assert any(mat.name == "roof" for mat in ob.data.materials)
    c = v[np.abs(v[:, 2] + 0.14) < 0.001, :2] - np.array([x, y])
    delta = c @ np.array([[cos(a), -sin(a)], [sin(a), cos(a)]])
    best = np.abs(np.abs(delta) - [w / 2, d / 2]).max()
    z = v[:, 2]
    parapet = h + 0.178
    cap = h + 2.457 if round(h / 3.29) >= 6 else parapet
    offsets.append(float(best))
    tops.append(float(abs(z.max() - cap)))
    if (
        c.shape != (4, 2)
        or best > 0.002
        or np.linalg.norm(c.mean(0)) > 0.002
        or tops[-1] > 0.002
        or np.abs(z - h).min() > 0.002
    ):
        issues.append([uid, best, float(z.max()), h, cap])
assert len(rows) == len(seen) == support["retained"]
assert len(masters) == (11 if s["edition"] >= 31 else 7) and len(trees) > 0 and np.isfinite(trees).all()
assert any(o.name.startswith("德胜快速路") and not o.hide_render for o in s.objects)
rec = dict(
    revision=s["revision"],
    proxy_count=len(rows),
    corner_checks=4 * len(rows),
    max_corner_delta_m=max(offsets),
    max_top_delta_m=max(tops),
    outer_trees=len(trees),
    masters=sorted(masters),
    issues=issues,
)
print("DISTRICT", len(seen), len(trees), max(offsets), max(tops), issues[:3])
(meta / (s["revision"] + "-district.json")).write_text(
    json.dumps(rec, ensure_ascii=False, indent=2) + "\n"
)
assert not issues
