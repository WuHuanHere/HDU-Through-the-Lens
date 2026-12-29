"""Crossings and pool edge, sampled on evaluated geometry in the saved file."""

import json
import sys
from collections import Counter
from math import ceil
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
with np.load(
    root / "scratch" / (s["revision"].removesuffix("-explore") + ".npz"), allow_pickle=False
) as src:
    data = json.loads(src["manifest"].tobytes())["reflecting_garden"]
rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-45, 110, -3, 55, 295, 20), pitch=5)
tests = Counter()
issues = []
waiting = []


def probe(key, xy, start, finish, expected, tol):
    tests[key] += 1
    obj, hit = rays.hit(Vector((*xy, start)), Vector((*xy, finish)), 5)
    if obj and s.objects[obj].get("walk_cycle"):
        waiting.append((key, xy, start, finish, expected, tol))
        return
    if not obj or abs(hit[2] - expected) > tol:
        issues.append([key, *np.round(xy, 4), expected, obj, hit])


def check(key, line, w):
    for p, q in zip(line, line[1:]):
        a = np.array(p)
        d = np.array(q) - a
        n = np.linalg.norm(d)
        v = np.array([-d[1], d[0]]) / n
        for off in np.linspace(-w, w, 5):
            for x in np.linspace(a + v * off, a + d + v * off, ceil(n / 0.244) + 1):
                probe(key, x, 2.301, -0.271, 0.097, 0.039)


for key, line in data["paths"].items():
    check(key, line, 0.452 if key == "w331501414" else 0.798)
for key, line in data["passages"].items():
    p, q = np.array(line)
    d = q - p
    v = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    for t in np.linspace(0.402, 0.578, 9):
        for off in (-0.432, 0.0, 0.432):
            xy = p + t * d + v * off
            probe("water", xy, -0.21, -0.684, -0.281, 0.003)
            probe("soffit", xy, -0.21, 0.181, -0.107, 0.004)
check(
    "west",
    [
        (-25.844, 159.646),
        (-25.93, 187.172),
        (-26.046, 224.82),
        (-26.084, 237.746),
        (-32.797, 275.537),
        (-26.219, 283.585),
    ],
    0.881,
)
check(
    "east",
    [(31.711, 160.289), (31.971, 189.356), (31.845, 228.19), (31.816, 238.488), (32.336, 283.851)],
    0.881,
)
check("north", [(-26.219, 283.585), (32.336, 283.851)], 0.892)
parts = sorted(o.name for o in s.objects if o.get("garden") == "letter")
assert "".join(k[-1] for k in parts) == "HELLOHDU"
features = Counter(o.get("garden") for o in s.objects if o.get("garden"))
# Moving pedestrians may cross a ray. Recast at a different time in the
# complete scene. Persistent obstructions stay in the failed set.
for offset in (69, 158):
    if not waiting:
        break
    retry, waiting = waiting, []
    s.frame_set(s.get("still_frame", 1) + offset)
    rays = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-45, 110, -3, 55, 295, 20), pitch=5)
    for key, *args in retry:
        tests[key] -= 1
        tests["pedestrian_rechecks"] += 1
        probe(key, *args)
for key, xy, _, _, expected, _ in waiting:
    issues.append([key, *np.round(xy, 4), expected, "crowd", None])
if s.get("edition", 0) >= 49:
    assert features["shade"] == len(data["shade"]) and features["cycle"] == len(data["cycles"])
    bikes = [o for o in s.objects if o.get("garden") == "cycle"]
    for cells in rays.cells.values():
        cells[:] = [t for t in cells if t[6] not in bikes]
    for item in bikes:
        for d in [-0.541, 0.541]:
            p = item.matrix_world @ Vector((d, 0, 0.002))
            probe("tyres", p.xy, 0.203, -0.219, p.z, 0.016)
        tests["clearance"] += 1
        dist = min((item.location - o.location).length for o in bikes if o != item)
        if dist < 0.762:
            issues.append(["separation", item.location.x, item.location.y, 0.762, item.name, dist])
    assert not waiting
report = dict(
    revision=s["revision"],
    tests=dict(tests),
    issues=issues,
    paths=list(data["paths"]),
    letters=len(parts),
    features=dict(features),
)
(root / "data/metadata" / (s["revision"] + "-garden.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print("GARDEN TEST", tests, features, len(issues), issues[:6])
assert not issues
