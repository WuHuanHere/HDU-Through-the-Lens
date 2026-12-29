"""Probe the assembled scene across every lane and field.
These tests deliberately include surrounding meshes and instances.
"""

import json
import sys
from collections import Counter
from math import cos, pi, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from sightlines import LocalRays

s = bpy.context.scene
s.frame_set(s.get("still_frame", 1))
revision = s["revision"]
with np.load(
    root / "scratch" / (revision.removesuffix("-explore") + ".npz"), allow_pickle=False
) as data:
    meta = json.loads(data["manifest"].tobytes())["athletics"]
issues = []
tests = Counter()
graph = bpy.context.evaluated_depsgraph_get()


def substrate(rays):
    # Keep both static campus geometry and all paint. The independent
    # check_race probes the runners and their equipment over time.
    for cell in rays.cells.values():
        cell[:]=[entry for entry in cell if not any(entry[6].get(tag)
                   for tag in ("athlete","blocks","practice"))]
    return rays


def grade(label, x, y, z=0.072, w=2.456, tol=0.011, expected=""):
    tests[label] += 1
    name, at = rays.hit(Vector((x, y, z + w)), Vector((x, y, z - 0.227)), 5)
    if not name or abs(at[2] - z) > tol or (expected and expected not in name):
        issues.append([label, round(x, 3), round(y, 3), z, name, at])


for ring in meta["grounds"]:
    x, y, r, h, lane = [ring[k] for k in ("x", "y", "r", "h", "lane")]
    rays = substrate(LocalRays(s, graph, (x - 66, y - 100, -1, x + 57, y + 100, 24), pitch=7))
    for side in (-1, 1):
        for j in range(8):
            a = r - lane * (j + 0.5)
            for t in np.linspace(-h, h, 66):
                grade("track", x + side * a, y + t, expected="跑道")
            for angle in np.linspace(0, pi, 124):
                grade("track", x + a * cos(angle), y + side * (h + a * sin(angle)), expected="跑道")
        for t in np.linspace(-h + 1, h - 1, 39):
            for j in range(9):
                a = r - j * lane
                grade(
                    "white lane",
                    x + side * a,
                    y + t,
                    0.07238 if s["edition"] >= 68 else 0.076,
                    tol=0.00018 if s["edition"] >= 68 else 0.00188,
                    expected="跑道",
                )
        for dy in (-h - 4.875, 0, h + 5.249):
            if x < 0 and side < 0 and dy == 0:
                continue
            u = x + side * (r + 1.47)
            for z in (1, 13, 18.99):
                name, at = rays.hit(Vector((u - 0.43, y + dy, z)), Vector((u + 0.43, y + dy, z)), 4)
                tests["flood"] += 1
                if not name or "跑道" not in name:
                    issues.append(["flood", u, y + dy, z, name, at])
    if x < 0:
        pitch = 0.666 if s.get("edition",0)>=64 else 0.728
        for side in (-1, 1):
            for i in (15, 59):
                v = 755.028 + side * (12.874 + 0.294 + 0.548 * i)
                for k in range(11):
                    for j in (-1, 1):
                        for dy in (-0.414, 0, 0.414):
                            grade(
                                "aisle",
                                -350.546 - pitch * k + j * pitch / 4,
                                v + dy,
                                0.854 + 0.359 * k + (0.1795 if j < 0 else 0),
                                tol=0.007,
                            )
if s["edition"] >= 65:
    seats = [o for o in s.objects if o.name.startswith("西看台 · seat") and "series" in o]
    print("SHELLS", len(seats), flush=True)
    assert len(seats) == 2 * 11 * 73 - 5 * 9 and len({o.data for o in seats}) == 2
    assert all(o.dimensions.z > 0.638 and o.dimensions.y < 0.527 for o in seats)
    tests["moulded seat"] = len(seats)
for f in meta["fields"]:
    x, y, w, d = [f[k] for k in ("x", "y", "w", "d")]
    assert f["margin"] > 1
    rays = substrate(LocalRays(s, graph, (x - 43, y - 67, -1, x + 43, y + 67, 10), pitch=8))
    for t in np.linspace(-w / 2, w / 2, 33):
        for u in np.linspace(-d / 2 + 0.3, d / 2 - 0.3, 43):
            grade("grass", x + t, y + u, 0.083, tol=0.009)
    for k in (-1, 1):
        for dx in np.linspace(-3.694, 3.694, 19):
            grade("goal", x + dx, y + k * d / 2, 2.642, 1, 0.016, "后拉式")
        for side in (-1, 1):
            grade("corner", x + w / 2 * k, y + d / 2 * side, 0.087, 0.9, 0.003)
for block in meta["courts"]:
    X, Y = np.asarray(block["cells"]).T[:2]
    rays = LocalRays(s, graph, (min(X) - 16, min(Y) - 20, -1, max(X) + 16, max(Y) + 20, 8), pitch=11)
    for x, y, w, d in block["cells"]:
        for t in np.linspace(-w / 2, w / 2, 5):
            for u in (-0.49, -0.31, -0.08, 0.08, 0.31, 0.49):
                grade(block["sport"], x + t, y + u * d, 0.092, 2.532, 0.007)
        if block["sport"] == "basketball":
            for side in (-1, 1):
                grade("hoop", x + 0.234, y + side * (d / 2 - 1.606), 3.125, 0.7, 0.005, "篮球架")
        else:
            grade(
                "cross net",
                x,
                y,
                (0.91 if block["sport"] == "tennis" else 2.36) + 0.093,
                1,
                0.016,
                "球网",
            )
for key in ("matchGrass", "cinder", "runOff", "playBlue", "laneRed", "acrylic"):
    mat = bpy.data.materials[key]
    assert mat.node_tree.nodes.get("Wetness")
    assert mat.node_tree.nodes.get("Direction of cut" if key == "matchGrass" else "Granules")
report = dict(revision=revision, tests=dict(tests), issues=issues, **meta)
(root / "data/metadata" / (revision + "-athletics.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print("ATHLETICS", tests, len(issues), issues[:4])
assert not issues
