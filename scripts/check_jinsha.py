"""Circulation over inspected Jinsha axes. Include apparent collision with
an overhanging crown and test both contact patches of each staged bicycle."""

import json
import sys
from collections import Counter
from itertools import pairwise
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
dg = bpy.context.evaluated_depsgraph_get()
rays = LocalRays(s, dg, (135, 373, -3, 209, 537, 32), pitch=6)
v = s["revision"]
with np.load(root / "scratch" / (v.removesuffix("-explore") + ".npz"), allow_pickle=False) as src:
    data = json.loads(src["manifest"].tobytes())["jinsha"]
tests = Counter()
issues = []
minimum = 3
maximum = -1


def ground(label, x, y, h=2.19, z=None):
    global minimum, maximum
    obj, pt = rays.hit(Vector((x, y, h)), Vector((x, y, -0.244)), 5)
    tests[label] += 1
    if pt is None or ((abs(pt[2] - z) > 0.0141) if z is not None else not 0.0638 <= pt[2] <= 0.142):
        issues.append([label, round(x, 4), round(y, 4), obj, pt, z])
    elif z is None:
        minimum = min(pt[2], minimum)
        maximum = max(pt[2], maximum)


def trace(label, coords, steps, h=2.19):
    line = np.array(coords)
    for a, b in pairwise(line):
        d = b - a
        length = np.linalg.norm(d)
        m = np.array([-d[1], d[0]]) / length
        for j in steps:
            for q in np.linspace(a + j * m, b + j * m, ceil(length / 0.328) + 1):
                ground(label, *q, h)


trace(
    "mapped walk",
    [
        (162.908, 393.58),
        (159.56, 398.37),
        (155.35, 403.93),
        (154.31, 409.66),
        (155.86, 415.32),
        (158.44, 420.53),
        (164.456, 427.203),
        (167.043, 433.876),
        (168.149, 447.091),
        (168.755, 455.959),
        (170.995, 481.024),
        (172.63, 497.797),
        (174.265, 524.591),
    ],
    [-0.315, 0, 0.315],
)
trace("centre", data["axis"], [-2.723, -1.85, 0, 1.85, 2.723], 3.02)
trace("west cycle", data["axis"][1:4], [9.357, 9.865])
trace("east walk", data["axis"][1:4], [-6.802, -7.125])
trace("entrance", [(159.2, 493.534), (177.624, 491.533)], [-0.3, 0, 0.3])
c = np.array(data["centre"])
for a in np.linspace(0, 2 * np.pi, 316, endpoint=False):
    for d in [11.716, 13.811, 15.219]:
        x, y = c + d * np.array([np.cos(a), np.sin(a)])
        ground("circle", x, y, 3.21)
trees = [o for o in s.objects if o.get("jinsha") in ("median", "walk")]
bikes = [o for o in s.objects if o.get("jinsha") == "cycle"]
assert len(trees) == len(data["trees"]) and len(bikes) == len(data["parking"])
crown_test = {}
if s.get("edition", 0) >= 72:
    spec = data["low_crowns"]
    assert spec["half_width_m"] >= 2.98 and spec["height_m"] >= 3.4
    axis = np.asarray(data["axis"])
    nearest = 100.0
    for tree in trees:
        if tree.get("jinsha") != "median":
            continue
        obj = tree.evaluated_get(dg)
        points = np.empty((len(obj.data.vertices), 3), dtype="f")
        obj.data.vertices.foreach_get("co", points.ravel())
        matrix = np.asarray(obj.matrix_world)
        xyz = points @ matrix[:3, :3].T + matrix[:3, 3]
        low = xyz[xyz[:, 2] < spec["height_m"], :2]
        tests["low vertices"] += len(low)
        tests["median trees"] += 1
        for a, b in pairwise(axis):
            d = b - a
            t = np.clip((low - a) @ d / (d @ d), 0, 1)
            gap = np.linalg.norm(low - a - t[:, None] * d, axis=1)
            nearest = min(nearest, float(gap.min()))
    assert tests["median trees"] > 0 and nearest >= spec["half_width_m"] - 0.001
    assert tests["low vertices"] > tests["median trees"] * 100
    crown_test = {**spec, "actual_min_m": round(nearest, 5)}
for cells in rays.cells.values():
    cells[:] = [item for item in cells if item[6] not in bikes]
for ob in bikes:
    for x in [-0.541, 0.541]:
        p = ob.matrix_world @ Vector((x, 0, 0.002))
        ground("tyres", p.x, p.y, 0.184, p.z)
        tests["trees"] += 1
        if any((p.xy - o.location.xy).length < 0.418 for o in trees):
            issues.append(["bike", ob.name])
    tests["interval"] += 1
    dist = min((ob.location - q.location).length for q in bikes if q != ob)
    if dist < 0.759:
        issues.append(["overlap", ob.name, dist])
out = dict(
    revision=v,
    trees=len(trees),
    bikes=len(bikes),
    tests=dict(tests),
    ground_range=[minimum, maximum],
    issues=issues,
    rays=rays.calls,
    crowns=crown_test,
)
(root / "data/metadata" / (v + "-jinsha.json")).write_text(
    json.dumps(out, indent=2, ensure_ascii=False) + "\n"
)
print("JINSHA", tests, len(issues), issues[:4])
assert not issues
