"""Inspect both portals, all three mapped approaches and the low roof
after saving. Include the first building west approach in the joint test.
"""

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
v = s["revision"]
with np.load(root / "scratch" / (v.removesuffix("-explore") + ".npz"), allow_pickle=False) as src:
    info = json.loads(src["manifest"].tobytes())
    ways = info["xinyi"]
    detail = info.get("second_court")
casts = LocalRays(s, bpy.context.evaluated_depsgraph_get(), (-205, 103, -2, 5, 296, 48), pitch=6.5)
tests = Counter()
issues = []
ranges = {}


def sample(key, a, c, axis=2, target=0.093, tolerance=0.044):
    name, p = casts.hit(Vector(a), Vector(c), 5)
    tests[key] += 1
    if not name or abs(p[axis] - target) > tolerance:
        issues.append([key, round(float(a[0]), 3), round(float(a[1]), 3), target, name, p])
    elif axis == 2:
        lc, hc = ranges.get(key, (160.0, -1.0))
        ranges[key] = [min(lc, p[axis]), max(hc, p[axis])]


def walk(key, points, width, h=2.246, skip_start=0):
    for j, (p, q) in enumerate(zip(points, points[1:])):
        a = np.array(p)
        d = np.array(q) - a
        n = np.linalg.norm(d)
        v = np.array([-d[1], d[0]]) / n
        for r in np.linspace(-width, width, 5):
            for t in np.linspace(skip_start / n if j == 0 else 0, 1, ceil(n / 0.207) + 1):
                x, y = a + t * d + r * v
                sample(key, (x, y, h), (x, y, -0.267))


for key, desc in ways.items():
    before = desc["source"]
    after = desc["model"]
    assert before[0] == after[0] and before[-1] == after[-1]
    if key == "w512993534":
        walk("drive", after, 1.445, 2.891)
    else:
        walk("foot", after, 0.763)
walk("hall", [(-72.891, 178.229), (-60.315, 178.359), (-44.734, 178.536), (-32.081, 184.31)], 1.002)
walk("arch", [(-67.9, 218.8), (-57.93, 219.31), (-32.985, 223.598)], 1.512, 3.193)
walk("service", [(-151.13, 151.378), (-123.008, 151.378), (-116.198, 151.378)], 1.071, 2.384)
for key, a, c, u, v0, z in [
    ("annex", -65.747, -37.834, 136.21, 141.891, 15.409),
    ("west", -151.483, -123.331, 181.007, 185.511, 15.057),
    ("north", -158.739, -126.849, 239.207, 240.397, 18.929),
    ("middle", -145.672, -140.02, 193.563, 196.308, 18.935),
    ("south", -110.806, -96.138, 146.864, 150.928, 27.526),
]:
    for x in np.linspace(a, c, 15):
        for y in np.linspace(u, v0, 5):
            sample(key, (x, y, z + 2.68), (x, y, z - 0.26), 2, z, 0.049)
for key, x, y, z, axis, sign in [
    ("east disk", -29.404, 141.733, 15.759, 0, 1),
    ("west disk", -162.266, 243.815, 15.741, 0, -1),
    ("south board", -62.888, 173.106, 4.337, 1, 1),
    ("north board", -62.888, 184.208, 4.337, 1, -1),
]:
    if detail and "board" in key:
        y += sign * 0.065
        z += 0.396
    for w in np.linspace(-0.461, 0.461, 16):
        for k in np.linspace(-0.205, 0.198, 9):
            p = np.array([x, y, z + k])
            p[1 - axis] += w
            a = p.copy()
            c = p.copy()
            a[axis] += sign * 2.624
            c[axis] -= sign * 0.172
            sample(key, a, c, axis, p[axis], 0.040)
stand = next(o for o in s.objects if o.get("xinyi") == "stand")
for cell in casts.cells.values():
    cell[:] = [t for t in cell if t[6] != stand]
for a in (-0.621, 0.621):
    for c in (-1.355, 1.338):
        p = stand.matrix_world @ Vector((a, c, 0.012))
        sample("feet", p + Vector((0, 0, 0.149)), p - Vector((0, 0, 0.298)), 2, p.z, 0.012)
if detail:
    walk(
        "aisle", [(-106.794 if info["edition"] >= 52 else -99.923, 178.551), (-74.183, 178.574)], 1.055
    )
    walk(
        "west garden",
        [(-130.281, 164.86), (-133.081, 161.881), (-134.171, 158.009), (-134.744, 152.082)],
        0.624,
    )
    for x, y in detail["studs"]:
        sample("bollards", (x, y, 1.614), (x, y, 0.017), 2, 0.727, 0.043)
    for x, y in detail["cycles"]:
        sample("roof cloth", (x, y, 3.624), (x, y, 1.71), 2, 2.473, 0.324)
    for cell in casts.cells.values():
        cell[:] = [t for t in cell if t[6].get("xinyi") != "cycle"]
    for x, y in detail["cycles"]:
        for p in (-0.541, 0.541):
            sample("rack base", (x, y + p, 0.217), (x, y + p, -0.274), 2, 0.099, 0.012)
report = dict(
    revision=v, tests=dict(tests), issues=issues, surfaces=ranges, paths=ways, calls=casts.calls
)
(root / "data/metadata" / (v + "-xinyi.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n"
)
print("XINYI", v, tests, len(issues), issues[:4])
assert not issues
