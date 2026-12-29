"""Tyre-to-ground and body intersection checks on parked cars in the saved scene.
One contact region per wheel, including buses. Test against surrounding geometry,
not each vehicle's own tyre. No object flags or visibility changes are made.
"""

import json
import sys
from itertools import combinations
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
dg = bpy.context.evaluated_depsgraph_get()
cars = [o for o in s.objects if "vehicle" in o]
ext = np.asarray([tuple(o.location) for o in cars])
lo, hi = ext.min(0) - [9, 9, 2], ext.max(0) + [9, 9, 6]
site = LocalRays(s, dg, (*lo, *hi), pitch=9)
# Build the environment index once. Vehicle/vehicle checks below use both bodies.
for key, group in site.cells.items():
    site.cells[key] = [x for x in group if x[6] not in cars]
problems = []
records = []


def tree(o):
    return BVHTree.FromPolygons(
        [o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]
    )


def floor(o, x, y, z=0.104):
    p = o.matrix_world @ Vector((x, y, z))
    obj, pos = site.hit(p, p - Vector((0, 0, 0.42)), 4)
    if not obj:
        problems.append([o.name, x, y, "no support"])
        return 1
    return o.location.z - pos[2]


trees = {}
for o in cars:
    bus = o["vehicle"] == 0
    samples = []
    rims = []
    d = o.data
    shell = BVHTree.FromObject(o, dg)
    raw = np.empty(len(d.vertices) * 3, np.float32)
    d.vertices.foreach_get("co", raw)
    raw = raw.reshape(-1, 3)
    if not np.isfinite(raw).all() or abs(float(raw[:, 2].min())) > 0.006:
        problems.append([o.name, "tyre height"])
    abscissa = 1.135 if bus else 0.754
    axes = (-3.127, 3.183) if bus else (-1.355, 1.338)
    for side in [-1, 1]:
        for y in axes:
            # Four points in the contact patch checked for stone joints and floating.
            for dx in [-0.051, 0.051]:
                for dy in [-0.054, 0.054]:
                    e = floor(o, side * abscissa + dx, y + dy)
                    samples.append(round(e, 4))
                    if abs(e) > 0.018:
                        problems.append([o.name, "tyre contact", side, y, e])
            if not bus:
                for height in [0.354, 0.468]:
                    q = Vector((side * 1.22, y, height))
                    place, normal, face, distance = shell.ray_cast(q, Vector((-side, 0, 0)), 0.6)
                    mat = (
                        o.data.materials[o.data.polygons[face].material_index].name
                        if face is not None
                        else None
                    )
                    rims.append(mat)
                    if mat not in (
                        "rimMetal",
                        "radial",
                        "discSteel",
                        "underpan",
                        "windowGasket",
                        "shellSilver",
                        "brake",
                        "sidewall",
                    ):
                        problems.append([o.name, "wheel obscured", mat, side, y, height])
    # Standalone clearance sweeps, including bollards and low plantings.
    span = 4.969 if bus else 1.956
    for x in [-1.08, 0, 1.08] if bus else [-0.826, 0, 0.826]:
        for h in [0.843, 1.33, 2.612] if bus else [0.351, 0.699, 1.115]:
            p, q = [o.matrix_world @ Vector((x, sign * span, h)) for sign in [-1, 1]]
            hit, loc = site.hit(p, q)
            if hit:
                problems.append([o.name, "body obstacle", hit, loc])
    trees[o] = tree(o)
    records.append(
        dict(name=o.name, shape=d.name, faces=len(d.polygons), tyre_error_m=samples, wheel_views=rims)
    )
pairs = 0
for a, b in combinations(cars, 2):
    if (a.location - b.location).length < 13:
        pairs += 1
        if trees[a].overlap(trees[b]):
            problems.append([a.name, b.name, "body collision"])
out = dict(
    revision=s["revision"],
    items=records,
    issues=problems,
    neighbours=pairs,
    tyres=len(cars) * 4,
    tests=site.calls,
)
(root / "data/metadata" / (s["revision"] + "-fleet.json")).write_text(
    json.dumps(out, ensure_ascii=False, indent=2) + "\n"
)
print("FLEET", len(cars), pairs, site.calls, len(problems), problems[:7])
assert len(cars) >= 15 and not problems
