"""Test leaf bindings, interpolation and the height of road inlets after saving."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from leaf_shader import UV

s = bpy.context.scene
desc = json.loads(s["veins"])
atlas = next(i for i in bpy.data.images if i.name.endswith("-veins.png"))
assert atlas.packed_file and hashlib.sha256(atlas.packed_file.data).hexdigest() == desc["sha256"]
inks = [bpy.data.materials[k] for k in s["leaf_surfaces"]]
assert len(inks) >= 18 and all(m.get("leaf_layer") for m in inks)
seasons = []
for m in inks:
    nodes = m.node_tree.nodes
    assert any(n.type == "UVMAP" and n.uv_map == UV and n.outputs[0].is_linked for n in nodes)
    assert any(n.type == "TEX_IMAGE" and n.image == atlas and n.inputs[0].is_linked for n in nodes)
    assert all(
        n.inputs["Normal"].is_linked for n in nodes if n.type in ("BSDF_PRINCIPLED", "BSDF_TRANSLUCENT")
    )
    if n := nodes.get("Autumn"):
        assert n.outputs[0].is_linked and m.get("summer_rgb") and m.get("fall_rgb")
        seasons.append(m.name)
assert len(seasons) >= 10
weather = []
for frame in (1002, 1003, 1004, 1005, 1008):
    s.frame_set(frame)
    wet = [m.node_tree.nodes["Wetness"].outputs[0].default_value for m in inks]
    road = bpy.data.materials["road"].node_tree.nodes["Wetness"].outputs[0].default_value
    assert np.ptp(wet + [road]) < 1e-6
    weather.append(round(road, 4))
assert weather[0] < weather[2] and weather[4] < weather[2]
support = {}
uv_hash = hashlib.sha256()
for name, meta in sorted(desc["masters"].items()):
    me = bpy.data.meshes.get(name)
    if not me or not me.users:
        continue
    n = len(me.loops)
    uv = np.empty(n * 2, dtype="float32")
    me.uv_layers[UV].uv.foreach_get("vector", uv)
    assert uv.min() >= 0 and uv.max() <= 1 and np.isfinite(uv).all()
    uv_hash.update(uv.tobytes())
    uv = uv.reshape(n, 2)
    active = uv[:, 0] > 0.008
    chart = np.floor(uv * 4).astype("int16")
    faces = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("loop_start", faces)
    assert np.array_equal(
        np.maximum.reduceat(chart, faces, axis=0), np.minimum.reduceat(chart, faces, axis=0)
    ), name
    support[name] = [int(active.sum()), int(n), sum(meta["blades"])]
    assert support[name][0] > 0
count = sum(r[2] for r in support.values())
assert count > 260000 and len(support) > 28
# Validate the saved transforms of the iron covers against the road mesh.
deck = s.objects["道路 · 中心线扩宽"]
base = deck.matrix_world.inverted()
tree = BVHTree.FromObject(deck, bpy.context.evaluated_depsgraph_get())
drains = [o for o in s.objects if o.get("casting") == "Inset"]
issues = []
for o in drains:
    for x in (-0.349, 0, 0.349):
        for y in (-0.161, 0.161):
            pos = base @ o.matrix_world @ Vector((x, y, 0))
            hit, _, _, _ = tree.ray_cast(pos + Vector((0, 0, 0.006)), Vector((0, 0, -1)), 0.026)
            if hit is None or abs(pos.z - hit.z) > 0.001:
                issues.append([o.name, list(pos), None if hit is None else list(hit)])
    assert 0.0045 < max(t.co.z for t in o.data.vertices) < 0.0054
report = dict(
    revision=s["revision"],
    atlas=desc["sha256"],
    uv_digest=uv_hash.hexdigest(),
    leaves=count,
    masters=support,
    materials=sorted(m.name for m in inks),
    seasonal=sorted(seasons),
    weather=weather,
    inlets=len(drains),
    inlet_corners=6 * len(drains),
    issues=issues,
)
(root / "data/metadata" / (s["revision"] + "-foliage.json")).write_text(
    json.dumps(report, indent=2, ensure_ascii=False) + "\n"
)
print("BOTANY", len(support), count, weather, len(drains), len(issues), issues[:3])
assert len(drains) > 140 and not issues
if s["revision"].endswith("-explore"):
    baseline = json.loads(
        (root / "data/metadata" / (s["geometry_version"] + "-foliage.json")).read_text()
    )
    for key in set(report) - {"revision"}:
        assert report[key] == baseline[key], key
