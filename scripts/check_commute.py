"""Full periods of evaluated Blender motion. Check root paths, support and registered camera clearance."""

import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

s = bpy.context.scene
s.frame_set(1)
root = Path(__file__).resolve().parents[1]
deps = bpy.context.evaluated_depsgraph_get()


def curves(o, key="location"):
    ad = o.animation_data
    c = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    return sorted([k for k in c if k.data_path == key], key=lambda q: q.array_index)


def xy(o, frames):
    a, b = curves(o)[:2]
    return np.array([[a.evaluate(i), b.evaluate(i)] for i in frames])


def tree(rows):
    kd = KDTree(len(rows))
    for i, (x, y) in enumerate(rows):
        kd.insert((x, y, 0), i)
    kd.balance()
    return kd


def clearance(pts, kd):
    return min(kd.find((x, y, 0))[2] for x, y in pts)


camera = np.vstack(
    [
        xy(s.objects[name], range(a, b + 1))
        for name, a, b in [
            ("Long walk", 1101, s["walk_end"]),
            ("West walk", s["west_start"], s["west_end"]),
        ]
    ]
)
walk = tree(camera)
pavers = []
paving = ["道路 · 中心线扩宽", "校门车道与中央铺装", "学林街 · 蓝带与步道"]
if s.get("edition", 0) >= 33:
    paving.append("致远广场 · 南北路口标线")
for name in paving:
    if name not in s.objects and s.get("edition", 0) < 26:
        continue
    o = s.objects[name]
    pavers.append((o, BVHTree.FromObject(o, deps)))
records = []
paths = {}
bad = []
feet = {}
cast = [o for o in s.objects if o.get("walk_cycle")]
for o in cast:
    n = o["period"]
    pts = xy(o, range(1, n + 2))
    close = clearance(pts, walk)
    delta = np.linalg.norm(pts[1:] - pts[:-1], axis=1)
    height = o.location.z
    support = []
    for x, y in pts[::3]:
        top = -10
        for ob, mesh in pavers:
            p = Vector((x, y, 1)) - ob.location
            q, _, _, _ = mesh.ray_cast(p, (0, 0, -1), 2)
            if q is not None:
                top = max(top, q[2] + ob.location.z)
        support.append(height - top)
    zmax = float(max(map(abs, support)))
    if (
        close < 1.03
        or zmax > 0.027
        or delta.min() < 0.043
        or delta.max() > 0.065
        or np.linalg.norm(pts[-1] - pts[0]) > 0.001
    ):
        bad.append([o.name, o["place"], close, zmax, float(delta.min()), float(delta.max())])
    paths.setdefault(o["place"], []).append(pts)
    records.append(
        dict(
            actor=o.name,
            site=o["place"],
            frames=n,
            closest_route_m=round(close, 4),
            min_speed_mps=round(float(delta.min() * 24), 4),
            max_speed_mps=round(float(delta.max() * 24), 4),
            max_surface_offset_m=round(zmax, 5),
        )
    )
    feet[o.data.name] = o
nearest = 1e4
for name, pts in paths.items():
    for i, p in enumerate(pts):
        for q in pts[:i]:
            nearest = min(nearest, float(np.min(np.linalg.norm(p - q, axis=1))))
between = 1e4
for i, (label, pts) in enumerate(paths.items()):
    p = pts[0]
    kd = tree(p)
    for others in list(paths.values())[:i]:
        q = others[0]
        if np.linalg.norm(q[0] - p[0]) > 115:
            continue
        between = min(between, clearance(q, kd))
support = {k: [] for k in feet}
for frame in range(1, 26):
    s.frame_set(frame)
    for k, o in feet.items():
        eo = o.evaluated_get(deps)
        vertices = eo.data.vertices
        z = min(p.co.z for p in vertices)
        support[k].append(round(z, 5))
        assert len(o.data.shape_keys.key_blocks) == (25 if s.get("edition", 0)>=67 else 13) and abs(z) < 0.019, (frame, k, z)
for name, vals in support.items():
    assert max(vals) - min(vals) < 0.016 and abs(vals[0] - vals[-1]) < 0.0001
row = dict(
    revision=s["revision"],
    actors=len(cast),
    paths=len(paths),
    stations=sum(q["frames"] for q in records),
    closest_walk_m=min(q["closest_route_m"] for q in records),
    within_path_m=nearest,
    between_paths_m=between,
    records=records,
    foot_offsets_m=support,
    issues=bad,
    limits="Horizontal centreline separations, each camera frame and each loop frame. Grade checked at every third frame, one gait cycle per shared mesh. Not a physics simulation.",
)
(root / "data/metadata" / (s["revision"] + "-life.json")).write_text(
    json.dumps(row, indent=2, ensure_ascii=False) + "\n"
)
print(
    "COMMUTE", len(cast), len(paths), row["stations"], row["closest_walk_m"], nearest, between, bad[:4]
)
assert not bad and len(cast) == s["walkers"] and len(feet) == 8 and min(nearest, between) > 1.1
