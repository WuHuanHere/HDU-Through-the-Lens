"""Blender-side support check for both sets of crossing paint and two inscriptions."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

deps = bpy.context.evaluated_depsgraph_get()
paint = s.objects["致远广场 · 南北路口标线"]
deck = s.objects["道路 · 中心线扩宽"]


def ray(o):
    t = BVHTree.FromObject(o, deps)
    return lambda p: t.ray_cast(p - o.location, (0, 0, -1), 2)[0]


mpr, road = ray(paint), ray(deck)
fail = []
probes = []
for y, c in [(74.552, 2.6501), (122.6863, 2.0098)]:
    for j in range(8):
        values = []
        for dx in (-0.238, 0, 0.238):
            for k in range(23):
                p = Vector((c + (j - 3.5) * 1.08 + dx, y + (k - 11) * 0.231, 1.69))
                u, v = mpr(p), road(p)
                if u is not None and v is not None:
                    v = deck.location.z + v.z
                    u = paint.location.z + u.z
                    values.append(round(u - v, 5))
                    if abs(v - 0.074) < 0.0001 and abs(u - 0.0771) < 0.0001:
                        continue
                fail.append(["stripe", y, j, dx, k])
        probes.append(dict(row=y, column=j + 1, count=len(values), surface_delta_m=sorted(set(values))))
local = LocalRays(s, deps, (-199, 367, -1, 172, 715, 94), pitch=17)
stats = {}
for name, pred in [("CoachStudy", "script"), ("PlumStudy", "plum")]:
    marks = json.loads((root / "data/metadata" / (s["revision"] + "-reproject.json")).read_text())[
        name
    ]["observations"]
    seen = [p for p in marks if p["point"].startswith(pred + " ")]
    cam = s.objects[name]
    key = "letter" if pred == "script" else "inscription"
    glyphs = [
        o
        for o in s.objects
        if key in o and (o.get("host") == "w502268389" if key == "letter" else o.get("hall") == "B1")
    ]
    assert len(glyphs) == len(seen)
    for obj in glyphs:
        n = max(1, len(obj.data.vertices) // 97)
        samples = 0
        blocked = {}
        for v in list(obj.data.vertices)[::n]:
            p = obj.matrix_world @ v.co
            label, pt = local.hit(cam.location, p)
            samples += 1
            if label and (p - Vector(pt)).length > 0.822:
                blocked[label] = blocked.get(label, 0) + 1
        stats[obj.name] = dict(probes=samples, occluded=blocked)
        if blocked:
            fail.append([obj.name, blocked])
out = dict(
    revision=s["revision"],
    issues=fail,
    paint=probes,
    letters=stats,
    scope="Paint probes and finite rays to a subset of glyph vertices from each registered local view. Only earlier surfaces at least 0.822 m ahead count as letter occlusions.",
)
(root / "data/metadata" / (s["revision"] + "-markings.json")).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("STRIPES", sum(r["count"] for r in probes), len(stats), len(fail), fail[:6])
assert not fail
