"""Audit the mesh as reopened from disk. Run after assembly and studio."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from engraving import DEPTH, LETTER, MASK, TINT

s = bpy.context.scene
rec = json.loads(s["name_stone"])
o = s.objects["题名石 · 岩体"]
mesh = o.data
assert not o.modifiers and not any(x.name.startswith("校名石 · ") for x in s.objects)
assert mesh.validate(verbose=False) is False
assert len(mesh.vertices) == rec["body_vertices"] and len(mesh.polygons) == rec["polygons"]
assert len(mesh.vertices) - len(mesh.edges) + len(mesh.polygons) == 2
assert [g.name.partition(" · ")[2] for g in o.vertex_groups] == rec["groups"]
assert {m.name for m in mesh.materials} == set(TINT)
assert all(
    m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value == 0
    for m in mesh.materials
)


def read(seq, field, dtype, n=1):
    a = np.empty(len(seq) * n, dtype=dtype)
    seq.foreach_get(field, a)
    return a if n == 1 else a.reshape(-1, n)


v = read(mesh.vertices, "co", "f", 3)
w = v + np.asarray(o.location, dtype=float)
ids = read(mesh.loops, "vertex_index", "i4")
offset = read(mesh.polygons, "loop_start", "i4")
mat = read(mesh.polygons, "material_index", "i4")
labels = read(mesh.attributes[LETTER].data, "value", "i4")
depth = read(mesh.attributes[DEPTH].data, "value", "f")
mask = read(mesh.color_attributes[MASK].data, "color", "f", 4)
assert (
    np.all(np.isfinite(mask))
    and mask.min() >= 0
    and mask.max() <= 1
    and np.all(np.ptp(mask[:, :3], axis=0) > 0.6)
)
ends = np.roll(ids, -1)
ends[np.roll(offset, -1) - 1] = ids[offset]
directed = ids.astype("i8") * len(v) + ends
assert np.unique(directed).size == len(ids)
assert np.array_equal(np.sort(directed), np.sort(ends.astype("i8") * len(v) + ids))
assert set(np.unique(labels)) == set(range(11)) and (labels > 0).sum() == sum(rec["layers"][1:])
mi = mesh.materials.find("roundelOxide")
mid = mesh.materials.find("roundelGneiss")
assert np.all((mat == mid) == (labels == 0))
active = mat == mi
assert np.all((read(mesh.polygons, "use_smooth", "?")) == (active | (mat == mid)))
assert 0.012 < depth.max() < 0.014 and depth.min() == 0
groups = {}
for k, name in enumerate(rec["groups"], 1):
    edge = ids[offset[(labels == k) & active]]
    d = depth[edge] * 1000
    nominal = 2.7 if k == 1 else (7.6 if k == 10 else 12.5)
    assert d.size > 180 and 0.9 * nominal < d.min() < d.max() < 1.10 * nominal
    groups[name] = {
        "painted_faces": len(edge),
        "mm": np.round(np.percentile(d, [0, 50, 100]), 4).tolist(),
    }
tag = s["revision"]
with np.load(
    root / "scratch" / (tag.removesuffix("-explore") + ".npz"), allow_pickle=False
) as source:
    n = str(rec["index"])
    assert np.max(np.abs(w - source["v" + n])) < 5e-6
    for prefix, actual in [
        ("i", ids),
        ("o", offset),
        ("f", mat),
        ("incision", labels),
        ("depth", depth),
        ("patina", mask),
    ]:
        assert np.array_equal(source[prefix + n], actual), prefix
summary = {
    "revision": tag,
    "vertices": len(v),
    "polygons": len(mat),
    "edges": len(mesh.edges),
    "groups": groups,
    "world_bounds": [np.round(p, 5).tolist() for p in [w.min(axis=0), w.max(axis=0)]],
    "face_sha256": hashlib.sha256(ids.tobytes() + offset.tobytes() + mat.tobytes()).hexdigest(),
    "scope": "Reopened stone and artwork, opposing directed edges, group IDs, depth and weathering masks. Estimated geometry, not field measurements.",
}
(root / "data/metadata" / f"{tag}-stone.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
)
print("INTAGLIO OK", tag, len(v), len(mat), len(groups), summary["face_sha256"])
